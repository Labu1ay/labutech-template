"""import-check.py - read-only pipeline-import probe (no AI, changes nothing).

Two modes, mirroring the two halves of a pipeline import:

  Staging mode (run from the UNPACKED ARCHIVE root, before anything is moved):
      python Tools/import-check.py --target <path-to-unity-project>
    Checks the staged archive is complete and leak-free, the target is a Unity
    project, inventories path collisions, and classifies the import case
    (new-project / existing-project / existing-project+agent-configs /
    existing-pipeline). For existing-pipeline (the target already runs a
    pipeline deployment) it also compares pipeline versions and inventories
    machinery left over from previous pipeline versions.

  Verify mode (run from the TARGET project root, after the move):
      python Tools/import-check.py --verify
    Checks the pipeline landed, no source history leaked, and
    secrets/hooks/gitignore are in a sane state.

Companion of Assets/!AI/Docs/Deployment/ImportNewProject.md and
ImportExistingProject.md (the docs own the why); driven interactively by the
/pipeline-import skill.

Statuses (same scheme as bootstrap-check.py):
  [OK]   check passed
  [MISS] blocking problem -> Status: BLOCKED, exit 1
  [WARN] needs a decision/step, but the skill can resolve it
  [INFO] informational only
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # staging root OR target root

# Portable-layer entries that must exist both in the staged archive and, after
# the move, in the target. Mirror of export-pipeline.py INCLUDE (spot checks,
# not the full list - one representative per subtree). This pipeline is
# playable-only: the deployed playable skills and their PlayableForge~ source
# ARE the skill set.
REQUIRED_ENTRIES = [
    ".claude/skills",
    ".claude/skills/work-cycle/SKILL.md",       # deployed from PlayableForge~
    ".claude/skills/scope-planning/SKILL.md",
    ".claude/skills/game-feature/SKILL.md",
    ".claude/skills/resource-scout/SKILL.md",
    ".claude/settings.json",
    ".claude/FableMixture.md",
    "CLAUDE.md",
    "Tools/lint-fix.py",
    "Tools/path-verify.py",
    "Tools/git-hooks/pre-commit",
    "requirements.txt",
    ".mcp.json.example",
    "Assets/.editorconfig",
    "Assets/!AI/CodeConvention/GameConventions.md",
    "Assets/!AI/CodeConvention/Linter/Playable.ruleset",
    "Assets/!AI/Playable/Templates/Baseline.md",
    "Assets/!AI/PlayableForge~/Linker.yaml",
    "Assets/!AI/Docs/Deployment/README.md",
    "Assets/!AI/Docs/PipelineOverview.md",
    "Assets/!AI/Settings/PipelineVersion.yaml",
    "Assets/!AI/Settings/PipelineSettings.yaml",
    "Assets/!AI/Specs",
    "Assets/!AI/Scripts",
]

# Source-project history that must NEVER travel (export-pipeline.py excludes it
# by construction; presence here means a hand-rolled or broken archive).
HISTORY_LEAKS = [
    "Assets/!AI/AgentOps",
    "Assets/!AI/Docs/Git.md",
    ".claude/settings.local.json",
]

# Agent-config files in the TARGET that flip the case to sub-case B
# (ImportExistingProject.md section 2).
FOREIGN_AGENT_CONFIGS = [
    "CLAUDE.md",
    ".claude",
    ".cursorrules",
    ".cursor/rules",
    "AGENTS.md",
    ".github/copilot-instructions.md",
]

# Machinery shipped by PREVIOUS pipeline versions (the pre-playable full
# pipeline, <= 1.x) that the current playable-only pipeline no longer carries.
# Found in an existing-pipeline target -> must be removed during the upgrade
# (ImportExistingProject.md section 5); left in place it actively misleads the
# agent (a loaded doc/skill referencing it will be followed).
# Paths are concatenated so path-verify does not read them as live references.
_AI = "Assets/!AI" + "/"
_SK = ".claude/skills" + "/"
PREVIOUS_PIPELINE_MACHINERY = [
    _AI + "PromptForge~",
    _SK + "test-gate", _SK + "test-reinforce",
    _SK + "memory-scout", _SK + "memory-digestion-stage", _SK + "memory-consolidation",
    _SK + "audit", _SK + "meta-roi-audit", _SK + "integrate", _SK + "budget-verify",
    _SK + "snapshot-update", _SK + "snapshot-verify",
    ".claude/agents" + "/memory-scout.md",
    _AI + "CodeConvention/Common.md", _AI + "CodeConvention/Architecture.md",
    _AI + "CodeConvention/UnityRules.md", _AI + "CodeConvention/ZenjectRules.md",
    _AI + "CodeConvention/Testing.md", _AI + "CodeConvention/Exceptions.md",
    _AI + "CodeConvention/Bootstrap", _AI + "CodeConvention/Patterns",
    _AI + "Settings/Budgets.yaml", _AI + "Settings/TestingPolicy.yaml",
    _AI + "Docs/Pipeline.md",
]

# Project STATE accumulated by the removed verticals in a previous-version
# target. Never deleted silently: the owner decides (recommended: commit first,
# then delete - git history keeps it; ImportExistingProject.md section 5.3).
PREVIOUS_PIPELINE_STATE = [
    _AI + "Memory",
    _AI + "Settings/SubsystemTags.yaml",
    _AI + "AgentOps/TestBacklog.md",
    _AI + "AgentOps/MetaLedger.md",
    _AI + "Roadmap",
]


def is_unity_project(path):
    return (path / "ProjectSettings" / "ProjectVersion.txt").exists()


def unity_version(path):
    f = path / "ProjectSettings" / "ProjectVersion.txt"
    if not f.exists():
        return None
    m = re.search(r"m_EditorVersion:\s*(\S+)", f.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def pipeline_version(root):
    """-> version string from Settings/PipelineVersion.yaml, or None."""
    f = root / "Assets" / "!AI" / "Settings" / "PipelineVersion.yaml"
    if not f.exists():
        return None
    m = re.search(r"^version:\s*[\"']?([0-9][\w.\-]*)", f.read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else None


def target_lifecycle(target):
    """-> (state, detail) for the target's playable lifecycle.

    state: "none" (nothing built yet) | "mid-flight" (a playable in production:
    its knowledge and task list need the ImportExistingProject.md Sec.6 pass
    before anything is retired) | "finished" (a closed lifecycle - the target is
    a DONOR, Sec.6 does not apply). Read-only, tolerant of a missing/partial
    AgentOps: markers are the state file's stage, Session_* folders and open
    backlog tasks, the same three /playable-start's live-work guard probes."""
    ops = target / "Assets" / "!AI" / "AgentOps"
    stage = stamped = ""
    state_file = ops / "Shared" / "PlayableState.yaml"
    if state_file.exists():
        text = state_file.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"^\s*stage:\s*([\w-]+)", text, re.M)
        stage = m.group(1) if m else ""
        m = re.search(r"^\s*finished:\s*[\"']?(\d{4}-\d{2}-\d{2})", text, re.M)
        stamped = m.group(1) if m else ""
    sessions = len([p for p in ops.glob("Session_*") if p.is_dir()]) if ops.is_dir() else 0
    backlog = ops / "Backlog.md"
    open_tasks = len(re.findall(r"^\s*status:\s*(?:todo|in_progress|draft)\b",
                                backlog.read_text(encoding="utf-8", errors="ignore"),
                                re.M)) if backlog.exists() else 0
    if not (stage or sessions or open_tasks):
        return "none", ("no playable lifecycle in the target - if the project is "
                        "nonetheless mid-production in its own tracker/docs, section 6 "
                        "still applies: ask the operator")
    if stage == "finished" or stamped:
        return "finished", f"closed lifecycle{f' ({stamped})' if stamped else ''}"
    return "mid-flight", (f"stage: {stage or 'unknown'}, {sessions} session folder(s), "
                          f"{open_tasks} open backlog task(s)")


def mcp_key_leaked(mcp_path):
    """True if .mcp.json holds a real-looking (non-placeholder) GEMINI_API_KEY."""
    if not mcp_path.exists():
        return False
    try:
        data = json.loads(mcp_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    for srv in data.get("mcpServers", {}).values():
        val = srv.get("env", {}).get("GEMINI_API_KEY", "")
        if val and not val.startswith("${"):
            return True
    return False


def cs_files_outside_plugins(assets_dir):
    if not assets_dir.is_dir():
        return 0
    return sum(1 for f in assets_dir.rglob("*.cs") if "Plugins" not in f.parts)


def pipeline_present(target):
    """True when the target already runs a pipeline deployment (any version)."""
    if (target / "Assets" / "!AI" / "Settings" / "PipelineVersion.yaml").exists():
        return True
    return (target / "Assets" / "!AI").is_dir() and (target / ".claude" / "skills").is_dir()


def semver_tuple(v):
    """'2.0.0' -> (2, 0, 0); None/unparseable -> None."""
    if not v:
        return None
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)", v)
    return tuple(int(x) for x in m.groups()) if m else None


def detect_case(target):
    # The pipeline's own CLAUDE.md/.claude would read as "foreign agent configs" -
    # an already-deployed pipeline is its own case, checked first.
    if pipeline_present(target):
        return "existing-pipeline", []
    foreign = [p for p in FOREIGN_AGENT_CONFIGS if (target / p).exists()]
    has_code = cs_files_outside_plugins(target / "Assets") > 0
    if foreign:
        return "existing-project+agent-configs", foreign
    if has_code:
        return "existing-project", []
    return "new-project", []


def manifest_deps(target):
    f = target / "Packages" / "manifest.json"
    if not f.exists():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("dependencies", {})
    except (OSError, json.JSONDecodeError):
        return {}


def collisions(staging, target):
    """-> {top_level_entry: file_count} of staged files that already exist in target."""
    hits = {}
    for f in staging.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(staging)
        if (target / rel).exists():
            hits[rel.parts[0]] = hits.get(rel.parts[0], 0) + 1
    return hits


def check_staging(target, add):
    # --- staged archive integrity -------------------------------------------
    for entry in REQUIRED_ENTRIES:
        add("OK" if (ROOT / entry).exists() else "MISS", f"staged:{entry}",
            "" if (ROOT / entry).exists() else "missing from the unpacked archive")

    # --- history / secret leaks in the staged tree ---------------------------
    for leak in HISTORY_LEAKS:
        if (ROOT / leak).exists():
            add("MISS", f"leak:{leak}",
                "source-project history in the archive - delete before moving")
    if mcp_key_leaked(ROOT / ".mcp.json"):
        add("MISS", "leak:mcp-key",
            ".mcp.json holds a real GEMINI_API_KEY - sanitize before moving")

    # --- target sanity --------------------------------------------------------
    if not target.exists():
        add("MISS", "target", f"{target} does not exist")
        return
    tr, sr = target.resolve(), ROOT.resolve()
    if tr == sr or sr in tr.parents or tr in sr.parents:
        add("MISS", "target", "target and staging overlap - unpack elsewhere")
        return
    if is_unity_project(target):
        add("OK", "target-unity", f"Unity {unity_version(target)}")
        ver = unity_version(target) or ""
        if not ver.startswith("2021.3"):
            add("WARN", "unity-adaptation",
                f"target Unity {ver} != 2021.3 - analyzer DLLs / rulesets need "
                "the Export.md section 5 adaptation")
    else:
        add("MISS", "target-unity",
            "no ProjectSettings/ProjectVersion.txt - target is not a Unity project root")
        return

    # --- case + must-haves ----------------------------------------------------
    case, foreign = detect_case(target)
    add("INFO", "case", case)
    for p in foreign:
        add("WARN", f"agent-config:{p}",
            "pre-existing agent config - staged unpack + merge, "
            "ImportExistingProject.md section 2")
    if case != "new-project":
        # (no DI check: playable bases have no DI container by assumption)
        deps = manifest_deps(target)
        has_mcp = any("unity-mcp" in k for k in deps)
        add("OK" if has_mcp else "WARN", "unity-mcp-package",
            "" if has_mcp else
            "com.coplaydev.unity-mcp not in the target manifest - add it")
        # Orthogonal to `case`: a target mid-production needs the Sec.6 pass on
        # top of its case's section; a finished one is a donor and needs none.
        state, detail = target_lifecycle(target)
        if state == "mid-flight":
            add("WARN", "target-lifecycle", f"{detail} - harvest the knowledge and "
                "convert the task list BEFORE retiring anything "
                "(ImportExistingProject.md section 6)")
        elif state == "finished":
            add("INFO", "target-lifecycle", f"{detail} - the target is a DONOR: section 6 "
                "does not apply, /playable-start forks and resets (section 6.3)")
        else:
            add("INFO", "target-lifecycle", detail)

    # --- existing-pipeline: versions + previous-version leftovers -------------
    if case == "existing-pipeline":
        staged_v, target_v = pipeline_version(ROOT), pipeline_version(target)
        add("INFO", "pipeline-versions",
            f"staged {staged_v or 'unreadable'} -> target {target_v or 'unreadable'}")
        sv, tv = semver_tuple(staged_v), semver_tuple(target_v)
        if sv and tv:
            if sv < tv:
                add("WARN", "pipeline-downgrade",
                    f"staged {staged_v} is OLDER than the target's {target_v} - "
                    "an upgrade in reverse; proceed only on an explicit, stated decision")
            elif sv == tv:
                add("INFO", "pipeline-same-version",
                    "same version - a re-import/repair, not an upgrade")
        for p in PREVIOUS_PIPELINE_MACHINERY:
            if (target / p).exists():
                add("WARN", f"obsolete:{p}",
                    "machinery from a previous pipeline version - remove during the "
                    "upgrade (ImportExistingProject.md section 5)")
        for p in PREVIOUS_PIPELINE_STATE:
            if (target / p).exists():
                add("INFO", f"previous-state:{p}",
                    "state of a removed vertical - harvest it first when the target is "
                    "mid-flight (section 6.1), then owner decides; recommended: commit, "
                    "then delete (git history keeps it; ImportExistingProject.md 5.2)")

    # --- collisions -----------------------------------------------------------
    hits = collisions(ROOT, target)
    if hits:
        if case == "existing-pipeline":
            for top, n in sorted(hits.items()):
                add("INFO", f"collision:{top}",
                    f"{n} staged file(s) already exist in the target - expected: the "
                    "upgrade replaces pipeline files (ImportExistingProject.md section 5)")
        else:
            for top, n in sorted(hits.items()):
                add("WARN", f"collision:{top}",
                    f"{n} staged file(s) already exist in the target - resolve "
                    "before moving (merge rules: ImportExistingProject.md section 2.2)")
    else:
        add("OK", "collisions", "no staged path exists in the target")

    # --- target git state -------------------------------------------------------
    if (target / ".git").exists():
        add("INFO", "target-git", "target has its own git repo - MERGE .gitignore "
                                  "additions, chain any existing hooks")
    else:
        add("INFO", "target-git", "no git repo in target - wire hooks after `git init`")


def check_verify(add):
    if not is_unity_project(ROOT):
        add("MISS", "target-unity", "run --verify from the target Unity project root")
        return

    for entry in REQUIRED_ENTRIES:
        add("OK" if (ROOT / entry).exists() else "MISS", f"landed:{entry}",
            "" if (ROOT / entry).exists() else "pipeline file did not land")

    ver = pipeline_version(ROOT)
    add("INFO", "pipeline-version", ver or "unreadable - check Settings/PipelineVersion.yaml")

    # --- previous-version machinery must be gone after an upgrade ----------------
    for p in PREVIOUS_PIPELINE_MACHINERY:
        if (ROOT / p).exists():
            add("WARN", f"obsolete:{p}",
                "machinery from a previous pipeline version still present - the "
                "upgrade is incomplete (ImportExistingProject.md section 5)")

    # --- no source history -------------------------------------------------------
    sessions = list((ROOT / "Assets" / "!AI" / "AgentOps").glob("Session_*")) \
        if (ROOT / "Assets" / "!AI" / "AgentOps").is_dir() else []
    if sessions:
        add("MISS", "leak:sessions",
            f"{len(sessions)} Session_* folder(s) from the source project - delete them")
    if (ROOT / "Assets" / "!AI" / "Docs" / "Git.md").exists():
        add("WARN", "leak:Git.md",
            "source project's Git.md traveled - re-derive it for this repo")

    snapshot = ROOT / "Assets" / "!AI" / "AgentOps" / "Shared" / "ProjectSnapshot.yaml"
    add("OK" if snapshot.exists() else "WARN", "snapshot",
        "present" if snapshot.exists() else "missing - run /snapshot-init")

    # --- secrets & wiring ---------------------------------------------------------
    mcp = ROOT / ".mcp.json"
    if not mcp.exists():
        add("WARN", "mcp-json", "missing - copy .mcp.json.example and fill keys")
    elif mcp_key_leaked(mcp):
        add("INFO", "mcp-json", "live key present - fine locally, MUST be git-ignored")
    else:
        add("INFO", "mcp-json", "placeholder key - /gen-image inert until filled")

    gitignore = ROOT / ".gitignore"
    if (ROOT / ".git").exists():
        if gitignore.exists() and ".mcp.json" in gitignore.read_text(encoding="utf-8"):
            add("OK", "gitignore", ".mcp.json ignored")
        else:
            add("MISS", "gitignore",
                ".mcp.json not git-ignored - secret would be committed "
                "(ImportNewProject.md section 4)")
    else:
        add("INFO", "gitignore", "no git repo yet - add pipeline ignores on `git init`")


def main():
    ap = argparse.ArgumentParser(description="pipeline-import read-only probe")
    ap.add_argument("--target", help="target Unity project root (staging mode)")
    ap.add_argument("--verify", action="store_true",
                    help="post-import verification (run from the target root)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()

    if bool(args.target) == args.verify:
        ap.error("exactly one of --target <path> or --verify is required")

    results = []

    def add(status, name, detail=""):
        results.append({"status": status, "name": name, "detail": detail})

    if args.verify:
        check_verify(add)
    else:
        check_staging(Path(args.target), add)

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            line = f"[{r['status']}] {r['name']}"
            if r["detail"]:
                line += f" - {r['detail']}"
            print(line)
    misses = [r for r in results if r["status"] == "MISS"]
    if not args.json:
        print(f"\nStatus: {'BLOCKED' if misses else 'OK'}"
              f" ({sum(1 for r in results if r['status'] == 'OK')} ok,"
              f" {len(misses)} blocking,"
              f" {sum(1 for r in results if r['status'] == 'WARN')} warnings)")
    return 1 if misses else 0


if __name__ == "__main__":
    sys.exit(main())
