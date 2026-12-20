#!/usr/bin/env python3
"""Build the two things a user actually downloads. Nothing else.

    release/persistent-mode-kit/     browse, pick your tool, read one README
    release/persistent-mode-kit.zip
    release/drop-in/.persistent-mode/  extract straight into a project root, done
    release/drop-in.zip

    python3 scripts/package.py            # build
    python3 scripts/package.py --check    # verify the bundles are complete and current

The point: a user downloads one small folder, not this repository. The kit holds exactly one README, and the
drop-in is self-contained — no second install, no pointer file, no tree copied per project.
"""
import argparse
import pathlib
import shutil
import tempfile
import sys
import zipfile

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import build_integrations as bi  # noqa: E402

RELEASE = REPO / "release"

# The per-project payload, self-contained inside .persistent-mode/ so no ROOT pointer is needed.
DROP_PAYLOAD = [(src, dest) for src, dest in bi.PAYLOAD_FILES if not dest.startswith("templates/")] + [
    ("templates/GATES", "GATES"), ("templates/STATE.md", "STATE.md"), ("templates/PLAYBOOK", "PLAYBOOK"),
    ("templates/BACKLOG.md", "BACKLOG.md"), ("templates/TASKS.md", "TASKS.md"),
    ("templates/gitignore.state", ".gitignore"),
]

TOOLS = ["zoo-code", "kilo", "cline", "claude-code", "cursor", "copilot", "gemini", "devin", "antigravity"]


def write(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def build() -> list:
    if RELEASE.exists():
        shutil.rmtree(RELEASE)
    RELEASE.mkdir(parents=True)
    staging = pathlib.Path(tempfile.mkdtemp(prefix="pm-kit-"))
    KIT = staging / f"persistent-mode-{(REPO / 'VERSION').read_text().strip()}"
    written = []

    # --- 1. the drop-in folder, ready to move into a project -------------------------------
    for src, dest in DROP_PAYLOAD:
        target = KIT / "payload" / dest
        write(target, (REPO / src).read_text())
        written.append(target)
    # The note lives INSIDE the hidden folder: it must not add a documentation file to anyone's project root.
    write(KIT / "payload/START-HERE.txt",
          "This folder is the kit, not a job. Three steps:\n"
          "\n"
          "1. install it:  python3 install.py --project <your project> [--tool <agent>]\n"
          "2. in the project: .persistent-mode/TASKS.md = your goal + checkable criteria, GATES = one check per line\n"
          "3. Point your agent at it: python3 install.py --project <your project> --tool zoo-code (or cline,\n"
          "   kilo, claude-code, cursor, copilot, gemini, devin, antigravity). Zoo's modes are written\n"
          "   for you; import/ is only needed if you want them Global instead.\n"
          "\n"
          "The kit folder is git-ignored (its .gitignore is a single '*'), so unpacking it adds nothing to git.\n"
          "Windows hides dot-folders: View > Show > Hidden items.\n"
          "Nothing else was installed, and deleting this folder removes it completely.\n")

    # --- 2. one page to read, one installer, the per-tool files, the Zoo import YAMLs ----------------
    write(KIT / "README.md", (REPO / "templates/KIT-README.md").read_text())
    write(KIT / "LICENSE", (REPO / "LICENSE").read_text())   # public domain, and it travels with the kit
    # One line, same trick as the job folder: if you unpack this kit inside a repository, git sees nothing of it.
    write(KIT / ".gitignore", "*\n")
    write(KIT / "VERSION", (REPO / "VERSION").read_text())
    write(KIT / "install-persistent-mode.sh",
          (REPO / "scripts" / "install-persistent-mode.sh").read_text())
    written.append(KIT / "install-persistent-mode.sh")
    for src in ("scripts/install.py",):
        write(KIT / pathlib.Path(src).name, (REPO / src).read_text())
        written.append(KIT / pathlib.Path(src).name)
    for tool in TOOLS:
        for f in sorted((REPO / "install" / tool).rglob("*")):
            if not f.is_file() or f.name == "INSTALL.md":
                continue
            target = KIT / "tool-files" / tool / f.relative_to(REPO / "install" / tool)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, target)
            written.append(target)
    for f in sorted((REPO / "install" / "zoo-code" / "import").glob("*")):
        target = KIT / "import" / f.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, target)
        written.append(target)

    # --- 3. one zip. Unzip it and you have one folder: read the README, run install.py, or copy the
    #        .persistent-mode folder by hand. Two downloads was one too many. -----------------------------
    version = (REPO / "VERSION").read_text().strip()
    archive = RELEASE / f"persistent-mode-{version}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(staging.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(staging))
    written.append(archive)
    shutil.rmtree(staging, ignore_errors=True)
    return written


def check() -> int:
    """The bundle must be one zip, one README, and nothing in a project root."""
    problems = []
    zips = sorted(RELEASE.glob("*.zip")) if RELEASE.exists() else []
    stray = [p.name for p in RELEASE.iterdir() if p.is_dir()] if RELEASE.exists() else []
    if len(zips) != 1:
        problems.append(f"release/ should hold exactly one zip, found {[z.name for z in zips]}")
    if stray:
        problems.append(f"release/ holds loose folders: {stray}")
    if not zips:
        return _report(problems)
    with zipfile.ZipFile(zips[0]) as z:
        names = z.namelist()
    roots = {n.split("/")[0] for n in names}
    if len(roots) != 1:
        problems.append(f"the zip should unpack to one folder, found {sorted(roots)}")
    inner = {n.split("/", 1)[1] for n in names if "/" in n}
    # The payload ships as payload/ (a kit unpacked in a workspace must not look like a job folder), so the
    # checks speak both names: what it is called in the zip, and what it becomes in a project.
    for needed in ("payload/.gitignore", "payload/TASKS.md", "payload/GATES", "payload/prompts/think.md",
                   "payload/loop/run_loop.py", "README.md", "install.py", "import/persistent-builder.yaml",
                   "tool-files/cursor/.cursor/rules/persistent-mode.mdc", ".gitignore"):
        if needed not in inner:
            problems.append(f"the zip is missing {needed}")
    docs = [n for n in inner if n.endswith(".md") and n not in ("README.md",)
            and not n.startswith(("tool-files/", "payload/"))]
    if docs:
        problems.append(f"documentation creep in the bundle: {docs[:5]}")
    if any(n in ("TASKS.md", "AGENTS.md") for n in inner):   # would land in a project root
        problems.append("a project-root TASKS.md or AGENTS.md would be shipped")
    if any(n.startswith(".persistent-mode") for n in inner):
        problems.append("the kit contains a .persistent-mode/ folder: unpacked in a workspace it looks like a job")
    if zips:
        size = zips[0].stat().st_size // 1024
        print(f"  {zips[0].name}: {size} KB, {len(names)} entries, unpacks to {sorted(roots)[0]}/")
    return _report(problems)


def _report(problems: list) -> int:
    if problems:
        for p in problems:
            print(f"  {p}")
        return 1
    print("  one zip, one README, nothing in a project root")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        return check()
    written = build()
    print(f"built {len(written)} files under {RELEASE.relative_to(REPO)}/")
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
