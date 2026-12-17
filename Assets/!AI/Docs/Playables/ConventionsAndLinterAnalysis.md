# Code Conventions & Linter Analysis for Playable Mode

> Context document (Phase 1 of the track — see `README.md`). Analyzes the
> `Assets/!AI/CodeConvention/` corpus (Common / Architecture / UnityRules / ZenjectRules)
> and the linter stack against playable conditions. **Describes changes only — no
> implementation until the owner's explicit go-ahead.**

The current corpus enforces discipline whose payback horizon is months of maintenance.
Playable landscape: 8 days, then abandonment; inherited base full of singletons, event
buses, leaked subscriptions; the meta-rule is **mimic the surrounding code**
(`WorkCycleAnalysis.md §6`). Filter for every rule: *does it prevent a failure that
happens within these 8 days — ideally "the ad breaks/crashes" — or does it protect a
future that will not exist?*

## The survivor core (what playable conventions keep)

The entire multi-file corpus compresses to a short list. Everything here is same-day
correctness or direct speed gain:

1. **Never crash the ad (fail-soft, strengthened).** The one production constraint of a
   playable: an unhandled exception freezes the creative and loses the install. Log +
   safe early return stays. **Change of direction: `try/catch` becomes *allowed* as armor
   around legacy landmines** — wrapping a known-flaky legacy call is cheaper than fixing
   it, and the current "never try/catch in production" rule assumed you own the code
   quality, which we don't. Severity taxonomy (Error/Warning/Assert semantics) — dropped
   ceremony; just log.
2. **Unity fake-null boolean checks** (`if (player)`, not `is null`/`?.`) — destroyed
   objects bite the same day; UNT analyzers keep enforcing it for free.
3. **Unsubscribe from anything that outlives you.** The general subscribe-Start /
   unsubscribe-OnDestroy symmetry shrinks to its lethal case: the legacy bus and
   singletons **outlive your object** — a dead subscriber NREs in the same play session.
   Subscriptions between same-lifetime objects are not worth attention.
4. **Async must not outlive its object.** If the base uses coroutines — use coroutines
   (they die with the GameObject; inherently safe). If UniTask —
   `GetCancellationTokenOnDestroy()` stays mandatory. The UniTask-only mandate itself is
   dropped: async style is whatever the base uses.
5. **Feel-tunables go to `[SerializeField]`.** Replaces the magic-number rule with its
   playable-shaped version: constants ceremony is dropped, but numbers the operator will
   iterate on (speeds, timings, curves — game feel is what sells the ad) belong in the
   Inspector for recompile-free tuning. Other literals inline freely.
6. **English everywhere; comments only for non-obvious WHY** — both free and
   speed-positive, unchanged.
7. **Mimic the neighborhood** — the meta-rule. When editing legacy, match its style
   exactly. When writing a fresh new-core file, write the simplest thing (see scale note
   below).

## Per-file verdicts on the current corpus

### Common.md

| Rule | Verdict |
|---|---|
| English | keep |
| Namespaces per folder (mandatory) | drop — mimic the base's namespace habits |
| Braces / `var` / expression-body | drop from prompts entirely; cosmetics may ride the deterministic autofix if it runs, never gate |
| No magic numbers | replaced by survivor №5 (tunables → Inspector) |
| Event naming, `On` prefix rules | drop |
| Law of Demeter for subscriptions | drop (its lethal case is survivor №3) |
| Fail-soft, no-throw | keep, strengthened + try/catch allowed (survivor №1) |
| UniTask-only, single-await, `Task` field pattern | drop — async style = whatever the base uses (survivor №4 keeps the safety core) |
| Persistence via injected save service, Newtonsoft, immutable DTOs | drop — a playable persists almost nothing; `PlayerPrefs` directly is fine |
| Comments policy | keep |
| Ctor no-side-effects | drop (DI-discipline artifact; moot without the DI vertical) |

### Architecture.md — dropped almost wholesale

Encapsulation/no-public-fields, SOLID-via-DI, one-type-per-file, nested `Fake`
null-objects, assembly layering/asmdefs, static policy, **singleton zero-tolerance**,
cross-assembly coupling rules, anti-pattern list — all of it protects change-over-time.
Playable mode: public fields are idiomatic quick Unity code; the base's singletons and
event bus are load-bearing — **use them, don't fight them**; new code goes wherever it
ships fastest (single assembly, no asmdef ceremony).

Scale note replacing the "no god-objects" rule: at 5-steps-of-1000 scale, one
`PlayableController` holding most of the new core's logic is not an anti-pattern — it is
the appropriate architecture. Splitting begins when a file stops fitting in the head
within these 8 days, not on principle.

### UnityRules.md

| Rule | Verdict |
|---|---|
| Fake-null boolean checks | **keep** (survivor №2) |
| `GetComponent` only in Awake; DI for external deps | drop — resolve however the base does; direct refs preferred, not required |
| No reaching into foreign hierarchies (`transform.Find`…) | relax to advisory — restructure risk over 8 days is low; legacy prefabs often demand it |
| Subscribe Start / unsubscribe OnDestroy | shrunk to survivor №3 |
| SerializeField exposure patterns | drop (public fields allowed) |
| `TryGetComponent` in physics callbacks | keep-lite advisory (crash protection, near-zero cost) |
| Marker interfaces, never tags | **invert** — legacy uses tags; tags are fast; use them |
| Pause: never `timeScale`, `IGameClock` | **invert** — `Time.timeScale = 0` *is* the playable pause; ad-network events demand instant global pause, cooperative pause architecture is months-scale machinery |
| Asset access via provider interfaces, no `Resources.Load` | drop — `Resources.Load` is fine here; the real playable constraint is the ad network's MB cap, which is about *what* ships, not how it's loaded |
| `Animator.StringToHash` | drop to advisory |
| Input through adapter layer only | drop — read input the way the base does; platform quirks (touch vs mouse) are the ad network's reality, handle at point of use |

### ZenjectRules.md — dropped wholesale

The entire file presupposes Zenject. The base (many engineers, no tech lead, singletons +
event bus) almost certainly has none, and **introducing DI into a playable is negative
value**. Wiring = whatever the base uses. If a particular base does have a DI container,
the mimic meta-rule covers it. *(Open fact to confirm with the owner per base: does the
target base use any DI?)*

## Linter stack — the structural problem and the fix

Current stack: `.editorconfig` + Roslyn analyzer DLLs + `Default.ruleset` → Unity console
warnings project-wide; `Tools/lint-fix.py` deterministic autofix; work-cycle's completion
gate requires zero convention warnings in changed files.

**Problem: the analyzers sweep the whole project — including the legacy base.** On a real
playable base this is a warning storm (CA1051 on every public field, naming, magic
numbers…), which is exactly the "pipeline constantly triggers on inherited code" failure
from `README.md`. The agent pays attention tax on every console read (and the smoke run
reads the console by design).

**Fix — a playable ruleset, applied project-wide:**

- Keep at `warning`: compile diagnostics and the **correctness family** — UNT rules
  (fake-null, lifecycle misuse) that back survivors №2–4.
- Set to `none`: the entire style/design family — braces, `var`, expression bodies,
  naming, namespaces, CA1051 public fields, magic numbers, CA2211.

Applied project-wide rather than scoped-to-legacy: it silences the legacy storm *and*
matches the new convention (new code is allowed the same idioms). No per-folder
`.editorconfig` gymnastics, no "which folder is new core" bookkeeping.

`lint-fix.py` becomes optional and non-gating (may run on changed files for free
cosmetics; never blocks completion). The completion gate's "zero convention warnings"
beat becomes: **zero compile errors + zero new correctness-family warnings in changed
files**.

## Implementation shape (for Phase 2 — after owner go-ahead)

1. **One compact `PlayableConventions.md`** replacing the four-file corpus for sessions:
   the survivor core + mimic meta-rule + scale note, target ≤1 page. Sessions load this
   single file; the "re-anchor 4 files before each new file" work-cycle step collapses
   into it. *(Only-mode update, 2026-08-02: the four-file corpus is **removed** from this
   branch — `PlayableConventions.md` is the only convention file. The full corpus
   survives on `main`/`develop`; see `ArtifactsDisposition.md`.)*
2. **`Playable.ruleset`** (+ matching `.editorconfig` severities) **replacing**
   `Default.ruleset` as the active linter config — not a fork of the linter stack.
   *(Only-mode update: no per-project-class selection — there is one class.)*
3. Work-cycle (playable variant) references: load `PlayableConventions.md` at Phase 3
   start; completion gate per the redefined beat above.

## Judgment calls made here (flag for owner review)

- `try/catch` legalized as legacy armor (reverses a hard rule).
- `Time.timeScale` pause legalized (reverses a hard rule).
- Unity tags legalized for gameplay identity.
- Magic numbers replaced by "tunables → Inspector" rather than dropped outright.
- Ruleset softening applied project-wide, not scoped to legacy folders.
- Assumption: playable bases have no DI container (confirm per base).
