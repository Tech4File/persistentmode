# Playbook: browser 3D game (three.js, Babylon, WebGL, WebGPU)

## Stage ladder
1. **Boots.** A scene renders in the local browser, camera set, resize handled, one object visible,
   frame loop with a fixed delta time, no console errors.
2. **Engine and budget decisions written down.** Engine and version, renderer settings (pixel ratio cap,
   antialias, shadows), target frame time (16.6 ms), asset format plan (glTF/GLB, textures as
   compressed or power-of-two), and how assets are loaded (lazy, with a loading screen).
3. **Player controller.** Input mapping (keyboard, mouse/pointer-lock, touch), movement relative to
   camera, acceleration/friction, jump with gravity, ground clamp. Physics in pure functions with
   unit tests; no engine calls inside the math.
4. **World and collision.** Level data in a separate module (not scattered through the scene code),
   axis-aligned or sphere collision against those boxes, standing on ground, blocking on walls, no
   tunnelling at high speed (substep or swept test).
5. **Game loop states.** Menu, playing, paused, won, lost. Pause stops simulation but keeps rendering.
   Restart resets all state, not just the position.
6. **Character and animation.** Model or procedural shape, idle/walk/jump states, animation blending,
   turn toward movement direction, hit/feedback reaction. Assets are placeholders with a documented
   slot for the real ones.
7. **Levels and progression.** Data-driven levels, spawn points, exit/win condition, difficulty curve,
   collectibles/scoring persisted per level.
8. **Audio and feel.** Jump/collect/hit sounds, music, volume settings, screen shake or particle
   feedback, coyote time, input buffering. Feel is a feature, not polish.
9. **Performance.** Draw calls, geometry merging/instancing, texture memory, frustum culling, shadow
   cost, measured FPS on a mid laptop, a debug overlay with FPS/draw calls/triangles.
10. **Ship.** Loading screen, settings remembered, touch controls on mobile, README with controls,
    browser support notes, a build that runs from a static server.

## Quality bars
- Simulation math (gravity, velocity, collision, score) lives in modules importable by a test runner,
  with no `document` or engine objects touched.
- Fixed timestep or delta clamping. No physics tied to frame rate.
- Assets loaded through one loader with error handling; a missing file must not white-screen the game.
- Every magic number (gravity, jump velocity, speed, camera distance) is a named constant in one place.
- Pause actually pauses; tab-out does not drain the simulation.

## Verify ideas, strongest first
1. `node --test tests/` on pure modules: gravity integration, jump apex height, collision resolution,
   score rules, level transitions.
2. A headless boot check (Playwright) that loads the page, waits for the canvas and asserts no console
   errors and FPS above a floor.
3. A build/import check: every module resolves, no undefined imports, asset paths exist.
4. Manual play: controls, one full win and one full lose run.

## Common failure modes
- Engine-dependent code everywhere, so nothing can be tested without a browser.
- Frame-rate-dependent movement (faster on a 144 Hz monitor).
- Collision that lets the player fall through thin platforms at speed.
- Everything in `main.js` at 800 lines, no level data separation.
- Assets that only work when served from a specific path; no error handling on load.
- "Polish" before the loop states exist, so pause/restart do not work.

## What the Director should demand per stage
- Stage 2: quote the constants block and the target frame budget.
- Stage 3-4: name the pure module and the exact test that proves it.
- Stage 5: demand a state machine with explicit transitions.
- Stage 6-7: demand level data shape and where a new asset plugs in.
- Stage 9: demand measured numbers (draw calls, FPS on a named machine), not adjectives.
