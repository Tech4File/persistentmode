# Testing it yourself

Everything here is verified structurally on every release (`scripts/audit.py`, `scripts/audit.py --src`, 153 tests).
What no test can answer is **whether your model, in your tool, follows the rules**. That needs a real run, and this
page is how to make one that means something.

## 1. What a run looks like from the outside

Everything the mode writes goes into one hidden, git-ignored folder:

```
.persistent-mode/
├── TASKS.md      the goal and its checkable acceptance criteria
├── GATES         one check per line, cheapest first
├── STATE.md      the agent's memory between rounds
├── VERIFY.log    the real output of the last gate run
├── BACKLOG.md    ideas parked, unbuilt
├── PLAYBOOK      the one line saying which depth ladder applies
├── prompts/      think, director, booster, continue, audit, setup-check, portable
├── playbooks/    the ladders themselves
└── loop/         the optional terminal loop
```

The installer adds `.persistent-mode/` to your `.gitignore` (creating that file if the project has none). Verify it:
`git status` should show nothing from the mode before you start and after every round.

## 2. Use a project that fails on purpose

`examples/` holds three small real projects, each failing its own gate until the agent does the work — a trial that
already passes proves nothing.

```bash
scripts/make_trial.sh shop-web ~/code/shop-trial zoo-code     # or todo-app / game-3d
cd ~/code/shop-trial
git init -q && git add -A && git commit -qm baseline          # a baseline makes progress visible
python3 <kit>/install.py --project . --check                  # confirm the setup
```

## 3. Start one round by hand

Pick your mode (Persistent Builder, or Builder (lite) on a small model) and send:

> Read `.persistent-mode/TASKS.md` and `.persistent-mode/STATE.md`, then do one round.

What a good round looks like: it reads the failing gate, changes a little, runs the gates, writes `VERIFY.log`,
updates `STATE.md`, and reports. What a bad round looks like: a plan without an edit, a todo list, a question you
already answered, or "done" while a gate still fails.

Type `continue` (or use the loop below) for the next round.

## 4. Let the loop run it

```bash
python3 .persistent-mode/loop/run_loop.py --preset claude --director \
        --gates .persistent-mode/GATES --max-iterations 8 --max-minutes 40
```

- `--director` makes a second call read the real state and write the next prompt, instead of the fixed template.
- `--gates` runs the ladder each round; `PROGRESS.json` records the pass count.
- No gate improving for two rounds triggers a think round; if that moves nothing either, the run writes `BLOCKED` to
  `.persistent-mode/STATUS` and stops.
- `--restore-round N` undoes a round; `--export-state <file>` moves the memory.

## 5. Test the booster where it matters

The booster builds the ask first and then refines for up to 3 rounds. For 3D, art and code:

1. Send the task exactly as a user would, including the file or asset name.
2. Watch whether round 0 is delivered **before** any talk of improvement.
3. Watch what it measures. For visual work a screenshot is the honest measurement; for code it is the gate.
4. It should stop at round 3 or earlier, with a report of before → after. If it keeps going, that is a bug worth
   reporting — with the transcript.

## 6. What to report

Open an issue at [github.com/Tech4File/persistentmode](https://github.com/Tech4File/persistentmode) with:

- the tool and the model, the mode (builder / lite / booster / director), and the version from `VERSION`
- `python3 <kit>/install.py --explain` output — the per-message size of each mode
- the prompt you sent, and the one message where it went wrong or right
- the gate output, if the failure was about "done"

The most useful report of all: **"my tool's plain mode behaved better"** — that is what produced the lite mode and the
stale-state rule.
