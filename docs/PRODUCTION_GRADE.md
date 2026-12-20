# Production grade, without inventing scope

Two ways a long run fails: it stops at "it works" (demo-grade), or it wanders off building a better project
nobody asked for. The gates and the scope guard are the two walls that keep it in the lane.

## 1. The gate ladder

`.persistent-mode/GATES` — one command per line, cheapest first:

```
# 1. the thing that must never break
npm test
# 2. types
npx tsc --noEmit
# 3. lint, zero warnings
npx eslint . --max-warnings 0
# 4. it still builds
npm run build
# 5. nothing obviously unsafe shipped
npm audit --audit-level=high
```

Every gate runs, every round. Not just the first failure: knowing the ladder is 3/5 tells you whether a round
moved anything, which a single exit code cannot. `VERIFY.log` gets a summary block plus each gate's full output,
so the Director reads facts instead of a claim.

**Done means every gate passes.** One failing gate is not done, whatever the model says.

Empty or missing `GATES` → the loop falls back to the single `VERIFY_CMD`, so nothing that worked before breaks.

### Why a ladder and not a score

A pass count is comparable between rounds. `PROGRESS.json` keeps the last 50 rounds, so the loop can answer the
only question that matters when a run slows down: *did the project get better, or did it just get busier?*

## 2. The think stage

When no gate has improved for `--stagnant-after` rounds (default 2), the next prompt does not say "continue". It
opens with the six questions from `prompts/think.md` and the real state:

```
# THINK FIRST — no gate has improved for 2 rounds
Verified state: 1/2 gates pass. Improved 2 round(s) ago. Still failing: npx tsc --noEmit
```

Then: which criterion, what is actually known, the smallest change, the second explanation, the exact proof, the
rollback. One hypothesis per round.

If the think round also moves no gate, the run **stops** and writes `BLOCKED` to `.persistent-mode/STATUS`. A
loop that keeps typing after its own plan failed is not persistent, it is expensive.

`--no-think` turns the whole mechanism off. `--stagnant-after 4` makes it more patient.

## 3. The scope guard

Something may be built only if it is:

- **a)** an acceptance criterion in `TASKS.md`
- **b)** a gate in `.persistent-mode/GATES`
- **c)** the fix for a failure of one of those

Everything else — a nicer stack, an unrequested refactor, a feature that "would obviously help" — becomes **one
line in `.persistent-mode/BACKLOG.md`** and is not built. The Director is told to flag scope creep as a finding,
so it shows up in `AUDIT.md` rather than in the diff.

This is what keeps "production grade" from meaning "whatever the model felt like building". The ladder raises
quality **inside** the task; the backlog holds everything else, unbuilt, for you to decide.

## 4. What production grade actually means per round

After the check, the round closes the single biggest gap still inside the task:

| Axis | The question |
|---|---|
| tested | is the criterion covered by a test, not just working once? |
| edges | empty, loading, error, retry, offline, double submit |
| data | one source of truth; money in integer minor units; time in UTC |
| safety | boundary input validated; no secrets in code; no unescaped output |
| failure | errors surfaced, not swallowed by a catch-all |
| performance | measured against a budget, not assumed |
| accessibility | labelled controls, keyboard paths, visible focus |
| docs | the README run steps are still true |

One per round. The playbooks turn this into a stage ladder per project type (web app, 3D game, CLI).

## 5. How you know it is working

```bash
python3 .persistent-mode/loop/run_loop.py --cmd "claude -p" --director --gates .persistent-mode/GATES
```

Watch for three lines: `gates 3/5 pass` moving up, `THINK FIRST` appearing only when it stalls, and `BLOCKED` in
`STATUS` instead of a twentieth identical round.
