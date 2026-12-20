# claude-code

## Claude Code — skill plus Stop hook

1. `python3 install.py --tool claude-code`
2. Merge `.claude/settings.json` with your existing one (do not replace it: the hook is one entry).
3. The skill runs per round; the Stop hook is what continues without you. A second skill,
   `.claude/skills/persistent-booster/SKILL.md`, is the build-then-refine pass for 3D/art/code work.
4. `CLAUDE.md` is this tool's native file. If you already have one, **append** the rules instead of replacing it —
   or import `persistent-mode.prompt.md` from the portable folder as a skill body.

Files: `CLAUDE.md`, `.claude/skills/persistent-mode/SKILL.md`, `.claude/hooks/persistent_stop_hook.py`,
`.claude/settings.json`.

## The install, in three parts

| Part | Where | Once or per project |
|---|---|---|
| payload (playbooks, prompts, loop) | `<project>/.persistent-mode/` | per project, ~90 KB, self-contained |
| or the shared payload | `~/.persistent-mode/` | once per machine, if you prefer one copy |
| this tool's rules | see below | per project, or global if the tool allows |

```bash
python3 install.py --home                              # optional: one shared payload
python3 install.py --project ~/code/my-app --tool claude-code
python3 install.py --project ~/code/my-app --check
```

Nothing is written to your repository root: no `AGENTS.md`, no `TASKS.md`, no rules next to your source. The
project folder writes its own `.gitignore` (`*`), so git never sees the job.
