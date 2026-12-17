"""Tests for Tools/import-check.py (pipeline-import probe).

Locks the pure helpers (leak detection, case detection, collision inventory) and the two
check modes end-to-end on synthetic staging/target trees. The module name has a hyphen, so
it is loaded by path; ROOT is patched per test to point at the synthetic staging/target.
"""
import importlib.util
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def load_ic(root=None):
    p = REPO_ROOT / "Tools" / "import-check.py"
    spec = importlib.util.spec_from_file_location("import_check_mod", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if root is not None:
        mod.ROOT = Path(root)
    return mod


def make_staging(root):
    """Minimal staged archive satisfying REQUIRED_ENTRIES."""
    ic = load_ic()
    for entry in ic.REQUIRED_ENTRIES:
        p = root / entry
        if "." in p.name and not entry.endswith(("Specs", "Scripts", "skills")):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x", encoding="utf-8")
        else:
            p.mkdir(parents=True, exist_ok=True)
    return root


def make_unity_target(root, version="2021.3.45f2"):
    ps = root / "ProjectSettings"
    ps.mkdir(parents=True, exist_ok=True)
    (ps / "ProjectVersion.txt").write_text(
        f"m_EditorVersion: {version}\n", encoding="utf-8")
    (root / "Assets").mkdir(exist_ok=True)
    return root


def run_staging(staging, target):
    ic = load_ic(staging)
    results = []
    ic.check_staging(target, lambda s, n, d="": results.append(
        {"status": s, "name": n, "detail": d}))
    return results


def statuses(results):
    return {r["name"]: r["status"] for r in results}


# --- pure helpers -----------------------------------------------------------

def test_mcp_key_leaked(tmp_path):
    ic = load_ic()
    mcp = tmp_path / ".mcp.json"
    assert not ic.mcp_key_leaked(mcp)  # missing file
    mcp.write_text(json.dumps(
        {"mcpServers": {"g": {"env": {"GEMINI_API_KEY": "${GEMINI_API_KEY}"}}}}),
        encoding="utf-8")
    assert not ic.mcp_key_leaked(mcp)  # placeholder
    mcp.write_text(json.dumps(
        {"mcpServers": {"g": {"env": {"GEMINI_API_KEY": "AIzaREAL"}}}}),
        encoding="utf-8")
    assert ic.mcp_key_leaked(mcp)  # real value


def test_pipeline_version_parses_semver(tmp_path):
    ic = load_ic()
    assert ic.pipeline_version(tmp_path) is None  # missing file
    f = tmp_path / "Assets" / "!AI" / "Settings"
    f.mkdir(parents=True)
    (f / "PipelineVersion.yaml").write_text(
        "# comment\nversion: 1.2.3\nchangelog: []\n", encoding="utf-8")
    assert ic.pipeline_version(tmp_path) == "1.2.3"


def test_detect_case(tmp_path):
    ic = load_ic()
    target = make_unity_target(tmp_path / "t")
    assert ic.detect_case(target)[0] == "new-project"
    (target / "Assets" / "Scripts").mkdir(parents=True)
    (target / "Assets" / "Scripts" / "Game.cs").write_text("//", encoding="utf-8")
    assert ic.detect_case(target)[0] == "existing-project"
    (target / "AGENTS.md").write_text("x", encoding="utf-8")
    case, foreign = ic.detect_case(target)
    assert case == "existing-project+agent-configs"
    assert "AGENTS.md" in foreign


def deploy_pipeline_markers(target, version="1.1.0"):
    """Make a target look like it already runs a pipeline deployment."""
    s = target / "Assets" / "!AI" / "Settings"
    s.mkdir(parents=True, exist_ok=True)
    (s / "PipelineVersion.yaml").write_text(f"version: {version}\n", encoding="utf-8")
    (target / ".claude" / "skills").mkdir(parents=True, exist_ok=True)
    (target / "CLAUDE.md").write_text("pipeline", encoding="utf-8")
    return target


def test_detect_existing_pipeline_beats_agent_configs(tmp_path):
    ic = load_ic()
    target = make_unity_target(tmp_path / "t")
    deploy_pipeline_markers(target)
    # own CLAUDE.md/.claude present, but they are the pipeline's - not "foreign"
    case, foreign = ic.detect_case(target)
    assert case == "existing-pipeline"
    assert foreign == []


def test_semver_tuple():
    ic = load_ic()
    assert ic.semver_tuple("2.0.0") == (2, 0, 0)
    assert ic.semver_tuple("1.10.3-rc1") == (1, 10, 3)
    assert ic.semver_tuple(None) is None
    assert ic.semver_tuple("garbage") is None


def test_plugins_code_does_not_count_as_own_code(tmp_path):
    ic = load_ic()
    target = make_unity_target(tmp_path / "t")
    vendor = target / "Assets" / "Plugins" / "Vendor"
    vendor.mkdir(parents=True)
    (vendor / "Vendor.cs").write_text("//", encoding="utf-8")
    assert ic.detect_case(target)[0] == "new-project"


def test_collisions_counts_per_top_level(tmp_path):
    ic = load_ic()
    staging = tmp_path / "s"
    target = tmp_path / "t"
    for base in (staging, target):
        (base / "Tools").mkdir(parents=True)
        (base / "Tools" / "a.py").write_text("x", encoding="utf-8")
        (base / "CLAUDE.md").write_text("x", encoding="utf-8")
    (staging / "Tools" / "only_staged.py").write_text("x", encoding="utf-8")
    hits = ic.collisions(staging, target)
    assert hits == {"Tools": 1, "CLAUDE.md": 1}


# --- staging mode -----------------------------------------------------------

def test_staging_clean_archive_and_new_project(tmp_path):
    staging = make_staging(tmp_path / "staging")
    target = make_unity_target(tmp_path / "target")
    results = run_staging(staging, target)
    st = statuses(results)
    assert st["target-unity"] == "OK"
    assert st["case"] == "INFO"
    assert st["collisions"] == "OK"
    assert not [r for r in results if r["status"] == "MISS"]
    assert [r["detail"] for r in results if r["name"] == "case"] == ["new-project"]


def test_staging_flags_history_leak_and_key(tmp_path):
    staging = make_staging(tmp_path / "staging")
    (staging / "Assets" / "!AI" / "AgentOps").mkdir(parents=True)
    (staging / ".mcp.json").write_text(json.dumps(
        {"mcpServers": {"g": {"env": {"GEMINI_API_KEY": "AIzaREAL"}}}}),
        encoding="utf-8")
    target = make_unity_target(tmp_path / "target")
    st = statuses(run_staging(staging, target))
    assert st["leak:Assets/!AI/AgentOps"] == "MISS"
    assert st["leak:mcp-key"] == "MISS"


def test_staging_rejects_overlapping_target(tmp_path):
    staging = make_staging(tmp_path / "staging")
    st = statuses(run_staging(staging, staging / "sub"))
    assert st["target"] == "MISS"


def test_staging_rejects_non_unity_target(tmp_path):
    staging = make_staging(tmp_path / "staging")
    target = tmp_path / "target"
    target.mkdir()
    st = statuses(run_staging(staging, target))
    assert st["target-unity"] == "MISS"


def test_staging_warns_on_unity_version_and_musthaves(tmp_path):
    staging = make_staging(tmp_path / "staging")
    target = make_unity_target(tmp_path / "target", version="2022.3.10f1")
    (target / "Assets" / "Scripts").mkdir(parents=True)
    (target / "Assets" / "Scripts" / "Game.cs").write_text("//", encoding="utf-8")
    st = statuses(run_staging(staging, target))
    assert st["unity-adaptation"] == "WARN"
    assert st["unity-mcp-package"] == "WARN"


def test_staging_existing_pipeline_upgrade(tmp_path):
    staging = make_staging(tmp_path / "staging")
    (staging / "Assets" / "!AI" / "Settings" / "PipelineVersion.yaml").write_text(
        "version: 2.0.0\n", encoding="utf-8")
    target = make_unity_target(tmp_path / "target")
    deploy_pipeline_markers(target, version="1.1.0")
    # previous-version leftovers (paths concatenated - not live references):
    forge = target / "Assets" / "!AI" / ("PromptForge" + "~")
    forge.mkdir(parents=True)
    (forge / "Linker.yaml").write_text("x", encoding="utf-8")
    (target / "Assets" / "!AI" / ("Memo" + "ry")).mkdir()
    results = run_staging(staging, target)
    st = statuses(results)
    assert [r["detail"] for r in results if r["name"] == "case"] == ["existing-pipeline"]
    assert st["pipeline-versions"] == "INFO"
    assert "pipeline-downgrade" not in st
    assert st["obsolete:" + "Assets/!AI/" + "PromptForge~"] == "WARN"
    assert st["previous-state:" + "Assets/!AI/" + "Memory"] == "INFO"
    # collisions are expected in an upgrade - informational, not warnings:
    assert st["collision:CLAUDE.md"] == "INFO"


def write_lifecycle(target, stage, finished="", sessions=0, open_tasks=0):
    """Give the target a playable lifecycle: state file + Session_* + backlog."""
    ops = target / "Assets" / "!AI" / "AgentOps"
    (ops / "Shared").mkdir(parents=True, exist_ok=True)
    (ops / "Shared" / "PlayableState.yaml").write_text(
        f'schema: 1\nstage: {stage}\nfinished: "{finished}"\n', encoding="utf-8")
    for i in range(sessions):
        (ops / f"Session_{i + 1:03d}_Work").mkdir(exist_ok=True)
    (ops / "Backlog.md").write_text(
        "# Backlog\n" + "\nstatus: todo\n" * open_tasks, encoding="utf-8")
    return target


def test_staging_flags_a_mid_flight_target(tmp_path):
    """A playable in production must be routed to the Sec.6 harvest/convert pass -
    the `case:` line alone cannot say it (same case as a finished target)."""
    staging = make_staging(tmp_path / "staging")
    target = deploy_pipeline_markers(make_unity_target(tmp_path / "target"))
    write_lifecycle(target, "production", sessions=2, open_tasks=3)
    results = run_staging(staging, target)
    assert statuses(results)["target-lifecycle"] == "WARN"
    detail = [r["detail"] for r in results if r["name"] == "target-lifecycle"][0]
    assert "2 session folder(s)" in detail and "3 open backlog task(s)" in detail


def test_staging_calls_a_finished_target_a_donor(tmp_path):
    """Same markers as mid-flight (sessions, a state file) but a closed lifecycle:
    it is a donor, and Sec.6 must NOT fire."""
    staging = make_staging(tmp_path / "staging")
    target = deploy_pipeline_markers(make_unity_target(tmp_path / "target"))
    write_lifecycle(target, "finished", finished="2026-07-30", sessions=2)
    results = run_staging(staging, target)
    assert statuses(results)["target-lifecycle"] == "INFO"
    assert "DONOR" in [r["detail"] for r in results
                       if r["name"] == "target-lifecycle"][0]


def test_staging_reports_no_lifecycle_on_a_bare_target(tmp_path):
    staging = make_staging(tmp_path / "staging")
    target = make_unity_target(tmp_path / "target")
    (target / "Assets" / "Scripts").mkdir(parents=True)   # own code, no pipeline
    (target / "Assets" / "Scripts" / "Player.cs").write_text("x", encoding="utf-8")
    results = run_staging(staging, target)
    assert statuses(results)["target-lifecycle"] == "INFO"
    detail = [r["detail"] for r in results if r["name"] == "target-lifecycle"][0]
    assert "no playable lifecycle" in detail and "ask the operator" in detail


def test_staging_warns_on_pipeline_downgrade(tmp_path):
    staging = make_staging(tmp_path / "staging")
    (staging / "Assets" / "!AI" / "Settings" / "PipelineVersion.yaml").write_text(
        "version: 1.0.0\n", encoding="utf-8")
    target = make_unity_target(tmp_path / "target")
    deploy_pipeline_markers(target, version="2.0.0")
    st = statuses(run_staging(staging, target))
    assert st["pipeline-downgrade"] == "WARN"


def test_staging_same_version_is_reimport(tmp_path):
    staging = make_staging(tmp_path / "staging")
    (staging / "Assets" / "!AI" / "Settings" / "PipelineVersion.yaml").write_text(
        "version: 2.0.0\n", encoding="utf-8")
    target = make_unity_target(tmp_path / "target")
    deploy_pipeline_markers(target, version="2.0.0")
    st = statuses(run_staging(staging, target))
    assert st["pipeline-same-version"] == "INFO"
    assert "pipeline-downgrade" not in st


def test_staging_detects_mcp_via_manifest(tmp_path):
    staging = make_staging(tmp_path / "staging")
    target = make_unity_target(tmp_path / "target")
    (target / "Assets" / "Scripts").mkdir(parents=True)
    (target / "Assets" / "Scripts" / "Game.cs").write_text("//", encoding="utf-8")
    pkg = target / "Packages"
    pkg.mkdir()
    (pkg / "manifest.json").write_text(json.dumps({"dependencies": {
        "com.coplaydev.unity-mcp": "1.0.0"}}), encoding="utf-8")
    st = statuses(run_staging(staging, target))
    assert st["unity-mcp-package"] == "OK"


# --- verify mode ------------------------------------------------------------

def run_verify(root):
    ic = load_ic(root)
    results = []
    ic.check_verify(lambda s, n, d="": results.append(
        {"status": s, "name": n, "detail": d}))
    return results


def test_verify_green_after_full_import(tmp_path):
    root = make_staging(tmp_path / "t")
    make_unity_target(root)
    st = statuses(run_verify(root))
    assert not [n for n, s in st.items() if s == "MISS"]


def test_verify_warns_on_obsolete_leftovers(tmp_path):
    root = make_staging(tmp_path / "t")
    make_unity_target(root)
    forge = root / "Assets" / "!AI" / ("PromptForge" + "~")
    forge.mkdir(parents=True)
    (forge / "Linker.yaml").write_text("x", encoding="utf-8")
    st = statuses(run_verify(root))
    assert st["obsolete:" + "Assets/!AI/" + "PromptForge~"] == "WARN"
    assert not [n for n, s in st.items() if s == "MISS"]  # WARN, not blocking


def test_verify_flags_source_sessions(tmp_path):
    root = make_staging(tmp_path / "t")
    make_unity_target(root)
    (root / "Assets" / "!AI" / "AgentOps" / "Session_2026-01-01").mkdir(parents=True)
    st = statuses(run_verify(root))
    assert st["leak:sessions"] == "MISS"


def test_verify_requires_gitignore_for_secret(tmp_path):
    root = make_staging(tmp_path / "t")
    make_unity_target(root)
    (root / ".git").mkdir()
    st = statuses(run_verify(root))
    assert st["gitignore"] == "MISS"
    (root / ".gitignore").write_text(".mcp.json\n", encoding="utf-8")
    st = statuses(run_verify(root))
    assert st["gitignore"] == "OK"
