#!/usr/bin/env python3
"""Audit that every target actually carries the current rules.

The rules live in several places by necessity (a Zoo mode, a Kilo agent, a Cline skill, an Antigravity
workflow, a Claude skill). Every improvement has to land in all of them or a target silently rots. This
script installs each target into a temp folder and checks the installed text against a rule matrix.

    python3 scripts/audit.py            # human table, exit 1 if anything is missing
    python3 scripts/audit.py --json     # machine output
    python3 scripts/audit.py --src      # audit the sources instead of a temp install
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
TARGETS = ["claude-code", "cline", "kilo", "zoo-code", "antigravity", "cursor", "copilot", "gemini", "devin"]

# key: (regex, plain-English requirement, which role needs it)
# Each target must actually install its own files. A target that installs nothing is not "clean", it is absent.
EXPECTED = {
    "claude-code": [".claude/skills/persistent-mode/SKILL.md", ".claude/skills/persistent-booster/SKILL.md",
                    ".claude/hooks/persistent_stop_hook.py", "CLAUDE.md"],
    "cline": [".clinerules/persistent-mode.md", ".cline/skills/persistent-mode/SKILL.md",
              ".clinerules/workflows/persistent-booster.md"],
    "kilo": [".kilo/rules/persistent-mode.md", ".kilo/agents/persistent-builder.md",
             ".kilo/agents/persistent-director.md", ".kilo/agents/persistent-booster.md"],
    "zoo-code": [".roomodes", ".roo/rules-persistent-builder/auto-continue.md",
                 ".roo/rules-persistent-director/director.md",
                 ".roo/rules-persistent-booster/booster.md"],
    "antigravity": [".agents/skills/persistent-mode/SKILL.md", ".agents/workflows/persistent-mode.md",
                    ".agents/workflows/persistent-director.md",
                    ".agents/workflows/persistent-booster.md"],
    "cursor": [".cursor/rules/persistent-mode.mdc"],
    "copilot": [".github/copilot-instructions.md"],
    "gemini": ["GEMINI.md", ".gemini/settings.json"],
    "devin": [".devin/rules/persistent-mode.md", ".windsurf/rules/persistent-mode.md"],
}

# The rule files a tool actually injects in a round. Each one is checked on its own, not just via AGENTS.md,
# because a mode can be selected without the repository rules being in context.
ROLE_FILES = {
    "claude-code": ["CLAUDE.md", ".claude/skills/persistent-mode/SKILL.md"],
    "cline": [".clinerules/persistent-mode.md", ".cline/skills/persistent-mode/SKILL.md",
              ".clinerules/workflows/persistent-booster.md"],
    "kilo": [".kilo/agents/persistent-builder.md", ".kilo/rules/persistent-mode.md"],
    "zoo-code": [".roo/rules-persistent-builder/auto-continue.md",
                 ".roo/rules-persistent-director/director.md"],
    "antigravity": [".agents/workflows/persistent-mode.md", ".agents/skills/persistent-mode/SKILL.md"],
    "cursor": [".cursor/rules/persistent-mode.mdc"],
    "copilot": [".github/copilot-instructions.md"],
    "gemini": ["GEMINI.md"],
    "devin": [".devin/rules/persistent-mode.md"],
}
CORE_BUILDER = ["state_file", "hidden_folder", "playbook", "verify_log", "api_errors", "no_weaken_tests",
                "done_needs_proof", "intent_not_keywords", "conversation_stop", "cwd_guard", "job_discovery",
                "no_mode_switch", "no_permission", "no_project_scan", "env_not_task", "no_replan_loop", "scope_folder", "user_first",
                "add_nothing"]

RULES = {
    "intent_not_keywords": (r"read the message for intent, not for keywords|asks for work, or it does not",
                           "classifies intent instead of matching keywords", "both"),
    "conversation_stop": (r"greeting is fuel",
                          "treats a greeting as fuel, never as a task", "both"),
    "env_not_task":      (r"environment details (are|is) context, not a task|context, never a task",
                          "treats open tabs / file lists as context, not as a task", "both"),
    "no_replan_loop":    (r"decide once and act|never read the same file twice",
                          "decides and acts instead of re-planning in circles", "both"),
    "scope_folder":      (r"touch only those|read nothing outside|only the thing you were asked to build",
                          "stays inside the folder or files the user named", "both"),
    "no_project_scan":   (r"never scan the project|no tour of the\s+project|not licence to walk into the",
                          "does not tour or scan the repository on its own", "both"),
    "cwd_guard":         (r"say so in one line and stop",
                          "stops instead of reading files outside the project it was opened in", "both"),
    "job_discovery":     (r"maxdepth 3",
                          "finds the job folder inside a workspace that holds several projects", "both"),
    "no_mode_switch":    (r"never switch modes?|no mode switching", "does not ask the user to switch modes", "both"),
    "no_permission":     (r"never ask permission|no permission asking", "does its work instead of asking permission first", "both"),
    "no_user_question":  (r"never ask the user a question",
                          "the director plans instead of interrogating the user", "director"),
    "user_first":        (r"their instructions win|user's message is the spec",
                          "the user's instruction outranks the mode's own habits", "both"),
    "add_nothing":       (r"add nothing they (did not|didn't) ask|nothing they did not ask for",
                          "does not invent work beyond the request", "both"),
    "idle_gate":         (r"asks for work, or it does not|greeting is fuel|does not ask for work",
                          "waits for a work request instead of acting on any message", "both"),
    "think_stage":       (r"think (first|before|stage)|\bhypothes[ie]s\b", "thinks before it edits", "both"),
    "gates_ladder":      (r"\bGATES\b|gate ladder", "runs the whole gate ladder, not one check", "both"),
    "scope_guard":       (r"scope guard|\bBACKLOG\b", "keeps to the task and parks ideas in the backlog", "both"),
    "state_file":        (r"STATE\.md", "reads and updates the memory file", "both"),
    "hidden_folder":     (r"\.persistent-mode", "uses the hidden state folder", "both"),
    "playbook":          (r"playbook", "uses the domain playbook", "both"),
    "verify_log":        (r"VERIFY\.log", "writes/reads the real verify output", "both"),
    "no_paste":          (r"(find|get|read).{0,30}(VERIFY\.log|itself)|never ask the user|not paste|nobody paste|without asking",
                          "never asks a human to relay test output", "builder"),
    "one_step":          (r"one (highest-value |small |focused )?step|one round|single highest-value", "one focused step per round", "builder"),
    "done_needs_proof":  (r"verified|verification passes|verify.{0,25}pass", "done requires a passing check", "builder"),
    "no_weaken_tests":   (r"weaken|\bdelete\b.{0,40}test|not delete", "forbids weakening tests", "builder"),
    "api_errors":        (r"rate limit|429|retry|api error", "handles rate limits and API errors", "both"),
    "stop_when_stuck":   (r"BLOCKED|blocked|stop", "knows how to stop honestly", "builder"),
    "analyse_first":     (r"ANALYSIS|analyse|analyze", "analyses the real state before planning", "director"),
    "verdict_format":    (r"VERDICT", "replies in the VERDICT/NEXT_PROMPT format", "director"),
    "read_only":         (r"do not edit|never edit|read-only|edit: deny|cannot edit", "cannot edit files", "director"),
    "stale_state":       (r"proves nothing|stale state",
                          "checks the artifact exists instead of trusting a finished mark in TASKS.md", "both"),
    "use_your_tools":    (r"verify with them|instead of asking a human to look|screenshot is a measurement",
                          "verifies with the browser/preview/MCP it was given instead of asking the user to look", "both"),
    "tools_not_task":    (r"not a licence|is not a licence|never install or upgrade",
                          "does not turn a handy tool into browsing, downloads or installs", "both"),
}


# The booster mode is a refinement loop on top of the builder, and its file has to stay small: it is the
# expensive mode, and 14 KB of rules is what made the cheap ones ignore the user.
BOOSTER_RULES = {
    "refine_loop":      r"weakest (thing|single dimension)|name the (single )?weakest",
    "round_cap":        r"3 refine rounds|cap 3 rounds",
    "measure_again":    r"re-measure|measure before -> after|same command",
    "stop_rules":       r"stop (the loop )?the moment|stop the moment any of these is true",
    "no_shape_change":  r"no new dependency|renam(e|ing)|restructur",
    "report_once":      r"3-6 lines|three to six lines",
    "round_zero":       r"round 0 is exactly|round 0 is the",
}
BOOSTER_FILE = ".roo/rules-persistent-booster/booster.md"


def check_booster(text: str) -> dict:
    import re
    normalised = " ".join(text.split())
    return {k: k for k, pat in BOOSTER_RULES.items() if not re.search(pat, normalised, re.I)}


def check_text(text: str, role: str = "both") -> dict:
    """Which rules are missing from one piece of rule text. Shared by the source and install audits."""
    import re
    normalised = " ".join(text.split())
    missing = {}
    for key, (pattern, label, needed) in RULES.items():
        if needed not in (role, "both"):
            continue
        if not re.search(pattern, normalised, re.I):
            missing[key] = label
    return missing


def corpus(folder: pathlib.Path) -> str:
    """All rule text a target installs, skipping logs, checkpoints and bytecode."""
    skip = {"logs", "checkpoints", "__pycache__", "node_modules"}
    chunks = []
    for p in folder.rglob("*"):
        if not p.is_file() or p.suffix in {".pyc", ".log"}:
            continue
        if skip & set(p.parts):
            continue
        try:
            chunks.append(p.read_text())
        except (UnicodeDecodeError, OSError):
            continue
    # Collapse whitespace: rules are prose and line-wrap differently in every file.
    return " ".join("\n".join(chunks).split())


def audit_target(tool: str, root: pathlib.Path) -> dict:
    dest = root / tool
    res = subprocess.run([sys.executable, str(REPO / "scripts" / "install.py"), "--project", str(dest),
                          "--tool", tool],
                         capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        return {"ok": False, "error": res.stderr.strip()[-300:], "missing": {}}
    import re
    missing = {}
    absent = [f for f in EXPECTED.get(tool, []) if not (dest / f).exists()]
    for f in absent:
        missing[f"file:{f}"] = f"installs {f}"
    # 1. the whole install must cover every rule
    text = corpus(dest)
    for k, (pattern, label, _) in RULES.items():
        if not re.search(pattern, text, re.I):
            missing[k] = label
    # 2. and each rule file the tool injects must carry the core rules itself
    booster = dest / BOOSTER_FILE
    if booster.exists():
        for k in check_booster(booster.read_text()):
            missing[f"{BOOSTER_FILE}:{k}"] = f"the booster rule file is missing: {k}"
    for rel in ROLE_FILES.get(tool, []):
        f = dest / rel
        if not f.exists():
            continue
        content = " ".join(f.read_text().split())
        if "booster" in rel:      # the booster file is deliberately lean: invariants + its own bounded loop
            shared = [k for k in ("user_first", "scope_folder", "add_nothing", "stale_state", "conversation_stop",
                                  "use_your_tools", "tools_not_task")
                      if not re.search(RULES[k][0], content, re.I)]
            for k in shared:
                missing[f"{rel}:{k}"] = f"{rel} is missing: {RULES[k][1]}"
            for k in check_booster(content):
                missing[f"{rel}:{k}"] = f"{rel} is missing: {k}"
            continue
        for k in CORE_BUILDER:
            pattern, label, needed = RULES[k]
            if needed == "director":
                continue
            if not re.search(pattern, content, re.I):
                missing[f"{rel}:{k}"] = f"{rel} is missing: {label}"
    return {"ok": not missing, "error": "", "missing": missing}


def audit_sources() -> dict:
    """The same matrix against the repo's own sources, so drift is caught before any install."""
    import re
    files = {
        "AGENTS.md": REPO / "AGENTS.md",
        "prompts/continue.md": REPO / "prompts" / "continue.md",
        "prompts/director.md": REPO / "prompts" / "director.md",
        "skills/persistent-mode/SKILL.md": REPO / "skills/persistent-mode/SKILL.md",
        "integrations/cline/skills/persistent-mode/SKILL.md": REPO / "integrations/cline/skills/persistent-mode/SKILL.md",
        "integrations/kilo/builder.body.md": REPO / "integrations/kilo/builder.body.md",
        "integrations/zoo-roo/rules-persistent-builder/auto-continue.md":
            REPO / "integrations/zoo-roo/rules-persistent-builder/auto-continue.md",
        "integrations/zoo-roo/roomodes.json": REPO / "integrations/zoo-roo/roomodes.json",
        "integrations/antigravity/workflow.md": REPO / "integrations/antigravity/workflow.md",
        "integrations/antigravity/director-workflow.md": REPO / "integrations/antigravity/director-workflow.md",
        "integrations/cursor/persistent-mode.mdc": REPO / "integrations/cursor/persistent-mode.mdc",
        "integrations/copilot/copilot-instructions.md": REPO / "integrations/copilot/copilot-instructions.md",
        "integrations/devin/rules.md": REPO / "integrations/devin/rules.md",
        "integrations/gemini/GEMINI.md": REPO / "integrations/gemini/GEMINI.md",
        "prompts/booster.md": REPO / "prompts" / "booster.md",
    }
    results = {}
    for name, path in files.items():
        if not path.exists():
            results[name] = {"ok": False, "error": "missing file", "missing": {}}
            continue
        text = " ".join(path.read_text().split())
        if "booster" in name:
            # The booster file is deliberately small: the shared invariants it must carry, plus its own loop.
            keys = [k for k in ("user_first", "scope_folder", "add_nothing", "stale_state", "conversation_stop")
                    if not re.search(RULES[k][0], text, re.I)]
            missing = {k: RULES[k][1] for k in keys}
            missing.update({f"booster:{k}": f"the booster loop is missing: {k}" for k in check_booster(text)})
            results[name] = {"ok": not missing, "error": "", "missing": missing}
            continue
        role = "director" if "director" in name.lower() else "builder"
        missing = {k: label for k, (pattern, label, needed) in RULES.items()
                   if needed in (role, "both") and not re.search(pattern, text, re.I)}
        results[name] = {"ok": not missing, "error": "", "missing": missing}
    return results


def matrix() -> int:
    """One row per rule, one column per target: which rules reach which tools. The answer to 'does it apply everywhere?'"""
    import re
    root = pathlib.Path(tempfile.mkdtemp())
    corpora = {}
    try:
        for tool in TARGETS:
            dest = root / tool
            subprocess.run([sys.executable, str(REPO / "scripts" / "install.py"), "--project", str(dest),
                            "--tool", tool], capture_output=True, text=True, timeout=120)
            corpora[tool] = corpus(dest) if dest.exists() else ""
    finally:
        shutil.rmtree(root, ignore_errors=True)
    short = {t: t[:6] for t in TARGETS}
    print("rule".ljust(20) + " ".join(short[t].ljust(7) for t in TARGETS))
    gaps = 0
    for key, (pattern, _label, _role) in RULES.items():
        row = []
        for t in TARGETS:
            ok = bool(re.search(pattern, corpora[t], re.I))
            gaps += 0 if ok else 1
            row.append(("yes" if ok else "NO").ljust(7))
        print(key.ljust(20) + " ".join(row))
    print(f"\n{len(RULES)} rules x {len(TARGETS)} targets, {gaps} gap(s)")
    return 0 if not gaps else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--src", action="store_true", help="audit repository sources instead of a temp install")
    ap.add_argument("--matrix", action="store_true", help="rule x target grid: which rules reach which tools")
    args = ap.parse_args()

    if args.matrix:
        return matrix()

    if args.src:
        results = audit_sources()
        scope = "sources"
    else:
        root = pathlib.Path(tempfile.mkdtemp())
        try:
            results = {tool: audit_target(tool, root) for tool in TARGETS}
        finally:
            shutil.rmtree(root, ignore_errors=True)
        scope = "installed targets"

    failures = {k: v for k, v in results.items() if not v["ok"]}
    if args.json:
        print(json.dumps({"scope": scope, "results": results}, indent=2))
    else:
        print(f"Auditing {len(results)} {scope} against {len(RULES)} rules\n")
        for name, res in results.items():
            status = "OK  " if res["ok"] else "GAP "
            print(f"{status} {name}")
            if res.get("error"):
                print(f"       error: {res['error']}")
            for key, label in res["missing"].items():
                print(f"       missing: {label}  [{key}]")
        print()
        total = sum(len(v["missing"]) for v in results.values())
        print(f"{len(results) - len(failures)}/{len(results)} clean, {total} gap(s)")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
