---
name: snapshot-init
description: Creates ProjectSnapshot.yaml from scratch by investigating the current project state. Run once at project start or when the snapshot needs a full rebuild. Trigger with /snapshot-init or "создать снепшот", "инициализировать снепшот".
---

# Skill: /snapshot-init

## Goal

Investigate the current project and distill its state into `Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml`. The snapshot must be accurate, compressed, and within the 200-line hard limit.

Format reference: `Assets/!AI/Specs/SnapshotSpec.md`

---

## Step 1 — Safety check

If `Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml` already exists — warn the user:
> ProjectSnapshot.yaml already exists. This will overwrite it completely. Continue?

Wait for confirmation before proceeding. (Routine updates are made in place by `/work-cycle` and `/game-feature`; this skill is for a
full rebuild. Carry over `gotchas` that still hold.)

---

## Step 2 — Investigate the project

Read the following sources. Do not load everything — read selectively and compress as you
go. The snapshot is the map of the owner's architecture: systems, services, wiring, gotchas.

**Structure & patterns:**
- Top-level folder structure under `Assets/Scripts/` (or the base's equivalent)
- Zenject scopes: ProjectContext, scene installers, prefab GameObjectContexts — what each binds
- Scene flow, save keys, naming and folder patterns

**Key systems:**
- Scan the scripts root for top-level directories — each is likely a system
- For each significant system: read 1–2 key files to understand its pattern and location
- Focus on systems that recur across tasks (spawning, UI, input, progression, etc.)

**Dependencies:**
- `Packages/manifest.json` — extract package names and versions
- Filter to non-Unity packages (exclude `com.unity.*` unless architectural significance)

Convention rules live in `Assets/!AI/CodeConvention/GameConventions.md`, read
separately before coding — never duplicate their content in the snapshot. Never load
`Assets/!AI/CodeConvention/Linter/` (machine-enforced lint config; CLAUDE.md rule).

---

## Step 3 — Get git hash

Run `git rev-parse --short HEAD` to get the current commit hash. If the project is not under git (no repo / git unavailable), set `git_hash: <undefined>` — freshness is then judged by `meta.updated_at` alone.

---

## Step 4 — Distill and write

Write `Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml` using this structure:

```yaml
meta:
  updated_at: "YYYY-MM-DD"
  git_hash: "<short hash>"

architecture:
  pattern: "<overall pattern, e.g. Zenject DI, MVC-like>"
  key_constraints:
    - "<constraint 1>"
    - "<constraint 2>"

key_systems:
  SystemName:
    location: "Assets/Scripts/..."
    pattern: "<pattern used>"
    notes: "<one line if needed, omit if obvious>"

wiring:
  project_context: "<installers>"
  scene_contexts:
    SceneName: "<installers and flow>"

gotchas:
  - "<trap>"

dependencies:
  - name: "<package>"
    version: "<version>"
```

**Rules while writing:**
- `key_systems`: only systems relevant to the majority of tasks. Omit trivial utilities.
- `architecture.key_constraints`: **project-specific discovered facts only** — things an agent cannot derive from the convention file. Good candidates: Unity version bugs, asmdef gotchas, env constraints, base-specific contracts ("the hub must init before scene X", "asmdef refs must be GUID-only"). Bad candidates: rules already stated in `GameConventions.md` — those are read separately.
- `dependencies`: only non-trivial packages. Skip `com.unity.ugui`, `com.unity.mathematics` etc. unless there's a specific constraint.
- One `notes` line per system max — if more is needed, the system needs its own Memory entry instead.

---

## Step 5 — Validate size limit

Count lines in the written file.

- **≤ 200 lines** → proceed
- **> 200 lines** → compress: shorten notes, merge similar systems, remove low-value entries. Re-check. Do not save until under limit.

---

## Step 6 — Ensure directory exists

Create `Assets/!AI/AgentOps/Shared/` if it does not exist.

---

## Step 7 — Confirm

Report to user:
- Lines written (e.g. "147 / 200")
- Systems captured
- Dependencies listed
- Any areas skipped due to space
