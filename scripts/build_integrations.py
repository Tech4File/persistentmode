#!/usr/bin/env python3
"""Generate the paste-anywhere integrations from one source: prompts/portable.md.

Four tools need the same rules in four file formats. Hand-copying them is how they drift apart, so they are
generated instead. Run after editing prompts/portable.md:

    python3 scripts/build_integrations.py            # rewrite the generated files
    python3 scripts/build_integrations.py --check    # exit 1 if any is out of date (used by the tests)
"""
import argparse
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
SOURCE = REPO / "prompts" / "portable.md"

HEADERS = {
    "integrations/cursor/persistent-mode.mdc": (
        "---\n"
        "description: Persistent mode - one verified round per request toward TASKS.md, memory in "
        ".persistent-mode/STATE.md\n"
        "alwaysApply: true\n"
        "---\n\n"),
    "integrations/copilot/copilot-instructions.md": (
        "# Repository instructions\n\n"),
    "integrations/gemini/GEMINI.md": (
        "# Persistent mode\n\n"),
    "integrations/devin/rules.md": (
        "---\n"
        "description: Persistent mode - one verified round per request, memory in .persistent-mode/STATE.md\n"
        "trigger: always_on\n"
        "---\n\n"),
}

FOOTERS = {
    "integrations/copilot/copilot-instructions.md":
        "\n---\nCopilot reads `AGENTS.md` natively as well, so these rules arrive twice on purpose: this file is\n"
        "what the coding agent and code review load, and `AGENTS.md` is the shared copy every tool reads.\n",
    "integrations/gemini/GEMINI.md":
        "\n---\nGemini CLI reads `GEMINI.md` by default and does not read `AGENTS.md` unless it is listed. The\n"
        "installer writes `.gemini/settings.json` with `\"context\": {\"fileName\": [\"AGENTS.md\", \"GEMINI.md\"]}`\n"
        "so both are loaded.\n",
}


# Where each tool wants its files, relative to the project root. The install/ tree mirrors this so a user can
# copy a folder in instead of running anything.
INSTALL_FILES = {
    "zoo-code": [("integrations/zoo-roo/roomodes.json", "import/.roomodes.json"),
                 ("AGENTS.md", ".roo/rules/persistent-mode.md"),
                 ("integrations/zoo-roo/rules-persistent-builder/auto-continue.md",
                  ".roo/rules-persistent-builder/auto-continue.md"),
                 ("prompts/director.md", ".roo/rules-persistent-director/director.md"),
                 ("prompts/booster.md", ".roo/rules-persistent-booster/booster.md")],
    "claude-code": [("AGENTS.md", "CLAUDE.md"),
                    ("skills/persistent-mode/SKILL.md", ".claude/skills/persistent-mode/SKILL.md"),
                    ("integrations/claude-code/persistent_stop_hook.py", ".claude/hooks/persistent_stop_hook.py"),
                    ("install/claude-code/.claude/skills/persistent-booster/SKILL.md",
                     ".claude/skills/persistent-booster/SKILL.md"),
                    ("integrations/claude-code/settings.json", ".claude/settings.json")],
    "cline": [("AGENTS.md", ".clinerules/persistent-mode.md"),
              ("integrations/cline/skills/persistent-mode/SKILL.md", ".cline/skills/persistent-mode/SKILL.md"),
              ("integrations/cline/workflows/persistent-round.md",
               ".clinerules/workflows/persistent-round.md"),
              ("integrations/cline/workflows/persistent-director.md",
               ".clinerules/workflows/persistent-director.md"),
              ("install/cline/.clinerules/workflows/persistent-booster.md",
               ".clinerules/workflows/persistent-booster.md")],
    "kilo": [("AGENTS.md", ".kilo/rules/persistent-mode.md"),
             ("integrations/claude-code/../kilo/builder.frontmatter.md", "")],
    "cursor": [("integrations/cursor/persistent-mode.mdc", ".cursor/rules/persistent-mode.mdc")],
    "copilot": [("integrations/copilot/copilot-instructions.md", ".github/copilot-instructions.md")],
    "gemini": [("integrations/gemini/GEMINI.md", "GEMINI.md"),
               ("integrations/gemini/settings.json", ".gemini/settings.json")],
    "devin": [("integrations/devin/rules.md", ".devin/rules/persistent-mode.md"),
              ("integrations/devin/rules.md", ".windsurf/rules/persistent-mode.md")],
    "antigravity": [("skills/persistent-mode/SKILL.md", ".agents/skills/persistent-mode/SKILL.md"),
                    ("integrations/antigravity/workflow.md", ".agents/workflows/persistent-mode.md"),
                    ("integrations/antigravity/director-workflow.md", ".agents/workflows/persistent-director.md"),
                    ("install/antigravity/.agents/workflows/persistent-booster.md",
                     ".agents/workflows/persistent-booster.md")],
    "portable": [("prompts/portable.md", "persistent-mode.prompt.md")],
}
INSTALL_FILES["kilo"] = [("AGENTS.md", ".kilo/rules/persistent-mode.md")]

# Files every hand install needs, because the rules point at them: the shared rules, the memory template, the
# domain playbooks, the prompts and the loop itself. Without these a hand install is a mode with dangling refs.
# ---------------------------------------------------------------------------------------------------------
# Three layers, because copying a tree into every project is not something a developer will do.
#
#   home/     once per machine. The payload that never changes per project: playbooks, prompts, the loop.
#   project/  per project, minimal. One hidden folder, git-ignored, six small files. Nothing at the root.
#   <tool>/   only that tool's own rule file, in the path that tool already reads.
#
# A project folder can also be created by the agent itself on the first round (see AGENTS.md), so the honest
# minimum for a new project is "select the mode and say go".
# ---------------------------------------------------------------------------------------------------------

PAYLOAD_FILES = (
    [("loop/run_loop.py", "loop/run_loop.py"),
     ("templates/GATES", "templates/GATES"),
     ("templates/STATE.md", "templates/STATE.md"),
     ("templates/BACKLOG.md", "templates/BACKLOG.md"),
     ("templates/PLAYBOOK", "templates/PLAYBOOK"),
     ("templates/TASKS.md", "templates/TASKS.md"),
     ("templates/gitignore.state", "templates/gitignore.state")]
    + [(f"playbooks/{n}.md", f"playbooks/{n}.md")
       for n in ("README", "web-app", "browser-3d-game", "cli-tool", "generic")]
    + [(f"prompts/{n}.md", f"prompts/{n}.md")
       for n in ("continue", "director", "booster", "audit", "portable", "think", "setup-check")]
)

# The whole per-project footprint. Six files, all inside one git-ignored hidden folder.
PROJECT_FILES = [
    ("templates/gitignore.state", ".persistent-mode/.gitignore"),
    ("templates/TASKS.md", ".persistent-mode/TASKS.md"),
    ("templates/GATES", ".persistent-mode/GATES"),
    ("templates/STATE.md", ".persistent-mode/STATE.md"),
    ("templates/PLAYBOOK", ".persistent-mode/PLAYBOOK"),
    ("templates/BACKLOG.md", ".persistent-mode/BACKLOG.md"),
]

# Kept for scripts/upgrade.py: everything an installed project or home may contain.
SHARED_INSTALL = PAYLOAD_FILES + PROJECT_FILES

def render(rel: str, body: str) -> str:
    return HEADERS[rel] + body.rstrip() + "\n" + FOOTERS.get(rel, "")


def repo_version() -> str:
    version = REPO / "VERSION"
    return version.read_text().strip() if version.exists() else "0.0.0"


def yaml_mode_files() -> dict:
    """Zoo Code import files: one mode per YAML, with its rules embedded so one click brings both."""
    import json
    modes = json.loads((REPO / "integrations" / "zoo-roo" / "roomodes.json").read_text())["customModes"]
    rules = {
        "persistent-builder": ("rules-persistent-builder/auto-continue.md",
                               (REPO / "integrations/zoo-roo/rules-persistent-builder/auto-continue.md").read_text()),
        "persistent-director": ("rules-persistent-director/director.md",
                                (REPO / "prompts/director.md").read_text()),
        "persistent-booster": ("rules-persistent-booster/booster.md",
                               (REPO / "prompts/booster.md").read_text()),
    }
    out = {}
    for mode in modes:
        rel_path, content = rules.get(mode["slug"], ("", ""))
        lines = ["customModes:", f'  - slug: "{mode["slug"]}"', f'    name: "{mode["name"]}"',
                 f'    description: "{mode["description"]}"',
                 f'    roleDefinition: {json.dumps(mode["roleDefinition"])}',
                 f'    whenToUse: {json.dumps(mode["whenToUse"])}',
                 f'    customInstructions: {json.dumps(mode["customInstructions"])}',
                 f'    groups: {json.dumps(mode["groups"])}']
        if rel_path:
            lines.append("    rulesFiles:")
            lines.append(f'      - relativePath: "{rel_path}"')
            lines.append("        content: |")
            lines += ["          " + l if l.strip() else "" for l in content.splitlines()]
        banner = f"# persistent-mode v{repo_version()} - Zoo Code import file. Import this, not .roomodes.yaml.\n"
        out[f"install/zoo-code/import/{mode['slug']}.yaml"] = banner + "\n".join(lines) + "\n"

    # A project .roomodes in YAML, for dropping into a repo (Zoo reads YAML or JSON here).
    roomodes = json.loads((REPO / "integrations/zoo-roo/roomodes.json").read_text())
    y = ["customModes:"]
    for mode in roomodes["customModes"]:
        y.append(f'  - slug: "{mode["slug"]}"')
        for key in ("name", "description", "roleDefinition", "whenToUse", "customInstructions"):
            y.append(f"    {key}: {json.dumps(mode[key])}")
        y.append(f'    groups: {json.dumps(mode["groups"])}')
    out["install/zoo-code/import/.roomodes.yaml"] = f"# persistent-mode v{repo_version()}\n" + "\n".join(y) + "\n"
    return out


BOOSTER_HEADERS = {
    "install/claude-code/.claude/skills/persistent-booster/SKILL.md":
        "---\nname: persistent-booster\n"
        "description: Use when a result has to be refined, not just delivered - 3D models, characters, assets, art\n"
        "  work, or a codebase. Builds exactly the ask first, then measures and improves the weakest part for up to 3\n"
        "  rounds, stopping when it stops improving.\n---\n\n",
    "install/antigravity/.agents/workflows/persistent-booster.md":
        "---\ndescription: Build the ask, then refine the weakest part of it for up to 3 rounds\n---\n\n",
    "install/cline/.clinerules/workflows/persistent-booster.md":
        "# Booster pass (Cline) - build it once, then refine it on purpose\n\n",
}


def booster_variants() -> dict:
    """One file, four tools. Cursor, Copilot, Gemini and Devin have no mode concept: for them the booster ships as
    a prompt in .persistent-mode/prompts/, to be asked for by name."""
    body = (REPO / "prompts" / "booster.md").read_text().rstrip()
    out = {
        "install/kilo/.kilo/agents/persistent-booster.md":
            (REPO / "integrations" / "kilo" / "booster.frontmatter.md").read_text() + body + "\n",
    }
    for rel, header in BOOSTER_HEADERS.items():
        out[rel] = header + body + "\n"
    return out


def kilo_agents() -> dict:
    i = REPO / "integrations" / "kilo"
    builder = (i / "builder.frontmatter.md").read_text() + (i / "builder.body.md").read_text()
    director = (i / "director.frontmatter.md").read_text() + (REPO / "prompts" / "director.md").read_text()
    return {"install/kilo/.kilo/agents/persistent-builder.md": builder,
            "install/kilo/.kilo/agents/persistent-director.md": director}


def installed_manifest(folder: str) -> str:
    """The same manifest scripts/upgrade.py writes, so a copied folder knows its own version."""
    import json
    return json.dumps({"version": repo_version(), "targets": [folder],
                       "files": {}}, indent=2, sort_keys=True) + "\n"


def build_install_tree(check: bool) -> list:
    """Write install/home, install/project and one folder per tool. Nothing in any project root."""
    stale = []

    def emit(dest_rel: str, content: str) -> None:
        target = REPO / "install" / dest_rel
        if not target.exists() or target.read_text() != content:
            stale.append(f"install/{dest_rel}")
            if not check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)

    for src_rel, dest_rel in PAYLOAD_FILES:
        emit(f"home/{dest_rel}", (REPO / src_rel).read_text())
    for src_rel, dest_rel in PROJECT_FILES:
        emit(f"project/{dest_rel}", (REPO / src_rel).read_text())
    emit("project/.persistent-mode/ROOT", (REPO / "templates/ROOT").read_text())
    emit("project/.persistent-mode/INSTALLED.json", installed_manifest("project"))

    generated = {**yaml_mode_files(), **kilo_agents(), **booster_variants()}

    # Each tool folder holds only the file that tool already reads, plus its instructions.
    for tool, files in INSTALL_FILES.items():
        for src_rel, dest_rel in files:
            if src_rel == ".persistent-mode/INSTALLED.json":
                continue
            body_text = generated.get(src_rel) if src_rel in generated else (REPO / src_rel).read_text()
            emit(f"{tool}/{dest_rel}", body_text)

    shipped = set(generated)

    shipped |= {f"install/{dest}" for dest in
               [f"home/{s_}" for _, s_ in PAYLOAD_FILES] + [f"project/{s_}" for _, s_ in PROJECT_FILES]}
    shipped |= {f"install/{tool}/{dest}" for tool, files in INSTALL_FILES.items() for _, dest in files}
    shipped |= {"install/project/.persistent-mode/ROOT", "install/project/.persistent-mode/INSTALLED.json"}
    for top in ["home", "project", *INSTALL_FILES]:
        base = REPO / "install" / top
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            # Only the hand-written instructions at the top of each folder are protected; everything else in a
            # generated folder must be in the manifest or it is stale and gets removed.
            if not f.is_file() or (f.parent == base and f.name in ("INSTALL.md", "README.md")):
                continue
            if str(f.relative_to(REPO)) not in shipped:
                stale.append(f"removed {f.relative_to(REPO)}")
                if not check:
                    f.unlink()
        if not check:  # drop folders left empty by the prune
            for d in sorted((p for p in base.rglob("*") if p.is_dir()), reverse=True):
                if not any(d.iterdir()):
                    d.rmdir()

    for rel, content in generated.items():
        target = REPO / rel
        if not target.exists() or target.read_text() != content:
            stale.append(rel)
            if not check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)
    return stale


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="verify instead of writing")
    args = ap.parse_args()
    body = SOURCE.read_text()
    stale = []
    for rel in HEADERS:
        path = REPO / rel
        expected = render(rel, body)
        current = path.read_text() if path.exists() else ""
        if current != expected:
            stale.append(rel)
            if not args.check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(expected)
    install_stale = build_install_tree(args.check)
    if args.check:
        for rel in install_stale:
            print(f"out of date: {rel} (run python3 scripts/build_integrations.py)")
        for rel in stale:
            print(f"out of date: {rel} (run python3 scripts/build_integrations.py)")
        print(f"{len(HEADERS) - len(stale)}/{len(HEADERS)} generated files match prompts/portable.md")
        print(f"{'install tree matches' if not install_stale else str(len(install_stale)) + ' install file(s) out of date'}")
        return 1 if (stale or install_stale) else 0
    print(f"wrote {len(HEADERS) - len(stale)} file(s); {len(stale)} were out of date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
