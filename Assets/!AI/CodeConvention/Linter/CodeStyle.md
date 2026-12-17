# Lint Rules — Code Style

Extracted from [Common.md](../Common.md) (Braces Policy, Prefer `var`).

## Braces required
Every control-flow statement (`if/else/for/foreach/while/do/using/lock/try`) and every method
body uses `{}` — no single-line bodies.
- IDE0011 — `csharp_prefer_braces`
- Status: editorconfig-ready

## No expression-body methods
`=>` is forbidden for methods, constructors, operators, and local functions — block body with
braces instead. **Exception:** single-expression read-only properties/indexers may use `=>`.
- IDE0021–IDE0027 — `csharp_style_expression_bodied_*`
- Status: editorconfig-ready

## Prefer `var`
`var` when the type is obvious from the right-hand side (warning when violated); elsewhere it is
a readability judgment, so only a suggestion — the explicit-type exceptions (`null` initializers,
ambiguous overloads, numeric width) stay legal.
- IDE0007 / IDE0008 — `csharp_style_var_*`
- Status: editorconfig-ready (IDE + dotnet-format only — needs editorconfig options Unity's csc
  never sees, so no console warning; see README "What the Unity console can and cannot enforce")

## .editorconfig block

```ini
# --- braces ---
csharp_prefer_braces = true:warning

# --- expression bodies: forbidden for executable members ---
csharp_style_expression_bodied_methods = false:warning
csharp_style_expression_bodied_constructors = false:warning
csharp_style_expression_bodied_operators = false:warning
csharp_style_expression_bodied_local_functions = false:warning
# allowed for single-line read-only properties/indexers
csharp_style_expression_bodied_properties = when_on_single_line:suggestion
csharp_style_expression_bodied_indexers = when_on_single_line:suggestion
csharp_style_expression_bodied_accessors = when_on_single_line:silent

# --- var ---
csharp_style_var_for_built_in_types = true:suggestion
csharp_style_var_when_type_is_apparent = true:warning
csharp_style_var_elsewhere = true:suggestion
```