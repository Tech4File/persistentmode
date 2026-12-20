#!/usr/bin/env python3
"""Claude Code Stop hook for persistent mode.

When Claude tries to finish, this hook decides whether the work is really finished.
- Allows the stop if: a STOP file exists, STATUS is DONE or BLOCKED, or the block cap is reached.
- Otherwise blocks the stop and sends a reason back to Claude as its next instruction:
  the verify failure (if a verify command is configured) or the next step from the state file.

Verify command: set PERSISTENT_VERIFY, or write it into .persistent-mode/VERIFY_CMD (one line).
Block cap: PERSISTENT_MAX_BLOCKS (default 5). Claude Code also has its own cap of 8.
Opt-in: does nothing unless .persistent-mode/ACTIVE exists (touch it to turn persistent mode on,
rm it to turn it off). It also stays out of the way when run_loop.py drives the agent
(PERSISTENT_LOOP=1), so the loop and the hook do not fight each other.
Input: hook JSON on stdin. Output: a JSON decision on stdout, exit 0.
"""
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd()))
# One canonical folder, the same one the installer and the loop use. No fallbacks on purpose.
STATE_DIR = ROOT / ".persistent-mode"
STATUS_FILE = STATE_DIR / "STATUS"
COUNTER_FILE = STATE_DIR / ".hook_blocks"
STOP_FILE = STATE_DIR / "STOP"
MAX_BLOCKS = int(os.environ.get("PERSISTENT_MAX_BLOCKS", "5"))


def read_text(p: pathlib.Path, default: str = "") -> str:
    return p.read_text().strip() if p.exists() else default


def allow(note: str = "") -> None:
    COUNTER_FILE.unlink(missing_ok=True)
    if note:
        print(note, file=sys.stderr)
    sys.exit(0)


def block(reason: str) -> None:
    n = int(read_text(COUNTER_FILE, "0") or 0) + 1
    STATE_DIR.mkdir(exist_ok=True)
    COUNTER_FILE.write_text(str(n))
    print(json.dumps({"decision": "block", "reason": f"[persistent-mode {n}/{MAX_BLOCKS}] {reason}"}))
    sys.exit(0)


def main() -> None:
    try:
        json.loads(sys.stdin.read() or "{}")  # validate input; fields not needed here
    except json.JSONDecodeError:
        pass

    if os.environ.get("PERSISTENT_LOOP") == "1":
        allow()  # run_loop.py is the outer loop for this call
    if not (STATE_DIR / "ACTIVE").exists():
        allow()  # opt-in: normal chats are never blocked

    if STOP_FILE.exists():
        allow("persistent-mode: STOP file found, allowing stop.")
    status = read_text(STATUS_FILE).upper()
    if status in ("DONE", "BLOCKED"):
        allow(f"persistent-mode: status is {status}, allowing stop.")
    blocks = int(read_text(COUNTER_FILE, "0") or 0)
    if blocks >= MAX_BLOCKS:
        allow(f"persistent-mode: this is block {blocks}/{MAX_BLOCKS}, the cap. Allowing the stop. "
              f"Read {STATE_DIR.name}/STATE.md and the verify log.")

    verify = os.environ.get("PERSISTENT_VERIFY") or read_text(STATE_DIR / "VERIFY_CMD")
    if verify:
        res = subprocess.run(verify, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=900)
        out = (res.stdout + res.stderr)[-3000:]
        if res.returncode != 0:
            block(f"The verify command `{verify}` failed (exit {res.returncode}). "
                  f"Fix the failures below, then update {STATE_DIR.name}/STATE.md. "
                  "If you have already tried this twice and it still fails, stop guessing: write BLOCKED to "
                  f"{STATE_DIR.name}/STATUS with what you tried and what you need.\n\n{out}")
        block("The verify command passes. If every acceptance criterion in TASKS.md is met and checked, "
              f"write DONE to {STATE_DIR.name}/STATUS and stop. Otherwise continue with the next step in "
              f"{STATE_DIR.name}/STATE.md. Do not stop early.")

    block("The work is not marked finished. Continue with the next step in .persistent-mode/STATE.md. "
          "When every acceptance criterion in TASKS.md is met, write DONE to .persistent-mode/STATUS.")


if __name__ == "__main__":
    main()
