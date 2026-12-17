"""Discovery scope of lint-fix.py: asmdef-based, excluding Plugins/ and quarantined
Legacy* assemblies (Docs/Deployment/ImportExistingProject.md §5)."""
import importlib.util
import json
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "lint_fix", Path(__file__).resolve().parent.parent / "lint-fix.py")
lint_fix = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(lint_fix)


def _write_asmdef(assets_root: Path, rel: str, name: str) -> None:
    path = assets_root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"name": name}), encoding="utf-8")


def test_legacy_and_plugins_assemblies_are_skipped(tmp_path):
    assets = tmp_path / "Assets"
    _write_asmdef(assets, "Scripts/Core/Game.Core.asmdef", "Game.Core")
    _write_asmdef(assets, "Scripts/Legacy.asmdef", "Legacy")
    _write_asmdef(assets, "Scripts/Old/Editor/Legacy.Editor.asmdef", "Legacy.Editor")
    _write_asmdef(assets, "Plugins/Zenject/Zenject.asmdef", "Zenject")

    assert lint_fix.discover_assembly_names(assets) == ["Game.Core"]


def test_legacy_prefix_matches_name_not_path(tmp_path):
    assets = tmp_path / "Assets"
    # A production assembly that merely *lives* under a folder named Legacy-ish
    # is kept; exclusion is by assembly NAME prefix only.
    _write_asmdef(assets, "Scripts/LegacyTools/Game.Migration.asmdef", "Game.Migration")

    assert lint_fix.discover_assembly_names(assets) == ["Game.Migration"]


def test_lintscope_excludes_unrenamable_legacy_assemblies(tmp_path):
    assets = tmp_path / "Assets"
    _write_asmdef(assets, "Scripts/Core/Game.Core.asmdef", "Game.Core")
    _write_asmdef(assets, "Scripts/Combat/Game.Combat.asmdef", "Game.Combat")
    scope = tmp_path / "Assets" / "!AI" / "Settings" / "LintScope.yaml"
    scope.parent.mkdir(parents=True, exist_ok=True)
    scope.write_text("exclude_assemblies:\n  - Game.Combat\n", encoding="utf-8")

    excluded = lint_fix.load_excluded_assemblies(tmp_path)
    assert excluded == {"Game.Combat"}
    assert lint_fix.discover_assembly_names(assets, excluded) == ["Game.Core"]


def test_lintscope_absent_or_malformed_is_harmless(tmp_path):
    assert lint_fix.load_excluded_assemblies(tmp_path) == frozenset()

    scope = tmp_path / "Assets" / "!AI" / "Settings" / "LintScope.yaml"
    scope.parent.mkdir(parents=True, exist_ok=True)
    scope.write_text(":\t{not valid yaml", encoding="utf-8")
    assert lint_fix.load_excluded_assemblies(tmp_path) == frozenset()


def test_malformed_and_unnamed_asmdefs_are_ignored(tmp_path):
    assets = tmp_path / "Assets"
    (assets / "Broken").mkdir(parents=True)
    (assets / "Broken" / "Broken.asmdef").write_text("{not json", encoding="utf-8")
    _write_asmdef(assets, "NoName/NoName.asmdef", "")

    assert lint_fix.discover_assembly_names(assets) == []