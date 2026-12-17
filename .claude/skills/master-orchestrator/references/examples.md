# Master-Orchestrator — Worked Examples

Copy-adaptable templates for each orchestration shape from `SKILL.md`. Each shows the **situation**,
the **decomposition**, the **actual spawn prompts** (with output contracts and model pins), and the
**synthesis**. Adapt the wording; keep the structure. Prompts are written the way you'd pass them to
the `Agent` tool (or as `agent()` calls inside a `Workflow` script).

The examples use light Unity/C# flavor for concreteness — the shapes are domain-neutral. Nothing
here cites project memory, so it survives a port to a fresh project.

Where an example spawns a reader, a verifier, or a synthesizer, you can spawn the ready-made role
agent by `agentType` (`orch-reader` / `orch-verifier` / `orch-synthesizer` in `.claude/agents/`)
instead of writing the role from scratch — the prompts below then only need the *specifics*
(scope, claim, rubric). The prompts are shown in full here so the shape is legible on its own.

---

## Example 1 — Fan-out (map): review every changed file at once

**Situation.** A branch changed 9 `.cs` files. You want a correctness review, but reading all 9
inline would fill your context with source you'll discard.

**Decomposition.** One reader per file, all spawned in a **single turn** so they run concurrently.
Each returns only findings, not the file. You synthesize.

**Spawn (×9, one message), model `sonnet`** — bounded judgment against a clear rubric:

```
Review ONE file for correctness bugs: Assets/Scripts/Combat/DamageResolver.cs

Look only for: null-deref, off-by-one, wrong operator, swapped args, missing await,
unsubscribed events, integer overflow. Ignore style — a linter handles that.

Your final message IS the data. Return exactly this, nothing else:

findings:
  - line: <int>
    severity: high | medium | low
    bug: "<one sentence: what breaks and the input that triggers it>"
(empty list if the file is clean)
```

**Synthesis (you, in the main context).** Collect the 9 return blocks. Drop `low` noise, dedup
findings that span files, rank `high` first, and report. If a reader returned `null` (skipped or
errored), say "1 of 9 files unreviewed" — do not present it as clean.

> **Why fan-out here:** the 9 files are independent, you want only conclusions, and concurrency
> makes the review as fast as the single slowest file.

---

## Example 2 — Pipeline: find → verify → fix, per item, no barrier

**Situation.** "Find flaky tests and fix them." Unknown count. Each flaky test is independent — one
can be getting fixed while another is still being confirmed.

**Decomposition.** A `Workflow` script is the right mechanism (deterministic, pipelined). Each item
flows through all stages on its own; item A reaches *fix* while item B is still at *confirm*.

```js
export const meta = {
  name: 'fix-flaky-tests',
  description: 'Find flaky tests, confirm flakiness, fix each',
  phases: [{ title: 'Scan' }, { title: 'Confirm' }, { title: 'Fix' }],
}

phase('Scan')
// haiku: mechanical log-grep, minimal reasoning
const scan = await agent(
  `Grep the last CI log for tests that passed on retry. Return:
   flaky: [{ test: "Fixture.Method", file: "<path>" }]  — nothing else.`,
  { phase: 'Scan', model: 'haiku', schema: FLAKY_SCHEMA })

// Each flaky test runs the confirm→fix chain independently (pipeline, not barrier).
const results = await pipeline(
  scan.flaky,
  // Stage 1 — sonnet: bounded judgment, "is it really flaky?"
  t => agent(
    `Run ${t.test} 20× in isolation. Classify: flaky (nondeterministic) vs
     genuinely-failing vs env-only. Return { test, verdict, evidence } — raw data.`,
    { phase: 'Confirm', model: 'sonnet', schema: VERDICT_SCHEMA }),
  // Stage 2 — sonnet: only real flakes reach here; env/genuine drop out
  (verdict, t) => verdict.verdict !== 'flaky'
    ? { test: t.test, skipped: verdict.verdict }
    : agent(
        `Fix the flaky test ${t.test} in ${t.file}. Root-cause the nondeterminism
         (timing, ordering, shared state) and fix the TEST, not by adding retries.
         Return { test, rootCause, fixSummary } — raw data.`,
        { phase: 'Fix', model: 'sonnet', isolation: 'worktree', schema: FIX_SCHEMA })
)

return results.filter(Boolean)
```

**Synthesis.** The script returns one record per test (fixed / skipped-with-reason). You report the
fixed set, and list the `skipped` ones (genuinely-failing tests are real bugs — surface them, don't
bury them as "not flaky").

> **Why pipeline, not barrier:** there's no cross-item dependency. A barrier would idle the
> fast-confirming tests while the slow ones catch up. `isolation: 'worktree'` only on the fix stage
> because that's the one that mutates files in parallel.

---

## Example 3 — Adversarial verify: make findings earn their place

**Situation.** A fan-out review (Example 1) produced 12 candidate bugs. Parallel finders are
confident and sometimes wrong. Before you report, each finding must survive skeptics.

**Decomposition.** For each candidate, spawn 3 **independent** verifiers, each prompted to
*refute*, defaulting to "not a bug" when unsure. Keep the finding only if ≥2 fail to refute it.

**Spawn (×3 per finding), model `sonnet`** — diverse lenses beat 3 identical refuters:

```
A reviewer claims this is a bug. Try to REFUTE it. Default to refuted=true if
you cannot construct a concrete failing input.

Claim: "DamageResolver.cs:47 — ApplyDamage divides by armor without a zero-check;
armor==0 throws DivideByZeroException."

Lens for THIS verifier: {correctness | can-it-actually-be-reached | does-a-guard-exist-upstream}

Trace the real code paths. Can armor==0 actually reach line 47 at runtime?
Your final message IS the verdict:

{ refuted: <bool>, reason: "<concrete path or input, one sentence>" }
```

**Synthesis.** For each finding, count refutations. `refuted by ≥2 of 3` → drop. Survivors → report,
each with the strongest non-refuting reason as its evidence. Note in your summary how many
candidates were culled ("12 found → 7 confirmed after adversarial verify") — that's honest coverage
reporting, and it's why the report is trustworthy.

> **Why three, and why different lenses:** redundant identical checkers just agree with each other.
> One checks the logic, one checks reachability, one checks for an upstream guard — different
> failure modes, so a wrong finding gets caught by *some* lens.

---

## Example 4 — Judge panel: wide-open design question

**Situation.** "How should we structure the save system?" One deep pass tends to lock onto the first
plausible design. You want breadth, then a reasoned pick.

**Decomposition.** Three attempts from **different angles**, three judges scoring against one rubric,
then a synthesis that picks the winner and grafts the best of the rest.

**Stage 1 — generate (×3, one turn), model `opus`** — design reasoning is contract-critical:

```
Propose a save-system design for a Unity game with ~200 persisted fields across
8 subsystems. Optimize for THIS priority above all others: {data-integrity |
iteration-speed | runtime-performance}.  ← each of the 3 gets a different one

Cover: serialization format, schema-migration strategy, where writes happen,
failure/corruption handling. Return { approach, tradeoffs, risks } — think hard.
```

**Stage 2 — judge (×3, one turn), model `sonnet`** — scoring against a fixed rubric:

```
Score these 3 save-system designs on: integrity, migration-safety, iteration
speed, runtime cost, complexity (1–5 each). Be a harsh grader; justify every score
in one clause. Return scores: [{ design: <id>, ... , total, oneLineVerdict }].
```

**Stage 3 — synthesize (you, or one `opus` agent).** Take the top-scored design as the spine. Scan
the runners-up for ideas the winner lacks (e.g. winner has the best migration story but a
runner-up's corruption-recovery is stronger) and graft them in. Report the chosen design, *why* it
won, and which grafts you pulled from the alternatives.

> **Why a panel, not iterate-one:** iterating a single attempt deepens the *first* idea; a panel
> explores the space first, so you're choosing among genuinely different designs instead of polishing
> a local optimum.

---

## Example 5 — Composed: multi-modal sweep → verify → synthesize

**Situation.** "Audit this codebase for places we leak `Update()` allocations." No single search
angle finds them all.

**Decomposition.** Compose three shapes: **multi-modal fan-out** (each agent searches a *different*
way, blind to the others) → **adversarial verify** each hit → **synthesis** with a completeness
critic.

1. **Sweep (×4, one turn), model `haiku`** — each a distinct search modality:
   - by-pattern: grep `Update()`/`FixedUpdate()` bodies for `new`, LINQ, boxing, string concat
   - by-allocation-type: find `.ToList()`, `foreach` over `IEnumerable`, closures in hot paths
   - by-profiler-marker: read any profiler notes / GC-alloc comments in the repo
   - by-call-graph: methods *called from* `Update` that themselves allocate
   Each returns `hits: [{ file, line, why }]`.

2. **Verify (pipeline each hit), model `sonnet`** — "is this actually per-frame and actually
   allocating?" Refute-by-default; a hit in code that runs once isn't a leak.

3. **Synthesize + completeness critic (you, then one `sonnet` agent).** Merge and dedup the
   survivors (the 4 modalities overlap). Then spawn one critic: *"Here's what we searched and what we
   found — what modality did we NOT run, what class of allocation is unrepresented?"* Its answer is
   round 2, if any.

> **Why compose:** breadth (no one search sees everything) × trust (verify culls false hits) ×
> honesty (the critic names the gap instead of you claiming total coverage). Report what was
> searched and what was capped — silent truncation reads as completeness.

---

## Reading these back

Every example follows the same spine: **decompose by real independence → self-contained prompts with
an explicit output contract → cheapest model that fits, per spawn → you own the synthesis**. If your
task doesn't match a shape exactly, compose them (Example 5) or invent one — the spine is what
transfers, not the specific fan count.
