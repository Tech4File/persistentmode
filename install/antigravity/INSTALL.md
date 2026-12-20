# antigravity

## Antigravity — workflows and a skill

1. `python3 install.py --tool antigravity`
2. Run `/persistent-mode` for a round, `/persistent-booster` to build and then refine, `/persistent-director` for a
   planning pass.

Files: `.agents/workflows/`, `.agents/skills/persistent-mode/SKILL.md`.

## The install, in three parts

| Part | Where | Once or per project |
|---|---|---|
| payload (playbooks, prompts, loop) | `<project>/.persistent-mode/` | per project, ~90 KB, self-contained |
| or the shared payload | `~/.persistent-mode/` | once per machine, if you prefer one copy |
| this tool's rules | see below | per project, or global if the tool allows |

```bash
python3 install.py --home                              # optional: one shared payload
python3 install.py --project ~/code/my-app --tool antigravity
python3 install.py --project ~/code/my-app --check
```

Nothing is written to your repository root: no `AGENTS.md`, no `TASKS.md`, no rules next to your source. The
project folder writes its own `.gitignore` (`*`), so git never sees the job.
