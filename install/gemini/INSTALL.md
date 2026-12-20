# gemini

## Gemini CLI — one setting matters

1. `python3 install.py --tool gemini`
2. `GEMINI.md` is read by default. The bundled `.gemini/settings.json` adds `AGENTS.md` to `context.fileName` —
   merge it with yours rather than replacing it.

Files: `GEMINI.md`, `.gemini/settings.json`. No modes, no auto-continue.

## The install, in three parts

| Part | Where | Once or per project |
|---|---|---|
| payload (playbooks, prompts, loop) | `<project>/.persistent-mode/` | per project, ~90 KB, self-contained |
| or the shared payload | `~/.persistent-mode/` | once per machine, if you prefer one copy |
| this tool's rules | see below | per project, or global if the tool allows |

```bash
python3 install.py --home                              # optional: one shared payload
python3 install.py --project ~/code/my-app --tool gemini
python3 install.py --project ~/code/my-app --check
```

Nothing is written to your repository root: no `AGENTS.md`, no `TASKS.md`, no rules next to your source. The
project folder writes its own `.gitignore` (`*`), so git never sees the job.
