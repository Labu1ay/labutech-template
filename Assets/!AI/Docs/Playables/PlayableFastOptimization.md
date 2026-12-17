# PlayableFastOptimization — Useful Anti-Patterns Corpus

> Context document (Phase 1 of the track — see `README.md`). Companion to
> `ConventionsAndLinterAnalysis.md`: that one removes rules; this one adds the **positive
> corpus** — classic anti-patterns that are net-positive at playable scale, each with its
> honest cost model. Feeds `PlayableConventions.md` in Phase 2.

## The cost-model principle

Textbook costs of anti-patterns (unmaintainability, untestability, coupling) almost all
land **beyond the 8-day horizon** — which is why the patterns below are allowed. But each
one has one or two side effects that bite **within the week**. The corpus format is
therefore: *pays* / *bites this week* / *boundary rule*. An entry is used freely up to its
boundary; the boundary is the rule, not the pattern's reputation.

## Cross-cutting traps (read first — they shape several boundaries)

1. **Replay is a core playable scenario.** Playable ads loop: replay button, auto-restart,
   several runs in one ad view. A scene reload resets scene objects but **not statics** —
   stale static state (score, `Instance`, subscriptions) produces the classic
   "works first run, breaks on replay" bug, and it *will* be found on day 2, by the
   operator, in the worst way. Every static/singleton entry below inherits:
   **anything static carries a reset-on-restart story.**
2. **Ads run on weak phones.** Per-frame allocations, log spam, instantiate spikes — on a
   low-end device the ad stutters, and stutter kills conversions. Perf boundaries below
   reference this, not idealism.
3. **A giant file is also the agent's read cost.** Context tokens are the session budget;
   "fits in one file" is a *benefit* up to the point where every task re-reads a monster.

## The corpus

### 1. Service-hub singleton (`P.Instance` / static `P`)

One singleton exposing the key systems: spawner, UI, audio, score, the level flow.

- **Pays:** zero wiring ceremony — any new script reaches any system in one line; the
  agent never designs a dependency graph.
- **Bites this week:** initialization order (`Instance` still null in another object's
  `Awake`); stale instance on replay (trap №1).
- **Boundary:** hub assigns `Instance` in `Awake` (self-instantiating lazy getter is
  fine too); other objects touch it from `Start`/later, never their `Awake`. Hub owns the
  replay reset: on its `Awake` it re-inits everything it exposes. One hub — a second
  competing hub is where this stops paying.

### 2. God controller (`PlayableController`)

Most new-core logic — flow, win/lose, scoring — in one class.

- **Pays:** no architecture design time; one place to read; matches the 5-of-1000-steps
  scale (see `ConventionsAndLinterAnalysis.md`, scale note).
- **Bites this week:** file outgrows the head and the token budget (trap №3); two backlog
  tasks keep editing the same file (queue contention — and a merge hotspot when
  concurrent mode arrives).
- **Boundary:** split **by feature, never by layer** (no Model/View/Presenter carve-ups)
  when a distinguishable subsystem exceeds roughly a screen of code, or when two
  consecutive tasks collided in the same region. The controller stays the flow owner;
  extracted features hang off it.

### 3. Public fields + Inspector wiring

`public GameObject winScreen;` and drag-drop; no properties, no factories, no accessors.

- **Pays:** fastest wiring that exists; visible and operator-editable in the Inspector.
- **Bites this week:** a stray cross-object write is an action-at-distance bug (found
  same day, but costs an hour); an unassigned reference NREs at runtime.
- **Boundary:** read anyone's fields freely; **mutate another object's state through its
  method when one already exists** (don't bypass existing logic). Unassigned-ref crashes
  are covered by survivor rules (fail-soft + smoke instantiates the scene).

### 4. Hardcoded linear scenario

The playable's 30-second flow as one hardcoded sequence — a single coroutine/async chain
with waits, or a switch on step index. No state machine, no data-driven flow, no timeline
framework.

- **Pays:** the scenario *is* linear; a hardcoded list is the shortest correct encoding
  and trivially readable.
- **Bites this week:** the operator reorders/retunes the scenario constantly — if the
  sequence is smeared across callbacks and objects, every tweak is a dig.
- **Boundary:** the whole sequence lives in **one method in one file** (the god
  controller is the natural home), steps as calls, timings as serialized tunables
  (survivor №5). Smearing the flow across scattered callbacks is where this becomes a
  real anti-pattern even at 8 days.

### 5. Copy-paste over abstraction

Duplicate a chunk instead of extracting a shared abstraction.

- **Pays:** no premature generalization; each copy free to diverge (and in playables they
  usually do diverge — that's why they were copied).
- **Bites this week:** a bug or an operator tuning pass must be applied to every copy;
  someone patches one of three copies and the smoke looks green while behavior is
  inconsistent.
- **Boundary:** two copies — always fine. Three+ copies of logic **still being iterated
  on** (tuning targets) — extract or route through one function. Three+ copies of frozen
  logic — leave them.

### 6. `Update()` polling over events

Check conditions in `Update` instead of wiring events.

- **Pays:** no subscription lifecycle at all (sidesteps survivor №3 entirely); trivially
  debuggable.
- **Bites this week:** per-frame allocations and per-frame logging (trap №2 — and the
  smoke reads the console, so log spam also poisons the feedback channel).
- **Boundary:** poll freely; no allocations in poll bodies (no LINQ/string-concat per
  frame), never log per frame. Polling `Find`/`GetComponent` per frame → cache it (see
  №7).

### 7. `Find` at init time

`GameObject.Find` / `FindObjectOfType` / `transform.Find` to grab scene objects.

- **Pays:** no wiring at all; works on legacy prefabs you don't want to touch.
- **Bites this week:** silent-null on a renamed/restructured object; per-frame `Find` is
  a perf sin (trap №2).
- **Boundary:** call once at init, cache the result, **fail loudly** (log) when null —
  smoke then catches the rename same day. Never in a per-frame path.

### 8. Direct `Instantiate`/`Destroy`, no factories; pools by spawn profile

- **Pays:** zero ceremony for the common case; factory machinery is months-scale
  infrastructure.
- **Bites this week:** instantiate/`Destroy` churn stutters weak devices (trap №2) — and
  discovering it on-device at day 7 makes retrofitting a pool expensive; GC spikes from
  destroy churn hit exactly during the action peak the ad is selling.
- **Boundary — decide by spawn profile upfront, not by reacting to lag:**
  - **Predictably high-churn** (spawned continuously or in bursts, many times per
    playthrough: projectiles, coins/pickups, repeated obstacles/tiles, hit effects) →
    **pool from the start**. Prefer the donor's/base's existing pool; otherwise a minimal
    hand-rolled one (a `Stack<T>` + activate/deactivate, ~20 lines) — never a pooling
    framework.
  - **One-offs and low-rate spawns** (win screen, the boss, single-use props) → plain
    `Instantiate`/`Destroy`, always.
  - A pool held statically inherits trap №1: clear/rebuild it on replay reset.

### 9. The base's event bus / static events

Using the legacy global bus for new-core communication.

- **Pays:** it's already there, everything legacy speaks it; fighting it means adapters.
- **Bites this week:** the dead-subscriber NRE — the bus outlives your objects
  (survivor №3); double-raise on replay if the bus is static and handlers re-register
  (trap №1).
- **Boundary:** subscribe freely, **always unsubscribe in `OnDestroy`**; on replay-reset,
  the hub clears/re-inits any static bus state it owns.

### 10. Skip-the-boundary shortcuts (`PlayerPrefs`, `Resources.Load`, direct input reads)

Direct engine-API calls where the full pipeline demands injected services and adapters.

- **Pays:** one line instead of a service + interface + binding.
- **Bites this week:** essentially nothing at playable scale.
- **Boundary:** none within the playable — this is exactly the ceremony the mode removes
  (`ConventionsAndLinterAnalysis.md`, UnityRules verdicts). Only note: `Resources.Load`
  contributes to the ad-network MB cap via `Resources/` folder inclusion — keep the
  folder to what's actually used.

## How this corpus is applied

- These are **permissions with boundaries, not mandates** — the agent uses the cheapest
  pattern that fits, and the boundary line is what the (playable-mode) conventions load
  enforces in prompts. Nothing here is linted; the linter only guards the correctness
  family (`ConventionsAndLinterAnalysis.md`).
- The mimic meta-rule still wins on legacy ground: when extending legacy code, its local
  pattern beats this corpus.
- In Phase 2, this corpus folds into `PlayableConventions.md` (likely as its second
  half — the survivor core being the first), kept within the ≤1-page-per-half budget by
  compressing each entry to pattern + boundary line.
