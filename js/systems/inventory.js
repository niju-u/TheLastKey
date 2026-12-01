/** Inventory selection and using items on objects. */
import { state, ui, emit, check } from '../core/state.js';
import { data } from '../core/data.js';
import { run } from '../core/effects.js';
import { play } from './audio.js';

export function select(id) {
  ui.selected = ui.selected === id || !state.inventory.includes(id) ? null : id;
  play('select');
  emit('selection');
}
export function clearSelection() { if (ui.selected) { ui.selected = null; emit('selection'); } }

/** Returns { ok, text, image } describing what happened. */
export function useOn(itemId, object) {
  const rule = object.useItem?.[itemId];
  if (!rule || !check(rule.when)) {
    play('wrong');
    return { ok: false, text: `${object.wrongItem} (${data.items[itemId].name})` };
  }
  run(rule.effects);
  clearSelection();
  emit('selection');
  return { ok: true, text: rule.text, image: rule.image };
}
