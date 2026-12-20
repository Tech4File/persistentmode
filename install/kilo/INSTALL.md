# kilo

## Kilo Code — a real agent, with permissions

1. `python3 install.py --tool kilo`
2. Kilo's agent picker → **Persistent Builder** (read, edit, command), **Persistent Booster** (same access, adds
   the bounded refinement loop) or **Persistent Director** (read only — enforced by `permission:` denials, not by
   good manners).

Files: `.kilo/agents/persistent-{builder,booster,director}.md`, `.kilo/rules/persistent-mode.md`.

## The install, in three parts

| Part | Where | Once or per project |
|---|---|---|
| payload (playbooks, prompts, loop) | `<project>/.persistent-mode/` | per project, ~90 KB, self-contained |
| or the shared payload | `~/.persistent-mode/` | once per machine, if you prefer one copy |
| this tool's rules | see below | per project, or global if the tool allows |

```bash
python3 install.py --home                              # optional: one shared payload
python3 install.py --project ~/code/my-app --tool kilo
python3 install.py --project ~/code/my-app --check
```

Nothing is written to your repository root: no `AGENTS.md`, no `TASKS.md`, no rules next to your source. The
project folder writes its own `.gitignore` (`*`), so git never sees the job.
