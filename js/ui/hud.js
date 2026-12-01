/** Top bar and bottom dock. */
import { $, el, icon } from '../core/dom.js';
import { data } from '../core/data.js';
import { state, ui, on } from '../core/state.js';
import { settings } from '../core/save.js';
import { select } from '../systems/inventory.js';
import { format } from '../systems/timer.js';
import { play } from '../systems/audio.js';
import { openItem, openJournal, openHint, openPause, openSettings } from './panels.js';

const ibtn = (label, ic, fn, extra = {}) => el('button.ibtn', { type: 'button', 'aria-label': label, title: label, onclick: () => { play('tap'); fn(); }, ...extra }, icon(ic));

function top(actions) {
  if (!state) return;
  const r = data.rooms[state.room];
  $('#topbar').replaceChildren(
    el('div.place', {}, el('span', {}, r.chapter), el('h1', {}, r.name)),
    el('div.tools', {},
      el('span.timer', { hidden: !settings.timer, 'aria-label': 'Time played' }, format(state.seconds)),
      ibtn('Settings', 'gear', () => openSettings()),
      ibtn('Pause', 'pause', () => openPause(actions))));
}
function dock() {
  if (!state) return;
  const slots = Array.from({ length: data.game.inventorySlots }, (_, i) => {
    const id = state.inventory[i];
    if (!id) return el('div.slot.empty', { 'aria-hidden': 'true' });
    const it = data.items[id], on = ui.selected === id;
    return el(`div.slot${on ? '.on' : ''}`, {},
      el('button.pick', { type: 'button', 'data-item': id, 'aria-pressed': String(on), 'aria-label': `${it.name}${on ? ', selected' : ''}`, title: it.name, onclick: () => select(id) }, el('img', { src: it.icon, alt: '', draggable: false })),
      on && el('button.look', { type: 'button', 'aria-label': `Examine ${it.name}`, title: 'Examine', onclick: () => { play('tap'); openItem(id); } }, icon('eye')));
  });
  const sel = ui.selected && data.items[ui.selected];
  const unread = state.journalUnread.length;
  const focused = document.activeElement?.dataset?.item;
  $('#dock').replaceChildren(
    ibtn(unread ? `Journal, ${unread} new` : 'Journal', 'book', openJournal, { 'data-badge': unread || undefined, id: 'btn-journal' }),
    el('div.tray', { role: 'group', 'aria-label': 'Inventory' },
      el('p.held', { 'aria-live': 'polite' }, sel ? `${sel.name} in hand. Choose where to use it.` : ''), el('div.slots', {}, slots)),
    ibtn('Hint', 'candle', openHint, { id: 'btn-hint' }));
  if (focused) $(`#dock [data-item="${focused}"]`)?.focus({ preventScroll: true });
}
export function initHud(actions) {
  const all = () => { top(actions); dock(); };
  on('loaded', all);
  on('settings', all);
  ['inventory', 'selection', 'journal', 'journalRead'].forEach((e) => on(e, dock));
  on('tick', () => { const t = $('#topbar .timer'); if (t) t.textContent = format(state.seconds); });
}
