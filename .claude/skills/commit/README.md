# `/commit` Skill

> Commit staged changes and push with safety checks — warns about related unstaged files, handles protected branches, and writes a clean English commit message.

---

## Usage

```
/commit
```

No arguments required. The skill reads the current git state and guides you through the rest interactively.

---

## Features

| # | Feature | Behaviour |
|---|---------|-----------|
| 1 | **Unstaged file check** | Detects files that are modified/untracked but not staged; warns if they appear related to the staged work and asks whether to include them. |
| 2 | **Protected branch guard** | On `main`, `master`, `dev`, or `develop` — proposes a new branch name (`feature/…` or `fix/…`) based on the diff content, shows the source branch, and waits for your approval before creating it. |
| 3 | **Commit message authoring** | Analyses `git diff --cached` and writes a subject + body in English, imperative mood. Never mentions AI, agents, or tooling. Shows the message for your approval before committing. |
| 4 | **Push** | Runs `git push -u origin <branch>` and reports the result. Shows the full error and stops if the push fails. |

---

## Workflow

```
/commit
   │
   ├─ 1. Read git state
   │       git status, diff --cached, branch, log
   │
   ├─ 2. Warn about related unstaged/untracked files
   │       → user picks which (if any) to stage
   │
   ├─ 3. Protected branch?
   │       YES → propose new branch name + source branch
   │             → wait for user approval / custom name
   │             → git checkout -b <name>
   │       NO  → commit to current branch
   │
   ├─ 4. Compose commit message (English)
   │       → show to user → wait for approval
   │
   ├─ 5. git commit -m "<subject>" -m "<body>"
   │
   └─ 6. git push -u origin <branch>
```

---

## Protected branches

The following branches are considered protected and will **always** trigger a new-branch prompt:

- `main`
- `master`
- `dev`
- `develop`

---

## Commit message rules

- Subject ≤ 72 characters, imperative mood (*Add*, *Fix*, *Refactor* — not *Added*, *Fixed*)
- Body separated by a blank line; explains *why*, not just *what*
- Always in **English**
- Must **not** mention: AI, Claude, assistant, agent, automated, generated, any tool name, or include `Co-Authored-By` trailers

---

## Requirements

- Git must be initialised in the project (`git init`)
- At least one file must be staged (`git add …`) before invoking `/commit`
- Remote `origin` must be configured for the push step

---

## Files

```
.claude/skills/commit/
├── SKILL.md      # Claude instructions (loaded on /commit)
└── README.md     # This file
```
