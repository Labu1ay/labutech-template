#!/usr/bin/env python3
"""work-cycle headless runner — runs game sessions unattended via `claude -p`.

Launches `claude -p "/work-cycle --batch"` as a fresh process per session, so every
session starts with a clean context window. Continuity lives on disk (Session.md step
statuses, Backlog.md, ProjectSnapshot) — the skill maintains it itself. Precondition:
the Unity Editor is open with the MCP bridge running; the batch contract inside the
skill fail-fasts with BLOCKED otherwise.

The loop reads one thing from each session: the last
`WORK-CYCLE-STATUS: <STATUS> session=<Session_NNN_Slug|-> ...` line (anchored to a
line start).
  CONTINUE -> session closed green, todo tasks remain (relaunch if quota allows)
  DONE     -> nothing left to run, exit 0
  FAILED   -> gate failed terminally (bugfix task filed, nothing committed)
  BLOCKED  -> prerequisite missing / needs a human
  (none)   -> abnormal session (crash, API error, timeout)

Overnight runs (`--overnight`, i.e. `--sessions all --keep-going`) do not stop on the
recoverable half of that list: a FAILED session filed its bugfix task into the backlog,
so the next session can pick it up, and `BLOCKED unity-mcp-unreachable` usually means
Unity is mid-import or reloading its domain — worth waiting out. Both are retried under
caps (`--max-consecutive-failures`, `--max-retries`). The BLOCKED reasons that need a
human decision (for example `no-todo-tasks`) still stop
the run: nothing about them changes while you sleep.

Before every launch a git-state guard runs: a stale `.git/index.lock` is removed when no
live git process holds it, and a dirty worktree blocks the launch (`BLOCKED
dirty-worktree`). The retry contract says a FAILED session commits nothing, so any dirt
between sessions is evidence of a *killed* session — reconciling it is an operator
decision, never an automatic commit. `--allow-dirty` overrides the block.

Stopping a live run:
  python Tools/run-work-cycle.py --stop       finish the current session, then stop
  python Tools/run-work-cycle.py --stop-now   kill the current session and stop
  python Tools/run-work-cycle.py --status     is a runner alive, and where is it
Ctrl-C also stops, but hard — it kills the session mid-flight like --stop-now.

Exit codes: 0 requested sessions done / backlog drained / stopped on request · 1 startup
refusal (lock held / claude missing / nothing to stop) · 2 needs a human (BLOCKED, or
FAILED past its cap) · 3 abnormal session with no marker (see the log) · 4 --sessions all
hit --max-sessions with tasks remaining.

Output streams into .claude/work-cycle-runner/logs/ as it happens — tail the newest
file to watch; a heartbeat prints here every minute. Only the newest ~100 logs are
kept. On finish the runner prints a HANDOFF block: paste it into an interactive Claude
session to pick up the results with context.

Permissions: an unattended session cannot answer permission prompts. Default is
--dangerously-skip-permissions (trusted sandbox repo); pass --safe to rely on the
pre-approved allowlist in .claude/settings.json instead.

Usage:
  python Tools/run-work-cycle.py [options] [-- <extra claude args>]

Options:
  --overnight            unattended preset: --sessions all --keep-going
  --sessions N|all       how many sessions to run (default: 1); `all` drains until
                         DONE, capped by --max-sessions
  --max-sessions N       safety cap for --sessions all (default: 20)
  --keep-going           do not stop on a recoverable session outcome (FAILED, a
                         transient BLOCKED, or a crashed/hung session)
  --max-consecutive-failures N  give up after N FAILED sessions in a row (default: 3)
  --max-retries N        total non-productive retries allowed per run (default: 10)
  --session-timeout SEC  kill a hung session after SEC seconds (default: 3600)
  --safe                 do NOT pass --dangerously-skip-permissions
  --allow-dirty          launch even if the worktree is dirty (see the git guard above)
  --project DIR          repo to run in (default: current directory)
  --stop / --stop-now / --status   control an already-running runner (see above)
"""

import argparse
import datetime
import os
import re
import shutil
import subprocess
import signal
import sys
import time
from pathlib import Path

MARKER_RE = re.compile(
    r"^\s*WORK-CYCLE-STATUS:\s*(CONTINUE|DONE|FAILED|BLOCKED)\b\s*(.*)",
    re.MULTILINE,
)
SESSION_RE = re.compile(r"session=(\S+)")
HEARTBEAT_SEC = 60
KEEP_LOGS = 100
# Only the log's tail may carry the verdict: a session that quotes an older log higher
# up must not be able to end (or extend) the whole drain with someone else's marker.
MARKER_TAIL_LINES = 50
# The runner touches the lock at least every HEARTBEAT_SEC while alive (poll loop and
# waits both tick it), so a lock this old belongs to a dead runner — staleness is part
# of the lock's own contract, never derived from the new invocation's arguments.
LOCK_STALE_SEC = 300
# BLOCKED reasons a night run may wait out instead of ending on: Unity is mid-import,
# reloading its domain, or the bridge just restarted. Every other BLOCKED reason encodes
# a decision only the operator can make, so waiting would burn the night for nothing.
TRANSIENT_BLOCKED = ("unity-mcp-unreachable",)
RETRY_WAIT_SEC = 120
BETWEEN_SESSIONS_SEC = 2


def find_claude():
    exe = shutil.which("claude")
    if not exe:
        sys.exit("claude CLI not found on PATH")
    return exe


def last_marker(text, tail_lines=MARKER_TAIL_LINES):
    tail = "\n".join(text.splitlines()[-tail_lines:])
    found = None
    for match in MARKER_RE.finditer(tail):
        found = match
    return (found.group(1), found.group(2).strip()) if found else (None, None)


def acquire_lock(lock_path):
    """O_EXCL, so two simultaneous starts cannot both pass the exists() check."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    for last_try in (False, True):
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                age = int(time.time() - lock_path.stat().st_mtime)
            except OSError:
                continue  # owner vanished between open and stat - retry the O_EXCL
            if age < LOCK_STALE_SEC or last_try:
                sys.exit(
                    "%s is %d min old - another runner appears active. Stop it with "
                    "`python Tools/run-work-cycle.py --stop-now`, or delete the file if "
                    "you are sure it is dead." % (lock_path, age // 60)
                )
            print("[work-cycle] replacing stale lock (%d min old)" % (age // 60))
            try:
                lock_path.unlink()
            except OSError:
                pass
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(
                "owner: run-work-cycle.py\npid: %d\nstarted: %s\n"
                % (os.getpid(), datetime.datetime.now().isoformat(timespec="seconds"))
            )
        return


def prune_logs(logs_dir, keep=KEEP_LOGS):
    files = sorted(logs_dir.glob("run-*.log"))  # names embed the timestamp
    for old in files[:-keep]:
        try:
            old.unlink()
        except OSError:
            pass


def kill_tree(proc):
    """Kill the session process *and its children*, returning a short evidence string.

    `claude` on PATH is a .CMD shim, so Popen's handle is cmd.exe and a bare
    proc.kill() only kills the shim: the real claude process keeps running, keeps
    the inherited log handle, keeps driving the Unity bridge, and the next session
    fail-fasts BLOCKED on a stale owner it cannot see. taskkill /T walks the whole
    tree; on POSIX the process group does the same job.
    """
    note = ""
    if os.name == "nt":
        done = subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
        )
        # taskkill speaks the console OEM codepage (cp866 on a Russian Windows),
        # not UTF-8 — decoding it wrong turns the log evidence into mojibake.
        note = (done.stdout or b"").decode("oem", "replace").strip()
    else:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except (ProcessLookupError, PermissionError) as err:
            note = "killpg failed: %s" % err
    proc.kill()  # the direct child, in case the tree walk missed it
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        note = (note + "\nWARNING: root pid %d still alive after kill" % proc.pid).strip()
    return note


# --- git-state guard: a killed session must not poison the next one --------------------
#
# The retry contract says a FAILED session commits nothing, so any dirt found between
# sessions is evidence of a *killed* one (timeout, --stop-now, Ctrl-C landing mid-git).
# Reconciling that is an operator decision - the guard only blocks, never auto-commits.

def classify_worktree(porcelain_text):
    """`git status --porcelain` output -> list of dirty entries (empty = clean)."""
    return [line for line in porcelain_text.splitlines() if line.strip()]


def git_process_alive():
    if os.name == "nt":
        done = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq git.exe", "/NH"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
        )
        return b"git.exe" in (done.stdout or b"")
    done = subprocess.run(
        ["pgrep", "-x", "git"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
    )
    return done.returncode == 0


def git_state_guard(project, allow_dirty):
    """-> None when launching is safe, else a BLOCKED reason string."""
    index_lock = project / ".git" / "index.lock"
    if index_lock.exists():
        if git_process_alive():
            time.sleep(10)  # a live git op deserves a moment to finish
        if index_lock.exists():
            if git_process_alive():
                return "git-busy (%s held by a live git process)" % index_lock
            try:
                index_lock.unlink()
                print("[work-cycle] removed stale %s (no live git process)" % index_lock)
            except OSError as err:
                return "git-index-lock (cannot remove %s: %s)" % (index_lock, err)
    done = subprocess.run(
        ["git", "-C", str(project), "status", "--porcelain"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
    )
    if done.returncode != 0:
        print("[work-cycle] WARNING: git status failed (%s) - guard skipped."
              % (done.stdout or b"").decode("utf-8", "replace").strip())
        return None
    dirty = classify_worktree((done.stdout or b"").decode("utf-8", "replace"))
    if dirty and not allow_dirty:
        return ("dirty-worktree (%d entr%s - likely a killed session; reconcile by "
                "hand or rerun with --allow-dirty):\n  %s"
                % (len(dirty), "y" if len(dirty) == 1 else "ies", "\n  ".join(dirty)))
    if dirty:
        print("[work-cycle] worktree dirty (%d entries) - proceeding on --allow-dirty."
              % len(dirty))
    return None


# --- operator control: sentinel files, so `--stop` needs no signal and no pid ----------
#
# The runner spends most of its life blocked on a child process, and on Windows there is
# no portable way to signal it by pid without also hitting that child. A file the poll
# loop already ticks past every second is both simpler and safe to send from any shell.

def stop_paths(runner_dir):
    return runner_dir / "stop", runner_dir / "stop-now"


def stop_requested(runner_dir):
    """-> (stop_after_this_session, kill_the_session_now)."""
    soft, hard = stop_paths(runner_dir)
    hard_exists = hard.exists()
    return soft.exists() or hard_exists, hard_exists


def clear_stop_files(runner_dir):
    for path in stop_paths(runner_dir):
        try:
            path.unlink()
        except OSError:
            pass


def request_stop(runner_dir, immediate):
    """Write the sentinel a live runner is watching for. Never touches the lock."""
    lock = runner_dir / "lock"
    if not lock.exists():
        print("[work-cycle] no active runner (%s absent) - nothing to stop." % lock)
        return 1
    runner_dir.mkdir(parents=True, exist_ok=True)
    target = stop_paths(runner_dir)[1 if immediate else 0]
    target.write_text(
        "requested: %s\n" % datetime.datetime.now().isoformat(timespec="seconds"),
        encoding="utf-8",
    )
    if immediate:
        print("[work-cycle] stop-now requested - the runner kills the live session "
              "within a second and exits.")
    else:
        print("[work-cycle] stop requested - the runner finishes the current session "
              "(commit, snapshot, handoff included) and then exits.")
    print("[work-cycle] active runner:\n  " +
          lock.read_text(encoding="utf-8").strip().replace("\n", "\n  "))
    return 0


def print_status(runner_dir):
    lock = runner_dir / "lock"
    if lock.exists():
        age = int(time.time() - lock.stat().st_mtime)
        print("[work-cycle] runner ACTIVE (lock touched %d min ago):" % (age // 60))
        print("  " + lock.read_text(encoding="utf-8").strip().replace("\n", "\n  "))
    else:
        print("[work-cycle] no active runner.")
    soft, hard = stop_paths(runner_dir)
    if hard.exists():
        print("[work-cycle] stop-now is pending.")
    elif soft.exists():
        print("[work-cycle] graceful stop is pending - runner exits after this session.")
    logs = sorted((runner_dir / "logs").glob("run-*.log"))
    if not logs:
        return
    newest = max(logs, key=lambda p: p.stat().st_mtime)
    stamp = datetime.datetime.fromtimestamp(newest.stat().st_mtime)
    print("[work-cycle] newest log: %s (%d KB, last write %s)"
          % (newest, newest.stat().st_size // 1024, stamp.isoformat(timespec="seconds")))
    status, detail = last_marker(newest.read_text(encoding="utf-8", errors="replace"))
    print("[work-cycle] last marker in it: %s %s"
          % (status or "none yet", detail or ""))
    return 0


def wait_or_stop(seconds, runner_dir, lock):
    """Sleep, keeping the lock visibly fresh. -> False if a stop was requested."""
    end = time.time() + seconds
    while time.time() < end:
        if stop_requested(runner_dir)[0]:
            return False
        lock.touch()
        time.sleep(min(2, max(0.1, end - time.time())))
    return True


_CURRENT_PROC = None  # live session, so an interrupted runner does not orphan it


def run_session(claude, project, timeout, yolo, extra_args, log_path, runner_dir):
    """-> (returncode, log_text, abort) where abort is None|'timeout'|'stop-now'."""
    global _CURRENT_PROC
    cmd = [claude, "-p", "/work-cycle --batch"]
    if yolo:
        cmd.append("--dangerously-skip-permissions")
    cmd.extend(extra_args)
    log_path.write_text(
        "cmd: %s\nstarted: %s\n\n--- output (stdout+stderr, streamed) ---\n"
        % (" ".join(cmd), datetime.datetime.now().isoformat(timespec="seconds")),
        encoding="utf-8",
    )
    abort = None
    kill_note = ""
    popen_kwargs = {}
    if os.name != "nt":
        popen_kwargs["start_new_session"] = True  # own process group, so killpg works
    with open(log_path, "a", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(
            cmd,
            cwd=str(project),
            stdout=log,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            **popen_kwargs
        )
        _CURRENT_PROC = proc
        start = time.time()
        next_beat = start + HEARTBEAT_SEC
        while proc.poll() is None:
            now = time.time()
            if now - start >= timeout:
                kill_note = kill_tree(proc)
                abort = "timeout"
                break
            if stop_requested(runner_dir)[1]:
                kill_note = kill_tree(proc)
                abort = "stop-now"
                break
            if now >= next_beat:
                print("[work-cycle]   ... running %d min"
                      % int((now - start) // 60), flush=True)
                next_beat = now + HEARTBEAT_SEC
                (runner_dir / "lock").touch()  # heartbeat: the lock stays visibly
                # fresh for the whole session, not only between sessions
            time.sleep(1)
    _CURRENT_PROC = None
    rc = -1 if abort else proc.returncode
    if abort:
        with open(log_path, "a", encoding="utf-8") as log:
            log.write("\nSESSION %s after %ds (killed with its child tree)\n"
                      % ("TIMED OUT" if abort == "timeout" else "KILLED ON --stop-now",
                         int(time.time() - start)))
            if kill_note:
                log.write("%s\n" % kill_note)
    return rc, log_path.read_text(encoding="utf-8", errors="replace"), abort


def print_summary(runs):
    if not runs:
        return
    tally = {}
    for _, _, status in runs:
        key = status or "NO-MARKER"
        tally[key] = tally.get(key, 0) + 1
    print("[work-cycle] %d attempt(s): %s"
          % (len(runs), ", ".join("%s=%d" % kv for kv in sorted(tally.items()))))


def print_handoff(runs):
    """runs: list of (session_name_or_None, log_path, status)."""
    if not runs:
        return
    print("\n[work-cycle] HANDOFF - paste into an interactive Claude session:")
    session_files = [
        "Assets/!AI/AgentOps/%s/Session.md" % name
        for name, _, _ in runs if name and name != "-"
    ]
    logs = [str(log) for _, log, _ in runs]
    parts = ["Pick up the headless work-cycle results: read the handoff report at the "
             "end of " + "; ".join(logs)]
    if session_files:
        parts.append("session record(s): " + "; ".join(session_files))
    print('  "' + ". ".join(parts) + '"')


def main():
    parser = argparse.ArgumentParser(
        description="Run work-cycle sessions unattended via claude -p.",
        epilog="Anything after `--` is passed to the claude CLI verbatim.",
    )
    parser.add_argument("--project", default=".", help="repo to run in")
    parser.add_argument("--sessions", default="1",
                        help="how many sessions to run: a number, or `all` (default: 1)")
    parser.add_argument("--max-sessions", type=int, default=20,
                        help="safety cap for --sessions all (default: 20)")
    parser.add_argument("--overnight", action="store_true",
                        help="unattended preset: --sessions all --keep-going")
    parser.add_argument("--keep-going", action="store_true",
                        help="do not stop on a recoverable outcome (FAILED, transient "
                             "BLOCKED, crashed/hung session)")
    parser.add_argument("--max-consecutive-failures", type=int, default=3,
                        help="give up after N FAILED sessions in a row (default: 3)")
    parser.add_argument("--max-retries", type=int, default=10,
                        help="total non-productive retries per run (default: 10)")
    parser.add_argument("--session-timeout", type=int, default=3600)
    parser.add_argument("--safe", action="store_true",
                        help="do not pass --dangerously-skip-permissions")
    parser.add_argument("--allow-dirty", action="store_true",
                        help="launch even if the worktree is dirty (the git guard "
                             "normally blocks - dirt means a killed session)")
    parser.add_argument("--stop", action="store_true",
                        help="ask a live runner to stop after the current session")
    parser.add_argument("--stop-now", action="store_true",
                        help="ask a live runner to kill the current session and stop")
    parser.add_argument("--status", action="store_true",
                        help="report whether a runner is live, and its newest log")
    parser.add_argument("extra", nargs=argparse.REMAINDER,
                        help="args after -- go to the claude CLI")
    args = parser.parse_args()

    project = Path(args.project).resolve()
    runner_dir = project / ".claude" / "work-cycle-runner"

    # Control verbs run against someone else's live runner: no lock, no claude needed.
    if args.status:
        return print_status(runner_dir) or 0
    if args.stop or args.stop_now:
        return request_stop(runner_dir, immediate=args.stop_now)

    if args.overnight:
        if args.sessions == "1":       # an explicit --sessions N still wins
            args.sessions = "all"
        args.keep_going = True

    if args.sessions == "all":
        quota = args.max_sessions
        drain = True
    else:
        try:
            quota = int(args.sessions)
        except ValueError:
            sys.exit("--sessions expects a number or `all`, got %r" % args.sessions)
        if quota < 1:
            sys.exit("--sessions must be >= 1")
        drain = False

    extra = args.extra[1:] if args.extra[:1] == ["--"] else args.extra
    claude = find_claude()
    logs = runner_dir / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    prune_logs(logs)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")

    lock = runner_dir / "lock"
    acquire_lock(lock)
    clear_stop_files(runner_dir)  # a sentinel from last night must not stop tonight
    print("[work-cycle] %s, up to %d session(s)%s. Stop with "
          "`python Tools/run-work-cycle.py --stop`."
          % ("draining the backlog" if drain else "running %d session(s)" % quota,
             quota, ", keep-going" if args.keep_going else ""))

    runs = []            # (session_name, log_path, status)
    productive = 0       # sessions that reported CONTINUE / DONE / FAILED
    attempt = 0
    retries = 0          # non-productive attempts (transient BLOCKED, crash, timeout)
    consecutive_failures = 0
    exit_code = 0
    try:
        while productive < quota:
            if stop_requested(runner_dir)[0]:
                print("[work-cycle] stop requested - not starting another session.")
                break
            guard_reason = git_state_guard(project, args.allow_dirty)
            if guard_reason:
                print("[work-cycle] stopped: BLOCKED %s" % guard_reason)
                exit_code = 2
                break
            attempt += 1
            lock.touch()  # keep the lock visibly fresh across long loops
            log_path = logs / ("run-%s-s%02d.log" % (stamp, attempt))
            print("[work-cycle] session %d/%d (attempt %d) ... (log: %s)"
                  % (productive + 1, quota, attempt, log_path.name), flush=True)
            rc, stdout, abort = run_session(
                claude, project, args.session_timeout, not args.safe, extra, log_path,
                runner_dir
            )
            status, detail = last_marker(stdout)
            session_match = SESSION_RE.search(detail or "")
            session_name = session_match.group(1) if session_match else None
            runs.append((session_name, log_path, status))
            print("[work-cycle]   -> %s %s (rc=%s)"
                  % (status or "NO-MARKER", detail or "", rc), flush=True)

            # Bookkeeping guard: a green session must have left its record. A real
            # session once reported green work with no folder, no archive block and no
            # status flips - the hole surfaced only in a later audit.
            if status in ("CONTINUE", "DONE") and session_name and session_name != "-":
                record = project / "Assets" / "!AI" / "AgentOps" / session_name / "Session.md"
                if not record.exists():
                    print("[work-cycle]   WARNING: %s reported green but %s is missing "
                          "- bookkeeping hole; inspect the log before trusting this run."
                          % (session_name, record), flush=True)

            if abort == "stop-now":
                print("[work-cycle] session killed on --stop-now; the task stays open "
                      "in the backlog (nothing was committed for it).")
                break

            if status == "DONE":
                productive += 1
                print("[work-cycle] nothing left to run after %d session(s)." % productive)
                break

            if status in ("CONTINUE", "FAILED"):
                productive += 1
                if status == "FAILED":
                    consecutive_failures += 1
                    if not args.keep_going:
                        print("[work-cycle] stopped: FAILED %s" % (detail or ""))
                        exit_code = 2
                        break
                    if consecutive_failures >= args.max_consecutive_failures:
                        print("[work-cycle] %d FAILED session(s) in a row - stopping; "
                              "the gate needs a human." % consecutive_failures)
                        exit_code = 2
                        break
                    print("[work-cycle] FAILED, but the bugfix task is in the backlog "
                          "(%d/%d in a row) — continuing."
                          % (consecutive_failures, args.max_consecutive_failures))
                else:
                    consecutive_failures = 0
                if productive >= quota:
                    if drain:
                        print("[work-cycle] hit --max-sessions cap with tasks "
                              "remaining; rerun to continue.")
                        exit_code = 4
                    else:
                        print("[work-cycle] ran the requested %d session(s); "
                              "todo tasks remain — rerun to continue." % quota)
                    break
                if not wait_or_stop(BETWEEN_SESSIONS_SEC, runner_dir, lock):
                    print("[work-cycle] stop requested - not starting another session.")
                    break
                continue

            # Everything below is a non-productive attempt: it did no work, so it does
            # not spend the session quota — only the retry budget.
            recoverable = args.keep_going and (
                status is None or any(t in (detail or "") for t in TRANSIENT_BLOCKED)
            )
            if not recoverable:
                if status == "BLOCKED":
                    print("[work-cycle] stopped: BLOCKED %s - this one needs you; "
                          "waiting would not change it." % (detail or ""))
                    exit_code = 2
                else:
                    print("[work-cycle] no status marker - abnormal session, see the "
                          "log. Stopping.")
                    exit_code = 3
                break
            retries += 1
            if retries > args.max_retries:
                print("[work-cycle] retry budget spent (%d) - stopping." % args.max_retries)
                exit_code = 2 if status == "BLOCKED" else 3
                break
            print("[work-cycle] recoverable (%s) - retry %d/%d in %ds."
                  % (status or "no marker", retries, args.max_retries, RETRY_WAIT_SEC),
                  flush=True)
            if not wait_or_stop(RETRY_WAIT_SEC, runner_dir, lock):
                print("[work-cycle] stop requested during the wait - exiting.")
                break

        print_summary(runs)
        print_handoff(runs)
        return exit_code
    finally:
        # Ctrl-C / crash must not leave a live session behind either: an orphan keeps
        # driving Unity and blocks the next run on an owner nothing can account for.
        if _CURRENT_PROC is not None and _CURRENT_PROC.poll() is None:
            print("[work-cycle] runner exiting - killing the live session tree",
                  flush=True)
            kill_tree(_CURRENT_PROC)
        clear_stop_files(runner_dir)
        try:
            lock.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
