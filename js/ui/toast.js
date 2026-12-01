/** Brief notices: item collected, journal updated. */
import { $, el, icon } from '../core/dom.js';
import { on } from '../core/state.js';

export function initToasts() {
  on('toast', ({ text, icon: name }) => {
    const t = el('div.toast', {}, icon(name), el('span', {}, text));
    $('#toasts').append(t);
    setTimeout(() => t.classList.add('out'), 3200);
    setTimeout(() => t.remove(), 3800);
  });
}
