# cursor

## Cursor — a rule, always on

1. `python3 install.py --tool cursor`
2. Nothing else: the rule is `alwaysApply: true`. `.mdc` is required; a plain `.md` is ignored by Cursor.

File: `.cursor/rules/persistent-mode.mdc`. No modes, no locked Director, no auto-continue — Cursor has none of
those; the rule is what it is.

## The install, in three parts

| Part | Where | Once or per project |
|---|---|---|
| payload (playbooks, prompts, loop) | `<project>/.persistent-mode/` | per project, ~90 KB, self-contained |
| or the shared payload | `~/.persistent-mode/` | once per machine, if you prefer one copy |
| this tool's rules | see below | per project, or global if the tool allows |

```bash
python3 install.py --home                              # optional: one shared payload
python3 install.py --project ~/code/my-app --tool cursor
python3 install.py --project ~/code/my-app --check
```

Nothing is written to your repository root: no `AGENTS.md`, no `TASKS.md`, no rules next to your source. The
project folder writes its own `.gitignore` (`*`), so git never sees the job.
