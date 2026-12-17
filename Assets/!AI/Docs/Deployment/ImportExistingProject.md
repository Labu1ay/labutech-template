# Import the Pipeline into an Existing Unity Project (with its own code)

**Role:** *Canonical.* Adopting the pipeline in a project that already has a codebase — for the
playable pipeline this is the **normal** case: a playable almost always starts from an inherited,
messy shared base (a fork of a previous playable), not an empty project. The guided executor is
the **`/pipeline-import` skill** (mechanical probe: `Tools/import-check.py`) — it detects this
case and drives the order of operations (§4). Two sub-cases:

- **A. No AI-agent files in the target** — §1–§3.
- **B. Target already has agent configs** (its own `CLAUDE.md`, Cursor/Codex rules, other
  assistants) — everything from sub-case A **plus** §2.
- **C. Target already runs THIS pipeline** (a previous deployment — same version, an older
  playable version, or the pre-playable full pipeline) — §5. The probe detects it as
  `case: existing-pipeline` and reports both versions; sub-case B logic does **not** apply
  (the pipeline's own `CLAUDE.md`/`.claude/` are not "foreign configs").

**Orthogonal to A/B/C: is the target mid-flight?** A playable already in production —
half-built scenes, a live task list, knowledge accumulated by whoever worked before —
needs §6 **in addition to** its case's section, whichever that is. The axis is "does the
target carry live work", not "which pipeline stood there"; a target whose playable is
**finished** needs none of §6 (see §6.3).

The chassis is [`ImportNewProject.md`](ImportNewProject.md) (unpack the export archive, build the
base map with `/snapshot-init`, re-localize config) — do that first, with one correction for an
existing repo: **merge** the `.gitignore` additions into the target's existing file, never
overwrite it. Machine tooling: [`NewMachine.md`](NewMachine.md) §2; Unity-version adaptation
(analyzer DLLs, csproj, packages): [`Export.md`](Export.md) §5. This doc owns what neither covers:
collisions, foreign agent configs, and the philosophy of what the pipeline does — and does not
do — with the code already there.

---

## 0. Philosophy — the existing code is terrain, not a target for audit

The full pipeline this repo used to ship treated an inherited codebase as something to bring into
convention: audit it, record exceptions, quarantine legacy behind an asmdef fence, promote it
piece by piece. **None of that exists in the playable pipeline.** A playable's donor base is
messy by design, has days left to live, and refactoring it has *negative* value — see
`Assets/!AI/Docs/Playables/README.md` ("The Inherited Code Base Is Objectively Messy — and That Is
Acceptable") for the full rationale, and `Assets/!AI/Docs/Playables/ArtifactsDisposition.md` for
what was cut and why.

What this means concretely for an import:

- **No convention audit of the donor code.** Nothing runs `PlayableConventions.md` against the
  existing codebase, and nothing should — `convention-check` is scoped to *just-generated* files
  by design and never sweeps the whole project.
- **No quarantine, no `Exceptions.md`, no territory/asmdef fence, no promotion ratchet.** Those
  carriers do not exist in this pipeline (`CodeConvention/` is the single
  `PlayableConventions.md`).
- **The rule for new code:** new files follow the pipeline conventions; edits inside donor files
  mimic the donor's own style (minimal diff, local consistency wins) — same posture the root
  `CLAUDE.md` states for playable sessions in general, not something this import invents.

The import's job is narrower than the old doc's: land the pipeline files, resolve real file-path
collisions, wire the mechanics (git hooks, `.mcp.json`, `.gitignore`), build the base map. It does
not open a conversation about the donor code's quality.

## 1. Baseline expectations

A short list, not a gate — the pipeline degrades gracefully on each deviation rather than
refusing the import:

- **Repo root = Unity project root, canonical layout** (`Assets/!AI/`, `.claude/`, `Tools/`,
  `CLAUDE.md` at root). `Tools/*.py` locate `Assets/` relative to themselves; `AiPathMoveWatcher`
  assumes it too. Relocating the layout is self-adaptation, nothing built-in helps.
- **Git as the VCS.** Pre-commit hooks (secret guard, `path-verify` gate), the `commit`/`pr`
  skills, and `git_hash` in the snapshot depend on it. Under another VCS those parts stay dark;
  the rest of the pipeline still runs.
- **`com.coplaydev.unity-mcp` in the target's package manifest.** `import-check.py` warns
  (not blocks) when it's missing — it's the editor automation bridge the skills use to compile
  and read the console. Add it per [`NewMachine.md`](NewMachine.md) §3 step 8 if absent.

No DI container, no test framework, and no architecture-discipline corpus are assumed — the
playable pipeline doesn't ship machinery that depends on any of those.

## 2. Sub-case B — target already has agent configs

### 2.1 Posture: ask the user, recommend replace

At import start, present two postures and **recommend `replace`** unless the team demonstrably
keeps another agent in daily use:

| Posture | Meaning | Consequences to state out loud |
|---|---|---|
| **replace** — recommended default | the team adopts this pipeline; foreign agent configs are **archived, not deleted** (a dated folder outside the agent-visible tree) | one governing prompt corpus, `PlayableConventions.md` for Claude sessions |
| **coexist** | foreign agents keep running alongside | prompt-plane rules govern **only Claude** — the mechanical plane (linter, pre-commit gates) is the *sole* agent-agnostic enforcement; the working-state files (`PlayableSnapshot.md`, etc.) go stale against foreign-agent commits, treat those as external changes |

### 2.2 Staged unpack — never straight into the root

With pre-existing agent files, a blind unpack **overwrites them**. Extract the archive into a
staging folder, inventory path collisions against the repo, resolve each, then move:

| Collision | Merge rule |
|---|---|
| `CLAUDE.md` | structural merge — the two files have different roles: theirs = project knowledge (overview, build, don'ts) → becomes the project-specific sections of the merged file; ours = the pipeline control panel (working-state paths, operating posture, conventions, operator verbs). A genuine content contradiction (e.g. a house rule the pipeline doesn't share) is a call for the user, not something to resolve silently |
| `.claude/settings.json` | JSON merge, never replace: **append** our hooks (SessionStart check, `block-mcp-cs-edit`) to theirs, union the permission lists |
| `.claude/skills/`, `.claude/agents/` same-name entries | per-item decision, reported to the user: keep theirs under a renamed slug, or replace with ours |
| `.mcp.json` / `.mcp.json.example` | union of the `mcpServers` entries; their keys stay theirs |
| generic roots: `Tools/`, `requirements.txt` | can collide with non-agent project files — check these even in sub-case A ([`ImportNewProject.md`](ImportNewProject.md) §1 note) |

### 2.3 Git hooks: `core.hooksPath` is single-valued

If the target already has hooks (husky, own `.git/hooks`), wiring
`core.hooksPath Tools/git-hooks` **silently disables all of theirs**. Chain instead: record what
was active, then have our `pre-commit` run its gates and exec the previous hook after — never
drop someone's existing quality gate as a side effect.

## 3. Optional: keeping the linter quiet on donor code

`Tools/lint-fix.py` is optional in the playable pipeline (not part of the completion gate), but if
it runs against a target that already has asmdefs, the correctness-family `Playable.ruleset`
severities will surface warnings in donor code nobody intends to touch — noise, not signal, given
§0. Two existing, purely mechanical knobs handle this (nothing new is introduced for the import):

- Any asmdef named `Legacy` or `Legacy*` is skipped by `lint-fix.py` convention.
- Pre-existing asmdefs that can't take that name: list them in
  `Assets/!AI/Settings/LintScope.yaml`:

  ```yaml
  exclude_assemblies:
    - Game.Combat
    - Game.UI
  ```

  `lint-fix.py` reads it when present; an absent file means no exclusions. The file is
  project-specific and does not travel in the export.

This is a lint-scope convenience, not a governance decision — skip it entirely if the target has
no asmdefs yet or the linter isn't being run.

## 4. Order of operations, end to end

1. Chassis import per [`ImportNewProject.md`](ImportNewProject.md) (with `.gitignore` **merge**),
   machine bootstrap per [`NewMachine.md`](NewMachine.md), Unity-version adaptation per
   [`Export.md`](Export.md) §5.
2. Sub-case B only: §2.1 posture decision, then §2.2 staged unpack with collision resolution,
   then §2.3 hook chaining if the target has its own hooks.
   Sub-case C only: the §5 upgrade procedure **replaces** this step and the chassis move.
3. §3 if useful: point `lint-fix.py` away from donor asmdefs.
4. `/snapshot-init` to build the base map (`ProjectSnapshot.yaml`) for the target's actual
   codebase — no legacy/production classification, it's just the map. (Sub-case C: skip —
   the upgrade preserves the target's existing base map.)
5. **Mid-flight target, any case:** §6 — harvest the prior knowledge into the artifacts the
   pipeline actually reads, convert the old task list into the backlog, then hand off to
   `/playable-start`. Target empty or its playable finished: skip.
6. `python Tools/import-check.py --verify` → `Status: OK`.

No audit step, no dispositions to record, no territory to stand up — that is the entire
difference from a new-project import beyond the collision handling above.

## 5. Sub-case C — the target already runs the pipeline (re-import / upgrade)

The probe reports `case: existing-pipeline` plus a `pipeline-versions: staged X -> target Y`
line, lists `obsolete:*` machinery left over from previous pipeline versions, and marks the
path collisions as **expected** (an upgrade replaces pipeline files by design). Three version
relations:

- **staged > target** — a normal upgrade (the common case; includes upgrading a target that
  still runs the pre-playable **full** pipeline — for such a target this upgrade IS the
  playable-only conversion, same rationale as `Docs/Playables/ArtifactsDisposition.md`).
- **staged == target** — a re-import/repair: same procedure, the replace step simply restores
  pristine pipeline files.
- **staged < target** — a **downgrade**; the probe warns. Stop and confirm explicitly — the
  target's pipeline may depend on machinery the older archive lacks.

### 5.1 Ground rule — git is the backup

The upgrade never archives into side folders: **the target must be a git repo with a clean
working tree, and the pre-upgrade state gets committed first** (or the user explicitly accepts
proceeding without git). Every replacement and deletion below is then diffable and revertible.
No git in the target → offer `git init` + an initial commit before touching anything.

### 5.2 What happens to each layer

| Layer | Rule |
|---|---|
| **Pipeline definition** — `.claude/skills/*` entries that exist in the archive, `.claude/agents/` ours, `.claude/FableMixture.md`, `Tools/`, `requirements.txt`, `Assets/!AI/{CodeConvention,Docs,Specs,Scripts,Playable,PlayableForge~}`, `Assets/.editorconfig`, analyzer DLLs, `Default.ruleset` wrappers, `.mcp.json.example` | **Replaced** with the staged version (delete the old subtree/file, place the new — a plain overwrite-move leaves stale orphans inside skill folders, e.g. a removed `references/` file). The `PlayableForge~` deploy receipt arrives with the files, so `promptforge-check` gates the new skills immediately. |
| **Obsolete machinery from previous versions** — the probe's `obsolete:*` list (`PromptForge~`, testing/memory/governance/budgets skills, the old convention corpus, `Docs/Pipeline.md`, …; canonical list: `PREVIOUS_PIPELINE_MACHINERY` in `Tools/import-check.py`) | **Removed, with one summary confirmation** (show the found list, not item-by-item questions). Leaving any of it loadable actively misleads the agent — same "removed, not inert" principle as the conversion itself. `--verify` warns while any of it remains. |
| **State of the removed verticals** — `Memory/`, `SubsystemTags.yaml`, `TestBacklog.md`, `MetaLedger.md`, `Roadmap/` (probe: `previous-state:*`) | **Harvest first, then owner decision — never a silent delete.** On a mid-flight target these files are the only written record of what the half-built playable *is*: run §6.1 before proposing anything, then recommend deleting after the 5.1 commit — git history keeps it, and the playable pipeline will never read it. On a finished or empty target there is nothing to harvest; go straight to the delete recommendation. |
| **Project state & working files** — `AgentOps/` (Backlog, `Session_*`, `Shared/ProjectSnapshot.yaml`, playable lifecycle files if a lifecycle is active), live `.mcp.json`, `.claude/settings.local.json`, their `Docs/Git.md`, `Settings/LintScope.yaml` | **Preserved untouched.** The archive does not even contain these paths. The existing base map stays — do **not** re-run `/snapshot-init`. |
| **Target-local additions** — `.claude/skills/` entries that are NOT in the archive and not on the obsolete list (their own custom skills), extra `.claude/agents/`, their `.claude/settings.json` `permissions` | **Kept and reported.** `settings.json` is re-merged, not replaced: our hooks appended/refreshed, their permissions and settings untouched. |
| **Root `CLAUDE.md`** | If it is the previous pipeline's file (old playable variant, or the full-pipeline one) → replaced by the new playable `CLAUDE.md`. If project-specific sections were merged into it (a §2 import did that earlier) → carry those sections over into the new file; a diff against the old pipeline's stock version shows exactly what was added. |

### 5.3 Active lifecycle guard

If `Assets/!AI/AgentOps/Shared/PlayableState.yaml` exists and reports an unfinished lifecycle
(or the SessionStart hook flags an `in_progress` session), **finish or explicitly pause it
before upgrading** — swapping skill definitions under a half-done session is how a session
resumes into steps that no longer exist.

### 5.4 Verify (Definition of Done for an upgrade)

In the target, after the replace/remove passes: `python Tools/import-check.py --verify` must
report `Status: OK` **and** zero `obsolete:*` warnings; then `python Tools/path-verify.py`,
`python -m pytest Tools/tests -q`, `python Tools/promptforge-check.py` — all green. Finish with
one upgrade commit; the report names both versions (`upgraded X -> Y`).

## 6. Mid-flight target — the knowledge and the task list

Runs **after** the case's own section (§2 / §5) and after `/snapshot-init`, for a target whose
playable is **in production**: scenes half built, a task list of its own, knowledge accumulated
by whoever worked before. Applies to every case, because the axis is the target's state, not
the pipeline that stood there:

| Case | What the prior knowledge looks like |
|---|---|
| A — own code, no agent files | design docs, READMEs, a tracker or `TODO.md`, decisions living in people's heads |
| B — foreign agent configs | the above plus their agent's rule/notes corpus (their `CLAUDE.md`, Cursor rules) |
| C — a previous deployment of this pipeline | the probe's `previous-state:*` list: `Memory/`, ADRs, old-format snapshots, `MetaLedger.md`, `TestBacklog.md` |

**The probe decides, not a feeling:** `import-check.py` prints a `target-lifecycle:` line for
every non-empty target — `mid-flight (stage: …, N session folder(s), M open backlog task(s))`
(a WARN — this section applies), `closed lifecycle (…)` (the target is a donor — §6.3), or
`no playable lifecycle`. The markers are the same three `/playable-start`'s live-work guard
reads. One caveat the machine cannot cover: in cases **A/B** the prior work lives in *their*
tracker and docs, not in an `AgentOps/` folder, so the line reads `no playable lifecycle` while
§6 still applies — ask the operator whether the project is mid-production before skipping.

### 6.1 Harvest the knowledge before retiring its containers

The pipeline reads exactly three working-state artifacts (`ProjectSnapshot.yaml`,
`PlayableSnapshot.md`, `PlayableState.yaml`); anything not distilled into them is invisible to
every later session, however carefully it was written. So, in order:

1. **Inventory the sources** (table above) and show the list — this is what is about to be read,
   then retired.
2. **Read the code reality**: entry scene, core loop, which systems already work. Where a document
   and the code disagree, **the code is the truth** — the docs of a mid-flight playable are
   routinely months stale.
3. **Distill**: durable base facts (singletons, layout, load order, legacy systems) →
   `ProjectSnapshot.yaml`; what *this* playable is → `PlayableSnapshot.md` (Core Intent, Base
   Contacts with `src:` provenance, Gotchas). **Decisions that still bind** — chosen approach,
   rejected alternatives, size or platform budgets — become one-line constraints in Core Intent
   or a task's `Notes:`; this pipeline has no ADR mechanism, so a decision not folded in is lost.
4. **Then retire the containers**: one list, one confirmation, deleted after the commit (§5.1 —
   git is the backup). Their content must live on only through the artifacts above.

### 6.2 Convert the task list, with an explicit triage

The old list becomes `Assets/!AI/AgentOps/Backlog.md`. Present the conversion as **one table**
(old task → verdict → why) for a single operator sign-off, defaults per row:

- **`drop`** — tech-debt, refactoring, test coverage, tooling/infra, "clean up later". The
  horizon is ~8 days with no maintenance afterwards and this pipeline never carries legacy-debt
  work (§0); recommend dropping, operator vetoes per row.
- **`archive`** — actually done. Verify against the **code** (§6.1 step 2), not the old status
  field → `Backlog.Archive.md`.
- **`draft`** — still-relevant product work, converted to the task format of `Specs/BacklogSpec.md`,
  binding decisions carried into `Notes:`. Do **not** hand-promote to `todo`: after the sign-off
  run `/scope-planning` (detailing mode) on the near-term batch — it re-details drafts into
  executable tasks, proposes cheap-version simplifications and auto-spawns `/resource-scout`.

> **Boundary with `/playable-start`.** Its adoption path (mode 4) takes the live `Backlog.md`
> **as-is** — correct when the backlog is already this pipeline's, in this format. A foreign or
> previous-version list is converted **here, at import time, before adoption**; adoption will not
> touch it, so skipping this step leaves the old format in place forever.

### 6.3 Handoff — and the case this section does not cover

Order after the conversion: `/playable-start` (its live-work guard detects the unfinished
lifecycle and takes the adoption path — no fork, no reset, checkpoints stamped with
`equivalent-by:` provenance, AssetInventory built) → `/scope-planning` detailing → `/work-cycle`
sessions.

**A finished playable in the target is not a mid-flight target — it is a donor.** `stage:
finished` with a `finished:` date means the lifecycle is closed: nothing to harvest into a
current playable (the next one starts from the donor's own artifacts), and nothing to convert
(that backlog is closed, and its tech-debt entries die with the branch by design). Skip this
section entirely and go to `/playable-start` naming that branch as the donor — the reset policy
carries what survives a fork (Core Intent + Base Contacts → `DonorPortrait.md`, Gotchas,
`BeatRegistry.md`) and clears the rest.
