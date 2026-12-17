"""
move-ai-path.py - "rename refactoring" for pipeline files.
Cross-platform port of the former move-ai-path.ps1.

Moves a file or directory and rewrites every reference to its old path across pipeline
files (CLAUDE.md, .claude/, Assets/!AI/). Moves the Unity .meta along.

Intended for paths OUTSIDE Assets/ (e.g. .claude/skills/...). For paths under Assets/
prefer moving in Unity/Rider - AiPathMoveWatcher.cs fixes references automatically and
Unity keeps GUIDs intact.

  python Tools/move-ai-path.py --from "old/path" --to "new/path"
"""

import argparse
import re
import shutil
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="move a pipeline path and rewrite references")
    ap.add_argument("--from", dest="from_path", required=True)
    ap.add_argument("--to", dest="to_path", required=True)
    ap.add_argument("--project-root", default=None)
    args = ap.parse_args()

    root = Path(args.project_root).resolve() if args.project_root else Path(__file__).resolve().parent.parent
    from_rel = args.from_path.replace("\\", "/").rstrip("/")
    to_rel = args.to_path.replace("\\", "/").rstrip("/")
    from_full = root / from_rel
    to_full = root / to_rel

    if not from_full.exists():
        print(f"ERROR: source not found: {from_full}", file=sys.stderr)
        return 1
    if to_full.exists():
        print(f"ERROR: destination already exists: {to_full}", file=sys.stderr)
        return 1
    if from_rel.startswith("Assets/"):
        print("WARNING: moving under Assets/ outside Unity: GUIDs survive only because the "
              ".meta moves along, but prefer Unity/Rider for asset moves.", file=sys.stderr)

    to_full.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(from_full), str(to_full))
    from_meta = Path(str(from_full) + ".meta")
    if from_meta.exists():
        shutil.move(str(from_meta), str(to_full) + ".meta")

    # Collect the files whose references must be rewritten.
    scan = []
    claude_md = root / "CLAUDE.md"
    if claude_md.is_file():
        scan.append(claude_md)
    for d in (".claude", "Assets/!AI"):
        base = root / d
        if base.is_dir():
            scan += [p for p in base.rglob("*") if p.suffix in (".md", ".yaml") and p.is_file()]

    # (?!\w) keeps the old path from matching inside a longer sibling name. The replacement
    # is supplied as a function so the new path is inserted LITERALLY - Python re.sub treats
    # backslashes / \g<n> in a replacement string specially (the .NET '$$' escaping does not
    # apply here), and a function value sidesteps all of it.
    pattern = re.compile(re.escape(from_rel) + r"(?!\w)")
    changed_files = 0
    total = 0
    for f in scan:
        text = f.read_text(encoding="utf-8", errors="replace")
        new_text, count = pattern.subn(lambda _m: to_rel, text)
        if count == 0:
            continue
        f.write_text(new_text, encoding="utf-8")
        changed_files += 1
        total += count
        print(f"  {f.relative_to(root).as_posix()}: {count} reference(s) updated")

    print(f"Moved '{from_rel}' -> '{to_rel}'; {total} reference(s) updated in {changed_files} file(s).")
    print("Run python Tools/path-verify.py to confirm no references are broken.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
