# `/pr` Skill

> Open a pull request (GitHub) or merge request (GitLab) from the current branch — auto-detects the platform, confirms the target branch with you, then writes a concise English title and description from the actual diff.

---

## Usage

```
/pr
```

No arguments required. The skill detects your platform, reads the git state, and guides you interactively.

---

## Platform support

| Platform | Detection | CLI used | Term |
|----------|-----------|----------|------|
| **GitHub** | remote URL contains `github.com` | `gh pr create` | Pull Request (PR) |
| **GitLab** | any other host (incl. self-hosted) | `glab mr create` | Merge Request (MR) |

If the platform is ambiguous (custom domain), the skill falls back to whichever CLI responds to `auth status`.

---

## Features

| # | Feature | Behaviour |
|---|---------|-----------|
| 1 | **Platform auto-detection** | Reads `git remote get-url origin` and picks `gh` or `glab` automatically. |
| 2 | **Target branch confirmation** | Always asks before opening. Default is `develop`; you can type any other branch. Validates the target exists on the remote. |
| 3 | **Same-branch guard** | Stops immediately if source == target. |
| 4 | **CLI auth check** | Verifies auth for the detected platform before doing anything. Stops with login instructions if not authenticated. |
| 5 | **PR/MR authoring** | Analyses commits and diff to write a title + structured description. Shows the draft for approval before submitting. |
| 6 | **PR/MR creation** | Runs the appropriate CLI command and prints the URL on success. Shows the full error and stops on failure. |

---

## Workflow

```
/pr
  │
  ├─ 1. Detect platform from remote URL (github.com → gh, else → glab)
  │       Check CLI auth
  │       Read branch, commits ahead, diff stat
  │
  ├─ 2. Confirm target branch
  │       default: develop
  │       → user confirms or types another branch
  │       → validate target exists on remote
  │
  ├─ 3. Guard: source ≠ target
  │
  ├─ 4. Analyse diff → compose title + description
  │       → show draft → wait for approval
  │
  ├─ 5. gh pr create  /  glab mr create
  │
  └─ 6. Print PR/MR URL
```

---

## PR/MR description format

```markdown
## Summary
What this PR/MR does and why (2–4 sentences).

## Changes
- Logical change group 1
- Logical change group 2
- ...

## Notes
Migration steps, known limitations, reviewer hints.
(Section omitted if nothing notable.)
```

---

## Title and description rules

- **Title length:** target 50–100 chars; up to 120 acceptable if it adds clarity
- Imperative mood: *Add*, *Fix*, *Refactor* — not *Added*, *Fixed*
- Group changes by feature/system — do not list every file individually
- Always in **English**
- Must **not** mention: AI, Claude, assistant, agent, automated, generated, or any tool name

> **Why not 72 chars?**
> The 72-character rule applies to *git commit subject lines*, not PR/MR titles.
> GitHub and GitLab display ~100 chars cleanly in all list views; most major OSS projects
> (VS Code, React, Kubernetes) use 60–110 chars as the practical range.

---

## Requirements

| Requirement | GitHub | GitLab |
|-------------|--------|--------|
| CLI installed | [`gh`](https://cli.github.com/) | [`glab`](https://gitlab.com/gitlab-org/cli) |
| Authenticated | `gh auth login` | `glab auth login` |
| Branch pushed | `git push -u origin <branch>` | same |
| Remote configured | `origin` → GitHub repo | `origin` → GitLab repo |

---

## Files

```
.claude/skills/pr/
├── SKILL.md      # Claude instructions (loaded on /pr)
└── README.md     # This file
```
