# portable

## Any other agent, sandbox or chat window

No files. Paste `persistent-mode.prompt.md` as the system prompt or the first message, then work in rounds. The
same files apply if the agent can read them: `.persistent-mode/TASKS.md` for the goal, `.persistent-mode/STATE.md`
for the memory.

## The install, in three parts

| Part | Where | Once or per project |
|---|---|---|
| payload (playbooks, prompts, loop) | `~/.persistent-mode/` | **once per machine** |
| the job (task, gates, memory) | `<project>/.persistent-mode/` | per project |
| this tool's rules | see below | per project, or global if the tool allows |

```bash
python3 install.py --project ~/code/my-app        # the folder, nothing else
```

Nothing is written to your repository root: no `AGENTS.md`, no `TASKS.md`, no rules next to your source. The
project folder writes its own `.gitignore` (`*`), so git never sees the job.
