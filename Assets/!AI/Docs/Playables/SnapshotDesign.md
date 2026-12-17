# Playable Snapshot Design — Demand-Driven Cache over the Base

> Context document (Phase 1 of the track — see `README.md`). Design agreed with the owner
> on 2026-08-02. Supersedes the transitional plan in `WorkCycleAnalysis.md §5a` step 3
> (see "Relation to the main snapshot" below).

## Problem

At the start of a playable there is no playable-specific knowledge — sessions must lean on
the **ProjectSnapshot** (the map of the inherited base: singletons, repo layout, legacy
systems). By the end, sessions should lean on the **PlayableSnapshot** (the new core and
the slice of the base this playable actually touches) and stop re-reading the legacy
terrain. The transition must be smooth, and base facts that proved necessary during
production must migrate into the playable's own record.

## Core idea: migration on use, gradient by fallthrough

**The PlayableSnapshot is a cache of the base, populated by demand — built for future
sessions.** No upfront copying, no scheduled phase switch.

### Two artifacts, two lifecycles

| | ProjectSnapshot | PlayableSnapshot |
|---|---|---|
| Scope | shared base / repo | one playable |
| Born | once per repo | empty, at playable kickoff |
| Dies | outlives playables | with the playable |
| Changes | rarely, between playables | every session |
| Role during production | read-only reference | living working record |

### Migration rule

**If a session used a base fact, the fact is written into the PlayableSnapshot at that
moment.** "Used" = it influenced code written or a decision made this session. No
importance judgment up front — importance is established retroactively by the act of use.
Facts come from two sources, tagged with provenance:

- `src: project-snapshot` — read in the ProjectSnapshot and relied upon;
- `src: code` — discovered by reading legacy code (absent from the ProjectSnapshot).

### Reading rule (this is what creates the gradient)

Every session: **read the PlayableSnapshot first (always — it is small); open the
ProjectSnapshot only when the task touches ground the PlayableSnapshot does not yet
cover** (by sections, not whole).

- Day 1: PlayableSnapshot is empty → everything falls through to the ProjectSnapshot.
- Day 6: a typical task lands inside the accumulated slice → the big snapshot never opens.

The start-on-base / end-on-playable transition is **emergent** — nobody decides when to
switch; the fallthrough rate decays as the cache fills.

## One file, three sections

The PlayableSnapshot absorbs the core-intent record (`WorkCycleAnalysis.md §4b`) — all
three content kinds grow by the same "used → recorded" reflex and are read together at
session start, so they live in **one file**:

```markdown
# PlayableSnapshot — <playable name>

## Core Intent
# What the new core is, how it is meant to be used and extended during these 8 days.

## Base Contacts
# The used slice of the inherited base. One line per fact, with provenance.
# - Spawning is driven by legacy SpawnManager singleton; extend, don't replace. src: project-snapshot
# - Level end fires via GameEvents bus, event "win". src: code

## Gotchas
# Hard-won environment constraints.
# - Plugin X is installed — use it and only via path Y.
# - Doing Z does not work here because W.
```

In concurrent mode this same file is the inter-agent sync channel
(`WorkCycleAnalysis.md §9.2`) — one more reason it is a single document.

## Session integration

1. **Session start** — read the PlayableSnapshot; consult ProjectSnapshot sections only on
   fallthrough (see reading rule).
2. **During execution** — the "used a base fact → one line into Base Contacts" reflex,
   same reflex as recording gotchas.
3. **Dedicated plan step (owner decision).** Every session plan carries an explicit step —
   **"Update PlayableSnapshot"** — that flushes the session's used-base-knowledge, gotchas,
   and core-intent changes into the file. Rationale: the PlayableSnapshot is a **cache for
   future sessions**, so filling it is first-class work, not bookkeeping — a plan step has
   a status, is covered by resume, and cannot be skipped silently. The in-flight reflex
   (point 2) remains encouraged; the step is the guarantee.

## Between playables: harvesting upstream

When a playable dies, a cheap ritual over its PlayableSnapshot: walk the `src: code` facts
and decide which to promote into the ProjectSnapshot. The base map improves as a
by-product of production, with no dedicated maintenance work. Signal: a fact that migrates
in *every* playable is an obvious candidate for the ProjectSnapshot's top.

## Relation to the main snapshot (supersedes §5a step 3)

The earlier plan said "later, switch the main snapshot off". Under this design the
ProjectSnapshot is **not switched off** — it is *demoted*: from an actively maintained
session artifact to a rarely-touched base map, read on fallthrough and updated only by the
between-playables harvest. What does disappear is the main pipeline's snapshot machinery
(Snapshot Proposal / `integrate` flow) — consistent with `WorkCycleAnalysis.md §5`.

## Hygiene and size control (hardened 2026-08-09, after the fd_playable_NEW retro-audit)

The original size story — "natural bound: 8 days × only-the-used-slice, soft cap ~2k
tokens" — did not survive contact with production. In the first full run the file hit
**331 KB / 2,518 lines**: ~42% of its bytes were per-session "UPDATED SESSION_NNN"
journals (duplicate-by-genre of Session.md), supersede was done by strikethrough layered
over retained stale text (one fact carried three layers; one contradiction went
unmarked), hundreds of cached scene measurements rotted within days, and Gotchas grew
multi-hundred-line incident reports with duplicates. The write-on-use reflex had no
matching merge/delete obligation — so it accreted.

The contract now embedded in the artifact's header (template:
`Assets/!AI/Playable/Templates/PlayableSnapshot.md`) adds the missing half:

1. **Cache, not journal.** Entries are current facts, oracles, and mechanisms. Session
   narrative, marker traces, status, and verification evidence never enter — they have
   homes (Session.md, the backlog) and predict nothing.
2. **Supersede = rewrite in place.** A corrected fact replaces the stale text where it
   stands; strikethrough-and-append is banned.
3. **Methods over measurements.** Volatile scene numbers are cited "as of Session_NNN"
   or replaced by the measuring method — the oracle is durable, the number is a lead.
4. **Gotcha discipline.** One entry per trap, ≤5 lines, extended rather than twinned;
   incident stories stay in the session record.
5. **Soft cap ~8 KB per section, consolidation on breach** — the session's
   Update-PlayableSnapshot step merges and prunes *before* appending to a bursting
   section; work-cycle's close checks the contract held.

What the run validated and this design keeps unchanged: the `src:` provenance
discipline, the three-section shape, demand-driven migration, and the fallthrough
reading rule — the parts of the file that honored the contract were also the parts
sessions demonstrably reused.
