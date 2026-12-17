# Same Repo on a New Machine (Windows or macOS)

**Role:** *Canonical.* You cloned (or are about to clone) **this repo** onto another machine —
possibly a completely bare one with no tools installed. Goal: a pipeline that compiles, lints,
tests, and talks to Unity via MCP. This doc is sufficient on its own; the guided executor is the
**`/machine-bootstrap` skill** (mechanical probe: `python Tools/bootstrap-check.py`).

Sections: §0 zero mile → §2 prerequisites → §3 bootstrap procedure → §4 linter chain →
§5 cross-OS notes → §6 MCP config & API keys → §7 autonomous-agent machines → §8 verification →
§9 Unity version.

*(§1 — the portable-vs-machine-local mental model — lives in [`README.md`](README.md), shared by
all deployment cases.)*

---

## 0. Zero mile — the only part done without an AI guide

`/machine-bootstrap` takes over once Claude Code runs inside the clone. Getting there is five
copy-paste steps (a new terminal after installs, so `PATH` updates apply):

```
# Windows (macOS: brew install git node instead of the two winget lines)
winget install Git.Git
winget install OpenJS.NodeJS.LTS
npm i -g @anthropic-ai/claude-code
git clone <repo-url> && cd <repo>
claude          # then type: /machine-bootstrap
```

Everything else — remaining tools, Unity, hooks, keys, verification — the skill walks you through.

---

## 2. Prerequisites (install once per machine)

Assume **nothing** is preinstalled. Order matters only where noted.

| # | Tool | Why the pipeline needs it | Windows | macOS |
|---|---|---|---|---|
| 0 | **Rosetta 2** (Apple Silicon only) | Unity 2021's bundled helpers (UnityPackageManager server etc.) are x86_64-only — without it the Editor dies seconds into project load with a **misleading** `Assertion failed: 's_EditorBuildSettings != NULL'` / `NSConcreteTask: task not launched` | — | `sudo softwareupdate --install-rosetta --agree-to-license` — **before first Unity launch** |
| 1 | **git** | clone; `git_hash` in snapshot; pre-commit hook | `winget install Git.Git` | Xcode CLT (installed by Homebrew) / `brew install git` |
| 2 | **Python 3** | every `Tools/*.py` + `Tools/hooks/*.py`, skill scripts | `winget install Python.Python.3.12` | `brew install python` |
| 3 | **Python deps** | packages the tooling imports — pinned in `requirements.txt` (`prompt-linker`, `pyyaml`, `pytest`) | `pip install -r requirements.txt` (after clone) | same |
| 4 | **.NET SDK** | host for the lint tool — *optional: only `Tools/lint-fix.py` cosmetics, playable mode works without it* | `winget install Microsoft.DotNet.SDK.8` | `brew install --cask dotnet-sdk` |
| 5 | **dotnet-format v5** | `Tools/lint-fix.py` — the SDK-bundled `dotnet format` **cannot** load Unity's legacy csproj; only the v5 global tool can — *optional, same reason; `convention-check` falls back to manual fixes* | `dotnet tool install -g dotnet-format` | same |
| 6 | **Node.js + Claude Code CLI** | runs the skills/agents/hooks | `winget install OpenJS.NodeJS.LTS` then `npm i -g @anthropic-ai/claude-code` (or the native installer) | `brew install node` then same |
| 7 | **uv / uvx** | launches the `nano-banana` MCP server (§6) — *optional if you skip image generation* | `winget install astral-sh.uv` | `brew install uv` |
| 8 | **Unity Hub + Unity Editor** | build/test the game; MCP editor bridge | Unity Hub → install the **exact** version from `ProjectSettings/ProjectVersion.txt` (§9) | same; pick the Apple Silicon build |
| 9 | **7-Zip** | only for `/pipeline-export` (`Export.md`) — *optional* | `winget install 7zip.7zip` | `brew install p7zip` |

PATH checks after installing:

- `dotnet-format --version` — the tool lands in `~/.dotnet/tools`; add that dir to `PATH` if not found.
- `python --version` — must resolve as **`python`**, not only `python3` (§5).
- `claude --version`, `git --version`, `dotnet --version`, `uvx --version`.

---

## 3. Bootstrap procedure

1. **Clone.** For a personal machine, your own GitHub auth. For an **agent machine**, generate a
   **new SSH key on that machine** for the bot account (never copy a key between machines) and set
   the repo-local bot identity — see §7 and `Docs/Git.md §1`.
2. **Wire git hooks** (per clone — git does not auto-activate them):
   `git config --local core.hooksPath Tools/git-hooks`
   This enables the four pre-commit gates: the secret guard and `path-verify` on every commit,
   plus `promptforge-check` and the pytest tooling suite (incl. the deploy-contract tests) when
   the commit touches pipeline files (`Docs/Git.md §4`).
3. **Python deps:** `pip install -r requirements.txt` (from the repo root).
4. **Install Unity** — the exact version from `ProjectSettings/ProjectVersion.txt` (currently
   `2021.3.45f2`, the last free 2021.3 LTS line — runs on a **Personal** license). A different
   patch can shift the bundled Roslyn and break the analyzers (§9). Apple Silicon: Rosetta 2
   first (§2 row 0).
5. **Open the project in Unity once.** Restores `Library/` (first import is slow), pulls packages
   from `Packages/manifest.json` (incl. `com.coplaydev.unity-mcp`).
6. **Set the external script editor, then regenerate project files.** On a fresh machine Unity has
   no external editor configured, and *Regenerate project files* silently does nothing without
   one. *Preferences → External Tools* → pick the installed IDE (VS/Rider/VS Code) → tick the
   generate checkboxes → **Regenerate project files**. Alternative:
   `Unity.CodeEditor.CodeEditor.CurrentEditor.SyncAll()` via UnityMCP `execute_code`. The linter
   (§4) is blind until root-level `.csproj` files exist.
7. **Recreate `.mcp.json`** from `.mcp.json.example` and walk the API keys (§6). The live file is
   git-ignored — a fresh clone does **not** have it.
8. **Wire the UnityMCP client.** The Unity package ships the server; register the Claude Code
   client from the editor: *Window → MCP for Unity → Auto-Setup* (or add the server manually per
   the package docs). Verify in a **new** Claude Code session that `mcp__UnityMCP__*` tools appear.
9. **Verify** — run `/machine-bootstrap` (or `python Tools/bootstrap-check.py` directly), fix what
   it flags, then run the full checklist (§8).

The skills, agents, conventions, and snapshot are already in the clone — nothing
to initialize. You are bootstrapping *tools*, not *content*.

---

## 4. The linter chain (all links must hold)

`Tools/lint-fix.py` is deterministic (no AI) but has the longest dependency chain of any tool.
All pieces, and where each comes from:

| Piece | Comes from | Breaks with |
|---|---|---|
| Analyzer DLLs | `Assets/Plugins/Analyzers/*.dll` — **in the repo** | analyzer-load warnings if Unity's Roslyn is newer (§9) |
| Style/severity config | `Assets/.editorconfig` + per-asmdef `Default.ruleset` — **in the repo** | — |
| `dotnet-format` **v5 global tool** | §2 row 5 — per machine | `ERROR: dotnet-format tool not found` → install it; check `~/.dotnet/tools` on `PATH` |
| Unity-generated `.csproj` at repo root | §3 step 6 — per machine, regenerate after adding files | `ERROR: no production csproj found` → redo §3 step 6 (external editor set? generate checkboxes ticked?) |
| Python 3 | §2 row 2 | — |

Smoke test: `python Tools/lint-fix.py --verify` → "clean" or a list of violations (both mean the
chain works); a tool error means a link above is missing.

---

## 5. Cross-OS notes (Windows ↔ macOS)

All `Tools/*.py` and `Tools/hooks/*.py` are **pure Python 3, cross-platform natively**: `pathlib`,
forward-slash literals, explicit UTF-8, self-located project root. No PowerShell anywhere.

- **`python` vs `python3` ⚠ (the one launcher concern).** The pipeline standardizes on **`python`**:
  `.claude/settings.json` hooks call `python Tools/hooks/<x>.py`, skills call `python Tools/<x>.py`.
  Windows installers provide `python`; recent Homebrew ships a `python` shim — if a host has only
  `python3`, add a `python` alias/symlink or **the hooks won't fire**. (`Tools/git-hooks/pre-commit`
  already falls back `python` → `python3`.)
- **Rosetta 2 is mandatory on Apple Silicon** before Unity 2021 runs — see §2 row 0 for the
  misleading failure signature it prevents.
- **Hook commands are shell-agnostic** — `settings.json` uses a relative command with no `"shell"`
  and no env vars, relying on cwd = project root; identical under sh/zsh/cmd.
- **Unity install location** differs (`C:\Program Files\Unity\Hub\Editor\<ver>` vs
  `/Applications/Unity/Hub/Editor/<ver>`). Nothing in the pipeline hardcodes it — keep it that way.
- **Line endings:** `.py`/`.md` are fine with either; scripts read explicit UTF-8.

---

## 6. MCP config & API keys

**`.mcp.json` is machine-local and git-ignored** (it holds real keys; the pre-commit secret guard
additionally refuses it — `Docs/Git.md §3`). A fresh clone has **no** `.mcp.json`. Recreate it by
copying the committed template:

```
# repo root
cp .mcp.json.example .mcp.json        # then paste real values into the env block
```

| Key | Used by | Skill / feature | Without it |
|---|---|---|---|
| `GEMINI_API_KEY` | `nano-banana` MCP server | `/gen-image` (image/sprite generation) | image generation unavailable; everything else works |

UnityMCP needs **no** key — it is a local Unity-editor bridge, registered from the editor (§3
step 8), not from `.mcp.json`.

What the AI must do during bootstrap:

1. **Report** the key table to the user — what each key unlocks.
2. **Ask them to fill values in** (into `.mcp.json`'s `env` block, or via environment variable).
3. **No key / feature unwanted → disable the dependent server** instead of leaving it broken:
   remove its entry from `.mcp.json`, and tell the user the dependent skill (`/gen-image`) stays
   inert until re-enabled. A missing **optional** key must never block the rest of the bootstrap.
4. **Never commit a real key.** Real values live only in the untracked `.mcp.json`; the template
   keeps `${GEMINI_API_KEY}`-style placeholders. If a real key ever lands in git history — rotate it.

---

## 7. Deploying for an autonomous agent machine

Extra requirements when the machine is a **worker** (unattended or semi-attended agent runs, test
verification, CI runner) rather than a human's desk.

**Identity & credentials**

- **Dedicated bot git identity, repo-local** (`Docs/Git.md §1`): commits/PRs go through the bot
  account, never a personal one. Generate a **new SSH key per machine** and add it to the bot's
  GitHub account — don't copy keys between machines. `gh auth login` as the bot; `gh auth setup-git`.
- **Claude Code auth:** attended = normal OAuth login in a GUI session. **Unattended** = generate
  a token with `claude setup-token` and export `CLAUDE_CODE_OAUTH_TOKEN` (on macOS an SSH session
  cannot read the GUI Keychain — OAuth login alone is not enough for headless runs).
  ⚠ Do **not** leave a stray `ANTHROPIC_API_KEY` in the environment unless API billing is the
  deliberate choice — it **silently wins** over the subscription auth.
- Optional keys (Gemini): usually skip on a worker — disable the server per §6 rather than
  shipping a broken one.

**Machine posture**

- The Unity **Editor must be open** for the UnityMCP bridge — so the machine needs a live GUI
  session: **auto-login ON**, prevent-sleep ON (display sleep is fine), macOS **FileVault OFF**
  (otherwise a reboot blocks on a local password before SSH comes up).
- Give the machine a **DHCP reservation** (stable address) and, on macOS, a short local hostname
  (`<name>.local`).
- Remote control: **SSH + tmux** for Claude/scripts/git (`tmux new -A -s agent` → run `claude` →
  detach; survives disconnects); **VNC/Screen Sharing or RustDesk** for anything GUI (Unity
  Editor, Hub dialogs, OAuth browser steps).
- **One project copy per Editor** — two processes cannot hold the same clone
  (`Temp/UnityLockfile`). A CI runner or second Editor needs a **separate clone/worktree**.

**Known gotchas (hit live)**

- `mcp__UnityMCP__*` tools may fail to register inside a harness **sub-agent** even when the main
  session sees them. Verify MCP registration on the worker **before** relying on sub-agent or
  headless `/work-cycle` runs — `Tools/run-work-cycle.py`, the unattended entry point,
  fail-fasts with `BLOCKED unity-mcp-unreachable` when the bridge is down (raw JSON-RPC to
  the bridge port is the fallback).
- After a script/scene change, wait for `isCompiling`/`isUpdating == false` before `run_tests` —
  otherwise spurious red.

**Security scope**

- The dedicated machine is the **trust boundary**: an agent on it can reach the LAN and any
  credentials stored on it. Acceptable while runs are attended/supervised. **Before any unattended
  24/7 worker**, add network containment (router segmentation) — do not skip this step silently.

---

## 8. Verification checklist (bootstrap is done when this is green)

`python Tools/bootstrap-check.py` automates the tool-presence half (per-OS install hints for
anything missing); the rest exercises the pipeline itself:

| Check | Command | Expect |
|---|---|---|
| Tooling present | `python Tools/bootstrap-check.py` | `Status: OK` |
| Pipeline paths intact | `python Tools/path-verify.py` | exit 0, no broken refs |
| Tooling unit tests | `python -m pytest Tools/tests/ -q` | all green |
| Linter chain (§4) | `python Tools/lint-fix.py --verify` | "clean" or listed violations — not a tool error |
| Compiled prompts in sync | `python Tools/promptforge-check.py` | in sync |
| Hook scripts run | `python Tools/hooks/session-start-check.py` (exit 0); `printf '%s' '{"tool_name":"mcp__UnityMCP__create_script","tool_input":{"path":"Assets/Foo.cs"}}' \| python Tools/hooks/block-mcp-cs-edit.py` (deny JSON) | as noted |
| Hooks fire | start a new Claude Code session | SessionStart check runs without shell error |
| MCP bridge up | Unity open → new Claude session | `mcp__UnityMCP__*` tools registered |
| End-to-end (recommended) | open the base scene and do a smoke play run with the Editor open | no console errors |

Triage: *"dotnet-format tool not found"* → §2 row 5. *"No production csproj"* → §3 step 6.
Hooks silent → §5 `python` launcher note. `.mcp.json` missing → §6.

---

## 9. Adapting to the installed Unity version

- Pin to `ProjectSettings/ProjectVersion.txt` **exactly** — same build on every machine, no skew.
  Do not "upgrade while porting"; that is a separate, deliberate step.
- The analyzer DLLs in `Assets/Plugins/Analyzers/` are matched to the Roslyn bundled with this
  Unity (2021.3-era). If you see analyzer-load warnings after a Unity change, refresh those DLLs
  to versions matching the new Roslyn and re-run `python Tools/lint-fix.py --verify`.
