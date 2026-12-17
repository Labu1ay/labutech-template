"""Tests for Tools/run-work-cycle.py (canon static-review item 1).

Locks the pure-function core of the unattended runner: tail-only marker parsing (a
session quoting an older log must not end the drain), the O_EXCL/heartbeat lock
contract, and the worktree classification the git guard blocks on. The module name has
a hyphen, so it is loaded by path rather than imported by name.
"""
import importlib.util
import os
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def load_runner():
    p = REPO_ROOT / "Tools" / "run-work-cycle.py"
    spec = importlib.util.spec_from_file_location("run_work_cycle_mod", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rwc = load_runner()


# --- marker parsing --------------------------------------------------------------------

def test_marker_last_in_tail_wins():
    log = ("WORK-CYCLE-STATUS: FAILED session=Session_010_Old\n"
           "WORK-CYCLE-STATUS: CONTINUE session=Session_011_New extra\n")
    status, detail = rwc.last_marker(log)
    assert status == "CONTINUE"
    assert "session=Session_011_New" in detail


def test_marker_outside_tail_ignored():
    # A session that quotes an older log early on, then crashes with no final marker,
    # must classify as abnormal - not inherit the quoted verdict.
    log = "WORK-CYCLE-STATUS: DONE session=-\n" + "filler line\n" * (
        rwc.MARKER_TAIL_LINES + 10)
    assert rwc.last_marker(log) == (None, None)


def test_marker_midline_quote_ignored():
    log = "note: last night ended with WORK-CYCLE-STATUS: DONE session=-\n"
    assert rwc.last_marker(log) == (None, None)


def test_no_marker():
    assert rwc.last_marker("plain output\n") == (None, None)


# --- lock contract ---------------------------------------------------------------------

def test_lock_acquired_and_owned(tmp_path):
    lock = tmp_path / "lock"
    rwc.acquire_lock(lock)
    text = lock.read_text(encoding="utf-8")
    assert "owner: run-work-cycle.py" in text
    assert "pid: %d" % os.getpid() in text


def test_fresh_lock_refused(tmp_path):
    lock = tmp_path / "lock"
    lock.write_text("owner: other-runner\n", encoding="utf-8")  # fresh mtime = alive
    with pytest.raises(SystemExit):
        rwc.acquire_lock(lock)


def test_stale_lock_replaced(tmp_path):
    lock = tmp_path / "lock"
    lock.write_text("owner: dead-runner\n", encoding="utf-8")
    dead = time.time() - rwc.LOCK_STALE_SEC - 60  # heartbeat overdue
    os.utime(lock, (dead, dead))
    rwc.acquire_lock(lock)
    assert "owner: run-work-cycle.py" in lock.read_text(encoding="utf-8")


def test_lock_just_inside_heartbeat_refused(tmp_path):
    lock = tmp_path / "lock"
    lock.write_text("owner: other-runner\n", encoding="utf-8")
    recent = time.time() - rwc.LOCK_STALE_SEC + 30
    os.utime(lock, (recent, recent))
    with pytest.raises(SystemExit):
        rwc.acquire_lock(lock)


# --- git guard: worktree classification ------------------------------------------------

def test_classify_worktree_clean():
    assert rwc.classify_worktree("") == []
    assert rwc.classify_worktree("\n  \n") == []


def test_classify_worktree_dirty():
    out = " M Assets/Scripts/Foo.cs\n?? Assets/Scripts/New.cs\n"
    assert rwc.classify_worktree(out) == [
        " M Assets/Scripts/Foo.cs",
        "?? Assets/Scripts/New.cs",
    ]
