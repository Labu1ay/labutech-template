#!/usr/bin/env python3
"""Prompt-linker deploy-freshness gate.

Verifies the deployed `.claude/skills/**` are in sync with the `PlayableForge~` source
(the only prompt-linker config in this playable-only repo). `prompt-linker deploy
--check` catches "edited the skeleton but forgot to redeploy" drift.

Usage:
  python Tools/promptforge-check.py            # always check (manual / CI)
  python Tools/promptforge-check.py --staged   # pre-commit: skip unless a relevant path is staged;
                                               # warn-and-skip if the prompt-linker package is absent
Exit: 0 = in sync (or nothing to check / tool absent in --staged mode); 1 = drift.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Config -> the deployed-skill prefixes it generates. A config is GATED only when its
# deploy-receipt.json exists (deployed here); a source-only config (e.g. an undeployed
# config in a freshly staged export) is skipped — nothing is deployed from it, so there
# is nothing to drift.
CONFIGS: dict[str, tuple[str, ...]] = {
    "Assets/!AI/PlayableForge~": (
        "Assets/!AI/PlayableForge~/",
        ".claude/skills/work-cycle/",
        ".claude/skills/scope-planning/",
        ".claude/skills/resource-scout/",
    ),
}


def _deployed_configs() -> dict[str, tuple[str, ...]]:
    return {cfg: prefixes for cfg, prefixes in CONFIGS.items()
            if (REPO_ROOT / cfg / "deploy-receipt.json").exists()}


def _staged_paths() -> list[str]:
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=d"],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    return [p for p in out.stdout.splitlines() if p.strip()]


def _prompt_linker_available() -> bool:
    return subprocess.run(
        [sys.executable, "-m", "prompt_linker", "--version"],
        cwd=REPO_ROOT, capture_output=True, text=True,
    ).returncode == 0


def main(argv: list[str]) -> int:
    staged_mode = "--staged" in argv

    deployed = _deployed_configs()
    if not deployed:
        return 0  # no config is deployed in this repo — nothing to gate

    if staged_mode:
        staged = _staged_paths()
        deployed = {cfg: prefixes for cfg, prefixes in deployed.items()
                    if any(p.startswith(prefixes) for p in staged)}
        if not deployed:
            return 0  # nothing config-relevant in this commit
        if not _prompt_linker_available():
            print("promptforge-check: prompt-linker not installed — skipping deploy gate "
                  "(install with `pip install -r requirements.txt`)", file=sys.stderr)
            return 0  # don't block a contributor who lacks the tool
    elif not _prompt_linker_available():
        print("promptforge-check: prompt-linker not installed "
              "(`pip install -r requirements.txt` or `python -m prompt_linker`)", file=sys.stderr)
        return 1

    rc = 0
    for cfg in deployed:
        result = subprocess.run(
            [sys.executable, "-m", "prompt_linker", "deploy", cfg, "--root", ".", "--check"],
            cwd=REPO_ROOT,
        )
        if result.returncode != 0:
            print(f"promptforge-check: deploy drift. Re-run: python -m prompt_linker deploy \"{cfg}\" "
                  f"--root . --force", file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
