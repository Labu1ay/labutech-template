# Existing Pipeline Artifacts — Disposition under Playable-Only Mode

> Context document (see `README.md`). **Reworked 2026-08-02 for the playable-only
> direction** (`feature/playables_phase2_onlymode`): the playable path is the repo's only
> path. The previous revision described dual-mode coexistence (originals stay, unused
> artifacts inert, switching by deployment) — that design is parked on
> `feature/playables_phase2_promptlinkermode`; git history keeps the old text.
> Descriptive only; execution belongs to the implementation pass.

## Principles

1. **One path.** This repo carries only the playable subset. Keeping the full machinery
   around is dead weight *and* an active hazard — an agent reading a CLAUDE.md (or any
   loaded doc) that references TestingPolicy, MemoryScout, or MetaLedger will follow
   them. Nothing that contradicts the playable mode may remain loadable.
2. **Removed, not inert.** Full-pipeline artifacts are **deleted from this branch**, not
   parked on disk. Nothing is lost: the full canon lives on `main`/`develop`, and the
   switchable dual-mode build on `feature/playables_phase2_promptlinkermode`.
3. **CLAUDE.md is playable.** The root `CLAUDE.md` *is* the playable variant (ported from
   the parked branch's `Playable/PlayableCLAUDE.md`, with the copy-over/flip notes
   stripped). No mode-specific variants exist side by side.
4. **No switching machinery.** No mode flip, no dual deploy receipts, no
   mode-conditional gates. `PlayableForge~` is the **only** prompt-linker config;
   `PromptForge~` (normal work-cycle sources) is removed with the rest.

## Disposition table

### Replaced — the playable variant becomes the only artifact; the original is removed

| Artifact | Playable replacement |
|---|---|
| `work-cycle` skill | playable work-cycle, deployed from the `PlayableForge~` skeleton (prompt-linker config) |
| `scope-planning` skill | playable variant (draft/detailing modes, simplification protocol) |
| `CodeConvention/` four core files (Common, Architecture, UnityRules, ZenjectRules) | `PlayableConventions.md` (single file) |
| `CodeConvention/Linter/` `Default.ruleset` + `.editorconfig` severities | `Playable.ruleset` + matching severities |
| Snapshot machinery (`snapshot-update/verify`, Snapshot Proposal flow) | PlayableSnapshot flow; **ProjectSnapshot itself survives demoted** as the base map (`SnapshotDesign.md`); `snapshot-init` is kept — a fresh base still needs its map built once |
| CLAUDE.md | playable CLAUDE.md as the root file (principle 3) |

### Removed — deleted on this branch (survive only in git history / other branches)

- **Testing vertical:** `test-gate`, `test-reinforce` skills; `TestingPolicy.yaml`;
  `TestBacklog.md`; `CodeConvention/Testing.md`.
- **Memory vertical:** `memory-scout` (skill + agent), `memory-digestion-stage`,
  `memory-consolidation`; the 5-level `Memory/` hierarchy incl. `.memory_index.json` /
  digests; `SubsystemTags.yaml`. *Owner-review flag: `Memory/` is accumulated state, not
  machinery — deletion is safe (it survives on other branches) but confirm explicitly at
  the implementation pass.*
- **Governance/telemetry:** `audit`, `meta-roi-audit`, `integrate` skills; `MetaLedger.md`.
- **Budgets:** `budget-verify` skill, `Budgets.yaml` and the mirror machinery — playable
  sessions size work by judgment ("1–3 coherent tasks"), no token arithmetic.
- **Convention extras:** `Bootstrap/` (ProjectSetup), `Patterns/` blueprints,
  `Exceptions.md` — all presuppose the full architecture; the playable analog of
  `Patterns/` is the donor base itself.
- **Normal-mode prompt sources:** `PromptForge~` (solo/concurrent work-cycle configs) and
  its deploy receipt.
- **Full-pipeline docs:** docs that describe only the removed machinery (e.g.
  `Docs/Pipeline.md`) are removed or rewritten to the playable cycle — enumerate at
  implementation time via `path-verify` breakage plus the parked branch's playable export
  profile exclusion list (it already encodes exactly this subset).

### Shared as-is (kept)

- **Backlog mechanics:** `Backlog.md` / `Backlog.Archive.md` conventions, `BacklogSpec.md`
  with the playable extensions (`draft` status, `Backlog.Resources.md`, free-form tags) —
  the extensions become the norm, not a compatibility layer.
- **Git:** `commit` / `pr` skills, `Docs/Git.md` (playable policy: direct commits).
- **Tools:** `path-verify.py`, `move-ai-path.py`, `lint-fix.py` (optional in playable),
  `tracker.py`; `AiPathMoveWatcher`.
- **Deployment:** `machine-bootstrap`, `pipeline-export` / `pipeline-import` with the
  **playable profile as the only profile**; `Docs/Deployment/`; `PipelineOverview.md` /
  `PipelineVersion.yaml` reworked to describe only the playable pipeline. *Owner-review
  flag: whether the full-profile export code is deleted or left dormant in
  `export-pipeline.py` — recommendation: delete, this branch is not a canon exporter.*
- **prompt-linker** — the compilation tool itself, with `PlayableForge~` as its only
  registered config.
- **Utility skills** (`gen-image`, `unity-mcp-skill`, `convention-check`, etc.) —
  `convention-check` audits against `PlayableConventions.md` unconditionally (the parked
  branch's PlayableState-detection hook becomes the only path).
- **`FableMixture.md` / operating posture** — behavioral, mode-neutral; imported by the
  playable CLAUDE.md.

### New, playable-only (ported from the parked branch)

`/playable-start`, `/playable-finish`, `/resource-scout`; `PlayableSnapshot`,
`PlayableState.yaml`, `AssetInventory.md`, `Backlog.Resources.md`, `PlayableConventions.md`,
`Playable.ruleset`, playable CLAUDE.md, playable export profile.

## Existing state (sessions, memory) — one-way conversion, no way back on this branch

- **No mode flip exists.** The conversion to playable-only is a one-time migration of the
  branch, not a switch. Returning to the full pipeline = using another branch.
- **Closed `Session_NNN` folders are frozen history.** Playable sessions neither read nor
  resume them; numbering continues as one shared sequence.
- **`Memory/` does not freeze — it is removed** with its vertical (see the owner-review
  flag above). There is no dormant mode on this branch for it to wake up in.
- **`ProjectSnapshot.yaml` survives demoted** as the base map, read on fallthrough from
  the PlayableSnapshot.

## Porting plan note

`feature/playables` is a direct ancestor of the parked branch, so the implementation pass
can **merge (fast-forward) `feature/playables_phase2_promptlinkermode` first**, then strip
on top of the tested build instead of rebuilding: remove the flip procedure
(`Playable/README.md`), the copy-over TEMPLATE NOTE in the CLAUDE.md, the dual-receipt /
mode-conditional gating, the full export profile, and everything in the "Removed" section
above.

## Alignment note

Repo-init/profile machinery already exists outside this repo (AISeedKit's init profiles).
When the playable subset stabilizes, "playable" plausibly becomes one more init/export
profile there — noted as an alignment point, not designed here.
