---
name: commit
description: Use this skill whenever the user wants to commit and/or push git changes — triggered by "/commit", "commit this", "commit and push", "save changes to git", "let's commit", "push my changes", or similar. Handles safety checks for related unstaged files, branches off protected branches (main/master/dev/develop) with user approval, and writes a clean English commit message. Use this skill proactively whenever a commit or push action is implied.
---

# Skill: /commit

## Goal
Commit staged changes and push them. Handle protected branches by proposing a new branch first. Always verify the user hasn't missed staging important files.

If the project documents a git workflow (e.g. `Assets/!AI/Docs/Git.md` or `Docs/Git.md`), follow its branch model, protected-branch list, and committer-identity rules. Absent such a doc, use the defaults in this skill.

## Step-by-step execution

### 1. Gather git state

Run the following commands (use Bash or PowerShell):
```
git status --short
git diff --name-only HEAD
git diff --cached --name-only
git branch --show-current
git log --oneline -10
```

Collect:
- **staged files** (`git diff --cached --name-only`)
- **unstaged modified files** (`git diff --name-only`)
- **untracked files** (`git status --short` lines starting with `??`)
- **current branch**

### 2. Check for forgotten files

Compare staged vs unstaged/untracked. For every unstaged or untracked file that looks **related** to the staged work (same feature area, same folder, logically connected), alert the user:

> ⚠️ These files have changes but are NOT staged — did you mean to include them?
> List each file with a one-line reason why it might be relevant.

Ask the user:
- Stage any of these? (list them so user can pick)
- Or proceed with current staged set?

Wait for confirmation before moving on. If the user stages more files, re-read staged list.

### 2b. Guard: CI / workflow files

If any staged path is under `.github/workflows/`, warn before continuing:

> ⚠️ Staged changes touch `.github/workflows/`. Pushing workflow files needs the **`workflow`** token scope, which many bot/CI tokens (incl. GitHub-App and `gh` device-flow tokens) do not have — the push will be **rejected**. Confirm the pushing identity has `workflow` scope, or unstage these files.

Let the user decide (proceed / unstage). Do not silently continue past this — a rejected push mid-flow is harder to diagnose.

### 3. If no files are staged

Tell the user nothing is staged and stop. Do not proceed.

### 4. Determine target branch

Read current branch name.

**Protected branches:** `main`, `master`, `dev`, `develop`

#### If current branch IS protected:
1. Look at the staged files and recent commit messages to suggest a branch name in the format:
   `feature/<short-kebab-description>` or `fix/<short-kebab-description>`
2. Present the user:
   > 📌 You're on **`<branch>`** (protected). I'll need to create a new branch.
   > Suggested name: **`feature/...`**
   > This branch will be created from: **`<current-branch>`**
   > Use this name, or type a different one?
3. Wait for user to confirm or provide a custom name.
4. Create the branch: `git checkout -b <branch-name>`

#### If current branch is NOT protected:
Commit directly to it. No confirmation needed for branching.

### 5. Compose the commit message

Analyze the staged diff (`git diff --cached`) to understand what changed. Write a commit message that:
- **Subject line** (≤72 chars): imperative mood, present tense, describes *what* the commit does
- **Body** (optional, blank line after subject): explains *why* the change was made, lists key changes by file/feature if helpful
- Keep the message human-authored in tone — omit any reference to AI tools, agents, automation, or co-authors (including `Co-Authored-By` trailers). This keeps git history clean and professional.
- **Language**: always English — subject and body must be written in English regardless of the project's spoken language

Show the composed message to the user:
> ✏️ Proposed commit message:
> ```
> <subject>
>
> <body>
> ```
> Approve, or describe changes to make?

Wait for approval or edit instructions.

### 6. Commit

```
git commit -m "<subject>" -m "<body>"
```
(use `-m` twice for subject + body, or a single `-m` with newlines)

Confirm success.

### 7. Push

**Committer-identity sanity (if the project pins one).** If the project's git doc names a required committer (e.g. a dedicated bot account), confirm `git config user.email` matches it before pushing — a mismatched identity means the commit was authored by the wrong account and should be amended, not pushed. Skip this check when no identity is pinned.

```
git push -u origin <branch-name>
```

If the push fails (e.g., no upstream), show the exact error and suggest the fix.

Confirm success and print the branch/remote URL if available.

## Key principles

- **Forgotten-files check** — always run Step 2 even if the staged set looks complete; it exists to catch the common "oops, forgot to stage X" mistake.
- **Branch naming needs sign-off** — branch names affect team workflows and PR organization, so always wait for the user to approve the proposed name before creating it.
- **Stage only what the user approves** — running `git add .` silently risks including unintended files; let the user decide what goes in.
- **Stop on git errors** — if any git command fails, show the exact error and stop. Retrying silently hides problems and makes debugging harder.
