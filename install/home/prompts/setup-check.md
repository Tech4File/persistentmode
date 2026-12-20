# Setup check — the one thing to run when you are not sure it is installed


When the user asks *"check my setup"*, *"is this installed right"*, or sends you here, this is a **conversation**,
not a round: no code changes, no state file writes. Report a table, nothing else.

## What to look for

Read the file list with your file-reading tool, then fill this in. Say MISSING plainly; do not soften it.

| File | Where it must be | Needed for | If missing |
|---|---|---|---|
| mode | `.roomodes` (project) or `custom_modes.yaml` (global) | selecting Persistent Builder / Director | you are not in the mode at all |
| mode rules | `.roo/rules-persistent-builder/auto-continue.md` | the round protocol, the follow-up question | the mode falls back to its inline instructions only |
| mode rules | `.roo/rules-persistent-director/director.md` | the Director's ANALYSIS/VERDICT/NEXT_PROMPT format | the Director improvises |
| `AGENTS.md` | project root | shared rules, loaded in **every** mode | the rules vanish when you switch to Code mode |
| `.persistent-mode/TASKS.md` | project root | the goal and acceptance criteria | there is nothing to work toward; stop and ask |
| `.persistent-mode/GATES` | inside `.persistent-mode/` | the checks that define done | falls back to `VERIFY_CMD`, and "done" gets weaker |
| `.persistent-mode/VERIFY_CMD` | inside `.persistent-mode/` | the single check, when GATES is empty | no check at all: done rests on the agent's word |
| `.persistent-mode/STATE.md` | inside `.persistent-mode/` | the memory between rounds | it will create one; earlier progress is lost |
| `.persistent-mode/PLAYBOOK` | inside `.persistent-mode/` | which domain playbook to read | defaults to `generic` |
| `.persistent-mode/playbooks/*.md` | inside `.persistent-mode/playbooks/` | the depth ladder for this kind of project | rounds get shallower |
| `.persistent-mode/prompts/think.md` | inside `.persistent-mode/prompts/` | the six questions when it stalls | a short built-in version is used |
| `.persistent-mode/BACKLOG.md` | inside `.persistent-mode/` | where out-of-scope ideas go instead of being built | it may write the file itself; scope discipline drops |
| `.persistent-mode/INSTALLED.json` | inside `.persistent-mode/` | letting an upgrade tell your files from ours | updates get more cautious, nothing breaks |

## What to say

1. One line: **"Installed:"** how many of the required files are present, e.g. "9 of 13".
2. The table above, with `OK` / `MISSING` per row. Group by where the file goes.
3. The **one** most important thing to fix next, and the exact path it goes to. Not a list of everything.
4. Say which version the rules are: the first line of `AGENTS.md` if it is there, else "unknown".

Never edit anything during a setup check. If a file is missing, name it; the user copies it.
