# Goal

A small to-do app that actually works from the terminal: reminders with due dates that survive a
restart, a usable CLI, and no crashes on bad input. The repository already has the core store and its
tests. `tests/test_due_dates.py` is written but failing: that is the work.

## Acceptance criteria
- [ ] `python3 -m pytest -q` passes with zero failures, and no test was deleted or weakened.
- [ ] `Todo` has a `due` date (optional), and `add()` accepts it.
- [ ] `store.overdue(today=...)` returns only unfinished to-dos whose due date is before today.
- [ ] `store.by_due()` sorts by due date, with undated items last, keeping insertion order otherwise.
- [ ] `store.save(path)` and `TodoStore.load(path)` round-trip to JSON, including dates; a missing or
      corrupt file raises a clear error instead of a traceback.
- [ ] A CLI `python3 app.py add "text" [--due YYYY-MM-DD]`, `list`, `done ID`, `rm ID` works and prints
      readable output; bad arguments exit non-zero with a message.
- [ ] README shows the four commands with example output.
- [ ] Money-free, dependency-free apart from pytest: no new third-party packages.

## Constraints
- Keep changes inside this folder. Python standard library only (pytest for tests).
- Verify command: `python3 -m pytest -q` (see `.persistent-mode/VERIFY_CMD`).
