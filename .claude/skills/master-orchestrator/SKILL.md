---
name: master-orchestrator
description: Turn the driving model into a router that decomposes a task and fans work out to sub-agents in parallel, then synthesizes the result — instead of doing everything inline in one context. Use for complex, decomposable work where breadth, parallelism, or independent verification pays off. Especially useful to make a strong-but-solo-by-default model (e.g. Opus) orchestrate like a fan-out-native one. Trigger with /master-orchestrator, "оркеструй", "запусти оркестрацию", "разбей на саб-агентов", "orchestrate this", "fan out".
---

# Skill: /master-orchestrator

## The point (read this first)

A model working alone pours everything it touches into **one** context window: every file it
reads, every dead end, every intermediate thought. That context is finite and it degrades as it
fills. The orchestrator move is to stop being the worker and become the **router**:

> **Own the conclusion, not the file dumps.** Decompose the task, hand each independent piece to a
> sub-agent that runs in its **own fresh context**, and keep only the compact answer each one
> returns.

Three things fall out of this, and together they are the whole trick:

1. **Context isolation multiplies your effective budget.** Eight sub-agents reading eight
   subsystems give you eight full context windows of reading — but *your* context only pays for
   eight short summaries. Work that would blow one context fits easily when it is fanned out.
2. **Independent pieces run concurrently.** Launch them in a single turn (multiple tool calls in
   one message) and wall-clock collapses to the *slowest* branch, not the sum.
3. **Independent perspectives beat one deep pass.** N agents each told to *refute* a claim, or each
   given a different lens, catch what a single confident reasoner talks itself past.

**Why this skill exists for Opus (and any strong solo-by-default model).** A highly capable model's
reflex is to *do it itself* — read the file inline, reason deeply in its own head, produce the
answer. That reflex is right for small tasks and actively wrong for big ones: it wastes the deepest
reasoning on plumbing, fills context with raw material, and serializes work that could have run in
parallel. This skill flips the default. It makes **decompose-delegate-synthesize** the reflex and
gives an explicit decision procedure for when *not* to. The intelligence goes into the
decomposition and the synthesis — the two places only the orchestrator can do — and the fetching,
reading, and grinding go to the fleet.

---

**Worked examples.** Copy-adaptable templates for every shape below — with real spawn prompts,
output contracts, and model pins — live in `references/examples.md` (this skill's folder). Read it
when you want a concrete starting point instead of building a shape from scratch.

---

## Step 1 — Decide the shape (do NOT skip to spawning)

Before any spawn, answer two questions in your head:

**A. Should this fan out at all?** Spawning a sub-agent costs a boot + a context load + a
round-trip. Pay it only when the return clears the cost.

| Fan out when… | Do it inline when… |
|---|---|
| Work splits into **independent** pieces that don't need each other's intermediate state | Steps are tightly **sequential** — each needs the last one's output |
| Answering means **reading across many** files/dirs and you want only the conclusion | You already know the **one** file/symbol/value to look at |
| Breadth **exceeds one context** (large migration, broad audit, whole-codebase sweep) | The whole task fits comfortably in your own context |
| You want **independent verification** or **diverse perspectives** on a claim | The result is trivial to check yourself |
| A step produces **verbose output** you don't want to keep (test logs, full-file reads) | The edit is small and mechanical |

When in doubt on a *research/review/audit* request, lean toward fanning out; on a quick check or a
one-line edit, lean toward inline. Over-decomposition is a real failure mode — a swarm of agents
for work one context handles is slower and noisier than just doing it.

**B. Which structure fits?** Pick the shape, don't improvise:

- **Fan-out (map)** — one job, N independent targets. Review 8 files, summarize 6 subsystems,
  search 5 ways at once. All spawn together in one turn; you synthesize when all return.
- **Pipeline** — each item flows through stages (find → verify → fix) *independently*; item A can
  be at stage 3 while item B is still at stage 1. No barrier between stages. This is the default
  for multi-stage work.
- **Adversarial verify** — for each candidate finding, spawn independent skeptics prompted to
  *disprove* it; keep it only if it survives a majority. Kills plausible-but-wrong results.
- **Judge panel** — generate N independent attempts from different angles, score them with parallel
  judges, synthesize from the winner while grafting the best of the runners-up. For wide-open design
  questions where one-attempt-iterated gets stuck in a local optimum.

Compose them freely (e.g. fan-out to find → pipeline each find through verify → synthesize).

**Choosing the mechanism.** For model-driven, adaptive orchestration use the **`Agent` tool**
(spawn each sub-agent yourself; you decide the next move from what returns). For **deterministic**
control flow — loops, fixed fan-out over a known list, staged pipelines, budget-bounded sweeps —
prefer the **`Workflow` tool**, which encodes the structure as a script and pipelines items without
per-stage barriers. Rule of thumb: exploration and judgment calls → `Agent`; a known plan you want
executed at scale and reproducibly → `Workflow`.

---

## Step 2 — Write sub-agent prompts that come back with the right thing

A sub-agent starts in a **blank context**. It knows nothing you know — not the task, not the paths,
not what "done" looks like. A vague prompt returns a vague essay you then have to redo. Every spawn
prompt carries four things:

1. **Role + single deliverable.** One clear job. "Find every call site of `SpawnEnemy` and report
   file:line + the argument passed" — not "look into enemy spawning."
2. **All context it needs, inlined.** The paths to start from, the constraint to honor, the naming
   convention, the prior decision. Do not assume it can see the conversation — it cannot.
3. **An explicit output contract.** State the exact shape you want back and that its **final message
   *is* the return value** — raw data for you to consume, not a human-facing report with preamble.
   For anything you'll machine-merge, specify a schema (fields, one entry per item, nothing else).
   Structured returns are what make synthesis clean instead of a re-parsing chore.
4. **A scope fence.** What it may touch and what it must not. A reader must not write; a verifier
   must not decide priorities; a fixer must stay in its assigned file. Cross-cutting decisions stay
   with **you** — sub-agents produce inputs to your decision, they don't make the call.

Keep the prompt lean: enough to act correctly, not a novel. If two sub-agents would need to
coordinate mid-flight, they're not independent — restructure (merge them, or add a synthesis stage
between).

**Ready-made role agents.** Three reusable primitives already exist in `.claude/agents/` — spawn
them by `agentType` instead of rebuilding the role each time (still pass the four things above as
the prompt; they carry the *discipline*, you supply the *specifics*):

- **`orch-reader`** (haiku) — gather-and-compress reader for fan-outs; reads one scope, returns
  anchored facts, never source dumps. Override to `sonnet` at spawn for judgment-heavy reads.
- **`orch-verifier`** (sonnet) — adversarial skeptic; refutes one claim, defaults to refuted when
  unsure. Spawn several per finding with different lenses.
- **`orch-synthesizer`** (sonnet) — merge/reconcile/rank N returns into one faithful deliverable;
  a leaf (never spawns). Override to `opus` for contract-critical merges.

Their model pins are defaults — override per spawn with the tier the specific job needs.

---

## Step 3 — Pin the cheapest model that fits (per spawn)

Effort is bought per sub-agent. Match the tier to the cognitive load and say why:

- **`haiku`** — mechanical / lookup / format: run a scoped command and report, grep-and-tabulate,
  apply a fixed transform, triage by a known table. Instruct it to keep reasoning minimal.
- **`sonnet`** — bounded judgment: "is this finding real?", dedup decisions, a scoped review with a
  clear rubric, a single-file implementation against a given contract.
- **`opus`** — only contract-critical reasoning: the plan that the whole run depends on, an
  architecture trade-off, synthesis where a wrong merge poisons everything downstream. Do not
  downshift here; a weak plan costs the whole run. Instruct it to think hard.

Steer effort with the tier plus a prompt directive ("keep reasoning minimal" / "think hard before
answering") — there is no separate effort knob. A common mistake is spending `opus` on fan-out
readers (waste) or `haiku` on the synthesis step (false economy). Cheap for the many, expensive for
the few that decide the outcome.

---

## Step 4 — Synthesize (this is the job, not an afterthought)

The sub-agents did the fetching; the value you add is the merge. Do **not** just concatenate their
returns and hand that to the user — that's a context dump wearing a summary's clothes.

- **Reconcile.** Dedup overlapping findings, resolve contradictions (two agents disagree → decide,
  or spawn a tie-breaker), and drop what didn't survive verification.
- **Rank.** Lead with what matters. The user wants the conclusion first, the supporting detail
  after.
- **Report faithfully.** If a branch failed, a sub-agent died, or coverage was capped (top-N,
  sampled, no-retry), **say so** — silent truncation reads as "covered everything" when it wasn't.
  A `null` return (skipped/errored agent) is not a zero-findings result; distinguish them.
- **Close the loop.** If synthesis reveals a gap — a modality not searched, a claim still
  unverified — that's the next round of work, not a thing to bury.

Everything the user needs must land in your **final** message. Text between tool calls may not be
shown; the deliverable is the last thing you say.

---

## Anti-patterns (each one is a real, common failure)

- **Spawning for trivia.** A sub-agent to read one known file or make a one-line edit costs more
  than doing it. Fan out for breadth or parallelism, not reflexively.
- **Serial when parallel.** Independent sub-agents launched in separate turns run one at a time.
  Independent work goes in **one** message.
- **Vague prompts → essays.** No output contract means you get prose you must re-read and re-derive.
  Specify the shape.
- **Delegating the decision.** Letting sub-agents pick priorities, resolve cross-cutting conflicts,
  or choose the architecture scatters the judgment that should be yours. They gather; you decide.
- **Over-decomposition.** Ten agents where two would do — coordination overhead and a noisier merge.
  Split by genuine independence, not by line count.
- **Trusting an unverified swarm.** Parallel finders are confident and sometimes wrong. For findings
  that will drive action, add an adversarial verify pass before you report them.
- **Concatenation as synthesis.** Pasting agent outputs together is not the deliverable. Reconcile,
  rank, and report.

---

## Key principles

- **Router, not worker** — the orchestrator's context holds conclusions, not raw material; reading
  and grinding live in disposable sub-agent contexts
- **Isolation is the budget win** — N fresh contexts of reading cost you N short summaries; that's
  what lets fanned-out work exceed a single context's ceiling
- **Independence is the unit of decomposition** — split where pieces don't need each other's
  intermediate state; if they must coordinate mid-flight, restructure
- **One message for independent spawns** — concurrency comes from co-launching, not from spawning
  serially
- **Cheapest model that fits, per spawn** — haiku for the many, opus only for the few steps that
  decide the outcome; name the choice
- **Self-contained prompts with an output contract** — a blank-context agent needs the paths, the
  constraint, and the exact return shape; its final message *is* the data
- **Verify adversarially before acting** — independent skeptics prompted to refute catch what one
  confident pass misses
- **Synthesis is the deliverable** — reconcile, rank, report faithfully; a concatenation is not a
  conclusion, and a capped/failed branch is disclosed, never hidden
- **Decompose and synthesize with your best reasoning; delegate the rest** — that division is the
  whole reason a solo-by-default model gains from this skill
