# Import the Pipeline into a New (Empty) Unity Project

**Role:** *Canonical.* Take the pipeline — **without** this game's `AgentOps/` history — and
seed it into a freshly created Unity project. The guided executor is the **`/pipeline-import`
skill** (mechanical probe: `Tools/import-check.py`); the recipient's entry point is the
`IMPORT-START.md` the export script writes next to the archive — unpack into an **empty staging
folder**, open Claude Code there, run `/pipeline-import`. This doc stays canonical for what/why.

Machine tooling (Python, .NET, dotnet-format, Claude CLI, Unity …) is a separate concern — if the
target machine is not bootstrapped yet, do [`NewMachine.md`](NewMachine.md) §2 first and verify
with §8 after seeding.

---

## 1. Get the pipeline into the target project root

The transport is the **export archive**: on the source machine run
`python Tools/export-pipeline.py` ([`Export.md`](Export.md)); on the target side unpack the
password-protected `AI-Pipeline-Playable.zip` payload into an **empty staging folder** — never
straight into the project — then open Claude Code there and run `/pipeline-import`, which moves
the files into the target root safely. The
file selection is deliberately **not re-listed here**: the script's `INCLUDE`/`EXCLUDE` is
canonical, and [`Export.md`](Export.md) §1 is its human summary (what travels, what is excluded
and why). This project's history (`AgentOps/`, `ProjectSnapshot.yaml`) is excluded by
construction — §2 builds a fresh base map for the target with `/snapshot-init`. The playable
lifecycle files (`PlayableSnapshot.md`, `PlayableState.yaml`, `Baseline.md`, `AssetInventory.md`,
`DonorPortrait.md`, `BeatRegistry.md`, `Backlog.Resources.md`) do not travel either — they live
under the excluded `AgentOps/`; `/playable-start` creates fresh ones when an actual playable
kicks off, not at import time (the snapshot/state/baseline templates it instantiates travel in
`Assets/!AI/Playable/Templates/`; the rest it builds from the target itself).

**During the staging → target move**, `/pipeline-import` checks the target root for name
collisions with generic archive paths — `Tools/`, `requirements.txt`, `CLAUDE.md`: a Unity
project can easily have its own. Any hit is resolved (merge or relocate), never blindly
overwritten; with existing agent files follow
[`ImportExistingProject.md`](ImportExistingProject.md) §9 instead.

**After the move**, two adaptations before moving on:

- The archive carries `Default.ruleset` wrapper files at *this* repo's asmdef locations, already
  `<Include>`-ing `Linter/Playable.ruleset`. Place a copy next to each of the **target's** asmdefs
  (ruleset discovery is per-assembly) — a brand-new project with no asmdefs yet can defer this
  until it has some; the rest of the Unity-version adaptation is owned by [`Export.md`](Export.md)
  §5.
- The archive's `.mcp.json` is **sanitized** (`${GEMINI_API_KEY}` placeholder) — a live file
  with real keys never travels. Fill keys per machine, [`NewMachine.md`](NewMachine.md) §6.

## 2. Build the base map

Inside Claude Code, at the target project root, run `/snapshot-init` to build a fresh
`ProjectSnapshot.yaml` for *that* codebase — the demoted "base map" the playable pipeline reads
on fallthrough from the (not-yet-existing) `PlayableSnapshot.md`. This is the only working-state
file an import needs to create; the rest of the playable lifecycle state
(`PlayableSnapshot.md`, `PlayableState.yaml`, `AssetInventory.md`, `DonorPortrait.md`,
`Backlog.Resources.md`) is created later, by `/playable-start`, when an actual playable kicks off.

> **Portable parts must stay self-contained (authoring discipline).** The portable pipeline
> parts — `.claude/`, `Specs/`, `Docs/`, `CodeConvention/`, `Assets/!AI/Scripts/` — must **not**
> hardcode facts that only make sense in *this* project's history (a specific donor quirk, a
> dated finding tied to one playable's build). **Inline the rule generically instead** — write
> *"don't imitate legacy naming in new files"*, not a callout naming one particular donor class.
> A citation to project-specific state becomes a dangling reference the moment the pipeline is
> ported to a fresh project. Fine to keep: structural references to the pipeline's own mechanics —
> skill names, template filenames, folder layout — those are schema, not content.

## 3. Re-localize config

- `.claude/settings.local.json` — **do not copy.** It holds a machine's approved-permission
  list and absolute paths. Let Claude Code recreate it.
- `CLAUDE.md` — update the working-state paths (`Assets/Scripts/` layout, donor-specific facts)
  once a playable actually starts; the Operating Posture / Code Conventions / operator-verb
  sections are reusable as-is.
- `Assets/!AI/Docs/Git.md` is **project-specific by design** (repo, bot account, branch model) and
  is **not in the export archive** — re-derive it for the new repo; the `commit`/`pr` skills
  degrade gracefully until then.
- asmdef GUIDs, namespaces, and version-specific constraints are project-specific — `/snapshot-init`
  rederives them for the target codebase; don't hand-copy this repo's.

## 4. Git & .gitignore for the new repo

When the target project initializes its own git repo, ignore the machine-local and regenerated
layers so a clone is reproducible — standard Unity ignores plus the pipeline-specific ones
(this repo's root `.gitignore` is the reference copy):

```gitignore
# Pipeline machine-local / secrets
.mcp.json
.claude/settings.local.json
.claude/.obsidian/

# Keep (do NOT ignore): Assets/Plugins/Analyzers/*.dll, Assets/.editorconfig,
# Assets/**/Default.ruleset, *.meta — these are the portable lint config / Unity identity.
```

Then wire the hooks: `git config --local core.hooksPath Tools/git-hooks`.

## 5. Bootstrap tools

Run [`NewMachine.md`](NewMachine.md) §2 (prerequisites) if not already done, then verify with
[`NewMachine.md`](NewMachine.md) §8. The analyzer-DLL/Roslyn match for a different Unity version:
[`NewMachine.md`](NewMachine.md) §9.
