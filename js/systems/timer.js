/** Counts play time. Pauses with the game; whether it is shown is a setting. */
import { state, emit } from '../core/state.js';
import { saveNow } from '../core/save.js';

let running = false, held = false;
export const setRunning = (v) => { running = v; };
export const hold = (v) => { held = v; };
export const format = (s) => [s / 3600 | 0, (s / 60 | 0) % 60, s % 60].filter((v, i) => i || v).map((v) => String(v).padStart(2, '0')).join(':');

export function initTimer() {
  setInterval(() => {
    if (!running || held || document.hidden || !state) return;
    state.seconds++;
    emit('tick');
    if (state.seconds % 10 === 0) saveNow();
  }, 1000);
}
