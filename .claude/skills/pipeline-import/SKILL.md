---
name: pipeline-import
description: Guided executor for importing the AI pipeline into another Unity project — from the unpacked export archive (staging folder) into a new or empty project, one with an inherited codebase, or one already running a previous pipeline deployment (re-import/upgrade). Detects the import case, resolves file-path collisions, builds the base map, re-localizes config, and verifies the result. Trigger with /pipeline-import, "импортируй пайплайн", "перенеси пайплайн в проект", "обнови пайплайн в проекте", "import the pipeline", "upgrade the pipeline", "set up the pipeline in this project".
---

# Skill: /pipeline-import

## Goal

Drive a pipeline import to a **verified working state** in the target project: files moved with
collisions resolved, config re-localized, a fresh `ProjectSnapshot.yaml` base map built,
verification green. The canonical *content* (what/why, full tables, merge rules) lives in
`Assets/!AI/Docs/Deployment/` — this skill is the guided executor, exactly as `/machine-bootstrap`
is for `NewMachine.md`. The mechanical probe is `Tools/import-check.py` (read-only, no AI).

This pipeline does **not** audit an existing target's code against conventions, quarantine
legacy, or record exceptions — the playable pipeline treats an inherited codebase as terrain,
not a target for cleanup (`Docs/Deployment/ImportExistingProject.md` §0). Nothing in this skill
should ask the user to accept or reject a convention mismatch report; none is produced.

Scope guard: this skill is for **porting the pipeline into another project**. Cloning *this* repo
onto a new machine is `/machine-bootstrap`. Packaging the archive outbound is the
`/pipeline-export` skill (canonical content: `Docs/Deployment/Export.md`). Machine tooling (Python, .NET, Claude CLI, Unity) is `/machine-bootstrap`'s §2 table —
if `python` itself is missing, do that first.

The user driving this may not know the pipeline at all. Explain each step in one or two plain
sentences before doing it, ask before anything that touches their existing files, and never
assume they know what a snapshot or an asmdef is — say what it does when it comes up.

---

## Step 0 — Detect mode, read the docs

Two possible working directories; detect by markers, confirm with the user:

| Markers in cwd | Mode |
|---|---|
| Pipeline files (`CLAUDE.md`, `.claude/`, `Tools/`) present, **no** `ProjectSettings/` | **staging** — archive unpacked into a clean folder; the target is elsewhere. Ask for the target project root path. |
| Pipeline files present **and** `ProjectSettings/ProjectVersion.txt` | **in-place** — archive was unpacked straight into the target. Warn: any pre-existing files at archive paths may already be overwritten; check `git status` / backups before continuing. Skip Step 3's move (files are already here) but still run its merge checks. |

If resuming after the Step 6 handoff (`/pipeline-import` in the target, or the user says
"continue the import"): read `Assets/!AI/AgentOps/ImportState.md` and jump to the first
unchecked step.

Read now: `Assets/!AI/Docs/Deployment/README.md` + `ImportNewProject.md`. Read
`ImportExistingProject.md` too as soon as Step 1 shows the target has its own code.

If the user asks what they are getting (or seems unsure why they'd want it), point them at
`Assets/!AI/Docs/PipelineOverview.md` — the recipient-facing capability description — and offer
a short spoken summary of it before proceeding.

## Step 1 — Probe

```
python Tools/import-check.py --target <target-root>     # staging mode
python Tools/import-check.py --verify                   # in-place / after the move
```

The probe reports: staged-archive completeness, history/secret leaks, target Unity version
(≠ 2021.3 → the `Export.md` §5 adaptation applies later), the **import case**, the target's
**playable lifecycle** (`target-lifecycle:` — mid-flight / closed / none, see Step 2), path collisions,
(existing-project cases) whether `com.coplaydev.unity-mcp` is in the target's manifest, and
(existing-pipeline case) the staged-vs-target pipeline versions plus `obsolete:*` /
`previous-state:*` leftovers from previous pipeline versions. Any `[MISS] leak:*` → stop and
fix the archive first; history from the source project must never enter the target.

## Step 2 — Case gate

Act on the probe's `case:` line:

- **new-project** → chassis flow only (`ImportNewProject.md`); Step 7 does not apply.
- **existing-project** → skim `ImportExistingProject.md` §0–§1 with the user before moving
  anything: donor code is terrain (no audit, no quarantine — say so plainly if they expect one
  from the old pipeline), and the short baseline-expectations list (§1), naming what stays dark
  on each deviation. None of it blocks the import.
- **existing-project+agent-configs** → additionally take the §2.1 **posture decision first**
  (replace / coexist — recommend `replace`; archive foreign configs, never delete). It changes
  what the Step 3 merges mean.
- **existing-pipeline** → the target already runs a pipeline deployment (the probe prints
  `pipeline-versions: staged X -> target Y`, `obsolete:*` leftovers, and marks collisions as
  expected). Follow `ImportExistingProject.md` §5 **instead of Step 3**:
  1. Downgrade warned (`staged < target`) → stop; proceed only on an explicit user decision.
  2. Guard: no active playable lifecycle / `in_progress` session (§5.3); git repo with a clean
     tree, **pre-upgrade commit first** (§5.1 — git is the backup, no side-folder archives).
  3. Replace the pipeline-definition layer per the §5.2 table (delete old subtree → place new,
     so no stale orphans survive inside skill folders); re-merge `.claude/settings.json`
     (their permissions kept), handle `CLAUDE.md` per §5.2 last row.
  4. Show the probe's `obsolete:*` list, confirm once, remove it all; walk the
     `previous-state:*` items as an owner decision (recommend: delete after the pre-upgrade
     commit — git keeps them).
  5. Keep and report target-local additions (their custom skills/agents). **Skip Step 4's
     history cleanup logic where it would touch their `AgentOps/`** — that is their project
     state, preserved; also skip `/snapshot-init` in Step 8 (their base map survives).
  6. Steps 5 (re-localize — usually only checking `.mcp.json` still fits the new example) and
     8 still apply; §5.4 adds: `--verify` must show zero `obsolete:*` warnings, plus
     `path-verify`, `pytest Tools/tests`, `promptforge-check` green. Close with one upgrade
     commit; report `upgraded X -> Y`.

**Across every existing-\* case, one more question the `case:` line does not answer: is the
target mid-flight?** The probe answers it on its own line — `target-lifecycle: mid-flight …`
(WARN), `closed lifecycle …`, or `no playable lifecycle`. Mid-flight → **`ImportExistingProject.md`
§6 applies in addition to the case's own section**: their accumulated knowledge is harvested into the pipeline's artifacts
*before* anything is retired, and their task list is converted with an explicit triage before
`/playable-start` adopts it as-is. It runs after Step 8's snapshot step — flag it now so the
user knows it is coming, and never propose deleting a `previous-state:*` item before the harvest.
A target whose playable is **finished** (`stage: finished`) is a donor, not a mid-flight target:
skip §6 and let `/playable-start` fork from it normally (§6.3). `no playable lifecycle` in an
existing-project/agent-configs case is not a verdict either — their work may live in their own
tracker; ask the operator before skipping §6.

## Step 3 — Resolve collisions, move into the target

Staging mode only (in-place: run the same checks against `git status`, no move):

1. For every `collision:*` the probe listed, resolve per the `ImportExistingProject.md` §2.2 merge
   table — `CLAUDE.md` structural merge, `.claude/settings.json` JSON merge (append hooks, union
   permissions), same-name skills/agents per-item with the user, `.mcp.json*` union, generic roots
   (`Tools/`, `requirements.txt`) case by case. **Never overwrite an unresolved collision.**
2. Move the staged tree into the target root preserving relative paths (paths are repo-root
   relative by construction). Report the file count moved.
3. `.gitignore`: **merge** the pipeline additions from `ImportNewProject.md` §4 into the target's
   existing file — never overwrite it.
4. Git hooks: if the target already has hooks (husky, own `.git/hooks`), **chain** — record what
   was active, our `pre-commit` execs it after its own gates (`ImportExistingProject.md` §2.3).
   Otherwise: `git config --local core.hooksPath Tools/git-hooks`.
5. Ruleset placement: copy the `Default.ruleset` wrapper (already `<Include>`-ing
   `Linter/Playable.ruleset`) next to each of the **target's** asmdefs (discovery is
   per-assembly). No asmdefs yet → defer until some exist.

## Step 4 — Delete any leaked history (in the target)

Delete any history that slipped through (probe `leak:*` lines — source-project `AgentOps/`
sessions, a stray `ProjectSnapshot.yaml`, a real key in `.mcp.json`). There is no empty state to
rebuild beyond that: the playable working-state files
(`PlayableSnapshot.md`/`PlayableState.yaml`/`AssetInventory.md`/`DonorPortrait.md`) are created
later by `/playable-start`, not by the import. Do **not** run `/snapshot-init` yet — it needs a
session at the target root (Step 6/8).

## Step 5 — Re-localize config

Per `ImportNewProject.md` §3, with the user:

- `CLAUDE.md` — rewrite the working-state paths and any donor-specific facts for *their* base
  once a playable actually starts; the Operating Posture / Code Conventions / operator-verb
  sections stay as-is.
- `Docs/Git.md` is deliberately absent — re-derive for their repo when they set up git flow;
  `commit`/`pr` skills degrade gracefully meanwhile.
- `.mcp.json` — copy from `.mcp.json.example`, walk the key table (`NewMachine.md` §6): say what
  each key unlocks, declined key → remove that server's entry and name the inert skill.
- Target Unity ≠ 2021.3 → apply `Export.md` §5 (analyzer DLLs matching their Roslyn, csproj
  regeneration, package additions to their manifest).

## Step 6 — Session handoff

Everything after the move must run **in a Claude Code session at the target root** (the skills,
including this one, now live there). Before handing off, write
`Assets/!AI/AgentOps/ImportState.md` in the target — a dated checklist of Steps 0–9 with
done/pending marks and the decisions taken so far (case, posture, collision resolutions,
declined keys) so the continuation session needs no re-asking.

Tell the user: open a terminal in `<target-root>`, run `claude`, type `/pipeline-import` —
the skill resumes from the state file. (If the current session already runs at the target root —
in-place mode — just continue.)

## Step 7 — Donor code posture (existing-project cases only)

There is no audit step. State the `ImportExistingProject.md` §0 philosophy to the user in one or
two sentences (new code follows `PlayableConventions.md`; edits inside donor files mimic the
donor's own style; nothing sweeps the existing codebase) and, only if it will actually help —
`lint-fix.py` is optional and the target has pre-existing asmdefs whose warnings would just be
noise — offer the `ImportExistingProject.md` §3 knob (`Legacy*`-named asmdef, or
`Assets/!AI/Settings/LintScope.yaml` `exclude_assemblies:`). Skip this step entirely if the
target has no asmdefs yet or won't run the linter.

## Step 8 — Snapshot & verify (Definition of Done)

1. `/snapshot-init` — builds `ProjectSnapshot.yaml` for *their* codebase (just the base map, no
   legacy/production classification). **existing-pipeline case: skip** — the upgrade preserves
   the target's existing base map.
1b. **Mid-flight target only** (Step 2's last paragraph): `ImportExistingProject.md` §6 —
   harvest the prior knowledge into `ProjectSnapshot.yaml`/`PlayableSnapshot.md`, retire its
   containers on one confirmation, convert the old task list with the §6.2 triage table. Then
   the lifecycle verbs take over (`/playable-start` adoption path → `/scope-planning`).
2. `python Tools/import-check.py --verify` → `Status: OK`.
3. Machine not bootstrapped yet → run `/machine-bootstrap` (its §8 checklist covers tooling).
4. Smoke, in order: Unity console free of analyzer-load warnings →
   `python Tools/lint-fix.py --verify` (clean or listed violations, not a tool error, only if the
   target is running the linter) → `python Tools/path-verify.py` → a compile + smoke run of the
   base scene with the Editor open.

## Step 9 — Report

```
Pipeline Import Report — YYYY-MM-DD  (<case>, <posture if sub-case B>)

  Pipeline version: <from Settings/PipelineVersion.yaml — the --verify probe reports it>
                    <existing-pipeline: "upgraded X -> Y" | "re-imported X">
  Moved:            <N files> from <staging> (collisions resolved: <list or none>)
  Obsolete removed: <existing-pipeline only: N machinery paths; previous-state decisions taken>
  Base map:         ProjectSnapshot.yaml built via /snapshot-init | preserved (upgrade)
  Re-localized:     CLAUDE.md, .mcp.json (<keys filled | servers disabled>), .gitignore merged
  Donor code:       terrain, not audited | n/a (new project)
  Verification:     <each Step 8 check: pass/fail>

  Status: READY | BLOCKED on <item>
```

READY → delete `Assets/!AI/AgentOps/ImportState.md` and suggest deleting the staging folder.
Do not report READY unless every Step 8 check actually passed in this session.

## Step 10 — Offer the pipeline tour (READY only)

The import recipient is exactly the reader `PipelineOverview.md` was written for. After a READY
report, ask whether they want a walkthrough of what the pipeline can do — its capabilities,
advantages, and how the pieces fit together in their new setup. On yes, read
`Assets/!AI/Docs/PipelineOverview.md` and retell it conversationally (grouped by subsystem, in
the user's language), pointing at the skills now live in *their* project — do not paste the file.
