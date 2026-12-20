# cline

## Cline — copy the rules, enable skills

**Cline has no custom modes and no import.** Setup is copying files.

Workflows after install: `.clinerules/workflows/persistent-round.md` (Act mode, one round),
`persistent-booster.md` (build, then refine up to 3 rounds), `persistent-director.md` (Plan mode, no edits).

1. `python3 install.py --tool cline`
2. **Settings → Features → Enable Skills** (skills are experimental; off by default, and the file does nothing
   until you turn them on).
3. Act mode + `/persistent-round.md` = one round. Plan mode + `/persistent-director.md` = a Director pass.
4. No timed auto-continue: type `continue`, or run the loop in a terminal.

Files: `.clinerules/persistent-mode.md`, `.clinerules/workflows/`, `.cline/skills/persistent-mode/SKILL.md`.
Global rules alternative: `~/Documents/Cline/Rules`.

## The install, in three parts

| Part | Where | Once or per project |
|---|---|---|
| payload (playbooks, prompts, loop) | `<project>/.persistent-mode/` | per project, ~90 KB, self-contained |
| or the shared payload | `~/.persistent-mode/` | once per machine, if you prefer one copy |
| this tool's rules | see below | per project, or global if the tool allows |

```bash
python3 install.py --home                              # optional: one shared payload
python3 install.py --project ~/code/my-app --tool cline
python3 install.py --project ~/code/my-app --check
```

Nothing is written to your repository root: no `AGENTS.md`, no `TASKS.md`, no rules next to your source. The
project folder writes its own `.gitignore` (`*`), so git never sees the job.
