# Lint Rules — Unity

Extracted from [UnityRules.md](../UnityRules.md) (null-check semantics). Analyzer package:
**Microsoft.Unity.Analyzers** — bundled with VS / VS Code Unity tooling; for in-Editor and
batch-build enforcement add the DLL under `Assets/` with the `RoslynAnalyzer` label.

## Fake-null misuse on UnityEngine.Object
C# null patterns bypass Unity's overloaded lifetime check on destroyed objects — use boolean
evaluation (`if (player)`) instead.
- UNT0029 — `is null` pattern on UnityEngine.Object: warning. **Unavailable on Unity 2021.3** —
  added to the analyzer after 1.13.0, and newer builds need Roslyn 4.x (Unity 2022.2+);
  prompt-enforced until the engine upgrade
- UNT0008 — null propagation `?.`: warning
- UNT0007 — null coalescing `??`: warning
- Not covered: `player == null` — legal (overloaded operator works), but convention prefers
  `if (player)`; that preference stays prompt-enforced in UnityRules.md
- Status: analyzer, partial

## No `new` on MonoBehaviour
- UNT0010 — MonoBehaviour instantiated with `new` (must go through `AddComponent`/factory)
- Status: analyzer

## Not lintable
`GetComponent` only in `Awake()`; subscribe in `Start()` / unsubscribe in `OnDestroy()` pairing —
lifecycle semantics → stays in UnityRules.md (custom-analyzer candidate, out of MI-001 scope).

## .editorconfig block

```ini
# --- Unity analyzers (Microsoft.Unity.Analyzers) ---
dotnet_diagnostic.UNT0007.severity = warning
dotnet_diagnostic.UNT0008.severity = warning
dotnet_diagnostic.UNT0010.severity = warning
dotnet_diagnostic.UNT0029.severity = warning
```