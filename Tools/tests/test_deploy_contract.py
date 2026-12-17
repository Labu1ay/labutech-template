"""Deploy-contract tests - export <-> import <-> docs consistency.

Run automatically on every commit (the pre-commit hook runs pytest) and again
by export-pipeline.py as a blocking gate before packaging (--skip-checks
bypasses in an emergency). Three layers:

  1. Export rehearsal: build_stage() against the real repo tree - every
     import-check REQUIRED_ENTRIES must land, no history/secret may leak,
     none of the deliberately-removed full-pipeline machinery may reappear.
  2. End-to-end: import-check's staging checks run on the real staged tree
     against a synthetic Unity target -> no blocking findings.
  3. Drift guards: a new top-level pipeline entry must get an explicit travel
     disposition below; doc anchor facts must keep matching the scripts
     (Export.md section 1/4 mirrors, NewMachine.md section 2 tool table).

When a test here fails after a pipeline change: decide whether the new piece
travels, update export-pipeline.py INCLUDE/EXCLUDE and import-check.py
REQUIRED_ENTRIES, mirror the decision in Export.md section 1, then update the
disposition lists in this file.
"""
import importlib.util
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

# These tests rehearse exporting from this playable-only repo; the PlayableForge~
# config is the marker that the pipeline (and its export tooling) is present.
if not (REPO_ROOT / "Assets" / "!AI" / "PlayableForge~").exists():
    pytest.skip("deploy-contract tests run only in the pipeline source repo",
                allow_module_level=True)


def load_tool(filename):
    p = REPO_ROOT / "Tools" / filename
    spec = importlib.util.spec_from_file_location(
        filename.removesuffix(".py").replace("-", "_") + "_mod", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def staged(tmp_path_factory):
    """The real export staging, built once per test run (no 7-Zip involved)."""
    ep = load_tool("export-pipeline.py")
    stage = tmp_path_factory.mktemp("export_stage")
    ep.build_stage(stage)
    ep.sanitize_mcp(stage)
    return stage


# --- 1. export rehearsal ------------------------------------------------------

def test_every_import_required_entry_is_exported(staged):
    ic = load_tool("import-check.py")
    missing = [e for e in ic.REQUIRED_ENTRIES if not (staged / e).exists()]
    assert not missing, (
        f"export INCLUDE no longer covers import-check REQUIRED_ENTRIES: {missing}")


def test_no_history_or_secrets_leak_into_export(staged):
    ic = load_tool("import-check.py")
    leaked = [p for p in ic.HISTORY_LEAKS if (staged / p).exists()]
    assert not leaked, f"source-project history traveled: {leaked}"
    assert not ic.mcp_key_leaked(staged / ".mcp.json")
    for pattern in ("*.ulf", "*.alf"):  # Unity license files
        assert not list(staged.rglob(pattern)), f"license files leaked ({pattern})"
    for runtime in ("logs", "license"):
        assert not (staged / "Tools" / "agent-worker" / runtime).exists(), (
            f"agent-worker runtime state leaked: {runtime}/")


def test_no_removed_full_pipeline_machinery_reappears(staged):
    """The playable-only conversion (Docs/Playables/ArtifactsDisposition.md)
    deleted these verticals; none may creep back into the shipped pipeline.
    (Paths concatenated so path-verify doesn't read them as live references.)"""
    ai, skills = "Assets/!AI" + "/", ".claude/skills" + "/"
    must_not_travel = [
        ai + "PromptForge~",
        ai + "Docs/Pipeline.md",
        ai + "Settings/TestingPolicy.yaml",
        ai + "Settings/Budgets.yaml",
        ai + "CodeConvention/Common.md",
        ai + "CodeConvention/Testing.md",
        ai + "Memory",
        skills + "test-gate",
        skills + "memory-scout",
        skills + "integrate",
        skills + "snapshot-update",
        ".claude/agents" + "/memory-scout.md",
        # repo-resident but excluded (export-pipeline.py EXCLUDE_PREFIXES):
        skills + "pipeline-overview-sync",
        skills + "backlog-runner",
        skills + "pipeline-retro-audit",
        ai + "Docs/Audits",
        ai + "PlayableForge~/compiled",
    ]
    leaked = [p for p in must_not_travel if (staged / p).exists()]
    assert not leaked, f"full-pipeline machinery leaked into the export: {leaked}"


def test_stage_ships_the_game_mode_anchors(staged):
    claude = (staged / "CLAUDE.md").read_text(encoding="utf-8")
    assert "GameConventions.md" in claude, \
        "root CLAUDE.md in the export is not the game variant"
    editorconfig = (staged / "Assets" / ".editorconfig").read_text(encoding="utf-8")
    assert "PLAYABLE-MODE" in editorconfig, \
        "Assets/.editorconfig in the export does not carry the playable severities"
    wc = (staged / ".claude" / "skills" / "work-cycle" / "SKILL.md").read_text(
        encoding="utf-8")
    assert "GameConventions.md" in wc, "shipped work-cycle is not the game variant"
    assert (staged / "Assets" / "!AI" / "PlayableForge~" / "deploy-receipt.json").exists(), \
        "deploy receipt must travel so the target's promptforge-check gates the skills"


# --- 2. end-to-end: staged tree passes the import probe ------------------------

def test_staged_tree_passes_import_probe(staged, tmp_path):
    ic = load_tool("import-check.py")
    target = tmp_path / "target"
    (target / "ProjectSettings").mkdir(parents=True)
    (target / "ProjectSettings" / "ProjectVersion.txt").write_text(
        "m_EditorVersion: 2021.3.45f2\n", encoding="utf-8")
    (target / "Assets").mkdir()
    ic.ROOT = staged
    results = []
    ic.check_staging(target, lambda s, n, d="": results.append((s, n, d)))
    blocking = [r for r in results if r[0] == "MISS"]
    assert not blocking, f"import probe rejects the real export: {blocking}"


# --- 3a. drift guard: new pipeline entries need an explicit disposition --------
# Disposition = does it travel in the export? portable -> yes (INCLUDE);
# history/machine-local -> no (EXCLUDE); per-file -> the entry's files are
# listed individually in export-pipeline.py INCLUDE.

AI_TOPLEVEL = {
    "CodeConvention": "portable",
    "Docs": "portable",
    "Specs": "portable",
    "Scripts": "portable",
    "PlayableForge~": "portable",  # playable skill sources (the only linker config)
    "Playable": "portable",        # playable templates
    "AgentOps": "history",
    "Settings": "per-file",
    "Feedback": "per-file",  # README (the write-only contract) travels; remark files stay
    "SpecIntake": "per-file",  # README (the capture contract) travels; day files stay
}

SETTINGS_YAML = {
    "PipelineVersion.yaml": "portable",
    "PipelineSettings.yaml": "portable",
}

CLAUDE_TOPLEVEL = {
    "skills": "portable",
    "agents": "portable",
    "settings.json": "portable",
    "FableMixture.md": "portable",
    "settings.local.json": "machine-local",
    ".obsidian": "machine-local",
    "work-cycle-runner": "machine-local",  # headless-runner state: lock, stop sentinels, logs
}


def actual_entries(path, suffix_filter=None):
    names = set()
    for p in path.iterdir():
        if p.name.endswith(".meta"):
            continue
        if suffix_filter and p.suffix != suffix_filter:
            continue
        names.add(p.name)
    return names


# Dispositions whose entries may legitimately be absent: machine-local files are never
# shipped (and may not exist even on a fresh clone), history is created by the lifecycle
# after import - so their absence is a valid state, not a stale declaration.
ABSENT_OK = {"machine-local", "history"}


def assert_dispositions(actual, declared, where):
    undecided = actual - set(declared)
    stale = {n for n in set(declared) - actual if declared[n] not in ABSENT_OK}
    assert not undecided, (
        f"new {where} entries without a travel disposition: {sorted(undecided)} - "
        "decide portable/history, update export-pipeline.py + Export.md sec.1, "
        "then declare them in test_deploy_contract.py")
    assert not stale, f"declared {where} entries no longer exist: {sorted(stale)}"


def test_ai_toplevel_dispositions_are_complete():
    assert_dispositions(actual_entries(REPO_ROOT / "Assets" / "!AI"),
                        AI_TOPLEVEL, "Assets/!AI")


def test_settings_yaml_dispositions_are_complete():
    assert_dispositions(
        actual_entries(REPO_ROOT / "Assets" / "!AI" / "Settings", suffix_filter=".yaml"),
        SETTINGS_YAML, "Assets/!AI/Settings")


def test_claude_toplevel_dispositions_are_complete():
    assert_dispositions(actual_entries(REPO_ROOT / ".claude"),
                        CLAUDE_TOPLEVEL, ".claude")


# --- 3b. doc anchors: docs must keep naming the script facts -------------------

def deployment_doc(name):
    return (REPO_ROOT / "Assets" / "!AI" / "Docs" / "Deployment" / name).read_text(
        encoding="utf-8")


def test_export_doc_mirrors_every_exclusion():
    ep = load_tool("export-pipeline.py")
    doc = deployment_doc("Export.md")
    unmentioned = [frag for frag in sorted(ep.EXCLUDE_PARTS | ep.EXCLUDE_DIRS)
                   if frag not in doc]
    unmentioned += [p for p in ep.EXCLUDE_PREFIXES if p not in doc]
    assert not unmentioned, (
        f"Export.md sec.1 no longer mentions excluded items: {unmentioned}")


def test_export_doc_names_the_shipped_artifacts():
    doc = deployment_doc("Export.md")
    for anchor in ("AI-Pipeline-Playable-Package.zip", "IMPORT-START.md", "/pipeline-import",
                   ".mcp.json.example", "FableMixture.md", "PlayableForge~",
                   "requirements.txt", "PipelineVersion.yaml", "PipelineOverview.md"):
        assert anchor in doc, f"Export.md lost the '{anchor}' anchor"


def test_pipeline_overview_mentions_every_skill():
    """PipelineOverview.md is the recipient-facing capability description - a
    skill it does not mention is invisible to the people deciding to adopt.
    Refresh with /pipeline-overview-sync when this fails."""
    overview = (REPO_ROOT / "Assets" / "!AI" / "Docs" / "PipelineOverview.md").read_text(
        encoding="utf-8")
    skills = [d.name for d in (REPO_ROOT / ".claude" / "skills").iterdir()
              if (d / "SKILL.md").exists()]
    unmentioned = [s for s in skills if s not in overview]
    assert not unmentioned, (
        f"PipelineOverview.md does not mention skills: {unmentioned} - "
        "run /pipeline-overview-sync to refresh the capability map")


# bootstrap-check HINTS key -> the token NewMachine.md sec.2 must contain.
HINT_DOC_TOKENS = {
    "python-launcher": "Python",
    "git": "git",
    "dotnet": ".NET SDK",
    "dotnet-format": "dotnet-format",
    "claude": "Claude Code",
    "uvx": "uv",
    "7z": "7-Zip",
    "rosetta": "Rosetta 2",
    "pip-deps": "requirements.txt",
    "hooks-path": "core.hooksPath",
    "mcp-json": ".mcp.json",
    "unity": "Unity Hub",
    "library": "Library/",
    "csproj": "Regenerate project files",
}


def test_newmachine_doc_names_all_precommit_gates():
    """NewMachine.md section 3 (a portable doc) must keep describing what wiring
    the hook actually enables - all four gates, not the historical two."""
    hook = (REPO_ROOT / "Tools" / "git-hooks" / "pre-commit").read_text(encoding="utf-8")
    doc = deployment_doc("NewMachine.md")
    for gate, hook_token in (("secret guard", ".mcp.json"),
                             ("path-verify", "path-verify.py"),
                             ("promptforge", "promptforge-check.py"),
                             ("pytest", "pytest")):
        assert hook_token in hook, f"pre-commit hook lost its '{gate}' gate?"
        assert gate in doc, f"NewMachine.md no longer mentions the '{gate}' pre-commit gate"


def test_newmachine_doc_covers_every_probed_tool():
    bc = load_tool("bootstrap-check.py")
    unmapped = set(bc.HINTS) - set(HINT_DOC_TOKENS)
    assert not unmapped, (
        f"bootstrap-check HINTS gained keys with no NewMachine.md anchor: "
        f"{sorted(unmapped)} - add the doc row and map it here")
    doc = deployment_doc("NewMachine.md")
    missing = [f"{k} ('{tok}')" for k, tok in HINT_DOC_TOKENS.items() if tok not in doc]
    assert not missing, f"NewMachine.md lost tool anchors: {missing}"
