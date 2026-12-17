<!-- Generated from the prompt-linker source by tools/gen_consumer_docs.py — do not hand-edit. Section/Roadmap citations are stripped and design-doc links point at the public repo (https://github.com/ega-ega/prompt-linker/blob/main/Docs). -->

# Prompt Linker — Compilation errors & advisories

Every check the linker performs, the exact message it emits, why it fires, and how to fix it. The
design rationale for each rule is in [`PromptLinker.md`](https://github.com/ega-ega/prompt-linker/blob/main/Docs/PromptLinker.md).

## How errors surface

- **Errors fail closed.** Any violation raises a typed `LinkError`; the linker writes **nothing** and
 exits non-zero. `verify` and `compile` run the *same* checks — `verify` just writes nothing.
 CLI output: `prompt-linker: <message>` on stderr, exit code **1**.
- **Advisories never block.** Non-fatal issues print `prompt-linker: warning: <message>` on stderr and
 compilation still succeeds (exit **0**).
- Messages below show interpolated parts as `<…>`; the literal text is what you can search for.

Checks run in this order (so the *first* failure is the one you see): parse/load → index (symbol
table) → resolve → gather sources → verify.

---

## Parse / load

| Message | When | Fix |
|---|---|---|
| `no manifest at <path>` | No `Linker.yaml` at the ROOT directory. `<path>` is the **resolved absolute** path, so a relative ROOT against a drifted cwd is obvious. | Run against a configuration directory, or add `Linker.yaml`. |
| `<path>: top level must be a mapping` | `Linker.yaml` is not a YAML mapping (e.g. a list or scalar). | Make the top level `key: value` pairs. |
| `<path>: presets must be a mapping of name -> [patch,...]` | `presets:` is present but not a mapping. | Use `presets:\n  name: [patchA, patchB]`. |
| `<path>: overrides: expected a mapping` | `overrides:` (or a patch body) is not a mapping. | Use `contract: impl` pairs. |
| `<path>: preset '<name>' is a mapping, but a preset must now be an ordered LIST of patch names … pre-2.0 format …` | The manifest is in the **pre-2.0** form (a preset written as a `contract → impl` map, optionally with `extends`). That form was removed in 2.0. | Run the consumer skill's *"Convert a legacy configuration to patches"* step — a YAML-only reformat: lift each preset body into a `patches:` entry and make the preset a list of patch names. |
| `<path>: patches must be a mapping of name -> (contract -> impl)` | `patches:` is present but not a mapping. | Use `patches:\n  name:\n    contract: impl`. |
| `<path>: patch '<name>': expected a mapping` | A patch body is not a mapping of `contract: impl`. | Make each patch `contract: impl` pairs. |
| `front-matter must be a mapping` | A file's `--- … ---` front-matter parses to a non-mapping. | Put `key: value` pairs between the `---` fences. |
| `bad --set '<item>'; expected CONTRACT=IMPL` | A CLI `--set` argument is malformed (missing `=`, empty side). | Pass `--set contract=impl`. |
| `<path>: deploy must be a list of mappings` | `deploy:` is present but not a list. | Use a list of `{skill\|src, dest}` entries. |
| `<path>: deploy[<i>]: expected a mapping` | A `deploy:` entry is not a mapping. | Make each entry `key: value` pairs. |
| `<path>: deploy[<i>]: set exactly one of 'skill' or 'src'` | An entry sets both `skill` and `src`, or neither. | Name one source: a whole `skill:` bundle or a single `src:` file. |
| `<path>: deploy[<i>]: 'dest' is required and must be a non-empty string` | An entry has no `dest`. | Add a `dest:` destination path. |
| `<path>: deploy[<i>]: 'dest' must be a relative path inside the repo root (no '..')` | `dest` is absolute or escapes via `..`. | Use a repo-root-relative path that stays inside the repo. |

---

## Index — building the symbol table

The linker scans `contracts/**/*.md`, reads each file's front-matter identity, and builds
`(contract, impl) → path`. Identity is the front-matter, not the path.

| Message | When | Fix |
|---|---|---|
| `no implementation library at <base>` | The configuration has no `contracts/` directory. | Create `contracts/` with at least the contracts your skeletons reference. |
| `<path>: missing contract: in front-matter` | A file under `contracts/` has no `contract:` key. | Add `contract: <id>` front-matter (and `impl:` if it is an implementation). |
| `multiple definition of (<contract>, <impl>): <a> and <b> ` | Two files declare the same `(contract, impl)` — a duplicate symbol. | Remove or re-identify one. Location does not disambiguate; the identity does. |
| `contract '<contract>' defined twice: <a> and <b>` | Two `contract.md`-style files declare the same contract id. | Keep one canonical `contract.md` per contract. |
| `<path>: class '<cls>' must be 'run-local' or 'shared-state-coupled' ` | A contract's `class:` is an unknown value. | Use exactly `run-local` or `shared-state-coupled`. |

---

## Resolve — manifest → binding set

| Message | When | Fix |
|---|---|---|
| `unknown preset '<name>'; known presets: <known>` | `--preset`/manifest `preset:` names a preset not in `presets:`. | Use one of the listed names, or define it. |
| `preset '<name>' references unknown patch '<patch>'; known patches: <known>` | A preset list names a patch not defined under `patches:`. | Use a defined patch name, or add it to `patches:`. |

---

## Gather sources

| Message | When | Fix |
|---|---|---|
| `no skeletons directory at <base>` | The configuration has no `skeletons/` directory. | Add `skeletons/` with at least one skeleton or static file. |
| `no skeleton or static files under <base>` | `skeletons/` exists but is empty. | Put a skeleton (a file with `{{ slot: … }}`) or a static file under it. |

---

## Verify — coherence of the resolution

Run for every contract referenced by a slot in any skeleton.

| Message | When | Fix |
|---|---|---|
| `contract '<contract>' is referenced by a skeleton but unbound` | A slot references a contract with no binding (no default, no preset value, no override). | Give the contract a `default:`, set it in the preset, or pass `--set`. |
| `contract '<contract>' is bound but has no contracts/<contract>/contract.md` | A binding names a contract that has no `contract.md` signature. | Add `contracts/<contract>/contract.md` (front-matter `contract:` + `class:`). |
| `contract '<contract>' bound to impl '<impl>', but no such implementation exists in the symbol table ` | The chosen impl is not defined for that contract. | Fix the impl name in the preset/override, or add the impl file with matching front-matter. |
| `contract '<contract>' is shared-state-coupled; it cannot be set in the override layer — shared-state-coupled bindings are environment-global ` | An `overrides:`/`--set` entry targets a `shared-state-coupled` contract. | Set it in the preset (the environment-global layer), not as a per-run override. Only run-local contracts are overridable. |

---

## Advisories (non-fatal)

These print as `warning:` and do **not** block compilation.

| Message | When | Note |
|---|---|---|
| `slot '{{ slot: <id> }}' is not on its own line at <file>:<line> — … never filled ` | A slot token sits inline with other text. A slot is recognized only as the sole content of its line, so this one is copied as prose and never filled. | Move the token to its own line. Until then its contract also shows as an `orphan contract` — this advisory points at the real cause. |
| `orphan contract '<contract>': defined but referenced by no skeleton` | A contract exists in the library but no skeleton has a slot for it. | Harmless; remove the contract if it is dead, or add the slot if it was forgotten. (If you expected it to be referenced, check for a misplaced inline slot — see the row above.) |
| `impl (<contract>, <impl>) lives at <rel>, not the conventional contracts/<contract>/<impl>.md` | A file's location disagrees with its declared identity. | Resolution still works (identity is the front-matter); move the file to keep the tree tidy. |
| `linker-version drift: this configuration records linker_version <X>, but the installed prompt-linker is <Y> …` | The manifest's optional `linker_version:` differs from the installed CLI; compiled output can differ across versions. | Re-verify the build and update `linker_version:`, or install the recorded version. Opt-in (no field → no check); advisory only. |

---

## Init — host adoption (`Commands.md`)

`init` fails closed before clobbering host files. Errors are `LinkError` → `prompt-linker: <message>`,
exit **1**. (`--skill-only` + `--no-skill` together is caught earlier by the CLI as a usage error,
exit **2**.)

| Message | When | Fix |
|---|---|---|
| `init: <DIR> exists and is not empty; pass --force to scaffold into it` | Scaffolding into a directory that already holds files. | Pick an empty/new `DIR`, or `--force` to scaffold into it. |
| `init: <path>/SKILL.md was hand-edited (stamp mismatch); pass --force to overwrite it` | The installed skill's body no longer matches its `x-prompt-linker` stamp. | Don't hand-edit the installed skill; `--force` to overwrite, or re-author the source skill. |
| `init: --skill-only and --no-skill are mutually exclusive` | Both mode flags passed (when calling `init` directly; the CLI rejects this earlier). | Pass at most one of `--skill-only` / `--no-skill`. |

---

## Deploy — install/distribute (mode B; `Commands.md`)

`deploy` writes into the host tree, so it fails closed before clobbering anything. All errors are
`LinkError` → `prompt-linker: <message>` on stderr, exit **1**, nothing written.

| Message | When | Fix |
|---|---|---|
| ``deploy: the manifest has no `deploy:` block (nothing to install)`` | `deploy` run on a configuration with no `deploy:` map. | Add a `deploy:` block, or use mode A (point the agent at `compile`'s output). |
| `deploy: skill '<skill>' not found in build (<base>)` | A `skill:` mapping names a subdir the build does not have. | Match `skill:` to a top-level `skeletons/` subdir. |
| `deploy: src '<src>' not found in build (<f>)` | A `src:` mapping names a file the build does not have. | Use a path that exists in the compiled build (not a raw skeleton path that was renamed). |
| `deploy: two mappings target the same dest '<dest>'` | Two entries resolve to the same destination. | Give each mapping a distinct `dest`. |
| `deploy: refusing to overwrite <dest>: … Pass --force to overwrite.` | A destination exists but is absent from the receipt or was hand-edited since. | Restore it, remove it, or pass `--force` to overwrite derived state. |
| `deploy: refusing to prune <dest>: it was hand-edited since deploy wrote it. Pass --force to remove.` | A destination slated for pruning no longer matches the receipt's `sha256`. | Confirm it is disposable, then pass `--force`; or keep it by re-adding it to the build. |
| `<dir> is not a prompt-linker build (no <marker>)` | `--build` points at a directory that is not a compiled build. | Point `--build` at a `compiled/<name>-<config-hash>/` produced by `compile`. |

`--check` does not raise — it reports drift (`stale` / `hand-edited` / `missing` / `extra`) on stderr and
exits **1**; in sync exits **0**.

---

## Security scan — deterministic (in `verify`; Verification)

Runs over selected impl bodies (envelope-aware) plus skeleton/static text. Two outcomes:

- **Hard-fail (fail-closed)** — raised together as one error, `prompt-linker: security scan: <N> hard
  finding(s) — injection risk (Verification):` with one line per finding (each names the detector,
 the `<file>:<line>`, and what to fix). Exit **1**, nothing is written. Caught classes: invisible/bidi
 control characters, and impls that break their contract's declared `allow` envelope.
- **Advisory** — `prompt-linker: warning: security [<kind>] <file>:<line>: <detail>`; never blocks
 (exit **0**). Review each; declaring an `allow` envelope promotes a real policy to a hard-fail.

The **exact** per-finding catalog is kept in the repo only, not in the published package. Maintainers:
see `Docs/private/Errors.md` and the `compiler.py` comments.

## Chunk-hash pinning (in `verify`; Verification)

Opt-in: only enforced when a `chunks.lock` exists (write one with `prompt-linker approve`). The gate runs
**last** in `verify`, so a binding/security error always surfaces first. Errors are `LinkError` →
`prompt-linker: <message>` on stderr, exit **1**.

| Message | When | Fix |
|---|---|---|
| `chunk-hash pinning: <N> chunk(s) drift from chunks.lock — … re-approve with prompt-linker approve …` | A file under `contracts/` or `skeletons/` was changed, added, or removed since approval (each is listed: `changed:` / `unapproved (new):` / `removed (stale lock entry):`). | Review the listed change; if intended, run `prompt-linker approve` to re-bless and commit the `chunks.lock` diff. |
| `<path>: cannot read lockfile (<err>)` | `chunks.lock` exists but is unreadable / not valid JSON. | Restore or regenerate it with `prompt-linker approve`. |
| `<path>: malformed lockfile (expected a 'chunks' mapping)` | `chunks.lock` parses but lacks the `chunks` map. | Regenerate it with `prompt-linker approve`. |

## Security & behavioral — AI verifier (`check`; Verification)

`prompt-linker check` is model-using and opt-in. Its findings are reported to stdout (non-zero exit on
any), not raised as `LinkError`. The one hard error it can raise:

| Message | When | Fix |
|---|---|---|
| `the AI verifier needs the 'anthropic' package — install it with pip install "prompt-linker[ai]" …` | `check` invoked without the optional `anthropic` dependency. | `pip install "prompt-linker[ai]"`, and set `ANTHROPIC_API_KEY`. |
