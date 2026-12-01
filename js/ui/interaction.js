/** Contextual object panel: name, description, close-up and the actions available right now. */
import { $, el, icon } from '../core/dom.js';
import { data } from '../core/data.js';
import { state, ui, check, firstMatch, on } from '../core/state.js';
import { run } from '../core/effects.js';
import { useOn } from '../systems/inventory.js';
import { play } from '../systems/audio.js';
import { currentRoom } from '../systems/room.js';

let open = null;      // { obj, text, image, pending, tone, back }
export const panelOpen = () => !!open;
const image = (name) => `assets/img/${currentRoom().id}/${name}.webp`;

/** Clicking an object with an item in hand uses the item straight away. */
export function openObject(obj) {
  play('tap');
  open = { obj, back: document.activeElement };
  if (ui.selected) use();
  else render();
  $('#panel-root .panel')?.focus({ preventScroll: true });
}
export function closePanel() {
  if (!open) return;
  const { back } = open;
  open = null;
  $('#panel-root').replaceChildren();
  if (back?.isConnected) back.focus({ preventScroll: true });
}
function use() {
  const r = useOn(ui.selected, open.obj);
  Object.assign(open, { text: r.text, image: r.image, tone: r.ok ? 'good' : 'bad', pending: null });
  render();
}
function act(a) {
  play('tap');
  const here = open;
  Object.assign(here, { text: a.text, image: a.image, tone: '', pending: a.collect ? a : null });
  run(a.effects);
  if (open === here) render();
}
function collect(a) {
  open.pending = null;
  Object.assign(open, { text: a.collectText, image: undefined, tone: 'good' });
  run([{ giveItem: a.collect }, ...a.collectEffects]);
  render();
}
function render() {
  if (!open) return;
  const { obj, pending } = open, view = firstMatch(obj.views);
  const btn = (label, ic, fn, cls = '') => el(`button.act${cls}`, { type: 'button', onclick: fn }, icon(ic), el('span', {}, label));
  const acts = pending
    ? [btn(pending.collectLabel, 'hand', () => collect(pending), '.primary')]
    : obj.actions.filter((a) => check(a.when)).map((a) => btn(a.label, a.icon, () => act(a), a.primary ? '.primary' : ''));
  if (!pending && ui.selected) acts.unshift(btn(`Use ${data.items[ui.selected].name}`, 'key', use, '.primary'));
  const src = image(open.image ?? view.image);
  const old = $('#panel-root .panel');
  const tip = !ui.selected && !pending && obj.useItem && Object.entries(obj.useItem).some(([, r]) => check(r.when)) && state.inventory.length > 0;
  const panel = el('section.panel', { role: 'dialog', 'aria-label': obj.name, tabindex: '-1' },
    el('div.shot', {}, el('img', { src, alt: '' })),
    el('div.info', {},
      el('h2', {}, obj.name),
      el(`p.desc${open.tone ? `.${open.tone}` : ''}`, { 'aria-live': 'polite' }, open.text ?? view.text),
      tip && el('p.tipline', {}, 'An item can be used here. Select it below.'),
      el('div.acts', {}, acts)),
    el('button.close', { type: 'button', 'aria-label': 'Close', onclick: () => { play('tap'); closePanel(); } }, icon('close')));
  if (old) {
    panel.classList.add('still');
    if (old.querySelector('img').getAttribute('src') === src) panel.querySelector('.shot').classList.add('still');
    old.replaceWith(panel);
    panel.focus({ preventScroll: true });
  } else {
    $('#panel-root').replaceChildren(el('div.scrim', { onclick: closePanel }), panel);
  }
}
export function initInteraction() {
  on('selection', () => { if (open) render(); });
  on('world', () => { if (open) render(); });
}
