<!-- Generated from the prompt-linker source by tools/gen_consumer_docs.py — do not hand-edit. Section/Roadmap citations are stripped and design-doc links point at the public repo (https://github.com/ega-ega/prompt-linker/blob/main/Docs). -->

# Prompt Linker — CLI commands

Every command takes the form:

```
prompt-linker <command> [ROOT] [options]
```

`ROOT` is a **configuration** directory — it holds `Linker.yaml`, `skeletons/`, and `contracts/`
(see [`PromptLinker.md`](https://github.com/ega-ega/prompt-linker/blob/main/Docs/PromptLinker.md)). It defaults to the current directory. Installed via
`pipx`/`uvx` the entry point is `prompt-linker`; if it is not on `PATH` (or from a source checkout
with `PYTHONPATH=src`) use `python -m prompt_linker`. `prompt-linker --version` prints the installed
version — use it to pick the version to pin (see [Pinning the dependency](#pinning-the-dependency)).

The commands: **`init`** scaffolds adoption in a host repo; **`verify`**, **`compile`**, **`deploy`**,
**`list`**, and **`diff`** are deterministic and use no model tokens; **`check`** is the opt-in,
model-using AI verifier.

## Shared options

These apply to `verify` / `compile` / `deploy` / `check` / `diff` (not `init`) and select the resolution
(`defaults → preset → overrides`). (`diff` also adds `--against`; on `diff`, `--set` applies to the
left side only — see [`diff`](#diff).)

| Option | Meaning |
|---|---|
| `--preset NAME` | Resolve from a named preset in the manifest (overrides the manifest's own `preset:`). |
| `--set CONTRACT=IMPL` | Per-contract override; repeatable. Run-local contracts only — overriding a shared-state-coupled contract is an error. |
| `--json` | Emit one machine-readable JSON result object on stdout instead of human text — for CI gating and scripted wrappers (see [JSON output](#json-output) below). Also available on `approve` and `list` (`list` takes no `--set`; it accepts `--preset` only with `--explain`); only `init` has no `--json`. |

---

## `init`

```
prompt-linker init [DIR] [--skill-only | --no-skill] [--force]
```

Adopt prompt-linker in a host repo, idempotently. Four actions, all run from the host repo root:

1. **Scaffold** a configuration from the bundled StarterTemplate into `DIR` (default `prompts/my-config`),
 setting the manifest `name:` to the `DIR` basename and stamping `linker_version:` with the installed
 version (so `verify` can warn on drift). A non-empty existing `DIR` **fails closed** unless `--force`.
2. **Install the consumer skill** into `.claude/skills/prompt-linker/` — a Claude Code skill that teaches
 a host agent to *consume* the tool (install, init, author, `verify`/`compile`, `deploy`). It ships in
 the wheel as package data, so an installed package can place it.
3. **Record the config** in `.claude/skills/prompt-linker/configs.md` — a **consumer-owned** registry of
 every configuration directory in this repo and its purpose. `init` seeds it and appends a row per
 scaffolded config, but **never overwrites it** (a skill upgrade leaves it untouched), so repo-specific
 paths survive. The skill points agents at it instead of assuming `prompts/`.
4. **Append `compiled/`** to the host `.gitignore` (created if absent; no duplicate if already present).

| Option | Meaning |
|---|---|
| `--skill-only` | Only (re)install the skill — use after a package upgrade to refresh it. Skips scaffold + `.gitignore`. |
| `--no-skill` | Only scaffold + patch `.gitignore`; do not install the skill. |
| `--force` | Overwrite a hand-edited skill, or scaffold into a non-empty `DIR`. |

The installed skill is **version-stamped managed**: its SKILL.md front-matter carries
`x-prompt-linker: {version, sha}` (the `sha` is over the body). A re-run overwrites a matching-or-absent
skill silently (including on upgrade via `--skill-only`) but **refuses a hand-edited one** without
`--force` — edit the source and re-init, never the installed copy.

First-time bootstrap (the skill arrives via the package, so the first call is manual):

```sh
pipx install prompt-linker && prompt-linker init prompts/my-config
```

---

## `verify`

```
prompt-linker verify [ROOT] [--preset NAME] [--set CONTRACT=IMPL...]
```

Proves the configuration is coherent and **writes nothing**. It runs exactly the checks `compile`
runs — coverage, symbol-table integrity, contract fit, the split — plus the deterministic
**security scan** (injection screens: invisible/bidi characters and capability-envelope violations;
[`Verification.md`](https://github.com/ega-ega/prompt-linker/blob/main/Docs/Verification.md)).

**Fail closed:** any violation prints `prompt-linker: <message>` to stderr and exits **1**; non-fatal
advisories print `prompt-linker: warning: <message>` and exit **0**. Every message is catalogued in
[`Errors.md`](./Errors.md).

If a `chunks.lock` is present, `verify` also runs the **chunk-hash pinning** gate (last, after the
content checks): it recomputes the sha256 of every source chunk and fails closed on any drift from the
lock — see [`approve`](#approve) and [`Verification.md`](https://github.com/ega-ega/prompt-linker/blob/main/Docs/Verification.md).

If the manifest records a `linker_version:`, `verify` adds an **advisory** when the installed CLI
differs from it (opt-in drift warning; never blocks) — see [Pinning the dependency](#pinning-the-dependency).

---

## `compile`

```
prompt-linker compile [ROOT] [--preset NAME] [--set CONTRACT=IMPL...] [--out DIR] [--annotated] [--force] [--quiet]
```

Resolves the manifest, verifies (same checks as `verify`), inlines the chosen implementations into the
skeletons, and writes the result. Compiled output is **derived state** — gitignored, regenerated,
never hand-edited. The whole `skeletons/` tree is compiled and mirrored into the output dir, and
a final line reports the output dir and its `config-hash`.

| Option | Meaning |
|---|---|
| `--out DIR` | Output directory under ROOT. **Omitted → content-addressed:** `compiled/<name>-<config-hash>/`, so distinct builds never collide and a host can freeze a run by recording that path. An explicit `--out` writes there verbatim — the caller then manages freeze. |
| `--annotated` | Emit a **debug build** with per-block `<!-- block: … -->` markers, for the AI verifier — **never a runtime artifact** (its header is stamped `ANNOTATED BUILD — NOT for a runtime agent`). Point it at a separate `--out`. |
| `--force` | Overwrite a non-empty `--out` that prompt-linker did **not** generate. By default the compiler **fails closed** rather than clobber a directory without its build marker (e.g. a mistaken `--out src`); overwriting a *previous* prompt-linker build is always allowed (derived state). |
| `--quiet` | Suppress the per-file `compiled <path>` lines on stdout; print only the final `-> <out dir>  (config-hash …)` line. Advisories still print to stderr. Useful for scripting without `--json`. |

The **`config-hash`** identifies the *artifact* (resolved bindings **plus** the text of every source
and inlined impl), so editing an impl's body yields a fresh hash and a fresh output dir — a previously
frozen build is never silently overwritten. It is distinct from the header's `resolution-hash`, which
fingerprints the *bindings* only. The hash is **EOL-invariant** (line endings normalized to LF before
hashing) and the compiled artifact is **written LF** on every OS, so a git CRLF↔LF normalization across
machines/checkouts does not change the hash or trip a false `deploy --check` failure.

The release artifact (plain `compile`) is flat and clean — no per-block markers, no authoring
scaffolding.

**Freezing a run (host side).** `compile` is the linker's half of the freeze; the host does the rest. At
run start: capture the `compiled/<name>-<config-hash>/` path (or the `config-hash` — `--json` reports both
as `out_dir`/`config_hash`), **record it in the run's own record**, and point the agent at that recorded
path — never at "whatever compiled last".
While a run is in flight, do not recompile and repoint it: a manifest edit recompiles for the *next* run
only, and the content-addressed path lands a new build in a new dir without touching the one in flight.
Where the record lives is host-specific; the shipped consumer skill walks a host agent through it.
Mode B is already frozen by `deploy`'s receipt (below).

---

## `deploy`

```
prompt-linker deploy [ROOT] [--preset NAME] [--set CONTRACT=IMPL...] [--root DIR] [--build DIR] [--check] [--force]
```

The **install/distribute** step (mode B): it takes the compiled build apart and lays its pieces into
the host paths another tool discovers by location — a skill bundle into `.claude/skills/<name>/`, prompt
files into a `prompts/` dir — for consumers that **do not run the linker** (a fresh clone, the agent
harness, host CI). Deterministic, model-free. Use it only when a configuration declares a `deploy:` block
in its manifest; otherwise the host points the runtime agent straight at `compile`'s output (mode A) and
never calls `deploy`.

`deploy` is `verify → compile → place → prune → write receipt`. The **intent** (what goes where) is
authored in `Linker.yaml`:

```yaml
deploy:
  - skill: my-skill            # a top-level skeletons/ subdir, laid out whole
    dest:.claude/skills/my-skill
  - src: prompts/system.md     # a single file inside the build
    dest: prompts/system.md
```

`src` resolves **inside the build** (the compiled, flat text — not raw skeletons); `dest` resolves
**relative to the host repo root** (`--root`, default cwd). It writes the **fact** to a committed
`deploy-receipt.json` in ROOT: `{ name, config_hash, root, files: [ {src, dest, sha256} ] }`. The receipt
is derived state — never hand-edited, always committed — and is what `--check` diffs against.

| Option | Meaning |
|---|---|
| `--root DIR` | Host repo root that every `dest` resolves against (default: cwd). Stored in the receipt **as given**, so run from the repo root with the default `--root.` to keep `deploy-receipt.json` portable — an absolute `--root` records an absolute, machine-specific path. |
| `--build DIR` | Deploy a **pre-frozen** build directory instead of compiling fresh — point it at a `compiled/<name>-<config-hash>/` from an earlier `compile` (it must carry the build marker). |
| `--check` | Write nothing; **diff** the committed receipt + on-disk destinations against a fresh build and report drift. The CI/pre-commit freshness gate. |
| `--force` | Overwrite or prune a destination that was hand-edited or not produced by prompt-linker. By default such a destination **fails closed** (the per-file `sha256` in the receipt is the "generated" marker). |

**Write run.** Each destination is guarded before anything is written: a `dest` that matches the prior
receipt's `sha256` is ours and is overwritten silently; anything else is refused unless `--force`. After
writing, destinations that were in the prior receipt but are no longer in the build are **pruned**, and
the now-empty destination directories are removed. Prints `deploy: placed N, pruned M -> <receipt>`.

**`--check` run.** Re-compiles (deterministic → same `config_hash`) and compares against the committed
receipt and the files on disk. Exit `0` if in sync; exit `1` with one line per problem — `stale` (sources
changed, deploy not re-run), `hand-edited` (a destination diverged from the receipt), `missing`/`extra`.

**Commit policy.** `compiled/` stays gitignored; `deploy-receipt.json` is always committed; the
distributed destinations are committed iff a consumer reaches them without the generator.

---

## `check`

```
prompt-linker check [ROOT] [--preset NAME] [--set CONTRACT=IMPL...] [--library] [--security] [--deep]
```

The **AI verifier** — behavioral checks a deterministic pass cannot make ([`Verification.md`](https://github.com/ega-ega/prompt-linker/blob/main/Docs/Verification.md)). Opt-in and model-using: install the extra (`pip install "prompt-linker[ai]"`) and set
`ANTHROPIC_API_KEY`; model `claude-opus-4-8`. It is **read-only** — it judges and reports, and never
edits artifacts. Output goes to stdout; exit is **1** if there are any findings, **0** otherwise.

Default (no flags) runs two passes:

- **conformance** — does each *selected* implementation actually satisfy its contract? One judgment
 per unique `(contract, impl)` pair (deduped).
- **coherence** — do the inlined blocks of each compiled file fit together (and not assume something
 an earlier phase never produced)? Each block carries its **contract signature** as context for this
 judgment — context, not ground truth: a block may sit in a placement its contract does not fit, so
 the verifier judges the text on its own merits.

| Option | Meaning |
|---|---|
| `--library` | Run conformance over **every** implementation of every contract (a source-level audit), not just the selected ones. Skips coherence (nothing is assembled). |
| `--security` | Also run the AI **injection review** — per implementation (anchored to its capability envelope) and over each whole compiled artifact (catches injection split across blocks). |
| `--deep` | Add a **configuration-level (cross-file) coherence** pass on top of the per-file one — all compiled files are reviewed together, so partner blocks that land in *different* files are still cross-checked (a writer in one file, a reader in another). Catches the cross-contract mismatch the per-file pass structurally cannot see ([`Verification.md`](https://github.com/ega-ega/prompt-linker/blob/main/Docs/Verification.md)). No effect with `--library`, or when only one file has slots. |

---

## `approve`

```
prompt-linker approve [ROOT] [--json]
```

Re-blesses the **instruction corpus**: it computes the sha256 of every source chunk (every file under
`contracts/` and `skeletons/`) and writes them to a committed `chunks.lock` in ROOT. This is the
deliberate, reviewable act that the [`verify`](#verify) pinning gate keys off — run it after **you have
reviewed** an intended change to a contract, implementation, or skeleton. Deterministic, model-free; it
writes only `chunks.lock`. Chunk hashes are **EOL-invariant** (normalized to LF), so a git CRLF↔LF flip
does not drift the lock — but a lock approved before this behavior existed must be re-`approve`d once.

Pinning is **opt-in**: a configuration has no gate until the first `approve` creates the lock. Once it
exists, `verify` fails closed on any drift (changed / new / removed chunk) until `approve` is re-run.
The security comes from a **review gate** — commit `chunks.lock` and require sign-off (e.g. CODEOWNERS)
on `contracts/**`, `skeletons/**`, and `chunks.lock`, so the lockfile diff cannot land unreviewed
([`Verification.md`](https://github.com/ega-ega/prompt-linker/blob/main/Docs/Verification.md)). Prints the delta (`N added, N changed, N removed`); when
the lock actually changes it also prints a one-line **reminder** to commit it behind that review gate
(suppressed on a no-op re-approve and in `--json` mode). With `--json`,
`{command, ok, lock, added[], changed[], removed[]}`.

---

## `list`

```
prompt-linker list [ROOT] [--explain [--preset NAME]]
```

Prints the **configuration map** so you can keep many slots straight without reading contract files by
hand: every contract, its class (`run-local` / `shared-state-coupled`), its default impl, all available
impls, and — one column per preset — what that preset **resolves** the contract to. Deterministic and
model-free; reads only the manifest and the symbol table (no compile, no `skeletons/` scan).

Each preset column shows the **effective** resolution — what `compile --preset X` would bind: contract
defaults filled in, the preset's patches composed in order, and the manifest's global `overrides:`
layered on top. The manifest's active `preset:` is marked with a trailing `*`. A `—` means "no
default" or "unbound by that preset".

```
my-config  ·  active preset: team  ·  presets: solo, team

CONTRACT       CLASS                  DEFAULT   IMPLS              solo     team*
task-source    run-local              local     local, tracker     local    tracker
knowledge      shared-state-coupled   —         deferred, inline   inline   deferred
```

**`--explain`** shows, for one preset (`--preset NAME`, default the manifest's active preset), the full
**resolution chain per contract** — every layer that set it, in order, so you see which layer won *and
what it overrode*:

```
my-config  ·  explain: team  ·  preset:team=[solo,network,tracked]

CONTRACT      RESOLUTION  (default ->... -> winner)
task-source   local (default) -> local (patch:solo) -> tracker (patch:network)
knowledge     inline (patch:solo) -> deferred (patch:network)
```

`list` (without `--explain`) takes no `--preset` / `--set` — it shows *all* presets at once. With
`--json`, `{command, ok, configuration, active_preset, presets[], contracts[]}` (each contract entry
`{id, class, default, impls[], bindings{preset: impl}}`); `list --explain --json` instead reports
`{command, mode:"explain", ok, configuration, preset, origin, bindings, sources, trace}`, where
`sources` maps each contract to its winning layer and `trace` is the ordered `[[label, impl], …]` chain.

---

## `diff`

```
prompt-linker diff [ROOT] [--preset NAME] [--set CONTRACT=IMPL...] [--against PRESET]
```

Compares the **resolved bindings** of two sides slot-by-slot, so the daily authoring question — "did
the `team` preset change the right slots?" — is one command instead of diffing two `compiled/` trees. It
compares the *resolutions*, not the compiled text: deterministic, instant, no compile.

- **Left** = `--preset NAME` (default: the manifest's active `preset:`), with any `--set` overrides
 applied. `--set` affects the **left side only** — letting you preview an override against a clean
 preset.
- **Right** = `--against PRESET` if given; **omitted → contract defaults only** (no preset, no
 overrides). So `diff --preset team` answers "what does `team` change vs the contract defaults", and
 `diff --preset team --against solo` compares two presets.

Human output lists the **changed** contracts (impl on each side, `—` for unbound) plus an
`N changed, M unchanged` summary; differences are informational, so `diff` exits `0` whether or not
anything differs (only a malformed binding — e.g. an unknown preset — exits `1`).

```
my-config  diff: team  vs  defaults

CONTRACT       team       defaults
task-source    tracker    local
knowledge      deferred   —

2 changed, 0 unchanged
```

With `--json`, `{command, ok, configuration, left, right, changed, unchanged, contracts[]}`: `left` /
`right` are each `{preset, origin, fingerprint}`, and `contracts[]` lists **every** contract (not just
the changed ones) as `{id, left, right, changed}` so a machine consumer gets the full picture.

---

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success. Advisories may have been printed as warnings. |
| `1` | A deterministic violation (`verify`/`compile`), or the AI verifier reported at least one finding (`check`), or a usage/parse error. |

---

## JSON output

`--json` (on `verify` / `compile` / `deploy` / `check` / `approve` / `list` / `diff` — not `init`) replaces the
human-readable text with **one JSON object on stdout**, so CI and scripted wrappers consume
verdicts/findings programmatically. The exit code is unchanged. In JSON mode stdout is the sole channel: advisories ride
in the object's `warnings` rather than stderr, and a failure prints a structured error object (below)
instead of a stderr line.

Every object carries `command` and a boolean `ok`. Per command:

| Command | Shape (on success) |
|---|---|
| `verify` | `{command, ok, configuration, origin, fingerprint, bindings{contract: impl}, sources{contract: layer}, warnings[]}` |
| `compile` | `{command, ok, configuration, config_hash, out_dir, written[], bindings{contract: impl}, sources{contract: layer}, warnings[]}` |
| `deploy` | `{command, ok, placed[], pruned[], receipt}` |
| `deploy --check` | `{command, mode:"check", ok, mismatches[], in_sync}` — `ok:false`/exit 1 on drift |
| `check` | `{command, ok, configuration, failures, items[]}` |
| `approve` | `{command, ok, lock, added[], changed[], removed[]}` |
| `list` | `{command, ok, configuration, active_preset, presets[], contracts[]}` — each `contracts[]` is `{id, class, default, impls[], bindings{preset: impl}}`. With `--explain`: `{command, mode:"explain", ok, configuration, preset, origin, bindings, sources{contract: layer}, trace{contract: [[label, impl], …]}}` |
| `diff` | `{command, ok, configuration, left, right, changed, unchanged, contracts[]}` — `left`/`right` are `{preset, origin, fingerprint, sources{contract: layer}}`; each `contracts[]` is `{id, left, right, changed}` (all contracts) |

`check`'s `items[]` is one entry **per finding**, each with a fixed key set —
`{kind, contract, impl, file, pass, reason, span, severity}` (`kind` ∈ `conformance`/`coherence`/`security`;
unused keys are `null`). A passing verdict is a single `pass:true` item; a failing one yields an item per
issue/finding so each is addressable. `failures` equals the number of `pass:false` items.

A failure (any `LinkError`: bad bindings, a violation, the AI model call failing) prints
`{command, ok:false, error}` to stdout and still exits 1.

`compile --json` is the machine-readable hook for the **per-run freeze**: read `out_dir`/`config_hash`
straight from the object instead of parsing stdout (see [`PromptLinker.md`](https://github.com/ega-ega/prompt-linker/blob/main/Docs/PromptLinker.md)).

---

## Pinning the dependency

prompt-linker is **consumed as an installed package, never vendored**, so the only lever for a
reproducible build is **pinning the version**. Slot syntax and compile output can shift across versions,
so a teammate who installs a newer prompt-linker can get a different build from identical sources. Pin
it the moment you declare the dependency.

**Find the version to pin** — `prompt-linker --version` prints the installed version. (The installed
consumer skill also carries it as `x-prompt-linker.version` in its `SKILL.md` front-matter, so CI can
assert "built-against == installed".)

**Pin it where your repo already records tool versions** — pick by repo type:

| Repo type | How to pin |
|---|---|
| **Python** | `requirements.txt`: `prompt-linker==X.Y.Z` — or a dev/optional-dependencies entry in `pyproject.toml`. Add the `[ai]` extra if you use `check`: `prompt-linker[ai]==X.Y.Z`. |
| **Non-Python, CLI only** | `pipx install prompt-linker==X.Y.Z`, `uvx prompt-linker@X.Y.Z …`, or a tool-version manager entry (asdf/mise). |

Pin an **exact** version (`==X.Y.Z`), not a range — the build is only as reproducible as the compiler
that produces it. Bump deliberately, re-running `verify`/`compile` to confirm the output is unchanged.

**Make drift loud (optional).** Record the built-against version in a config's `Linker.yaml` as
`linker_version: X.Y.Z` — `init` stamps it at scaffold time. When it is set, `verify` (and `compile`)
emits an advisory if the installed CLI differs, so a version mismatch is visible instead of silently
changing the build. It is opt-in (no field → no check), advisory only (never blocks), and an exact
comparison — only an exact pin guarantees byte-identical output (see the versioning policy in
`CHANGELOG.md`). Re-verify and update the field when you adopt a new version.
