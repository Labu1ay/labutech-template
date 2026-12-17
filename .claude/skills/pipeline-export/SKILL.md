---
name: pipeline-export
description: Guided executor for packaging the portable AI pipeline into a password-protected handoff zip for another project. Owns the AI pre-flight the script cannot — refresh the Deployment docs and PipelineOverview/version before packing, ask for the password at request time, run the export, verify the archive, and brief the handoff. Delegates all packaging mechanics to Tools/export-pipeline.py and all canonical content to Docs/Deployment/Export.md. Trigger with /pipeline-export, "экспортируй пайплайн", "запакуй пайплайн", "собери пакет пайплайна", "export the pipeline", "package the pipeline".
---

# Skill: /pipeline-export

## Goal

Produce a **verified, ship-ready** `AI-Pipeline-Playable-Package.zip` whose docs and capability
description match what is actually inside it. The canonical *content* (INCLUDE/EXCLUDE rationale,
key sanitization, ZipCrypto-vs-AES, §5 target-side adaptation) lives in
`Assets/!AI/Docs/Deployment/Export.md`; the *mechanics* (staging, sanitize, deploy-contract gate,
packaging) live in `Tools/export-pipeline.py`. This skill owns neither — it is the guided
executor around them, exactly as `/pipeline-import` is for `ImportNewProject.md` and
`/machine-bootstrap` is for `NewMachine.md`. Its whole value is the **AI pre-flight the script
cannot do** (doc/overview freshness, version-bump meaning) plus the post-pack verification.

Scope guard: this skill **packages the pipeline outbound**. Importing it into another project is
`/pipeline-import`; standing this repo up on a new machine is `/machine-bootstrap`. Do not
duplicate `Export.md`'s tables or the script's selection logic here — cite them.

No separate probe: the script's own **deploy-contract gate** is the probe — it rehearses the
staging, cross-checks the export set against `Tools/import-check.py`, and verifies the doc
anchors, refusing to pack while red (exit 4). Run it as Step 3; do not reimplement its checks.

---

## Step 0 — Password, at request time

Ask the user for the archive password **now**. Never store it, never reuse a previous one, never
write it into a file, the doc, or the script. It goes over a **separate channel** from the
package (Step 5). If the user wants AES-256 instead of the default ZipCrypto, note it — it
changes the recipient's extraction commands (Step 3).

## Step 1 — Refresh the Deployment docs (AI exporter duty)

The recipient gets the four Deployment docs **verbatim**, and the deploy-contract gate checks
*facts, not prose*. So before packing, skim each of `Docs/Deployment/{README.md, NewMachine.md,
ImportNewProject.md, ImportExistingProject.md, Export.md}` against the **current** scripts and
skills, and fix any stale prose (renamed skills, changed flags, moved paths, dropped steps).
Report what you corrected. This is judgment work the gate will not catch — do not skip it.

## Step 2 — Refresh the capability description & version

Run **`/pipeline-overview-sync`** so `Docs/PipelineOverview.md` and `Settings/PipelineVersion.yaml`
reflect what actually ships. The script stamps `version + commit + date` into `IMPORT-START.md`
mechanically, and **warns** when pipeline commits are newer than the top changelog entry — but the
**semver and its changelog wording are yours**: bump per *shipped meaning*, at this review, not
per commit. Make the changelog entry say what a recipient would care about.

## Step 3 — Run the export

```
python Tools/export-pipeline.py            # prompts for the password (or --password XXXX)
python Tools/export-pipeline.py --aes      # AES-256, only if the recipient uses 7-Zip/WinRAR
python Tools/export-pipeline.py --out <abs-path>   # change target (Export.md §2: keep it absolute)
```

The script gates on the deploy-contract suite (**exit 4** = red — fix the drift, do not
`--skip-checks` except in a real emergency) and aborts on a leaked `GEMINI_API_KEY`
(**exit 3** — Export.md §2). It writes three artifacts at the repo root; the shippable one is
`AI-Pipeline-Playable-Package.zip` (the other two are verified in Step 4, then deleted in Step 4b). If it
warns about a stale changelog, go back to Step 2 rather than packing over it.

7-Zip must be installed (Export.md §4). If the script cannot find `7z`/`7za`/`7zz`, install it
(`winget install 7zip.7zip` / `brew install p7zip`) and re-run — do not fall back to an
unencrypted archive.

## Step 4 — Verify the archive (Export.md §4)

Before declaring success, confirm — with the password the user gave:

- `7z t -p<pw> AI-Pipeline-Playable.zip` → `Everything is Ok`, 0 errors; a **wrong** password is rejected.
- `7z l -p<pw> AI-Pipeline-Playable.zip` root entries are exactly `.claude`, `.mcp.json`,
  `.mcp.json.example`, `Assets`, `Tools`, `CLAUDE.md`, `requirements.txt` — and **none** of
  `settings.local.json`, `AgentOps`, `ProjectSnapshot.yaml`, `SubsystemTags.yaml`. `.claude`
  contains `FableMixture.md`; `Assets/!AI` contains `PlayableForge~`.
- extracted `.mcp.json` reads `GEMINI_API_KEY` = `"${GEMINI_API_KEY}"`, not a real key.
- `IMPORT-START.md` sits next to the zip and names the **flavor-correct** extraction commands
  (ZipCrypto vs `--aes` differ — if you switched flavor, re-run the export, don't hand-edit it).
- `AI-Pipeline-Playable-Package.zip` opens **without** a password and holds exactly two entries:
  `AI-Pipeline-Playable.zip` (still encrypted inside) + `IMPORT-START.md`.

Any check fails → fix and re-export; do not report ready. **Keep the intermediates until the
verification is green** — if a check fails they are your inspection material.

## Step 4b — Delete the intermediates (only after Step 4 is fully green)

The script writes three files (Step 3); the handoff is a single file. Once **every** Step 4 check
has passed, delete the two now-redundant intermediates so only the shippable package remains at
the repo root:

```
rm AI-Pipeline-Playable.zip IMPORT-START.md      # both are already inside AI-Pipeline-Playable-Package.zip
```

Verify-then-delete, in this order: the loose `AI-Pipeline-Playable.zip` and `IMPORT-START.md` are what
Step 4 inspects, so they must still exist during verification; they are byte-identical to the
copies wrapped inside the package, so deleting them loses nothing. Never delete before Step 4 is
green (you'd lose the inspection material), and never delete the package itself. If Step 4 failed,
skip this step entirely and re-export instead.

## Step 5 — Brief the handoff

Tell the user, in one short message:

- Ship **only** `AI-Pipeline-Playable-Package.zip` (single file, opens in any built-in extractor).
- Send the **password over a separate channel** — name the **flavor** you built (ZipCrypto vs
  AES-256), because the recipient's extractor and commands depend on it (Export.md §3: Windows
  Explorer opens only ZipCrypto; macOS Finder opens neither — `unzip -P` / `7zz x`).
- The recipient's path: unpack the payload into an **empty** staging folder → open Claude Code
  there → `/pipeline-import`. `IMPORT-START.md` inside the package says exactly this.

## Report

```
Pipeline Export Report — YYYY-MM-DD

  Version:        <Settings/PipelineVersion.yaml semver — changelog entry added/confirmed>
  Docs refresh:   <files corrected | none stale>
  Overview sync:  <PipelineOverview updated | already current>
  Encryption:     ZipCrypto (Explorer-extractable) | AES-256
  Deploy gate:    green
  Archive verify: <each Step 4 check: pass/fail>
  Cleanup:        <intermediates deleted after green | kept — verify failed>
  Ship:           AI-Pipeline-Playable-Package.zip  (password over a separate channel)

  Status: READY | BLOCKED on <item>
```

Do not report READY unless every Step 4 check actually passed in this run.
