/** Limited hints that follow progress. A hint already bought can be re-read freely. */
import { state, commit, firstMatch } from '../core/state.js';
import { data } from '../core/data.js';

const key = (h) => `${state.room}/${h.id}`;
export const current = () => firstMatch(data.rooms[state.room].hints);
export const remaining = () => data.game.hintsPerChapter - state.hintsUsed.filter((k) => k.startsWith(`${state.room}/`)).length;
export const isOpen = (h) => h.free || state.hintsUsed.includes(key(h));
export function reveal(h) {
  if (!isOpen(h) && remaining() > 0) commit((s) => { s.hintsUsed.push(key(h)); });
  return isOpen(h);
}
