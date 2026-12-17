---
name: scope-planning
description: Game scope intake — auto-detects its mode. GDD/draft mode parses a game or feature description into a draft backlog; detailing mode refines drafts into executable todo tasks mapped onto the existing architecture. Trigger with /scope-planning, "запустить планирование", "задача в беклог", or by pasting a GDD, TZ, or feature details.
---

# Skill: /scope-planning

## Goal

Turn the operator's requirements into `Assets/!AI/AgentOps/Backlog.md`. Format:
`Assets/!AI/Specs/BacklogSpec.md`. Create the file with its header if it is missing.

## Mode (detected, never asked)

- **Draft** — a whole game or a large area without per-feature detail → coarse drafts.
- **Detailing** — specifics for a feature → executable tasks, consuming matching drafts.
- **Single task** — short request → one `todo` task, detailing rules apply.

Announce the mode in one line. At most one clarifying question if it is ambiguous.

---

## Draft mode

1. One task per distinguishable feature or mechanic, in the operator's wording.
2. ID `TNNN`, continued across `Backlog.md` and `Backlog.Archive.md`; `type`; status
   `draft`; free-form system tags; coarse dependencies.
3. No sizing or solutions yet.
4. Append in dependency order, then in the order of the description.
5. Report the count, the dependency chain, and what the template already covers (menu,
   settings, saves, audio, localization, input, player movement).

## Detailing mode

1. **Read `Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml`** and section 2-3 of
   `Assets/!AI/CodeConvention/GameConventions.md`, so tasks fit the real architecture.
2. **Refine or split drafts**, flip them to `todo`. Keep `found:` fields.
3. **Each task states**: the behaviour the player gets; acceptance checks; what it reuses;
   which new pieces it needs (service, feature folder, screen, config). No class design
   beyond that: the session decides it.
4. **Platforms**: where PC, Android, and iOS differ (input, screen shape, native features),
   write the expected behaviour for each.
5. **Size** `XS`-`L`. `XL` is split here. Unsized counts as `L`.
6. **Scope**: do not pad with "also consider" tasks. If a clearly simpler version saves at
   least one size and the player would hardly notice, offer it once with the trade-off. The
   answer goes to `Notes:` and is binding. No answer means as stated.
7. **Tech debt and refactoring** are accepted when the operator asks. Do not invent them.
8. **Changed requirements**: copy what must survive into `Notes:` as
   "must not break: <behaviour>".
9. **Order** by dependencies, then priority, then shared systems.
10. **One confirmation** for the whole result, then write. Unanswered proposals take their
    defaults.

### Resources

A task that needs art, sound, prefabs, or effects gets a section in
`Assets/!AI/AgentOps/Backlog.Resources.md`: write it inline if the assets are already known,
otherwise run `/resource-scout` for the batch. Code-only tasks need none.

---

## Task format

```markdown
## T001 — Task Title
`type` `size` `priority` `draft|todo` · tag1, tag2 · depends: — · session: —

Task description in plain language.

**Notes:** —

---
```

## Backlog header (rewritten, never appended)

```markdown
_Last updated: <date> · <Session_NNN_Slug | intake>_

**State of play**
- open batch: T...–T... (N tasks, M points)
- last session: <one line>
- next verb: /work-cycle | /scope-planning
- for the operator: <up to 3 lines>
```

## Key principles

- Accept every real task; clarify, do not reject.
- Drafts are a map; sessions run only on `todo`.
- Plan on top of what exists.
- Never delete or overwrite unrelated tasks.
