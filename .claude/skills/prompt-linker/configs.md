# prompt-linker configurations in this repo

**Consumer-owned — hand-edit this freely. `prompt-linker init` never overwrites it**; it only appends a
row when you scaffold a new configuration, and a skill upgrade (`init --skill-only`) leaves it
untouched. It lives in the skill folder for discoverability but is *not* part of the managed skill, so
unlike `SKILL.md`/`reference.md` it is yours to edit. Commit it — it is this repo's index of configs.

List every prompt-linker configuration directory and what it is for, so a human or agent can find them.
Add or edit a row whenever you create, move, or repurpose a configuration.

| Configuration (path from repo root) | Purpose |
|---|---|
| Assets/!AI/PlayableForge~ | Sources of the deployed skills `work-cycle`, `scope-planning`, `resource-scout`. Edit a skeleton → `python -m prompt_linker deploy "Assets/!AI/PlayableForge~" --root .` Never hand-edit the deployed copies. The root ends in `~` so Unity ignores it. Gate: `Tools/promptforge-check.py`. |
