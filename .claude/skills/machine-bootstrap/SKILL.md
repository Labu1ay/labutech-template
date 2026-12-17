---
name: machine-bootstrap
description: Initializes this repo on a new machine (Windows or macOS) — probes for missing tools with Tools/bootstrap-check.py, proposes per-OS installs, wires git hooks and MCP config, walks API keys, and drives the clone to a verified working state. Trigger with /machine-bootstrap, "разверни репо на этой машине", "инициализируй машину", "настрой окружение", "bootstrap this machine", "set up this machine".
---

# Skill: /machine-bootstrap

## Goal

Bring a fresh clone of this repo on a possibly-bare machine to a **verified working pipeline**:
tools installed, git hooks wired, Unity opened and project files generated, MCP configured, keys
handled, verification checklist green. The canonical *content* (what/why, full tables, gotchas)
is `Assets/!AI/Docs/Deployment/NewMachine.md` — read it first; this skill is the guided
executor. The mechanical probe is `Tools/bootstrap-check.py` (read-only, no AI).

Scope guard: this skill is for **this repo on a new machine**. Porting the pipeline into another
project is `Docs/Deployment/ImportNewProject.md` / `ImportExistingProject.md` — not this skill.

---

## Step 0 — Read the doc, detect the situation

1. Read `Assets/!AI/Docs/Deployment/NewMachine.md` (skip §7 unless Step 5 applies).
2. Ask once (or infer from the user's request): is this a **personal dev machine** or an
   **autonomous agent/worker machine**? The answer gates Step 5.

## Step 1 — Probe

```
python Tools/bootstrap-check.py
```

- If even `python` is missing, the probe can't run — fall back to walking `NewMachine.md` §2
  manually, starting with Python for the user's OS, then return here.
- The probe prints `[OK]/[MISS]/[WARN]/[INFO]` lines with a per-OS `fix:` hint for each gap, and
  `Status: OK | MISSING_REQUIRED`.

## Step 2 — Close the gaps

For each `[MISS]`/`[WARN]`, propose the printed fix. Rules of engagement:

- **CLI installs** (`winget`/`brew`/`pip`/`dotnet tool`) — run them with the user's consent;
  re-run the probe after each batch.
- **GUI steps you cannot do** — Unity Hub install of the exact version, opening the project the
  first time, *External Tools → set editor + Regenerate project files*, MCP-for-Unity Auto-Setup
  — give the user the exact click-path from `NewMachine.md` §3 and wait for confirmation.
- **PATH problems** (dotnet-format in `~/.dotnet/tools`, `python` vs `python3` on macOS) —
  diagnose per `NewMachine.md` §5 before re-installing anything.
- A missing **optional** item (`uvx`, `7z`, a key) must never block the rest — offer to skip or
  disable (see Step 4).

## Step 3 — Wire the repo

```
git config --local core.hooksPath Tools/git-hooks
pip install -r requirements.txt        # if the probe flagged pins
```

Identity: personal machine → leave the user's own git identity; agent machine → repo-local bot
identity + a **new** SSH key for this machine, per `Docs/Git.md` §1.

## Step 4 — MCP config & keys

If `.mcp.json` is missing: copy `.mcp.json.example` → `.mcp.json`, then walk the key table from
`NewMachine.md` §6 — report what each key unlocks, ask the user to fill values in. If a key is
declined, **remove that server's entry** from `.mcp.json` and say which skill goes inert
(`/gen-image`). Never write a real key into any tracked file. UnityMCP is wired from the Unity
editor (Auto-Setup), not from `.mcp.json`.

## Step 5 — Agent-machine extras (only if Step 0 said "worker")

Walk `NewMachine.md` §7: bot identity + per-machine SSH key, `claude setup-token` +
`CLAUDE_CODE_OAUTH_TOKEN` for unattended runs, the `ANTHROPIC_API_KEY`-silently-wins warning,
keep-awake/auto-login posture, one-project-copy-per-Editor, the sub-agent MCP registration
gotcha, and the security boundary note (no unattended 24/7 before network containment).

## Step 6 — Verify (Definition of Done)

Run the `NewMachine.md` §8 checklist end-to-end:

```
python Tools/bootstrap-check.py        # Status: OK
python Tools/path-verify.py            # exit 0
python -m pytest Tools/tests/ -q       # green
python Tools/lint-fix.py --verify      # optional cosmetics - skip if dotnet/dotnet-format absent
python Tools/promptforge-check.py      # in sync
python Tools/hooks/session-start-check.py   # exit 0
```

Plus in-session: confirm `mcp__UnityMCP__*` tools register in a fresh session with the Editor
open; recommend a smoke play run of the base scene as the end-to-end proof.

## Step 7 — Report

```
Machine Bootstrap Report — YYYY-MM-DD  (Windows|macOS, <machine role>)

  Installed this run:   <list or none>
  User GUI steps done:  <Unity version, project opened, csproj regenerated, MCP auto-setup>
  Keys:                 <filled | server disabled (which)>
  Verification:         <each §8 check: pass/fail>

  Status: READY | BLOCKED on <item>
```

Do not report READY unless every required check in Step 6 actually passed in this session.

## Step 8 — Offer the pipeline tour (READY only)

After a READY report, ask the user whether they want a walkthrough of what the pipeline can do —
its capabilities, advantages, and how the pieces fit. On yes, read
`Assets/!AI/Docs/PipelineOverview.md` and retell it conversationally (grouped by subsystem, in
the user's language) — do not paste the file. Skip the offer when the machine role is an
unattended worker or the user is clearly the pipeline's author.
