# Scope-Planning Analysis for Playable Mode

> Context document (Phase 1 of the track — see `README.md`). Analyzes the current
> `/scope-planning` skill against playable conditions and records the agreed design.
> Owner's field experience with the current pipeline: backlog intake itself worked well —
> the changes below are adaptations, not a rebuild.

Backlog role (from `WorkCycleAnalysis.md §3`): central work intake, up to ~100 tasks per
playable, requirements arriving incrementally. Governing KPI: **speed toward task
completion** — every intake-time ceremony is paid in operator time.

---

## 1. Cuts

- **Test cost in sizing** (current step 3 "Include test cost", `TestingPolicy.yaml`) —
  dies with the testing vertical. Size = code only.
- **Canonical tag ceremony** (`SubsystemTags.yaml` vocabulary, off-list ban, canon
  extension protocol) — existed for mechanical MemoryScout routing, which is cut. Tags
  stay but **free-form**: they now serve only task grouping and, later, dividing agents by
  subsystem in concurrent mode.
- **Refactor isolation** — playables have no refactor sessions.
- **Multi-round confirmations** (separate waits for dependencies, then order, then
  "re-confirm until approved") — collapsed into **one confirmation of the whole plan**.

## 2. Intake discipline: no legacy-debt tasks

**Decided by owner (from field experience).** Intake neither accepts nor generates tasks
about tech debt or bugs found in the legacy base that do not affect the current tasks.
This is `WorkCycleAnalysis.md §6` (do not report inherited problems) lifted to the
intake level.

## 3. Inversion: "also consider" becomes "consider cutting/faking"

Current intake expands tasks ("did you forget sub-tasks?") — scope inflation. Playable
reflex is the opposite: for each task, ask **"what is the cheapest version that still
sells the mechanic?"** Everything invisible in the ~30-second ad scenario is fakeable:
pseudo-physics, pseudo-AI, a counter instead of a simulation.

### Simplification protocol (agreed with owner)

Simplification is a **product decision** (what the ad viewer sees), so the AI never
simplifies silently — but asking about everything kills the tempo KPI. The balance:

1. **Trigger threshold.** Propose only when the gap is significant: the cheap version
   drops the task at least one size grade (M→S or more) **and** the difference is
   invisible or tolerable in the ad scenario. Minor "could be simpler" stays unsaid.
2. **Format** — prose trade-off with a recommendation, inline in the detailing dialogue
   (no separate confirmation rounds):
   - *As stated:* honest hook-swing physics — M.
   - *Cheap version:* sine wave on transform — XS.
   - *We pay with:* slightly rubbery motion on very fast swipes; invisible in a 30s run.
   - *Recommendation:* fake it.
   The operator answers yes / no / their own variant in the flow.
3. **The verdict is recorded in the task and is binding.** The task's `Notes:` carries the
   decision ("fake: sine-based, per operator" or "operator: do it honestly, do not
   simplify"). Executing sessions must not re-litigate it — a fake is never "improved"
   back into an honest implementation, and a rejected simplification is never proposed
   again (neither at intake nor in-session). Task wording determines the result, so the
   outcome of this negotiation lives in the task wording.
4. **Default on operator silence** (e.g. only part of the proposals answered): execute
   **as stated**, not as proposed — a simplification applies only on an explicit yes.

## 4. Two intake modes: draft and detailing

**Owner requirement**, mapped onto task status:

- **Mode 1 — general spec (TZ).** The operator gives a whole-playable description without
  details. The skill parses it into a **draft backlog**: coarse tasks with status
  `draft`. A draft is a map of future work; **work-cycle never picks drafts**.
- **Mode 2 — detailing.** Later the operator brings specifics for a feature. The skill
  finds the matching draft(s), refines/splits them into executable tasks, and flips them
  to `todo`. Only `todo` reaches sessions.

What this buys: the full playable map (order, dependencies — over drafts) exists from day
one, while sessions only ever run on genuinely specified work. Incremental requirements
become the normal mode, not an exception. Side benefit: a draft that detailing never
reached is a cancelled feature at zero cost.

## 5. Resource association: separate skill `/resource-scout`

**Decided with owner.** Finding assets/prefabs associated with a task is done **neither at
backlog-writing time nor inside the work session**, but as a **batch pass between
detailing and execution**, and it lives in its **own skill** (working name
`/resource-scout`), not inside scope-planning:

- **Different nature** — scope-planning modes are operator dialogue; the resource pass is
  a mechanical no-dialogue batch.
- **Different model tier** — dialogue needs a strong model; the scan runs on **sonnet**
  (owner decision — task↔asset matching needs similarity/fitness judgment, haiku would
  miss; no intake context is dragged along).
- **Different triggers** — auto-spawned by scope-planning after detailing (over the
  freshly-`todo` batch); manually re-runnable (e.g. new assets added to the base);
  callable as an in-session fallback when a task has no resource section.
- **Container for reuse discovery** — the deferred reuse-search design
  (`WorkCycleAnalysis.md §9.1`) will define *how* to search; this skill is where that
  design lands, evolving without touching scope-planning.

Output: a neighboring file **`Backlog.Resources.md`** — per task, the associated base
assets ("T012 → prefab `Legacy/Zombie.prefab`, controller `WaveSpawner.cs`, sprites in
`UI/Buttons/`"). A session starting a task reads its section and only verifies instead of
searching. The cache does not go stale: the asset base is static during a playable.
Optional side benefit: resource availability refines task size (a task with a ready
prefab is XS; without — M).

Timing rationale: not at intake (operator waits — tempo KPI; and searching for a draft is
premature, detailing will change the task), not in-session (execution budget; per-task
searches across ~100 tasks never amortize — one batch over 10 fresh `todo` tasks scans
the base once).

### Operator review of visual finds (agreed with owner)

Finds split into two categories with different review rules — same product-vs-engineering
line as the simplification protocol:

- **Technical resources** (scripts, controllers, systems) — recorded into
  `Backlog.Resources.md` silently; an engineering choice, never shown. A wrong pick costs
  an internal rework, not the ad.
- **Visual assets** (prefabs, sprites, textures, animations, sound) — what appears *in
  the ad frame* is a product decision, so they are **presented to the operator** as one
  compact batch at the end of a scout run, grouped per task: sprites/textures shown as
  images (directly readable), prefabs/animations as name + a one-line "what it is".
  Prefab scene-screenshots are a possible v2, not in v1.

Review semantics — advisory, not a gate:

- **Silence = accepted.** Deliberately the opposite default from the simplification
  protocol ("as stated" on silence): a simplification changes the product, while an asset
  pick is a cheap-to-swap starting hypothesis; default-blocking here would tax every run.
- **An operator's correction is binding** ("for T012 use Zombie_v2, drop those buttons")
  — written into `Backlog.Resources.md` marked `operator`, and sessions do not
  re-litigate it, same as `Notes:` simplification verdicts.
- Sessions are not blocked on review — they start on scout picks unless/until overridden.

## 6. What stays as-is

Accept-every-task (never reject), running list as source of truth, sequential IDs
continued across `Backlog.md` + `Backlog.Archive.md`, append-only intake, dependency
analysis, grouping by (now free-form) subsystem tags, topological order. With ~100 tasks
per playable, dependency analysis and grouping are where the skill genuinely earns its
keep.
