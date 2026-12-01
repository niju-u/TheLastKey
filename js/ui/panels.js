/** Journal, item, hint, pause and settings windows. */
import { el, letter } from '../core/dom.js';
import { data } from '../core/data.js';
import { state, ui, commit, emit } from '../core/state.js';
import { settings, saveSettings, available, readSave } from '../core/save.js';
import { applyVolumes, play } from '../systems/audio.js';
import { select } from '../systems/inventory.js';
import * as hints from '../systems/hints.js';
import { openModal, confirmBox, anyOpen } from './modal.js';

export function openItem(id) {
  const it = data.items[id];
  const m = openModal({
    title: it.name, cls: 'item', body: [
      it.document ? letter(it.document) : el('img.item-img', { src: it.image, alt: '' }),
      el('p', {}, it.description),
      el('div.row', {}, el('button.btn', { type: 'button', onclick: () => { select(id); m.close(); } }, ui.selected === id ? 'Put away' : 'Hold it')),
    ],
  });
}

export function openJournal() {
  if (anyOpen()) return;
  play('paper');
  const list = el('ul.entries'), page = el('article.page', { tabindex: '-1', 'aria-live': 'polite' });
  const ids = [...state.journal].reverse();
  const fresh = new Set(state.journalUnread);
  const show = (id) => {
    const j = data.journal[id];
    page.replaceChildren(el('span.kind', {}, j.type), el('h3', {}, j.title),
      ...(j.image ? [el('img', { src: j.image, alt: '' })] : []), ...(j.document ? [letter(j.document)] : []), el('p', {}, j.text));
    page.scrollTop = 0;
    list.querySelectorAll('button').forEach((b) => b.setAttribute('aria-current', String(b.dataset.id === id)));
  };
  list.append(...ids.map((id) => el('li', {}, el('button', { type: 'button', 'data-id': id, onclick: () => { play('paper'); show(id); } },
    el('span', {}, data.journal[id].type), el('b', {}, data.journal[id].title), fresh.has(id) && el('em', {}, 'new')))));
  openModal({ title: 'Journal', cls: 'journal', body: el('div.spread', {}, list, page) });
  if (ids.length) show(ids[0]);
  else page.append(el('p', {}, 'The pages are blank.'));
  if (fresh.size) commit((s) => { s.journalUnread = []; }, 'journalRead');
}

export function openHint() {
  if (anyOpen()) return;
  const h = hints.current(), body = el('div');
  const draw = () => {
    const left = hints.remaining();
    body.replaceChildren(...(hints.isOpen(h)
      ? [el('p.hint', {}, h.text), !h.free && el('p.fine', {}, 'You can reread this hint at no cost.')].filter(Boolean)
      : [el('p', {}, 'The candle will burn a little lower, but you may see something you missed.'),
        el('p.fine', {}, left === 1 ? '1 hint left in this chapter.' : `${left} hints left in this chapter.`),
        el('div.row', {}, el('button.btn', { type: 'button', disabled: left < 1, onclick: () => { play('chime'); hints.reveal(h); draw(); } }, 'Reveal a hint'))]));
  };
  draw();
  openModal({ title: 'By candlelight', cls: 'small', body });
}

export function openPause(actions) {
  if (anyOpen()) return;
  const b = (label, fn, cls = '') => el(`button.btn.wide${cls}`, { type: 'button', onclick: () => { play('tap'); fn(); } }, label);
  const m = openModal({
    title: 'Paused', cls: 'small', body: [
      el('p.fine', {}, available ? 'Your progress is saved automatically.' : 'This browser is blocking storage, so progress will be lost when you close the page.'),
      el('div.stack', {}, b('Resume', () => m.close()), b('Journal', () => { m.close(); openJournal(); }), b('Settings', () => openSettings(true)),
        b('Save and quit to menu', () => { m.close(); actions.toMenu(); }),
        b('Reset game', () => confirmReset(() => { m.close(); actions.resetGame(); }), '.danger'))],
  });
}
export const confirmReset = (onYes) => confirmBox({ title: 'Reset the game?', text: 'All progress, items and journal entries will be erased. This cannot be undone.', yes: 'Erase everything', onYes });

export function openSettings(nested = false, actions = null) {
  if (anyOpen() && !nested) return;
  const save = () => { saveSettings(); applyVolumes(); emit('settings'); };
  const slider = (key, label) => el('label.set', {}, el('span', {}, label),
    el('input', { type: 'range', min: '0', max: '100', value: String(Math.round(settings[key] * 100)), oninput: (e) => { settings[key] = e.target.value / 100; save(); }, onchange: () => play('wheel') }));
  const toggle = (key, label, note) => el('label.set', {}, el('span', {}, label, note && el('small', {}, note)),
    el('input', { type: 'checkbox', role: 'switch', checked: settings[key], onchange: (e) => { settings[key] = e.target.checked; save(); play('tap'); } }));
  openModal({
    title: 'Settings', cls: 'settings', body: [
      slider('master', 'Master volume'), slider('ambience', 'Rain, fire and clock'), slider('effects', 'Sound effects'),
      toggle('muted', 'Mute all sound'), toggle('timer', 'Show timer'),
      toggle('markers', 'Show object markers', 'A faint glint on things you can examine'),
      toggle('flashes', 'Lightning flashes', 'Turn off if you are sensitive to light'),
      el('p.fine.keys', {}, 'Keys: Tab and Enter to explore, 1 to 6 for items, J journal, H hint, Esc pause.'),
      actions && readSave(data.game.startRoom) && el('div.row', {}, el('button.btn.danger', { type: 'button', onclick: () => confirmReset(actions.resetGame) }, 'Reset game')),
    ],
  });
}
