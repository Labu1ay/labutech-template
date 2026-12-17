---
name: work-cycle
description: Start or resume a game development session — pick tasks, plan light, build on the existing architecture and services, verify in Unity, keep the ProjectSnapshot current. Trigger with /work-cycle, "начать сессию", "запустить сессию", "продолжить сессию", "take tasks from backlog", or similar.
---

# Skill: /work-cycle

## Goal

Run one development session on a long-lived game (PC, Android, iOS). The code outlives the
session, so the result must be working behaviour **and** small, clean classes that continue
the owner's architecture. Rules: `Assets/!AI/CodeConvention/GameConventions.md`. Recipes:
the `/game-feature` skill.

**Auto is the default posture.** Plan and execute without confirmation pauses. Ask only
product questions that the request, the code, and the backlog do not answer. Pause for plan
approval only if the operator asks for it.

---

## Batch mode (`/work-cycle --batch`)

Unattended contract for headless runs (`claude -p`, launched by `Tools/run-work-cycle.py`).
The skill applies unchanged except:

- **No questions.** Take the safe default, log question and default in the Execution Log,
  repeat them in the final report.
- **Prerequisites fail fast.** Probe Unity MCP first (`read_console`), then the backlog:
  - Unity MCP unreachable → `BLOCKED unity-mcp-unreachable (open Unity + MCP, rerun)`
  - `Backlog.md` missing, or only `draft` tasks → `BLOCKED no-todo-tasks (run /scope-planning)`
  - no open tasks → `DONE backlog-closed`
- **Bridge death mid-session.** If `refresh_unity(force)` cannot revive it: set the session
  `interrupted`, keep tasks `todo`, commit nothing, exit `BLOCKED unity-mcp-unreachable`.
- **Never merge into main.** Commit on the session's working branch only.
- **Final message** is a handoff: tasks done, commit hash, defaults applied, what needs a
  human. Its last line is mandatory:

  `WORK-CYCLE-STATUS: <STATUS> session=<Session_NNN_Slug|-> <short reason>`

  - `CONTINUE` — closed green; open `todo` tasks remain.
  - `DONE` — closed green or nothing to run; no open `todo` tasks.
  - `FAILED` — the gate failed terminally; nothing committed.
  - `BLOCKED` — could not run, or needs a human decision.

---

## Step 0 — Prerequisites and active session

- `Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml` missing → run `/snapshot-init` first.
- Scan `Assets/!AI/AgentOps/Session_*/Session.md` for status `in_progress`, `paused`, or
  `interrupted`; take the highest number:
  - every plan step `completed`/`skipped` → finish its close (Phase 4), then start fresh;
  - otherwise → announce it and resume at the first unfinished step.
- `failed` is terminal; its work continues through the backlog task filed at failure.

---

## Phase 1 — Tasks

- **From chat**: tasks described directly. Clarify once if vague.
- **From `Assets/!AI/AgentOps/Backlog.md`**: `todo` tasks in dependency and priority order.
  Never take `draft`; `/scope-planning` turns drafts into `todo`.

Compose one coherent batch. Caps are in `Assets/!AI/Settings/PipelineSettings.yaml`
(`work_cycle`): sum of `size_points` up to `session_point_cap` (unsized counts as `L`), and
at most `max_tasks_per_session`. Mark taken tasks with `session: Session_NNN_Slug`.

Refactoring and tech-debt tasks are normal work when the operator filed or asked for them.
Do not start them on your own; propose them in the report.

---

## Phase 2 — Plan (inline, light)

1. **Read `Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml`** — systems, wiring, gotchas.
2. **Read `Assets/!AI/CodeConvention/GameConventions.md`** — before any `.cs` work.
3. **Find what already exists.** For each task, name the services, base classes, and helpers
   it will reuse (section 2 of the conventions), and open the nearest similar feature in
   `Assets/Scripts/` as the pattern. Trust the code over the snapshot.
4. **Read the task's section in `Assets/!AI/AgentOps/Backlog.Resources.md`** if there is
   one. Lines marked `(operator)` and verdicts in a task's `Notes:` are binding.
5. **Write the plan.** Per task: files to create or change with folder, what is reused, where
   it is bound (project / scene / prefab), scene and asset edits. Fixed last steps:
   - "Verify" — with the list of **observations** that prove each task works;
   - "Update ProjectSnapshot".

**Console baseline.** Before the first edit, `read_console` and log the existing warnings and
errors (count, type, top frame). "New" in the gate means a difference from this list.

Create `Assets/!AI/AgentOps/Session_NNN_Slug/Session.md` (number = highest existing + 1):

```markdown
# Session NNN — Slug

## Metadata
- tasks: [T001, T002]
- sources: backlog | user
- git_hash: <hash>
- status: in_progress      # in_progress | paused | interrupted | completed | failed
- started_at: <date>
- completed_at: ~

## Plan
steps:
  - id: 1
    description: "..."
    status: planned

## Execution Log
# Append-only: deviations with reasons, decisions, surprises.
```

---

## Phase 3 — Execute

Set each step `planned → in_progress → completed | skipped` as it happens; these statuses
are the resume point.

- **Build with the `/game-feature` recipes** for a new service, feature, screen, config,
  spawned object, sound, or localized text.
- **Write `.cs` with Write/Edit**, never through MCP. No comments, small classes, existing
  services only — the hard rules of `GameConventions.md` apply to every file.
- **No scaffolding in production code**: no debug logs or test hooks added for the gate.
  Observe behaviour from outside (Phase 3.5).
- **Scenes, prefabs, `.asset` files**: first read `references/environment-quirks.md` (this
  skill's folder) and `Assets/!AI/CodeConvention/GameSceneConventions.md`, once per session.
  Wiring is part of the task: an installer nobody lists or a screen missing from `_screens`
  is an unfinished feature.
- **Fix tasks**: reproduce first. Fix the cause, not the symptom. A defect that does not
  reproduce is closed on evidence, not "fixed".
- **Missing texture or sprite**: follow `references/texture-gen.md` (this skill's folder).
- **Problems found on the way**: if they block the task, fix the minimum. Otherwise report
  them, and file a `bugfix` task (`found: Session_NNN`) for real bugs. Do not refactor
  neighbouring code.

On interruption set `status: interrupted`.

---

## Phase 3.5 — Verify

Runs when code, prefabs, scenes, or assets changed.

1. **Compile** — `refresh_unity`, then `read_console`: no errors, no new warnings from own
   code.
2. **Build probe** — only if `build_probe_cmd` is set in `PipelineSettings.yaml`; exit 0
   passes.
3. **Play** — from `Assets/Scenes/Loading.unity`, through the flow to the changed place. No
   new exceptions. Unity pauses when unfocused: turn on `Application.runInBackground` for
   the run and restore it, together with the play mode start scene, afterwards.
4. **Probe the behaviour** — with `execute_code`, trigger the entry points (button
   `onClick`, service method) and read the resulting state. Check each planned observation,
   plus every line of `Assets/!AI/AgentOps/Shared/Baseline.md` if the file exists.
5. **Look** — if the player sees the change, take a screenshot and check it. For UI, check a
   tall phone and a PC window.
6. **Platforms** — if the change touches input, files, native plugins, or defines, state
   what it does on PC, Android, and iOS. Say what only a device can confirm.
7. **Own code review** — reread the diff against `GameConventions.md`: comments, oversized
   classes, duplicated services, leaked subscriptions, missing wiring.

**On failure**: fix and repeat the failed step, up to 3 attempts. Still failing → log the
evidence, file a `bugfix` task, set `status: failed`, commit nothing, report it.

`Baseline.md` is a short list (up to 10 lines) of core behaviours checked every session. Fixing
a regression adds one line. Template: `Assets/!AI/Playable/Templates/Baseline.md`.

---

## Phase 4 — Close (one pass)

1. **ProjectSnapshot** — add or correct systems, wiring, save keys, and gotchas this session
   changed. Rewrite in place, no history; limit 200 lines. Update `meta`.
2. **Generated textures** — registered in `Assets/!AI/AgentOps/TextureReviewBacklog.md`.
3. **Backlog** — move finished tasks to `Assets/!AI/AgentOps/Backlog.Archive.md` with status
   `done`; file leftovers; rewrite the state-of-play header.
4. **Status** — `status: completed`, `completed_at`.
5. **Git** — commit titled `WWCC: <name>`, in English, on a working branch; on `main` only if
   the operator said so. Never push; merge only when the operator asks. Never bypass hooks.
6. **Report** — what works now, what was verified and how, what was not, problems noticed.

---

## Key principles

- **Continue the architecture** — the best change looks like the owner wrote it.
- **Reuse first** — a new service needs a reason the existing ones cannot cover.
- **Wired and seen working** — compiled is not done.
- **The snapshot stays true** — it is the first thing the next session reads.
