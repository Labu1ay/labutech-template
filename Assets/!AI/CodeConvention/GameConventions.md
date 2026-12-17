# Game Code Conventions

The always-on C# rules of this repo. Load before writing or editing any `.cs`. They describe
the architecture the owner built in `Assets/Scripts/`; new code continues it. The map of
existing systems is `Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml`; step-by-step recipes
are in the `/game-feature` skill.

Targets: **PC, Android, iOS** from one codebase.

## 1. Hard rules

1. **Reuse before writing.** Check section 2 and the snapshot first. If a service covers the
   need, inject it. If it almost covers it, extend it. A second way to do the same thing is
   a defect.
2. **No comments in code.** No `//`, `/* */`, `///`, TODOs, or commented-out code. If a line
   needs explaining, rename it or extract a named method. Comments already present in
   untouched code stay.
3. **Small classes, one responsibility.** Typical class here: 15-60 lines. Near 100 lines,
   look for a second responsibility to extract. A longer class is fine when it is one
   cohesive thing (`TimerService`, `AudioService`); never split just to hit a number.
4. **Follow the existing structure** (section 3) and the style of the nearest similar class.
5. **Only what was asked.** No speculative abstractions, options, or parameters, and no
   refactoring of neighbouring code on the way. Report problems found there instead.

## 2. Need -> what to use

| Need | Use | Never |
|---|---|---|
| Spawn a prefab, load from Resources | `IAssetService`, passing the local `DiContainer` | `Object.Instantiate`, `Resources.Load` in features |
| Save / load | `ISavingService.GetPackage<T>(key, default)`, change `.Item`, `SaveKey(key)` | `PlayerPrefs`, own files |
| Sound | `IAudioService.PlaySound(ClipNames.X)` | own `AudioSource` in features |
| Haptics | `IVibrationService.PlayPreset` | direct NiceVibrations calls |
| Change scene | `ISceneLoaderService.Load(Constants.X)` | `SceneManager.LoadScene` |
| Game state, pause-like locks | `IGameStateService` + `GameStateType` | static flags, own state singletons |
| Timers that survive restart | `ITimerService` | own UTC math |
| Player input | `IInputService` (`Axis`, `IsTouchDown`, `IsInputLocked`) | `UnityEngine.Input`, `SimpleInput` in features |
| Show / hide a screen | `IScreenManager.ShowScreen<T>()` | `SetActive` on screens from outside |
| Reach the player | `IPlayerFactory.GetPlayerAsync()` | `Find*`, tags, singletons |
| Is this collider the player? | `other.GetComponentInParent<Player>()` | tags, layers by name |
| Localized text | `ILocalLocalizationService.SetTranslation(text, Terms.X, args)`; one-off: `ILocalizationService` | hardcoded player-facing strings, direct I2 calls |
| Pooling | `Utils/ObjectPool<T>` | a new pool class |
| Vector / Transform / collection helpers | `Utils/Extensions/` | duplicate helpers |
| Dynamic UI layout | `UI/ManualLayout/` where a layout must be recalculated explicitly | a new layout framework |
| Per-frame logic | `Observable.EveryUpdate()` in components, `ITickable` in services | `Update()` |
| Async | UniTask | coroutines, `Task` |
| Tweens | DOTween, killed on destroy | hand-written lerps |

## 3. Architecture

**Dependency injection (Zenject).** Everything is reached through injection. No singletons,
static state, `FindObjectOfType`, or service locators.

| Scope | Where it is bound | What lives there |
|---|---|---|
| Whole game | `Assets/Resources/ProjectContext.prefab` installers | services needed in more than one scene |
| One scene | installers under `[Installers]` in the scene | controller, factories, screen system |
| One prefab | `GameObjectContext` + installer on the prefab (`Player`, `GameScreen`) | dependencies only that object needs |

Bind at the narrowest scope that works. Saved player progress (currency, levels, upgrades) is
whole-game: more than one scene will need it. `BindInterfacesAndSelfTo<T>()` is the default
form; consumers still take the interface. One small `MonoInstaller` per feature, next to it.

**Building blocks**

- **Service** - plain C# class behind an interface, no `MonoBehaviour`. Lifecycle through
  `IInitializable`, `ITickable`, `ILateDisposable`.
- **Controller** - scene entry point: sets the state, shows screens, starts the flow. Thin;
  mechanics live in feature classes.
- **Component** - `MonoBehaviour` with one behaviour on one object.
- **Factory** - creates runtime objects through `IAssetService`, behind an interface.
- **Config** - `ScriptableObject` with `[field: SerializeField] public X { get; private set; }`,
  bound `FromInstance`. All balance and tuning numbers go here.
- **Screen** - subclass of `UI.ScreenSystem.Screen`: wires buttons and shows data. No game
  rules inside.

**Folders**

```
Assets/Scripts/<Feature>/{Components,Configs,Data,Factory,Services,UI}   only those needed
Assets/Scripts/Core/Services/<Name>Service/{I<Name>Service,<Name>Service}.cs
Assets/Scripts/Controllers/<Name>Controller/{<Name>Controller,<Name>ControllerInstaller}.cs
Assets/Scripts/UI/Screens/<Name>Screen.cs     prefab: Assets/UI/Screens/
Assets/Scripts/UI/Components/                 reusable widgets; prefabs: Assets/Prefabs/UI/
Assets/Configs/        config assets
Assets/Prefabs/<Feature>/  prefabs placed in scenes by hand
Assets/Resources/      only prefabs loaded by path
Assets/Content/{UI,Sounds,Materials,Fonts}/   source art and audio
Assets/Scenes/         Loading, Menu, Game
```

Third-party folders (`Plugins`, `Feel`, `I2`, `Epic Toon FX`, ...) are never edited.

## 4. Style

- Namespace `LabutechTemplate.<Feature>[.<Folder>]`; every core service is in
  `LabutechTemplate.Core.Services`. One type per file. 2-space indent, braces on new lines.
- `_camelCase` private fields, `PascalCase` members, `I` prefix on interfaces,
  `UPPER_SNAKE_CASE` for private constants, scene names, and enum members.
- String keys are constants: `ClipNames`, `Terms`, `Constants`, or a private `const` in the
  owner. Never an inline literal. Public keys are PascalCase (`ClipNames.GameLoop`).
- State others watch: `IReadOnlyReactiveProperty<T>` over a private `ReactiveProperty<T>`.
- Inside `LabutechTemplate`, `Camera` and `Screen` resolve to project names. Alias the Unity
  type: `using Camera = UnityEngine.Camera;`.
- Files are UTF-8 with CRLF line endings.
- Plain classes: `[Inject]` constructor into `private readonly` fields.
  `MonoBehaviour`: `[Inject] private readonly` fields, `[SerializeField] private` references.
- Depend on interfaces. (The existing controllers inject `GameStateService` directly; new
  code takes `IGameStateService`.)
- Order: constants, injected fields, serialized fields, private state, properties, events,
  constructor, lifecycle, public methods, private methods, dispose.
- `=>` for one-line members; early `return` instead of nesting.
- Public surface is minimal: `private` by default, `{ get; private set; }` for exposed state.

Reference classes: `VibrationService` (service), `PlayerFactory` (factory),
`PlayerMovement` (component), `PlayerMovementConfig` (config), `GameScreen` (screen),
`GameController` (controller).

## 5. Correctness

- Every subscription is released: `IDisposable` / `CompositeDisposable` and `event -=` in
  `OnDestroy` (components) or `LateDispose` (services). Kill tweens there too.
- Async work in a component must not touch it after destruction: pass
  `this.GetCancellationTokenOnDestroy()` when awaiting anything that can outlive it.
- `UnityEngine.Object` is checked with `if (obj)`, not `?.`, `??`, or `is null`.
- No allocations, LINQ, `GetComponent`, or logging in per-frame code.
- No debug logs left in finished code.

## 6. Platforms

- Platform differences live behind an interface, with the implementation chosen in the
  installer (as in `InputServicesInstaller`). Features do not contain `#if UNITY_*`.
- Every action must work with touch and with mouse. Keyboard is an addition on PC.
- UI canvases scale from 1080x1920. Anchor elements; check a tall phone, a tablet, and a PC
  window. Keep controls out of notches.
- Budget for a mid-range phone: pool frequent spawns, keep `Resources/` small.
- Scripting defines differ per platform: `ODIN_INSPECTOR*`, `UNITASK_DOTWEEN_SUPPORT`, and
  `MOREMOUNTAINS_NICEVIBRATIONS_INSTALLED` exist only for Standalone. Do not `await` a tween or branch on those defines, or the
  Android and iOS builds break.
- Types reached only by reflection (saved JSON models) can be stripped by IL2CPP. Verify new
  save models in a device build.
