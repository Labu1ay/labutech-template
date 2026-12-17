# Exporting the AI Pipeline (password-protected archive)

**Role:** *Canonical.* The `/pipeline-export` skill is the guided executor around this doc (it
owns the AI pre-flight — doc/overview freshness, version bump — and the archive verification);
this doc stays the source of truth for packaging the
portable pipeline into a single password-protected zip that unpacks straight into another
project root. It is the **outbound** companion to the inbound "how to stand it up" docs in this
folder (`README.md`, `ImportNewProject.md`). What *travels* is owned by the script's
`INCLUDE`/`EXCLUDE` lists (canonical selection) with §1 below as the human summary;
`README.md` holds the shared portable-vs-machine-local mental model. This doc owns the
**packaging mechanics** and the gotchas.

---

## TL;DR — just run the script

```
python Tools/export-pipeline.py           # prompts for the password
```

Produces three artifacts at the repo root; **ship only the last one**:

1. `AI-Pipeline-Playable.zip` — the password-protected payload (this repo is playable-only,
   so the playable pipeline is the only export flavor);
2. `IMPORT-START.md` — the recipient-facing instruction (no secrets: unpack the payload into an
   empty staging folder → open Claude Code there → `/pipeline-import`);
3. **`AI-Pipeline-Playable-Package.zip`** — a plain **unencrypted** outer zip wrapping the two
   above, so the handoff is a single file that opens in any built-in extractor. The payload
   inside keeps its password — that alone travels over a separate channel.

Everything below explains *why* the script does what it does, for when it needs changing or you
must export by hand.

- **Password:** never hard-coded. The script prompts (`getpass`), or accepts `--password`.
  When a user asks you to export, **ask them for the password at request time** — do not store
  it, do not reuse a previous one, do not write it into this doc or the script.
- **Output / encryption:** `--out <path>` to change the target; default ZipCrypto (see §3).
- **Deploy gate (automatic):** before staging, the script runs the deploy-contract tests
  (`Tools/tests/test_deploy_contract.py` — export set ↔ import probe ↔ doc-anchor consistency,
  leak invariants) and **refuses to pack while they are red** (exit 4). The same tests also run
  at commit time — the pre-commit hook runs the tooling suite on any commit touching `Tools/`,
  `.claude/`, or `Assets/!AI/` — so failures normally surface at change time, not export time.
  `--skip-checks` bypasses — emergency only; fix the drift instead.
- **Doc prose (AI exporter duty):** the gate checks *facts*, not prose. When a user asks you to
  export, first skim the five Deployment docs (`README.md`, `NewMachine.md`,
  `ImportNewProject.md` / `ImportExistingProject.md`, this file) against the current scripts and
  skills, and fix stale prose **before** packaging — the recipient gets these docs verbatim.
  Same duty for the capability description: run **`/pipeline-overview-sync`** so
  `Docs/PipelineOverview.md` and the `Settings/PipelineVersion.yaml` version/changelog reflect
  what actually ships (the script stamps `version + commit + date` into `IMPORT-START.md`
  mechanically; the semver and its changelog entry are yours to keep meaningful). Forgetting is
  caught: the script **warns** when pipeline commits are newer than the top changelog entry —
  the version is bumped per *shipped* meaning, at export review, not per commit.

---

## 1. What goes in (and what must not)

The set is **subtree/purpose based, not a frozen list** — so when the pipeline grows a new
skill, doc, convention, or tool, it lands inside an already-included subtree and is captured
automatically. The script's `INCLUDE` list copies whole subtrees; `EXCLUDE_PARTS` /
`EXCLUDE_DIRS` / `EXCLUDE_PREFIXES` drop what must never travel.

| Travels (portable layer) | Excluded (by construction) |
|---|---|
| `.claude/{skills,agents,settings.json}` + `.claude/FableMixture.md` (@-imported by `CLAUDE.md` — without it the import line dangles), `CLAUDE.md` (already the playable variant — it IS this repo's root file) | `.claude/settings.local.json`, `.claude/.obsidian/`, `.claude/work-cycle-runner/` (machine-local; the last is headless-runner state — lock, stop sentinels, logs); canon-repo maintenance skills a consuming playable repo has no use for: `.claude/skills/pipeline-overview-sync`, `.claude/skills/backlog-runner`, `.claude/skills/pipeline-retro-audit`; owner-side audit records: `Assets/!AI/Docs/Audits` |
| `Tools/**` (scripts, hooks, git-hooks) + `requirements.txt` (pinned Python deps for the tooling) | `__pycache__/` (and the `*.pyc` inside); **`Tools/agent-worker` wholesale** — team-mode worker machinery (Docker driver, `.env`, `logs/`, `license/` runtime state incl. Unity `.ulf` files), dormant in playable-only mode: a consuming playable repo has no use for it |
| lint config: `Assets/.editorconfig` (playable severities), `Assets/Plugins/Analyzers/*.dll(.meta)`, every `Default.ruleset(.meta)` — Unity-version coupling: §5 | — |
| reusable `Assets/!AI/`: `CodeConvention/` (`PlayableConventions.md`, `PlayableSceneConventions.md`, `PlayableDirection.md` + `Linter/`), `Docs/` (incl. `PipelineOverview.md` — the recipient-facing capability description), `Specs/`, `Scripts/`, `Playable/` (templates), `Settings/PipelineVersion.yaml`, `Settings/PipelineSettings.yaml` (pipeline tuning knobs — the recipient inherits the defaults), `Feedback/README.md` (the write-only operator-feedback contract, wired from `CLAUDE.md`), `SpecIntake/README.md` (the verbatim spec-capture contract, wired from `CLAUDE.md`) (+ folder `.meta`) | this project's **history**: `AgentOps/Session_*`, `AgentOps/Shared/ProjectSnapshot.yaml`, accumulated `Feedback/*.md` remark files, accumulated `SpecIntake/*.md` day files, **`Docs/Git.md`** (project-specific by design: private repo URL, bot identity; the target re-derives it — `commit`/`pr` degrade gracefully meanwhile) |
| `Assets/!AI/PlayableForge~/` — prompt-linker sources (skeletons, `Linker.yaml`, `deploy-receipt.json`); the five playable skills are **generated** from these, the receipt travels so the target's `Tools/promptforge-check.py` gates them out of the box | `Assets/!AI/PlayableForge~/compiled` (prompt-linker build cache — derived state) |
| `.mcp.json` — **with the API key templated to `${GEMINI_API_KEY}`** — plus `.mcp.json.example` (the committed template; the target git-ignores the live file, so the example is what survives in its repo) | the **real** `GEMINI_API_KEY` value (the script sanitizes it and aborts on leak) |

Paths are stored **relative to the repo root**, so the archive unpacks into a target project
root with everything in place. A fresh snapshot base map is built **in the target**
(`ImportNewProject.md`: `/snapshot-init`) — that is why history is excluded here rather than
copied empty.

> When the pipeline changes shape (a folder is renamed, a new top-level `Assets/!AI/` subtree is
> added), update `INCLUDE`/`EXCLUDE` in `Tools/export-pipeline.py` — not a file list here. The
> table above is a human summary; the script is canonical for the actual selection.
> This is **enforced**: `Tools/tests/test_deploy_contract.py` (pre-commit + export gate) fails on
> a new top-level entry with no declared travel disposition, on an export set that no longer
> satisfies `import-check.py`, and on a doc that stops mentioning an excluded item — the failure
> message says what to update.

### 1a. The playable flavor — what a recipient gets

This repo carries **only** the playable pipeline (the full testing/memory/governance
machinery was removed in the playable-only conversion — rationale per artifact:
`Assets/!AI/Docs/Playables/ArtifactsDisposition.md`), so there is no profile switch: the
export IS the playable subset. Facts a recipient-facing exporter should know:

- **The five playable skills ship deployed** (work-cycle, scope-planning, resource-scout,
  playable-start, playable-finish) together with their `PlayableForge~` source and its
  `deploy-receipt.json` — the target's `promptforge-check` gates freshness immediately.
  `snapshot-init` also ships: a fresh playable base still needs its ProjectSnapshot base
  map built once.
- **Headless sessions ship too**: `Tools/run-work-cycle.py` runs unattended
  `/work-cycle --batch` sessions via `claude -p` (`--sessions N|all`, logs + lock under
  the gitignored `.claude/work-cycle-runner/`) while the Unity Editor + MCP stay open;
  the batch contract lives inside the deployed work-cycle skill.
- **Mode anchors ship as-is**: the root `CLAUDE.md` is the playable variant and
  `Assets/.editorconfig` carries the `Playable.editorconfig` severities — nothing is
  swapped at export time.
- **Ruleset wiring is the import agent's move**: the shipped `Default.ruleset` wrappers in
  this repo `<Include>` `Linter/Playable.ruleset` already, but in a target with its own
  asmdef layout `/pipeline-import` re-points the wrappers it creates at
  `Linter/Playable.ruleset` (correctness family warns, style/design silenced project-wide).
- `import-check.py` probes the staged tree against its single `REQUIRED_ENTRIES` set;
  there are no Memory-structure or DI checks (playable bases have neither by assumption).

## 2. Three things the script enforces — keep them if editing by hand

0. **Run the contract checks.** `python -m pytest Tools/tests/test_deploy_contract.py -q` must
   be green before packing — it rehearses the staging, cross-checks the set against
   `Tools/import-check.py`, and verifies the doc anchors (see TL;DR "Deploy gate").
1. **Sanitize the key.** `.mcp.json` in the repo holds a literal `GEMINI_API_KEY`. Replace it
   with `"${GEMINI_API_KEY}"` in the *staged copy* before zipping, and **grep the whole staging
   tree for the original value** to prove it didn't leak elsewhere. The script aborts (exit 3)
   if it finds it.
2. **Preserve repo-relative paths.** Stage into a temp dir mirroring the repo layout, then add
   `./` from inside that dir so the archive root == project root. (Pitfall: when the zipper runs
   with `cwd = staging`, a relative `--out` resolves *inside* staging and the file vanishes with
   the temp dir — always pass an **absolute** output path.)

## 3. Encryption: ZipCrypto vs AES-256 (the "archive is corrupt" trap)

The **Windows Explorer** built-in extractor supports only legacy **ZipCrypto**. An AES-256 zip
is perfectly valid (7-Zip/WinRAR open it fine) but Explorer reports it as *corrupt / cannot
extract*. So:

- **Default = ZipCrypto** (`-mem=ZipCrypto`) → double-click-extractable in Windows. The script
  uses this unless you pass `--aes`.
- **`--aes`** = AES-256 (stronger) only when you know the recipient uses 7-Zip/WinRAR.

ZipCrypto is weak crypto — it only deters casual access. For anything sensitive, hand the
password over a separate channel and/or prefer `--aes` with a real archiver on the far end.

**macOS recipient:** the Finder's Archive Utility opens **neither** encrypted flavor. ZipCrypto →
`unzip -P <pw> AI-Pipeline-Playable.zip -d <target>` works out of the box; AES → `7zz x` (`brew install
p7zip`) or Keka. Tell the recipient which flavor you shipped when you hand over the password.

## 4. Requirements & verify

- **7-Zip** must be installed (password zip needs it; Python's stdlib `zipfile` cannot *write*
  encrypted entries). Windows: `winget install 7zip.7zip`; macOS: `brew install p7zip`. The
  script auto-discovers `7z`/`7za`/`7zz` on `PATH` or the standard `C:\Program Files\7-Zip\` path.
- **Verify an export:**
  - `7z t -p<pw> AI-Pipeline-Playable.zip` → `Everything is Ok`, 0 errors.
  - `7z l -p<pw> AI-Pipeline-Playable.zip` → root entries are `.claude`, `.mcp.json`,
    `.mcp.json.example`, `Assets`, `Tools`, `CLAUDE.md`, `requirements.txt` (no
    `settings.local.json`, no `AgentOps`, no `ProjectSnapshot.yaml`); `.claude` contains
    `FableMixture.md`; `Assets/!AI` contains `PlayableForge~`.
  - extract `.mcp.json` and confirm `GEMINI_API_KEY` reads `${GEMINI_API_KEY}`, not a real key.
  - a wrong password must be rejected (proves it is actually protected).
  - `IMPORT-START.md` exists next to the zip and names the flavor-correct extraction commands
    (ZipCrypto vs `--aes` produce different instructions — re-run the export if you switched).
  - `AI-Pipeline-Playable-Package.zip` opens **without** a password and contains exactly two
    entries: `AI-Pipeline-Playable.zip` (still password-protected inside) and `IMPORT-START.md`.

## 5. Target-side adaptation — different Unity version, macOS

The archive ships **no** `ProjectSettings/` or `Packages/manifest.json` — the target project keeps
its own Unity version and package set, and the pipeline adapts to *it*. (The pin-exactly rule of
`NewMachine.md` §9 applies only to clones of **this** repo; on import the direction reverses.)
What is actually Unity-version-bound, and the adaptation per piece:

| Version-bound piece | Coupling | Adaptation in the target |
|---|---|---|
| `Assets/Plugins/Analyzers/*.dll` | built against the Roslyn bundled with Unity **2021.3** | a different Unity → analyzer-load warnings in the console; replace the DLLs with NuGet versions matching the target's Roslyn (`Microsoft.CodeAnalysis.{CSharp.,}CodeStyle`, `…NetAnalyzers`, `Microsoft.Unity.Analyzers`), keep the `RoslynAnalyzer` asset label on each, re-run `python Tools/lint-fix.py --verify` |
| per-asmdef `Default.ruleset` | Unity honors ruleset files from **2021.2+**; discovery is **asmdef-based** | older Unity → severities silently ignored; a no-asmdef legacy project (everything in Assembly-CSharp) gives `lint-fix.py` nothing to discover — that rollout is [`ImportExistingProject.md`](ImportExistingProject.md)'s territory |
| `Assets/.editorconfig` | consumed by dotnet-format, not by the Unity compiler | version-independent, travels as-is |
| `Tools/lint-fix.py` + dotnet-format **v5** | formats the Unity-**generated** legacy-style `.csproj` | regenerate csproj under the target Unity (external editor set → *Regenerate project files*), then `--verify`; the v5-not-SDK-bundled requirement is unchanged across Unity versions |
| `PlayableConventions.md` code examples | assume **C# 9** (Unity 2021.3+) | Unity ≤2020 (C# 8) → some examples won't compile verbatim; adapt on use |
| Packages the skills/docs assume | `com.coplaydev.unity-mcp` (MCP bridge), an IDE package (csproj regen) | add each to the target's `manifest.json` at the version matching its Unity |
| `Assets/!AI/Scripts/UnitySpecific/Editor/` (`AiPathMoveWatcher`, asmdef) | stable `AssetPostprocessor` API | expected to compile unchanged on 2019.4+; just confirm a clean console on first import |

Smoke sequence in the target, in order: Unity console free of analyzer-load warnings →
`python Tools/lint-fix.py --verify` → a compile + smoke run of the base scene.

**macOS target machine.** Extraction: §3 above. Machine tooling and cross-OS behavior are owned by
[`NewMachine.md`](NewMachine.md) — run its §2 install table and read §5 (the one real trap:
hooks/skills invoke **`python`**, not `python3`; add a shim if the host lacks one). Two
mac-specific notes worth repeating here: **Rosetta 2** is required only when the *target project*
runs Unity **2021** on Apple Silicon (`NewMachine.md` §2 row 0) — a native-Silicon Unity needs no
step; and in interactive zsh/bash, **quote `Assets/!AI` paths** (`"Assets/!AI/…"`) — the `!`
triggers history expansion. Everything in `Tools/` is pure cross-platform Python by design; wire
hooks per clone with `git config --local core.hooksPath Tools/git-hooks` as usual.