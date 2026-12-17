# Backlog — Rules & Format

> **Role:** **canonical** for the backlog task format — `scope-planning` points here. Archival / lifecycle rules it describes **mirror** `work-cycle/SKILL.md` Phase 4a. See [README](../Docs/README.md).
> _Last reviewed: 2026-06-08._

## File Location

`Assets/!AI/AgentOps/Backlog.md`

---

## Task Format

```markdown
## T001 — Add Enemy AI System
`feature` `M` `high` `todo` · EnemyAI, Spawner · depends: — · session: —

Enemy needs a state machine with patrol/chase/attack states. Integrate with WaveManager.

**Notes:** Keep simple for MVP, full behavior tree in v2.

---
```

### Tag line fields

| Field | Values |
|---|---|
| `type` | `feature` \| `bugfix` \| `refactor` \| `chore` \| `performance` |
| `size` | `XS` \| `S` \| `M` \| `L` \| `XL` \| `~` or unset → treated as `L` |
| `priority` | `high` \| `medium` \| `low` |
| `status` | `todo` \| `in_progress` \| `done` \| `blocked` \| `deferred` \| `draft` (see Drafts and Resources) |
| subsystems | comma-separated system names |
| `depends` | comma-separated task IDs, or `—` |
| `session` | session folder name when taken, or `—` |
| `found` | session folder where the AI agent discovered this bug mid-session (e.g. `Session_004_Combat`), or omitted. Present ⇒ agent-found during execution |

### Notes field

Free-form meta information not part of the task description itself — constraints, team decisions, deferral reasons, follow-up reminders. Updated throughout the task lifecycle.

---

## Size Estimation

`size` grades the shape of a task: `XS` trivial change, 1 file · `S` small fix/feature, 1–3 files · `M` moderate, 3–7 files, planning needed · `L` large, multiple systems · `XL` a whole-session piece. Unset or `~` reads as `L`. Deliberate sizing is the job of the `scope-planning` skill — detailing grades tasks (`XL` never ships as `todo` — detailing splits it), and its cheap-version pass must save at least one grade (e.g. M→S); the agent never self-estimates during a session. Sessions consume `size` as a static batch heuristic only: work-cycle sums size points (`work_cycle.size_points` in `Assets/!AI/Settings/PipelineSettings.yaml`, point↔token mapping in that file's comments) against `session_point_cap`, coherence first — the former runtime token-budget machinery stays cut by design.

---

## Analysis on Backlog Creation (scope-planning skill)

When the backlog is created or updated, the scope-planning skill performs:

1. **Grouping** — tasks sharing `subsystem` overlap are suggested as a group (same session candidate). Agent assigns a `group` tag; user can override.

2. **Refactor clustering** — all `type: refactor` tasks sharing a `subsystem` are automatically grouped together under the refactoring isolation rule.

3. **Dependency analysis** — agent reads task descriptions and proposes `depends` relationships. User confirms before writing.

4. **Topological sort** — the backlog is ordered by dependencies and priority so the recommended execution order is visible top-to-bottom.

---

## Session Assignment

When a task is taken into a session, its `session` field is updated with the session folder name (e.g. `Session_003_EnemyAI`). This allows reading the full backlog to understand what is in progress without opening session folders.

---

## Completion & Archival

`Backlog.md` holds **only active tasks** (`todo` / `in_progress` / `blocked` / `deferred`). It is the hot file, loaded every session, so it must not accumulate history.

When a task is completed, work-cycle (Phase 4a) **moves** it out of `Backlog.md` into `Assets/!AI/AgentOps/Backlog.Archive.md`, compressed to a single line:

```markdown
## Done
- T001 — Create ISaveManager interface · SaveManager · Session_001_save-manager
```

- The full task block is **removed** from `Backlog.md` — no `done` blocks linger there. (The `done` status value still exists for the brief in-session window before archival.)
- Full detail is **not** duplicated: it lives in the referenced `Session_NNN/Session.md`.
- A `depends` reference whose blocker is **absent** from `Backlog.md` is treated as resolved (the blocker was archived = done). The archive is not loaded to verify this.
- ID continuity: `scope-planning` derives the next ID from the **max across both** `Backlog.md` and `Backlog.Archive.md`, never from `Backlog.md` alone.

---

## Drafts and Resources

- **`status: draft`** — a coarse feature from a GDD or TZ. Never executable: detailing in
  `/scope-planning` refines it and flips it to `todo`.
- **`Backlog.Resources.md`** (same folder) — one `## TNNN` section per task with matching
  project assets, written by `/resource-scout` or inline at detailing. Lines marked
  `(operator)` are binding.
- System tags are free-form; they serve grouping.

## Agent-Discovered Bugs

When the agent finds a bug **while executing a session** and records it in the backlog, it adds the bug as a normal `bugfix` task and sets `found: Session_NNN` to the session that discovered it.

- `found:` marks the task as **discovered by the AI agent during execution** — distinct from `session:`, which records where the bug is later worked (often a different, future session).
- The bug itself stays in the backlog as operational state. Any reusable gotcha the fix uncovered goes to `gotchas` in ProjectSnapshot.yaml — not duplicated in the backlog.

Example:

```markdown
## T042 — Fix null ref in WaveManager on scene reload
`bugfix` `S` `medium` `todo` · WaveManager · depends: — · session: — · found: Session_004_Combat

NRE thrown when reloading the arena scene mid-wave; spawner keeps a stale reference.
```
