# Game Scene & Asset Conventions

Sibling of `GameConventions.md`: that file governs C#, this one governs scenes, prefabs, and
assets. Load once per session before editing them. Editor traps are listed separately in the
work-cycle skill's `references/environment-quirks.md`.

## 0. Project structure

- Every scene keeps its roots: `SceneContext`, `[Installers]` (one child object per
  installer), `[UI]`. A new installer goes under `[Installers]` **and** into the context's
  Mono Installers list; without the second step it is silently ignored.
- A global service is bound in `Assets/Resources/ProjectContext.prefab`, never in a scene.
- A new screen prefab goes to `Assets/UI/Screens/` and into the `_screens` list of
  `ScreenSystemInstaller` in every scene that shows it.
- Asset folders are listed in `GameConventions.md` section 3. Nothing goes to `Resources/`
  unless it is loaded by path.

## 1. Shared props keep their authored transform — on every carrier

A prop that travels through carriers (loot in hands, cargo slots, shelves, conveyors,
queues) is instantiated at its **authored scale and canonical orientation everywhere** —
never scaled or re-rotated per carrier. In the earlier project one loot prefab rode five
carriers with five different transforms, and the operator had to dictate the rule
verbatim ("везде только этот преф, нигде не скейлить").

- Doesn't fit / reads wrong at a carrier → fix **the prefab** (lands everywhere at once)
  or report to the operator — never a local scale.
- Cargo/slot intervals are computed from the prefab's **real footprint**, never copied
  from another prefab.
- The reference for "correct" is the prop's **existing carriers**: before adding a new
  one, look at how the prop already sits and reproduce that.
- **Gate probe (only when the session added a shared prop to a new carrier):** one
  `execute_code` — enumerate the prop's carriers in the scene, assert uniform
  scale/rotation. Add it to the plan's gate step alongside the expected observations.

## 2. The scene is authoritative for named things

When a spec names a thing the operator can see ("the gates", "the boat", "the road"),
they mean **the object on screen**. Find it in the live scene first — including disabled
objects and the contents of imported models (`.glb`/`.fbx` submeshes) — before reaching
for sample art. In one project a sample gate rig was placed on the beach while
the location's own DoorWood gates stood in the scene; the operator rolled the task back.

- Before driving a named object, confirm it is **the only one**: location models often
  carry their own copies (a session once toggled the hidden `[BOAT]` while the
  location's second, baked-in boat stayed visible).
- Adapting the scene's own object beats importing a matching one — the scene copy is
  already placed, lit, and part of the signed-off look.

## 3. No unrequested improvements — untouched siblings are the reference

The existing scene is an **authored, signed-off look**: a 35° tilt on a price widget is an art
decision, not an oversight. Cosmetic behavior the spec did not ask for is never added —
no billboarding, no bounces, no "liveliness" garnish. Both attempts in the earlier project
were reverted by the operator (widgets rotated to face the camera while the same task's
own measurements showed the untouched placements at 35°; a receiver given an
unasked bounce on fish arrival).

- When the spec is silent on orientation, facing, or motion, **measure how the
  untouched siblings do it and reproduce that** — the reference is usually one probe
  away (the reverted task had already taken it).
- An idea that genuinely seems like an improvement → one proposal line in the session's
  report; the operator decides. It does not enter the scene by default.
