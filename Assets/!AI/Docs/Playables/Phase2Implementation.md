# Phase 2 Implementation — Decisions and Artifact Map

> Implementation record (Phase 2 of the track — see `README.md` §Phase 2 Implementation
> Inventory). Built 2026-08-02 on branch `feature/playables_phase2_promptlinkermode`. This file records
> what was built where, and the design decisions Phase 1 deliberately left open.

## Resolved open design points

### 1. Mode-selection mechanism — the deployed artifact set IS the mode

Same principle as the existing WorkCycle solo/team flip ("the active work mode is the
deployed preset — no separate flag file"), lifted one level up:

- **A true playable repo** never switches: the playable export profile
  (`Tools/export-pipeline.py --profile playable`) ships only the playable subset — playable
  CLAUDE.md as root, five playable skills deployed, playable `.editorconfig`, no
  PromptForge~/testing/memory/governance machinery. `PlayableState.yaml` existence marks an
  active playable lifecycle; skills self-route on it.
- **A dual-mode repo** (the parked canon build) flips by deployment: `prompt-linker
  deploy "Assets/!AI/PlayableForge~" --root .` + copy the `Playable/PlayableCLAUDE.md`
  variant over `CLAUDE.md` + wire ruleset/editorconfig to the playable variants. Flip
  back = redeploy PromptForge~ + restore the normal-mode files. Hard precondition either
  way: no active session of the other mode. The full procedure lives on
  `feature/playables_phase2_promptlinkermode` (its `Playable/README.md`); **on this
  playable-only branch the flip machinery is removed** — the ON state is permanent.
- `Tools/promptforge-check.py` became multi-config: a config is gated iff its
  `deploy-receipt.json` exists — so the canon repo gates PromptForge~ only, a playable
  repo gates PlayableForge~ only, automatically.

### 2. PlayableState.yaml — standalone file, not a PlayableSnapshot header

`Assets/!AI/AgentOps/Shared/PlayableState.yaml`, next to the PlayableSnapshot. Rationale:
the state file is machine-read/written by every skill on entry (self-routing checkpoints);
the PlayableSnapshot is prose loaded into prompts. Mixing them makes every checkpoint
write touch the prompt artifact, and their write patterns diverge further in concurrent
mode (state gets claiming-ish writes; the snapshot is the knowledge sync channel).

## Artifact map (deliverable → location)

| # (README inventory) | Artifact | Location |
|---|---|---|
| 1 | `PlayableConventions.md` | `Assets/!AI/CodeConvention/GameConventions.md` |
| 2 | `Playable.ruleset` + editorconfig | `Assets/!AI/CodeConvention/Linter/Playable.ruleset`, `.../Playable.editorconfig` (template for `Assets/.editorconfig`) |
| 3 | PlayableSnapshot + PlayableState templates | `Assets/!AI/Playable/Templates/` |
| 4–7 | Five playable skills (work-cycle, scope-planning, resource-scout, playable-start, playable-finish) | `Assets/!AI/PlayableForge~` (prompt-linker config `Playable`, slotless skeletons; registered in `.claude/skills/prompt-linker/configs.md`) |
| 8 | Playable CLAUDE.md | the root `CLAUDE.md` (on this branch; built as the parked branch's `Playable/PlayableCLAUDE.md` variant) |
| 8 | Playable export profile | `Tools/export-pipeline.py --profile playable` (+ profile-aware `Tools/import-check.py`, rehearsal tests in `Tools/tests/test_deploy_contract.py`, doc mirror in `Docs/Deployment/Export.md §1a`) |

Supporting integrations: `Specs/BacklogSpec.md` gained the backward-compatible playable
extensions (`status: draft`, `Backlog.Resources.md`, free-form tags); `convention-check`
gained the playable hook (PlayableState.yaml present → audit against
`PlayableConventions.md` only); new runtime artifacts live at
`Assets/!AI/AgentOps/Shared/{PlayableSnapshot.md, PlayableState.yaml, AssetInventory.md,
DonorPortrait.md}` and `AgentOps/Backlog.Resources.md` (created by the skills, not by this
canon repo).

## Judgment calls made in Phase 2 (flag for owner review)

1. **All five skills in one linker config** (not just work-cycle): scope-planning,
   resource-scout, playable-start/finish are slotless skeletons in PlayableForge~ — one
   deploy unit = one mode flip, one pinning surface. Cost: editing them takes a redeploy.
2. **Smoke-gate failure policy**: 3 inline fix attempts, then `status: failed` (terminal) +
   a `bugfix` task with the failing evidence; nothing committed on a failed session.
3. **Smoke run default duration**: ~30 s (one ad-scenario length), overridable per plan.
4. **`snapshot-init` ships in the playable export profile** (snapshot-update/verify do
   not): a fresh playable base still needs its ProjectSnapshot base map built once.
5. **Donor portrait location**: `AgentOps/Shared/DonorPortrait.md`, one file, replaced per
   fork (the reset policy's "archive Core Intent + Base Contacts" target).
6. **Session batch size**: no token arithmetic; "1–3 coherent tasks" by judgment
   (Budgets.yaml is inert in playable mode).
7. **Linter/ travels whole in the playable profile** (incl. `Project.ruleset` and the rule
   docs): it is the setup/porting guide, and shipped `Default.ruleset` wrappers keep a
   valid `<Include>` until import re-points them at `Playable.ruleset`.
8. **`Docs/Playables/` ships in the playable profile** (rides the `Docs/` subtree): the
   mode's own design docs; skills cite them as rationale.

## Still deferred (unchanged from Phase 1)

Concurrent mode (PlayableForge~ `contracts/` is intentionally empty until then),
texture-gen review-bookkeeping simplification — both after the speed KPI is validated
(`WorkCycleAnalysis.md §9`).

## Dual-mode flip rehearsal (done 2026-08-02, this canon repo)

The flip was executed live (ON → substantive verification → OFF) and surfaced five seams,
all fixed and folded into the canonical procedure (`Assets/!AI/Playable/README.md`):

1. Cross-config deploy needs `--force` (dest files belong to the other config's receipt).
2. Deploy does not prune the other config's files — delete `.claude/skills/work-cycle/`
   before deploying, or normal-mode `references/` survive as orphans.
3. **Receipt ownership must transfer**: two receipts over the same dests make
   `promptforge-check` report guaranteed drift; exactly one config holds its
   `deploy-receipt.json` at a time — the receipt IS the mode marker.
4. `Docs/Pipeline.md` + `Budgets.yaml` cite normal work-cycle reference files →
   mode-dependent `OPTIONAL_PATHS` in path-verify; `Docs/Pipeline.md` also excluded from
   the playable export profile (it describes the pipeline a playable repo lacks).
5. `PipelineOverview.md` gained its playable-mode section (the skill-mention test failed
   on the three new verbs); `export-pipeline.py` refuses a full-profile export from a
   flipped repo (exit 5); the deploy-contract tests module-skip in playable-profile repos.

After the fixes, the flipped state passes every gate (promptforge-check gating
PlayableForge~ only, path-verify, 112 tooling tests), and the flip-back restores normal
mode byte-identically (git-clean working tree).

## Not done in this pass (follow-ups)

- `/pipeline-overview-sync` run for the PipelineVersion bump/changelog (the overview's
  playable section itself is in place) — after owner review of this branch.
- Live rehearsal on a real playable base: import the `--profile playable` package into a
  test base and run `/playable-start` → `/scope-planning` → `/work-cycle` end to end.
