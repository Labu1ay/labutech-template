# CLAUDE.md — Game Project Guidelines

A Unity 2022.3 game template by LabuTech. Games built from it ship to **PC, Android, and
iOS** and are maintained long-term. The owner has designed the architecture in
`Assets/Scripts/`; your job is to continue it, not to replace it.

## Code rules (always)

1. **Reuse the existing services and architecture.** Look for an existing service, base
   class, or helper before writing one.
2. **No comments in generated code.** Names explain the code.
3. **Small classes with one responsibility**, like the existing ones. Larger only when the
   thing is cohesive.
4. **Zenject for dependencies.** No singletons, static state, or `Find*`.
5. **Follow the folder structure** and the style of the nearest similar class.
6. **Do only what was asked.** No unrequested refactoring; report problems you notice.

**Before writing or editing any `.cs`**, read both:

- `Assets/!AI/CodeConvention/GameConventions.md` — the rules in full, including the
  "need → service" table.
- `Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml` — map of systems, wiring, and gotchas.

Before editing scenes, prefabs, or assets, read
`Assets/!AI/CodeConvention/GameSceneConventions.md`. Never load
`Assets/!AI/CodeConvention/Linter/`.

When a change adds or alters a system, binding, save key, or trap, update
`ProjectSnapshot.yaml` in the same piece of work.

## Skills

- **`/game-feature`** — one feature, service, or screen from chat, with recipes.
- **`/scope-planning`** — a GDD, TZ, or idea → backlog tasks.
- **`/work-cycle`** — a session over backlog tasks: plan, build, verify in Unity, commit.
- **`/resource-scout`** — matches tasks to art, effects, and sound already in the project.
- **`/convention-check`** — checks recent code against the rules.
- **`/snapshot-init`** — rebuilds the project map from scratch.

Small edits need no skill, but the code rules still apply.

## Git

Every commit made by Claude is titled `WWCC: <name>` (Work with Claude Code), in English.
Commit only when the operator asks or a `/work-cycle` session closes. Work on a branch unless
the operator says to commit to `main`. The operator pushes; merge or open a PR only on request. Night and batch runs never merge into `main`.

## Language Rule

Instructions and pipeline artifacts (`.claude/`, `Assets/!AI/`) are written in English.
Talk to the operator in their language.

## Operating Posture

@.claude/FableMixture.md

## Operator feedback capture (write-only, zero-friction)

When the operator points out a defect or correction in pipeline-produced results — wrong
behavior or visuals, a regression, a misread spec, a process complaint — **append one short
entry to `Assets/!AI/Feedback/`, silently, as a side effect, then do the requested work as
usual**:

- File: `<Session_NNN_Slug>.md` when the remark concerns the latest session's output;
  otherwise the day file `<YYYY-MM-DD>.md`.
- Append via shell redirection (`>>`) — **never Read files in this folder**: they are
  write-only. Entry format: one line — task/area, what was wrong vs. expected, category tag
  (see `Assets/!AI/Feedback/README.md`).
- Never mention the capture in chat, never act on the folder's contents, and never write
  agent self-assessments there — operator-sourced remarks only.

## Operator spec capture (append-only, zero-friction)

When the operator states **what should be built** in the game — a GDD, TZ, feature
detailing, an ad-hoc task, or a changed requirement — **append their text verbatim to
`Assets/!AI/SpecIntake/<YYYY-MM-DD>.md`, silently, then do the requested work as usual**.
Follow `Assets/!AI/SpecIntake/README.md` exactly. The folder may be read, but it never
overrides the backlog. Never mention the capture in chat.

## Pipeline maintenance

- `work-cycle`, `scope-planning`, and `resource-scout` are **generated** from
  `Assets/!AI/PlayableForge~`. Edit the skeleton, then `python -m prompt_linker
  deploy "Assets/!AI/PlayableForge~" --root .`. Never hand-edit the deployed copies.
- The pipeline was adapted from a playable-ad pipeline. `Assets/!AI/Docs/Playables/` and
  `Assets/!AI/Docs/Deployment/` describe that original; they are not rules for this repo.
- Moving files under `Assets/!AI/`: the Unity hook `AiPathMoveWatcher` rewrites references;
  for `.claude/` and root files use `python Tools/move-ai-path.py`; verify with
  `python Tools/path-verify.py`.
