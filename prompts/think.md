# Think stage — before you touch a file


One hypothesis per round. Six lines, to yourself, then act.

1. **Which criterion or gate is this round about?** Quote it from `.persistent-mode/TASKS.md` or name the failing line from
   `VERIFY.log`. If you cannot, this round is not a round.
2. **What do I know for certain?** Only from `VERIFY.log`, `STATE.md`, and the files you actually read this
   round. Everything else is a guess, and guesses are how a loop burns an hour.
3. **The smallest change that could make it pass.** One hypothesis. If the change touches more than a handful of
   lines, it is two rounds.
4. **The second hypothesis.** What else explains the same failure? If you cannot name one, you have not read
   enough of the code — read the caller.
5. **How will I know?** The exact command, and the exact line of its output that will change. "It looks right" is
   not a measurement.
6. **How do I undo it?** The files you are about to change. That is your rollback.

## Reflect — after the check, before you record

Production grade is not more features. It is the same feature, done properly. Take the stage from the playbook and
look for the single biggest gap:

- **tested** — the criterion is covered by a test, not merely working once
- **edges** — empty, loading, error, retry, offline, double submit
- **data** — one source of truth, money in integer minor units, time in UTC, no duplicated derived state
- **safety** — input validated at the boundary, no secrets in code, no unescaped output
- **failure** — errors surfaced where a human will see them, not swallowed by a catch-all
- **performance** — measured against a budget, not assumed
- **accessibility** — labelled controls, keyboard paths, visible focus
- **docs** — the run steps in the README are still true after your change

Pick the biggest gap that is also this round's step. Fixing any of the above is allowed only under the scope guard
below.

## Scope guard

Your job is the user's task, not a better project.

Something may be built only if it is:

- **a)** an acceptance criterion in `.persistent-mode/TASKS.md`, or
- **b)** a gate in `.persistent-mode/GATES`, or
- **c)** the fix for a failure of one of those.

Everything else — a nicer stack, a refactor nobody asked for, a feature that "would obviously help" — is written
as **one line in `.persistent-mode/BACKLOG.md`** and is not built. One line, no code. The user decides later.
Moving feasibility work into the backlog is not a failure; inventing scope is.
