# SpecIntake — the operator's spec, verbatim, as it arrived

The backlog is a **paraphrase**: intake parses, splits, sizes and simplifies what the
operator said. This folder keeps the **original wording** that produced it, captured as a
silent side effect of receiving it (rule: `CLAUDE.md → Operator spec capture`), so a
paraphrase can always be checked against its source.

Sibling mechanism to `Assets/!AI/Feedback/` — same zero-friction capture, opposite
direction:

| | `SpecIntake/` | `Feedback/` |
|---|---|---|
| Captures | what should be built (requirements in) | what came out wrong (corrections in) |
| Consumer | sessions + intake, on demand | the pipeline owner, offline |
| Reading | **allowed** — it is provenance | **never** — write-only |

## Contract

- **Append-only, never rewritten.** Entries are appended via shell redirection (`>>`).
  An existing entry is never edited or deleted — if the operator changes their mind, that
  is a **new** entry (`type: change`), not a correction of the old one. The folder is a
  record of what was said, in the order it was said.
- **Verbatim, not summarized.** The operator's text goes in as-is (translation,
  reformatting and "cleanup" all destroy the reason for keeping it). Agent commentary
  belongs in the header line, never inside the quoted block.
- **The backlog stays authoritative.** This folder explains *why* a task reads the way it
  does; it never overrides it. In particular a simplification verdict recorded in a task's
  `Notes:` is binding even though the spec block still describes the honest version —
  sessions never re-litigate from the raw spec.
- **Zero ceremony.** One append per operator message that carries spec content, then the
  requested work proceeds as usual. Never announced in chat, never a separate round.
- **Survives lifecycles.** Outside `AgentOps/`; files are date-named.

## What is captured (and what is not)

Captured — the operator states **what should be built**:

- a whole-game TZ / brief (any length, however rough);
- feature detailing: specifics for a feature already in the backlog;
- an ad-hoc task request;
- a requirement that **changes** an earlier one ("не так, а вот так" about intended
  behavior), including mid-session scope arriving outside `/scope-planning`.

Not captured:

- questions, discussion, "как лучше?" — no requirement stated;
- execution-level instructions with no product content ("переименуй метод", "закоммить");
- **corrections of produced output** — plays wrong, looks wrong, regression, misread spec.
  Those are `Feedback/`'s job.

The dividing line: *what should be built* → here; *what came out wrong* → `Feedback/`.
A message that does both earns one entry in each.

## File naming

`YYYY-MM-DD.md` — one file per day, all spec text that arrived that day.

## Entry format

````markdown
## S-20260805-1432 · tz · → T001–T014

~~~text
<operator's text, verbatim, however many lines>
~~~
````

Header fields:

- **ID** `S-YYYYMMDD-HHMM` — assigned by `date` at capture time, no counter to look up and
  no file to read first. Cite it from anywhere (`spec: S-20260805-1432`); one grep finds it.
- **type** — `tz` (whole-game brief) · `detailing` (specifics for existing drafts) ·
  `ad-hoc` (single task) · `change` (supersedes an earlier requirement).
- **→ produced** — task IDs the text turned into, when the append happens right after the
  backlog write; `→ —` when the text was captured on receipt with no intake in that turn.
  Never backfilled — an unresolved `—` is honest history, not a defect.

## The append

One shell call, three commands — **filename and ID both come from `date` inside the same
call**, so nothing is read first and they can never disagree:

```bash
F="Assets/!AI/SpecIntake/$(date +%F).md"
printf '\n## %s · detailing · → T012, T013\n\n~~~text\n' "$(date +S-%Y%m%d-%H%M)" >> "$F"
cat >> "$F" <<'SPEC'
<operator's text, verbatim>
SPEC
printf '~~~\n' >> "$F"
```

Hygiene rules (each one bought by an observed defect in a real run):

- **Never reuse a filename computed earlier in the session.** A session that crosses
  midnight would file the new entry under yesterday's date (observed: `S-20260807-*`
  entries inside `2026-08-06.md`). Recompute `$F` at every append — the snippet above
  does, keep it that way.
- **The quoted heredoc (`<<'SPEC'`) is not optional**: operator text routinely contains
  `$`, backticks and quotes, and an unquoted heredoc would let the shell eat them. `~`
  fences the block for the same reason — spec text far more often carries ``` than `~~~`;
  on the rare text that does carry `~~~`, lengthen the fence to `~~~~` on both lines.
- **Self-check after the append** — one grep, no read: the new `## S-…` header exists in
  `$F` and the file's `~~~` fence count is even. A half-written entry (observed: whole
  entries with no fences at all) silently breaks every later parse of the file.
- **Bash and UTF-8 only.** The append always runs through bash (`>>` in PowerShell can
  emit UTF-16/ANSI and corrupt a UTF-8 file mid-stream); never route it through another
  shell.
