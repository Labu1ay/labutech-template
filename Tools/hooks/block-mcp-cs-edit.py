"""
block-mcp-cs-edit.py - PreToolUse hook on Unity MCP script tools.
Cross-platform port of block-mcp-cs-edit.ps1.

Enforces the project rule no-mcp-for-cs-files: C# scripts are created/edited with Write/Edit,
never via Unity MCP. Reads the PreToolUse payload on stdin and prints a deny decision when the
call targets a .cs file. See Assets/!AI/Docs/Hooks.md.
"""

import json
import re
import sys

# Script-specific MCP tools inherently operate on C# -> always deny.
SCRIPT_TOOLS = ("create_script", "manage_script", "delete_script", "script_apply_edits")
REASON = ("Project rule no-mcp-for-cs-files: create/edit C# scripts with the Write/Edit tools, "
          "not via Unity MCP. Use Write for new .cs files and Edit for changes, then refresh "
          "Unity (manage_editor / refresh_unity).")


def main():
    raw = sys.stdin.read()
    tool = ""
    payload = ""
    try:
        j = json.loads(raw)
        tool = str(j.get("tool_name", ""))
        payload = json.dumps(j.get("tool_input", {}), separators=(",", ":"))
    except (ValueError, TypeError):
        pass

    is_script_tool = any(tool.endswith(t) for t in SCRIPT_TOOLS)
    # Generic MCP text editor (apply_text_edits) -> deny only when a .cs path is involved.
    touches_cs = bool(re.search(r'\.cs(\\?")|\.cs\b', payload))

    if is_script_tool or touches_cs:
        out = {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                      "permissionDecision": "deny",
                                      "permissionDecisionReason": REASON}}
        print(json.dumps(out, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
