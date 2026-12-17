# Playables — Pipeline Adaptation Track

> **Status:** Phase 2 (implementation) built 2026-08-02 — all eight inventory
> deliverables exist (built on the parked dual-mode branch, ported here); see
> **`Phase2Implementation.md`** for the decisions, artifact map, and judgment calls
> awaiting owner review. This branch carries the playable-only conversion on top.
> Not yet rehearsed against a real playable base; not merged.
>
> **Direction change (2026-08-02): playable-only.** The track target on this branch
> (`feature/playables_phase2_onlymode`) is a repo where the playable path is the **only**
> path — the full pipeline and all mode-switching machinery are **removed**, not kept
> inert. A complete dual-mode (switchable) build exists on
> `feature/playables_phase2_promptlinkermode`; it is **parked** — kept as the source of
> the playable artifacts to port (conventions, ruleset, skills, templates, export
> profile), no longer the target design. Statements below that assume dual-mode
> coexistence are superseded by `ArtifactsDisposition.md` (reworked for only-mode).
>
> Documents: `WorkCycleAnalysis.md` (work-cycle verdicts + resolved decisions),
> `ScopePlanningAnalysis.md` (intake modes, simplification protocol, /resource-scout),
> `SnapshotDesign.md` (PlayableSnapshot as demand-driven cache),
> `ReuseDiscoveryDesign.md` (AssetInventory, donor selection, copy-and-strip),
> `OperatorFlow.md` (process cohesion: verb set, state routing, safe defaults,
> donor entry + pipeline reset),
> `ConventionsAndLinterAnalysis.md` (survivor core, per-file verdicts, playable ruleset),
> `PlayableFastOptimization.md` (useful anti-patterns with 8-day cost models),
> `ArtifactsDisposition.md` (fate of every existing pipeline artifact under playable mode).
> Deferred until the speed KPI is validated: concurrent mode, texture-gen simplification
> (`WorkCycleAnalysis.md §9`).

This folder is the working space for adapting the AI pipeline to a specific class of projects —
**playables** (playable ads). This README is the entry point: it states the problem, the
constraints of the domain, and why the current pipeline is a poor fit as-is.

## What a Playable Is

A playable is a small interactive game — typically a single level — built to run as an
**advertisement**. Its purpose is user acquisition for another (full) game: the viewer plays a
short interactive teaser inside an ad network, then clicks through to install the advertised
game. The playable itself is a marketing asset, not a product.

## How Playable Development Differs from Normal Game Development

If normal game development is ~1000 steps, a playable is ~5 of those steps. The differences are
structural, not just quantitative:

1. **Very short lifecycle.** A playable is developed in roughly **8 working days** and then
   **never maintained again**. There is no live-ops, no evolving requirements, no future team
   reading this code. The code is effectively write-once, ship, abandon.

2. **Built on an inherited shared base.** Development starts from a common pool of code,
   prefabs, and assets accumulated from previous playables. Most often the starting point is a
   **fork of an existing similar playable**, which gets partially rewritten and extended. The
   work is "adapt and finish fast", not "design from scratch".

3. **Speed is the dominant requirement.** Time-to-done outweighs almost every other quality
   axis. Anything in the process that trades speed for long-term maintainability is trading
   away the one thing that matters for something that will never be needed.

## The Inherited Code Base Is Objectively Messy — and That Is Acceptable

The shared base was written by many engineers with no tech lead, so it has:

- Multiple conflicting code styles side by side.
- Anti-patterns as load-bearing structure: singletons, global event bus.
- Systemic hygiene violations: subscriptions without unsubscriptions, broken encapsulation, etc.
- A long tail of known bugs and non-working corner cases that **nobody will ever fix**, because
  they do not affect the specific ad scenario being shipped.

Crucially: this is not a code base awaiting cleanup. Refactoring it has **negative value** —
it burns the scarce resource (time) to improve an asset whose lifetime is days. The pipeline
must treat the mess as terrain to navigate, not as defects to report or repair.

## Why the Current Pipeline Fails Here

The current pipeline was built for long-lived projects with evolving requirements. Applied to a
playable, it fails in three ways:

1. **Too slow.** The pipeline's ceremony (conventions, architecture discipline, tests,
   memory/snapshot machinery, verification gates) is amortized over months of development. Over
   8 days it never pays back — it is pure overhead against the dominant requirement.

2. **Writes code for a future that will not happen.** It produces well-factored, extensible,
   tested code — value that materializes only during maintenance and requirement changes, both
   of which are absent by definition.

3. **Constantly triggers on the inherited base.** Convention checks, lint expectations, and
   review instincts fire on the pre-existing bad code and its bugs. Every such trigger is noise:
   the findings are real but irrelevant, and acting on them (or even reporting them) costs time
   and attention.

In short: the pipeline optimizes for the wrong objective function. Its engineering practices
exist to protect long-term development under changing requirements — the two conditions a
playable removes.

## Goal of This Track

Produce a **playable-only pipeline**: a repo where the entire pipeline is tuned for
short-lived, speed-first development on top of a messy inherited base — with no second
mode and no switching. Directionally that means
deciding, for each pipeline practice, whether it:

- **survives** (still pays back within 8 days — e.g. things that catch same-day breakage),
- **gets cut** (pays back only in maintenance — e.g. long-term architecture discipline),
- **gets inverted** (e.g. "flag bad patterns" becomes "mimic the surrounding code, do not
  report inherited problems unless they block the current task").

The concrete decisions are **not made in this document** — they will come from the follow-up
context documents in this folder and an explicit go-ahead from the owner.

## Phase 2 Implementation Inventory

Entry point for the implementation phase (start here in a fresh context; read the
documents above first). Deliverables collected from the decisions, roughly in build
order:

1. **`PlayableConventions.md`** — single ≤1-page-per-half file: survivor core
   (`ConventionsAndLinterAnalysis.md`) + fast-optimization corpus compressed
   (`PlayableFastOptimization.md`). The four-file originals are removed (only-mode).
2. **`Playable.ruleset`** + matching `.editorconfig` severities — correctness family
   stays warning, style/design family → none, project-wide.
3. **PlayableSnapshot template** (Core Intent / Base Contacts / Gotchas) +
   **`PlayableState.yaml`** shape (`SnapshotDesign.md`, `OperatorFlow.md`).
4. **Playable work-cycle variant** — slim Session.md (no `Local/`), compile+smoke gate
   with `[SMOKE]` markers, ephemeral self-tests, Update-PlayableSnapshot plan step,
   conventions load = `PlayableConventions.md` only, no memory/telemetry phases
   (`WorkCycleAnalysis.md`).
5. **Scope-planning variant** — draft/detailing auto-modes, simplification protocol,
   no-legacy-debt intake, single confirmation (`ScopePlanningAnalysis.md`).
6. **`/resource-scout` skill** (sonnet) — AssetInventory matching, `Backlog.Resources.md`,
   visual-finds review (`ScopePlanningAnalysis.md §5`, `ReuseDiscoveryDesign.md`).
7. **`/playable-start`** — donor entry (3 modes), fork, pipeline reset policy,
   AssetInventory build; **`/playable-finish`** — harvest (`OperatorFlow.md`).
8. **Playable CLAUDE.md variant + playable export profile** — per
   `ArtifactsDisposition.md`: a playable repo ships only the playable subset; the
   playable work-cycle is a new prompt-linker configuration, not a hand-fork.

All eight deliverables were **built and rehearsed on
`feature/playables_phase2_promptlinkermode`** (see its `Phase2Implementation.md`); under
the only-mode direction they are ported from there, with the dual-mode framing dropped:
the playable CLAUDE.md variant becomes the root `CLAUDE.md` (not a copy-over flip), and
the "variant" artifacts become the only artifacts.

Open design points, as resolved:

- **Mode selection mechanism** — dissolved by the direction change: there is only one
  mode, so nothing selects it. (The parked branch resolved it as "the deployed artifact
  set IS the mode"; only-mode is the degenerate case of that answer.)
- Exact location of `PlayableState.yaml` — resolved on the parked branch: standalone
  `Assets/!AI/AgentOps/Shared/PlayableState.yaml`, not a PlayableSnapshot header.
- Deferred until the speed KPI is validated: concurrent mode, texture-gen simplification
  (`WorkCycleAnalysis.md §9`).

## Working Agreement for This Folder

- **Phase 1 (now):** accumulate context documents here — domain details, constraints, examples,
  requirements for the playable mode. Each document is standalone Markdown, in English.
- **Phase 2 (on explicit owner signal):** design and implement the actual pipeline changes,
  using this folder as the source of truth for requirements.
- This track lives on the long-running branch `feature/playables`; it is not merged to
  `develop` until the owner decides. Phase 2 exists in two builds:
  `feature/playables_phase2_promptlinkermode` (dual-mode/switchable — parked) and
  `feature/playables_phase2_onlymode` (playable-only — the active direction).
