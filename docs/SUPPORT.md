# What each tool can actually do (support levels)

The question that matters is not "does it install" but "which of the three promises survive":

1. **A thing you switch to** — a mode, preset or named command, not a prompt you paste every time.
2. **A Director that cannot touch code** — enforced by the tool, not by the model's goodwill.
3. **A loop that continues without you typing** — some timer, hook or scheduler.

| Tool | Installed by | Switch to | Director locked | Continues alone | Level |
|---|---|---|---|---|---|
| **Zoo Code** | **Import Mode** (map file → dialog → Project/Global) | custom mode | **yes**, `groups: ["read"]` | **yes**, auto-approve answers the follow-up question | **A** |
| **Kilo Code** | copy folder | custom agent (`.kilo/agents/`) | **yes**, `permission:` deny rules | partial (follow-up question, no timer) | A− |
| **Claude Code** | copy folder + merge hook | skill + `/` command | no (`--disallowedTools` per run) | **yes**, Stop hook | B+ |
| **Antigravity** | copy folder | workflow + skill | no | no | B |
| **Cursor** | copy folder | rule (always on) | no | no | C |
| **GitHub Copilot** | copy folder | instruction file | no | no | C |
| **Gemini CLI** | copy folder + setting | instruction file | no | no | C |
| **Devin / Windsurf** | copy folder | rule file | no | no | C |
| **Cline** | copy folder (**no import exists**) | built-in Plan and Act, plus `/` workflows | **Plan mode only**, and it is Cline's mode, not ours | no | **C** |
| **Any agent / sandbox** | paste one prompt | prompt | no | no | C |

"Level" is about the three promises, not about how good the tool is. Zoo is the only one where all three hold,
which is why the README starts there.

## Cline, specifically

Cline is supported and useful, but **do not sell it as an import or as a mode**. The facts:

- **No custom modes and no import/export.** Cline has no equivalent of Zoo's Modes view. There is no file to
  upload. Setup is copying files into `.clinerules/` — that is the whole mechanism, and it is why nothing in the
  Cline panel looks like Zoo.
- **Rules** live in `.clinerules/` (or `.cline/rules/`); global rules in `~/Documents/Cline/Rules`
  (`Documents\Cline\Rules` on Windows). Cline also picks up `AGENTS.md` in the project root.
- **Skills are experimental**: `Settings → Features → Enable Skills`, then `.cline/skills/<name>/SKILL.md`. If the
  flag is off, the skill file sits there inert and nothing tells you.
- **Workflows** are the closest thing to "a mode you switch to": `.clinerules/workflows/<name>.md`, run by typing
  `/name.md`. The VS Code extension reads only that path.
- **The read-only planner is Cline's own Plan mode**, which cannot edit files or run commands. It is a good
  substitute, but it is not our Director: it does not load our Director prompt, and nothing stops you from
  editing in Plan mode by switching to Act mid-thought.
- **No timed auto-continue.** Either you type `continue`, or you run `run_loop.py` in a terminal, which is the
  exact thing a non-CLI user wanted to avoid.

So Cline is the "works with what the tool gives you" tier. Nothing in it is faked: the rules load, the skill
loads, the workflows run. But three of the selling points shrink to one.

## How this file is kept honest

Every install folder must appear in the table above, and the claims that can be checked are checked by
`tests/test_install_package.py`: the Cline folder must contain both workflows and the skill, the Zoo folder must
contain the import YAMLs, and no `INSTALL.md` may claim an import for a tool that has none.

## Folder names

Each row above is a folder under `install/`, one per tool:

| Folder | Tool |
|---|---|
| `install/zoo-code/` | Zoo Code (the only import) |
| `install/kilo/` | Kilo Code |
| `install/claude-code/` | Claude Code |
| `install/antigravity/` | Antigravity |
| `install/cursor/` | Cursor |
| `install/copilot/` | GitHub Copilot / VS Code chat |
| `install/gemini/` | Gemini CLI |
| `install/devin/` | Devin Desktop / Windsurf |
| `install/cline/` | Cline |
| `install/portable/` | any agent, sandbox or chat window |
