// Level data. Everything the world is made of lives here, not in main.mjs.
// Solids are { x, y, w, h } where y is the TOP edge; boxOf() gives the box for physics.

export const LEVEL_ONE = {
  name: "Courtyard",
  spawn: { x: 0, y: 3 },
  solids: [
    { x: -12, y: 0, w: 24, h: 1 },    // ground, top edge at y = 0
    { x: 4, y: 3, w: 4, h: 0.5 },     // platform, top edge at y = 2.5
    { x: -6, y: 5.5, w: 3, h: 0.5 },  // higher platform
    { x: 9, y: 6, w: 0.6, h: 6 },     // wall
  ],
  coins: [
    { id: "c1", x: 5, y: 3.2, value: 10 },
    { id: "c2", x: -5, y: 6.6, value: 10 },
    { id: "c3", x: 12, y: 0.8, value: 25 },
  ],
  exit: { x: 2, y: 0.6, w: 1, h: 1.2 },
};

export const LEVELS = [LEVEL_ONE];

export function boxOf(solid) {
  return { x: solid.x, y: solid.y - solid.h, w: solid.w, h: solid.h };
}
