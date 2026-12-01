/** LocalStorage persistence for progress and settings. */
import { state, on, fresh } from './state.js';

const SAVE = 'thelastkey.save', SETTINGS = 'thelastkey.settings';
export let available = true;

function read(key) {
  try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
}
function write(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); available = true; } catch { available = false; }
}

/** Accept a save only if it has the right shape, so a damaged one can't crash the game. */
export function readSave(startRoom) {
  const s = read(SAVE);
  const base = fresh(startRoom);
  if (!s || typeof s !== 'object' || s.version !== base.version) return null;
  const ok = Object.entries(base).every(([k, v]) => k in s && typeof s[k] === typeof v && Array.isArray(s[k]) === Array.isArray(v) && s[k] !== null);
  return ok ? s : null;
}
export const saveNow = () => { if (state) write(SAVE, state); };
export const eraseSave = () => { try { localStorage.removeItem(SAVE); } catch { /* storage blocked */ } };

const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const settings = { master: 0.8, ambience: 0.7, effects: 0.8, muted: false, timer: false, markers: true, flashes: !reduced, ...(read(SETTINGS) ?? {}) };
export const saveSettings = () => write(SETTINGS, settings);

export function startAutosave() {
  on('changed', saveNow);
  addEventListener('pagehide', saveNow);
  document.addEventListener('visibilitychange', () => document.hidden && saveNow());
}
