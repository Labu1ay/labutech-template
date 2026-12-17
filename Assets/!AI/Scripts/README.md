# Assets/!AI/Scripts — pipeline C# (compiled by Unity)

C# that implements the **AgentOps pipeline itself** (not the game). Kept out of `Assets/Scripts/`
(the game) so pipeline infrastructure has one clear home. Two buckets:

- **`Common/`** — pipeline logic with **no `UnityEngine`/`UnityEditor` dependency** (plain C# that
  could run outside Unity). Add an `asmdef` here only when the first file lands. Empty for now.
- **`UnitySpecific/`** — pipeline code that **needs Unity APIs**.
  - `UnitySpecific/Editor/` — editor-only code (its `asmdef` sets `includePlatforms: ["Editor"]`,
    `autoReferenced: false`). Holds `AiPathMoveWatcher.cs` (the `AssetPostprocessor` that rewrites
    path references when pipeline assets move under `Assets/!AI/`).
  - Runtime Unity-pipeline code, if any, goes directly under `UnitySpecific/` with its own asmdef.

**asmdef rules** (general Unity hygiene, kept self-contained for portability):
- Any cross-assembly `references` must be **GUID-form** — mixing name-based and GUID references can
  cause silent compile failures. The editor asmdef here has `references: []`, so nothing to GUID.
- An **editor asmdef must not reference production game assemblies** — keep pipeline tooling
  standalone so it never pulls game code into the editor assembly.
- Each linted asmdef needs a **`Default.ruleset`** next to it (convention severities don't cascade
  across folders) — a thin wrapper that `<Include>`s the canonical
  `CodeConvention/Linter/Project.ruleset`; this folder ships one. See `CodeConvention/Linter/README.md`.
