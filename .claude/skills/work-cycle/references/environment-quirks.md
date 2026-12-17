# Environment quirks — Unity/editor traps (work-cycle reference)

Loaded on demand: read once per session before editing scenes, prefabs, or `.asset`
files. These are traps of the *environment* (Unity editor, serialization, console) —
code conventions live in `GameConventions.md`, project-specific facts in the
ProjectSnapshot's `gotchas`. When a session hits a new environment-level trap, add it
here (via the skill skeleton + deploy), not only to the snapshot.

1. **Scene files: disk edits are silently lost while the scene is open in the editor.**
   Unity holds the open scene in memory and re-saves over your YAML edit — no error, no
   conflict, the change just never existed. Scene-level wiring goes through the Editor
   API instead: `SerializedObject` + `ApplyModifiedPropertiesWithoutUndo()` +
   `EditorSceneManager.MarkSceneDirty/SaveScene` via `execute_code`, then verify with a
   grep over the scene file. Prefab and `.asset` YAML edits on disk are fine — refresh
   after.

2. **Missing GUID references fail silently.** A renderer whose mesh/material GUID does
   not resolve draws nothing (or magenta); a MeshCollider with a dangling mesh GUID
   collides with **nothing**. No console error in either case — "no errors" proves
   nothing about visibility or physics. Verify visually (screenshot) or by probe, and
   treat any `guid:` that does not resolve to a `.meta` in the repo as a broken asset.

3. **The console collapses identical lines.** Repeated identical log lines display as
   one entry — counts and ordering cannot be read off a collapsed console. Read
   state with `execute_code` instead of counting log lines.

4. **Serialized defaults backfill missing YAML keys.** Prefabs and ScriptableObjects
   keep the C# field initializer for any `[SerializeField]` absent from their YAML —
   adding a new tunable with a sane default does not require touching every asset.
   The flip side: an asset that *looks* configured in code may never have the key on
   disk; check the YAML before assuming an override.

5. **`[RequireComponent]` silently re-adds removed components.** Removing a component
   from a prefab while any sibling script declares `[RequireComponent]` on it makes
   Unity re-add it on the next refresh, without a word. Drop the requirement in code in
   the same change, or the removal will quietly undo itself.

6. **Editing scripts while in Play Mode defers recompilation.** Script changes made
   during a play session compile only after exiting Play Mode — gate fixes must exit
   play, let the domain reload finish (`editor_state.isCompiling`), then re-enter.

7. **`ScreenCapture` is the honest pixel oracle; rendering a camera to a RenderTexture
   is not.** `Camera.Render()` into an RT can disagree with what the player's screen
   shows (post-processing, canvas layers, the actual game camera's state) and MCP-driven
   RT captures spam `GUI Window tried to begin rendering` noise. For any pixel-diff or
   visual verdict, capture the real screen output.

8. **Nothing in a run outlasts an MCP round trip (~2–13 s).** A sub-second beat (a pop,
   a burst, a short hold) is over before the next `execute_code` call lands — probing it
   live reads as "the value was ignored". Two working idioms: (a) **pause + simulate** —
   `manage_editor pause`, then drive `ParticleSystem.Simulate(t)` (or the tween's time)
   to the exact frame and capture; (b) **stretch before Play()** — lengthen the
   cutscene's holds via reflection *before* starting it, so each beat outlives a round
   trip; restore afterwards. Staging and measuring in ONE `execute_code` call avoids the
   dead time entirely.

9. **`Time.timeScale = 0` may not freeze the game** — base code can reset it every
   frame, and tweens on `DOTween.timeScale` (or an `IGameClock`) ignore it anyway. Use
   the editor's own pause; if a probe must slow motion, find the clock the target
   actually reads. A frozen-looking probe over a live clock produces artifact
   measurements without any error.
