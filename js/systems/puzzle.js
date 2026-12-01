/** Puzzle rules, independent of how a puzzle is drawn. */
import { state, commit, check } from '../core/state.js';
import { data } from '../core/data.js';
import { run } from '../core/effects.js';

export const isSolved = (id) => state.solved.includes(id);

/** Discoveries gate the lock: the right figures mean nothing until every requirement holds. */
export function attempt(id, value) {
  const p = data.puzzles[id];
  if (isSolved(id)) return { ok: true, text: p.success.text };
  const unmet = p.requires.find((r) => !check(r.when));
  if (unmet) return { ok: false, text: unmet.fail };
  if (value !== p.solution) {
    commit((s) => { s.attempts++; });
    return { ok: false, text: `${p.wrong[(state.attempts - 1) % p.wrong.length]} Try another combination.` };
  }
  return { ok: true, text: p.success.text };
}
export function complete(id) {
  const p = data.puzzles[id];
  commit((s) => { if (!s.solved.includes(id)) s.solved.push(id); s.flags[p.solvedFlag] = true; }, 'world');
  run(p.success.effects);
}
