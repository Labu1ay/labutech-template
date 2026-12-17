"""tracker.py — the FAKE file-backed task-tracker backend (I-5).

Implements the backend-agnostic verb surface defined in
`Assets/!AI/Specs/TrackerAdapter.md`: list-ready, claim, close, file, search, comment. The
`team` pipeline talks to these verbs (never a concrete API), so rehearsing the fake validates the
real prompt. A `github` sibling lands in Stage 2b behind the same verbs.

Board store: a single JSON file. Location resolves from `$TRACKER_BOARD`, else the gitignored
default below (the cross-worktree sharing mechanism — shared mount vs develop-hosted — is the
open §10 decision; this script is decoupled from it via the env override). All mutating verbs
take a portable O_EXCL file lock so the atomic-claim invariant (TrackerAdapter.md §3, closes
P0-3) holds across concurrent worktrees with no third-party dependency.

  python Tools/tracker.py <verb> [args] [--json]
Exit 0 on success; 1 on a contract failure (a claim race lost, or an unknown id).
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BOARD = REPO_ROOT / "Assets" / "!AI" / "DualMode" / ".tracker_board.json"

READY_TODO = "todo"
BLOCKED = "blocked"
IN_PROGRESS = "in_progress"
DONE = "done"


def board_path() -> Path:
    return Path(os.environ.get("TRACKER_BOARD", str(DEFAULT_BOARD)))


def backend() -> str:
    """Which tracker backend the adapter talks to (TrackerAdapter.md §1). Rehomed here from the old
    WorkMode.yaml flag: `fake` is the only backend today; a `github` sibling (Stage 2b) will select via
    `$TRACKER_BACKEND`. Default `fake`; anything else is not built yet."""
    b = os.environ.get("TRACKER_BACKEND", "fake")
    if b != "fake":
        raise SystemExit(f"tracker: backend '{b}' not implemented yet — only 'fake' exists (github is Stage 2b)")
    return b


# --- store + lock ---------------------------------------------------------

@contextlib.contextmanager
def _lock(board: Path, timeout: float = 5.0):
    """Portable advisory lock: atomic O_EXCL create of a sibling .lock, spin until free."""
    lockf = board.with_name(board.name + ".lock")
    lockf.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout
    while True:
        try:
            fd = os.open(str(lockf), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.monotonic() > deadline:
                raise TimeoutError(f"tracker: could not acquire lock {lockf}")
            time.sleep(0.01)
    try:
        yield
    finally:
        os.close(fd)
        with contextlib.suppress(FileNotFoundError):
            os.unlink(lockf)


def _read(board: Path) -> dict:
    if not board.exists():
        return {"tasks": [], "next_id": 1}
    return json.loads(board.read_text(encoding="utf-8"))


def _write(board: Path, data: dict) -> None:
    board.parent.mkdir(parents=True, exist_ok=True)
    board.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _by_id(data: dict) -> dict:
    return {t["id"]: t for t in data["tasks"]}


def _is_ready(task: dict, by_id: dict) -> bool:
    """Ready = todo, or blocked whose every `depends` blocker is now done (TrackerAdapter.md §2)."""
    if task["status"] == READY_TODO:
        return True
    if task["status"] == BLOCKED:
        return all(by_id.get(d, {}).get("status") == DONE for d in task.get("depends", []))
    return False


# --- verbs (pure of argv; board passed in so tests drive them directly) ---

def list_ready(board: Path) -> list:
    data = _read(board)
    by_id = _by_id(data)
    return [
        {"id": t["id"], "title": t["title"], "status": t["status"], "depends": t.get("depends", [])}
        for t in data["tasks"] if _is_ready(t, by_id)
    ]


def claim(board: Path, ids: list, assignee: str) -> dict:
    """Atomic check-and-set: each id resolves to claimed / taken / missing. Idempotent for the
    holder (re-claiming an id you already hold is a claimed no-op)."""
    out = {}
    with _lock(board):
        data = _read(board)
        by_id = _by_id(data)
        for i in ids:
            t = by_id.get(i)
            if t is None:
                out[i] = "missing"
            elif t["status"] == IN_PROGRESS and t.get("assignee") == assignee:
                out[i] = "claimed"
            elif _is_ready(t, by_id) and not t.get("assignee"):
                t["status"] = IN_PROGRESS
                t["assignee"] = assignee
                out[i] = "claimed"
            else:
                out[i] = "taken"
        _write(board, data)
    return out


def close(board: Path, ids: list) -> dict:
    out = {}
    with _lock(board):
        data = _read(board)
        by_id = _by_id(data)
        for i in ids:
            t = by_id.get(i)
            if t is None:
                out[i] = "missing"
            else:
                t["status"] = DONE
                out[i] = "closed"
        _write(board, data)
    return out


def file_task(board: Path, title: str, body: str = "", found: str = "", depends: list | None = None) -> str:
    with _lock(board):
        data = _read(board)
        tid = f"T{data['next_id']:03d}"
        data["next_id"] += 1
        data["tasks"].append({
            "id": tid, "title": title, "status": READY_TODO, "assignee": "",
            "depends": depends or [], "found": found, "body": body, "comments": [],
        })
        _write(board, data)
    return tid


def search(board: Path, query: str) -> list:
    """Read-only retrieval of OPEN (not done) tasks matching the query. Sameness is NOT decided
    here — that is the sub-agent's judgment at the External-Tasks flush (TrackerAdapter.md §5)."""
    data = _read(board)
    q = query.lower()
    return [
        {"id": t["id"], "title": t["title"], "status": t["status"]}
        for t in data["tasks"]
        if t["status"] != DONE and (q in t["title"].lower() or q in t.get("body", "").lower())
    ]


def comment(board: Path, tid: str, text: str) -> str:
    with _lock(board):
        data = _read(board)
        t = _by_id(data).get(tid)
        if t is None:
            return "missing"
        t.setdefault("comments", []).append(text)
        _write(board, data)
    return "commented"


# --- CLI ------------------------------------------------------------------

def _emit(obj, as_json: bool) -> None:
    if as_json:
        print(json.dumps(obj, ensure_ascii=False))
    else:
        print(obj)


def main(argv=None) -> int:
    # --json lives on each subparser (used as `<verb> ... --json`), not the top level, so the
    # subparser default never shadows a top-level flag.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    ap = argparse.ArgumentParser(description="fake task-tracker backend (TrackerAdapter.md)")
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("list-ready", parents=[common])
    p_claim = sub.add_parser("claim", parents=[common]); p_claim.add_argument("ids", nargs="+"); p_claim.add_argument("--as", dest="assignee", default=os.environ.get("TRACKER_WORKER", "worker"))
    p_close = sub.add_parser("close", parents=[common]); p_close.add_argument("ids", nargs="+")
    p_file = sub.add_parser("file", parents=[common]); p_file.add_argument("title"); p_file.add_argument("--body", default=""); p_file.add_argument("--found", default=""); p_file.add_argument("--depends", default="")
    p_search = sub.add_parser("search", parents=[common]); p_search.add_argument("query")
    p_comment = sub.add_parser("comment", parents=[common]); p_comment.add_argument("id"); p_comment.add_argument("text")
    args = ap.parse_args(argv)

    backend()  # validate the selected backend (fake-only today)
    board = board_path()
    if args.verb == "list-ready":
        _emit(list_ready(board), args.json)
        return 0
    if args.verb == "claim":
        res = claim(board, args.ids, args.assignee)
        _emit(res, args.json)
        return 0 if all(v == "claimed" for v in res.values()) else 1
    if args.verb == "close":
        res = close(board, args.ids)
        _emit(res, args.json)
        return 0 if all(v == "closed" for v in res.values()) else 1
    if args.verb == "file":
        deps = [d.strip() for d in args.depends.split(",") if d.strip()]
        _emit(file_task(board, args.title, args.body, args.found, deps), args.json)
        return 0
    if args.verb == "search":
        _emit(search(board, args.query), args.json)
        return 0
    if args.verb == "comment":
        res = comment(board, args.id, args.text)
        _emit(res, args.json)
        return 0 if res == "commented" else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
