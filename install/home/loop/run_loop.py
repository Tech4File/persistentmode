#!/usr/bin/env python3
"""Persistent-mode loop driver.

Each iteration:
  1. (optional, --director) a Director call reads TASKS, STATE, the verify log, the git changes and a
     domain playbook, then writes the next prompt for the worker.
     If no director is used, the fixed prompts/continue.md template is used instead.
  2. The WORKER agent runs with AGENTS.md + TASKS.md + that prompt + STATE.md.
  3. (optional, --verify) an external check command runs. Its exit code is the oracle.

State and logs are written to .persistent-mode/ (a hidden, git-ignored folder), never to tracked files.

Stops on: STOP file, --max-iterations, --max-minutes, Director BLOCKED or DONE (DONE only if
verify passes; --refine-rounds N adds up to N improvement rounds first), worker 'PERSISTENT_MODE: DONE' (only if verify passes), no change for 2
iterations (stall), or two consecutive command failures. Ctrl+C also stops.
"""
import argparse
import datetime as dt
import hashlib
import os
import pathlib
import re
import subprocess
import sys
import time

def find_root(start: pathlib.Path) -> pathlib.Path:
    """The project root, even when the loop itself lives inside .persistent-mode/loop/.

    Walks up until it finds the project: the folder that contains .persistent-mode/, or (in this tool's own
    repo) the folder with AGENTS.md and TASKS.md."""
    for cand in [start, *start.parents]:
        if cand.name == ".persistent-mode":
            continue
        if (cand / ".persistent-mode").is_dir():
            return cand
    # This tool's own repo keeps the sources at the root; an installed project always has the hidden folder.
    for cand in [start, *start.parents]:
        if cand.name == ".persistent-mode":
            continue
        if (cand / "AGENTS.md").exists() and (cand / "TASKS.md").exists():
            return cand
    return start


ROOT = pathlib.Path(os.environ.get("PERSISTENT_ROOT") or find_root(pathlib.Path(__file__).resolve().parent.parent))
HIDDEN = ROOT / ".persistent-mode"
STATE_OVERRIDE: pathlib.Path | None = None
STOP_NAME = "STOP"
DONE_MARKER = "PERSISTENT_MODE: DONE"
# Ready-made agent commands. Worker edits files; Director should only write a prompt (plan mode).
PRESETS = {
    "claude": ("claude -p", "claude -p"),
    "cline": ('cline -y "Follow the instructions in the piped input."',
              'cline -p "Follow the instructions in the piped input."'),
}
DIRECTOR_RE = re.compile(r"VERDICT:\s*(CONTINUE|DONE|BLOCKED|NO_PROGRESS)\s*NEXT_PROMPT:\s*(.*)", re.S | re.I)
PLAYBOOKS = ["web-app", "browser-3d-game", "cli-tool", "generic"]


def state_dir() -> pathlib.Path:
    """Everything the mode writes lives in one hidden folder, so git never shows the job."""
    return STATE_OVERRIDE if STATE_OVERRIDE is not None else HIDDEN


def home_dir() -> pathlib.Path | None:
    """The machine-wide install: one copy per developer, not per project.

    Found in `.persistent-mode/ROOT` (written by the installer), or in PERSISTENT_HOME for tests and unusual
    setups. Absent is normal: everything then falls back to the project folder and the built-in defaults."""
    pointer = state_dir() / "ROOT"
    candidates = []
    if pointer.exists():
        for line in pointer.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                candidates.append(pathlib.Path(os.path.expanduser(line)))
    if os.environ.get("PERSISTENT_HOME"):
        candidates.append(pathlib.Path(os.path.expanduser(os.environ["PERSISTENT_HOME"])))
    for cand in candidates:
        if cand.is_dir():
            return cand
    return None


def search_bases() -> list:
    """Where a shared file may live, most specific first: project folder, project root, machine-wide install."""
    bases = [state_dir(), ROOT]
    home = home_dir()
    if home is not None:
        bases.append(home)
    return bases


def read(rel: str) -> str:
    """Read a shared file wherever it lives: the hidden project folder, the project root, or the home install."""
    for base in search_bases():
        p = base / rel
        if p.exists():
            return p.read_text()
    return ""


def task_file() -> pathlib.Path | None:
    """The task: `.persistent-mode/TASKS.md` (the default), else a root TASKS.md from an older layout."""
    for cand in (state_dir() / "TASKS.md", ROOT / "TASKS.md"):
        if cand.exists():
            return cand
    return None


def read_state(name: str) -> str:
    p = state_dir() / name
    return p.read_text() if p.exists() else ""


def logs_dir() -> pathlib.Path:
    return state_dir() / "logs"


def stable_prefix() -> str:
    # Stable parts first so the prefix is identical across calls (prompt-cache friendly).
    return f"{read('AGENTS.md')}\n\n---\n# TASKS.md\n{read('TASKS.md')}\n\n---\n"


CHECKPOINT_MAX_FILE = 1_000_000   # skip anything bigger; these are source files, not datasets
CHECKPOINT_MAX_FILES = 200


def changed_paths() -> list:
    """Paths git reports as changed, including untracked ones. Empty list if this is not a repo."""
    try:
        out = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True,
                             timeout=20).stdout
    except Exception:
        return []
    paths = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        rest = line[3:].strip()
        if " -> " in rest:
            rest = rest.split(" -> ")[-1]
        rest = rest.strip().strip('"')
        if rest:
            paths.append(pathlib.Path(rest))
    return paths


def save_checkpoint(iteration: int, state: pathlib.Path) -> int:
    """Copy the files an agent is about to touch, before it touches them.

    A rate limit or a crash in the middle of an edit is how a project ends up half-rewritten. This is the
    undo button: everything stays inside the hidden state folder, in the project's own working tree.
    """
    paths = changed_paths()
    in_git = (ROOT / ".git").exists() or subprocess.run(["git", "rev-parse", "--git-dir"], cwd=ROOT,
                                                        capture_output=True).returncode == 0
    if not paths and not in_git:
        return 0
    dest = state / "checkpoints" / f"round-{iteration:03d}"
    dest.mkdir(parents=True, exist_ok=True)
    manifest, saved = [], 0
    for rel in paths[:CHECKPOINT_MAX_FILES]:
        src = ROOT / rel
        try:
            if src.is_file() and src.stat().st_size <= CHECKPOINT_MAX_FILE:
                target = dest / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(src.read_bytes())
                manifest.append(f"modified\t{rel}")
                saved += 1
            elif not src.exists():
                manifest.append(f"deleted\t{rel}")
        except OSError:
            manifest.append(f"skipped\t{rel}")
    (dest / "manifest.txt").write_text("\n".join(manifest) + "\n")
    # A record of what the repo looked like, so files the agent deletes during the round can come back too.
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              timeout=20).stdout.strip()
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True,
                                 timeout=20).stdout
        (dest / "head.txt").write_text(head + "\n" + tracked)
    except Exception:
        pass
    return saved


def restore_checkpoint(iteration: int, state: pathlib.Path) -> int:
    """Put a checkpoint back. Deleted files are restored from git HEAD when possible."""
    dest = state / "checkpoints" / f"round-{iteration:03d}"
    if not dest.is_dir():
        print(f"No checkpoint for round {iteration}. Available: "
              f"{sorted(p.name for p in (state / 'checkpoints').glob('round-*')) if (state / 'checkpoints').is_dir() else []}")
        return 0
    restored = 0
    for line in (dest / "manifest.txt").read_text().splitlines():
        if not line.strip():
            continue
        kind, rel = (line.split("\t", 1) + [""])[:2]
        target = ROOT / rel
        if kind == "modified":
            saved = dest / rel
            if saved.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(saved.read_bytes())
                print(f"  restored: {rel}")
                restored += 1
        elif kind == "deleted":
            try:
                blob = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, timeout=20)
                if blob.returncode == 0:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(blob.stdout)
                    print(f"  recreated from git: {rel}")
                    restored += 1
            except Exception:
                print(f"  could not recreate: {rel}")
    # Anything the agent deleted during that round, even if it was clean before: bring it back from git.
    head_file = dest / "head.txt"
    if head_file.exists():
        lines = head_file.read_text().splitlines()
        for rel in lines[1:]:
            if not rel.strip():
                continue
            if not (ROOT / rel).exists():
                try:
                    blob = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True,
                                          timeout=20)
                    if blob.returncode == 0:
                        target = ROOT / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(blob.stdout)
                        print(f"  recreated from git: {rel}")
                        restored += 1
                except Exception:
                    print(f"  could not recreate: {rel}")
    return restored


def export_state(dest: pathlib.Path) -> int:
    """Bundle the memory into one portable text file: for a throwaway sandbox, another machine, or a chat."""
    parts = [
        "# Persistent mode state export",
        f"exported: {dt.datetime.now().isoformat(timespec='seconds')}",
        f"project: {ROOT.name}",
        f"playbook: {read_state('PLAYBOOK').strip() or 'generic'}",
        "",
        "## VERIFY_CMD",
        read_state("VERIFY_CMD").strip() or "(not set)",
        "",
        "## STATE.md",
        read_state("STATE.md").strip() or "(empty)",
        "",
        "## TASKS.md",
        read("TASKS.md").strip() or "(empty)",
        "",
        "## Last verify output (tail)",
        read_state("VERIFY.log").strip()[-4000:] or "(no verify run yet)",
        "",
    ]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(parts))
    return len(parts)


def import_state(src: pathlib.Path) -> bool:
    """Restore STATE.md (and VERIFY_CMD / PLAYBOOK when missing) from an export."""
    if not src.exists():
        print(f"No such file: {src}")
        return False
    text = src.read_text()
    state_dir().mkdir(parents=True, exist_ok=True)

    def section(name: str) -> str:
        """Sections are delimited by '## Title' lines; the body may itself contain '#' headings."""
        for block in ("\n" + text).split("\n## "):
            if block.startswith(name):
                return block[len(name):].strip()
        return ""

    body = section("STATE.md")
    if body:
        write_atomic(state_dir() / "STATE.md", body + "\n")
        print(f"  restored: STATE.md ({len(body)} chars)")
    if not read_state("VERIFY_CMD").strip():
        cmd = section("VERIFY_CMD")
        if cmd and cmd != "(not set)":
            write_atomic(state_dir() / "VERIFY_CMD", cmd + "\n")
            print(f"  restored: VERIFY_CMD ({cmd})")
    playbook = [line.split(":", 1)[1].strip() for line in text.splitlines() if line.startswith("playbook:")]
    if playbook and playbook[0]:
        write_atomic(state_dir() / "PLAYBOOK", playbook[0] + "\n")
        print(f"  restored: PLAYBOOK ({playbook[0]})")
    return bool(body)


def acquire_lock(state: pathlib.Path, force: bool) -> bool:
    """Two runs writing to one state folder would interleave and corrupt the memory. Refuse that."""
    lock = state / "LOCK"
    if lock.exists():
        try:
            pid = int(lock.read_text().split()[0])
            os.kill(pid, 0)  # does the process still exist?
            if not force:
                print(f"Another run is already active (pid {pid}). It is using {state}.")
                print("Stop it first, or use --force if that pid is a stale leftover.")
                return False
            print(f"  --force: taking over the lock from pid {pid}.")
        except (ValueError, ProcessLookupError, PermissionError):
            print(f"  clearing a stale lock ({lock.read_text().strip() or 'empty'})")
    write_atomic(lock, f"{os.getpid()} {dt.datetime.now().isoformat(timespec='seconds')}\n")
    return True


def release_lock(state: pathlib.Path) -> None:
    try:
        (state / "LOCK").unlink(missing_ok=True)
    except OSError:
        pass


def write_atomic(path: pathlib.Path, text: str) -> None:
    """A crash mid-write must not leave a half-written state file behind."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def wait_with_stop(seconds: float, state: pathlib.Path) -> bool:
    """Sleep in one-second steps so STOP and Ctrl+C still work. Returns False if it was interrupted."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if (state / STOP_NAME).exists():
            return False
        time.sleep(min(1.0, max(0.0, end - time.monotonic())))
    return True


def template_prompt() -> str:
    book = playbook_path(detect_playbook())
    book_text = book.read_text() if book.exists() else "(missing)"
    return (stable_prefix()
            + f"{read('prompts/continue.md')}\n\n---\n"
            + f"# .persistent-mode/STATE.md (current)\n{read_state('STATE.md')}\n"
            + f"\n---\n# PLAYBOOK ({book.stem})\n{book_text}\n")


def detect_playbook() -> str:
    """Pick a playbook from the task text and the files actually present."""
    text = (read("TASKS.md") + " " + read_state("STATE.md") + " " + read("README.md")).lower()
    names = " ".join(p.name.lower() for p in ROOT.iterdir())
    js = " ".join(p.name.lower() for p in ROOT.rglob("*.js")) + " " + " ".join(p.name.lower() for p in ROOT.rglob("*.html"))
    score = {"web-app": 0, "browser-3d-game": 0, "cli-tool": 0, "generic": 1}
    for w in ("three", "babylon", "webgl", "webgpu", "shader", "3d", "game", "player", "fps", "character", "level"):
        if w in text or w in js:
            score["browser-3d-game"] += 2 if w in ("three", "babylon", "webgl", "webgpu", "shader") else 1
    for w in ("storefront", "shop", "cart", "checkout", "e-commerce", "ecommerce", "dashboard", "saas",
              "website", "landing page", "react", "vue", "next.js", "api", "signup", "login"):
        if w in text:
            score["web-app"] += 2
    for w in ("index.html", "package.json", "vite.config"):
        if w in names:
            score["web-app"] += 1
    for w in ("cli", "command line", "terminal tool", "library", "package", "bot", "script"):
        if w in text:
            score["cli-tool"] += 2
    for w in ("setup.py", "pyproject.toml"):
        if w in names:
            score["cli-tool"] += 1
    best = max(score, key=lambda k: score[k])
    return best


def playbook_path(name: str) -> pathlib.Path:
    """Playbooks ship with the machine-wide install; a project may override one by keeping its own copy."""
    for base in search_bases():
        cand = base / "playbooks" / f"{name}.md"
        if cand.exists():
            return cand
    return ROOT / "playbooks" / f"{name}.md"


def run_cmd(cmd: str, prompt: str, timeout: float):
    try:
        env = {**os.environ, "PERSISTENT_LOOP": "1"}  # tells the Claude Code hook to stay out
        res = subprocess.run(cmd, shell=True, input=prompt, text=True, capture_output=True,
                             timeout=timeout, cwd=ROOT, env=env)
        out = res.stdout + (f"\n--- stderr ---\n{res.stderr}" if res.stderr.strip() else "")
        return out, res.returncode
    except subprocess.TimeoutExpired as e:
        return f"TIMEOUT after {timeout:.0f}s\n{e.stdout or ''}", -1


# Real APIs fail in a few recognisable ways. Classifying them is what lets the loop wait instead of dying,
# or stop instead of retrying something a retry can never fix.
FAILURES = {
    "rate_limit": re.compile(r"\b429\b|rate[ _-]?limit|too many requests|quota|resource[_ ]exhausted|"
                             r"insufficient[_ ]quota|overloaded|capacity|retry[_ -]after|slow down", re.I),
    "transient": re.compile(r"\b50[0234]\b|timeout|timed out|temporarily unavailable|try again|"
                            r"connection (reset|aborted|refused|closed)|econnreset|etimedout|eai_again|"
                            r"socket hang up|network error|dns|stream (error|interrupted)|broken pipe", re.I),
    "auth": re.compile(r"\b401\b|\b403\b|invalid[ _-]api[ _-]key|unauthorized|authentication|"
                       r"permission denied|not (logged|signed) in|no credentials|api key not|"
                       r"billing|payment required|\b402\b", re.I),
    "context": re.compile(r"context (length|window)|too many tokens|maximum context|prompt is too long|"
                          r"reduce the length|input is too long|token limit", re.I),
}
RETRYABLE = ("rate_limit", "transient")


def classify_failure(output: str, code: int) -> str:
    """Name the failure kind. Only called when the command did not succeed."""
    if code == 0:
        return "ok"
    for kind in ("auth", "context", "rate_limit", "transient"):
        if FAILURES[kind].search(output or ""):
            return kind
    return "failed"


ADVICE = {
    "rate_limit": "the provider is throttling. Waiting is the only fix; do not change the task.",
    "transient": "the provider or the network hiccuped. This is usually over in seconds.",
    "auth": "check the API key, the provider login, and the billing status. Retrying will not help.",
    "context": "the conversation or prompt is too long for the model. Start a new chat (or run) so "
               ".persistent-mode/STATE.md carries the work instead of the transcript.",
}


def human_wait(seconds: float) -> str:
    seconds = int(round(seconds))
    if seconds < 60:
        return f"{seconds}s"
    return f"{seconds // 60}m{seconds % 60:02d}s"


def git_summary() -> str:
    try:
        st = subprocess.run(["git", "status", "--short"], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout
        diff = subprocess.run(["git", "diff", "--stat", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout
        return (st + diff).strip() or "(no uncommitted changes)"
    except Exception as e:  # git missing or not a repo
        return f"(git unavailable: {e})"


def git_status_text() -> str:
    try:
        return subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""


SNAPSHOT_SKIP = {".git", ".persistent-mode", "node_modules", "__pycache__", ".venv", "dist", "build",
                 ".pytest_cache", ".next", "target", "venv"}


def project_snapshot() -> str:
    """A cheap fingerprint of the working tree for environments without git.

    Sandboxes, zip uploads and CI containers often have no git. Without this the stall detector would fire on
    a repo that is changing, because it would only be looking at STATE.md."""
    parts, count = [], 0
    for p in sorted(ROOT.rglob("*")):
        if SNAPSHOT_SKIP & set(p.parts):
            continue
        if not p.is_file():
            continue
        try:
            st = p.stat()
        except OSError:
            continue
        parts.append(f"{p.relative_to(ROOT)}:{st.st_size}:{int(st.st_mtime)}")
        count += 1
        if count >= 2000:
            break
    return "\n".join(parts)


def fingerprint() -> str:
    try:
        diff = subprocess.run(["git", "diff", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=20)
        git_part = diff.stdout if diff.returncode == 0 else ""
    except Exception:
        git_part = ""
    if not git_part:
        git_part = project_snapshot()   # no git, or nothing staged: fall back to the tree itself
    return hashlib.sha256((git_part + read_state("STATE.md")).encode()).hexdigest()


def ask_director(cmd: str, finished_iter: int, last_output: str, verify_code, verify_out: str, timeout: float,
                 refine: bool = False, playbook: str = "generic"):
    prompt = (
        read("prompts/director.md")
        + f"\n\n---\n# TASKS.md\n{read('TASKS.md')}"
        + f"\n\n# .persistent-mode/STATE.md\n{read_state('STATE.md')}"
        + f"\n\n# VERIFY.log (written by the worker, not pasted by a human)\n"
        + ((read_state('VERIFY.log')[-3000:] or '(empty: the worker has not run a verify command yet)'))
        + f"\n\n# Worker output from iteration {finished_iter} (tail)\n{last_output[-4000:] or '(none)'}"
        + f"\n\n# Verify command result (run by the loop)\n"
        + ("(no verify command configured)" if verify_code is None else f"exit={verify_code}\n{verify_out[-3000:]}")
        + f"\n\n# Git changes\n{git_summary()}\n"
        + f"\n\n# PLAYBOOK ({playbook})\n{playbook_path(playbook).read_text() if playbook_path(playbook).exists() else '(missing)'}\n"
        + ("\n# MODE: REFINE\nAll acceptance criteria are reported met and verify passes. Propose ONE concrete improvement to design quality, correctness, or robustness that is worth the cost. If nothing meaningful remains, answer VERDICT: DONE.\n" if refine else "")
    )
    before = git_status_text()
    out, code = run_cmd(cmd, prompt, timeout)
    if git_status_text() != before:
        print("  WARNING: the Director changed files. It should only write a prompt. Check git status.")
    if code != 0:
        return None, out
    m = DIRECTOR_RE.search(out)
    if not m:
        return None, out
    return {"verdict": m.group(1).upper(), "next": m.group(2).strip()}, out


def run_worker(args, prompt: str, timeout: float, minutes_left, run_dir: pathlib.Path, iteration: int):
    """Call the agent, waiting out rate limits and transient errors.

    Returns (output, exit_code, gave_up) where gave_up is empty on success, or one of:
      auth / context -> a retry cannot fix it, stop now
      exhausted      -> retried --max-retries times, still failing
      no_time        -> the next wait would blow the time budget
      stopped        -> the user touched STOP (or pressed Ctrl+C) while waiting
    """
    attempts = 0
    while True:
        out, code = run_cmd(args.cmd, prompt, timeout)
        if code == 0:
            return out, code, ""
        kind = classify_failure(out, code)
        if kind not in RETRYABLE:
            return out, code, kind if kind in ("auth", "context") else ""

        if args.no_retry or attempts >= args.max_retries:
            return out, code, "exhausted" if args.no_retry is False else ""
        delay = min(args.retry_wait * (2 ** attempts), args.retry_max_wait)
        if minutes_left() * 60 < delay + 20:
            return out, code, "no_time"

        paused = state_dir() / "PAUSED"
        write_atomic(paused, f"{kind} at iteration {iteration}: waiting {human_wait(delay)}\n"
                             f"{ADVICE[kind]}\n\n{(out or '').strip()[-500:]}\n")
        label = "RATE LIMIT" if kind == "rate_limit" else "API/NETWORK ERROR"
        print()
        print(f"  {label} hit. The provider is not accepting requests right now.")
        print(f"  Waiting {human_wait(delay)}, then retrying the same round "
              f"(retry {attempts + 1}/{args.max_retries}). Nothing is lost; the task is unchanged.")
        print(f"  {ADVICE[kind]}")
        print(f"  Stop instead: Ctrl+C, or touch {state_dir().name}/{STOP_NAME}")
        sys.stdout.flush()
        waited = wait_with_stop(delay, state_dir())
        paused.unlink(missing_ok=True)
        if not waited:
            return out, code, "stopped"
        print(f"  retrying now (waited {human_wait(delay)})...")
        attempts += 1


AUDIT_RE = re.compile(r"AUDIT:\s*(SOUND|GAPS|BROKEN).*?FINDINGS:\s*(.*?)(?:FIX_PROMPT:\s*(.*))?$", re.S | re.I)


# ---------------------------------------------------------------------------------------------------------
# The production ladder: .persistent-mode/GATES holds one command per line, cheapest first. Every gate must
# pass before "done" means anything. Progress per gate is recorded so the loop can tell a slow round from a
# round that went nowhere, and a round that goes nowhere spends its next prompt thinking instead of typing.
# ---------------------------------------------------------------------------------------------------------

def gates_file(args) -> pathlib.Path | None:
    """The gate list: --gates, else .persistent-mode/GATES, else None (fall back to --verify)."""
    candidate = pathlib.Path(args.gates) if getattr(args, "gates", None) else state_dir() / "GATES"
    return candidate if candidate.exists() else None


def read_gates(path: pathlib.Path) -> list:
    commands = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        commands.append(line)
    return commands


def run_gates(path: pathlib.Path, timeout: float = 900) -> list:
    """Run every gate in order. Stopping at the first failure would hide how much of the ladder still stands."""
    results = []
    for command in read_gates(path):
        out, code = run_cmd(command, "", timeout)
        results.append({"cmd": command, "code": code, "out": out})
        print(f"  gate {'PASS' if code == 0 else 'FAIL'}: {command}")
    return results


def gates_report(results: list, iteration: int) -> tuple:
    """VERIFY.log's content, and the number of gates that passed."""
    passed = sum(1 for r in results if r["code"] == 0)
    lines = [f"# gates, iteration {iteration}", f"# {passed}/{len(results)} pass", ""]
    for r in results:
        lines.append(f"[{'PASS' if r['code'] == 0 else 'FAIL'}] {r['cmd']}  (exit {r['code']})")
    for r in results:
        lines += ["", f"$ {r['cmd']}", f"exit={r['code']}", r["out"].rstrip()]
    return "\n".join(lines) + "\n", passed


def progress_path() -> pathlib.Path:
    return state_dir() / "PROGRESS.json"


def record_progress(iteration: int, results: list, passed: int) -> dict:
    """Append this round to PROGRESS.json and report how long since a gate last improved."""
    import json
    try:
        history = json.loads(progress_path().read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        history = {"rounds": []}
    history["rounds"].append({
        "iteration": iteration,
        "passed": passed,
        "total": len(results),
        "failed": [r["cmd"] for r in results if r["code"] != 0],
    })
    history["rounds"] = history["rounds"][-50:]
    write_atomic(progress_path(), json.dumps(history, indent=2) + "\n")
    best = max(r["passed"] for r in history["rounds"])
    # Rounds since the ladder last got better. Counting from the FIRST round that reached the best is what
    # makes a flat line (same count every round) count as stagnation; counting backwards from the end would
    # report 0 forever, which is how a stuck loop talks itself into another identical round.
    first_best = next(idx for idx, r in enumerate(history["rounds"]) if r["passed"] == best)
    since = len(history["rounds"]) - 1 - first_best
    return {"best": best, "since_improvement": since, "total": len(results)}


def think_directive(reason: str, progress: dict) -> str:
    """The text that turns a stuck round into a thinking round. Read from the installed prompt when present."""
    path = state_dir() / "prompts" / "think.md"
    body = path.read_text() if path.exists() else (
        "One hypothesis per round: name the failing line, the smallest change, a second explanation, the exact "
        "command that will prove it, and how to undo it. Then act once.")
    failed = ", ".join(progress.get("failed", [])) or "none recorded"
    return (
        f"# THINK FIRST — {reason}\n\n"
        f"Verified state: {progress.get('passed', '?')}/{progress.get('total', '?')} gates pass. "
        f"Improved {progress.get('since_improvement', 0)} round(s) ago. Still failing: {failed}\n\n"
        "Do not edit any file this round until you have answered the six questions below. If the honest answer "
        "is that you do not know, write that into STATE.md and stop — that is a result, not a failure.\n\n"
        f"{body}\n\n---\n"
    )


def run_audit(args, director_cmd: str, run_dir: pathlib.Path) -> dict:
    """The Director checks the finished work against the criteria. The agent's own 'done' is not evidence."""
    prompt = (
        read("prompts/audit.md")
        + f"\n\n---\n# TASKS.md\n{read('TASKS.md')}"
        + f"\n\n# STATE.md\n{read_state('STATE.md')}"
        + f"\n\n# VERIFY.log\n{read_state('VERIFY.log')[-4000:] or '(no verify run)'}"
        + f"\n\n# Git changes\n{git_summary()}"
        + f"\n\n# PLAYBOOK ({args.playbook})\n{playbook_path(args.playbook).read_text()}"
    )
    raw, code = run_cmd(director_cmd, prompt, 900)
    write_atomic(run_dir / "audit.txt", raw)
    write_atomic(state_dir() / "AUDIT.md", raw)
    m = AUDIT_RE.search(raw)
    if not m:
        print("  the audit reply was not readable; the raw output is in .persistent-mode/AUDIT.md")
        return {"verdict": "UNKNOWN", "findings": "", "fix": ""}
    return {"verdict": m.group(1).upper(), "findings": m.group(2).strip(), "fix": (m.group(3) or "").strip()}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--preset", choices=sorted(PRESETS), help="ready-made commands: claude or cline")
    p.add_argument("--cmd", help='worker agent CLI; reads prompt on stdin, e.g. "claude -p"')
    p.add_argument("--director", action="store_true", help="use a Director call to write each next prompt")
    p.add_argument("--director-cmd", help="CLI for the Director (default: same as --cmd)")
    p.add_argument("--verify", help='external check command, e.g. "npm test" or "pytest -q" (exit 0 = pass)')
    p.add_argument("--gates", metavar="FILE",
                   help="gate ladder: one command per line, all must pass (default: .persistent-mode/GATES)")
    p.add_argument("--no-think", action="store_true",
                   help="never inject the think stage, even when rounds stop making progress")
    p.add_argument("--stagnant-after", type=int, default=2,
                   help="rounds without a new passing gate before the next round thinks instead of typing (default 2)")
    p.add_argument("--playbook", default="auto",
                   help="domain playbook that guides the Director: auto, " + ", ".join(PLAYBOOKS))
    p.add_argument("--refine-rounds", type=int, default=0, help="extra improvement rounds allowed each time the Director says DONE and verify passes (default 0)")
    p.add_argument("--state-dir", help="override the state folder (default: .persistent-mode/)")
    p.add_argument("--patience", type=int, default=2,
                   help="how many times the agent may repeat itself before the run ends (default 2): "
                        "the same output twice, DONE-claims that the verify command contradicts, a Director "
                        "that repeats its prompt, or a Director verdict that contradicts the verify result")
    p.add_argument("--retry-wait", type=float, default=20,
                   help="seconds to wait after a rate limit or network error, doubled on each retry "
                        "(default 20)")
    p.add_argument("--retry-max-wait", type=float, default=300, help="cap on a single wait (default 300s)")
    p.add_argument("--max-retries", type=int, default=6,
                   help="retries of the same round on rate limits and transient errors (default 6)")
    p.add_argument("--no-retry", action="store_true", help="fail fast instead of waiting out rate limits")
    p.add_argument("--force", action="store_true", help="take over the lock from a dead or stuck run")
    p.add_argument("--no-checkpoint", action="store_true",
                   help="do not copy changed files into .persistent-mode/checkpoints/ before each round")
    p.add_argument("--restore-round", type=int, help="restore the files saved before that round, then exit")
    p.add_argument("--export-state", metavar="FILE",
                   help="write the memory to one portable file and exit (for sandboxes and handoffs)")
    p.add_argument("--import-state", metavar="FILE",
                   help="restore the memory from an exported file, then exit")
    p.add_argument("--audit", action="store_true",
                   help="after the run, have the Director audit the finished work against the criteria")
    p.add_argument("--audit-rounds", type=int, default=0,
                   help="allow up to N extra rounds to fix what the audit finds (default 0: report only)")
    p.add_argument("--max-iterations", type=int, default=5)
    p.add_argument("--max-minutes", type=float, default=30)
    p.add_argument("--pause", type=float, default=10)
    p.add_argument("--iter-timeout", type=float, default=900)
    p.add_argument("--dry-run", action="store_true", help="show prompt sizes, call nothing")
    args = p.parse_args()
    if args.state_dir:
        global STATE_OVERRIDE
        STATE_OVERRIDE = pathlib.Path(args.state_dir).resolve()
    if args.preset:
        preset_worker, preset_director = PRESETS[args.preset]
        args.cmd = args.cmd or preset_worker
        args.director_cmd = args.director_cmd or preset_director
    if args.export_state:
        state_dir().mkdir(parents=True, exist_ok=True)
        export_state(pathlib.Path(args.export_state))
        print(f"Exported the memory to {args.export_state}")
        print("That file is self-contained: import it in another folder, machine, or sandbox.")
        return 0
    if args.import_state:
        ok = import_state(pathlib.Path(args.import_state))
        print("Imported." if ok else "Nothing imported.")
        return 0 if ok else 1
    if args.restore_round:
        state_dir().mkdir(parents=True, exist_ok=True)
        n = restore_checkpoint(args.restore_round, state_dir())
        print(f"{n} file(s) restored from round {args.restore_round}.")
        return 0
    if not args.cmd:
        p.error("give --cmd or --preset")

    if args.dry_run:
        prompt = template_prompt()
        print(f"Dry run OK. Worker prompt: {len(prompt)} chars (~{len(prompt)//4} tokens).")
        print(f"Playbook that would be used: {detect_playbook()}")
        if args.director:
            d = read("prompts/director.md") + read("TASKS.md") + read_state("STATE.md")
            print(f"Director prompt (before worker output): ~{len(d)//4} tokens per director call.")
        print("No agent was called. Remove --dry-run to start.")
        return 0

    if args.playbook == "auto":
        args.playbook = detect_playbook()
    if not playbook_path(args.playbook).exists():
        print(f"WARNING: no playbook named {args.playbook}; using generic.")
        args.playbook = "generic"
    state_dir().mkdir(parents=True, exist_ok=True)
    (state_dir() / "PLAYBOOK").write_text(args.playbook + "\n")
    print(f"Playbook: {args.playbook} (playbooks/{args.playbook}.md)")

    if not acquire_lock(state_dir(), args.force):
        return 2

    if not args.verify and gates_file(args) is None:
        print("WARNING: no --verify and no .persistent-mode/GATES. DONE is trusted on the agent's word alone.")
    director_cmd = args.director_cmd or args.cmd

    run_dir = logs_dir() / dt.datetime.now().strftime("run-%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    failures = 0
    stall = 0
    # Signals that the agent has stopped making sense rather than stopped working.
    same_output = 0
    think_next = None       # a think directive waiting to be prefixed to the next prompt
    think_used = False      # a think round has already been spent in this stagnation episode
    self_done_claims = 0
    director_contradictions = 0
    last_prompt_directive = None
    prev_output_text = None
    refine_left = args.refine_rounds
    prev_fp = None
    last_output = ""
    verify_code, verify_out = None, ""
    (state_dir() / "STATUS").unlink(missing_ok=True)  # fresh run: no leftover DONE/BLOCKED
    print(f"State: {state_dir()}  (kept out of git)")
    print(f"Logs: {run_dir}\nStop anytime: touch {state_dir().name}/STOP   or   Ctrl+C\n")

    def minutes_left() -> float:
        return args.max_minutes - (time.monotonic() - start) / 60

    gates = gates_file(args)
    has_check = gates is not None or args.verify is not None

    def run_check(iteration: int, label: str = "gates") -> tuple:
        """Run the gate ladder if there is one, else the single verify command. Writes VERIFY.log. Returns
        (output, exit_code, progress_or_None). One exit code decides 'done' for the whole run."""
        if gates is not None:
            results = run_gates(gates, min(args.iter_timeout, 900))
            report, passed = gates_report(results, iteration)
            write_atomic(state_dir() / "VERIFY.log", report)
            progress = record_progress(iteration, results, passed)
            progress.update({"passed": passed,
                             "failed": [r["cmd"] for r in results if r["code"] != 0]})
            print(f"  {label} {passed}/{len(results)} pass -> {state_dir().name}/VERIFY.log, PROGRESS.json")
            return "\n".join(f"[{'PASS' if r['code'] == 0 else 'FAIL'}] {r['cmd']}" for r in results), \
                (0 if results and passed == len(results) else 1), progress
        if args.verify:
            out, code = run_cmd(args.verify, "", 900)
            write_atomic(state_dir() / "VERIFY.log",
                         f"# run by loop/run_loop.py, iteration {iteration}\n$ {args.verify}\nexit={code}\n\n{out}")
            print(f"  verify exit={code} -> {state_dir().name}/VERIFY.log")
            return out, code, None
        return "", None, None

    try:
        for i in range(1, args.max_iterations + 1):
            if (state_dir() / STOP_NAME).exists():
                print("STOP file found. Stopping.")
                break
            if minutes_left() <= 0:
                print(f"Time limit reached ({args.max_minutes} min). Stopping.")
                break

            prompt = None
            if args.director and i > 1:
                print(f"[director] writing prompt for iteration {i}...")
                dtimeout = min(600, max(1.0, minutes_left() * 60))
                d, raw = ask_director(director_cmd, i - 1, last_output, verify_code, verify_out, dtimeout,
                                      playbook=args.playbook)
                if d is None and classify_failure(raw, 1) in RETRYABLE and not args.no_retry:
                    delay = min(args.retry_wait, args.retry_max_wait)
                    print(f"  the Director hit a rate limit or network error. Waiting {human_wait(delay)}, "
                          "then asking again.")
                    if wait_with_stop(delay, state_dir()):
                        d, raw = ask_director(director_cmd, i - 1, last_output, verify_code, verify_out,
                                              dtimeout, playbook=args.playbook)
                run_dir.mkdir(parents=True, exist_ok=True)
                (run_dir / f"director-{i:03d}.txt").write_text(raw)
                if d is not None and d["verdict"] == "DONE" and (not has_check or verify_code == 0):
                    if refine_left > 0:
                        refine_left -= 1
                        print(f"  criteria met. Refine round (refine budget left: {refine_left})")
                        d, raw = ask_director(director_cmd, i - 1, last_output, verify_code, verify_out, dtimeout,
                                              refine=True, playbook=args.playbook)
                        (run_dir / f"refine-{i:03d}.txt").write_text(raw)
                        if d is None or d["verdict"] != "CONTINUE":
                            print("Refine pass found nothing worth changing. Stopping.")
                            break
                    else:
                        print("Director reports DONE and verify passes. Stopping.")
                        break
                if d is None:
                    print("  director output not usable; falling back to template prompt")
                else:
                    print(f"  director verdict: {d['verdict']}")
                    if d["verdict"] == "BLOCKED":
                        print("Director reports BLOCKED. Stopping. See STATE.md and the director log.")
                        break
                    if d["verdict"] == "NO_PROGRESS":
                        print("Director reports NO_PROGRESS: nothing left that is worth the cost. Stopping.")
                        break
                    if d["verdict"] == "CONTINUE":
                        # A Director prompt that repeats itself means it is out of ideas.
                        directive = " ".join(d["next"].split())[:600]
                        if directive and directive == last_prompt_directive:
                            print("The Director wrote the same next prompt twice. It has run out of ideas. "
                                  "Stopping.")
                            break
                        last_prompt_directive = directive
                        prompt = stable_prefix() + d["next"] + f"\n\n---\n# .persistent-mode/STATE.md (current)\n{read_state('STATE.md')}\n"
                    else:
                        director_contradictions += 1
                        print(f"  director said DONE but verify is failing "
                              f"({director_contradictions}/{args.patience}); using template prompt")
                        if director_contradictions >= args.patience:
                            print("The Director keeps calling it done while the check fails. It cannot see the "
                                  "real state. Stopping; read the director log and STATE.md.")
                            break

            if prompt is None:
                prompt = template_prompt()
            if think_next:                      # set at the end of a round that moved no gate
                prompt = think_next + prompt
                think_next = None

            if not args.no_checkpoint:
                saved = save_checkpoint(i, state_dir())
                if saved:
                    print(f"  checkpoint: {saved} changed file(s) saved "
                          f"(undo with --restore-round {i})")

            timeout = min(args.iter_timeout, max(1.0, minutes_left() * 60))
            print(f"[iteration {i}/{args.max_iterations}] worker running...")
            output, code, gave_up = run_worker(args, prompt, timeout, minutes_left, run_dir, i)
            write_atomic(run_dir / f"iter-{i:03d}.txt", output)
            last_output = output
            print(f"  worker exit={code}, output={len(output)} chars")

            if gave_up in ("auth", "context"):
                print(f"Stopping: {gave_up.upper()} error, and this one is not fixed by waiting.")
                print(f"  {ADVICE[gave_up]}")
                write_atomic(state_dir() / "STATUS", f"BLOCKED\n{ADVICE[gave_up]}\n")
                break
            if gave_up == "no_time":
                print("Stopping: the wait needed to recover would exceed --max-minutes.")
                break
            if gave_up == "exhausted":
                print(f"Stopping: still failing after {args.max_retries} retries. It is not a temporary error.")
                print(f"  Last output tail: {(output or '').strip()[-300:]}")
                break
            if gave_up == "stopped":
                print("Stopped while waiting to retry.")
                break

            if code != 0:
                failures += 1
                print(f"  worker command failed ({failures} in a row)")
                if failures >= 2:
                    print("Two consecutive failures. Stopping.")
                    break
                continue
            failures = 0

            gate_progress = None
            if has_check:
                verify_out, verify_code, gate_progress = run_check(i)
                if verify_code != 0 and gates is None and \
                        classify_failure(verify_out, verify_code) == "transient" and not args.no_retry:
                    print("  the verify command failed in a way that looks like a network/provider hiccup; "
                          "retrying it once")
                    if wait_with_stop(min(args.retry_wait, 60), state_dir()):
                        verify_out, verify_code, gate_progress = run_check(i)

            if DONE_MARKER in output:
                if not has_check or verify_code == 0:
                    print("Worker reports DONE and verify passes. Stopping.")
                    break
                self_done_claims += 1
                print(f"  worker said DONE but verify is failing ({self_done_claims}/{args.patience}); continuing")
                if self_done_claims >= args.patience:
                    print(f"The agent has called this finished {self_done_claims} times while the check says "
                          "otherwise. It is not confused about the task, it is out of ideas. Stopping. Read "
                          f"{state_dir().name}/VERIFY.log to see what it could not make pass.")
                    break

            normalized = " ".join(output.split())[:2000]
            if normalized == prev_output_text:
                same_output += 1
                print(f"  the agent produced the same answer again ({same_output}/{args.patience})")
                if same_output >= args.patience and not think_next:
                    print("The agent is repeating itself instead of working. No signal left in another round. "
                          "Stopping.")
                    break
                if same_output >= args.patience and think_next:
                    print("  repeating itself, but a think round is queued: giving it that round first")
            else:
                same_output = 0
            prev_output_text = normalized

            # A round that moved no gate is not progress, whatever it says. The next prompt thinks first.
            if gate_progress and not args.no_think:
                if gate_progress["since_improvement"] >= args.stagnant_after:
                    if think_used:
                        print(f"No gate has improved for {gate_progress['since_improvement']} rounds, even after a "
                              "think round. Stopping rather than typing more guesses.")
                        write_atomic(state_dir() / "STATUS",
                                     "BLOCKED\nno gate improved after a think round\n")
                        break
                    think_used = True
                    reason = f"no gate has improved for {gate_progress['since_improvement']} rounds"
                    print(f"  {reason}: the next prompt starts with the think stage")
                    think_next = think_directive(reason, gate_progress)
                elif gate_progress["since_improvement"] == 0:
                    think_used = False

            fp = fingerprint()
            stall = stall + 1 if fp == prev_fp else 0
            prev_fp = fp
            if stall >= 2 and not think_next:
                print("No change in code or state for 2 iterations (stalled). Stopping.")
                break
            if stall >= 2 and think_next:
                print("  stalled, but a think round is queued: giving it that round first")

            if i < args.max_iterations and args.pause > 0:
                time.sleep(args.pause)
        else:
            print("Max iterations reached. Stopping.")
    except KeyboardInterrupt:
        print("\nInterrupted by user. Stopping.")

    if args.audit:
        print()
        print("[audit] the Director is checking the work against the criteria...")
        verdict, findings, fix = "", "", ""
        result = run_audit(args, director_cmd, run_dir)
        verdict, findings, fix = result["verdict"], result["findings"], result["fix"]
        print(f"  audit verdict: {verdict}")
        for line in findings.splitlines():
            if line.strip():
                print(f"    {line.strip()}")
        rounds_left = args.audit_rounds
        while verdict in ("GAPS", "BROKEN") and fix and rounds_left > 0 and minutes_left() > 0:
            rounds_left -= 1
            print(f"[audit] fixing the top finding ({rounds_left} audit round(s) left)...")
            out, code = run_cmd(args.cmd, stable_prefix() + "# AUDIT FIX\n" + fix, 
                                min(args.iter_timeout, max(1.0, minutes_left() * 60)))
            write_atomic(run_dir / f"audit-fix-{args.audit_rounds - rounds_left}.txt", out)
            gate_progress = None
            if has_check:
                verify_out, verify_code, gate_progress = run_check(i)
                write_atomic(state_dir() / "VERIFY.log", f"# audit fix\n$ {args.verify}\nexit={verify_code}\n\n{verify_out}")
                print(f"  verify after the fix: exit={verify_code}")
            result = run_audit(args, director_cmd, run_dir)
            verdict, findings, fix = result["verdict"], result["findings"], result["fix"]
            print(f"  audit verdict after the fix: {verdict}")
        if verdict == "SOUND":
            print("  The audit found no gaps against the criteria.")
        elif verdict == "UNKNOWN":
            pass
        else:
            print(f"  The audit still reports {verdict}. Findings are in {state_dir().name}/AUDIT.md")

    release_lock(state_dir())
    print(f"Finished. Review {state_dir().name}/STATE.md, {run_dir}/, and `git diff`.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
