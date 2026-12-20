// node --test tests/  - pure simulation and scoring rules, no browser needed.
import test from "node:test";
import assert from "node:assert/strict";
import {
  createPlayer, stepPlayer, jump, applyGravity, substepsFor, playerBox, aabbOverlap,
  TERMINAL_VELOCITY, MOVE_SPEED, MAX_STEP, JUMP_VELOCITY,
} from "../src/physics.mjs";
import { LEVEL_ONE, boxOf } from "../src/level.mjs";
import { formatScore, formatTime, collectCoin, reachedExit } from "../src/hud.mjs";

const idle = { left: false, right: false, jump: false };

test("gravity accelerates downward and clamps at terminal velocity", () => {
  const p = createPlayer({ x: 0, y: 50 });
  applyGravity(p, 0.1);
  assert.ok(p.vy < 0);
  applyGravity(p, 10);
  assert.equal(p.vy, -TERMINAL_VELOCITY);
});

test("holding right reaches move speed and never exceeds it", () => {
  const p = createPlayer({ x: 0, y: 100 });
  for (let i = 0; i < 200; i++) stepPlayer(p, { ...idle, right: true }, 1 / 60, LEVEL_ONE);
  assert.ok(p.x > 0);
  assert.ok(Math.abs(p.vx) <= MOVE_SPEED + 1e-9);
});

test("jump only works from the ground and sets upward velocity", () => {
  const p = createPlayer();
  p.onGround = true;
  assert.equal(jump(p), true);
  assert.equal(p.vy, JUMP_VELOCITY);
  assert.equal(p.onGround, false);
  assert.equal(jump(p), false);
});

test("substeps keep every step under the max step length", () => {
  assert.ok(substepsFor(0.05) >= Math.ceil(0.05 / MAX_STEP));
  assert.equal(substepsFor(0.001), 1);
});

test("aabb overlap detects overlapping vs separate boxes", () => {
  assert.equal(aabbOverlap({ x: 0, y: 0, w: 1, h: 1 }, { x: 0.5, y: 0.5, w: 1, h: 1 }), true);
  assert.equal(aabbOverlap({ x: 0, y: 0, w: 1, h: 1 }, { x: 2, y: 0, w: 1, h: 1 }), false);
});

test("player lands on the ground instead of falling through", () => {
  const p = createPlayer({ x: 0, y: 4 });
  for (let i = 0; i < 240; i++) stepPlayer(p, idle, 1 / 60, LEVEL_ONE);
  assert.equal(p.onGround, true);
  assert.ok(Math.abs(p.y) < 0.2, `expected to rest at y~0, got ${p.y}`);
});

test("a fast fall cannot tunnel through a thin platform", () => {
  const p = createPlayer({ x: 6, y: 8 });
  p.vy = -TERMINAL_VELOCITY;
  stepPlayer(p, idle, 1 / 20, LEVEL_ONE);
  assert.ok(p.y >= 2, `fell through the platform with top edge y=2.5, ended at ${p.y}`);
});

test("jumping under a ceiling stops upward velocity", () => {
  const p = createPlayer({ x: 6, y: 1 });
  p.onGround = true;
  jump(p);
  let highest = p.y;
  for (let i = 0; i < 60; i++) {
    stepPlayer(p, idle, 1 / 60, LEVEL_ONE);
    highest = Math.max(highest, p.y);
  }
  assert.ok(highest < 2.5, `head went through the platform above: reached y=${highest.toFixed(2)}`);
});

test("player box is centred on the player position", () => {
  const box = playerBox(createPlayer({ x: 3, y: 5 }));
  assert.ok(box.x < 3 && box.x + box.w > 3 && box.y < 5 && box.y + box.h > 5);
});

test("level solids convert to boxes with y as the bottom edge", () => {
  const b = boxOf({ x: 0, y: 2, w: 4, h: 0.5 });
  assert.deepEqual(b, { x: 0, y: 1.5, w: 4, h: 0.5 });
});

test("score formatting pads to three digits and time as m:ss", () => {
  assert.equal(formatScore(25), "025");
  assert.equal(formatTime(5), "0:05");
  assert.equal(formatTime(125), "2:05");
});

test("a coin can only be collected once", () => {
  const state = { score: 0, taken: [], won: false };
  assert.equal(collectCoin(state, { id: "c1", value: 10 }), 10);
  assert.equal(collectCoin(state, { id: "c1", value: 10 }), 0);
  assert.equal(state.score, 10);
});

test("the exit does not count as won until every coin is taken", () => {
  const state = { score: 0, taken: [], won: false };
  assert.equal(reachedExit(state, LEVEL_ONE.exit, { x: 2, y: 0.5 }), false);
  for (const c of LEVEL_ONE.coins) collectCoin(state, c);
  assert.equal(reachedExit(state, LEVEL_ONE.exit, { x: 2, y: 0.5 }), true);
});
