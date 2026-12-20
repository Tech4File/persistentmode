// HUD and scoring rules. Pure functions so they can be tested without a browser.
export function formatScore(score) {
  return String(score).padStart(3, "0");
}

export function formatTime(seconds) {
  const s = Math.max(0, Math.floor(seconds));
  const m = Math.floor(s / 60);
  return `${m}:${String(s % 60).padStart(2, "0")}`;
}

export function collectCoin(state, coin) {
  if (state.taken.includes(coin.id)) return 0;
  state.taken.push(coin.id);
  state.score += coin.value;
  return coin.value;
}

// TODO: reaching the exit with every coin collected wins; without them it does not.
export function reachedExit(state, exit, player) {
  return false;
}

export function isWon(state) {
  return state.won === true;
}
