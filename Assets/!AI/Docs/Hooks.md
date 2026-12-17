# AI Hooks — prompt rules moved into mechanical enforcement

**Role:** *Mirror.* Canonical = `.claude/settings.json` (`hooks` block) + the scripts under
`Tools/hooks/`. If this doc and the scripts disagree, the scripts win.

## Why this file exists

Several AgentOps invariants used to live as **prompt rules** — "at the start of every chat
check…", "never edit `.cs` via MCP…". Prompts decay over long sessions; hooks execute every
time. This page records which rules migrated to hooks, so a reader knows the rule is now
enforced by the harness, not by the agent remembering it. (Origin: MetaImprovements MI-003.)

## Active hooks

| Event | Matcher | Script | What it does |
|---|---|---|---|
| `SessionStart` | — (all session starts) | `Tools/hooks/session-start-check.py` | Surfaces, as injected context: any `Session_*/Session.md` with `status: in_progress\|paused\|interrupted` → orphaned/active-session notice. (No snapshot-freshness check: the playable pipeline's snapshots have no freshness contract.) |
| `PreToolUse` | `mcp__UnityMCP__{create_script,manage_script,apply_text_edits,script_apply_edits,delete_script}` | `Tools/hooks/block-mcp-cs-edit.py` | Enforces **no-mcp-for-cs-files**. Denies the call with a redirect to Write/Edit. Script-specific tools are always denied; the generic `apply_text_edits` is denied only when the payload targets a `.cs` path (other file types pass through). |

## Rules that migrated (and where the prompt version lived)

- **Orphaned-session detection** — previously only surfaced when the next `/work-cycle` ran
  its Step 0 reconciliation. The SessionStart hook now flags it at every session start.
- **No MCP for `.cs` files** — was a stored project preference / prompt expectation. Now a
  deterministic PreToolUse guard.

## Conventions for hook scripts

- Live under `Tools/hooks/`; wired in `.claude/settings.json` with a **relative** command
  (`python Tools/hooks/<x>.py`, no `"shell"`, no env var) — cross-platform, relying on the hook
  running with cwd = project root. `session-start-check.py` also self-locates the project root
  from its own path, so its file reads work regardless of cwd.
- **Python 3** (cross-platform; the former PowerShell versions were Windows-only — MI-014). Read
  the stdin payload via `sys.stdin.read()`; emit decisions as compact JSON
  (`hookSpecificOutput.{permissionDecision,additionalContext}`).
- **Keep hooks few and fast** — each fires often; a slow hook taxes every turn (SessionStart
  capped at 15s, the PreToolUse guard at 10s).

## Managing hooks

- Review / disable interactively with `/hooks`. After editing `settings.json`, hooks only
  take effect once the config is reloaded — open `/hooks` once or restart the session if a
  freshly-added hook does not fire.
- Test a script in isolation (production-like, via OS stdin):
  `echo '<json>' | python Tools/hooks/<script>.py`.