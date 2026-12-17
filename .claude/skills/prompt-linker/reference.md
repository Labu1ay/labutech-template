# prompt-linker — command reference

Self-contained quick reference for consuming the tool. The full command reference is in
[`Commands.md`](./Commands.md) and every error/advisory is in [`Errors.md`](./Errors.md) (both next to
this file). The full design is online: <https://github.com/ega-ega/prompt-linker>.

Every command is `prompt-linker <command> [ROOT] [options]`. `ROOT` is a configuration directory
(holds `Linker.yaml`, `skeletons/`, `contracts/`); it defaults to the current directory.

## Configuration layout

```
<config>/
  Linker.yaml               name + preset + overrides + presets (the build manifest)
  skeletons/                compiled wholesale → compiled/; files with {{ slot: <id> }} are templated,
                            others copied verbatim. A top-level subdir is a "skill" bundle (convention).
  contracts/<id>/
    contract.md             signature: front-matter contract: + class:; body = Input/Output/Invariant
    <impl>.md               one implementation (front-matter contract: + impl:)
```

Identity is the front-matter (`contract:` / `impl:`), not the path. Resolution layers
`defaults → preset → overrides`. Slots may live in **any** file of a bundle (e.g. a `SKILL.md` and
its `references/*`), not just the entry file — the whole tree is scanned.

A **slot token must be on its own line** — `{{ slot: <id> }}` is recognized only when it is the
only thing on the line (leading whitespace is fine). An inline slot (`… see {{ slot: x }} below`) is
**not** filled — it is copied as prose, and its contract then shows up as an `orphan contract`
advisory. `verify`/`compile` warn `slot '… ' is not on its own line at <file>:<line>` when they spot one.

## Commands

| Command | What it does |
|---|---|
| `init [DIR] [--skill-only] [--no-skill] [--force]` | Scaffold a configuration into `DIR` (default `prompts/my-config`), install this skill into `.claude/skills/prompt-linker/`, record the config in `configs.md` (consumer-owned; never overwritten), and append `compiled/` to `.gitignore`. |
| `verify [ROOT] [--preset N] [--set C=I …] [--json]` | Deterministic, fail-closed checks (bindings, contract fit, run-local/shared split) + the security scan. Writes nothing. |
| `compile [ROOT] [--preset N] [--set C=I …] [--out DIR] [--annotated] [--force] [--quiet] [--json]` | Inline the selected impls and write the build. Default output is content-addressed `compiled/<name>-<config-hash>/` (gitignored); prints the path. `--quiet` prints only the out dir + config-hash (not one line per file). `--annotated` emits a **debug build** that labels each filled slot with its `contract → impl` (to check slot placement, or feed the AI verifier); it is stamped *not for a runtime agent* — point it at a separate `--out` and never ship it. |
| `deploy [ROOT] [--preset N] [--set C=I …] [--root DIR] [--build DIR] [--check] [--force] [--json]` | Install/distribute mode: lay the build out into `deploy:` destinations (`dest` relative to `--root`, default cwd) and write `deploy-receipt.json`. `--check` reports drift without writing. |
| `check [ROOT] [--preset N] [--set C=I …] [--library] [--security] [--deep] [--json]` | Opt-in AI verifier (conformance + coherence). Needs `pip install "prompt-linker[ai]"` and `ANTHROPIC_API_KEY`. |
| `approve [ROOT] [--json]` | Re-bless the corpus: write/refresh `chunks.lock` (sha256 of every `contracts/` + `skeletons/` file). Opt-in pinning gate — once the lock exists, `verify` fails closed on any chunk drift until re-approved. |
| `list [ROOT] [--json]` | Print the configuration map: every contract, its class, default, all impls, and one column per preset showing the effective resolved impl (what `compile --preset X` would bind). Read-only; the manifest's active preset is marked `*`. |
| `diff [ROOT] [--preset N] [--set C=I …] [--against P] [--json]` | Diff resolved bindings slot-by-slot: left = `--preset` (+`--set`, left side only), right = `--against` or — omitted — contract defaults. Lists changed contracts + an `N changed, M unchanged` summary. Deterministic, no compile; exits 0 even when things differ. |

Shared resolution options: `--preset NAME` (pick a manifest preset), `--set CONTRACT=IMPL` (per-contract
override; run-local contracts only; repeatable). `--json` (every command but `init`) emits one
machine-readable result object on stdout for CI/scripts — `compile --json` reports `out_dir`/`config_hash`
for the freeze; a failure prints `{command, ok:false, error}` and still exits 1.

## Pinning the dependency

Reproducible builds depend on **pinning the prompt-linker version** — slot syntax and compile output can
shift across versions, so identical sources can build differently under a newer tool. `prompt-linker
--version` prints the installed version to pin (also stamped as `x-prompt-linker.version` in this skill's
front-matter). Pin **exactly** where your repo records tool versions:
- **Python repo** → `prompt-linker==X.Y.Z` in `requirements.txt` / `pyproject.toml` (add `[ai]` if you
  use `check`: `prompt-linker[ai]==X.Y.Z`).
- **Non-Python / CLI only** → `pipx install prompt-linker==X.Y.Z`, `uvx prompt-linker@X.Y.Z`, or an
  asdf/mise entry.

Make drift loud (optional): `init` stamps `linker_version: X.Y.Z` into `Linker.yaml`; when set, `verify`
warns if the installed CLI differs (opt-in, advisory) — resolve the warning by matching the pinned
version, or re-stamp `linker_version` to the installed one. Only an exact pin guarantees identical
output.

## Exit codes

- `0` — success (advisories may print as `warning:`).
- `1` — a deterministic violation (`verify`/`compile`/`deploy`), an AI finding (`check`), a `deploy
  --check` drift, or a usage error.

## Rules that matter

- **Never hand-edit or commit `compiled/`** — it's derived state, regenerated each run.
- **Compile at run start**, always (a full recompile is milliseconds).
- The runtime agent reads the **clean** build, never the `--annotated` debug build.
- A `shared-state-coupled` contract cannot be set as a per-run override — only in a preset.
- If `chunks.lock` exists, **review the change then `approve`** after editing any contract/impl/skeleton —
  `verify` fails closed on chunk drift. **Commit `chunks.lock`** (never `--annotated`/`compiled/`).
