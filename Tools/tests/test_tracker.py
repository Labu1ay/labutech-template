"""Tests for Tools/tracker.py (I-5, MI-025 discipline).

Drives the verb functions directly against a temp board and exercises the atomic-claim invariant
(TrackerAdapter.md §3) under real thread contention, plus the CLI exit-code contract.
"""
import json
import threading

import pytest

import tracker


# --- helpers --------------------------------------------------------------

def seed(board, tasks):
    board.write_text(json.dumps({"tasks": tasks, "next_id": 100}), encoding="utf-8")


def task(tid, status="todo", assignee="", depends=None, title=None, body=""):
    return {"id": tid, "title": title or f"task {tid}", "status": status, "assignee": assignee,
            "depends": depends or [], "found": "", "body": body, "comments": []}


def board(tmp_path):
    return tmp_path / "board.json"


# --- backend selection (rehomed from the deleted WorkMode.yaml) -----------

def test_backend_defaults_to_fake(monkeypatch):
    monkeypatch.delenv("TRACKER_BACKEND", raising=False)
    assert tracker.backend() == "fake"


def test_backend_env_fake_ok(monkeypatch):
    monkeypatch.setenv("TRACKER_BACKEND", "fake")
    assert tracker.backend() == "fake"


def test_backend_github_not_implemented(monkeypatch):
    monkeypatch.setenv("TRACKER_BACKEND", "github")
    with pytest.raises(SystemExit):
        tracker.backend()


# --- file -----------------------------------------------------------------

def test_file_creates_todo_and_returns_id(tmp_path):
    b = board(tmp_path)
    tid = tracker.file_task(b, "new thing", body="ctx", found="branch-x")
    assert tid == "T001"
    t = json.loads(b.read_text(encoding="utf-8"))["tasks"][0]
    assert t["status"] == "todo" and t["title"] == "new thing" and t["found"] == "branch-x"


# --- list-ready -----------------------------------------------------------

def test_list_ready_is_todo_or_unblocked(tmp_path):
    b = board(tmp_path)
    seed(b, [
        task("T001", "todo"),
        task("T002", "in_progress", assignee="a"),
        task("T003", "blocked", depends=["T002"]),   # blocker still in_progress -> not ready
        task("T004", "done"),
        task("T005", "blocked", depends=["T004"]),   # blocker done -> ready
    ])
    assert {t["id"] for t in tracker.list_ready(b)} == {"T001", "T005"}


# --- claim ----------------------------------------------------------------

def test_claim_then_taken_then_idempotent(tmp_path):
    b = board(tmp_path)
    seed(b, [task("T001", "todo")])
    assert tracker.claim(b, ["T001"], "alice") == {"T001": "claimed"}
    assert tracker.claim(b, ["T001"], "bob") == {"T001": "taken"}
    assert tracker.claim(b, ["T001"], "alice") == {"T001": "claimed"}  # holder re-claim is a no-op


def test_claim_missing_id(tmp_path):
    b = board(tmp_path)
    seed(b, [])
    assert tracker.claim(b, ["T999"], "a") == {"T999": "missing"}


def test_claim_blocked_unready_is_taken(tmp_path):
    b = board(tmp_path)
    seed(b, [task("T001", "blocked", depends=["T002"]), task("T002", "todo")])
    assert tracker.claim(b, ["T001"], "a") == {"T001": "taken"}


def test_claim_contention_exactly_one_wins(tmp_path):
    b = board(tmp_path)
    seed(b, [task("T001", "todo")])
    results = {}

    def worker(name):
        results[name] = tracker.claim(b, ["T001"], name)["T001"]

    threads = [threading.Thread(target=worker, args=(f"w{i}",)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sum(1 for r in results.values() if r == "claimed") == 1   # the atomic-claim invariant
    assert all(r in ("claimed", "taken") for r in results.values())


# --- close ----------------------------------------------------------------

def test_close_marks_done_and_is_idempotent(tmp_path):
    b = board(tmp_path)
    seed(b, [task("T001", "in_progress", assignee="a")])
    assert tracker.close(b, ["T001"]) == {"T001": "closed"}
    assert json.loads(b.read_text(encoding="utf-8"))["tasks"][0]["status"] == "done"
    assert tracker.close(b, ["T001"]) == {"T001": "closed"}


# --- search / comment -----------------------------------------------------

def test_search_matches_open_excludes_done(tmp_path):
    b = board(tmp_path)
    seed(b, [
        task("T001", "todo", title="fix powerup spawn"),
        task("T002", "done", title="powerup audit"),    # done -> excluded
        task("T003", "todo", title="unrelated"),
    ])
    assert {t["id"] for t in tracker.search(b, "powerup")} == {"T001"}


def test_comment_appends_and_missing(tmp_path):
    b = board(tmp_path)
    seed(b, [task("T001", "todo")])
    assert tracker.comment(b, "T001", "seen again - branch x") == "commented"
    assert json.loads(b.read_text(encoding="utf-8"))["tasks"][0]["comments"] == ["seen again - branch x"]
    assert tracker.comment(b, "T999", "x") == "missing"


# --- CLI exit-code contract ----------------------------------------------

def test_cli_claim_lost_race_exits_1(tmp_path, monkeypatch):
    b = board(tmp_path)
    seed(b, [task("T001", "in_progress", assignee="a")])
    monkeypatch.setenv("TRACKER_BOARD", str(b))
    assert tracker.main(["claim", "T001", "--as", "b"]) == 1   # taken -> non-zero
    assert tracker.main(["claim", "T001", "--as", "a"]) == 0   # holder re-claim -> zero


def test_cli_list_ready_json(tmp_path, monkeypatch, capsys):
    b = board(tmp_path)
    seed(b, [task("T001", "todo")])
    monkeypatch.setenv("TRACKER_BOARD", str(b))
    assert tracker.main(["list-ready", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out[0]["id"] == "T001"
