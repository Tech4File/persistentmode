# Goal

A playable 3D platformer in the browser: solid movement, real collision, collectible coins, a win
condition, and a frame budget it actually keeps. Today it renders a scene and the player falls through
the world. Making it a game is the work.

## Acceptance criteria
- [ ] `node --test tests/` and `python3 scripts/check_game.py` both pass. No test deleted or weakened.
- [ ] Player lands on solids and cannot pass through them; a fast fall cannot tunnel a thin platform.
- [ ] Jumping into the underside of a platform stops upward velocity and the player drops back.
- [ ] Coyote time works: a jump is still allowed within `COYOTE_TIME` of walking off an edge.
- [ ] All simulation lives in `src/physics.mjs` (no `THREE`, no `document`), covered by unit tests.
- [ ] Coins are collected once each, the score adds up, and the HUD shows score and time.
- [ ] Reaching the exit wins only when every coin is collected; the game then shows a win state.
- [ ] Game states exist: playing, paused (Esc), won. Pause stops simulation and keeps rendering.
- [ ] Movement is frame-rate independent: the same behaviour at 30, 60 and 144 Hz (mock the dt in tests).
- [ ] three.js is vendored into `vendor/` so the game runs offline, pinned to one version.
- [ ] A debug overlay (F3) shows FPS, draw calls and triangles; measured numbers go in the README.
- [ ] Touch controls work at a phone-sized viewport (left/right/jump), no layout overflow.
- [ ] README documents controls, the level format, and how to add a second level.

## Rules
- Tuning numbers (gravity, jump, speed, camera distance) are named constants in one place.
- Level content is data in `src/level.mjs`; `main.mjs` only wires things together.
- No new dependencies beyond three.js. No build step.

## Constraints
- Verify: `.persistent-mode/VERIFY_CMD` (`node --test tests/` plus the structure checks; a browser is not required).
