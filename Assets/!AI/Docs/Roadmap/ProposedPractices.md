# Roadmap — Proposed Practices for the Playable Pipeline

> Status: **proposals awaiting owner triage** — nothing here is implemented or scheduled.
> Source: pipeline critique session, 2026-08-03 (evidence base: the Invaders test-run,
> Sessions 001–002). Selection criterion is the pipeline's own bar: near-zero cost, pays
> back within the 8-day horizon or amortizes across playables, closes a seam without
> adding ceremony. Implementation notes point at the prompt-linker skeletons in
> `Assets/!AI/PlayableForge~` — skills are generated, never hand-edited.

## Motivating gaps (from the critique)

1. Every gate is an engineering oracle ("the ad runs and doesn't crash"); the product
   KPI (the ad sells — feel, visuals, conversion) has no oracle and no scheduled human
   playtest, violating the pipeline's own "no human-factor seams" rule.
2. The only rehearsal ran on friendly terrain (a clean DI-based authored base); the
   messy-base premises (donor shopping, reuse discovery at scale, copy-and-strip) are
   unvalidated.
3. Ad-network reality (size cap, build target) is entirely out of scope — no pressure
   signal exists during development.
4. All-or-nothing commit at batch grain: a terminal gate FAIL after a 9-task batch
   leaves everything uncommitted on a failed session.
5. The playable pipeline is re-accreting ceremony; after 1–2 real playables, count which
   artifacts the *next* playable actually read, and cut the unread ones.

---

## Tier 1 — do first (each closes a failure class already observed in the test-run)

### 1. Replay beat in the smoke gate

`PlayableConventions.md` names "works first run, breaks on replay" a day-2
operator-found bug — yet the gate never restarts the game. Add one beat to Phase 3.5:
finish/force-end the run via a probe, press Restart, let the second run go ~10 s,
assert the same startup markers plus zero exceptions. Catches the whole
"statics not reset" class for the price of one extra restart.
*Lands in:* work-cycle skeleton, Phase 3.5.

### 2. Filmstrip instead of a single screenshot

The gate already screenshots; take 4–5 frames at fixed timestamps (0 s / 3 s / mid-run /
end / result screen) and embed them in `Session.md`. The operator reviews a session's
visuals in ten seconds, asynchronously — the natural pair to `--batch` mode, where today
only the agent looks at the frame. The 3-second frame doubles as the ad-thumbnail check.
Comparing against the previous session's strip is a free "this worked before" regression
detector.
*Lands in:* work-cycle skeleton, Phase 3.5 visual beat.

### 3. Asset-integrity sweep at /playable-start

Session_001 lost half a session to broken GUIDs (meshes pointing at assets absent from
the repo, magenta materials, colliders silently gone). This is mechanically checkable at
kickoff: walk the level scene's dependency closure, resolve every `guid:` to a `.meta`,
flag null materials and missing meshes. Findings land in the fresh PlayableSnapshot's
Gotchas so detailing prices them into tasks — instead of a mid-gate surprise.
resource-scout already does this per-find; generalize to the whole scene.
*Lands in:* playable-start skeleton (new step after the inventory build); one helper
script under `Tools/` if needed.

## Tier 2 — domain-shaped, slightly costlier

### 4. Aspect-ratio sweep in the gate

The whole base runtime-sizes from `ScreenBounds`, so "kill line / spawn drifted on
another aspect" breakage is both likely and invisible in a single resolution. Same smoke
run, Game view switched across portrait / landscape / square, one screenshot each
(feeds the filmstrip). For an ad that lives in phones of both orientations this is
likely the highest signal-per-token beat available.
*Lands in:* work-cycle skeleton, Phase 3.5.

### 5. Cheat hooks as a standard new-core artifact

A tiny editor-only cheat surface (`#if UNITY_EDITOR || DEVELOPMENT_BUILD`) exposing
one-way triggers: `Win()`, `Lose()`, `SkipWave()`, `SpawnPickup(type)`, `ClearScreen()`.
Two consumers: (a) gate probes call one stable entry instead of re-deriving DI/singleton
resolution in `execute_code` every session — the flakiest part of unattended gates
becomes a stable API; (b) the human playtest collapses from "play three minutes to reach
the victory screen" to a 30-second sweep of every state.

Design rules (playable-scale):
- One file, ~one screen of code; parameterless public methods preferred (probe-friendly);
  key bindings documented in the file header.
- Cheats hold **no logic and no state** — they only call existing public entries
  (`GameSession.Win()`, spawner methods). Needing internals is a signal to expose a
  method on the owner, not to grow the cheat.
- Every cheat emits `[SMOKE] cheat used: <name>` so a cheated run is distinguishable
  from an honest one in the marker trace.
- Assertions never live in cheats — cheats trigger, the gate still asserts through
  state reads and markers.
- Ships never (compile guard → zero ad-size cost); survives the fork with the donor, so
  the next playable inherits working cheats for shared systems. Each new mechanic adds
  its cheat line as part of the same reflex that adds its `[SMOKE]` markers.

*Lands in:* work-cycle skeleton (execution instruments + probes beat);
`PlayableConventions.md` gets one line in Part 2.

### 6. Day counter + pre-approved cuts (schedule regulator)

`PlayableState.yaml` knows the start date; work-cycle opens each session with
"day N of 8, M points open". At detailing, when the operator rejects a proposed
simplification ("do it honestly"), record the rejected cheap version in `Notes:` as a
**pre-approved cut** — explicitly agreed to activate only if the schedule slips. This is
not re-litigating a binding verdict: the "cut when behind" decision is made by the
operator at detailing time. Two lines of process buy a scope regulator.
*Lands in:* scope-planning skeleton (simplification protocol) + work-cycle session
opening.

### 7. Trailer-first backlog ordering

At detailing, order tasks so the end-to-end 30-second scenario exists in fake form as
early as possible (title → gameplay stub → end screen → CTA → restart by day 2–3), then
upgrade mechanics inside the working frame. Moves risk from the tail to the front, gives
the operator something to *feel* from day one (feeds №8), and guarantees a shippable
version at any schedule slip. The test-run drifted this way by instinct; make it a
sorting rule, not luck.
*Lands in:* scope-planning skeleton, Mode 2 §5 (ordering).

## Tier 3 — closes the product loop

### 8. `checkpoints.playtested` + tuning pass

`/playable-finish` refuses to stamp `stage: finished` without a recorded operator
playtest. Shape the playtest as a light tuning session: the operator plays and turns the
`[SerializeField]` feel-tunables in the Inspector; the agent then persists the final
values back into YAML/code and the PlayableSnapshot. Today the tunables are exposed "for
iteration" but no process moment iterates them, and Play-Mode-tuned values die on exit —
the feel loop is simply open. One new checkpoint, zero new verbs.
*Lands in:* playable-finish skeleton (precondition) + a small work-cycle/tuning note;
`PlayableState.yaml` template gains the checkpoint.

### 9. Weight line in the gate report

Without pulling packaging into scope: one line per gate — total asset weight of the
level scene's dependency closure plus `Resources/`, with the trend across sessions. The
network's size cap is not checked, but "we are growing toward the cap" becomes visible
on day 3 instead of day 8.
*Lands in:* work-cycle skeleton, Phase 3.5 report; helper script if needed.

### 10. Marker-trace diff between sessions

A green run already leaves its `[SMOKE]` sequence; store it in `Session.md` as a
baseline and diff marker *sets* at the next gate — a marker that existed and disappeared
is a free regression signal with zero test infrastructure. The "trace replaces unit
tests" philosophy taken one step further.
*Lands in:* work-cycle skeleton, Phase 3.5.

---

## Suggested order

Start with №1 (replay beat), №3 (integrity sweep), №2 (filmstrip): each closes a failure
class the test-run has already demonstrated, and all three fit as a couple of paragraphs
in existing PlayableForge skeletons with no new entities. №4 and №6 are the second wave —
slightly costlier, but aimed at the genre specifics the pipeline currently lacks most.
