# todo-app (trial project)

A deliberately unfinished to-do app for testing persistent mode.

```bash
python3 -m pytest -q     # 4 pass, 4 fail: the failing ones are the work
```

## What exists
- `app.py` — `Todo`, `TodoStore` (add, all, get, complete, remove, pending)
- `tests/test_core.py` — passing tests for the parts that exist
- `tests/test_due_dates.py` — spec-first tests for due dates, sorting, and save/load: failing on purpose

## What is missing
Due dates, overdue detection, sorted listing, JSON persistence, a CLI, and a README with real output.
Full criteria are in `TASKS.md`.

## Usage
Not implemented yet (part of the task).
