# Feedback — operator remarks about pipeline output (write-only)

Raw material for improving the pipeline itself. Every time the operator corrects
something the pipeline produced — behavior, visuals, a regression, a misread spec, a
process complaint — the agent appends **one entry** here as a silent side effect of
receiving the remark (rule: `CLAUDE.md → Operator feedback capture`), then simply does
the requested work.

## Contract

- **Write-only for agents.** Entries are appended via shell redirection (`>>`); agents
  never read, summarize, or act on this folder's contents. The pipeline owner processes
  it offline and turns patterns into skill/convention changes.
- **Bash and UTF-8 only.** The append always runs through bash — `>>` in PowerShell can
  emit UTF-16/ANSI and corrupt a UTF-8 file mid-stream.
- **Operator-sourced only.** No agent self-assessments, no session retrospectives —
  only what a human actually had to correct.
- **Survives lifecycles.** This folder lives outside `AgentOps/` on purpose, so remarks
  accumulate for the life of the project.

## File naming

- `Session_NNN_Slug.md` — remark concerns the output of that (latest) session.
- `YYYY-MM-DD.md` — no session context (general remark, between lifecycles).

## Entry format

One line per remark, appended to the end of the file:

```
- [<category>] <task/area>: what was wrong -> what the operator expected/asked.
```

Categories: `behavior` (plays wrong), `visual` (looks wrong), `regression` (worked
before, broken now), `scope` (spec misread / wrong thing built), `process` (pipeline
workflow itself). Example:

```
- [behavior] T005: mine spawns mid-screen -> operator expects spawn above the top edge.
- [visual] T010: life icons too small on 16:9 -> scale up ~2x.
- [regression] shooting: autofire stopped after wave rework -> restore hold-to-fire.
```
