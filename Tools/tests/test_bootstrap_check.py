"""Tests for Tools/bootstrap-check.py (machine-bootstrap probe).

Locks the pure helpers: requirements pin parsing, Unity version extraction, and production-asmdef
csproj discovery (must skip Assets/Plugins, as lint-fix does). The module name has a hyphen, so it
is loaded by path rather than imported by name. Environment probes (PATH tools, Rosetta) are
deliberately untested - they depend on the host.
"""
import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def load_bc():
    p = REPO_ROOT / "Tools" / "bootstrap-check.py"
    spec = importlib.util.spec_from_file_location("bootstrap_check_mod", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_parse_requirements_pins_and_ignores_comments(tmp_path):
    bc = load_bc()
    req = tmp_path / "requirements.txt"
    req.write_text(
        "# comment line\n"
        "pyyaml==6.0.3   # trailing comment\n"
        "pytest==9.1.1\n"
        "not-a-pin>=1.0\n"
        "\n",
        encoding="utf-8",
    )
    pins = bc.parse_requirements(req)
    assert pins == {"pyyaml": "6.0.3", "pytest": "9.1.1"}


def test_parse_requirements_missing_file(tmp_path):
    bc = load_bc()
    assert bc.parse_requirements(tmp_path / "nope.txt") == {}


def test_expected_unity_version(tmp_path):
    bc = load_bc()
    ps = tmp_path / "ProjectSettings"
    ps.mkdir()
    (ps / "ProjectVersion.txt").write_text(
        "m_EditorVersion: 2021.3.45f2\nm_EditorVersionWithRevision: 2021.3.45f2 (0da89fac8e79)\n",
        encoding="utf-8",
    )
    assert bc.expected_unity_version(tmp_path) == "2021.3.45f2"
    assert bc.expected_unity_version(tmp_path / "elsewhere") is None


def test_production_assemblies_skips_plugins(tmp_path):
    bc = load_bc()
    prod = tmp_path / "Assets" / "Scripts"
    prod.mkdir(parents=True)
    (prod / "Game.asmdef").write_text('{"name": "Game"}', encoding="utf-8")
    third = tmp_path / "Assets" / "Plugins" / "Vendor"
    third.mkdir(parents=True)
    (third / "Vendor.asmdef").write_text('{"name": "Vendor"}', encoding="utf-8")
    broken = tmp_path / "Assets" / "Broken"
    broken.mkdir()
    (broken / "Broken.asmdef").write_text("not json", encoding="utf-8")
    assert bc.production_assemblies(tmp_path) == ["Game"]
