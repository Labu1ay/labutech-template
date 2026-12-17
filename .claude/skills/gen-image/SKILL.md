---
name: gen-image
description: Generate a sprite/image via nano-banana MCP, preview it, and on approval save it to Assets/Sprites/Generated/. Triggered by "/gen-image", "generate image", "generate sprite", "сгенерируй спрайт", or any request to create/draw/render an image.
---

# Skill: /gen-image

## Goal

Generate an image using nano-banana MCP, open it for preview, confirm with the user, and on approval save it to `Assets/Sprites/Generated/` with a meaningful filename.

## Arguments

`$ARGUMENTS` — the initial image prompt. If empty, ask for it before starting.

## Steps

### 1. Resolve prompt

If `$ARGUMENTS` is non-empty, use it as the prompt.
If empty, ask the user to describe what to generate. Wait before proceeding.

### 2. Generate via nano-banana MCP

Call `mcp__nano-banana__generate_image` with:
- `prompt`: the resolved prompt
- `resolution`: `"1k"` by default; `"4k"` only if user explicitly requested high-res
- `aspect_ratio`: infer from context (`"1:1"` for sprites/icons, `"16:9"` for backgrounds, `"3:4"` for portrait characters); default `"1:1"`
- `model_tier`: `"auto"`
- `mode`: `"generate"`

After generation report: model used (`model_name`) and output file path.

### 3. Open the image

```powershell
Start-Process "<full_path_from_response>"
```

### 4. Ask for feedback

Ask the user: satisfied with the result, or regenerate with a new prompt?

Wait for the response.

### 5a. Regenerate

Ask the user to enter a corrected prompt (or describe what to change).
Wait for input, then go back to **Step 2** with the new prompt.

### 5b. Approve — determine filename

Based on the final prompt, propose a short descriptive filename:
- Format: `snake_case`, max 4 words, `.png` extension
- Examples: `fire_mage_portrait.png`, `forest_background.png`, `gold_coin_icon.png`

Show the proposed name and ask the user to confirm or provide a custom one. Wait for input.

### 5c. Approve — ensure target directory exists

```powershell
if (-not (Test-Path "Assets\Sprites\Generated")) {
    New-Item -ItemType Directory -Path "Assets\Sprites\Generated"
}
```

### 5d. Approve — copy the file

```powershell
Copy-Item "<source_path>" -Destination "Assets\Sprites\Generated\<name>.png"
```

Do not overwrite an existing file without asking.

Report: `Saved: Assets/Sprites/Generated/<name>.png`

## Key principles

- Never skip the preview step — the user must see the image before it is saved.
- Do not overwrite existing files silently.
- Use forward slashes in reported paths.
- If nano-banana returns an error, show the exact message and ask whether to retry.
