/** Modal stack with focus trapping, Escape and backdrop closing. */
import { $, el, icon } from '../core/dom.js';
import { hold } from '../systems/timer.js';
import { play } from '../systems/audio.js';

const stack = [];
export const anyOpen = () => stack.length > 0;
const FOCUS = 'button:not([disabled]),input,[tabindex="0"]';

export function openModal({ title, cls = '', body, onClose, pauses = true, dismissable = true }) {
  const id = `m${Date.now()}${stack.length}`;
  const m = { onClose, pauses, dismissable, back: document.activeElement };
  m.close = () => close(m);
  m.box = el(`div.modal-box${cls ? `.${cls}` : ''}`, { role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': id, tabindex: '-1' },
    el('h2', { id }, title),
    dismissable && el('button.close', { type: 'button', 'aria-label': 'Close', onclick: () => { play('tap'); m.close(); } }, icon('close')),
    el('div.modal-body', {}, body));
  m.node = el('div.modal', { onpointerdown: (e) => { if (e.target === m.node && m.dismissable) m.close(); } }, m.box);
  stack.push(m);
  $('#modal-root').append(m.node);
  sync();
  m.box.focus({ preventScroll: true });
  return m;
}
function close(m) {
  const i = stack.indexOf(m);
  if (i < 0) return;
  stack.splice(i, 1);
  m.node.remove();
  sync();
  if (m.back?.isConnected) m.back.focus({ preventScroll: true });
  m.onClose?.();
}
export const closeAll = () => { [...stack].reverse().forEach(close); };
function sync() {
  hold(stack.some((m) => m.pauses));
  $('#app').inert = anyOpen();
}

export function confirmBox({ title, text, yes, no = 'Cancel', onYes }) {
  const m = openModal({
    title, cls: 'small', body: [el('p', {}, text), el('div.row', {},
      el('button.btn', { type: 'button', onclick: () => m.close() }, no),
      el('button.btn.danger', { type: 'button', onclick: () => { m.close(); onYes(); } }, yes))],
  });
}

export function initModals() {
  document.addEventListener('keydown', (e) => {
    const m = stack.at(-1);
    if (!m) return;
    if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); if (m.dismissable) m.close(); }
    if (e.key === 'Tab') {
      const f = [...m.box.querySelectorAll(FOCUS)];
      if (!f.length) return e.preventDefault();
      const at = f.indexOf(document.activeElement);
      if (e.shiftKey ? at <= 0 : at === f.length - 1 || at < 0) { e.preventDefault(); (e.shiftKey ? f.at(-1) : f[0]).focus(); }
    }
  }, true);
}
