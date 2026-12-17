# Project Agents

Every `.md` file in this folder defines an agent that Claude can launch via the `Agent` tool.

## Agent file structure

```markdown
---
name: agent-name
description: When to use this agent (used for auto-selection)
model: sonnet | opus | haiku   # optional
---

The agent's system prompt — role, instructions, constraints.
```

## Orchestration primitives (for `/master-orchestrator`)

Reusable leaf roles for fan-outs. Spawned by `agentType`; they carry the role's discipline, the
prompt supplies the specifics. The model in the frontmatter is a default — the orchestrator
overrides it at spawn.

| File | Role | Model (default) |
|------|------|-----------------|
| `orch-reader.md` | Gather-and-compress: reads one scope, returns anchored facts, no dumps | `haiku` |
| `orch-verifier.md` | Adversarial skeptic: refutes one finding, defaults to refuted | `sonnet` |
| `orch-synthesizer.md` | Merge/reconcile/rank N returns into one faithful deliverable (leaf) | `sonnet` |
