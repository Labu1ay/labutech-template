# Tooling — Mechanical (Zero-Token) Infrastructure

Last reviewed: 2026-06-11

Registry of the project's **mechanical** tooling: scripts and editor hooks that keep the pipeline healthy without spending AI tokens. Canonical behavior lives in the scripts/code themselves; this doc is the human-readable mirror (code wins on conflict).

## Path Integrity

**Problem:** pipeline files (`CLAUDE.md`, `.claude/`, `Assets/!AI/`) reference each other by literal path. Moving a file used to silently break those references.

**Design decision:** paths stay literal (zero runtime token cost, directly actionable by the agent). Instead of an alias/registry indirection, moving is made cheap and breakage visible — the same model C# uses (rename refactoring + compiler), not name avoidance.

| Piece | Role | Trigger |
|---|---|---|
| `Assets/!AI/Scripts/UnitySpecific/Editor/AiPathMoveWatcher.cs` | **Auto-fix.** `AssetPostprocessor` that catches any move of an asset under `Assets/!AI/` (moved in Unity, Rider, or Explorer with its `.meta`) and rewrites every reference to the old path in `CLAUDE.md`, `.claude/**/*.md|yaml`, `Assets/!AI/**/*.md|yaml`. Logs a summary to the Unity console. | Automatic, on Unity asset refresh |
| `Tools/path-verify.py` | **Compiler.** Extracts every `Assets/!AI/...` and `.claude/...` reference from pipeline files (plus `Tools/*.py|ps1`, `Assets/Scripts/**/*.cs`) and checks the target exists. Read-only; exit 1 with a report on breakage. | Manual, or pre-commit |
| `Tools/move-ai-path.py` | **Manual rename refactoring.** Moves a file/dir (with `.meta`) and rewrites references — for paths Unity cannot see (`.claude/`, root files). | `python Tools/move-ai-path.py --from old --to new` |
| `Tools/git-hooks/pre-commit` | **Safety net.** Four gates: secret guard + `path-verify` on every commit; `promptforge-check --staged` + the pytest tooling suite (incl. the deploy-contract tests) when the commit touches `Tools/`, `.claude/`, or `Assets/!AI/`. Canonical description: `Docs/Git.md §4`. | Install once per clone: `git config --local core.hooksPath Tools/git-hooks` |

**Rules of thumb:**
- Moving something under `Assets/!AI/` → just move it in Unity or Rider; the watcher fixes references.
- Moving something under `.claude/` or a root-level file → use `python Tools/move-ai-path.py`.
- After any manual/bulk restructuring → run `python Tools/path-verify.py`.
- Placeholder paths (`NNN`, `YYYY`, `task-slug`, globs) are ignored by the verifier by design.
- Historical records (closed `AgentOps/Session_*` folders, `*.Archive.*`) are **not scanned** by the verifier — they legitimately reference paths that no longer exist. The move watcher still updates them on live moves, keeping links working where possible.

## Linter

`python Tools/lint-fix.py` auto-fixes convention violations enforced by `.editorconfig` + RoslynAnalyzer DLLs + `Default.ruleset`. Source config: `Assets/!AI/CodeConvention/Linter/` (never loaded into AI context — see `CLAUDE.md`).

## Pipeline Export

`python Tools/export-pipeline.py` packs the **portable** pipeline (definition + docs/data + tooling + lint config) into a password-protected zip with repo-relative paths, ready to unpack into another project root. Subtree-based selection (new skills/docs/tools travel automatically), sanitizes the `GEMINI_API_KEY` out of `.mcp.json` (aborts on leak), excludes machine-local config + this project's history. Prompts for the password (never hard-coded; `--password` to script it). Default ZipCrypto (Windows-Explorer-extractable); `--aes` for AES-256. Needs 7-Zip installed. Full rationale + gotchas: `Assets/!AI/Docs/Deployment/Export.md`.
