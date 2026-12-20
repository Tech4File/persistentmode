# zoo-code

## Zoo Code — the modes install themselves

```bash
python3 install.py --project ~/code/my-app --tool zoo-code
```

That writes three things: `.persistent-mode/` (the job), `.roo/` (the rules Zoo reads) and `.roomodes` (the mode
list). Open the project in Zoo and **Persistent Builder** and **Persistent Director** are already in the mode
dropdown. No Import dialog, no YAML by hand.

`.roomodes` is merged by slug, so any modes you already defined there stay exactly as they are. If your `.roomodes`
was YAML rather than JSON, the installer will not rewrite it: it leaves `.roomodes.new` beside it for you to merge.

Verify any time:

```bash
python3 install.py --project ~/code/my-app --check     # reports whether both modes are selectable
```

### Optional: Global scope instead

If you want the modes in *every* project without a `.roomodes` in each one, import them once through the UI —
Modes view → **Import Mode** (upload icon) → `import/persistent-builder.yaml` → **Global**, then the same for
`import/persistent-director.yaml`. Global keeps everything in `~/.roo/`. Then install a project with no tool files:

```bash
python3 install.py --project ~/code/my-app      # only .persistent-mode/
```

A project `.roomodes` overrides a global mode with the same slug, so the two paths never fight.

Then: open the project, pick **Persistent Builder**, and send
*Read .persistent-mode/TASKS.md and do one round.* Turn on Auto-Approve → follow-up questions (30 s) so rounds
continue by themselves, and set Max Requests / Max Cost before you walk away.

## The install, in three parts

| Part | Where | Once or per project |
|---|---|---|
| payload (playbooks, prompts, loop) | `<project>/.persistent-mode/` | per project, ~90 KB, self-contained |
| or the shared payload | `~/.persistent-mode/` | once per machine, if you prefer one copy |
| this tool's rules | see below | per project, or global if the tool allows |

```bash
python3 install.py --home                              # optional: one shared payload
python3 install.py --project ~/code/my-app --tool zoo-code
python3 install.py --project ~/code/my-app --check
```

Nothing is written to your repository root: no `AGENTS.md`, no `TASKS.md`, no rules next to your source. The only
root file is `.roomodes` (Zoo's own config, and only with `--tool zoo-code`). The job folder writes its own
`.gitignore` (`*`), so git never sees the job.
