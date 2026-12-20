# Contributing

The project is public domain ([The Unlicense](LICENSE)) — contributions are offered under the same terms, with no
contributor agreement and no attribution requirement.

## The one thing to read first

Every rule lives **twice by design**: once in the shared `AGENTS.md`, and once in each place a tool actually reads
(`integrations/zoo-roo/rules-persistent-builder/`, `prompts/director.md`, `prompts/booster.md`, the Kilo/Cline/Claude/
Antigravity files, and the four modes in `integrations/zoo-roo/roomodes.json`). They drift unless something checks
them, which is what `scripts/audit.py` is for.

So a rule change is three parts:

1. **The text** — in `AGENTS.md` and in the per-mode file(s) that need it.
2. **The rule** — a regex in `scripts/audit.py` (`RULES`, or `BOOSTER_RULES` for the booster's own loop). A rule with
   no regex is not enforced, and rots within two releases.
3. **The check** — run the four commands below and fix whatever they name.

## The four commands

```bash
python3 scripts/build_integrations.py      # regenerate every target from prompts/portable.md
python3 scripts/audit.py                   # 33 rules x 9 targets, installed into a temp folder
python3 scripts/audit.py --src             # the same matrix against the repository's own sources
python3 -m unittest discover -s tests      # the whole suite
python3 scripts/package.py --check         # the release zip is up to date
```

`scripts/audit.py --matrix` prints the rule × target grid, which is the quickest way to see what a change reaches.

## What makes a good change

- **Measured, not asserted.** The mode's instruction cost is printed by `install.py --explain`; a change that adds
  text to a mode should say what it costs per message. The lite mode has a size budget and the booster must stay
  under half the builder's weight — both are tests.
- **An example path, never a real one.** Documentation uses `~/code/<project>`. A test fails if a home path uses
  anything else, or if a private folder name appears anywhere.
- **Plain documentation.** The README is read by strangers: describe the project, not the process of writing it. Two
  tests enforce that too.
- **One rule per idea.** Eight enforced rules beat twenty aspirational ones; a model buried in instructions stops
  following the user.

## Reporting instead of coding

A report is a contribution. What is most useful:

- **"my tool's plain mode behaved better"** — with the tool, the model, and the message where it went wrong.
- A bug: what you typed, what happened, what you expected, plus `install.py --explain` output and the value in
  `VERSION`.
- A disagreement with the design, including the argument that large rule files make models worse. That argument has
  already changed this project twice.

Issues and discussions: [github.com/Tech4File/persistentmode](https://github.com/Tech4File/persistentmode).
