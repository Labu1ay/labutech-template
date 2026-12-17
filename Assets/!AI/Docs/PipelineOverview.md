# Pipeline Overview

An AI development layer on top of Claude Code for LabuTech Unity games (PC, Android, iOS).
Adapted from the playable-ad pipeline 2.3.2: the speed-over-quality rules were replaced by
the architecture in `Assets/Scripts/`.

## Principles

- **Continue the owner's architecture**: Zenject, interface-backed services, small classes,
  no comments. Rules: `CodeConvention/GameConventions.md`, `GameSceneConventions.md`.
- **Reuse first**: a "need → service" table plus `ProjectSnapshot.yaml`, the map of systems,
  wiring, and gotchas, kept current by every session.
- **Seen working**: changes are compiled, played from the Loading scene, and probed in Unity.

## Skills

| Skill | What it does |
|---|---|
| `game-feature` | One feature, service, screen, config, or spawned object, with recipes |
| `scope-planning` | GDD, TZ, or idea → backlog |
| `work-cycle` | Session over backlog tasks: plan, build, verify, commit; `--batch` for unattended runs |
| `resource-scout` | Matches tasks to art, effects, and sound in the project |
| `convention-check` | Checks recent code against the conventions |
| `snapshot-init` | Builds `ProjectSnapshot.yaml` |
| `commit` / `pr` | Git flow with safety checks |
| `gen-image` | Image generation; needs the `nano-banana` MCP server |
| `master-orchestrator` | Fans a large task out to sub-agents |
| `prompt-linker` | Deploys the generated skills from `PlayableForge~` |
| `machine-bootstrap` | Sets the repo up on a new machine |
| `pipeline-import` / `pipeline-export` | Port the pipeline between projects; still describe the original playable flow |

## Mechanical checks (pre-commit)

`Tools/path-verify.py`, `Tools/promptforge-check.py`, `Tools/tests/`, and the secret guard.
