---
name: pr
description: Use this skill whenever the user wants to open a pull request or merge request — triggered by "/pr", "open a PR", "create a pull request", "make a PR", "submit a PR", "open MR", "create merge request", "PR this", "let's PR", "ready to merge", or similar. Auto-detects GitHub vs GitLab, confirms the target branch (default: develop), and writes a concise English title and description from the actual diff. Use this skill proactively whenever a PR or MR action is implied.
---

# Skill: /pr

## Goal
Create a PR (GitHub) or MR (GitLab) for the current branch. Auto-detect the hosting platform from the remote URL. Always confirm the target branch with the user first. Compose a clean, informative title and description from the actual diff — never mention AI, agents, or tooling.

If the project documents a git workflow (e.g. `Assets/!AI/Docs/Git.md` or `Docs/Git.md`), let its default PR target and branch model override the defaults below.

---

## Step-by-step execution

### 1. Detect platform and gather state

#### 1a. Detect platform from remote URL
```
git remote get-url origin
```

Parse the URL:
- Contains `github.com` → **GitHub** mode → use `gh` CLI, call it "PR"
- Contains `gitlab.com` or any other host (self-hosted GitLab is common) → **GitLab** mode → use `glab` CLI, call it "MR"
- If the URL is ambiguous (e.g. a custom domain), check which CLI is available: `gh auth status` vs `glab auth status` — use whichever succeeds.

#### 1b. Check CLI authentication
- GitHub: `gh auth status` — if not authenticated, stop and tell the user: `gh auth login`
- GitLab: `glab auth status` — if not authenticated, stop and tell the user: `glab auth login`

#### 1c. Gather git context
```
git branch --show-current
git log origin/develop..HEAD --oneline
git diff origin/develop...HEAD --stat
```

Collect:
- **current branch** — PR/MR source
- **commits ahead** of default target — for description context
- **changed files summary** — scale of the change

Default target branch: **`develop`**

---

### 2. Confirm target branch with the user

Always ask before opening the PR/MR:

> 🔀 Ready to open a **[PR/MR]** from **`<current-branch>`** on **[GitHub/GitLab]**.
> Default target: **`develop`**
> Confirm, or type a different target branch name:

- User confirms → use `develop`
- User types another branch → use that
- Validate the target exists on the remote:
  ```
  git ls-remote --heads origin <target>
  ```
  If it doesn't exist → warn the user and ask again.

---

### 3. Guard: source ≠ target

If current branch == target branch, stop:
> ❌ Source and target are the same branch (`<branch>`). Switch to a feature branch first.

---

### 4. Collect diff context for description authoring

```
git log origin/<target>..HEAD --pretty=format:"%s"
git diff origin/<target>...HEAD --stat
git diff origin/<target>...HEAD -- "*.cs" "*.unity" "*.prefab" "*.asset"
```

Analyse:
- What changed (files, systems, features)
- Why it likely changed (infer from commit messages and code context)
- Scale of the change (files count, additions/deletions)

---

### 5. Compose the PR/MR title and description

**Title rules:**
- Target length: **50–100 characters** (soft limit; up to 120 is acceptable if it meaningfully adds clarity — never sacrifice readability to hit a number)
- Imperative mood: *Add*, *Fix*, *Refactor*, *Implement* — not *Added*, *Fixed*
- Describes the feature or fix, not the branch name
- Always in English

**Description format:**
```markdown
## Summary
<2–4 sentences: what this PR/MR does and why. Focus on intent and system impact.>

## Changes
- <concise bullet per logical change group, not per file>
- ...

## Notes
<Optional: migration steps, known limitations, things reviewers should pay attention to.
Omit this section entirely if there is nothing notable.>
```

**Description rules:**
- Aim for clarity over completeness — short and precise beats thorough and noisy
- Group related file changes into one bullet; never list every file individually
- Do **NOT** mention: AI, Claude, assistant, agent, automated, generated, or any tool name
- Do **NOT** add boilerplate like "This PR was created by…"
- Always in English

Show the draft to the user:
> ✏️ Proposed [PR/MR]:
> **Title:** `<title>`
>
> **Description:**
> ```
> <description>
> ```
> Approve, or describe what to change?

Wait for approval or edit instructions. Apply edits and show the updated draft before proceeding.

---

### 6. Create the PR or MR

**GitHub:**
```
gh pr create \
  --base <target-branch> \
  --head <current-branch> \
  --title "<title>" \
  --body "<description>"
```

**GitLab:**
```
glab mr create \
  --base <target-branch> \
  --head <current-branch> \
  --title "<title>" \
  --description "<description>"
```

---

### 7. Report result

On success:
> ✅ [PR/MR] created: <URL>
> `<current-branch>` → `<target-branch>`

On failure: show the full CLI error and stop. Do not retry silently.

---

## Key principles

- **Platform detection comes first** — the right CLI (`gh` vs `glab`) determines every subsequent command; detecting it upfront avoids mid-flow failures.
- **Target branch needs user confirmation** — the default `develop` isn't always right, and merging into the wrong base is hard to undo; one confirmation prevents that.
- **Source ≠ target** — opening a PR against the same branch is always a mistake; stopping early saves the user an embarrassing CLI error.
- **Human-authored tone in title and description** — omit any reference to AI tools, agents, or automation so the PR history stays professional and readable by teammates.
- **Stop on auth failure or CLI error** — silent retries hide the root cause; showing the exact error and the fix command (`gh auth login` / `glab auth login`) gets the user unblocked faster.
