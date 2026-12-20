# Install

## One command

```bash
python3 install.py                        # into the current directory
python3 install.py --project ~/code/app --tool zoo-code
python3 install.py --check                # what is missing
python3 install.py --update               # refresh the payload, keep your files
python3 install.py --self-test            # prove it works on this machine
```

It writes one hidden folder into your project and the rule files your tool reads, then prints a checklist.
Nothing goes in your project root: no `AGENTS.md` (that file is yours), no `TASKS.md`, no docs.

## The download

```bash
python3 scripts/package.py      # -> release/persistent-mode-<version>.zip
```

One zip, one folder inside it, one README:

```
persistent-mode-<version>/
├── README.md          the only thing to read
├── install.py         the installer, works on Windows/macOS/Linux, no dependencies
├── .persistent-mode/  the ready folder (payload + state files, self-contained)
├── tool-files/        one folder per tool, paths already correct
└── import/            the two Zoo mode YAMLs
```

## What lands in a project

```
.persistent-mode/.gitignore    "*"  → git never sees this folder
.persistent-mode/TASKS.md      your goal and the criteria that can be checked
.persistent-mode/GATES         one check per line, cheapest first
.persistent-mode/PLAYBOOK      one line: web-app | browser-3d-game | cli-tool | generic
.persistent-mode/STATE.md      the agent's memory
.persistent-mode/BACKLOG.md    ideas parked, unbuilt
.persistent-mode/prompts/      think, director, continue, audit, setup-check, portable
.persistent-mode/playbooks/    the depth ladder per project type
.persistent-mode/loop/         the optional terminal loop
```

About 90 KB. Self-contained: no second install, no pointer file.

## Per tool

| Tool | Command | Where its rules land |
|---|---|---|
| Zoo Code | `--tool zoo-code` | `.roo/rules*` (or import the YAMLs **Globally** and skip this) |
| Kilo Code | `--tool kilo` | `.kilo/agents/`, `.kilo/rules/` |
| Cline | `--tool cline` | `.clinerules/`, `.clinerules/workflows/`, `.cline/skills/` |
| Claude Code | `--tool claude-code` | `CLAUDE.md`, `.claude/` |
| Cursor | `--tool cursor` | `.cursor/rules/persistent-mode.mdc` |
| Copilot | `--tool copilot` | `.github/copilot-instructions.md` |
| Gemini CLI | `--tool gemini` | `GEMINI.md`, `.gemini/settings.json` |
| Devin / Windsurf | `--tool devin` | `.devin/rules/`, `.windsurf/rules/` |
| Antigravity | `--tool antigravity` | `.agents/workflows/`, `.agents/skills/` |
| anything else | — | paste `.persistent-mode/prompts/portable.md` |

## Before anything: the idle gate

Rules load on every message, so every tool here starts by asking whether your message is work. Say "hi" and you
get a short answer; ask for a round and you get a round.

## More

- Updating, and what is never overwritten: [`UPGRADE.md`](UPGRADE.md)
- Each tool's own page: `install/<tool>/INSTALL.md`
- What each tool genuinely cannot do: [`../docs/SUPPORT.md`](../docs/SUPPORT.md)
