## 1.13.3 — no real folder names in the docs

Example paths in the documentation had drifted into paths from a specific machine: a workspace layout section used a
real folder name, the testing guide used a real project name and an absolute repository path, and one changelog entry
quoted a real workspace path. Example paths must be examples.

- All home-directory examples are now generic: `~/code/my-app`, `~/code/app`, `~/projects/api`, `~/code/shop-trial`.
- Absolute repository paths in the docs are `cd <this repository>`.
- One changelog entry that quoted a real workspace path now describes the situation without the path.
- **Two tests enforce it**: every `~/…` example must start with a generic segment (`code`, `projects`, `work`, `src`,
  `repos`, or a known dot-folder), and no document may contain a private workspace name. The existing
  no-hardcoded-home-path check now also covers the README, `docs/`, `install/` and the kit README.

Tests: 153. Audit 15/15 sources, 9/9 targets.

## 1.13.2 — the documentation stops talking about itself

The README had grown sections that read like working notes rather than documentation: a "Model matters" paragraph
naming the model sizes in one vendor's list, an "Honesty notes" list explaining what the machine writing the docs could
not run, and a contributions section addressed to one reader. None of that belongs in a public project's front page.

- **Rewritten as documentation:** `Project status`, `Where this has been verified` (separating *files and rules* —
  automated — from *model behaviour* — needs a real run), `Choosing a model` (what to set per mode, with
  `--explain` as the number), `Verification status`, and `Known limits`. Same facts, stated about the project instead
  of about the author.
- **Contributions** is now a normal contributing guide: what a useful report contains, how a rule lands in every
  target, and why a new rule needs an audit regex.
- **Changelog entries** rewritten from "field report" framing to release notes.
- **A stale licence reference** from the public-domain switch ("contributions licensed under the same MIT terms") is
  corrected to the public-domain dedication.
- **A lint test now fails** if the public docs carry internal test-environment phrasing ("sandbox has no…",
  "nobody clicked…", "field report", "transcripts", "in this chat"). The front page is written for strangers and
  cannot drift back into notes addressed to one reader.

Tests: 152. Audit 15/15 sources, 9/9 targets.

## 1.13.1 — public domain, because this is not a product to own

v1.13.0 shipped an MIT licence with "Copyright © 2026 the persistent-mode contributors" in it. That was wrong for what
this is, and the owner of the project said so: this is not a new product, not branding, and not a copyrighted work. It
is instruction text describing a working style, plus small local scripts.

- **`LICENSE` is now The Unlicense: released into the public domain, no copyright claimed by anyone.** Copy, modify,
  sell, teach with, redistribute under your own name — no permission, no attribution, no conditions, no contributor
  agreement. There is nothing to comply with and nothing to check.
- **The notices stayed, but they are labelled as notices, not restrictions**: no affiliation or endorsement by any
  vendor, product names belonging to their owners and used only to say which file a tool reads, nothing copied from
  ChatGPT/OpenAI or any other project, "persistent mode" as a description of a behaviour and not anyone's feature,
  token spend as the user's own risk, no warranty of results, no telemetry, and other people's contracts and licences
  still governing their own projects.
- **Two tests guard it**: the licence must say public domain, must not contain a copyright line, "all rights
  reserved" or a grant clause, and the README must not either. If a future version tries to claim ownership of this
  text, the suite fails.

Tests: 149. Audit 15/15 sources, 9/9 targets.

## 1.13.0 — the quick start sent people to a version that does not exist, plus the legal footing

**1. The README's quick start was frozen at 1.7.4.** `unzip persistent-mode-1.7.4.zip` in a v1.12 release is a
guaranteed "file not found", and it had survived six releases because nobody re-read their own first command. The
quick start is now version-free:

```bash
unzip persistent-mode-*.zip
bash persistent-mode-*/install-persistent-mode.sh
rm -rf persistent-mode-*
```

No version to look up, nothing to get wrong after an update. A test now fails if any README ever names a version other
than the one in `VERSION` — this exact bug cannot come back silently.

**2. `--uninstall`.** There was no documented way out. `python3 install.py --uninstall` removes our rule files, the
payload, our four `.roomodes` modes (your own modes stay, and the file is removed if nothing is left) and the lines we
added to your `.gitignore` — while `TASKS.md`, `GATES`, `STATE.md`, `PLAYBOOK` and `BACKLOG.md` **stay**, because those
are notes about your work, not our files. `--purge` is the explicit "delete the folder too".

**3. Where this was tested, said plainly.** A table at the top: Zoo Code (community extension, a Roo Code clone) has
live model runs on Builder, lite and Booster; the other eight integrations are structurally checked only; Windows,
macOS, WSL and remote workspaces are untested. "Please test on your own platform and report" is now an explicit
request, not an implication.

**4. Licence and legal notices.** `LICENSE` (MIT) plus a README section written to be boring and complete:
an MIT licence with a copyright line (removed again in 1.13.1: this project claims no copyright at all);
**not affiliated with, endorsed by or sponsored by** OpenAI,
Anthropic, Roo Code, Zoo Code, Kilo, Cline, Cursor, GitHub, Microsoft, Google or Windsurf, with every product name
declared a trademark of its owner and used for identification only; "persistent mode" described as a **behaviour**,
not anyone's product, with a statement that no prompt text, code or asset from ChatGPT, OpenAI or any other project
was copied in; tokens, API quota and money are **the user's cost and risk**, no refund, no cap; no warranty of results;
no liability for lost work, bills or account action; client/employer/provider terms always win; generated assets
carried by the provider's terms; no telemetry and no network calls; severability.

Tests: 148. Audit 15/15 sources, 9/9 targets, 33 x 9 matrix clean.

## 1.12.1 — the same rules everywhere, and the tools you hand it

Two gaps found in review: whether every improvement reaches every integration, and whether the rules cover what an
agent may do with a browser or an MCP server. The first was a real one.

**1. The booster reached only Zoo.** The rules have shipped to all nine targets since v1.9, but a mode is not a rule:
Kilo, Cline, Claude Code and Antigravity had no booster file at all, so v1.12.0 quietly made the refinement loop a
Zoo-only feature. Fixed — the loop is generated once from `prompts/booster.md` into the shape each tool reads:

| Tool | Booster file |
|---|---|
| Zoo Code | `.roo/rules-persistent-booster/booster.md` plus the mode |
| Kilo Code | `.kilo/agents/persistent-booster.md` |
| Cline | `.clinerules/workflows/persistent-booster.md` |
| Claude Code | `.claude/skills/persistent-booster/SKILL.md` |
| Antigravity | `.agents/workflows/persistent-booster.md` |
| Cursor / Copilot / Gemini / Devin | `.persistent-mode/prompts/booster.md` — a prompt, because those tools have no modes, and an always-on "keep refining" rule would fire on every message including "hi" |

New `python3 scripts/audit.py --matrix`: 33 rules x 9 targets in one grid, 0 gaps — so "is it applied everywhere?"
is a command, not a claim.

**2. Handed tools became a rule, not an assumption.** `use_your_tools` and `tools_not_task` are now in every rule
file: verify with the browser, preview, screenshot or MCP server instead of asking the human to look — a screenshot
is a measurement, which is what the booster needed for art and 3D work — and never let an available tool become
browsing, downloads or installs. No dependency, tool or MCP server is installed on its own. Access does not widen
scope.

**3. Sized honestly.** Lite 1.2 KB (it grew 0.4 KB with the new rules and was trimmed back under its test budget),
booster 8.2 KB, under half the builder's 16.6 KB — asserted in the test suite.

Tests: 144. Audit 15/15 sources, 9/9 targets, 33 x 9 matrix clean.

## 1.12.0 — stale state fixed, and a booster mode that refines

Two things came back from real use, on a strong model in a new chat.

**1. The bug: a deleted file was still reported as a finished task.** A new session read `.persistent-mode/TASKS.md`,
found `[x]`, and answered "already finished" while the artifact had been deleted — then had to be pushed twice to
actually work. Cause: the rules treated the memory file as the truth about progress, with nothing checking the disk.
Fixed in every mode and every target with a **stale state** rule: a finished mark proves nothing, the file it names
must exist right now, check it with one command, and if it is gone say `stale state: <path> is missing`, put the item
back to not-done, and do the work. This is the single most likely failure for anyone whose workspace remembers more
than it should — which, in a project with a memory file, is everyone.

**2. A fourth mode: Persistent Booster (auto-refine).** The builder stops when the thing exists; for 3D models,
characters, assets, art work and code, existing is the start. The booster builds exactly your ask in round 0, then
runs a bounded refinement loop: measure, name the single weakest dimension, refine only that, re-measure. It carries
per-domain ladders (proportion → normals/UV → material → texture → animation → tri budget; composition → value →
palette → edges; correctness → failing gate → error path → duplication), a 3-round cap, and five honest stop
conditions including "two rounds with no measurable difference". ~6.3 KB of instructions — heavier than the lite
mode, cheaper than the builder.

**3. The README now says what phase this is.** A development/testing warning at the top: it boosts models toward a
persistent round, it does not guarantee the work, it can spend more tokens than it saves, test it at your own risk
with something you can `git checkout` away from. Plus a **Discussions, bug reports, contributions** section — a bug
report format, and the request to argue with the design, since "the plain mode was better" is what produced v1.9 and
this rule.

Tests: 141. Audit 15/15 sources, 9/9 targets.

## 1.11.2 — one project per workspace, with the reason written down

Use case: the lite mode, in a single-project workspace, with a capable model — created the file asked for and updated
`TASKS.md` and `STATE.md` without being told. That is the configuration the design is for, so it is now documented
as such.

- **README section "But one project per workspace is where it works best"**: a comparison table (what the agent sees,
  how the job is found, where gates run, what "outside this folder" means) and the three consequences — a bigger
  listing invites initiative, the scope guard loses its clean edge, gate paths become ambiguous.
- **Kit README "Open the project folder, not its parent"**, same conclusion in four lines.
- No behaviour change; the multi-project discovery stays. This is the guidance the earlier versions were missing:
  they said "any layout works" without saying which one works *better*.

## 1.11.1 — an upgrade actually upgrades

Checked before release: whether `--refresh` updates old modes, and whether an upgrade leaves a mess.

- **Old modes are refreshed.** The `.roomodes` merge is an upsert by slug, so an older builder/director definition is
  replaced by the current one while your own modes stay. Verified: a mode edited to "OLD v1.6 INSTRUCTIONS" comes
  back current on the next install.
- **Our own files are replaced, not left as `.new`.** Rule files, prompts, playbooks and the loop now update in
  place, keeping the previous copy as `<name>.bak`. This was a real hole: an old
  `.roo/rules-persistent-builder/auto-continue.md` stayed in place behind a `.new` file, so the mode kept running
  last version's rules.
- **`--clean`** deletes the leftovers of any earlier version: `.new`, `.bak`, an empty `.roo/rules/`, a stale
  `.roomodes.new`.
- `--refresh` is still there for the case where you *edited* one of our prompts on purpose.
- Tests: 138.

## 1.11.0 — our rules stop leaking into Zoo's own modes

Asked after testing the lite mode: does installing this change Zoo's default modes or prompts?

- **No prompt of Zoo's is touched.** Our modes are added to `.roomodes` beside the built-ins; nothing is written to
  Zoo's global settings and no built-in mode definition is edited.
- **But one thing did leak, and now it doesn't.** Zoo feeds `.roo/rules/` to *every* mode in the project. Earlier
  versions installed `.roo/rules/persistent-mode.md` there — 14 KB injected into Code, Ask, Architect and anything
  else. That file is no longer installed; the rules live only in `.roo/rules-persistent-builder/` and
  `.roo/rules-persistent-director/`, which only their own mode reads. An old copy found on install is removed, with
  `--workspace-rules` as the explicit opt-in.
- **A side effect worth having**: the full builder mode went from ~28 KB of instructions per message to ~14 KB, and
  every other mode in the project went from 14 KB of our text to zero.
- **`--refresh`**: a re-install with local edits to `prompts/`, `playbooks/` or `loop/` no longer leaves you with
  `.new` files to merge by hand — it takes this release's copy and keeps yours as `.bak`.
- Tests: 135.

## 1.10.0 — the lite mode: 28 KB of rules was the bug

Reported: with a free model, a plain mode behaved better than the persistent modes; "hi" read the whole workspace
and left the prompt.

- **Measured, not argued**: `install.py --explain` prints what each mode feeds the model per message. Full mode:
  ~28 KB (14 KB shared rules + 11.5 KB builder rules + 3 KB mode instructions). Director: ~27 KB. Lite: ~0.8 KB.
- **New mode `persistent-builder-lite`** (843 characters): the user's message is the spec, do the work in the reply,
  scope is the folder they named, no plan/todos/permission asking, three tool calls then the edit, long goals keep
  their notes in `.persistent-mode/` invisibly.
- **`install.py --lite`** writes `.roomodes` with the lite mode only and installs **no** `.roo/` rule files, so
  almost nothing is injected.
- `--explain` also reports the job folder size and warns past 12 KB of instructions.
- Docs: "Which mode for which model" table with real byte counts, in README and kit README.
- Tests: 131 (lite stays under 1200 chars, `--lite` writes no rule files, `--explain` reports per-mode cost).

## 1.9.0 — your prompt first: the booster stops being a second author

Reported after testing 1.8.0: the mode had turned into its own prompt — end state first, criteria, rounds, todo
lists — instead of enhancing the task the user actually gave. Even an empty project got the ritual.

- **Authority order is now written at the top of every rule file and both modes**: (1) the user's message, (2) the
  project as it already is, (3) the mode's habits. If 3 conflicts with 1, the user is right.
- **The ritual is demoted, not removed.** End state, gaps, rounds, the seven rungs — all of it is now explicitly
  *for work that spans sittings*, kept invisible, and never performed before the first artifact exists. The TASKS
  template says so in its first line.
- **Two named failure modes**: *ceremony* (a plan when a file was asked for) and *initiative* (improving something
  adjacent). Both forbidden, both routed to `BACKLOG.md` instead.
- **Audit changed shape to match**: `end_first` and `deepen_after_ask` are gone — they were enforcing ritual on
  every message — and `user_first` + `add_nothing` replace them as core rules on all 14 sources and 9 targets.
- Mode instructions rewritten again, shorter and numbered, opening with "The user's message is the spec. Their
  files, folder, names, style and constraints beat anything here."
- Tests: 128 green.

## 1.8.0 — environment details are not a task, and no more thinking loops

Observed in use: a plain "hi" produced a todo list and a plan invented out of `environment_details`
(open tabs, file list, a leftover zip), and a clearly specified HTML task was read-loop-then-think-loop instead of
being done — with the mode's instruction to keep improving the artifact quoted back as the reason to act.

- **Environment details are context, never a task.** New rule at the top of every rule file and both modes: open
  tabs, the file list, the cost, the mode name, a stale zip in the folder are not work. A greeting gets one or two
  lines and **no tools at all** — `list_files`, `read_file`, `update_todo_list` named explicitly as forbidden.
- **No re-planning loops.** Decide once and act; never read the same file twice in a row; for a coding request,
  produce the edit within three tool calls instead of thinking again.
- **Scope is the user's call.** Naming a folder for the task now means: touch only those files, read nothing
  outside them.
- **The mode instructions were rewritten for short attention spans**: seven numbered lines, tool names in the
  imperative, the stop rule first — instead of a long prose paragraph a small model skims past.
- README + kit README now say plainly that a 1–2B free model will ignore all of it, and that the builder mode
  should be pointed at a capable model.
- Audit: 30 rules (`env_not_task`, `no_replan_loop`, `scope_folder` added), 14 sources and 9 targets clean.
- Tests: 128 green.

## 1.7.5 — the modes always end up selectable

Reported: after installing, Zoo showed no persistent modes; `.roomodes` was an empty/old file, a `.roomodes.new` sat
next to it with the real content, and the zip was still there because the cleanup line only removed the folder.

- **An empty `.roomodes` is no longer treated as a conflict.** It is filled with both modes, and any stale
  `.roomodes.new` from an earlier run is removed.
- **A `.roomodes` that cannot be parsed (YAML, half-written) is now handled instead of stranded**: the user's file
  is kept byte-for-byte as `.roomodes.bak-<date>`, and a working JSON `.roomodes` with both modes is written, so the
  modes are selectable immediately. `--keep-roomodes` restores the old conservative behaviour.
- `--check` explains a leftover `.roomodes.new` instead of asking the user to merge it by hand.
- Docs: the cleanup line now removes the zip as well as the folder.
- Tests: 128 (empty file filled, YAML backed up and replaced, `--keep-roomodes` opt-out).

## 1.7.4 — the folder name is the zip name, so that is the whole command

Feedback: the instructions still carried placeholders (`cd <your project>`, `<path to …>`) next to a relative path,
when unzipping in the folder you want already puts the answer in the folder name.

- Docs now show the three lines with **no placeholders at all**: `unzip <zip>`, `bash <zipname>/install-persistent-mode.sh`,
  `rm -rf <zipname>` — typed in the folder you want the job in, which is the project.
- The `--project` flag stays available and documented as the optional form, not the main one.
- Removed a stale quick-start block that still showed `--project ~/code/app` as the normal path.

## 1.7.3 — one file, one name

Reported: the zip contained `one-command-install.sh` while the file offered separately was called
`install-persistent-mode.sh`, so it looked like two downloads were needed and the helper appeared to be missing.
That is the two-artifact mistake in miniature.

- The helper ships **inside the zip** at its root as **`install-persistent-mode.sh`**, and that is its only name.
  There is nothing else to download: one zip, one file inside it, and `install.py` next to it.
- A test now fails if the kit ever contains a second helper or a second spelling of this one.
- Kit README says it plainly: unzip, run the helper from the folder it lands in, delete that folder afterwards.

## 1.7.2 — it installs where you stand, and nothing else

Feedback, correctly: the helper still assumed a `Downloads` folder, a `Desktop` folder and a scan of the home
directory, and the docs still named
folders. Folder names belong to the user.

- **The helper has no folder names in it at all.** The project is the folder the terminal is already in (`$PWD`),
  or the folder you pass as the first argument. The zip is looked for in exactly two places — next to the script,
  then the current folder — or you point at it with `PM_ZIP=…`.
- **Nothing is moved or kept anywhere.** The download is unpacked into a `mktemp -d` folder and deleted when the
  run ends; there is no `~/.persistent-mode-kit`, no state outside the project.
- **It refuses to install into the download itself** ("this is the download, not a project"), which is the one case
  where standing in the wrong folder would leave junk in a scratch directory.
- `--check` verifies an existing install and writes nothing. Re-running refreshes in place.
- Docs (README, kit README) rewritten around the same sentence: stand in your project, run the installer by
  whatever path it has.
- Tests: 125, including "no Downloads / Desktop / /home/ / home scan in the helper" and a real run inside a
  throwaway project that must install there and leave no kit folder behind.

# Changelog

Version lives in `VERSION` and is stamped in the first line of `AGENTS.md` and in every mode export. To update an
install: [`install/UPGRADE.md`](install/UPGRADE.md).

## 1.7.1 — one command that finds everything, because nobody remembers paths

Feedback: "don't give me paths manually, I never use the same paths and I don't know what I use."

- **`install-persistent-mode.sh`** (also in the kit, so every future download carries it): finds the newest
  `persistent-mode-*.zip` in a Downloads folder, a Desktop folder, the home directory or the current folder,
  unpacks it to a kit folder under the home directory,
  runs the installer's own 11-check self-test, searches your home for projects (depth 4, skipping
  `node_modules`, caches, kit and payload folders), shows what it found and asks which one — using the only
  match automatically — installs, offers the tool menu when nothing was detected, then runs `--check`.
  Re-running it later refreshes in place and keeps `TASKS`/`GATES`/`STATE`/`PLAYBOOK`/`BACKLOG`.
- Accepts optional arguments for scripted use: `bash install-persistent-mode.sh [project] [tool]`.
- Every path it uses is printed before anything is written; nothing is guessed silently.
- Tests: 124 (script exists, valid bash, carries no hard-coded path, ships in the zip).

## 1.7.0 — start from the end

Feedback: "we never work initially, we start working in the end progress" — the design still opened with what to do
first, and treated quality as a pass that happens afterwards.

- **End state first.** `TASKS.md` now opens with **End state** (the finished artifact, present tense, as if it
  already exists) and **Gaps between here and that end state** (every gap is one criterion). Round 1 writes those
  before touching code; the template asks for them, and a test fails if either section or their order changes.
- **Reverse ordering.** Rounds are chosen by how much they close the distance to that end state, not by what is
  easiest to start. The 'pick the highest-value next step' wording is gone from every integration.
- **The ladder is the end state, not an afterthought.** The seven rungs are the properties the finished thing must
  have, written up front and filled in one rung per round; "it works" is rung 1 of 7, not the finish line.
- A round that does not move the artifact toward the end state must say so in `STATE.md` and pick again.
- Audit: 27 rules (`end_first` added), 14 sources and 9 targets clean; 122 tests green.

## 1.6.0 — intent, not keywords; and the work keeps going after the sentence is finished

Feedback on 1.5.1: the gate read like a keyword table ("if the message is hi, then ..."), which is not what an
agentic mode should be, and finishing the literal request left the artifact at rung one of the quality it needed.

- **The gate is intent, not keywords.** "Read the message for intent, not for keywords. Every message asks for
  work, or it does not." A greeting is **fuel, not a task** — a line or two, then it waits. A request is done
  immediately, with tools, and then improved.
- **New: the improvement ladder.** After the literal request, each round takes the **first rung that is genuinely
  unmet for the artifact just built**: works → survives edges → tested → fails well → measured → pleasant →
  explained. It is written into `AGENTS.md`, `prompts/continue.md`, the portable prompt, the builder rules of every
  tool and both Zoo modes.
- **The boundary that stops it becoming "work on the project instead of the prompt"**: the ladder applies to the
  artifact the prompt produced and the files it reaches. Anything else noticed about the repository is one line in
  `.persistent-mode/BACKLOG.md`, unbuilt. No project tour, no unasked audit, no "getting oriented".
- **Extending criteria is allowed, drifting is not**: when the criteria are met but a rung is unmet, the round adds
  that rung as a criterion itself and does it — done gets higher without scope getting wider.
- Audit grows to 26 rules, five of them new (`intent_not_keywords`, `conversation_stop`, `no_project_scan`,
  `deepen_after_ask`, plus `job_discovery` from 1.5.1) and all of them enforced across 14 sources and 9 installed
  targets. 120 tests green.

## 1.5.1 — works in a workspace that holds several projects, and handles git ignore for you

Reported from a real workspace: the IDE was opened on a parent folder (one that held both the kit and the code), the
job was installed in `~/code/my-app`, and the agent looked for `.persistent-mode/` at the workspace root and
errored. Asking every user to open a single-project folder is not acceptable, and neither is leaving a new folder
in `git status` after an install.

- **The rules find the job instead of assuming it.** `.persistent-mode/` in the opened folder is the job; otherwise
  `find . -maxdepth 3 -name .persistent-mode -type d` — one hit is used and named once, several prompts one question,
  none stops in one line. Enforced by a new `job_discovery` audit rule across all 14 sources and 9 targets.
- **git ignore is handled by the installer.** The job folder still hides itself with `.persistent-mode/.gitignore`
  (`*`); on top of that the installer adds `.persistent-mode/` to the project's `.gitignore` — creating it if the
  project has none, appending a marked block if it exists, never duplicating it. `--no-gitignore` opts out, and the
  folder is invisible to git either way.
- **The download hides itself too.** The kit now ships a `.gitignore` of `*`, so unzipping it inside a repository
  adds nothing to `git status`.
- START-HERE in the kit no longer tells Zoo users to import YAML by hand (the modes are written for them).
- Tests: 120 total (create / extend / never duplicate / `--no-gitignore` / kit ignores itself).

## 1.5.0 — the stop rule, and no more interviews

Reported from a real session: in **Persistent Director**, the message "hi" triggered `list_files`, then
`read_file` of `.persistent-mode/TASKS.md` and `STATE.md` — in the wrong directory, so both errored — and on a later
task with clear instructions the agent planned, asked a question and proposed switching to Code mode instead of
doing the work. The rules said the right thing, but they sat below the tool-use instructions and carried no
override.

- **A stop rule now opens every rule file and both modes' instructions**: *"This overrides any 'always call a tool'
  instruction. A greeting, a question or a design discussion gets one or two sentences and stop. No tools."*
  It also covers the wrong-directory case: *no `.persistent-mode/` in the current folder → one line and stop*.
- **No interviews.** The bootstrap block no longer says "ask for the goal, the test command and the project type".
  It says derive the goal from the user's own words, derive the gates by looking at `package.json` / `Makefile` /
  `pyproject.toml` / an existing test folder, and do round 1 in the same reply. One question maximum, and only when
  the goal itself is ambiguous. Never "shall I proceed", never "which mode?".
- **Never switch modes** and **never ask the user a question** (Director): the Director's output is the next builder
  prompt, even when the user hands it work.
- Mode `whenToUse` texts now say which one you talk to: Builder does the work, Director is optional planning.
- **The audit locks it**: five new rules (`conversation_stop`, `cwd_guard`, `no_mode_switch`, `no_permission`,
  `no_user_question`) are enforced across all 14 sources and all 9 installed targets, so a future edit that drops
  a gate fails the test suite instead of shipping.
- README gains "What it will and will not do" — the four lines as a table.

Upgrading: `python3 install.py --project <dir> --tool zoo-code` (the mode file is refreshed by slug), then reload
the Zoo window so the new mode instructions are picked up.

## 1.4.1 — the modes install themselves, and the checks live in one command

Reported after running 1.4.0 on a real machine: the install worked (self-test 10/10), but Zoo Code showed no
**Persistent Builder** or **Persistent Director**, and the follow-up instruction `bash .persistent-mode/loop/doctor.sh`
failed because that script was never shipped.

- **`.roomodes` is now written by the installer.** `--tool zoo-code` merges both modes into the project's
  `.roomodes`, so they appear in Zoo's mode list with no Import dialog. The merge is by slug: your own modes are
  kept, and a YAML `.roomodes` (which cannot be safely rewritten) is left untouched with `.roomodes.new` beside it.
  `--check` reports whether both modes are selectable.
- **`scripts/doctor.sh` is gone.** Its checks moved into `install.py --project DIR --check`, which already exists on
  every machine the installer runs on: required files, tool files, modes, gate ladder, open criteria, active run.
  One command, no bash, same answer on Windows.
- The self-test is now **11 checks** — the eleventh asserts the Zoo modes are actually installed.
- Docs (README, kit README, `install/zoo-code/INSTALL.md`) rewritten around "the modes appear by themselves";
  the `import/` YAMLs are documented as the optional Global-scope route only.
- Tests: 117 total. New: modes present after install, a user's own mode survives a merge, no duplicate on update,
  the kit installs the modes too.

## 1.4.0

Cleanup, and a machine that can check itself.

**One artifact.** `scripts/package.py` now builds **one** zip, `release/persistent-mode-<version>.zip`, and
`release/` holds nothing else. The previous build left two folders that looked empty (their only child was the
dot-folder `.persistent-mode`) and two similarly-named zips. No user should have to ask which one to download.

**One installer.** `install.py` replaces `scripts/install.sh` and `scripts/setup.sh`:
- cross-platform and dependency-free (the old ones were bash, so Windows needed WSL or Git Bash)
- installs into a project, `--home` for a shared payload, `--check`, `--update`, `--tool`, `--dry-run`
- **`--self-test`**: installs into a throwaway git repo, runs a real round with a stub agent, asserts the gates were
  recorded, the memory written, git sees nothing, the project root stayed clean, and an update preserves the user's
  files. Ten checks, on the machine you are worried about.
- never copies the Zoo mode YAMLs into a project (they are for the Import button)

**Removed.** `scripts/install.sh` (it copied a tree into a project, which contradicts the current design),
`scripts/setup.sh`, `install/AGENTS.md`, `install/TASKS.md`, and `install/WHERE-FILES-GO.md` (folded into
`install/README.md`). The root README was rewritten from 27 KB of partly stale instructions to one accurate page.

**Fixed**
- `install.py` copied `import/*.yaml` into the project, which is exactly the clutter the design forbids. The
  self-test's "no stray files at the root" check caught it on the first run.
- The package checker's "project-root file" rule matched `.persistent-mode/TASKS.md` and failed a correct bundle.

## 1.3.0

A download you can hold in one hand.

**Added**
- **`release/drop-in.zip` (~37 KB).** Extract it into a project root and you get exactly one new folder:
  `.persistent-mode/`, 87 KB, containing the payload *and* the state files. Self-contained — no second install, no
  `ROOT` pointer — and its `.gitignore` is a single `*`, so `git status` stays clean.
- **`release/persistent-mode-kit.zip` (~99 KB).** Browse before copying: **one** README, `tool-files/` with the
  native path for each of eight tools, `import/` with the two Zoo mode YAMLs.
- **`scripts/package.py`** builds both, with `--check` enforcing the rules that matter: one README only, drop-in
  extracts to a single hidden folder, stays under 400 KB, and is self-contained.

**Fixed**
- The drop-in used to leave a `READ-ME-FIRST.txt` in the user's project root — documentation creep in the one place
  it was asked not to be. The three-step note now lives inside `.persistent-mode/START-HERE.txt`, where git cannot
  see it.

**Why both sizes exist**
One folder per project (87 KB, zero setup) suits most people. `setup.sh home` still exists for someone with twenty
projects who would rather share one 111 KB payload and point each project at it with a one-line file.

## 1.2.0

The install stopped being a tree you copy into every repository.

**Changed**
- **Two layers.** The payload — playbooks, prompts, the loop — installs **once per machine** in
  `~/.persistent-mode/`. A project points at it with a one-line `.persistent-mode/ROOT`. Updating the payload
  updates every project; no project grows a copy.
- **The project footprint is one hidden folder**: `.persistent-mode/` with eight tiny files, and it ships its own
  `.gitignore` containing `*`, so git cannot see it. Verified in a fresh `git init`: nothing staged.
- **Nothing goes in a repository root.** No `AGENTS.md` (a developer's own belongs to them and to their other
  chatbots), no `TASKS.md`. The task lives at `.persistent-mode/TASKS.md`. A root `TASKS.md` is still read as a
  fallback, so nothing that worked before breaks.
- **`scripts/setup.sh`**: `home`, `project DIR [tool …]`, `check DIR`. Re-running `home` is the update path.
- **Zoo's import files moved to `install/zoo-code/import/`**, so an installer can never drop a mode YAML into a
  repository. Global import is now the recommendation: the mode and its rules live in `~/.roo/`, and a project ends
  up with exactly one thing on disk, which git ignores.
- **Zero-copy path.** If `.persistent-mode/` is absent, the agent creates the files itself on the first round,
  asking only for the goal, the test command and the project type — never inventing acceptance criteria.

**Fixed**
- The generator's prune step deleted files the generator itself had just written (Zoo import YAMLs, Kilo agents),
  because generated paths were not in its "shipped" set. Caught by `--check` reporting "removed" entries.
- `setup.sh home` kept an old payload forever: it now refreshes the files it owns and still never touches a
  project's state, task or gate list.
- The playbook now travels inside the prompt, so the builder never has to guess whether it lives in the project or
  in the machine-wide install.

## 1.1.0

Production grade with the brakes on.

**Added**
- **The gate ladder.** `.persistent-mode/GATES` holds one command per line, cheapest first. Every gate runs every
  round, all must pass before anything is called done, and `VERIFY.log` records the summary plus each gate's full
  output. `PROGRESS.json` keeps the pass count per round, so "did it improve?" is a number instead of a feeling.
  No `GATES` file means the old single `--verify` still works.
- **The think stage.** When no gate has improved for `--stagnant-after` rounds (default 2), the next prompt opens
  with six questions — which criterion, what is actually known, smallest change, second explanation, exact proof,
  rollback — and the real state. One hypothesis per round. If the think round moves nothing, the run stops with
  `BLOCKED` instead of typing a twentieth guess. `--no-think` disables it.
- **The scope guard.** Work is allowed only if it is an acceptance criterion, a gate, or the fix for one.
  Everything else becomes one line in `.persistent-mode/BACKLOG.md` and is not built; the Director flags scope
  creep as a finding. Production grade now means deeper inside the task, never wider.
- `prompts/think.md`, `templates/GATES`, `templates/BACKLOG.md`, `docs/PRODUCTION_GRADE.md`.
- Audit grew to **17 rules** across 9 targets: `think_stage`, `gates_ladder`, `scope_guard` must be present in
  every tool's rule file, or the audit fails.

**Fixed**
- `AGENTS.md`, `PLAYBOOK`, `GATES`, `BACKLOG.md` and `prompts/think.md` were not reaching the hand-install
  folders: two of my edits to the shared file list had silently not applied. A test now demands all of them in
  every folder.
- `DONE` was trusted whenever `--verify` was absent, even with a failing gate ladder. Gates now count as the check
  everywhere, including the Director's DONE verdict and the post-run audit.

## 1.0.0

First version worth handing to someone else.

**Added**
- **The idle gate.** Rules load on every message, so they used to fire on "hi" and start reading the project.
  Every rule surface now begins by deciding whether the message is a work request: work gets a round, a greeting
  or a question gets a short answer and nothing else. No file reads, no commands, no round, no follow-up question.
  The gate is checked by the auditor (`idle_gate`) for all nine targets, and a test fails if any tool's rule file
  loses it.
- **An upgrade path.** `VERSION`, a `.persistent-mode/INSTALLED.json` manifest, and `scripts/upgrade.py`:
  it updates the rules, restores missing files, never touches `STATE.md`, `TASKS.md`, `VERIFY_CMD` or `PLAYBOOK`,
  and writes `<name>.new` instead of overwriting anything you edited. No-CLI route: re-import the two YAMLs.
- **Honest support matrix** (`docs/SUPPORT.md`): Zoo Code is the only tool with an import; Cline has none and
  ships rules + workflows instead; the read-only Director is enforced only by Zoo and Kilo.
- **`docs/RULES_MODEL.md`**: Zoo's real load order, so "is the mode enough?" has a written answer.

**Fixed**
- The upgrade's own first design recorded a user's edited file hash as ours, so a second run replaced their edit.
  Caught by running it three times in a test; conflicts are now excluded from the manifest.
- `.persistent-mode/PLAYBOOK` was referenced by every rule and created by nothing. It now ships, defaulting to
  `generic`.
