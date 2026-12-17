# AI Docs — Authority Model

These documents are the **human-readable layer** of the pipeline. They exist so a
person can understand the pipeline without reading the skills. The authority rule is
**positional**: everything in `Specs/` is canonical; everything in `Docs/` is a mirror
(skill wins on conflict).

## Three sources of truth

| Layer | Canonical for | Lives in |
|---|---|---|
| **Executable procedure** | the steps an agent actually runs | `.claude/skills/*/SKILL.md`, generated from `Assets/!AI/PlayableForge~` skeletons |
| **Working state** | project map, tasks | `AgentOps/Shared/ProjectSnapshot.yaml`, `AgentOps/Backlog.md` |
| **Formats & conceptual rules** | file schemas (Backlog, Snapshot), the tracker adapter | `Assets/!AI/Specs/` |

**Rule of thumb:** when a doc *narrates a procedure*, the skill wins. When it *defines a
file format or a conceptual boundary*, the `Specs/` doc wins and the skills point back to
it. There is no separate tunables layer — playable sessions size work by judgment
("1–3 coherent tasks"), not token arithmetic.

## Per-file roles

| File | Role |
|---|---|
| `Docs/Playables/` | **Historical.** Design rationale of the original playable pipeline, not rules for this repo: why each practice survived, was cut, or was inverted (`README.md` is the entry point; `ArtifactsDisposition.md` records the fate of every full-pipeline artifact). |
| `Docs/Tooling.md` | **Mirror** of the mechanical (zero-token) infrastructure — canonical: the scripts themselves (`Tools/*.py`, `Assets/!AI/Scripts/UnitySpecific/Editor/AiPathMoveWatcher.cs`). Covers path integrity (move watcher, verify, manual move) and the linter entry point. |
| `Docs/Hooks.md` | **Mirror** of the Claude Code hooks — canonical: `.claude/settings.json` (`hooks`) + `Tools/hooks/*.py`. |
| `Docs/Deployment/` | **Canonical** deployment guides, one file per case (router: `Deployment/README.md`): `NewMachine.md` — this repo on a new machine (executor: the `machine-bootstrap` skill + `Tools/bootstrap-check.py` probe); `ImportNewProject.md` / `ImportExistingProject.md` — porting into another project (executor: the `pipeline-import` skill + `Tools/import-check.py` probe). |
| `Docs/Deployment/Export.md` | **Canonical** export guide — packaging the portable playable pipeline into a password-protected zip. Owns packaging mechanics (key sanitization, path preservation, ZipCrypto-vs-AES) and target-side adaptation; canonical selection logic lives in `Tools/export-pipeline.py`. Executor: the `pipeline-export` skill. |
| `Docs/PipelineOverview.md` | **Recipient-facing** capability description of the pipeline. |
| `Specs/BacklogSpec.md` | **Canonical** for the backlog task format. `scope-planning` points here. |
| `Specs/SnapshotSpec.md` | **Canonical** for the ProjectSnapshot file format & rules (the living project map). |
| `Specs/TrackerAdapter.md` | **Canonical** for the tracker adapter contract (`Tools/tracker.py`). |

## Keeping them honest

**Procedure prose is not guarded mechanically.** When you change a skill's skeleton in
`PlayableForge~`, re-read the mirror docs above and update them in the same change. Path
references ARE guarded: `python Tools/path-verify.py` (pre-commit) breaks on any doc
citing a file that no longer exists.
