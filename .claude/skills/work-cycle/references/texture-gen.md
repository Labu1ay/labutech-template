# Texture Generation — work-cycle Phase 3 branch (loaded on demand)

Loaded only when a plan step or emergent follow-up needs a texture/sprite/visual asset and
nothing suitable exists in the project. Sessions without texture needs never read this
file. The registry lives in `Session.md`.

Contract: **reuse first → at most one generation per usage place → every generated file
registered → one human-facing review block per session.**

---

## 1. Reuse first (mandatory, before any generation)

Check in this order; the first fit wins and **no generation happens**:

1. **Session registry** — `Session.md → ## Generated Textures`. A texture already generated
   this session for a compatible purpose is reused, not regenerated; append the new usage
   place to its registry line.
2. **The project's assets** — the task's section in `Backlog.Resources.md` first, then
   `Assets/!AI/AgentOps/Shared/AssetInventory.md` (sprites/atlases are indexed by
   name/path). Judge fit by name + usage context; open the image only when the name is
   ambiguous. Reuse is the default.

A reuse decision is noted in the Execution Log (one line). Only when nothing fits → step 2.

## 2. Generate — once per usage place

- **Derive the prompt from the task**: what object, what the usage place demands
  (sprite/icon/background/tile), and a style hint consistent with the game's existing art.
- Call `mcp__nano-banana__generate_image`: `prompt` as derived, `resolution: "1k"`
  (higher only if the usage place demands it), `aspect_ratio` inferred (`"1:1"`
  sprites/icons, `"16:9"` backgrounds; default `"1:1"`), `model_tier: "auto"`,
  `mode: "generate"`.
- **One call per usage place.** No variant loops, no preview round. On an MCP error: retry
  once; on second failure record the blocker per the emergent-work rules and continue.
- **Generation disabled** (tools absent or permission-denied): no retry, no backlog task —
  register the skip (step 3), apply the closest reusable asset as a stand-in if one exists,
  continue the plan.
- **Save** to `Assets/Sprites/Generated/<snake_case_name>.png` (max 4 words). Never
  overwrite — pick a different name. Create the directory if missing. Set Sprite import
  settings via UnityMCP as the usage place requires.

## 3. Register every generated file

Append to `Session.md` under `## Generated Textures` (create the heading on first use):

```
- Assets/Sprites/Generated/<name>.png · usage: <where applied> · prompt: <one-line gist>
```

A skip is registered in the same section as:

```
- (skipped — generation disabled) · usage: <where needed> · prompt: <one-line gist> · stand-in: <asset or none>
```

## 4. Review block — exactly one per session (mandatory)

Auto-generated textures are reviewed by a **human** — what the player sees is a
product decision. The review therefore **never goes to `Backlog.md`** (the agent work
queue). Before the close, if `## Generated Textures` is non-empty, append **one block** for
this session to `Assets/!AI/AgentOps/TextureReviewBacklog.md`, covering all of the
session's textures. Create the file with this header if missing:

```markdown
# Texture Review Backlog

_Human-facing checklist: work-cycle appends one block per session that auto-generated
textures; a person reviews each for quality/style fit and replaces where needed.
**Not an agent work queue** — work-cycle Phase 1 never reads this file._
```

Block format:

```markdown
## Session_NNN_Slug (YYYY-MM-DD)
- [ ] Assets/Sprites/Generated/<name>.png — used in <place> · prompt: <one-line gist>
- [ ] (not generated — generation disabled) needed in <place> · prompt: <one-line gist> · stand-in: <asset or none>
```

Auto textures are functional placeholders, not broken delivery — the block is informative,
not urgent. The session close (Phase 4, beat 2) checks this bookkeeping.
