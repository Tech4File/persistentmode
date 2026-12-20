// Pure simulation. No three.js, no DOM: this module must stay importable by node --test.
// Units: world units per second. Y is up.

export const GRAVITY = 2400;
export const MOVE_SPEED = 260;
export const ACCELERATION = 1800;
export const FRICTION = 2200;
export const JUMP_VELOCITY = 820;
export const TERMINAL_VELOCITY = 1600;
export const MAX_STEP = 1 / 120;      // never simulate a step longer than this
export const PLAYER_HALF_W = 0.4;
export const PLAYER_HALF_H = 0.9;
export const COYOTE_TIME = 0.08;

export function createPlayer(spawn = { x: 0, y: 0 }) {
  return { x: spawn.x, y: spawn.y, vx: 0, vy: 0, onGround: false, coyote: 0 };
}

export function substepsFor(dt) {
  return Math.max(1, Math.ceil(dt / MAX_STEP));
}

export function playerBox(p) {
  return { x: p.x - PLAYER_HALF_W, y: p.y - PLAYER_HALF_H, w: PLAYER_HALF_W * 2, h: PLAYER_HALF_H * 2 };
}

export function aabbOverlap(a, b) {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
}

export function jump(p) {
  if (!p.onGround && p.coyote <= 0) return false;
  p.vy = JUMP_VELOCITY;
  p.onGround = false;
  p.coyote = 0;
  return true;
}

// Horizontal movement with acceleration and friction.
export function applyInput(p, input, dt) {
  const dir = (input.right ? 1 : 0) - (input.left ? 1 : 0);
  if (dir !== 0) {
    p.vx += dir * ACCELERATION * dt;
    p.vx = Math.max(-MOVE_SPEED, Math.min(MOVE_SPEED, p.vx));
  } else {
    const drop = FRICTION * dt;
    p.vx = Math.abs(p.vx) <= drop ? 0 : p.vx - Math.sign(p.vx) * drop;
  }
  return p;
}

export function applyGravity(p, dt) {
  p.vy -= GRAVITY * dt;
  if (p.vy < -TERMINAL_VELOCITY) p.vy = -TERMINAL_VELOCITY;
  return p;
}

// TODO: move the player along X, then push it out of any solid box it now overlaps.
export function resolveX(p, level) {
  return p;
}

// TODO: move along Y, land on top of solids (set onGround, zero vy), stop under ceilings.
// Also handle the case where a fast fall would pass through a thin platform in one step.
export function resolveY(p, level) {
  return p;
}

export function stepPlayer(p, input, dt, level) {
  applyInput(p, input, dt);
  applyGravity(p, dt);
  p.x += p.vx * dt;
  resolveX(p, level);
  p.y += p.vy * dt;
  resolveY(p, level);
  p.coyote = p.onGround ? COYOTE_TIME : Math.max(0, p.coyote - dt);
  return p;
}
