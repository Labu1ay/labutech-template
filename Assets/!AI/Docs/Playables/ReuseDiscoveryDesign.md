# Reuse Discovery Design — Finding and Adopting Base Assets

> Context document (Phase 1 of the track — see `README.md`). Resolves the deferred reuse
> discovery question (`WorkCycleAnalysis.md §9.1`). This design is what lands inside the
> `/resource-scout` skill (`ScopePlanningAnalysis.md §5`).

## Facts about the base (from owner)

- **One repo, playables live in branches.** Important shared work is occasionally merged
  into the main branch. A new playable is typically a branch off a similar past playable
  (the "donor") plus shared resources from main.
- **Scale:** tens of playables per genetic line; 100+ prefabs worth of reusable material.
- **Inventory is built at playable start** (owner decision) — not maintained continuously
  across the repo.

## Unity specifics that drive the design

1. **An asset is a graph, not a file.** A prefab references materials, textures, animator
   controllers, scripts, nested prefabs — by GUID. Adopting a prefab means adopting its
   transitive closure. The classic trap in a messy base: a perfect-looking prefab drags 15
   scripts including singletons. **Adoption cost is a mandatory attribute of every find.**
2. **The graph is mechanically computable.** With text serialization, prefabs/scenes are
   YAML — components and references are readable without Unity. Better: via Unity MCP,
   `AssetDatabase.FindAssets` / `GetDependencies` give exact transitive dependencies for
   free. **The editor itself is the search engine**; GUID-grep over `.meta` files is the
   headless fallback.
3. **Binary assets are opaque to text but not to the model.** Names in a messy base lie
   ("zomb_final_v2_FINAL", "New Prefab 3"). Sprites/textures can be *looked at* directly
   (multimodal Read) — the lever name-based search lacks.
4. **A past playable's scene is a ready-made inventory.** Walking scene → prefabs →
   components yields the playable's functional portrait ("waves, zombies, joystick UI").
   The unit of reuse is the **donor playable**, not the individual asset.

## Architecture: index once, match many times

### Level 1 — AssetInventory (built once at playable start)

An expensive pass, affordable because the base is static during the playable. Per
reusable unit: path, one line "what it is", key components, **dependency weight**
("pulls 3 clean scripts" vs "pulls GameManager singleton + event bus"), grouped by
**source playable**. Built via MCP (`AssetDatabase` + walking past playables' scenes).
Sprites are NOT individually viewed at index time (cost) — names/paths/atlases only.

Output: `AssetInventory.md` living next to the ProjectSnapshot — same terrain-map family,
asset level. The between-playables harvest (`SnapshotDesign.md`) may top it up.

### Level 2 — resource-scout runs (sonnet, per detailing batch)

The scout reads the **inventory, not the raw repo**: matches tasks by description,
verifies candidates cheaply — open the prefab YAML (components present?), look at the
sprite image (doubles as the preview for the operator's visual review,
`ScopePlanningAnalysis.md §5`). Writes `Backlog.Resources.md`. Without Level 1, every run
would re-scan the repo — never amortizing over ~100 tasks.

### Donor selection at playable start

The first scout run (or the draft-intake moment) answers "which past playable is closest
to this spec" using the inventory's functional portraits; the donor's assets get matching
priority. This makes the real-world "fork the similar one and finish it" process an
explicit, informed step.

## Adopting a dirty prefab: copy-and-strip (standard operation)

**Owner-raised, agreed as the default adoption mode for dirty prefabs.** Copy the prefab,
delete everything not needed — especially scripts — to avoid dragging dependencies.

Cost analysis:

- **The operation itself is XS** (a few k tokens): duplicate via MCP, read the component
  list, decide keep/drop, `RemoveComponent` × N, save. Stripping a *copy* never breaks
  compilation — the `.cs` files stay in the project untouched; only references to them
  leave the object.
- **The real cost is verifying the residue**, and it is free: the three possible leftovers
  (a kept script referencing a removed component → NRE; a UnityEvent pointing at a removed
  component's method; an animation event calling a removed method) are all caught by
  **instantiating the prefab in the smoke run**, which exists anyway.
- **Prefab Variant is not an alternative** on this base: variants can override and add
  components but cannot *remove* them in Unity 2021.3 (removed-component overrides
  arrived in 2022.2). Copy-and-strip is the correct primitive, not a hack.
- **Build-size angle** (playable ad networks impose hard MB caps): stripping scripts does
  not shrink the build (Unity compiles all project `.cs` regardless of use), but
  stripping references to heavy visual assets (materials, textures, audio on unused parts)
  does — only referenced assets ship.
- **Cross-branch synergy:** when pulling a prefab from a donor branch
  (`git checkout donor -- <path>` incl. `.meta`), stripping *before* pulling dependencies
  shrinks the pull list itself — a removed component's script and its closure never enter
  the branch. The inventory's precomputed dependency closure makes this plannable.

### Adoption decision matrix

| Prefab state | Action |
|---|---|
| Clean, fits | take as-is |
| Dirty but visually needed | **copy → strip → smoke** (XS) |
| Cheaper to rebuild from sprites than to strip | rebuild |

The inventory's dependency-weight attribute is what points at the right row.

## Deliberately not in v1

Embeddings/vector search (inventory + sonnet cover this scale), prefab scene-screenshots
(v2, per `ScopePlanningAnalysis.md §5`), viewing every texture at index time (only at
match time, for candidates).
