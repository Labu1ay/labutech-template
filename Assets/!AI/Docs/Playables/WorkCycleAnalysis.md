# Work-Cycle Analysis for Playable Mode

> Context document (Phase 1 of the track — see `README.md`). Analyzes the current
> `/work-cycle` skill block by block against playable conditions and records the owner's
> decisions. This is a requirements source for the future playable-mode work-cycle, not an
> implementation spec.

Playable conditions (from `README.md`): ~8 working days, zero maintenance afterwards, messy
inherited base that must not be repaired, speed is the dominant requirement.

Verdicts: **CUT** (removed entirely), **KEEP** (survives, possibly slimmed), **INVERT**
(the practice survives but its direction flips), **DEFER** (decide later).

---

## 1. Testing vertical — CUT, replaced by a smoke run

**Decided by owner.**

Everything in the current skill that exists to catch regressions over long-term change goes
away: test-checkpoint classification in the plan (`must`/`nice`/`exempt`), exact-test-name
contracts, `playmode` flags, `TestingPolicy.yaml` consumption, Phase 3.5 (test-gate
sub-agent), Phase 3.6 (repair loop), quarantine bookkeeping, `runtime_unverified`
escalation, and **`TestBacklog.md` (the nice-to-have reservoir) — explicitly not needed**.

What replaces it: **compile-clean + a smoke run of the level** ("the playable launches and
plays"). One check instead of two phases. The exact mechanics of the smoke run (automated
vs. assisted, what counts as pass) are still open — see §8.

Rationale: unit tests pay back during maintenance and requirement churn; a playable has
neither. The only failure class worth automating against is same-day breakage, and the
smoke run covers it.

### 1a. Within-session feedback — the second function of tests, and its replacement

**Decided by owner.** Tests serve two distinct functions: regression protection over time
(cut above — no future to protect) and an **execution-feedback loop for the AI within the
session** — an executable oracle that catches the agent's own logic bugs before "done".
The second function does not depend on the 8-day horizon and is real. It was weighed
deliberately, not cut by association:

- In a playable, the dominant error class is "the level does not play right" (input,
  animation, timing, spawns, game feel) — invisible to unit tests, visible to a smoke run.
  The purely-logical slice unit tests would cover (score, win condition) is small.
- The inherited base (singletons, event bus, no seams) makes each unit test cost a
  refactor first — exactly the negative-value work playable mode forbids.
- The artifact is visual and gets human-played daily by the nature of the process, so the
  no-tests bug-escape window is bounded by days, not weeks.

Resolution — buy the feedback cheaper, in the shape that matches the artifact:

1. **Ephemeral self-check tests, at the agent's discretion.** For pure logic in the new
   core only (wave math, scoring, win condition). No naming contracts, no policy, no gate,
   no backlog entry; may be deleted after passing. A working tool of the agent, like a
   debug log — not a project artifact.
2. **An informative smoke run as the primary feedback channel.** Runtime asserts and log
   lines at the key points of the new core; the agent reads them after the run. This is
   execution feedback layered on top of the messy base without repairing it, and it covers
   the error class that actually matters.

## 2. Session.md and resume machinery — KEEP, with two hard requirements

**Decided by owner.** Session tracking survives, slimmed but not gutted, because of two
forward-looking constraints:

1. **Concurrent mode must stay possible.** The owner's vision for playables includes
   several agents working on one repo in parallel (separate working copies) to compress the
   calendar. `Session.md` (or its successor) must keep whatever structure that option
   needs — per-session identity, task claiming, a mode stamp. Do not simplify it into a
   shape that closes this door.
2. **Resume of an interrupted session must work.** Interruptions are frequent in practice
   (e.g. network drops and the LLM stops responding mid-session). Starting on top of a
   half-finished session must remain a supported, reliable path.

What can still be slimmed: the ceremony around the session folder (multiple hot/cold files,
orphan-reconciliation subtleties, `resume:used` instrumentation) — as long as the two
requirements above hold.

## 3. Backlog — KEEP, central to the workflow

**Decided by owner.** The backlog stays as the primary work intake, unsimplified in role:

- A single playable can carry **up to ~100 tasks**.
- Requirements arrive **incrementally** — first one part of the mechanic, then another —
  and the backlog is what absorbs that flow between sessions.

What goes: refactoring-isolation composition rule (playables have no refactor sessions) and
likely the size/budget arithmetic in its current form. What stays: the task list itself,
statuses, dependency ordering, and the session→backlog linkage.

`TestBacklog.md` does **not** survive (see §1) — it is a testing-vertical artifact, not a
work-intake one.

## 4. Memory — restructured into two functions, hierarchy flattened

**Decided by owner**, split into two distinct concerns:

### 4a. Reuse discovery (prefab/template search) — DEFER

Finding what already exists in the inherited base and past playables (prefabs, templates,
controllers, assets) so it can be adapted instead of rebuilt. This is potentially the most
valuable capability of the whole playable mode, but **its design is explicitly postponed**
— to be worked out separately, later in this track.

### 4b. In-flight session memory — KEEP, flattened to two content kinds

Even in an 8-day project, knowledge accumulates across sessions and must not be lost:

1. **Gotchas and environment constraints.** "Doing X does not work here because Y",
   "plugin Z is installed — use it and only through this path". Hard-won facts about the
   inherited base and toolchain that would otherwise be re-discovered every session.
2. **The intent of the new core.** Every playable has a newly written part — the core of
   this specific playable — living inside a legacy environment. Its *design intent* (what
   it is, how it is meant to be used and extended during these 8 days) must persist between
   sessions. Key dynamic the pipeline should support: **as the playable nears completion,
   attention shifts away from re-reading the legacy surroundings and toward the
   accumulated intent of the new core.** Early sessions explore the base; late sessions
   should mostly consult the core-intent record and touch legacy only at the edges.

What goes from the current 5-level memory hierarchy: detailed per-session narratives
(TaskSummaries — "exactly what was done in the session" is excess here), RawTrace, and the
consolidation machinery sized for a months-long corpus. The playable corpus is small and
short-lived; two flat records (gotchas + core intent) likely suffice. MemoryScout as a
routed sub-agent with an index is oversized for this; the lookup can be direct.

## 5. Telemetry and governance — CUT

**Decided by owner.** MetaLedger lines at close, `resume:used/unused` and `memsrc`
instrumentation, `/meta-roi-audit` substrate, the audit phase (4d), Snapshot Proposal
schema flowing into `/integrate`. All of it optimizes the pipeline over a horizon of
months; an 8-day project has nobody left to read it.

(Note on the snapshot: see §5a — a playable-specific snapshot survives; the cut here is the
Snapshot **Proposal**/`integrate` machinery, not the idea of a project map.)

## 5a. Snapshot — transitional dual-snapshot plan

**Decided by owner.** A snapshot that describes the repo's structure and its load-bearing
warts (which singletons exist, how the repo is laid out) **has real value at the start of
playable work** — it is exactly what a fresh session needs before touching the inherited
base. Plan:

1. **For now, keep maintaining the main `ProjectSnapshot.yaml`** as-is.
2. **Introduce a separate Playable snapshot** and wire it into the session flow.
3. ~~Later, switch the main snapshot off~~ — **superseded**: the design keeps the
   ProjectSnapshot alive as a rarely-maintained base map (read on fallthrough, updated by
   a between-playables harvest); only the Snapshot-Proposal/`integrate` machinery dies.

**Design worked out and agreed — see `SnapshotDesign.md`.** Key points: the
PlayableSnapshot is a demand-driven cache of the base (facts migrate on use, with
provenance), the reading rule makes the base→playable attention gradient emergent, and it
**absorbs §4b's core-intent record** — one file, three sections (Core Intent / Base
Contacts / Gotchas), updated by a dedicated "Update PlayableSnapshot" plan step in every
session.

## 6. Conventions — INVERT (from earlier analysis, direction agreed)

Current: load four convention files, re-anchor before each file, lint-autofix at the gate.
Playable mode: **mimic the surrounding code**, whatever its style. Singleton next door →
use the singleton. Inherited subscription leaks → do not fix. Only conventions that catch
same-day breakage (e.g. Unity fake-null crashes) survive as active rules. Inherited bugs
are fixed **only when they block the current task**; otherwise they are not fixed and not
reported.

## 7. Surviving support pieces (from earlier analysis)

- **Planning** — survives inline and light; no opus planning sub-agent, no test-checkpoint
  contract in the plan. A 5-step plan does not need a separate context.
- **Compile gate** — survives (same-day breakage protection).
- **Texture/asset generation** — survives and likely grows in importance (playables need
  assets fast); its review bookkeeping can be simplified.
- **Git stage** — survives, likely simplified (whether the PR ceremony stays is open).
- **Auto mode** — becomes the default posture; manual plan confirmation is friction against
  the dominant requirement.

## 8. Resolved design decisions (formerly open questions)

1. **Smoke run mechanics — DECIDED.** Minimal automation over the existing Unity MCP, no
   new infrastructure: the agent enters Play Mode on the level scene, lets it run for N
   seconds, exits, reads the console. The new core emits log markers at key points
   (`[SMOKE] level loaded`, `[SMOKE] wave spawned`, …). **Pass = zero exceptions + all
   expected markers present.** Input simulation (a bot playing the level) is a potential
   v2, not in v1 — most playables have autonomous logic (waves, spawns, timers) that
   yields signal without input. Human play-checking remains a natural part of the process,
   not a pipeline gate.
2. **Session.md minimal shape — DECIDED.** One `Session.md` per session, **no `Local/`
   folder** (Resume.md and Notebook.md die). Contents: metadata (tasks, status, mode
   stamp — the concurrent-mode anchor), the plan with per-step statuses (**the step
   statuses are the resume point**), a short execution log for deviations. Task claiming
   for concurrent mode stays on the backlog side (`session:` field). Orphan
   reconciliation collapses to one rule: all steps completed → finish the close;
   otherwise → resume from the first unfinished step.
3. **Git flow — INTERIM.** For now: direct commits to the playable's development branch,
   no PR/review ceremony. To be revisited when the concurrent-mode design is worked out
   (parallel agents will need per-session branch isolation and a merge rule).
4. **Snapshot — DECIDED** (transitional dual-snapshot plan, see §5a).

## 9. Still open

1. ~~Reuse discovery design~~ — **resolved, see `ReuseDiscoveryDesign.md`** (inventory at
   playable start + resource-scout matching + donor selection + copy-and-strip adoption).
2. **Concurrent mode design** — parallel agents in separate working copies: branch
   isolation, merge rule, and the final git flow (§8.3); also how the PlayableSnapshot
   doubles as the inter-agent sync channel. **Deferred by owner (2026-08-02):** first
   validate the single-agent playable mode against the speed/quality KPI in real
   conditions; parallelization comes after that as the next acceleration step. Designs
   above must merely keep the door open (Session.md mode stamp, backlog task claiming).
3. **Texture-gen simplification** — the skill survives (`§7`) but its review bookkeeping
   was never re-examined for playable mode. **Deferred by owner (2026-08-02):** revisit
   after the main speed KPI shows improvement.

(Formerly item 3 — Playable snapshot shape — is resolved: see `SnapshotDesign.md`.)
