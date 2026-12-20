#!/usr/bin/env python3
"""Install, update and check persistent mode. One command, every platform, no dependencies.

    python3 install.py                 # install into the current directory (your project)
    python3 install.py --project DIR   # install into DIR
    python3 install.py --tool zoo-code,cline,django…   # force which tool files to copy (default: detect)
    python3 install.py --home [DIR]    # once per machine: the shared payload (default ~/.persistent-mode)
    python3 install.py --check         # report what is installed, change nothing
    python3 install.py --update        # refresh the payload, never touch your task/state/gates
    python3 install.py --self-test     # prove the whole thing works on THIS machine, in a temp folder

It works from two layouts: this repository, and the downloaded kit (a folder with `.persistent-mode/`,
`tool-files/` and `import/`). Nothing is written outside the project folder you point it at.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSION_FILE_NAMES = ("VERSION",)

# Your files. An update never overwrites one of these, ever.
PROJECT_USER_FILES = {"TASKS.md", "GATES", "PLAYBOOK", "STATE.md", "BACKLOG.md", "VERIFY_CMD", "VERIFY.log",
                      "STATUS", "ACTIVE", "STOP", "PROGRESS.json", "ROOT", "INSTALLED.json"}

TOOL_FILES = {           # tool -> the files it reads, relative to the tool source folder
    # The two mode YAMLs are for Zoo's Import button, so they are never copied into a project: importing them
    # globally keeps the repository clean, and a stray YAML in a project root is exactly the clutter to avoid.
    # .roomodes is the project custom-mode file and it is handled by merge_roomodes(), not by the
    # blind copy below: your own modes in it must survive. Writing it is what makes "Persistent
    # Builder" and "Persistent Director" show up in Zoo's mode list.
    # Only the mode-scoped rule folders: .roo/rules-{slug}/ is read by that mode alone. The workspace-wide
    # .roo/rules/ is deliberately NOT installed - Zoo injects it into every mode in the project, ours or not.
    "zoo-code": [".roo/rules-persistent-builder/auto-continue.md",
                 ".roo/rules-persistent-director/director.md",
                 ".roo/rules-persistent-booster/booster.md"],
    "kilo": [".kilo/agents/persistent-builder.md", ".kilo/agents/persistent-director.md",
             ".kilo/agents/persistent-booster.md", ".kilo/rules/persistent-mode.md"],
    "cline": [".clinerules/persistent-mode.md", ".clinerules/workflows/persistent-round.md",
             ".clinerules/workflows/persistent-booster.md",
              ".clinerules/workflows/persistent-director.md", ".cline/skills/persistent-mode/SKILL.md"],
    "claude-code": ["CLAUDE.md", ".claude/skills/persistent-mode/SKILL.md",
                    ".claude/skills/persistent-booster/SKILL.md",
                    ".claude/hooks/persistent_stop_hook.py", ".claude/settings.json"],
    "cursor": [".cursor/rules/persistent-mode.mdc"],
    "copilot": [".github/copilot-instructions.md"],
    "gemini": ["GEMINI.md", ".gemini/settings.json"],
    "devin": [".devin/rules/persistent-mode.md", ".windsurf/rules/persistent-mode.md"],
    "antigravity": [".agents/workflows/persistent-mode.md", ".agents/workflows/persistent-director.md",
                    ".agents/workflows/persistent-booster.md",
                    ".agents/skills/persistent-mode/SKILL.md"],
}

TOOL_MARKERS = {         # how to spot a tool already in use in a project
    "zoo-code": [".roomodes", ".roo"],
    "kilo": [".kilo", ".kilocode"],
    "cline": [".clinerules", ".cline"],
    "claude-code": ["CLAUDE.md", ".claude"],
    "cursor": [".cursor", ".cursorrules"],
    "copilot": [".github/copilot-instructions.md", ".github"],
    "gemini": ["GEMINI.md", ".gemini"],
    "devin": [".devin", ".windsurf", ".windsurfrules"],
    "antigravity": [".agents"],
}

PAYLOAD_DIRS = ("loop", "playbooks", "prompts", "templates")


# ---------------------------------------------------------------------------------------------- layout

def source_root() -> Path:
    """Where the files to install come from: this repository, or the downloaded kit."""
    for cand in (HERE.parent, HERE):
        if (cand / "install" / "project").is_dir() or (cand / "tool-files").is_dir() \
                or (cand / "payload").is_dir():
            return cand
    raise SystemExit("cannot find the install sources next to this script")


def version() -> str:
    for name in VERSION_FILE_NAMES:
        p = source_root() / name
        if p.exists():
            return p.read_text().strip()
    for name in VERSION_FILE_NAMES:
        p = HERE.parent / name
        if p.exists():
            return p.read_text().strip()
    return "unknown"


def project_payload(root: Path) -> dict:
    """dest relative to the project folder -> source file. Works for both layouts."""
    out = {}
    project = root / "install" / "project" / ".persistent-mode"
    home = root / "install" / "home"
    if project.is_dir():                                   # repository layout: payload lives in install/home
        for f in project.rglob("*"):
            if f.is_file():
                out[f.relative_to(root / "install" / "project")] = f
        if home.is_dir():                                  # a self-contained install keeps the payload too
            for sub in PAYLOAD_DIRS:
                for f in (home / sub).rglob("*"):
                    if f.is_file():
                        out[Path(".persistent-mode") / sub / f.relative_to(home / sub)] = f
        return out
    # kit layout: the payload ships as "payload/" and lands as ".persistent-mode/". It is deliberately not
    # called .persistent-mode/ inside the download: a kit unpacked in a workspace must not look like a job.
    for name in ("payload", ".persistent-mode"):
        drop = root / name
        if drop.is_dir():
            for f in drop.rglob("*"):
                if f.is_file():
                    out[Path(".persistent-mode") / f.relative_to(drop)] = f
            break
    return out


def tool_payload(root: Path, tool: str) -> dict:
    """dest relative to the project folder -> source file, for one tool."""
    out = {}
    repo_tool = root / "install" / tool
    kit_tool = root / "tool-files" / tool
    base = repo_tool if repo_tool.is_dir() else kit_tool if kit_tool.is_dir() else None
    if base is None:
        return out
    for rel in TOOL_FILES.get(tool, []):
        for cand in (base / rel, base / "import" / Path(rel).name, root / "import" / Path(rel).name):
            if cand.is_file():
                out[Path(rel)] = cand
                break
    return out


def detect_tools(project: Path) -> list:
    found = []
    for tool, markers in TOOL_MARKERS.items():
        if any((project / m).exists() for m in markers):
            found.append(tool)
    return found


# ---------------------------------------------------------------------------------------------- actions

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_files(pairs: dict, project: Path, *, overwrite_user_data: bool = False, dry: bool = False) -> dict:
    """Copy source files into the project. Never overwrites a file the user owns."""
    report = {"added": [], "updated": [], "current": [], "kept": [], "conflict": []}
    for rel, src in sorted(pairs.items()):
        dest = project / rel
        name = Path(rel).name
        if dest.exists() and name in PROJECT_USER_FILES and not overwrite_user_data:
            report["kept"].append(str(rel))
            continue
        if not dest.exists():
            report["added"].append(str(rel))
        elif dest.read_bytes() == src.read_bytes():
            report["current"].append(str(rel))
            continue
        elif sha(dest) == sha(src):
            report["current"].append(str(rel))
            continue
        else:
            # Ours, and out of date: take the new version and keep the old one beside it. These are the
            # installer's own files (rules, prompts, playbooks, loop) - asking a human to diff them by hand
            # is what left old rule files behind and old modes running.
            report["updated"].append(str(rel))
            if not dry:
                shutil.copy2(dest, dest.parent / (dest.name + ".bak"))
                shutil.copy2(src, dest)
            continue
        if not dry:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
    return report


GITIGNORE_MARK = "# persistent mode: the job folder is not part of your repository"


def ensure_gitignore(project: Path, dry: bool = False) -> str:
    """Make sure git never shows the job folder, without ever destroying your .gitignore.

    The folder already hides itself with its own `.gitignore` containing `*`; this is the second
    belt: a marked entry in the project's own file, created only when the project has none.
    """
    gi = project / ".gitignore"
    entry, mark = ".persistent-mode/", GITIGNORE_MARK
    if gi.exists():
        text = gi.read_text()
        already = any(line.strip().rstrip("/") == ".persistent-mode" for line in text.splitlines())
        if already:
            return ""
        if not dry:
            tail = "" if text.endswith("\n") or not text else "\n"
            gi.write_text(text + tail + f"\n{mark}\n{entry}\n")
        return ".gitignore: appended .persistent-mode/"
    if not dry:
        gi.write_text(f"{mark}\n{entry}\n")
    return ".gitignore: created with .persistent-mode/"


def clean_leftovers(project: Path, dry: bool = False) -> str:
    """Remove the .new/.bak files an upgrade leaves in our own folders, and an empty .roo/rules."""
    gone = []
    own_dirs = [project / ".persistent-mode" / d for d in ("prompts", "playbooks", "loop")]
    roo = project / ".roo"
    if roo.is_dir():
        own_dirs += [d for d in sorted(roo.iterdir()) if d.is_dir() and d.name.startswith("rules")]
    for d in own_dirs:
        if not d.is_dir():
            continue
        for f in sorted(d.rglob("*")):
            if f.is_file() and f.name.endswith((".new", ".bak")):
                gone.append(str(f.relative_to(project)))
                if not dry:
                    f.unlink()
    shared = roo / "rules"
    if shared.is_dir() and not any(shared.iterdir()):
        gone.append(".roo/rules/ (empty)")
        if not dry:
            shared.rmdir()
    stale = project / ".roomodes.new"
    if stale.exists():
        gone.append(".roomodes.new")
        if not dry:
            stale.unlink()
    return ("removed leftovers: " + ", ".join(gone)) if gone else ""


def write_version(project: Path) -> None:
    manifest = project / ".persistent-mode" / "INSTALLED.json"
    data = {"version": version(), "installed_at": __import__("datetime").datetime.now().isoformat(timespec="seconds")}
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


ZOO_MODE_SLUGS = ("persistent-builder", "persistent-builder-lite", "persistent-booster", "persistent-director")


def mode_source(root: Path) -> Path | None:
    """The project-mode file the installer merges: <tool source>/import/.roomodes.json."""
    for tool_dir in (root / "tool-files" / "zoo-code", root / "install" / "zoo-code"):
        cand = tool_dir / "import" / ".roomodes.json"
        if cand.exists():
            return cand
    return None


def merge_roomodes(project: Path, root: Path, dry: bool = False, keep_existing: bool = False,
                   only=None) -> str:
    """Put both modes into <project>/.roomodes without touching the user's own modes.

    Returns a one-line status for the install report. Never destroys a file: if the existing
    .roomodes cannot be parsed, the merged result goes to .roomodes.new and the user is told.
    """
    src = mode_source(root)
    if src is None:
        return "no .roomodes.json in this download: nothing to merge (import/ is missing)"
    try:
        want = json.loads(src.read_text())["customModes"]
    except (ValueError, KeyError):
        return f"could not read {src.name}: modes not installed"
    if only:
        want = [m for m in want if m["slug"] in only]
        if not want:
            return f"no mode {', '.join(only)} in this download"
    target = project / ".roomodes"
    body = target.read_text() if target.exists() else ""
    if not target.exists() or not body.strip():
        if not dry:
            target.write_text(json.dumps({"customModes": want}, indent=2) + "\n")
            (project / ".roomodes.new").unlink(missing_ok=True)      # a stale one from an older install
        return (".roomodes written: " + ", ".join(m["slug"] for m in want)
                + ("" if target.exists() else ""))
    try:
        have = json.loads(body).get("customModes", [])
    except ValueError:
        # YAML, or something half-written. Never leave the user with a mode list they cannot use:
        # keep their file as a backup and put a file Zoo can read in its place.
        if keep_existing:
            return (".roomodes is not JSON (YAML?) and --keep-roomodes was given: modes not installed. "
                    "Merge .roomodes.new by hand")
        backup = project / f".roomodes.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}"
        if not dry:
            target.replace(backup)
            target.write_text(json.dumps({"customModes": want}, indent=2) + "\n")
            (project / ".roomodes.new").unlink(missing_ok=True)
        return (f".roomodes was not plain JSON: yours is kept as {backup.name}, "
                f"a working .roomodes with {', '.join(m['slug'] for m in want)} was written")
    by_slug = {m.get("slug"): m for m in have}
    added, updated = [], []
    for mode in want:
        slug = mode["slug"]
        if slug not in by_slug:
            have.append(mode)
            added.append(slug)
        elif by_slug[slug] != mode:
            have[have.index(by_slug[slug])] = mode
            updated.append(slug)
    if (added or updated) and not dry:
        target.write_text(json.dumps({"customModes": have}, indent=2) + "\n")
    parts = []
    if added:
        parts.append("added " + ", ".join(added))
    if updated:
        parts.append("refreshed " + ", ".join(updated))
    if not parts:
        parts.append("every mode already current")
    foreign = [m.get("slug") for m in have if m.get("slug") not in ZOO_MODE_SLUGS]
    if foreign:
        parts.append(f"your own modes kept ({', '.join(str(f) for f in foreign)})")
    return ".roomodes: " + "; ".join(parts)


WORKSPACE_RULE = ".roo/rules/persistent-mode.md"


def drop_workspace_rules(project: Path, dry: bool = False) -> str:
    """Earlier versions wrote .roo/rules/persistent-mode.md, which Zoo feeds to EVERY mode in the project."""
    f = project / WORKSPACE_RULE
    if not f.exists():
        return ""
    try:
        mine = "Persistent Mode Instructions" in f.read_text()
    except OSError:
        return ""
    if not mine:
        return ""
    if not dry:
        f.unlink()
        parent = f.parent
        if parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
    return (f"removed {WORKSPACE_RULE}: it was injected into every mode in this project, "
            "including Zoo's own (use --workspace-rules to keep it)")


def uninstall(project: Path, tools=None, *, purge=False, dry=False) -> int:
    """Take our files out and leave the project as it was. Your TASKS.md/GATES/STATE.md/PLAYBOOK/BACKLOG.md stay
    unless you pass --purge: they are notes about your work, not our files."""
    root = source_root()
    project = project.resolve()
    if not project.is_dir():
        print(f"not a directory: {project}")
        return 2
    chosen = tools if tools else detect_tools(project) or list(TOOL_FILES)
    gone, kept = [], []
    candidates = [Path(rel) for rel in project_payload(root)]
    for tool in chosen:
        candidates += [Path(rel) for rel in tool_payload(root, tool)]
    candidates += [Path(WORKSPACE_RULE)]
    for rel in sorted(set(candidates)):
        dest = project / rel
        if Path(rel).parent == Path(".persistent-mode") and Path(rel).name in PROJECT_USER_FILES and not purge:
            if dest.is_file():
                kept.append(str(rel) + " (your notes)")
            continue
        if dest.is_file():
            gone.append(str(rel))
            if not dry:
                dest.unlink()
    job = project / ".persistent-mode"
    for sub in ("playbooks", "prompts", "loop", "templates"):   # our payload folders, now empty
        d = job / sub
        if d.is_dir() and not any(d.iterdir()):
            gone.append(f".persistent-mode/{sub}/")
            if not dry:
                d.rmdir()
    for meta in ("ROOT", "INSTALLED.json"):        # our bookkeeping, never the user's
        f = project / ".persistent-mode" / meta
        if f.is_file():
            gone.append(f".persistent-mode/{meta}")
            if not dry:
                f.unlink()
    # drop folders that are now empty (ours only)
    for folder in sorted((project / ".roo").glob("rules-persistent-*")) if (project / ".roo").is_dir() else []:
        if folder.is_dir() and not any(folder.iterdir()):
            gone.append(str(folder.relative_to(project)) + "/")
            if not dry:
                folder.rmdir()
    # our modes out of .roomodes, the user's modes stay
    roomodes = project / ".roomodes"
    if roomodes.is_file():
        try:
            data = json.loads(roomodes.read_text())
            modes = data.get("customModes", [])
            mine = [m for m in modes if m.get("slug") in ZOO_MODE_SLUGS]
            rest = [m for m in modes if m.get("slug") not in ZOO_MODE_SLUGS]
            if mine:
                gone.append(f"modes {', '.join(str(m.get('slug')) for m in mine)} from .roomodes")
                if not dry:
                    if rest:
                        data["customModes"] = rest
                        roomodes.write_text(json.dumps(data, indent=2) + "\n")
                        kept.append(".roomodes (your own modes)")
                    else:
                        roomodes.unlink()
                        kept.append("nothing in .roomodes, so the file was removed")
        except (ValueError, OSError):
            print("note: .roomodes is not JSON this installer wrote; leaving it alone")
    ignore = project / ".gitignore"
    if ignore.is_file() and GITIGNORE_MARK in ignore.read_text():
        blocks = ignore.read_text().split(GITIGNORE_MARK)
        rest = blocks[0].rstrip("\n")
        if rest.strip():
            if not dry:
                ignore.write_text(rest + "\n")
            kept.append(".gitignore (our lines removed, yours stay)")
        else:
            gone.append(".gitignore (it only held our lines)")
            if not dry:
                ignore.unlink()
    if purge:
        job = project / ".persistent-mode"
        if job.is_dir():
            gone.append(".persistent-mode/ (including your notes, --purge)")
            if not dry:
                shutil.rmtree(job)
    else:
        user = [n for n in PROJECT_USER_FILES if (project / ".persistent-mode" / n).exists()]
        if user:
            kept.append(".persistent-mode/" + ", ".join(sorted(user)))
    print(f"persistent mode {version()} uninstall -> {project}")
    for line in gone:
        print(f"  removed {line}")
    for line in kept:
        print(f"  kept    {line}")
    if not gone:
        print("  nothing of ours was installed here")
    return 0


def install(project: Path, tools=None, *, update=False, dry=False, no_gitignore=False,
            keep_roomodes=False, lite=False, workspace_rules=False, refresh=False, clean=False) -> int:
    root = source_root()
    if not project.exists():
        project.mkdir(parents=True, exist_ok=True)
        print(f"created {project}")
    project = project.resolve()
    if not project.is_dir():
        print(f"not a directory: {project}")
        return 2
    # Detect the tools already in the project on every run, not just on --update: if you are a Cline project,
    # the Cline files are exactly what you want copied.
    chosen = tools if tools else detect_tools(project)
    print(f"persistent mode {version()} -> {project}")
    print(f"  sources: {root}")

    if lite:
        chosen = [t for t in chosen if t != "zoo-code"]
    notes = []
    if not workspace_rules and "zoo-code" in (tools if tools else detect_tools(project)):
        line = drop_workspace_rules(project, dry=dry)
        if line:
            notes.append(line)
    report = copy_files(project_payload(root), project, dry=dry)
    for tool in chosen:
        for key, value in copy_files(tool_payload(root, tool), project, dry=dry).items():
            report[key].extend(value)

    if workspace_rules and "zoo-code" in chosen:          # explicit opt-in, read by every mode in the project
        src = None
        for base in (root / "install" / "zoo-code", root / "tool-files" / "zoo-code"):
            if (base / WORKSPACE_RULE).is_file():
                src = base / WORKSPACE_RULE
                break
        if src is not None:
            for key, value in copy_files({Path(WORKSPACE_RULE): src}, project, dry=dry).items():
                report[key].extend(value)

    if refresh:
        swapped = []
        for f in sorted(project.rglob("*.new")):
            src = f.with_suffix("")
            try:
                parts = src.relative_to(project / ".persistent-mode").parts
            except ValueError:
                continue                     # never auto-swap a file outside the job folder
            if parts[0] not in ("prompts", "playbooks", "loop"):
                continue                     # those are ours; anything else stays for you to judge
            if not dry:
                src.replace(src.with_suffix(src.suffix + ".bak"))
                f.replace(src)
            swapped.append(str(src.relative_to(project)))
        if swapped:
            notes.append("refreshed from this release (old copy kept as .bak): " + ", ".join(swapped))

    if not dry and not no_gitignore:
        line = ensure_gitignore(project)
        if line:
            notes.append(line)
    note = ""
    if lite:
        note = merge_roomodes(project, root, dry=dry, keep_existing=keep_roomodes, only=("persistent-builder-lite",))
    elif "zoo-code" in chosen:
        note = merge_roomodes(project, root, dry=dry, keep_existing=keep_roomodes)

    if not dry:
        write_version(project)
        # the folder hides itself from git, always
        gi = project / ".persistent-mode" / ".gitignore"
        if not gi.exists():
            gi.parent.mkdir(parents=True, exist_ok=True)
            gi.write_text("*\n")

    print(f"  added {len(report['added'])}, updated {len(report['updated'])}, "
          f"yours kept {len(report['kept'])}, already current {len(report['current'])}")
    if report["updated"]:
        print("  updated files keep the previous copy as <name>.bak (--clean removes those)")
    if chosen:
        print(f"  tool files: {', '.join(chosen)}")
    if clean:
        line = clean_leftovers(project, dry=dry)
        if line:
            notes.append(line)
    for line in notes:
        print(f"  {line}")
    if note:
        print(f"  {note}")
    else:
        print("  no tool files copied (nothing detected). Use --tool zoo-code (or cline, kilo, cursor, ...).")
    return check(project, quiet=False)


def install_home(dest: Path, dry=False) -> int:
    root = source_root()
    homepage = root / "install" / "home"
    if not homepage.is_dir():
        print("this build has no separate home payload: the project folder is self-contained. Nothing to do.")
        return 0
    pairs = {p.relative_to(homepage): p for p in homepage.rglob("*") if p.is_file()}
    print(f"payload {version()} -> {dest}")
    report = copy_files(pairs, dest, dry=dry)
    print(f"  added {len(report['added'])}, updated {len(report['updated'])}, "
          f"current {len(report['current'])}, conflicts {len(report['conflict'])}")
    return 0


REQUIRED = [".persistent-mode/.gitignore", ".persistent-mode/TASKS.md", ".persistent-mode/GATES",
            ".persistent-mode/STATE.md", ".persistent-mode/PLAYBOOK", ".persistent-mode/BACKLOG.md"]
NICE = [".persistent-mode/prompts/think.md", ".persistent-mode/playbooks/web-app.md",
        ".persistent-mode/loop/run_loop.py"]


def check(project: Path, quiet=True) -> int:
    project = project.resolve()
    missing = [f for f in REQUIRED if not (project / f).exists()]
    absent = [f for f in NICE if not (project / f).exists()]
    if not quiet:
        print()
    print(f"check: {project}")
    for f in REQUIRED:
        print(f"  {'ok     ' if (project / f).exists() else 'MISSING'}  {f}")
    if absent:
        print(f"  note: {len(absent)} optional file(s) missing ({absent[0]}, ...)")
    tools = detect_tools(project)
    if tools:
        print(f"  tools detected: {', '.join(tools)}")
    else:
        print("  tools detected: none")
        print("  no rule files yet. Give your agent the rules with:")
        print(f"    python3 install.py --project {project} --tool zoo-code")
        print(f"  tools: {', '.join(sorted(TOOL_FILES))}")
    roomodes = project / ".roomodes"
    if roomodes.exists():
        try:
            slugs = [m.get("slug") for m in json.loads(roomodes.read_text()).get("customModes", [])]
        except ValueError:
            slugs = []
        got = [k for k in ZOO_MODE_SLUGS if k in slugs]
        if roomodes.with_suffix(".new").exists():
            print("  note: a stale .roomodes.new is here from an older run - "
                  "run the installer again to replace .roomodes with the modes")
        elif len(got) == len(ZOO_MODE_SLUGS):
            print(f"  ok       .roomodes: {', '.join(got)} are selectable in Zoo")
        else:
            print(f"  MISSING  .roomodes has {got or 'no persistent modes'}: "
                  "run install.py --project . --tool zoo-code")
    elif (project / ".roo").exists():
        print("  note: no .roomodes, so Zoo shows no persistent modes yet "
              "(re-run with --tool zoo-code, or import import/*.yaml in the Modes panel)")
    if not (project / ".git").exists():
        print("  note: not a git repository, so nothing to check there")
    else:
        try:
            out = subprocess.run(["git", "-C", str(project), "status", "--porcelain", "--", ".persistent-mode"],
                                 capture_output=True, text=True, timeout=30).stdout.strip()
            print("  git sees the job: " + ("NOTHING (correct)" if not out else out.splitlines()[0]))
        except (OSError, subprocess.SubprocessError):
            pass
    # --- the pre-run checks that used to live in a separate bash script
    hidden = project / ".persistent-mode"
    gates_file = hidden / "GATES"
    gates = [l.strip() for l in gates_file.read_text().splitlines()
             if l.strip() and not l.strip().startswith("#")] if gates_file.exists() else []
    verify_cmd = (hidden / "VERIFY_CMD").read_text().strip() if (hidden / "VERIFY_CMD").exists() else ""
    if gates:
        print(f"  ok       gate ladder: {len(gates)} command(s) in .persistent-mode/GATES")
    elif verify_cmd:
        print(f"  ok       verify command: {verify_cmd}")
    else:
        print("  note: no gates yet. Put one command per line in .persistent-mode/GATES, "
              "or done rests on the agent's word")
    task = hidden / "TASKS.md" if (hidden / "TASKS.md").exists() else project / "TASKS.md"
    if task.exists():
        open_criteria = sum(1 for l in task.read_text().splitlines() if l.startswith("- [ ]"))
        print(f"  ok       {open_criteria} acceptance criterion/criteria still unmet")
    lock = hidden / "LOCK"
    if lock.exists():
        print(f"  note: a run is active (pid {lock.read_text().split()[0] if lock.read_text().split() else '?'})"
              " - do not start a second one")
    if missing:
        print(f"  -> {len(missing)} required file(s) missing")
        return 1
    print("  -> ready")
    return 0


# ---------------------------------------------------------------------------------------------- self test

def explain(project: Path) -> int:
    """What the agent is actually fed on every message, in bytes, per mode. Size is the whole story."""
    project = project.resolve()
    roomodes = project / ".roomodes"
    modes = {}
    if roomodes.exists():
        try:
            for m in json.loads(roomodes.read_text()).get("customModes", []):
                modes[m["slug"]] = len(m.get("customInstructions", ""))
        except ValueError:
            print(f"{roomodes} is not JSON: cannot read the mode instructions")
    if not modes:
        print(f"no modes installed in {project} (no readable .roomodes)")
        return 1

    def tree(path: Path) -> int:
        return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) if path.is_dir() else 0

    shared = tree(project / ".roo" / "rules")          # injected in every mode
    print(f"what the agent is fed on every single message, {project}:")
    print(f"  {shared:>7} bytes  .roo/rules/  (shared by every mode)")
    rows = []
    for slug, size in modes.items():
        rules = tree(project / ".roo" / f"rules-{slug}")
        total = shared + rules + size
        rows.append((slug, rules, size, total))
    for slug, rules, size, total in sorted(rows, key=lambda r: r[3]):
        bits = [f"{size:>6} bytes of mode instructions"]
        if rules:
            bits.append(f"{rules:>6} bytes of .roo/rules-{slug}/")
        print(f"  {slug:22} ~{total / 1024:5.1f} KB per message   (" + ", ".join(bits) + ")")
    print()
    heavy = [r for r in rows if r[3] > 12 * 1024]
    if heavy:
        print(f"  {len(heavy)} of {len(rows)} modes carry more than 12 KB. A small or free model follows that")
        print("  text instead of the user's message. For those models use the lite mode (install with --lite,")
        print("  .roomodes only, no .roo/ files) or point the full mode at a capable model.")
    job = project / ".persistent-mode"
    if job.is_dir():
        print(f"  the job folder ({tree(job) // 1024} KB) is read only when a round starts, never injected wholesale.")
    return 0


def self_test() -> int:
    """Install into a throwaway git repo, run a real round with a stub agent, verify, update, clean up."""
    root = source_root()
    tmp = Path(tempfile.mkdtemp(prefix="pm-selftest-"))
    project = tmp / "project"
    project.mkdir()
    results = []

    def step(name, fn):
        try:
            ok, detail = fn()
        except Exception as exc:                       # noqa: BLE001 - a self test reports, never crashes
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append((name, ok, detail))
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail and not ok else ""))
        return ok

    print(f"self test ({version()}) in {tmp}")
    code = 1
    try:
        step("git repo created", lambda: (subprocess.run(["git", "init", "-q", str(project)], check=True) is not None,
                                          ""))
        step("install", lambda: (install(project, ["zoo-code"]) == 0, "installer reported a problem"))
        step("required files present",
             lambda: (not [f for f in REQUIRED if not (project / f).exists()], "missing required files"))
        step("payload present", lambda: (not [f for f in NICE if not (project / f).exists()], "missing payload"))
        step("git ignores the job",
             lambda: (subprocess.run(["git", "-C", str(project), "add", "-A"], capture_output=True).returncode == 0
                      and not [l for l in subprocess.run(
                          ["git", "-C", str(project), "status", "--porcelain", "--", ".persistent-mode"],
                          capture_output=True, text=True).stdout.splitlines()
                          if ".persistent-mode" in l],
                      "the state folder is visible to git"))
        # a real round: two gates, one failing, with a stub agent that echoes the prompt
        (project / ".persistent-mode/GATES").write_text("true\nfalse\n")
        (project / ".persistent-mode/TASKS.md").write_text("# goal\n- [ ] demo\n")
        loop = project / ".persistent-mode/loop/run_loop.py"
        run = subprocess.run([sys.executable, str(loop), "--cmd", "cat", "--max-iterations", "1",
                              "--pause", "0", "--patience", "9"],
                             capture_output=True, text=True, timeout=180, cwd=project,
                             env={**os.environ, "PERSISTENT_ROOT": str(project)})
        step("a round runs", lambda: ("gates" in run.stdout, (run.stdout + run.stderr).strip()[-200:]))
        step("gates are recorded",
             lambda: ("1/2" in (project / ".persistent-mode/VERIFY.log").read_text(),
                      "VERIFY.log has no gate result"))
        step("memory written", lambda: ((project / ".persistent-mode/STATE.md").exists(), "no STATE.md"))
        step("no stray files at the root",
             lambda: (not [p.name for p in project.iterdir()
                           if p.name not in (".git", ".gitignore", ".persistent-mode", ".roo", ".roomodes")],
                      "something landed in the root"))
        def modes_installed():
            f = project / ".roomodes"
            if not f.exists():
                return False, "no .roomodes: Zoo's mode list would stay empty"
            try:
                slugs = [m.get("slug") for m in json.loads(f.read_text()).get("customModes", [])]
            except ValueError:
                return False, ".roomodes is not JSON"
            missing = [k for k in ZOO_MODE_SLUGS if k not in slugs]
            return not missing, f"missing from .roomodes: {missing}"
        step("the Zoo modes are installed", modes_installed)
        step("update keeps user files",
             lambda: (_touch_user_files(project) and install(project, ["zoo-code"], update=True) == 0
                      and (project / ".persistent-mode/TASKS.md").read_text().startswith("# mine"),
                      "an update overwrote a user file"))
        code = 0 if all(ok for _, ok, _ in results) else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    passed = sum(1 for _, ok, _ in results if ok)
    print(f"{passed}/{len(results)} checks passed" + ("  -> this machine is ready" if code == 0 else "  -> see above"))
    return code


def _touch_user_files(project: Path) -> bool:
    (project / ".persistent-mode/TASKS.md").write_text("# mine\n- [ ] keep me\n")
    (project / ".persistent-mode/GATES").write_text("true\n")
    return True


# ---------------------------------------------------------------------------------------------- cli

def main() -> int:
    ap = argparse.ArgumentParser(description="Install, check and update persistent mode.")
    ap.add_argument("--project", default=".", help="the project to install into (default: here)")
    ap.add_argument("--tool", default="", help="comma-separated: " + ", ".join(TOOL_FILES))
    ap.add_argument("--home", nargs="?", const="", default=None, metavar="DIR",
                    help="install the shared payload once per machine (default ~/.persistent-mode)")
    ap.add_argument("--check", action="store_true", help="report only")
    ap.add_argument("--update", action="store_true", help="refresh the payload, keep your files")
    ap.add_argument("--self-test", action="store_true", help="prove it works here, in a temp folder")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--uninstall", action="store_true",
                    help="remove our files and modes; your TASKS.md/STATE.md/GATES/PLAYBOOK/BACKLOG.md stay")
    ap.add_argument("--purge", action="store_true", help="with --uninstall: delete .persistent-mode/ too")
    ap.add_argument("--clean", action="store_true",
                    help="delete the .new/.bak files earlier installs left in the job folder and .roo/rules*")
    ap.add_argument("--refresh", action="store_true",
                    help="take this release's versions of prompts/playbooks/loop, keeping your copy as .bak")
    ap.add_argument("--workspace-rules", action="store_true",
                    help="also install .roo/rules/persistent-mode.md (read by EVERY mode in the project)")
    ap.add_argument("--lite", action="store_true",
                    help="Zoo: install the short 'lite' mode only and no .roo/ rule files (for small/free models)")
    ap.add_argument("--explain", action="store_true",
                    help="print how much instruction text each mode injects, then exit")
    ap.add_argument("--keep-roomodes", action="store_true",
                    help="never replace a .roomodes the installer cannot parse; leave .roomodes.new instead")
    ap.add_argument("--no-gitignore", action="store_true",
                    help="do not create or extend .gitignore (the hidden folder already hides itself)")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    if args.home is not None:
        target = Path(args.home or os.path.expanduser("~/.persistent-mode"))
        return install_home(target, dry=args.dry_run)
    project = Path(args.project).expanduser()
    if args.check:
        return check(project, quiet=False)
    tools = [t.strip() for t in args.tool.split(",") if t.strip()]
    unknown = [t for t in tools if t not in TOOL_FILES]
    if unknown:
        print(f"unknown tool(s): {', '.join(unknown)}\nknown: {', '.join(TOOL_FILES)}")
        return 2
    if args.explain:
        return explain(project)
    if args.uninstall:
        return uninstall(project, tools or None, purge=args.purge, dry=args.dry_run)
    return install(project, tools, update=args.update, dry=args.dry_run,
                   no_gitignore=args.no_gitignore, keep_roomodes=args.keep_roomodes, lite=args.lite,
                   workspace_rules=args.workspace_rules, refresh=args.refresh, clean=args.clean)


if __name__ == "__main__":
    raise SystemExit(main())
