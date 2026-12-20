# persistent mode

A mode for your AI coding agent that keeps working through a real task. One small change per round, a real check
after every round, and a memory file so the next round knows where the last one got to. It plans when it stalls,
refuses to claim "done" while a check fails, and never builds what you did not ask for.

Works with **Zoo Code** (import a mode), **Kilo Code**, **Cline**, **Claude Code**, **Cursor**, **GitHub Copilot**,
**Gemini CLI**, **Devin/Windsurf**, **Antigravity**, and any agent or sandbox that can take a system prompt.

Published by **Tech4File**: [`github.com/Tech4File/persistentmode`](https://github.com/Tech4File/persistentmode).

> **Before you start.** A loop spends real tokens, and it does not stop by itself. It stops when your checks pass,
> when it writes `BLOCKED` after a real attempt, when you press the IDE/CLI stop button, or when you run
> `touch .persistent-mode/STOP`. Use your strongest model, turn prompt caching on, and set Max Requests and Max Cost in
> your tool's auto-approve panel before walking away.

---

## Origin

**The inspiration is ChatGPT's move towards long, continuous reasoning** — the extended thinking levels, up to the
highest setting, where a model keeps working on one problem far longer than a quick answer allows instead of stopping
at the first plausible one. That behaviour — call it *persistent mode*, informally — is what produced noticeably
better results on hard tasks: measure, check, correct, continue, until the thing is actually finished.

The idea behind this project was to ask whether **other models, the ones everyone has access to, can be pushed towards
the same behaviour with nothing but rules, prompt structure and a small memory in the project folder.** That is the
whole experiment: not a new model, not a new tool — instructions that make an ordinary agent work the way a
long-reasoning one does.

- **Not a replica.** No code, prompt text or asset from any other product is included, and nothing here talks to or
  modifies another tool.
- **Deliberately plain.** Instruction files, a job folder with notes, and one optional loop script — no service, no
  extension of its own, no account.
- **Ported, not specialised.** The same rules are generated for nine different tools, in each one's native format,
  and tuned to one working style: finish the task that was asked for, verify it, then stop.

**Persistent mode** is therefore this project's informal name for that working style — not a feature name from OpenAI
or ChatGPT, and this project is not connected to them in any way. Full notice:
[Licence and legal](#licence--public-domain-no-conditions).

## Project status

**Early. Interfaces, file names and rule text still change between releases** — see `CHANGELOG.md`, which records
every behavioural change and the reason for it.

- **No guarantee of results.** Instructions cannot add capability. A model that cannot do a task will not do it
  because a file told it to; a model that can will usually execute a long task better with these rules than without.
- **Token cost is real.** The round loop and the booster's refinement rounds spend more than a single answer. Set
  Max Requests and Max Cost in your tool before starting a long task.
- **Verify on a project you can restore.** Use version control, and review what any agent produces before shipping it.
- **Behaviour differs per model, and per provider.** The same files that help a capable model can bury a small one —
  `--explain` prints exactly how much text each mode injects, so that trade-off is measurable rather than guessed.

## Where this has been verified

Two different things need different evidence, and they are worth keeping apart:

| Layer | What is verified | How |
|---|---|---|
| **Files and rules** | every target receives its files, every rule reaches all nine integrations, modes are written in the documented format | automated: `scripts/audit.py` (33 rules × 9 targets), `scripts/audit.py --src`, 153 tests |
| **Model behaviour** | whether a model actually follows the rules, stops when it should, and refuses to invent work | only by running it: your platform, your model, your task |

Live model runs have been **reported on Zoo Code** (the community-developed extension, a Roo Code clone) across its
four modes. The remaining integrations — Kilo Code, Cline, Claude Code, Antigravity, Cursor, GitHub Copilot, Gemini
CLI, Devin/Windsurf — are verified structurally, not behaviourally.

| Platform | Structural check | Live model runs |
|---|---|---|
| Zoo Code (community extension, Roo Code clone) | yes | reported |
| Kilo Code, Cline, Claude Code, Antigravity | yes | not reported yet |
| Cursor, GitHub Copilot, Gemini CLI, Devin/Windsurf | yes | not reported yet |
| Windows, macOS, WSL, remote/SSH workspaces | pure Python 3.8+, no packages | not reported yet |

Platform reports are welcome — see [Discussions, bug reports, contributions](#discussions-bug-reports-contributions)
for what makes a report useful.

## Quick start

**Requirements:** Python 3.8 or newer, no packages, no network. On Windows use `python` instead of `python3`, and skip
the `.sh` line (run `python install.py` directly).

### 1. Get the kit

Download the latest `persistent-mode-*.zip` from the repository's **Releases**. To build it from a clone instead:

```bash
python3 scripts/package.py            # writes release/persistent-mode-<version>.zip
```

### 2. Install it into your project

Unpack it **in the folder you want the job in** — the project is the folder your terminal is standing in, so there is
no path to look up. The wildcard means no version number to type:

```bash
unzip persistent-mode-*.zip                          # the zip you downloaded, any version
bash persistent-mode-*/install-persistent-mode.sh    # self-test, install, check
rm -rf persistent-mode-*                             # folder and zip are not needed afterwards
```

One kit zip in the folder, one match. If you keep several versions around, name the folder explicitly:
`bash persistent-mode-<version>/install-persistent-mode.sh`.

Without the helper: `python3 persistent-mode-*/install.py`, which installs into the current folder. Useful flags:
`--check` verifies without writing, `--self-test` proves it end to end in a temp folder, `--uninstall` removes what was
installed and keeps your notes.

### 3. Pick your tool

**Zoo Code needs nothing else.** `--tool zoo-code` also writes `.roomodes`, so **Persistent Builder**,
**Persistent Builder (lite)**, **Persistent Booster** and **Persistent Director** appear in Zoo's mode list as soon as
you open the project — no Import dialog, no YAML by hand. Your own modes in `.roomodes` are kept.

The installer detects the tools already present in the project; `--tool <name>` names one explicitly. Per-tool detail:
[`install/README.md`](install/README.md).

**Global scope instead:** import the modes once via Modes → Import Mode —
`import/persistent-builder.yaml`, `persistent-builder-lite.yaml`, `persistent-booster.yaml`,
`persistent-director.yaml`, each with its rules embedded — then open any project and say *"set up persistent mode here,
my test command is `npm test`"*. The mode creates its own files and asks only for what it cannot know.

## What lands in your project

```
.persistent-mode/.gitignore    "*"  → git never sees this folder
.persistent-mode/TASKS.md      your goal + acceptance criteria that a command can check
.persistent-mode/GATES         one check per line, cheapest first (npm test, tsc, lint, build)
.persistent-mode/PLAYBOOK      one line: web-app | browser-3d-game | cli-tool | generic
.persistent-mode/STATE.md      the agent's memory between rounds
.persistent-mode/BACKLOG.md    out-of-scope ideas, parked and unbuilt
.persistent-mode/prompts/      think, director, booster, continue, audit, setup-check, portable
.persistent-mode/playbooks/    the depth ladder per project type
.persistent-mode/loop/         optional terminal loop
```

### Git ignore is handled for you, on purpose

The job folder holds the agent's notes: your prompts, the goal, what was tried, what failed, the playbook it chose.
That is working material, not product code, and it should not be in a shared repository — it is noisy in review, it
carries half-finished reasoning and sometimes text you would not publish, and it makes a clean project look
unprofessional.

So the installer hides it for you, in two layers:

- **Inside the folder:** `.persistent-mode/.gitignore` contains a single `*`, so git ignores everything in it.
- **In your project:** `.persistent-mode/` is added to your project's `.gitignore` — the file is created if the project
  has none, or a marked line is appended if it does (never duplicated, never rewritten otherwise). `--no-gitignore`
  opts out if you would rather manage it yourself.

The result: a first install leaves `git status` clean, and nothing about a chat session can be committed by accident.

About 190 KB with the playbooks and prompts, and **nothing else**: no `AGENTS.md` (that file is yours and
belongs to your other tools), no `TASKS.md` in the repository root, no docs. With `--tool zoo-code` the only addition is `.roomodes` (the mode list Zoo reads) plus
`.roo/`; if you imported the mode **Globally** instead, the project holds only this hidden folder.

## How a round works

1. **Idle gate.** Rules load on every message, so the first thing they check is whether your message is work. "Hi"
   gets a short answer; a work request gets a round.
2. **Think.** Name the criterion or gate this round is about, one hypothesis for the smallest change, the second
   explanation for the same failure, the exact command that will prove it, and the rollback.
3. **Act.** One small change. Read the files first.
4. **Verify.** Run every gate in `.persistent-mode/GATES`; the full output goes to `VERIFY.log`. All gates must
   pass before anything is called done.
5. **Reflect.** Close the single biggest production-grade gap *inside* the task: tested, edges, data types, error
   surfaces, measured performance, accessibility.
6. **Record.** `.persistent-mode/STATE.md`: what changed, what passed, what failed and why, what is next.
7. **Stop, or continue.** In the IDE it ends with a follow-up question so the auto-approve timer starts the next
   round. When it cannot make progress it writes `BLOCKED` and stops, instead of guessing repeatedly.

**Scope guard:** something may be built only if it is an acceptance criterion, a gate, or the fix for a failure of
one of those. Everything else becomes one line in `BACKLOG.md` and is not built.

## The optional terminal loop

```bash
python3 .persistent-mode/loop/run_loop.py --cmd "claude -p" --director \
        --gates .persistent-mode/GATES --max-iterations 8 --max-minutes 60
```

- A **Director** call (same model) reads the real state and writes the next round's prompt.
- `--gates` runs the whole ladder each round; `PROGRESS.json` records the pass count.
- When no gate improves for 2 rounds, the next prompt spends the round thinking instead of guessing, and if that
  round moves nothing the run stops with `BLOCKED`.
- Rate limits, 5xx and timeouts are waited out; auth, billing and context errors stop immediately with `BLOCKED`.
- Checkpoints let you undo one round: `--restore-round N`. `--export-state memory.md` moves the memory.

## Any workspace layout

Your IDE can open a big folder and keep the project inside it — `~/code/app`, `~/projects/api`, twenty of them. That
is normal and nothing here needs a particular folder name. The rules find the job first:

```
.persistent-mode/ in the folder you opened      -> that is the job
not there?  find . -maxdepth 3 -name .persistent-mode -type d
             one hit      -> it is used, and its path is named once
             several hits -> the agent asks which one
             none         -> one line, then it stops
```

The agent never guesses a job and never reads outside the folder you opened.

### But one project per workspace is where it works best

Open the **project folder itself**, not the folder that contains it. Not a hard requirement — the discovery above
handles a big workspace — but the difference in behaviour is substantial:

| | Single project opened | Parent folder with the project inside |
|---|---|---|
| What the agent sees in `environment_details` | your files | your files **plus** every sibling: downloads, old zips, other projects |
| Finding the job | `.persistent-mode/` is right there | one `find` first, and two hits means it has to ask |
| Rules injected per message | only this project's | the same, but competing with a much larger file listing |
| `GATES` commands | run from the project root, as written | need a `cd` into the subfolder, or they fail |
| "Don't read anything outside" | easy to obey — outside is empty | needs judgement on every single message |
| `git status` | one repository | usually none, or the parent's |

Three consequences follow:

- **A larger listing invites more initiative.** The model reads the file list it is given; a parent folder hands it a
  download, an old zip and two other projects, and commenting on them is the cheapest available "helpfulness". A
  workspace that contains only the project gives it nothing to invent.
- **The scope guard loses its clean edge.** "Touch only the folder I named" is trivial when the workspace *is* that
  folder; with siblings above it, every message becomes a judgement call.
- **Gate paths become ambiguous.** `npm test`, `tsc`, `python -m pytest` all assume one project root. If
   the workspace is the parent, every gate needs a path prefix, and every path prefix is a chance to be wrong.

So: **one project, one workspace, one `.persistent-mode/`.** Keep downloads, zips and other repositories outside the
folder you open. This is the configuration the modes are designed for, and the one with the fewest ways to go wrong.

## What it will and will not do

These rules sit at the top of every rule file this project installs, and the test suite fails if any target loses
one of them (`python3 scripts/audit.py`):

| It will not | It does instead |
|---|---|
| mistake a greeting, a thanks or a passing question for a task | reads the message for **intent, not keywords**; a greeting is fuel, not work — a line or two, then it waits |
| turn the editor's open tabs, file list or a stray zip into "work" | treats environment details as **context, never a task** — no todo list, no plan, no file read on a greeting |
| loop: think, read, think, read | **decides once and acts**, never reads the same file twice, produces the edit inside three tool calls |
| wander outside the folder you named for the task | scope is yours: **touch only those files, read nothing outside them** |
| read files when the folder has no `.persistent-mode/` (wrong directory) | says so in one line and stops, instead of erroring on paths outside the project |
| ask you to **switch modes** | does the work in the mode you are already in |
| ask **"shall I proceed?"** or interview you about a goal you already stated | writes the goal and the gates from your own words, then does round 1 |
| stop at the literal request, or wander off into the rest of the repo | finishes your sentence, then improves **inside that artifact** — the rungs below, only when you want more rounds |

**Who you talk to:** **Persistent Builder**. It is the mode that does the work. **Persistent Director** is
optional — planning only, between rounds, and it never asks you a question or switches modes. If your request is
"make me an HTML page with these contents", the Builder writes the file, runs what it can, and shows you the result
in one reply.

## Your prompt comes first

The mode is a booster, not a second author. In order of authority:

1. **Your message** — your files, your folder, your naming, your style, your idea of done.
2. **The project as it already is** — conventions, existing code, the tooling in place.
3. **The mode's habits** — help with execution, never a reason to change what you asked for.

So a request gets answered, not re-planned. No todo list, no end-state document, no "round 1" ceremony before the
thing you asked for exists. Two things the mode is told never to do:

- **Ceremony** — handing you a plan when you asked for a file.
- **Initiative** — improving something adjacent because it noticed it. That goes to `BACKLOG.md`, unbuilt.

When your request *does* span several sittings — a real goal, not one file — the state folder earns its keep:
`.persistent-mode/TASKS.md` holds the finished thing (end state) and the gaps to it, `STATE.md` the memory,
`GATES` the proof. It stays invisible; the first thing you see is the artifact.

## Tools

| Tool | Install | Mode you work in | Auto-continues |
|---|---|---|---|
| **Zoo Code** | `--tool zoo-code` → `.roomodes` + `.roo/rules-*` (modes appear by themselves); or Import Mode for **Global** scope | Builder, Builder (lite), Booster, Director (**read only**) | yes, auto-approve answers the follow-up question |
| Kilo Code | `--tool kilo` | Builder / Booster / Director (agents with permissions) | partial |
| Claude Code | `--tool claude-code` | skill + Stop hook, plus a booster skill | yes |
| Cline | `--tool cline` — **no import exists** | Act mode + workflows (round, booster); Plan mode for the Director pass | no: type `continue` or run the loop |
| Antigravity | `--tool antigravity` | `/persistent-mode`, `/persistent-booster` | no |
| Cursor, Copilot, Gemini CLI, Devin/Windsurf | `--tool <name>` | rules only; the booster is a prompt in `.persistent-mode/prompts/` | no |
| any agent / sandbox | paste `prompts/portable.md` | — | — |

Only Zoo and Kilo give you a Director that *cannot* edit files as a first-class preset. Support levels and what
each tool genuinely cannot do: [`docs/SUPPORT.md`](docs/SUPPORT.md).

## Commands

| Command | What it does |
|---|---|
| `python3 install.py [--project DIR] [--tool X]` | install into the current folder, or `DIR` |
| `--lite` · `--explain` · `--self-test` | lite mode only · the per-message cost of each mode · prove it end to end in a temp folder |
| `--check` · `--update` · `--clean` · `--refresh` | verify without writing · upgrade in place · remove upgrade leftovers · take this release's prompts, keep yours as `.bak` |
| `--uninstall` · `--uninstall --purge` | remove our files and modes, keep your notes · remove the job folder too |
| `--workspace-rules` · `--keep-roomodes` · `--dry-run` | opt in to the shared `.roo/rules/` · never touch `.roomodes` · print, change nothing |
| `python3 scripts/package.py [--check]` | build the single release zip |
| `python3 scripts/upgrade.py <project> [--dry-run]` | update rule files, never your state/tasks/gates |
| `python3 scripts/audit.py [--src] [--json] [--matrix]` | 33 rules × 9 targets: does every target carry every rule? `--matrix` prints the grid |
| `python3 scripts/build_integrations.py [--check]` | regenerate every target from `prompts/portable.md` |
| `scripts/make_trial.sh` | repo development helper: build a throwaway project |
| `python3 -m unittest discover -s tests` | the whole suite |

## Repository layout

```
AGENTS.md                 the shared rules (source for most targets)
prompts/                  portable, think, director, booster, continue, audit, setup-check
playbooks/                web-app, browser-3d-game, cli-tool, generic
templates/                GATES, TASKS.md, STATE.md, PLAYBOOK, BACKLOG.md, ROOT, kit README
loop/run_loop.py          the optional loop: worker + Director + gates + think + checkpoints
integrations/             one folder per tool, native formats
install/                  home/ (shared payload), project/ (ready folder), <tool>/ (native files), import/
scripts/                  install.py, package.py, upgrade.py, audit.py, build_integrations.py
tests/                    unit + end-to-end; nothing is claimed that a test does not run
docs/                     SUPPORT, RULES_MODEL, PRODUCTION_GRADE, TESTING_GUIDE, RESILIENCE
examples/                 three trial projects with measured baselines
```

## Upgrading an install you already have

Re-running the installer is the upgrade:

```bash
python3 <kit>/install.py --update --clean
```

| What | What happens |
|---|---|
| modes in `.roomodes` | **refreshed by slug** — old builder/director definitions are replaced, your own non-persistent modes are kept |
| your files (`TASKS.md`, `GATES`, `STATE.md`, `PLAYBOOK`, `BACKLOG.md`) | never touched |
| our rules, prompts, playbooks, loop | **replaced in place**, previous copy kept as `<name>.bak` |
| old `.roo/rules/persistent-mode.md` | removed (it leaked into every mode) |
| leftovers (`.new`, `.bak`, empty `.roo/rules`, `.roomodes.new`) | `--clean` removes them |

`--refresh` is no longer needed for that last point: our own files update themselves now. If you deliberately edited
one of our prompts, `--refresh` keeps your version as `.bak` and takes the release's.

## Uninstall

```bash
python3 <kit>/install.py --uninstall            # our files and our modes out; your notes stay
python3 <kit>/install.py --uninstall --purge    # also delete .persistent-mode/ and everything in it
```

What leaves: our rule files (`rules-persistent-*`, `.clinerules*`, `.kilo/agents/persistent-*`, the Claude skill and
hook entry, the Antigravity workflows), the payload under `.persistent-mode/` (playbooks, prompts, loop, templates),
our four modes in `.roomodes` — your own modes stay, and if nothing is left the file is removed — and the two lines we
added to your `.gitignore`.

What stays: `TASKS.md`, `GATES`, `STATE.md`, `PLAYBOOK`, `BACKLOG.md`. Those are notes about **your** work, so
uninstalling a tool must not delete them. `--purge` is the explicit "I want the folder gone" flag.

Nothing outside the project you point it at is touched, because nothing outside it was ever written.

## It does not touch your other modes

Three separate things live in your project, and only one of them is shared:

| Path | Who reads it | Ours? |
|---|---|---|
| `.roomodes` | Zoo's mode list — **project custom modes only**, added next to the built-ins | yes, additive |
| `.roo/rules-persistent-{builder,booster,director}/` | that one mode, nothing else | yes |
| `.roo/rules/` | **every mode in the project**, including Zoo's own Code / Ask / Architect | **no — we never write it** |

So Zoo's built-in modes are untouched: no prompt of theirs is edited, and nothing is written to Zoo's global
settings. Earlier versions did install `.roo/rules/persistent-mode.md`, which is why our 14 KB leaked into every
mode — that file is now removed on install, and only comes back if you ask for it with `--workspace-rules`.

## Mode cost, and which model to use

Instruction text is not free: everything a mode carries is injected on **every** message. `python3 install.py
--explain` measures the real number for an installed project:

| Mode | Injected per message | Use it when |
|---|---|---|
| **Persistent Builder (lite)** | **~1.2 KB** — mode instructions only, no rule files | small, free or forgetful models; the safe default when unsure |
| **Persistent Booster** | ~8.2 KB (5.7 KB rules + 2.7 KB instructions) | the result matters, not just its existence: 3D, characters, assets, art, code |
| **Persistent Director** | ~15.2 KB | planning between rounds, capable model |
| **Persistent Builder** | ~16.6 KB (13.1 KB rules + 3.9 KB instructions) | a capable model working a long, multi-round goal |

Two consequences follow, and both are why the modes differ:

- **A small model buried in instructions follows the instructions, not the user.** That is the measured reason a
  plain mode can behave better than a heavily-loaded one: a few hundred bytes of rules against ~16 KB. Install the
  lite mode for a small model instead of shrinking the big one:
  ```bash
  python3 install.py --lite       # .roomodes with the lite mode only, no .roo/ files
  python3 install.py --explain    # the exact per-message cost of every installed mode
  ```
- **Each mode can be pointed at a different model.** Zoo, Kilo and Antigravity keep a model per mode, so the builder
  can run on the strongest model available while the director runs on a cheaper one, and the booster only where
  refinement rounds are worth paying for.

The lite mode keeps only what has to survive at that size: the user's message is the spec, work happens in the reply,
scope is the folder named, no plan and no todo list, and a long goal keeps its notes in `.persistent-mode/` invisibly.

## Which tools get which modes

Every **rule** reaches every target — that is what `python3 scripts/audit.py --matrix` prints, 33 rules × 9 targets
with 0 gaps, regenerated on every release. A **mode** can only exist where the tool has modes, so:

| Tool | What you get | The booster |
|---|---|---|
| **Zoo Code** | four modes in `.roomodes`: Builder, Builder (lite), **Booster**, Director | a real mode, `Persistent Booster` |
| **Kilo Code** | three agents with permissions: Builder, **Booster**, Director | `.kilo/agents/persistent-booster.md` |
| **Cline** | rules + three workflows: one round, **booster**, director | `.clinerules/workflows/persistent-booster.md` |
| **Claude Code** | skill + Stop hook, **plus a second skill** for the booster | `.claude/skills/persistent-booster/SKILL.md` |
| **Antigravity** | workflow, **booster workflow**, director workflow, skill | `.agents/workflows/persistent-booster.md` |
| **Cursor, Copilot, Gemini CLI, Devin/Windsurf** | one always-on rule file (these tools have no mode concept) | `.persistent-mode/prompts/booster.md` — ask for it by name, e.g. *"run the booster prompt on assets/hero.glb"* |

The last row is deliberate. An always-on rule that says "refine until it stops improving" would refine **every**
message, including "hi" — the exact failure this project spent three versions removing. Where the tool cannot switch
modes, the loop has to be opt-in per message, so it ships as a prompt you invoke, not as ambient rules.

## The booster mode — build it, then refine it on purpose

The builder stops when the thing exists and the gate passes. Some work is not finished at that point: a 3D model is
*built* at round one and *bad* at round one; a character's proportion, a flipped normal, a 512 texture on a hero
asset, an art pass with the wrong value range — none of that shows up in a test run.

**Persistent Booster** adds a refinement loop on top of the same rules:

```
round 0   build exactly what you asked for          (same files, same names, nothing invented)
round 1   run the gate, name the ONE weakest thing  (proportion → normals/UV → material → texture → animation)
          refine only that, re-measure with the same command
round 2   same, next weakest
round 3   same, next weakest — then stop
```

It stops when the gate passes **and** the last round changed nothing, when two rounds in a row make no measurable
difference, when the next improvement is taste/licence/budget only you can decide, or when the same failure appears
twice. Then it reports three to six lines: rounds run, before → after, what changed, what is still weak.

Refinement ladders it uses, so the improvement is not random:

| Work | Order it improves in |
|---|---|
| 3D models, characters, assets | proportion and silhouette → orientation, scale and pivot against the rest of the project → normals, UV seams, flipped faces → material and texture resolution → animation range → tri budget and naming |
| Art and art work | composition and value → readability at thumbnail size → palette taken from the project → edges and line weight → detail last |
| Code | correctness → the failing gate → the error path → duplication → naming → dead code |
| Analysis | `file:line` and the change; an improvement you cannot locate is not one |

Hard limits, because "keep improving" is how agents ruin a project: no new dependency, no renamed folder, no
restructured artifact, no weakened test, nothing outside the artifact you named, and **3 rounds** unless you explicitly
say "go further". It spends more tokens than any other mode in practice, not because its instructions are large but because it
keeps working after the artifact exists — use it with a capable model and a budget, not with a free one.

Pick it per chat: it sits in `.roomodes` next to the builder, so you can build in the lite mode all day and switch to
the booster for the last pass.

## Browser, preview, MCP and other tools you allow

An agent that can open a browser, render a preview, take a screenshot or call an MCP server can *check* its own work.
These rules turn that capability into verification rather than extra scope. They are part of every rule file, and
`scripts/audit.py` checks them alongside all the others (`use_your_tools`, `tools_not_task`).

**What the rules require**

- **Verification happens through the available tool, not through the user.** If the workspace can open the page,
  render the scene, run the test or call the server, the agent does it. Asking a person to look at a screen is a last
  resort, used only when no tool can observe the result.
- **A screenshot counts as evidence.** For UI, art and 3D work it is the measurement the booster needs: render it,
  inspect it, name the weakest element, change that, render again.
- **Availability is not permission.** Browsing, downloading and installing are limited to what the task needs, in one
  focused pass. Researching the answer is not a substitute for reading the code in front of it.
- **Nothing is installed without a decision.** A dependency, a tool or an MCP server is named with a one-line reason
  and left to the user; "it looked useful" is not a justification recorded anywhere in these rules.
- **Scope is unchanged.** Access extends what can be observed, not what can be edited: the folder and files the user
  named remain the boundary.

**What changes in practice**

| Situation | Behaviour |
|---|---|
| The agent can see a browser or preview | It observes and iterates; screenshots become its evidence |
| The preview is user-facing only | Behaviour is unchanged: it falls back to tests and files, and reports what it could not verify |
| An MCP server is connected | Available for verification; every call costs tokens and time, so it is used deliberately rather than explored |
| Auto-approve is set to "allow everything" | Installs and browsing remain forbidden by the rules — an approval setting is not a grant |
| The tool write-protects its own rule paths | Expected: `AGENTS.md`, `.roo/**` and `.clinerules*` are write-protected in several tools, which is why the rules are installed by the user, not by the agent |

## Discussions, bug reports, contributions

The project improves from reports of what actually happened. Open an issue or a discussion at
[`github.com/Tech4File/persistentmode`](https://github.com/Tech4File/persistentmode) — or reply in the thread where you
found the project — with:

- **"my tool's plain mode behaved better"** — the most valuable report of all. Say which tool, which mode, which
  model, and quote the one message where it went wrong.
- **A bug** — what you typed, what happened, what you expected. Include the output of `python3 install.py --explain`
  (the per-message size of each mode), your tool and model, and the value in `VERSION`.
- **A disagreement with the design** — including the argument that a large rule file makes a model worse. That
  argument is already part of this project's history: it is why the lite mode and the stale-state rule exist.
- **A better refinement ladder** for a kind of work the booster handles badly (3D, art, audio, shaders, data
  pipelines). Those tables come from experience rather than measurement, so they are the most likely to be wrong.

**Contributing:** every rule lives in two places by design — the shared `AGENTS.md` and the per-mode file — and
`python3 scripts/audit.py --src` fails when they drift. Add the rule, run `build_integrations.py`, `audit.py`,
`package.py --check` and the test suite (it names every target you missed), then send the change. A new rule also
needs a regex in `scripts/audit.py`, otherwise nothing enforces it and it rots within two releases.

A short version of the workflow, and the four commands that must pass, are in [`CONTRIBUTING.md`](CONTRIBUTING.md).


## Verification status, and known limits

**Covered by the automated suite** — file placement for all nine integrations, every rule present in every target
(33 × 9), the install / upgrade / uninstall paths, gate handling, stagnation, and the mode definitions against the
documented `.roomodes` format. Deterministic, and run on every release.

**Not covered by it** — whether a model obeys any of this. That is behaviour, not a file property, so it is verified by
running the mode on a real task, per platform.

**Known limits:**

- **Model behaviour needs a live run.** See the platform table above; reports are welcome.
- **`.roomodes` is written to the documented format, not clicked through.** If the file is YAML, the installer refuses
  to rewrite it and leaves `.roomodes.new` to merge. The project-mode path needs no import dialog.
- **Zoo's Global import** (`~/.roo/custom_modes.yaml`) follows their documentation and is not exercised here; the
  project path is sufficient.
- **Instruction weight is a real trade-off.** The builder injects ~16.6 KB per message: deliberate for long goals,
  harmful for small models. That is what the lite mode and `--explain` exist for.
- **The booster's 3-round cap and five stop conditions** are enforced by its rule text and checked structurally.
  A model can still ignore them; the first run is worth watching.

## Licence — public domain, no conditions

**This project is released into the public domain ([The Unlicense](LICENSE)).** No copyright is claimed by anyone over
it. Copy it, change it, sell it, teach with it, ship it inside a product, publish it under your own name — no
permission needed, no attribution needed, no conditions. There is nothing to comply with.

**This project is not a copyrighted work in the sense of a product.** It is instruction text describing a working
style — keep going on a task, one verified step at a time, until it is genuinely done — plus small local scripts. It
contains nothing copied from anyone, and it invents no brand. It exists to make *your* agent work more persistently,
nothing else.

Everything below is a **notice**, not a restriction: statements of fact about what this project is and who is not
responsible for what.

### Not affiliated with anyone

This project is **not affiliated with, endorsed by, sponsored by or approved by** OpenAI, Anthropic, Roo Code, Zoo
Code, Kilo Code, Cline, Cursor, GitHub, Microsoft, Google, Windsurf/Codeium, or any other IDE, extension, model or
vendor. Every product name in this repository is the **trademark of its owner and is used for identification and
reference only** — to say *which file a tool reads* or *which tool you are running*. No logo, brand asset, screenshot
or proprietary code from any of them is included or redistributed. Naming a tool here means **this project supports
that tool**, not that its authors know about or endorse this project.

### About the name "persistent mode", and about ChatGPT

The phrase **persistent mode** in this repository is the project's own informal description of a **behaviour**: keep
working on a task, one verified step at a time, until it is genuinely finished. The behaviour was inspired by the
long-continuous-reasoning direction of modern assistants — ChatGPT's extended thinking modes among them — but the name
is **not** an OpenAI or ChatGPT feature name, this project is **not** a clone of any company's product, and **no prompt
text, code or asset from ChatGPT, OpenAI or any other project has been copied into it**. Nothing here intercepts, patches, proxies or re-implements those products: it is a set of
instruction files and small local scripts you put in your own project, to make **your** agent keep working until the
job is done. If any name used here reads like someone else's product name, that is a coincidence of description and
not a claim of relationship — and if an owner objects to how a name is used, it will be changed on request.

### Tokens, bills and your risk, not ours

Using an agent costs **tokens, API quota, time and money**. A loop spends more of it than a single answer, by design.
**That cost is yours.** You pay your provider under their terms; this project cannot refund, cap or predict it. Set
Max Requests and Max Cost in your tool before you walk away.

**No warranty of results.** These files are text instructions. They cannot make a model capable of something it cannot
do, they cannot guarantee a correct, complete, saleable or safe artifact, and they are not legal, financial,
security or professional advice. The public-domain dedication in `LICENSE` also means there is no warranty of any kind
and no one to claim against — that is the trade for having no restrictions at all. You are responsible for reviewing and testing anything an agent produces before you
ship it, and for the state of the project the agent edits — keep a commit you can return to.

**To the maximum extent permitted by law, the authors, maintainers, contributors and any organisation distributing
this software accept no liability for any direct, indirect, incidental or consequential loss** — including lost work,
lost data, missed deadlines, provider charges, account suspension, or damage to a client project — arising from the
use of or inability to use this software. It is provided **"as is"**, without warranty of any kind.

**Clients and employers.** If you use this on someone else's project, their rules win: their contract, their security
policy, their confidentiality requirements, their licence restrictions on generated assets. Nothing in this project
overrides them, and you are responsible for having permission to run an agent there at all.

**Generated assets.** Anything a model generates (code, textures, models, art, audio) is governed by **your provider's
terms and any upstream licences**, not by this project. Check them before you ship a generated asset commercially.

**Your data.** This software makes **no network calls of its own**, has no telemetry, no accounts and no analytics.
Everything it writes is a local file in the project you point it at. Your agent's own API traffic goes to the provider
you configured, under their terms.

**Contributions.** By contributing you confirm you have the right to, and you offer your contribution under the same
public-domain dedication, with no additional restrictions.

**Severability.** If any part of this section is unenforceable where you live, the rest still applies.

## Docs

[`docs/SUPPORT.md`](docs/SUPPORT.md) — what each tool can actually do ·
[`docs/RULES_MODEL.md`](docs/RULES_MODEL.md) — modes vs rules, Zoo's real load order ·
[`docs/PRODUCTION_GRADE.md`](docs/PRODUCTION_GRADE.md) — gates, the think stage, the scope guard ·
[`docs/TESTING_GUIDE.md`](docs/TESTING_GUIDE.md) — how to test it yourself ·
[`docs/RESILIENCE.md`](docs/RESILIENCE.md) — rate limits, timeouts, checkpoints ·
[`install/README.md`](install/README.md) — install detail ·
[`install/UPGRADE.md`](install/UPGRADE.md) — updating ·
[`CONTRIBUTING.md`](CONTRIBUTING.md) — how a rule reaches every target ·
[`examples/`](examples/) — three trial projects that fail on purpose ·
[`CHANGELOG.md`](CHANGELOG.md) — what changed and why
