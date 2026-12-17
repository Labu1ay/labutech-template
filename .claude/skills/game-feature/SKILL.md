---
name: game-feature
description: Builds a feature, mechanic, service, screen, config, or spawned object on top of this project's existing architecture and services — small classes, no comments, fully wired in Zenject and scenes. Use for any request that adds gameplay or UI code. Trigger with /game-feature, "добавь фичу", "сделай механику", "добавь сервис", "добавь экран", "новый экран", "добавь врага", "add a feature", "create a service", "add a screen".
---

# Skill: /game-feature

## Goal

Add working behaviour that looks like the owner wrote it: existing services reused, classes
small, no comments, everything wired. For one feature from chat. For backlog batches
`/work-cycle` runs the session and uses the recipes below.

## Step 1 — Learn the ground

1. Read `Assets/!AI/CodeConvention/GameConventions.md` and
   `Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml`.
2. Open the nearest similar feature in `Assets/Scripts/` and follow its shape.
3. List what will be reused. Search before creating: `grep -rn "interface I" Assets/Scripts`.

## Step 2 — Design in a few lines

State before coding: the classes (one responsibility each), folder, scope of each binding
(project / scene / prefab), reused services, scene and asset edits. Do not wait for approval
unless a product decision is open.

Choosing the piece:

| The thing | Make it |
|---|---|
| Logic without a scene object, used by several features | global service |
| Logic of one mechanic | plain class in the feature folder, bound in the scene |
| Behaviour of an object in the world | component |
| Numbers a designer will tune | config |
| Objects the designer places in the scene | prefab instance; `SceneContext` injects it, no factory |
| Creating objects at runtime | factory |
| Full-screen UI | screen |
| Reusable UI widget | component in `UI/Components` |

## Step 3 — Write

Use the recipes. Write `.cs` with Write/Edit. Before editing scenes or prefabs, read
`Assets/!AI/CodeConvention/GameSceneConventions.md` and
`.claude/skills/work-cycle/references/environment-quirks.md`.

### Global service

1. `Core/Services/<Name>Service/I<Name>Service.cs` and `<Name>Service.cs`, namespace
   `LabutechTemplate.Core.Services`.
2. `Container.BindInterfacesAndSelfTo<<Name>Service>().AsSingle();` in
   `CoreServicesInstaller`. No prefab edit is needed.

### Scene feature

1. `Assets/Scripts/<Feature>/` with only the subfolders it needs.
2. `<Feature>Installer : MonoInstaller` in that folder.
3. In the scene: child object under `[Installers]` with the installer, **added to the
   `SceneContext` Mono Installers list**.
4. Start it from the scene controller, or let it implement `IInitializable`.

### Config

1. `<Feature>/Configs/<Name>Config.cs`: `ScriptableObject`, `[CreateAssetMenu(fileName =
   "<Name>Config", menuName = "configs/<Name>Config")]`, `[field: SerializeField]`
   properties with sane defaults.
2. Asset in `Assets/Configs/`.
3. Serialized field in the feature's installer, `FromInstance(...).AsSingle()`, reference
   assigned in the scene or prefab. Dictionaries: `SerializedScriptableObject`, as in
   `AudioClipConfig`.

### Runtime-spawned object

1. Prefab in `Assets/Resources/`, component class in `<Feature>/Components/`.
2. `I<Name>Factory` + `<Name>Factory` using `IAssetService.InstantiateAsync<T>(PATH,
   _diContainer, position, rotation)`; path is a private `const`.
3. Dependencies only this object needs: `GameObjectContext` + installer on the prefab, as on
   `Player`.
4. Spawned often → reuse instances. `ObjectPool<T>` creates them with plain
   `Object.Instantiate`, so pooled objects are **not injected**: pass what they need through
   a method, or inject once after creation.

### Pickup or trigger zone

`this.OnTriggerEnterAsObservable()` from `UniRx.Triggers`, filtered by
`GetComponentInParent<Player>()`. The player has two colliders, so one touch can fire twice:
add `Take(1)` for one-time pickups. Prefab placed by hand goes to `Assets/Prefabs/<Feature>/`.

### Screen

1. `UI/Screens/<Name>Screen.cs : Screen`. Add `using Screen =
   LabutechTemplate.UI.ScreenSystem.Screen;` when `UnityEngine` is imported too.
2. Buttons: `OnClickAsObservable().Subscribe(...).AddTo(_disposables)`, clear in
   `OnDestroy`, click sound `ClipNames.UI_Click`.
3. Prefab in `Assets/UI/Screens/`, built like `GameScreen`; add it to `_screens` of
   `ScreenSystemInstaller` in each scene that shows it.
4. Localized dynamic text → `GameObjectContext` + `LocalLocalizationServicesInstaller` on
   the prefab, as on `GameScreen`.
5. Changing value: subscribe to the owner's reactive property. A bare number needs no term.
   Do not call `SetTranslation` on every change: each call registers the text again. For a
   localized changing value use `ILocalizationService.GetTranslation` + `string.Format`, and
   refresh on `LanguageChanged`.
6. One or two values go straight on the screen; a widget used on several screens goes to
   `UI/Components`.
7. Pauses play → add a `GameStateType` and follow `SettingsScreen`.

### Sound, text, save, scene

- **Sound**: file in `Assets/Content/Sounds/`, const in `ClipNames`, entry in
  `Assets/Configs/AudioClipConfig.asset`. A missing entry fails silently: check it.
- **Text**: term with all languages in `Assets/Resources/I2Languages.asset`, const in
  `Terms`.
- **Save**: private `const` key in the owner; small `[Serializable]` data class for anything
  beyond one value; `SaveKey` on every change for progress (mobile apps get killed without
  warning), on dispose for settings.
- **Scene**: `SceneContext` + `[Installers]` + `[UI]`, name in `Constants`, added to Build
  Settings, own controller and installer.

## Step 4 — Check

1. Reread every new file: no comments, one responsibility, no duplicated service, every
   subscription and tween released.
2. Compile through Unity MCP (`refresh_unity`, `read_console`): zero errors.
3. Play from `Loading.unity` to the feature, trigger it, read the resulting state; screenshot
   if visible. Unity closed → say plainly that this was not checked.
4. PC, Android, iOS: say what differs and what needs a device.
5. New system, binding, save key, or trap → update `ProjectSnapshot.yaml` in place.

## Step 5 — Report

What the player gets, files added and reused services, what was verified, what was not.
Do not commit unless asked.
