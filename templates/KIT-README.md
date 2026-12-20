# persistent mode

A mode for your AI coding agent that keeps working through a real task: one small change per round, a real check
after every round, a memory file so the next round knows where it got to. It plans when it stalls, refuses to
claim "done" while a check fails, and never builds what you did not ask for.

**This folder is the whole product.** No repository, no second download, and nothing is added to your project
root.

---

## Fastest: one command

```bash
python3 install.py                 # installs into the current directory
python3 install.py --project ~/code/my-app --tool zoo-code
python3 install.py --self-test     # proves it works on this machine, in a temp folder
```

It copies one hidden folder into your project, copies the files your tool reads, then prints a checklist and a
verdict. Re-run it any time; it never overwrites your task, gates, memory or backlog.

**One zip, and the helper is inside it.** Nothing else to download. Unzip it in the folder you want the job in —
the folder name is the zip name, so the command is that name:

```bash
unzip persistent-mode-*.zip                          # the zip you downloaded, any version
bash persistent-mode-*/install-persistent-mode.sh    # installs into the folder you are in
rm -rf persistent-mode-*                             # folder and zip are not needed afterwards
```

Removing it again: `python3 <kit>/install.py --uninstall` takes our files and modes out and keeps your
`TASKS.md`/`STATE.md`/`GATES`/`PLAYBOOK`/`BACKLOG.md`; add `--purge` to delete the notes too.

The folder name is the zip name, so the second line is that name and nothing else. There is no project argument to
work out: the project is the folder your terminal is standing in when you run it.

**No terminal?** Copy `payload/` into your project as `.persistent-mode/`, then copy your tool's folder from
`tool-files/` on top. Same result, two drags.

The folder you unzip is a **kit**, not a job: its payload is called `payload/` and only becomes
`.persistent-mode/` when installed. That way unpacking the kit inside a workspace never creates a folder that
looks like an installed project.

## What you get

```
your-project/.persistent-mode/     8 small files + the playbooks, prompts and the optional loop (~190 KB)
   .gitignore                      a single "*", so git cannot see any of it
   TASKS.md                        ← you write this: the goal and checkable criteria
   GATES                           ← you write this: one check per line, cheapest first
   STATE.md                        the agent's memory between rounds
   BACKLOG.md                      ideas parked, unbuilt
```

Nothing else is created: no `AGENTS.md`, no `TASKS.md` in your root, no rules next to your code. The installer
also makes sure git ignores the job: it adds `.persistent-mode/` to your `.gitignore`, or creates that file if your
project has none (`--no-gitignore` if you would rather manage it yourself). This kit folder carries a `.gitignore`
of its own (`*`), so unpacking it inside a repository does not add anything to `git status` either. With
`--tool zoo-code` the two extra paths are `.roo/` and `.roomodes`, which is where Zoo looks for them.

Windows hides dot-folders: **View → Show → Hidden items**. VS Code shows them anyway.

## Then point your agent at it

| Tool | What to do |
|---|---|
| **Zoo Code** | nothing to import: `tool-files/zoo-code/` writes `.roomodes`, so **Persistent Builder**, **Persistent Builder (lite)**, **Persistent Booster** and **Persistent Director** are already in the mode dropdown. `import/` is only for optional **Global** scope |
| **Kilo Code** | nothing to import: `tool-files/kilo/` → pick **Persistent Builder**, **Persistent Booster** or **Persistent Director** |
| **Cline** | `tool-files/cline/` → Settings → Features → **Enable Skills** → run `/persistent-round.md` |
| **Claude Code** | `tool-files/claude-code/` → merge `.claude/settings.json`; the Stop hook continues by itself |
| **Cursor** | `tool-files/cursor/` → always on, nothing else |
| **GitHub Copilot** | `tool-files/copilot/` → restart the chat |
| **Gemini CLI** | `tool-files/gemini/` → nothing else |
| **Devin / Windsurf** | `tool-files/devin/` → nothing else |
| **Antigravity** | `tool-files/antigravity/` → run `/persistent-mode` |
| anything else | paste `.persistent-mode/prompts/portable.md` as its prompt |

Zoo users who would rather not have a `.roomodes` in each repository: run `install.py --project …` without
`--tool`, then **Import Mode** → `import/persistent-builder.yaml`, `persistent-builder-lite.yaml`,
`persistent-booster.yaml`, `persistent-director.yaml` → **Global**.
Global keeps everything in `~/.roo/`, so the project holds only the hidden folder. A project `.roomodes` always
wins over a global mode with the same slug, so pick one per project and stay with it.

## Tested where, exactly

Live model runs have been reported on **Zoo Code** (the community-developed extension, a Roo Code clone). Every other
integration — Kilo, Cline, Claude Code, Antigravity, Cursor, Copilot, Gemini CLI, Devin/Windsurf — is verified
structurally: files placed, rules present, 9/9 targets clean. Platform reports are welcome.

## Status and risk

Early-stage project: rule text and file names change between releases. It does not guarantee the work, it can spend
more tokens than it saves, and a version that improves one model can regress another. Test it on a project you can
`git checkout` away from, with Max Requests/Max Cost set, and report what went wrong — especially if your tool's plain
mode behaved better.

## Modes

| Mode | Size | Use |
|---|---|---|
| Persistent Builder (lite) | ~1.2 KB | free/capable-agnostic baseline; a greeting stays a greeting |
| Persistent Builder | ~16.6 KB | a capable model, a real goal over several rounds |
| Persistent Booster | ~8.2 KB | build your ask, then refine the weakest part for up to 3 rounds |
| Persistent Director | ~15.2 KB | planning between rounds; never edits |

## Browser, preview, MCP

If your IDE lets the agent see a browser, a preview or an MCP server, the rules tell it to **verify with that** instead
of asking you to look — a screenshot is a measurement. They also forbid the opposite: browsing, downloading or
installing anything the task does not need, and installing a dependency or server on its own. Access never widens the
scope you set.

## Open the project folder, not its parent

Best behaviour, by a wide margin: the workspace you open is the project itself.

- the model sees **your files** in the file listing, not a download, an old zip and three sibling projects — so it
  has less to invent
- `.persistent-mode/` is found immediately, with no search and no "which one?" question
- your gates (`npm test`, `tsc`, `pytest`) run from the project root exactly as written
- "read nothing outside this folder" is easy to obey when outside is empty

Open the parent folder and it still works — the job is found up to three levels down — but a bigger listing invites
more initiative and every command needs a path prefix. Keep zips and downloads out of the workspace you open.

## Upgrading

`python3 install.py --update --clean` — refreshes the modes in `.roomodes` and our rule files in place, keeps your
`TASKS.md`/`GATES`/`STATE.md`/`PLAYBOOK`/`BACKLOG.md` untouched, and deletes the `.new`/`.bak` leftovers earlier
versions left behind.

## Your other modes are not touched

`--lite` and the normal install differ only in how much of *our* text goes in. Zoo's built-in modes are never
edited: our modes are added to `.roomodes` beside them, and our rules live in `.roo/rules-persistent-builder/`,
`.roo/rules-persistent-booster/` and `.roo/rules-persistent-director/`, which only that mode reads. `.roo/rules/` — the
one folder Zoo feeds to *every* mode — is deliberately not written (an old copy is removed on install;
`--workspace-rules` brings it back).

## Small or free model? Install the lite mode

```bash
python3 install.py --lite       # one mode, ~200 words of instructions, no .roo/ rule files
python3 install.py --explain    # what each mode feeds the model, in KB
```

The full mode feeds the model ~16.6 KB per message; lite feeds it ~1.2 KB. A small model drowns in the first and
follows the rules instead of your prompt. Same job, same folder, a fourteenth of the text.

## Your prompt first

The mode follows your instruction before its own habits: your files, your folder, your naming, your idea of done.
A request is answered in the reply — no plan, no todo list, no ceremony before the artifact exists. Anything it
notices about the rest of the project goes to `.persistent-mode/BACKLOG.md`, unbuilt.

## One round, then the next rung

The agent does what you asked, proves it with a command, then keeps improving **that artifact** — it never wanders
into the rest of your repository:

`works → survives edges → tested → fails well → measured → pleasant → explained`

One rung per round, each proven by a line in `.persistent-mode/GATES`. When your criteria are met but a rung is
still unmet, it adds the rung as a criterion itself and does it. Anything else it notices goes to
`.persistent-mode/BACKLOG.md`, unbuilt.

## One round

In **Persistent Builder** (Zoo, Kilo) or Act mode (Cline):

> Read .persistent-mode/TASKS.md and do one round.

You should see: it reads the failing check, changes a little, runs your gates, writes
`.persistent-mode/VERIFY.log`, updates `.persistent-mode/STATE.md`, and ends with a question. Turn on
auto-approve of follow-up questions (30 s) and it continues by itself.

## What it will not do

- It will not act because you said "hi". A greeting gets a short answer; work gets a round.
- It will not call something finished while a gate fails. Two false claims and it stops with `BLOCKED`.
- It will not build features you did not ask for — ideas go to `.persistent-mode/BACKLOG.md`, unbuilt.
- It will not touch your `AGENTS.md`, your `.gitignore`, or anything outside `.persistent-mode/`.

## Be aware

- **Cost.** A loop spends tokens. Set **Max Requests** and **Max Cost** in Zoo's auto-approve panel, use your best
  model, turn prompt caching on.
- **It does not stop by itself** until a gate passes, or until it stops with `BLOCKED` after a real attempt. The stop button, `Ctrl+C`, or
  `touch .persistent-mode/STOP` ends it.
- **Nothing is committed.** The folder is invisible to git; `git status` stays clean.

## Updating

Unzip the newer kit and run `python3 install.py --project <your project> --update --clean`. Your `TASKS.md`, `GATES`,
`STATE.md`, `PLAYBOOK` and `BACKLOG.md` are never touched, the modes in `.roomodes` and our rule files are refreshed in
place, and the `.new`/`.bak` leftovers of earlier versions are removed.

## Removing it

```bash
python3 <kit>/install.py --uninstall          # our files and modes out; your notes stay
python3 <kit>/install.py --uninstall --purge  # delete .persistent-mode/ as well
```

## Licence and legal

**Public domain (The Unlicense — `LICENSE` is in this folder). No copyright is claimed by anyone**, no attribution needed, no
conditions, no restrictions. This is not a product and not branding: it is instruction text describing a working
style, plus small local scripts. **Not affiliated with, endorsed by or sponsored by** OpenAI, Anthropic, Roo Code, Zoo
Code, Kilo Code, Cline, Cursor, GitHub, Microsoft, Google, Windsurf or any other IDE, model or vendor — those names
belong to their owners, used only to say which file a tool reads. "Persistent mode" here describes a behaviour, not
anyone's product, and no code or prompt text from ChatGPT, OpenAI or any other project was copied into it.

Tokens are your cost and your risk: this can spend more than a plain answer, no warranty of any result is given, and
the authors, maintainers and contributors accept no liability for bills, lost work or damage arising from its use.
Provided "as is". Your client's, employer's and provider's terms always win over anything written here.
