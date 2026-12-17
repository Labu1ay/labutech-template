"""Tests for Tools/path-verify.py (MI-025).

Locks the trailing-`~` support (Unity-ignore dirs like PlayableForge~ must resolve, not be
truncated to a non-existent prefix) and the basic broken-reference detection. The module name
has a hyphen, so it is loaded by path rather than imported by name.
"""
import importlib.util
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def load_pv():
    p = REPO_ROOT / "Tools" / "path-verify.py"
    spec = importlib.util.spec_from_file_location("path_verify_mod", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_reference_pattern_captures_trailing_tilde():
    pv = load_pv()
    hits = pv.REFERENCE_PATTERN.findall(
        "see Assets/!AI/PlayableForge~/Linker.yaml for the config"
    )
    assert "Assets/!AI/PlayableForge~/Linker.yaml" in hits


def test_tilde_path_resolves_not_flagged(tmp_path, monkeypatch):
    pv = load_pv()
    cfg = tmp_path / "Assets" / "!AI" / "PlayableForge~"
    cfg.mkdir(parents=True)
    (cfg / "Linker.yaml").write_text("name: x\n", encoding="utf-8")
    claude = tmp_path / ".claude"
    claude.mkdir()
    (claude / "ref.md").write_text(
        "config at Assets/!AI/PlayableForge~/Linker.yaml\n", encoding="utf-8"
    )
    monkeypatch.setattr(sys, "argv", ["path-verify.py", "--project-root", str(tmp_path)])
    assert pv.main() == 0


def test_declared_optional_path_not_flagged_when_absent(tmp_path, monkeypatch):
    pv = load_pv()
    claude = tmp_path / ".claude"
    claude.mkdir()
    (claude / "ref.md").write_text(
        "optional config: Assets/!AI/Settings/LintScope.yaml\n", encoding="utf-8"
    )
    monkeypatch.setattr(sys, "argv", ["path-verify.py", "--project-root", str(tmp_path)])
    assert pv.main() == 0


def test_missing_reference_is_flagged(tmp_path, monkeypatch):
    pv = load_pv()
    claude = tmp_path / ".claude"
    claude.mkdir()
    # Build the broken ref by concatenation so this fake path is not a contiguous literal in
    # this test's own source — otherwise the repo's real path-verify would flag *this file*.
    missing_ref = "Assets/!AI/" + "Nope/does-not-exist.md"
    (claude / "bad.md").write_text(f"ref to {missing_ref} here\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["path-verify.py", "--project-root", str(tmp_path)])
    assert pv.main() == 1
