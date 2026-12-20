# Examples

Three small, real projects used as trial fixtures. Each one **fails its own gate on purpose** — that failure is the
task an agent is meant to solve, which is what makes them useful for testing a mode rather than just reading about it.

| Example | What it is | The gate that fails first |
|---|---|---|
| `todo-app` | Python to-do app: due dates, sorting, JSON persistence, CLI | `python3 -m pytest -q` |
| `shop-web` | Storefront: integer-cent money, discounts, stock, labels, `localStorage` | `node --test tests/` and a structure check |
| `game-3d` | three.js platformer: collision, tunnelling, coyote time, pause/win, offline assets | `node --test tests/` and a structure check |

Each example keeps its job in the normal place — `.persistent-mode/TASKS.md` (the goal and its checkable criteria),
`.persistent-mode/GATES` (one check per line), `.persistent-mode/STATE.md` (memory) — so it behaves exactly like a
project that has been installed into. Unlike a real project, these job folders are committed: they are fixtures.

Copy one and install into it:

```bash
scripts/make_trial.sh shop-web ~/code/shop-trial zoo-code
cd ~/code/shop-trial && git init -q && git add -A && git commit -qm baseline
```

`tests/test_examples.py` runs all three every release and fails if any of them starts passing: a trial that already
passes proves nothing.
