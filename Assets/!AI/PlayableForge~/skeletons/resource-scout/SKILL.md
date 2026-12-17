---
name: resource-scout
description: Batch pass matching backlog tasks to reusable project assets via AssetInventory.md — writes Backlog.Resources.md and presents visual finds for operator review. Run by scope-planning after detailing; re-runnable manually ("сопоставь ресурсы", "resource scout") or as an in-session fallback for a task with no resource section.
---

# Skill: /resource-scout

## Goal

For a batch of `todo` tasks, find what already exists in the project (prefabs,
sprites, animations, effects, sound) so sessions **adapt instead of rebuild** — and record
it where a session can read it in seconds. Mechanical no-dialogue scan; designed to run in
a **sonnet** sub-agent (task↔asset matching needs similarity/fitness judgment; no intake
context is dragged along).

## Inputs and prerequisite

- **Task batch**: the freshly detailed `todo` tasks (auto-spawn), an explicitly named set
  (manual re-run, e.g. after new assets landed in the base), or one task (in-session
  fallback).
- **`Assets/!AI/AgentOps/Shared/AssetInventory.md`** — the scout reads the **inventory,
  not the raw repo** (per-unit: path, one-line "what it is", key components, dependency
  weight). Missing/empty → build it first (below); later runs only add new assets.

## Building the inventory (once, then kept current)

Enumerate reusable units with `AssetDatabase.FindAssets` / `GetDependencies` (GUID search over
`.meta` files if Unity is closed): own content (`Assets/Content`, `Assets/Prefabs`,
`Assets/UI`, `Assets/Resources`) in full; third-party packs (`Epic Toon FX`,
`Animated Loading Icons`, `QuickOutline`) as one line per category, not per file. One line per
unit: path · what it is · key components · dependencies. Do not open every sprite. Write
`Assets/!AI/AgentOps/Shared/AssetInventory.md`, grouped by folder. Code is not indexed here:
that is the job of the ProjectSnapshot.

## Procedure

1. **The scene is authoritative for named things.** When a task's spec names a thing the
   operator can see ("the gates", "the boat"), they mean the object on screen: check the
   **live scene first** — including disabled objects and the contents of imported models
   (`.glb`/`.fbx` submeshes) — and fall back to the inventory only when the scene answers
   "no". An "absent from the base" verdict is legal only after both were searched, and
   **must name where it looked** ("no boat in the scene, `_Samples`, or the location
   model") — a scout verdict once read "NO watercraft exists anywhere" while the boat sat
   active on screen inside the location `.glb`. Record multiplicity too: a named thing
   existing twice (rigged copy + location-baked copy) is common and has burned a session.
2. **Match** each task's description against inventory entries — by function first
   ("hit effect" → Epic Toon FX Combat prefabs), then by name/path. Trust the inventory's "what it is" line over the filename.
3. **Verify candidates cheaply**, only the shortlisted ones:
   - Prefab → open its YAML (are the expected components actually there?); note the
     inventory's **dependency weight** (what adopting it drags along).
   - **Resolve its GUID references** — every `guid:` the prefab leans on (mesh, material,
     sprite, script) must resolve to a `.meta` in the repo (`git grep <guid> --
     '*.meta'`). A dangling GUID means the asset ships broken: Unity renders nothing and
     a MeshCollider collides with nothing, with **no error anywhere** — a structurally
     complete YAML is not a working asset. Record it as `(broken: missing <what>)` in the
     task's section instead of reporting the reference as a real asset; the session then
     knows repair is part of the adoption cost.
   - Sprite/texture → look at the image (multimodal Read); this doubles as the preview for
     the operator review below.
4. **Suggest the adoption mode** per prefab find, from the decision matrix: clean & fits →
   *take as-is*; dirty but visually needed → *copy-and-strip* (duplicate, remove unneeded
   components — especially scripts; the smoke run catches residue); cheaper to rebuild
   from sprites → *rebuild*. The dependency-weight attribute points at the right row.
5. **Write `Assets/!AI/AgentOps/Backlog.Resources.md`** — one section per task:

   ```markdown
   ## T012
   - prefab: Assets/Epic Toon FX/Prefabs/Combat/... — hit burst · no scripts · adopt: as-is
   - sprites: Assets/Content/UI/HUD/play.png — play icon
   ```

   Append/replace only the scanned tasks' sections; never touch other sections. Operator
   correction lines are marked `(operator)` and are **binding — never overwrite them** on
   a re-run.
6. **Optional size refinement**: where a find changes a task's real cost (ready prefab →
   XS instead of M), note it in the report; the backlog size is updated by scope-planning
   or the operator, not silently here.

## Operator review of visual finds (advisory, not a gate)

Two categories, different rules — the product-vs-engineering line:

- **Technical resources** (scripts, controllers, systems) — recorded silently; an
  engineering choice.
- **Visual assets** (prefabs, sprites, textures, animations, sound) — what the
  player sees is a product decision: present **one compact batch at the end of the run**,
  grouped per task — sprites/textures as images (already loaded during verification),
  prefabs/animations as name + one line "what it is". No prefab screenshots in v1.

Review semantics:

- **Silence = accepted.** An asset pick is a cheap-to-swap starting hypothesis;
  default-blocking would tax every run. Sessions start on scout picks unless overridden.
- **A correction is binding** ("for T012 use Zombie_v2, drop those buttons") — written
  into the task's section marked `(operator)`; sessions and future scout runs do not
  re-litigate it.

## Key principles

- **Index once, keep it fed.** Whoever meets a new asset adds its line; a fact proven wrong is
  corrected in the inventory and in the task's section together. The asset wins over the index.
- **Never edit third-party assets in place** — duplicate into the project's own folders first.
- **Adoption cost is part of every find** — a perfect-looking prefab that drags a
  singleton web is a worse pick than a plainer one with two clean scripts; say so in the
  `adopt:` note.
- **No dialogue mid-scan** — questions become review-batch items or `(scout: unsure)`
  notes in the section; the operator answers in the review, or a session resolves it.
