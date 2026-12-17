"""
session-start-check.py - SessionStart hook.
Cross-platform port of session-start-check.ps1.

Surfaces, mechanically (not by prompt), orphaned/active sessions (a status the close step
never flipped to completed). Emits a SessionStart additionalContext block so the fact
lands in the model context. See Assets/!AI/Docs/Hooks.md.

No snapshot-freshness check: ProjectSnapshot.yaml is updated together with the code it
describes.

Self-locating (project root from this file's path), so the hook command needs no env var.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    lines = []

    # Orphaned / active sessions (status the close step never flipped to completed)
    active = []
    agentops = ROOT / "Assets/!AI/AgentOps"
    if agentops.is_dir():
        for d in sorted(agentops.glob("Session_*")):
            sm = d / "Session.md"
            if sm.is_file():
                m = re.search(r"status:\s*(in_progress|paused|interrupted)",
                              sm.read_text(encoding="utf-8", errors="replace"))
                if m:
                    active.append(f"{d.name} [{m.group(1)}]")
    if active:
        lines.append("Active/orphaned session(s) detected: " + ", ".join(active)
                     + ". Run /work-cycle to resume or idempotently close them.")

    if lines:
        ctx = "AgentOps session-start check:\n- " + "\n- ".join(lines)
        out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}
        print(json.dumps(out, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
