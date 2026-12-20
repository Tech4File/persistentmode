# Updating an installed project

Two ways, depending on whether you want to run a command. Both end the same: new rules, your work untouched.

## The rule that never changes

| Never overwritten | Overwritten without asking |
|---|---|
| `.persistent-mode/STATE.md` (the agent's memory) | `AGENTS.md`, the mode files, the rule files |
| `TASKS.md` (your goal) | playbooks and prompts |
| `.persistent-mode/VERIFY_CMD` (your check) | `run_loop.py` |
| `.persistent-mode/PLAYBOOK` (your choice) | |
| `VERIFY.log`, `STATUS`, `ACTIVE`, `STOP` | |

If you edited a rule file yourself, an update does **not** overwrite it. It writes the new version next to
yours as `<name>.new` and tells you, so you can diff and merge. That is true on every later run too: once a file
is yours, it stays yours until you move the `.new` over it.

## Way 1 — no commands (Zoo Code, the normal case)

1. Download the new version of this repo.
2. **Re-import the two mode files**: Modes view → **Import Mode** → `persistent-builder.yaml` → **Project**
   (re-importing the same slug replaces the mode and its rules; no duplicates).
3. Repeat with `persistent-director.yaml`.
4. Copy these from the new `install/zoo-code/` over the old ones: `AGENTS.md`, and the
   `.persistent-mode/playbooks/`, `.persistent-mode/prompts/`, `.persistent-mode/loop/` folders.
5. **Do not copy** `.persistent-mode/STATE.md`, `VERIFY_CMD`, `PLAYBOOK` or `TASKS.md`. Those are yours.
6. Copy `.persistent-mode/INSTALLED.json` so the next update knows the version.

Check what you are on: ask the mode *"read the first line of AGENTS.md"* — it ends with the version.

## Way 2 — one command (any tool)

```bash
python3 scripts/upgrade.py /path/to/your/project --dry-run      # see what would happen
python3 scripts/upgrade.py /path/to/your/project                # do it
```

Output is a plain sentence: `added 0, updated 4, already current 11, your files kept 2, conflicts 1`.

- `conflicts N` means you edited N rule files: each was written as `<name>.new` beside it. Exit code 1, nothing
  lost.
- It auto-detects the tool from the files present, or pass `--target zoo-code` (or `cline`, `kilo`,
  `claude-code`, `cursor`, `copilot`, `gemini`, `devin`, `antigravity`).
- `--record-only` just stamps the version, for an install you copied by hand.

## Why this exists

A rules file that silently drifts from the tool it targets is how a project dies: someone upgrades the mode,
forgets the playbooks, and the loop starts improvising. So version, manifest and upgrade are one mechanism, and
`tests/test_upgrade.py` runs the real thing: it edits a rule in a scratch install, upgrades three times, and
fails if the edit or the memory file ever disappears.
