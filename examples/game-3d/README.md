# game-3d (trial project)

A deliberately incomplete 3D browser game for testing persistent mode. three.js through an import map,
no build step.

```bash
python3 -m http.server 8000     # then open http://localhost:8000 (needs internet for three.js at first)
node --test tests/              # 9 pass, 4 fail: the failing ones are the work
python3 scripts/check_game.py   # structure checks
```

## Controls
A / D or arrow keys to move, Space to jump. Pause and touch controls are not implemented yet.

## What exists
- `src/physics.mjs` - pure simulation: gravity, input acceleration, jump, substeps. Collision resolution
  is stubbed, which is why the player falls through the floor.
- `src/level.mjs` - level data: solids, coins, spawn, exit.
- `src/hud.mjs` - scoring and formatting; the win condition is stubbed.
- `src/main.mjs` - renderer, camera, fixed loop, input.
- `tests/physics.test.mjs` - simulation and scoring tests (some failing on purpose).
- `scripts/check_game.py` - structure checks: imports resolve, physics stays engine-free, no magic numbers.

## What is missing
Collision resolution, tunnel prevention, coyote time, pause and win states, vendored three.js, debug
overlay, touch controls. Full criteria in `TASKS.md`.
