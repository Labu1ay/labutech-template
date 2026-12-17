#!/usr/bin/env python3
"""Export the portable playable AI pipeline into a password-protected zip.

This repo is playable-only, so there is exactly one export flavor: the playable
pipeline (Assets/!AI/Docs/Playables/ArtifactsDisposition.md). Packs only the
*portable* layer (definition + data/docs + tooling + lint config), preserving
repo-relative paths so the archive unpacks straight into another project root.
Machine-local config, this project's history, and the real Gemini API key are
excluded by construction.

The set is **pattern/subtree based on purpose**, not a frozen file list: new
skills, docs, conventions, or tools land inside the included subtrees and are
captured automatically — so pipeline changes do not require editing this script.
Canonical rationale for what travels: Assets/!AI/Docs/Deployment/README.md (mental
model) + Assets/!AI/Docs/Deployment/Export.md (Sec.1 human summary of this
script's INCLUDE/EXCLUDE).

Password: never hard-coded. Pass --password, or omit it to be prompted.

Besides the encrypted zip, writes IMPORT-START.md (the recipient-facing
instruction, no secrets: unpack into an EMPTY staging folder, open Claude Code
there, run /pipeline-import) and wraps both into AI-Pipeline-Playable-Package.zip - a
plain UNENCRYPTED outer zip, openable anywhere, so the whole handoff is ONE
file. Ship the package; only the password goes over a separate channel.

Deploy gate: before staging, runs the deploy-contract test suite
(Tools/tests/test_deploy_contract.py - export/import/docs consistency) and
refuses to pack while it is red, so a stale export set or stale Deployment
docs never ship. --skip-checks bypasses it in an emergency; fix the drift
instead whenever possible.

Usage:
    python Tools/export-pipeline.py                  # prompts for password
    python Tools/export-pipeline.py --password XXXX  # non-interactive
    python Tools/export-pipeline.py --out path.zip --aes
"""
from __future__ import annotations

import argparse
import datetime
import getpass
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Whole subtrees / files to include (repo-relative). Globs allowed via "*".
# Subtrees are copied wholesale so new files inside them travel automatically.
INCLUDE = [
    ".claude/skills",
    ".claude/agents",
    ".claude/settings.json",
    ".claude/FableMixture.md",         # @-imported by CLAUDE.md (Operating Posture)
    "CLAUDE.md",
    "Tools",
    "requirements.txt",                # pinned Python deps (NewMachine.md Sec.2)
    ".mcp.json",                       # key templated out (see sanitize_mcp)
    ".mcp.json.example",               # committed template the target copies to live
    "Assets/.editorconfig",
    "Assets/Plugins/Analyzers/*.dll",
    "Assets/Plugins/Analyzers/*.dll.meta",
    "Assets/**/Default.ruleset",
    "Assets/**/Default.ruleset.meta",
    # Reusable !AI subtrees:
    "Assets/!AI/CodeConvention",
    "Assets/!AI/Docs",
    "Assets/!AI/Specs",
    "Assets/!AI/Scripts",
    # prompt-linker sources: the five playable skills are GENERATED from these;
    # promptforge-check.py needs them in sync. The deploy receipt travels with the
    # subtree, so the target's gate covers the shipped skills out of the box.
    # Trailing "~" = Unity ignores the folder, so no .meta files exist for it.
    "Assets/!AI/PlayableForge~",
    # Playable templates (PlayableSnapshot/PlayableState, instantiated by /playable-start):
    "Assets/!AI/Playable",
    # Selective !AI files (the rest of these folders is project history):
    "Assets/!AI/Settings/PipelineVersion.yaml",
    "Assets/!AI/Settings/PipelineVersion.yaml.meta",
    "Assets/!AI/Settings/PipelineSettings.yaml",
    "Assets/!AI/Settings/PipelineSettings.yaml.meta",
    # Feedback mechanism travels (README = the write-only contract, wired from
    # CLAUDE.md); the accumulated operator remarks are project history and stay:
    "Assets/!AI/Feedback/README.md",
    "Assets/!AI/Feedback/README.md.meta",
    # SpecIntake mechanism travels the same way (README = the capture contract,
    # wired from CLAUDE.md); the accumulated day files are project history and stay:
    "Assets/!AI/SpecIntake/README.md",
    "Assets/!AI/SpecIntake/README.md.meta",
    # Folder .meta so Unity keeps the tree (parents + selective subfolders):
    "Assets/!AI.meta",
    "Assets/Plugins.meta",
    "Assets/Scripts.meta",
    "Assets/!AI/CodeConvention.meta",
    "Assets/!AI/Docs.meta",
    "Assets/!AI/Specs.meta",
    "Assets/!AI/Scripts.meta",
    "Assets/!AI/Settings.meta",
    "Assets/!AI/Playable.meta",
    "Assets/!AI/Feedback.meta",
    "Assets/!AI/SpecIntake.meta",
]

# Repo-resident but never shipped: canon-repo maintenance machinery and derived
# state (a prefix also eats its ".meta" sibling). The playable pipeline a target
# receives is the full content of this repo minus these.
EXCLUDE_PREFIXES = [
    # canon-repo pipeline maintenance, meaningless in a consuming playable repo:
    ".claude/skills/pipeline-overview-sync",
    ".claude/skills/backlog-runner",
    ".claude/skills/pipeline-retro-audit",
    # owner-side audit records (ledger + per-repo audit backlogs), meaningless to consumers:
    "Assets/!AI/Docs/Audits",
    # prompt-linker build cache (derived from skeletons, never shipped):
    "Assets/!AI/PlayableForge~/compiled",
    # team-mode worker machinery (Docker driver, Unity license activation) -
    # dormant in playable-only mode; a consuming playable repo has no use for it:
    "Tools/agent-worker",
]


def prefix_excluded(rel: Path) -> bool:
    rp = rel.as_posix()
    for p in EXCLUDE_PREFIXES:
        if rp == p or rp == p + ".meta" or rp.startswith(p + "/"):
            return True
    return False

# Anything matching these path fragments is dropped even if inside an include.
# Guards: machine-local config, this project's history, caches, secrets-by-name.
EXCLUDE_PARTS = {
    "settings.local.json",
    ".obsidian",
    "work-cycle-runner",    # headless-runner state (lock, stop sentinels, logs)
    "__pycache__",
    ".env",                 # agent-worker/.env (keeps .env.example, see below)
    "AgentOps",
    "ProjectSnapshot.yaml",
    "Git.md",               # Docs/Git.md: project-specific by design (private repo
                            # URL, bot identity) - the target re-derives it
}
# logs/license: agent-worker runtime state (Unity .ulf license files, session
# logs) - git-ignored but present in the working tree the export stages from.
EXCLUDE_DIRS = {"logs", "license"}
KEEP_SUFFIX_OVERRIDE = {".env.example"}  # don't let the ".env" rule eat this


def excluded(rel: Path) -> bool:
    name = rel.name
    if name in KEEP_SUFFIX_OVERRIDE:
        return False
    parts = set(rel.parts)
    if parts & EXCLUDE_DIRS:
        return True
    for frag in EXCLUDE_PARTS:
        if frag in name or frag in parts:
            return True
    return False


def copy_file(src: Path, stage: Path) -> int:
    rel = src.relative_to(ROOT)
    if excluded(rel) or prefix_excluded(rel):
        return 0
    dst = stage / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return 1


def sanitize_mcp(stage: Path) -> str | None:
    """Replace the literal GEMINI_API_KEY in the staged .mcp.json with a
    placeholder. Returns the original key value (for the leak check) or None."""
    staged = stage / ".mcp.json"
    if not staged.exists():
        return None
    data = json.loads(staged.read_text(encoding="utf-8"))
    original = None
    for srv in data.get("mcpServers", {}).values():
        env = srv.get("env", {})
        if "GEMINI_API_KEY" in env:
            val = env["GEMINI_API_KEY"]
            if val and not val.startswith("${"):
                original = val
            env["GEMINI_API_KEY"] = "${GEMINI_API_KEY}"
    staged.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    return original


def version_stamp() -> str:
    """'<semver> (commit <short-hash>, <ISO date>)' - semver from
    Settings/PipelineVersion.yaml (manual, meaningful), hash+date mechanical
    so that half of the stamp can never go stale."""
    version = "unknown"
    vfile = ROOT / "Assets" / "!AI" / "Settings" / "PipelineVersion.yaml"
    if vfile.exists():
        m = re.search(r"^version:\s*[\"']?([0-9][\w.\-]*)", vfile.read_text(encoding="utf-8"), re.M)
        if m:
            version = m.group(1)
    try:
        res = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                             capture_output=True, text=True, timeout=10)
        commit = res.stdout.strip() if res.returncode == 0 else "no-git"
    except (OSError, subprocess.SubprocessError):
        commit = "no-git"
    return f"{version} (commit {commit}, {datetime.date.today().isoformat()})"


def latest_changelog_date(yaml_text: str) -> str | None:
    """First `date:` value in PipelineVersion.yaml (entries are newest-first)."""
    m = re.search(r"^\s*date:\s*[\"']?(\d{4}-\d{2}-\d{2})", yaml_text, re.M)
    return m.group(1) if m else None


def warn_if_version_stale() -> None:
    """Non-blocking nudge: pipeline commits newer than the top changelog entry
    mean the semver/changelog may not describe what is about to ship. The
    semver judgment stays human - this only points at the gap."""
    vfile = ROOT / "Assets" / "!AI" / "Settings" / "PipelineVersion.yaml"
    if not vfile.exists():
        return
    stamped = latest_changelog_date(vfile.read_text(encoding="utf-8"))
    if not stamped:
        return
    try:
        res = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--",
             "Tools", ".claude", "CLAUDE.md", "Assets/!AI",
             ":(exclude)Assets/!AI/AgentOps"],
            cwd=ROOT, capture_output=True, text=True, timeout=10)
        last_change = res.stdout.strip() if res.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return
    if last_change and last_change > stamped:  # ISO dates compare lexically
        print(f"WARNING: pipeline changed on {last_change}, but the newest "
              f"PipelineVersion.yaml changelog entry is {stamped}.\n"
              f"         Run /pipeline-overview-sync to review the version bump and "
              f"changelog before shipping.", file=sys.stderr)


def write_import_start(out_zip: Path, aes: bool) -> Path:
    """Write the recipient-facing IMPORT-START.md next to the archive.

    Plain text, no secrets - it ships WITH the zip (the password travels over a
    separate channel). Content mirrors Docs/Deployment/ImportNewProject.md /
    ImportExistingProject.md entry points; the /pipeline-import skill inside the
    archive owns everything after extraction."""
    zip_name = out_zip.name
    if aes:
        extract = (
            f"- **Windows:** install 7-Zip (`winget install 7zip.7zip`), then right-click the\n"
            f"  archive -> 7-Zip -> Extract here (it will ask for the password). The Windows\n"
            f"  Explorer built-in extractor CANNOT open this archive (AES-256) and reports it\n"
            f"  as corrupt - it is not.\n"
            f"- **macOS:** `brew install p7zip`, then `7zz x {zip_name}` inside the staging\n"
            f"  folder (Finder's Archive Utility cannot open it)."
        )
    else:
        extract = (
            f"- **Windows:** double-click the archive in Explorer and extract; it will ask for\n"
            f"  the password.\n"
            f"- **macOS:** `unzip -P <password> {zip_name} -d .` inside the staging folder\n"
            f"  (Finder's Archive Utility cannot open encrypted zips)."
        )
    profile_line = ("\n**Pipeline flavor:** playable — a speed-first pipeline for playable-ad "
                    "development (the full testing/memory/governance machinery is absent "
                    "by design).\n")
    text = f"""# AI Pipeline — Import Instructions

**Pipeline version:** {version_stamp()}
{profile_line}

Next to this file sits `{zip_name}` (password-protected): a portable AI-agent
development pipeline for Unity (Claude Code skills, code conventions, tooling, lint
config). What it can do and why it is worth adopting:
`Assets/!AI/Docs/PipelineOverview.md` inside the archive. The import itself is
performed by an AI agent — your part is three steps, then the agent guides
everything.

You also need: the archive **password** (sent separately) and **Claude Code**
installed (`npm i -g @anthropic-ai/claude-code`, needs Node.js).

## Step 1 — Unpack `{zip_name}` into an EMPTY folder (not into your project!)

Create a new empty folder anywhere (e.g. `pipeline-staging/`) and extract the
password-protected archive into it. Never extract straight into an existing project —
it would overwrite files; the import agent moves things safely instead.

{extract}

## Step 2 — Open Claude Code in that folder

```
cd pipeline-staging
claude
```

## Step 3 — Start the import

Type (or paste) into Claude Code:

```
/pipeline-import — import this pipeline into my Unity project at <path-to-your-project>
```

The agent takes it from there: it checks your project, asks before touching any
existing file, sets everything up, and verifies the result. Nothing in your project
is modified without your approval. When it reports READY, you can delete the
staging folder.
"""
    dst = out_zip.parent / "IMPORT-START.md"
    dst.write_text(text, encoding="utf-8")
    return dst


def package_outer(out_zip: Path, start_doc: Path) -> Path:
    """Wrap the encrypted zip + IMPORT-START.md into one plain (UNENCRYPTED) outer
    zip - openable by every built-in extractor, so the handoff is a single file.
    The payload stays protected: the inner zip keeps its password."""
    pkg = out_zip.with_name(out_zip.stem + "-Package.zip")
    if pkg.exists():
        pkg.unlink()
    with zipfile.ZipFile(pkg, "w") as z:
        z.write(out_zip, out_zip.name)  # already compressed - store as-is
        z.write(start_doc, start_doc.name, compress_type=zipfile.ZIP_DEFLATED)
    return pkg


def run_contract_checks() -> bool:
    """Blocking deploy gate: the export <-> import <-> docs contract tests must
    be green before anything is packed. Returns True when they are."""
    res = subprocess.run(
        [sys.executable, "-m", "pytest",
         str(ROOT / "Tools" / "tests" / "test_deploy_contract.py"), "-q"],
        cwd=ROOT)
    return res.returncode == 0


def find_7zip() -> str | None:
    for exe in ("7z", "7za", "7zz"):
        p = shutil.which(exe)
        if p:
            return p
    for cand in (r"C:\Program Files\7-Zip\7z.exe",
                 r"C:\Program Files (x86)\7-Zip\7z.exe"):
        if Path(cand).exists():
            return cand
    return None


def build_stage(stage: Path) -> int:
    n = 0
    for pat in INCLUDE:
        if "*" in pat:
            for src in ROOT.glob(pat):
                if src.is_file():
                    n += copy_file(src, stage)
            continue
        src = ROOT / pat
        if src.is_file():
            n += copy_file(src, stage)
        elif src.is_dir():
            for f in src.rglob("*"):
                if f.is_file():
                    n += copy_file(f, stage)
        # silently skip missing optional metas / files
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description="Export the portable playable AI pipeline as a password-protected zip.")
    ap.add_argument("--out", default=None,
                    help="output zip path (default: AI-Pipeline-Playable.zip)")
    ap.add_argument("--password", help="archive password (omit to be prompted)")
    ap.add_argument("--aes", action="store_true",
                    help="use AES-256 (stronger, but NOT openable by Windows Explorer; default is ZipCrypto)")
    ap.add_argument("--skip-checks", action="store_true",
                    help="EMERGENCY ONLY: bypass the deploy-contract gate (test_deploy_contract.py)")
    args = ap.parse_args()

    if args.skip_checks:
        print("WARNING: deploy-contract gate SKIPPED - the export may be stale/leaky.",
              file=sys.stderr)
    elif not run_contract_checks():
        print("ERROR: deploy-contract checks failed - the export set, import probe, "
              "or Deployment docs drifted.\nFix the drift (see "
              "Tools/tests/test_deploy_contract.py header), or --skip-checks in an "
              "emergency.", file=sys.stderr)
        return 4
    warn_if_version_stale()

    seven = find_7zip()
    if not seven:
        print("ERROR: 7-Zip not found. Install it (Windows: winget install 7zip.7zip; "
              "macOS: brew install p7zip) — password zip needs it.", file=sys.stderr)
        return 2

    password = args.password or getpass.getpass("Archive password: ")
    if not password:
        print("ERROR: empty password.", file=sys.stderr)
        return 2

    out = Path(args.out).resolve() if args.out else (ROOT / "AI-Pipeline-Playable.zip").resolve()
    with tempfile.TemporaryDirectory(prefix="pl_export_") as tmp:
        stage = Path(tmp)
        count = build_stage(stage)
        original_key = sanitize_mcp(stage)

        # Leak guard: the real key must not appear anywhere in the staged tree.
        if original_key:
            for f in stage.rglob("*"):
                if f.is_file():
                    try:
                        if original_key in f.read_text(encoding="utf-8", errors="ignore"):
                            print(f"ERROR: API key leaked into {f.relative_to(stage)} — aborting.", file=sys.stderr)
                            return 3
                    except Exception:
                        pass

        if out.exists():
            out.unlink()
        method = "AES256" if args.aes else "ZipCrypto"
        cmd = [seven, "a", "-tzip", f"-p{password}", f"-mem={method}", str(out), "./"]
        res = subprocess.run(cmd, cwd=stage, stdout=subprocess.DEVNULL)
        if res.returncode != 0:
            print("ERROR: 7-Zip failed.", file=sys.stderr)
            return res.returncode

    size = out.stat().st_size
    start_doc = write_import_start(out, args.aes)
    pkg = package_outer(out, start_doc)
    print(f"[OK] {out}  ({count} files, {size/1024/1024:.2f} MB, {method})")
    print(f"     pipeline version: {version_stamp()}")
    print(f"     key sanitized: {'yes' if original_key else 'no key found in .mcp.json'}")
    print(f"[OK] {pkg}  <- SHIP THIS ONE FILE (plain outer zip: encrypted payload"
          f" + IMPORT-START.md; password over a separate channel)")
    if args.aes:
        print("     NOTE: AES-256 — open with 7-Zip/WinRAR, NOT the Windows Explorer built-in extractor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())