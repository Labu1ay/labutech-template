# Operator Flow — Process Cohesion for Playable Mode

> Context document (Phase 1 of the track — see `README.md`), closing the phase. Wires all
> designed processes into one smooth operator journey. Driving requirement (owner): **no
> human-factor seams** — nothing may depend on the operator remembering to run or answer
> something; a forgotten step must never silently degrade output quality.

## Three cohesion mechanisms

### 1. Playable state file + self-routing skills

A small `PlayableState.yaml` (location decided at implementation; possibly the
PlayableSnapshot header) records the lifecycle stage and checkpoints: inventory built?
donor chosen? TZ ingested? Every skill reads it on entry and **pulls in its own missing
prerequisites**: if `/work-cycle` starts and the AssetInventory does not exist, the skill
says so and builds it (or offers to in one keystroke) — it never silently proceeds in a
degraded configuration. Ordering is machine-enforced, not memory-enforced.

### 2. Minimal operator verb set — one verb per moment of life

- **`/playable-start`** — kickoff as one action: donor entry (below), fork, pipeline
  reset, AssetInventory build, empty PlayableSnapshot, state file.
- **`/scope-planning`** — **detects its own mode**: state says no TZ yet + a long
  description arrives → TZ/draft mode; drafts exist + specifics arrive → detailing mode.
  The operator never chooses a mode.
- **`/work-cycle`** — sessions; all prerequisite checks inside. When it sees the backlog
  fully closed, it proposes `/playable-finish` itself (covers the one naturally
  forgettable verb).
- **`/playable-finish`** — wrap-up: harvest of `src: code` facts into the
  ProjectSnapshot/inventory (`SnapshotDesign.md`), final state stamp.

Everything else (resource-scout, snapshot updates, reset) is spawned by these verbs or by
state triggers — never typed from operator memory.

### 3. Safe-default principle (elevated to a rule)

Every seam where the operator may stay silent or forget to answer must have an explicitly
designed safe default. Existing instances: simplifications → "as stated"; visual finds →
"accepted"; prerequisites → "build it yourself, loudly". **No process may silently
degrade** — it either works at full quality or says loudly what is missing. Every new
seam added during implementation must declare its default.

## `/playable-start` in detail

### Donor entry — three modes

Donor choice is a **human decision** (operator + producer) — same product-decision line as
simplifications and visual review. The pipeline's job is to make trying candidates cheap,
or to get out of the way when the choice is already made:

1. **Shopping** (donor not yet known). Operator names candidate branches (or asks for
   suggestions given the TZ). The agent builds a **compact portrait of each candidate
   without checkout** (`git show branch:path` reads any file of any branch in place):
   what mechanic, key prefabs/systems, similarity/difference vs. the new TZ. Operator may
   drill into candidates ("how does that branch do spawning?") — iteration is cheap
   because it is reading, not switching. Humans decide → fork.
   Synergy: a candidate that previously went through this pipeline has its own
   PlayableSnapshot — a ready-made portrait (Core Intent describes exactly what that
   playable is). Each processed playable makes donor selection cheaper for the next.
2. **Exact branch** (owner-requested option). Operator states the donor precisely
   ("fork from `branch-X`") → no portraits, straight to fork → reset.
3. **Already on the right branch** (owner-requested option). Operator states the current
   checkout is the starting point → no switching; create the playable's working branch
   from HEAD (or stay on the current branch if the operator says to work directly in it)
   → reset.

All three converge on the same reset; entry differs, the clean workspace is identical.

### Pipeline reset — deterministic, policy-driven, idempotent

The donor branch may contain a pipeline-processed playable. Its residue is handled by a
**fixed per-artifact policy executed automatically as the first post-fork step** — never
by hand-cleanup (that would be a new human-factor seam):

| Donor artifact | Action | Why |
|---|---|---|
| PlayableSnapshot → Gotchas | **carry over** into the new one | facts about the base/plugins remain true |
| PlayableSnapshot → Core Intent + Base Contacts | **archive as the donor portrait** | on fork, the donor's new core becomes the new playable's legacy; its intent record is the best documentation of that newly inherited terrain — feeds the inventory and future Base Contacts |
| `Backlog.md` + `Backlog.Archive.md` | **reset to empty** | another playable's closed tasks; history stays in the donor branch's git |
| `Backlog.Resources.md` | **reset to empty** | bound to the donor's tasks |
| `Session_NNN/` folders | **delete** | dead weight |
| `PlayableState.yaml` | **recreate** | new lifecycle from zero |
| AssetInventory | **rebuild** (owner decision: built at every playable start) | donor's copy may serve as a cache to speed the rebuild, but truth is re-established |

Conceptual symmetry that makes the policy non-arbitrary: **at fork time, the donor's
"new core" becomes legacy** — so its Core Intent is not deleted but demoted to terrain
description, the same gesture as the ProjectSnapshot demotion in `SnapshotDesign.md`.

The operator's view of all this: "named the donor → got a clean workspace, with the
donor's gotchas carried over and its portrait at hand."

## Forget-point map (what each mechanism closes)

| Seam | Risk if forgotten | Closed by |
|---|---|---|
| Build inventory at start | scout matches against nothing — silent quality drop | `/playable-start` does it; `/work-cycle` prerequisite check backstops |
| Choose donor consciously | arbitrary base | donor entry modes in `/playable-start` |
| Clean donor's pipeline residue | stale backlog/snapshot poison the new playable | automatic reset policy |
| Pick the right scope-planning mode | TZ parsed as one task, or details lost | mode auto-detection from state |
| Run resource-scout after detailing | sessions search raw repo, budget burn | auto-spawn (`ScopePlanningAnalysis.md §5`) |
| Answer simplification proposals | wrong product shipped | safe default: as stated |
| Review visual finds | wrong assets in the ad | safe default: accepted; corrections binding |
| Update PlayableSnapshot in session | cache for future sessions starves | dedicated plan step (`SnapshotDesign.md`) |
| Run the finish/harvest | base map never improves | `/work-cycle` proposes finish when backlog closes |

## Operator's total surface

Four verbs and answering questions the pipeline asks at the right moment. Seams, ordering,
and prerequisites do not exist for the operator as objects of memory.
