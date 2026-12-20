#!/usr/bin/env python3
"""Update an installed project to the rules version in this repo, without touching its memory.

    python3 scripts/upgrade.py <project>                 # upgrade every target found there
    python3 scripts/upgrade.py <project> --target zoo-code
    python3 scripts/upgrade.py <project> --dry-run        # say what would happen
    python3 scripts/upgrade.py <project> --record-only    # just write .persistent-mode/INSTALLED.json

Never overwritten, ever: STATE.md, VERIFY.log, VERIFY_CMD, PLAYBOOK, TASKS.md, STATUS, ACTIVE, STOP. They are
the user's work and memory, not our files. A file the user edited is not overwritten either: it is written
beside itself as `<name>.new`, and reported.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import build_integrations as bi  # noqa: E402  (same INSTALL_FILES the installer and the install tree use)

PROTECTED = {
    ".persistent-mode/STATE.md",
    ".persistent-mode/VERIFY.log",
    ".persistent-mode/VERIFY_CMD",
    ".persistent-mode/PLAYBOOK",
    ".persistent-mode/STATUS",
    ".persistent-mode/ACTIVE",
    ".persistent-mode/STOP",
    ".persistent-mode/INSTALLED.json",
    "TASKS.md",
}


def repo_version() -> str:
    return (REPO / "VERSION").read_text().strip()


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest_path(project: pathlib.Path) -> pathlib.Path:
    return project / ".persistent-mode" / "INSTALLED.json"


def read_manifest(project: pathlib.Path) -> dict:
    try:
        return json.loads(manifest_path(project).read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


# One file that only this tool creates. Checking "any file present" would match every target, because AGENTS.md
# and the .persistent-mode folder are shared by all of them.
SIGNATURES = {
    "zoo-code": ".roo/rules-persistent-builder/auto-continue.md",
    "cline": ".clinerules/persistent-mode.md",
    "kilo": ".kilo/agents/persistent-builder.md",
    "claude-code": ".claude/settings.json",
    "antigravity": ".agents/skills/persistent-mode/SKILL.md",
    "cursor": ".cursor/rules/persistent-mode.mdc",
    "copilot": ".github/copilot-instructions.md",
    "gemini": "GEMINI.md",
    "devin": ".devin/rules/persistent-mode.md",
}


def detect_targets(project: pathlib.Path) -> list:
    """Which tool is installed here, judged by the one file that only that tool has."""
    return [target for target, marker in SIGNATURES.items() if (project / marker).exists()]


def plan(project: pathlib.Path, targets: list) -> list:
    """Classify every file: added, updated, current, kept (protected), or conflict (user edited)."""
    manifest = read_manifest(project)
    known = manifest.get("files", {})
    actions = []
    for target in targets:
        pairs = list(bi.INSTALL_FILES[target]) + (
            [] if target == "portable" else list(bi.SHARED_INSTALL))
        for src_rel, dest_rel in pairs:
            src = REPO / src_rel
            dest = project / dest_rel
            if not src.exists():
                continue
            src_hash = sha256(src)
            if dest_rel in PROTECTED and dest.exists():
                actions.append((target, src_rel, dest_rel, "kept", src))
                continue
            if not dest.exists():
                actions.append((target, src_rel, dest_rel, "added", src))
                continue
            dest_hash = sha256(dest)
            if dest_hash == src_hash:
                actions.append((target, src_rel, dest_rel, "current", src))
            elif dest_rel in known and known[dest_rel] == dest_hash:
                actions.append((target, src_rel, dest_rel, "updated", src))
            else:
                actions.append((target, src_rel, dest_rel, "conflict", src))
    return actions


def apply(project: pathlib.Path, actions: list, dry_run: bool) -> tuple:
    """Write the files. Returns (counts, conflict paths) - conflicts must never enter the manifest."""
    counts = {}
    conflicts = []
    for target, src_rel, dest_rel, kind, src in actions:
        counts[kind] = counts.get(kind, 0) + 1
        if dry_run or kind in ("current", "kept"):
            continue
        dest = project / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if kind == "conflict":
            beside = dest.with_name(dest.name + ".new")
            beside.write_bytes(src.read_bytes())
            conflicts.append(dest_rel)
            print(f"  kept yours, wrote {dest_rel}.new  (compare them yourself)")
            continue
        dest.write_bytes(src.read_bytes())
        print(f"  {kind}: {dest_rel}")
    return counts, conflicts


def record(project: pathlib.Path, targets: list, dry_run: bool, conflicts: list = (), note: str = "") -> None:
    """Remember the hash of every file we own. A file the user edited is never remembered as ours, so an
    upgrade can never mistake it for one of ours and overwrite it on a later run."""
    if dry_run:
        return
    files = {}
    for target in targets:
        for _, dest_rel in list(bi.INSTALL_FILES[target]) + list(bi.SHARED_INSTALL):
            dest = project / dest_rel
            if dest.exists() and dest_rel not in conflicts:
                files[dest_rel] = sha256(dest)
    manifest = {
        "version": repo_version(),
        "note": note,
        "targets": targets,
        "installed_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "files": files,
        "conflicts": sorted(conflicts),
    }
    manifest_path(project).parent.mkdir(parents=True, exist_ok=True)
    manifest_path(project).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"  recorded version {manifest['version']} in .persistent-mode/INSTALLED.json")


def main() -> int:
    ap = argparse.ArgumentParser(description="Upgrade an installed project to this repo's rules version.")
    ap.add_argument("project")
    ap.add_argument("--target", default=None, help="zoo-code, cline, kilo, claude-code, ... (default: detect)")
    ap.add_argument("--note", default="", help="free text kept in the manifest (e.g. which tool you installed)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--record-only", action="store_true", help="only write the version manifest")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    project = pathlib.Path(args.project).expanduser().resolve()
    if not project.is_dir():
        print(f"not a directory: {project}", file=sys.stderr)
        return 2

    targets = [args.target] if args.target else detect_targets(project)
    if args.target and args.target not in bi.INSTALL_FILES:
        print(f"unknown target {args.target}; known: {', '.join(bi.INSTALL_FILES)}", file=sys.stderr)
        return 2

    old = read_manifest(project).get("version")
    new = repo_version()
    if not args.json:
        print(f"{project}")
        print(f"  version: {old or 'unknown (installed before manifests)'} -> {new}")
        print(f"  targets: {', '.join(targets)}" + ("   [dry run]" if args.dry_run else ""))

    if args.record_only:
        record(project, targets, args.dry_run, (), args.note)
        return 0

    actions = plan(project, targets)
    counts, conflicts = apply(project, actions, args.dry_run)
    record(project, targets, args.dry_run, conflicts, args.note)

    if args.json:
        print(json.dumps({"version_from": old, "version_to": new, "targets": targets,
                          "counts": counts,
                          "conflicts": [a[2] for a in actions if a[3] == "conflict"]}, indent=2))
        return 0

    print(f"  added {counts.get('added', 0)}, updated {counts.get('updated', 0)}, "
          f"already current {counts.get('current', 0)}, your files kept {counts.get('kept', 0)}, "
          f"conflicts {counts.get('conflict', 0)}")
    if counts.get("conflict"):
        print("  conflict files are yours: each one was written as <name>.new next to it. Diff, take what you want.")
        print("  your STATE.md, TASKS.md, VERIFY_CMD and PLAYBOOK were not touched.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
