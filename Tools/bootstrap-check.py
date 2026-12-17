"""bootstrap-check.py - read-only machine-bootstrap probe (no AI, changes nothing).

Checks that a fresh machine has everything the pipeline needs and that the clone has been
brought to a working state. One line per check, per-OS install hint for anything missing.
Companion of Assets/!AI/Docs/Deployment/NewMachine.md (the doc owns the why); driven
interactively by the /machine-bootstrap skill.

Usage:
  python Tools/bootstrap-check.py           # human-readable report, exit 1 if a REQUIRED check fails
  python Tools/bootstrap-check.py --json    # machine-readable results

Statuses:
  [OK]   check passed
  [MISS] REQUIRED item absent -> Status: MISSING_REQUIRED, exit 1
  [WARN] should be fixed, but does not fail the run (optional tool, version drift, GUI step pending)
  [INFO] informational only
"""

import argparse
import json
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
IS_WINDOWS = platform.system() == "Windows"
IS_MACOS = platform.system() == "Darwin"

# per-OS install hints, keyed by probe name ("win", "mac") - mirrors NewMachine.md section 2
HINTS = {
    "python-launcher": {
        "win": "winget install Python.Python.3.12",
        "mac": "brew install python  (must resolve as 'python', not only 'python3' - add a shim/alias)",
    },
    "git": {"win": "winget install Git.Git", "mac": "xcode-select --install  (or brew install git)"},
    "dotnet": {"win": "winget install Microsoft.DotNet.SDK.8", "mac": "brew install --cask dotnet-sdk"},
    "dotnet-format": {
        "win": "dotnet tool install -g dotnet-format  (then add %USERPROFILE%\\.dotnet\\tools to PATH)",
        "mac": "dotnet tool install -g dotnet-format  (then add ~/.dotnet/tools to PATH)",
    },
    "claude": {
        "win": "npm i -g @anthropic-ai/claude-code  (needs Node: winget install OpenJS.NodeJS.LTS)",
        "mac": "npm i -g @anthropic-ai/claude-code  (needs Node: brew install node)",
    },
    "uvx": {"win": "winget install astral-sh.uv", "mac": "brew install uv"},
    "7z": {"win": "winget install 7zip.7zip", "mac": "brew install p7zip"},
    "rosetta": {"win": "", "mac": "sudo softwareupdate --install-rosetta --agree-to-license"},
    "pip-deps": {"win": "pip install -r requirements.txt", "mac": "pip install -r requirements.txt"},
    "hooks-path": {
        "win": "git config --local core.hooksPath Tools/git-hooks",
        "mac": "git config --local core.hooksPath Tools/git-hooks",
    },
    "mcp-json": {
        "win": "copy .mcp.json.example .mcp.json  (then fill real keys - NewMachine.md section 6)",
        "mac": "cp .mcp.json.example .mcp.json  (then fill real keys - NewMachine.md section 6)",
    },
    "unity": {
        "win": "Unity Hub -> install the exact version from ProjectSettings/ProjectVersion.txt",
        "mac": "Unity Hub -> install the exact version (Apple Silicon build; Rosetta 2 first)",
    },
    "library": {"win": "open the project in Unity once (restores Library/, imports packages)",
                "mac": "open the project in Unity once (restores Library/, imports packages)"},
    "csproj": {
        "win": "Unity: Preferences -> External Tools -> set editor + Regenerate project files",
        "mac": "Unity: Preferences -> External Tools -> set editor + Regenerate project files",
    },
}


def hint(name):
    h = HINTS.get(name, {})
    return h.get("win" if IS_WINDOWS else "mac", h.get("mac", ""))


def parse_requirements(path):
    """-> {package: pinned_version} from a `pkg==ver` requirements file (comments stripped)."""
    pins = {}
    if not path.exists():
        return pins
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        m = re.match(r"^([A-Za-z0-9._-]+)==([A-Za-z0-9._-]+)$", line)
        if m:
            pins[m.group(1)] = m.group(2)
    return pins


def expected_unity_version(root):
    """-> version string from ProjectSettings/ProjectVersion.txt, or None."""
    f = root / "ProjectSettings" / "ProjectVersion.txt"
    if not f.exists():
        return None
    m = re.search(r"m_EditorVersion:\s*(\S+)", f.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def production_assemblies(root):
    """-> [asmdef name] for production assemblies (excludes Assets/Plugins), as lint-fix does."""
    names = []
    assets = root / "Assets"
    if not assets.exists():
        return names
    for asmdef in assets.rglob("*.asmdef"):
        if "Plugins" in asmdef.parts:
            continue
        try:
            name = json.loads(asmdef.read_text(encoding="utf-8-sig")).get("name")
        except (OSError, json.JSONDecodeError):
            continue
        if name:
            names.append(name)
    return names


def git_local_config(key):
    try:
        out = subprocess.run(["git", "config", "--local", key], cwd=REPO_ROOT,
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def main():
    ap = argparse.ArgumentParser(description="machine-bootstrap read-only probe")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()

    results = []  # (status, name, detail)

    def add(status, name, detail=""):
        results.append({"status": status, "name": name, "detail": detail})

    # --- CLI tools on PATH -------------------------------------------------
    add("OK" if shutil.which("python") else "MISS", "python-launcher",
        "python on PATH (hooks call `python`, not python3)")
    # dotnet + dotnet-format host only Tools/lint-fix.py - optional cosmetics in
    # playable mode (ArtifactsDisposition: "lint-fix.py (optional in playable)");
    # convention-check falls back to manual fixes without them.
    for tool, required in (("git", True), ("dotnet", False), ("dotnet-format", False),
                           ("claude", True), ("uvx", False), ("7z", False)):
        found = shutil.which(tool) or (not IS_WINDOWS and tool == "7z" and
                                       (shutil.which("7za") or shutil.which("7zz")))
        status = "OK" if found else ("MISS" if required else "WARN")
        add(status, tool, "" if found else ("optional" if not required else ""))

    # --- Python deps vs requirements.txt pins ------------------------------
    pins = parse_requirements(REPO_ROOT / "requirements.txt")
    try:
        from importlib import metadata
    except ImportError:  # pragma: no cover (py<3.8 unsupported anyway)
        metadata = None
    for pkg, pinned in pins.items():
        if metadata is None:
            add("WARN", f"pip:{pkg}", "cannot verify (importlib.metadata unavailable)")
            continue
        try:
            installed = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            add("MISS", f"pip:{pkg}", f"pinned {pinned}; not installed -> {hint('pip-deps')}")
            continue
        if installed == pinned:
            add("OK", f"pip:{pkg}", installed)
        else:
            add("WARN", f"pip:{pkg}", f"installed {installed}, pinned {pinned}")

    # --- Rosetta 2 on Apple Silicon ----------------------------------------
    if IS_MACOS and platform.machine() == "arm64":
        present = Path("/Library/Apple/usr/share/rosetta/rosetta").exists()
        add("OK" if present else "MISS", "rosetta",
            "required before Unity 2021 runs on Apple Silicon")

    # --- Repo wiring --------------------------------------------------------
    hooks = git_local_config("core.hooksPath")
    add("OK" if hooks == "Tools/git-hooks" else "WARN", "hooks-path",
        f"core.hooksPath = {hooks or '(unset)'}")
    identity = git_local_config("user.name")
    add("OK" if identity else "INFO", "git-identity",
        f"repo-local user.name = {identity}" if identity else
        "repo-local user.name unset - set it (agent machine: bot identity, Docs/Git.md)")

    # --- Unity ---------------------------------------------------------------
    expected = expected_unity_version(REPO_ROOT)
    if expected:
        candidates = [Path(r"C:\Program Files\Unity\Hub\Editor") / expected / "Editor" / "Unity.exe",
                      Path("/Applications/Unity/Hub/Editor") / expected / "Unity.app"]
        installed = any(c.exists() for c in candidates)
        add("OK" if installed else "WARN", "unity",
            f"expected {expected}" + ("" if installed else " - not found in the default Hub path"
                                                           " (fine if installed elsewhere)"))
    else:
        add("WARN", "unity", "ProjectSettings/ProjectVersion.txt not found")

    add("OK" if (REPO_ROOT / "Library").is_dir() else "WARN", "library",
        "Library/ present (project opened in Unity at least once)")

    # --- Linter chain: csproj per production asmdef -------------------------
    missing = [n for n in production_assemblies(REPO_ROOT)
               if not (REPO_ROOT / f"{n}.csproj").exists()]
    if missing:
        add("WARN", "csproj", f"no csproj for: {', '.join(sorted(missing))}")
    else:
        add("OK", "csproj", "all production assemblies have csproj")

    # --- MCP config ----------------------------------------------------------
    mcp = REPO_ROOT / ".mcp.json"
    if not mcp.exists():
        add("WARN", "mcp-json", ".mcp.json missing (git-ignored; recreate from .mcp.json.example)")
    else:
        text = mcp.read_text(encoding="utf-8")
        if "${GEMINI_API_KEY}" in text:
            add("INFO", "mcp-json", "GEMINI_API_KEY still a placeholder - /gen-image inert until filled")
        else:
            add("OK", "mcp-json", "present")

    # --- Report --------------------------------------------------------------
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            line = f"[{r['status']}] {r['name']}"
            if r["detail"]:
                line += f" - {r['detail']}"
            if r["status"] in ("MISS", "WARN") and hint(r["name"]):
                line += f"\n       fix: {hint(r['name'])}"
            print(line)
    misses = [r for r in results if r["status"] == "MISS"]
    if not args.json:
        print(f"\nStatus: {'MISSING_REQUIRED' if misses else 'OK'}"
              f" ({sum(1 for r in results if r['status'] == 'OK')} ok,"
              f" {len(misses)} missing,"
              f" {sum(1 for r in results if r['status'] == 'WARN')} warnings)")
    return 1 if misses else 0


if __name__ == "__main__":
    sys.exit(main())
