import * as THREE from "three";
import { LEVEL_ONE, boxOf } from "./level.mjs";
import { createPlayer, stepPlayer, substepsFor, jump } from "./physics.mjs";
import { formatScore, formatTime, collectCoin, reachedExit } from "./hud.mjs";

const CAMERA_DISTANCE = 9;
const CAMERA_HEIGHT = 4;

const canvas = document.querySelector("#game");
const hud = document.querySelector("#hud");

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); // cap: 4K screens must not tank the frame rate

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x1b1f27);

const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 100);

const light = new THREE.DirectionalLight(0xffffff, 1.6);
light.position.set(6, 12, 8);
scene.add(light, new THREE.AmbientLight(0x8899aa, 0.7));

const solidMaterial = new THREE.MeshStandardMaterial({ color: 0x4a5568 });
for (const solid of LEVEL_ONE.solids) {
  const b = boxOf(solid);
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(b.w, b.h, 2), solidMaterial);
  mesh.position.set(b.x + b.w / 2, b.y + b.h / 2, 0);
  scene.add(mesh);
}

const playerMesh = new THREE.Mesh(
  new THREE.CapsuleGeometry(0.4, 1.0, 4, 12),
  new THREE.MeshStandardMaterial({ color: 0xf2b544 })
);
scene.add(playerMesh);

const coinMeshes = new Map();
for (const coin of LEVEL_ONE.coins) {
  const mesh = new THREE.Mesh(
    new THREE.TorusGeometry(0.22, 0.07, 8, 16),
    new THREE.MeshStandardMaterial({ color: 0xffd166, metalness: 0.6, roughness: 0.3 })
  );
  mesh.position.set(coin.x, coin.y, 0);
  coinMeshes.set(coin.id, mesh);
  scene.add(mesh);
}

const player = createPlayer(LEVEL_ONE.spawn);
const state = { score: 0, taken: [], won: false, elapsed: 0 };

const input = { left: false, right: false, jump: false };
const KEYMAP = {
  ArrowLeft: "left", KeyA: "left", ArrowRight: "right", KeyD: "right",
  Space: "jump", ArrowUp: "jump", KeyW: "jump",
};
addEventListener("keydown", (e) => {
  const k = KEYMAP[e.code];
  if (!k) return;
  if (k === "jump" && !input.jump) jump(player);
  input[k] = true;
  e.preventDefault();
});
addEventListener("keyup", (e) => {
  const k = KEYMAP[e.code];
  if (k) input[k] = false;
});

function resize() {
  const w = canvas.clientWidth || innerWidth;
  const h = canvas.clientHeight || innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
resize();

const clock = new THREE.Clock();

function frame() {
  const dt = Math.min(clock.getDelta(), 0.1); // clamp so a background tab cannot teleport the player
  const steps = substepsFor(dt);
  const step = dt / steps;
  for (let i = 0; i < steps; i++) {
    stepPlayer(player, input, step, LEVEL_ONE);
    state.elapsed += step;
    for (const coin of LEVEL_ONE.coins) {
      if (Math.hypot(coin.x - player.x, coin.y - player.y) < 0.6) collectCoin(state, coin);
    }
    if (reachedExit(state, LEVEL_ONE.exit, player)) state.won = true;
  }

  playerMesh.position.set(player.x, player.y, 0);
  camera.position.set(player.x, player.y + CAMERA_HEIGHT, CAMERA_DISTANCE);
  camera.lookAt(player.x, player.y + 0.8, 0);

  for (const [id, mesh] of coinMeshes) {
    if (state.taken.includes(id)) mesh.visible = false;
    else mesh.rotation.y += dt * 2;
  }

  hud.textContent =
    `Score ${formatScore(state.score)}  Time ${formatTime(state.elapsed)}` + (state.won ? "  - CLEARED" : "");
  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
frame();
