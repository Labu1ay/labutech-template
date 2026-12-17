# Lint Rules — Naming & Namespaces

Extracted from [Common.md](../Common.md) (Namespaces) plus identifier casing implicit in all
convention examples.

## Namespace mandatory, matches folder
Every `.cs` file declares a namespace = assembly + folder path in PascalCase; global namespace
is forbidden.
- CA1050 — declare types in namespaces (catches the global-namespace case)
- IDE0130 — `dotnet_style_namespace_match_folder` (folder↔namespace match; resolves against the
  asmdef root namespace, so set `rootNamespace` in each `.asmdef`)
- Status: editorconfig-ready (IDE0130 fidelity depends on IDE/analysis level)

## Identifier naming
Inferred from convention examples (consistent throughout): private fields `_camelCase`;
`const` and `static readonly` fields PascalCase; interfaces `I` + PascalCase; types, methods,
properties, events PascalCase.
- `dotnet_naming_*` rules
- Status: editorconfig-ready

## Not lintable here
Event-naming semantics — past-tense verb, no `On` prefix on the event, `On` only on the invoker
method. Naming rules cannot forbid a prefix or check tense → stays in Common.md.

## .editorconfig block

```ini
# --- namespaces ---
dotnet_diagnostic.CA1050.severity = warning
dotnet_style_namespace_match_folder = true:warning
dotnet_diagnostic.IDE0130.severity = warning

# --- identifier naming (rule order matters: more specific first) ---
# const fields -> PascalCase
dotnet_naming_rule.constants_pascal.symbols = constant_fields
dotnet_naming_rule.constants_pascal.style = pascal_style
dotnet_naming_rule.constants_pascal.severity = warning
dotnet_naming_symbols.constant_fields.applicable_kinds = field
dotnet_naming_symbols.constant_fields.required_modifiers = const

# static readonly fields -> PascalCase
dotnet_naming_rule.static_readonly_pascal.symbols = static_readonly_fields
dotnet_naming_rule.static_readonly_pascal.style = pascal_style
dotnet_naming_rule.static_readonly_pascal.severity = warning
dotnet_naming_symbols.static_readonly_fields.applicable_kinds = field
dotnet_naming_symbols.static_readonly_fields.required_modifiers = static, readonly

# private instance fields -> _camelCase
dotnet_naming_rule.private_fields_underscore.symbols = private_fields
dotnet_naming_rule.private_fields_underscore.style = underscore_camel_style
dotnet_naming_rule.private_fields_underscore.severity = warning
dotnet_naming_symbols.private_fields.applicable_kinds = field
dotnet_naming_symbols.private_fields.applicable_accessibilities = private

# interfaces -> I + PascalCase
dotnet_naming_rule.interfaces_prefixed.symbols = interfaces
dotnet_naming_rule.interfaces_prefixed.style = i_pascal_style
dotnet_naming_rule.interfaces_prefixed.severity = warning
dotnet_naming_symbols.interfaces.applicable_kinds = interface

# styles
dotnet_naming_style.pascal_style.capitalization = pascal_case
dotnet_naming_style.underscore_camel_style.capitalization = camel_case
dotnet_naming_style.underscore_camel_style.required_prefix = _
dotnet_naming_style.i_pascal_style.capitalization = pascal_case
dotnet_naming_style.i_pascal_style.required_prefix = I
```