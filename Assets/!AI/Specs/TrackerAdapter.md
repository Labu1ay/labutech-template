# Tracker Adapter — verb contract (I-4)

> **Status on this playable-only branch: DORMANT.** The concurrent mode is deferred until the
> speed KPI is validated (`Docs/Playables/README.md`); nothing in the playable pipeline calls
> the adapter today. `Tools/tracker.py` and this contract are kept so the concurrent design
> lands on a tested surface when it arrives. The consumers this spec mentions (`team` prompt
> seams, the post-merge `/integrate` flush, the `tracker-dedup-judge` agent's caller) exist on
> the full-pipeline branches (`main`/`develop`), not here.
> **How the concurrent mode was organized before the strip:** commit `c8e1799` — the last
> commit on this branch carrying the full machinery (`PromptForge~` team contracts:
> `task-source`, `mode-stamp`, `out-of-scope-routing`, `backlog-archive`, `integrate-trigger`;
> the `/integrate` skill; the `Roadmap/WorkerPlan/` design docs incl.
> `ParallelTeamWorkflow.md` and `DualModeMigrationPlan.md`). Browse it with
> `git show c8e1799:<path>` or `git checkout c8e1799 -- <path>`; everything was removed in
> the next commit (`8a07a99`, the playable-only conversion).

> **Role:** the **backend-agnostic** task-tracker surface a concurrent (`team`) pipeline talks
> to. In concurrent mode the shared source of truth for tasks is an external tracker, **not** a
> shared `Backlog.md`; prompt seams address **these verbs only** — never `gh`/a concrete API
> directly — so the same prompt text drives the **fake** backend (rehearsal/tests) and the
> **github** backend (production) unchanged. Implemented by `Tools/tracker.py` (fake) with a
> `github` sibling later.

---

## 1. Backend selection

The backend is selected by `tracker.py` via `$TRACKER_BACKEND` (default `fake`); the **verb surface and its
JSON shapes are identical** across backends, which is what makes rehearsing the fake validate the real prompt.

- `fake` — a local file-backed board (`Tools/tracker.py`); deterministic; the only backend today.
- `github` — `gh` Issues + Projects (Stage 2b); claim = assignee + Project column move, close = close issue.
  The real selection mechanism is designed when this backend actually lands.

Mode itself (`single | concurrent`) is **the deployed prompt-linker preset** (`solo`/`team` in
`PromptForge~/Linker.yaml`), not a separate flag — the tracker is consulted only in the `team`/concurrent
build.

---

## 2. Task model

A tracker task is the unit the verbs operate on. Backend-neutral fields:

| Field | Meaning |
|---|---|
| `id` | stable tracker id (fake: `T###`; github: issue number `#NN`). |
| `title` | one-line summary. |
| `status` | `todo` \| `blocked` \| `in_progress` \| `done`. |
| `assignee` | branch/worker that holds the claim (empty when unclaimed). |
| `depends` | ids this task is blocked on (a blocker is *resolved* when its task is `done`). |
| `found` | provenance for agent-filed work (the branch that surfaced it), mirrors `found: Session_NNN`. |
| `body` | optional detail / context. |

**Ready** (for `list-ready`) = `status: todo`, **or** `status: blocked` whose every `depends` blocker is
now `done`. Everything else is not offered.

---

## 3. The atomic-claim invariant (load-bearing — closes P0-3)

`claim` **must** be atomic against concurrent callers: moving a task to `in_progress` (set `assignee` +
status) is a single check-and-set that **exactly one** caller can win. Two `/work-cycle` runs that try to
claim the same id race → one succeeds, the other is told the task is already taken (and re-selects). This
visible-immediately move is *the* claim — there is no separate "reserve" step, and nothing is claimed by a
local edit that only becomes visible at merge (the solo P0-3 failure mode).

- **fake:** check-and-set under a file lock on the shared board; the loser gets `taken`.
- **github:** assignee/label/column move is the atomic op; the loser sees the task already assigned.

A claim is **idempotent** for its own holder: re-claiming an id you already hold is a no-op success
(safe under work-cycle resume).

---

## 4. Verb surface

All verbs are `python Tools/tracker.py <verb> [args] [--json]` (the `github` backend exposes the **same**
verbs). `--json` emits one machine-readable object for scripting; exit `0` on success, non-zero on a
contract failure (e.g. a claim race lost).

| Verb | Input | Output | Invariant |
|---|---|---|---|
| `list-ready` | — | ready tasks (id, title, status, depends) | read-only; applies the §2 *ready* rule. |
| `claim <ids…>` | one or more ids | per-id `claimed` / `taken` | **atomic** (§3); sets `assignee`+`in_progress` for the winners only. |
| `close <ids…>` | one or more ids | per-id `closed` | moves to `done`; idempotent (already-`done` → no-op). |
| `file <title> [--body --found --depends]` | new-task fields | the created task's `id` | creates a `todo` task; the durable record for an out-of-scope **independent** find. |
| `search <query>` | free-text / tag query | candidate open tasks (id, title, status) | read-only retrieval; **does not decide** sameness (that is judgment, §5). |
| `comment <id> <text>` | id + text | `commented` | appends a note (the "seen again" + branch-context dedup record); never mutates status. |

---

## 5. Mechanical vs judgment split (the sub-agent boundary)

Mirrors `ParallelTeam §2.7` ("deterministic Python + a `sonnet` agent for judgment"):

- **Mechanical (deterministic Python — `tracker.py`):** `list-ready`, `claim`, `close`, `file`,
  `search` (retrieval), `comment` (the write). These have one correct answer and must be reproducible/tested.
- **Judgment (the `tracker-dedup-judge` sub-agent — `.claude/agents/tracker-dedup-judge.md`, pinned
  `sonnet`; at the post-merge `/integrate` External-Tasks flush only):** deciding whether a coupled
  find **is the same** as an open tracker task. The agent calls `search` (mechanical) to get
  candidates, **judges** sameness (same root cause / same required action = duplicate; same subsystem
  with a different defect, or a broader containing task, = not), then calls `comment` ("seen again" +
  context) on a match **or** `file` to create — **unsure → `file`**, noting the near-match id (a spare
  duplicate is cheaper than a lost find). The dedup *decision* is the only place an LLM enters the
  adapter path — everything it then does is a mechanical verb. This keeps the boundary identical
  between fake and github, so the rehearsal exercises the real judgment prompt.

---

## 6. Where each `team` seam uses these verbs

- `task-source` (Phase 1): `list-ready` → `claim <ids>` (atomic) → fill the branch-local `Backlog.md` from
  the claimed tasks (private working queue, drained before the PR).
- `out-of-scope-routing` (Phase 3): **independent** find → `file` now (visible immediately); **coupled**
  find → buffer in `Session.md → ## External Tasks` (not the tracker yet).
- `backlog-archive` (close 4a): completed tasks → `close <ids>`.
- post-merge `/integrate` flush: for each `## External Tasks` item → judgment dedup (§5) → `comment` or
  `file`; mark the buffer `flushed` + record `created: [ids]`.

---

## 7. Fake-store sharing — shared file + lock (DECIDED 2026-06-30)

The fake board must be visible to every worktree that claims against it (the whole point of the atomic
claim). **Decision:** a **single board file at one shared absolute path**, set via `$TRACKER_BOARD` in every
worktree/session, with `tracker.py`'s `O_EXCL` lock providing atomicity — **not** a `develop`-hosted board
(no serial-job round-trip just to claim). `tracker.py`'s in-tree default board (`.tracker_board.json` in
`Assets/!AI/`) is **per-worktree** and only for single-checkout smoke runs; the
**W1 rehearsal** points `$TRACKER_BOARD` at one common path **outside** any worktree so both branches claim
against the same board. The board file (and its `.lock`) is **gitignored** — rehearsal/runtime state, never
committed corpus. (`DualModeMigrationPlan.md §10`.)
