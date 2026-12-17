"""
lint-fix.py - deterministic (non-AI) convention autofix via dotnet-format.
Cross-platform port of the former lint-fix.ps1.

Applies the IDE code-style fixes (braces, expression bodies) and analyzer code fixes
(UNT rules) whose severities are raised by the per-asmdef Default.ruleset files. Rule
meaning lives in Assets/!AI/CodeConvention/Linter/.

Usage:
  python Tools/lint-fix.py                          # fix all production assemblies
  python Tools/lint-fix.py --include Assets/Scripts/Combo/   # fix only the listed files/folders
  python Tools/lint-fix.py --verify                 # check-only: nonzero exit if dirty, changes nothing

Called by the work-cycle Phase 3 completion gate (after compile-clean, before the test
gate) and usable standalone / as a pre-commit check.

Requires (unchanged from the PowerShell version - these are environment, not language):
  - the dotnet-format GLOBAL TOOL v5 (`dotnet tool install -g dotnet-format`). The
    `dotnet format` bundled with the .NET SDK cannot load Unity's legacy-style csproj on
    this machine (missing BuildHost-net472 executable); the v5 tool can.
  - Unity-generated .csproj files. Regenerate after adding files (open the C# project, or
    Unity.CodeEditor.CodeEditor.CurrentEditor.SyncAll()).

Production projects are discovered from .asmdef files under Assets/, excluding
Assets/Plugins/ (third-party/reference code is silenced, not fixed).
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Assemblies whose name starts with any of these prefixes are outside the lint
# scope by convention: "Legacy*" marks quarantined legacy code wrapped into an
# asmdef during an existing-project import (Docs/Deployment/ImportExistingProject.md
# §5). Quarantined code keeps its own style (minimal-diff rule) and must never be
# auto-formatted.
EXCLUDED_ASMDEF_PREFIXES = ("Legacy",)

# Optional per-project exclusion list, for PRE-EXISTING legacy assemblies that
# cannot take the Legacy* name (renaming an asmdef breaks InternalsVisibleTo,
# by-name references, link.xml, reflection). Absent file = no exclusions.
LINT_SCOPE_FILE = Path("Assets/!AI/Settings/LintScope.yaml")


def load_excluded_assemblies(repo_root):
    """Exact assembly names listed under `exclude_assemblies:` in
    Assets/!AI/Settings/LintScope.yaml, or an empty set if the file is absent."""
    path = repo_root / LINT_SCOPE_FILE
    if not path.exists():
        return frozenset()
    try:
        import yaml
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return frozenset(data.get("exclude_assemblies") or [])
    except Exception as exc:  # malformed file must not kill the lint gate
        print(f"WARNING: could not parse {path}: {exc}", file=sys.stderr)
        return frozenset()


def discover_assembly_names(assets_root, excluded=frozenset()):
    """Production assembly names from .asmdef files under assets_root, honoring
    the exclusions: Assets/Plugins/ (third-party, silenced not fixed),
    EXCLUDED_ASMDEF_PREFIXES (quarantined legacy by name convention), and the
    optional `excluded` set (LintScope.yaml)."""
    names = []
    for asmdef in assets_root.rglob("*.asmdef"):
        if "Plugins" in asmdef.parts:
            continue
        try:
            name = json.loads(asmdef.read_text(encoding="utf-8-sig")).get("name")
        except (OSError, json.JSONDecodeError):
            continue
        if not name:
            continue
        if name.startswith(EXCLUDED_ASMDEF_PREFIXES) or name in excluded:
            print(f"note: skipping quarantined assembly '{name}' "
                  "(outside the lint scope)")
            continue
        names.append(name)
    return names


def main():
    ap = argparse.ArgumentParser(description="dotnet-format convention autofix")
    ap.add_argument("--include", nargs="*", default=None,
                    help="files/folders to limit the fix to")
    ap.add_argument("--verify", action="store_true",
                    help="check-only: nonzero exit if dirty, changes nothing")
    args = ap.parse_args()

    if shutil.which("dotnet-format") is None:
        print("ERROR: dotnet-format tool not found. Install it with: "
              "dotnet tool install -g dotnet-format", file=sys.stderr)
        return 1

    projects = []
    excluded = load_excluded_assemblies(REPO_ROOT)
    for name in discover_assembly_names(REPO_ROOT / "Assets", excluded):
        csproj = REPO_ROOT / f"{name}.csproj"
        if csproj.exists():
            projects.append(csproj)
        else:
            print(f"WARNING: no csproj for assembly '{name}' - regenerate project files "
                  "from Unity.", file=sys.stderr)

    if not projects:
        print("ERROR: no production csproj found - open the project in Unity / regenerate "
              "project files first.", file=sys.stderr)
        return 1

    exit_code = 0
    for project in projects:
        fmt_args = [str(project), "--fix-style", "warn", "--fix-analyzers", "warn",
                    "--verbosity", "minimal"]
        if args.include:
            fmt_args.append("--include")
            fmt_args += [p.replace("\\", "/") for p in args.include]
        if args.verify:
            fmt_args.append("--check")
        print(f"== dotnet-format {project.name} ==")
        result = subprocess.run(["dotnet-format", *fmt_args], stderr=subprocess.DEVNULL)
        if result.returncode != 0:
            exit_code = result.returncode

    if args.verify and exit_code != 0:
        print("lint-fix: violations found (verify mode - nothing changed).")
    elif exit_code != 0:
        print("lint-fix: dotnet-format reported errors - see output above.")
    else:
        print("lint-fix: clean.")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
