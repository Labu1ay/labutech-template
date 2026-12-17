"""Put Tools/ (and the pipeline skill-script dirs) on sys.path so tests can `import tracker`,
`import lint_fix`, etc. Also expose the repo root."""
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = TOOLS_DIR.parent

# Pipeline scripts that live next to their skills (not in Tools/) but are part of the
# shared-state tooling MI-025 covers. Importable by bare name once their dirs are on the path.
SKILL_SCRIPT_DIRS = [
    REPO_ROOT / ".claude" / "skills" / "memory-digestion-stage" / "scripts",  # index_selfheal
    REPO_ROOT / ".claude" / "skills" / "budget-verify" / "scripts",           # budget_verify
    REPO_ROOT / ".claude" / "skills" / "snapshot-verify" / "scripts",         # snapshot_verify
]

for _d in [TOOLS_DIR, *SKILL_SCRIPT_DIRS]:
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))
