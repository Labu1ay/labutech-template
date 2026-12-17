# Lint Rules — Design

Extracted from [Architecture.md](../Architecture.md) (Encapsulation, Static Policy) and
[Common.md](../Common.md) (No Magic Numbers).

## No public/protected instance fields
State is always hidden — no visible instance fields. Inspector exposure in Unity goes through
`[SerializeField] private`.
- CA1051 — do not declare visible instance fields
- Status: analyzer (built-in CA rule; needs severity raised via .editorconfig)

## Static policy
Allowed: `private const`, `private static readonly`, extension-method static classes. Lint covers
only a subset — CA2211 flags visible non-constant static fields (`public static` mutable). The
full ban (public const, public static readonly, static utility grab-bags) stays prompt-enforced
in Architecture.md.
- CA2211 — non-constant fields should not be visible
- Status: partial

## No magic numbers / magic values
Inline literals forbidden — extract to `private const` / `private static readonly` with a
descriptive name. Allowed inline: `-1`, `0`, `1`.
- S109 (SonarAnalyzer.CSharp) — magic numbers; configure the -1/0/1 allowance
- S1192 (SonarAnalyzer.CSharp) — duplicated string literals (3+ uses)
- Not covered: single-use magic strings → prompt-enforced
- Status: analyzer-required (SonarAnalyzer.CSharp via `RoslynAnalyzer` label), partial for strings

## Not lintable
Singleton/service-locator ban, composition-over-inheritance, DTO boundary rule, minimal
getters/setters, cross-assembly coupling — judgment → stays in Architecture.md.

## .editorconfig block

```ini
# --- design ---
dotnet_diagnostic.CA1051.severity = warning
dotnet_diagnostic.CA2211.severity = warning

# requires SonarAnalyzer.CSharp:
dotnet_diagnostic.S109.severity = warning
dotnet_diagnostic.S1192.severity = warning
```