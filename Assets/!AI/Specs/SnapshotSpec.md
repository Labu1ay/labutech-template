# ProjectSnapshot — Rules & Format

> **Role:** **canonical** for the snapshot file format & rules. It is the living map of the project: built by `/snapshot-init`, read before any code work, updated by whoever changes a system. See [README](../Docs/README.md).
> _Last reviewed: 2026-06-08._

## File Location

`Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml`

---

## Purpose

Distilled project state so an agent never has to re-scan the codebase. Loaded at session start. Contains only facts needed for the majority of tasks — not an architecture document.

---

## Hard Limits

- **Maximum 200 lines**
- **~3k tokens**

If a section grows beyond its share, the agent must compress it when writing — not just append.

---

## Format

```yaml
meta:
  updated_at: "2026-06-04"          # bare ISO-8601 date only — no annotations
  updated_note: "Session_001; +wiring section"   # optional free-text note
  git_hash: "a3f8c21"

architecture:
  pattern: "Zenject DI, MVC-like separation"
  key_constraints:
    - "..."

key_systems:
  EnemyAI:
    location: "Assets/Scripts/Systems/AI/"
    pattern: "State machine"
    notes: "..."

dependencies:
  - name: "Zenject"
    version: "9.2.0"
  - name: "UniTask"
    version: "2.5.0"
```

### Sections

| Section | Contents |
|---|---|
| `meta` | Freshness signal: `updated_at` (bare ISO date — no annotations; put notes in optional `updated_note`) and `git_hash` |
| `architecture` | Overall pattern, key constraints an agent must respect |
| `key_systems` | Where systems live, what pattern they use (per-system, vertical) |
| `wiring` | Cross-system relationships (horizontal): composition root, IInitializable order, event map, producers. Captures the call/init flow an agent would otherwise re-derive each session. |
| `gotchas` | Traps that would mislead the next session, one line each; removed when fixed |
| `dependencies` | External packages and versions |

**Conventions are not in the snapshot.** `Assets/!AI/CodeConvention/GameConventions.md` is read in full separately before coding.

**Open bugs are not in the snapshot.** They live in `Backlog.md` as `bugfix` tasks; a bug that
misleads whoever writes new code is also listed in `gotchas` until fixed.

---

## Freshness Rule

`meta.git_hash` records the commit when the snapshot was last valid. A change that adds or alters a system, binding, save key, or trap updates the snapshot in the
same piece of work. When the snapshot contradicts the code, trust the code and fix the entry.

If the project is not under git (no repo / git unavailable), set `git_hash: <undefined>`. In that case freshness is judged by `meta.updated_at` alone.

---

## Sectioned Reads

Agents read only the section relevant to their current task, not the full file. Section headers must remain stable to allow direct targeting.

---

## Skills

### `snapshot-init`
Creates ProjectSnapshot from scratch:
1. Reads project structure and key scripts.
2. Distills into snapshot format.
3. Validates the 200-line limit.

### `work-cycle`, `game-feature`
Update the affected entries in place. No history; the 200-line limit applies.
