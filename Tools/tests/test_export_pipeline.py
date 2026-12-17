"""Tests for Tools/export-pipeline.py (pure parts only - no 7-Zip involved).

Locks the exclusion rules (machine-local runtime state must not travel), the
IMPORT-START.md generation (flavor-correct extraction commands), and the outer
package wrapping. The zip-encryption path needs 7-Zip and is exercised by the
Export.md section 4 manual verify, not here.
"""
import importlib.util
import zipfile
from pathlib import Path, PurePosixPath

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def load_ep():
    p = REPO_ROOT / "Tools" / "export-pipeline.py"
    spec = importlib.util.spec_from_file_location("export_pipeline_mod", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rel(path_str):
    return Path(PurePosixPath(path_str))


def test_excluded_drops_runtime_and_history():
    ep = load_ep()
    for p in ("Tools/agent-worker/license/Unity_v2021.x.ulf",
              "Tools/agent-worker/logs/session-20260615.json",
              "Tools/agent-worker/.env",
              ".claude/settings.local.json",
              "Assets/!AI/AgentOps/Shared/ProjectSnapshot.yaml",
              "Assets/!AI/Docs/Git.md"):
        assert ep.excluded(rel(p)), p


def test_prefix_excluded_drops_canon_maintenance_and_derived_state():
    ep = load_ep()
    for p in (".claude/skills/pipeline-overview-sync/SKILL.md",
              ".claude/skills/backlog-runner/SKILL.md",
              # concatenated so path-verify doesn't read the synthetic path as a live ref
              "Assets/!AI/PlayableForge~/compiled/" + "Playable-abc/work-cycle/SKILL.md",
              # team-mode worker machinery: the whole tree stays home in playable-only mode
              "Tools/agent-worker/driver.py",
              "Tools/agent-worker/.env.example",
              "Tools/agent-worker/license-activator/Dockerfile"):
        assert ep.prefix_excluded(rel(p)), p
    for p in ("Assets/!AI/PlayableForge~/Linker.yaml",
              "Assets/!AI/PlayableForge~/deploy-receipt.json",
              ".claude/skills/work-cycle/SKILL.md"):
        assert not ep.prefix_excluded(rel(p)), p


def test_excluded_keeps_portable_neighbors():
    ep = load_ep()
    for p in ("Tools/lint-fix.py",
              "Tools/git-hooks/pre-commit",
              ".claude/settings.json",
              "Assets/!AI/CodeConvention/GameConventions.md"):
        assert not (ep.excluded(rel(p)) or ep.prefix_excluded(rel(p))), p


def test_import_start_flavor_commands(tmp_path):
    ep = load_ep()
    out = tmp_path / "AI-Pipeline-Playable.zip"
    out.write_bytes(b"stub")
    plain = ep.write_import_start(out, aes=False).read_text(encoding="utf-8")
    assert "unzip -P" in plain and "/pipeline-import" in plain
    aes = ep.write_import_start(out, aes=True).read_text(encoding="utf-8")
    assert "7zz x" in aes and "AES-256" in aes


def test_version_stamp_combines_semver_commit_and_date():
    ep = load_ep()
    import re
    import subprocess
    stamp = ep.version_stamp()
    # In a repo without git history (a freshly imported target before its first commit)
    # version_stamp() falls back to the literal "no-git" - assert the exact fallback there.
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT,
                          capture_output=True, text=True)
    commit_re = re.escape(head.stdout.strip()) if head.returncode == 0 else "no-git"
    assert re.fullmatch(
        rf"[0-9][\w.\-]* \(commit {commit_re}, \d{{4}}-\d{{2}}-\d{{2}}\)", stamp), stamp


def test_latest_changelog_date_takes_newest_first_entry():
    ep = load_ep()
    text = ("version: 1.1.0\nchangelog:\n"
            "  - version: 1.1.0\n    date: 2026-07-07\n    notes: newer\n"
            "  - version: 1.0.0\n    date: 2026-06-01\n    notes: older\n")
    assert ep.latest_changelog_date(text) == "2026-07-07"
    assert ep.latest_changelog_date("version: 1.0.0\n") is None


def test_import_start_carries_version_and_overview_pointer(tmp_path):
    ep = load_ep()
    out = tmp_path / "AI-Pipeline-Playable.zip"
    out.write_bytes(b"stub")
    text = ep.write_import_start(out, aes=False).read_text(encoding="utf-8")
    assert "Pipeline version:" in text
    assert "PipelineOverview.md" in text


def test_package_outer_wraps_exactly_two_entries(tmp_path):
    ep = load_ep()
    out = tmp_path / "AI-Pipeline-Playable.zip"
    out.write_bytes(b"stub-payload")
    start = ep.write_import_start(out, aes=False)
    pkg = ep.package_outer(out, start)
    assert pkg.name == "AI-Pipeline-Playable-Package.zip"
    with zipfile.ZipFile(pkg) as z:
        assert sorted(z.namelist()) == ["AI-Pipeline-Playable.zip", "IMPORT-START.md"]
        assert z.read("AI-Pipeline-Playable.zip") == b"stub-payload"
