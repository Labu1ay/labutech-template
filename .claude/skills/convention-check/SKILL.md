---
name: convention-check
description: Audits the most recently written code files against GameConventions.md — comments, class size, duplicated services, architecture, leaked subscriptions — and fixes the mechanical violations in place. Scoped to recent files only, never the whole codebase. Trigger with /convention-check, "проверить конвенции", "поправь по конвенции", "convention check", "проверь последние файлы на конвенцию".
---

# Skill: /convention-check

Check recently written code against `Assets/!AI/CodeConvention/GameConventions.md`, fix what
is mechanical, report what needs a decision. Only files in the target set are edited.

## Step 1 — Target files

First match wins:

1. Files named in the arguments.
2. A session folder in the arguments → the `.cs` files it created or changed.
3. Otherwise the `.cs` files changed in git under `Assets/Scripts` (staged, unstaged,
   untracked). None → files of the last commit.

Never third-party folders. Never `Assets/Scripts/UI/ManualLayout/` unless named: it has its
own imported style. Show the set. Ask before editing only if it exceeds 15 files.

## Step 2 — Audit

Read `GameConventions.md`, then each file.

**Fix in place**

| Violation | Fix |
|---|---|
| Comment, commented-out code, TODO in new code | delete; if it carried meaning, rename or extract a method |
| `PlayerPrefs`, `Resources.Load`, `Object.Instantiate`, `SceneManager.LoadScene`, `UnityEngine.Input` in a feature | the matching service (section 2 of the conventions) |
| Subscription, event, or tween without release | release in `OnDestroy` / `LateDispose` |
| `Update()`, coroutine | `Observable.EveryUpdate()` / `ITickable`, UniTask |
| `?.`, `??`, `is null` on a `UnityEngine.Object` | `if (obj)` |
| Inline string key | constant in its owner |
| Naming, member order, missing `private` or `readonly` | per section 4 |
| Debug log left over | delete |

**Report only**

- Class near or over 100 lines with more than one responsibility → propose the split.
- New service or helper that overlaps an existing one.
- Binding wider than needed; singleton or static state.
- Game rules inside a screen; tuning numbers outside a config.
- `#if UNITY_*` inside a feature.
- Any fix that changes a public contract used outside the set.

## Step 3 — Verify and report

If anything was edited, compile through Unity MCP (`refresh_unity`, `read_console`). Unity
unreachable → say it was not verified. Revert a fix that broke compilation.

Report per file: clean / fixed (what) / needs a decision (`file:line`, one-line
recommendation), then the compile result.
