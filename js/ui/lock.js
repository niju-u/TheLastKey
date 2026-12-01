/** Four-wheel combination lock with a keypad. Works by touch, mouse or number keys. */
import { el, icon } from '../core/dom.js';
import { data } from '../core/data.js';
import { on, emit } from '../core/state.js';
import { attempt, complete } from '../systems/puzzle.js';
import { play } from '../systems/audio.js';
import { openModal, closeAll, anyOpen } from './modal.js';

function openLock(id) {
  if (anyOpen()) return;
  const p = data.puzzles[id], n = p.solution.length;
  let digits = Array(n).fill(0), at = 0, locked = false, m;
  const strips = digits.map(() => el('div.strip', {}, Array.from({ length: 10 }, (_, d) => el('span', {}, String(d)))));
  const wheels = strips.map((s, i) => el('div.wheel', {},
    el('button.turn', { type: 'button', 'aria-label': `Wheel ${i + 1} up`, onclick: () => turn(i, 1) }, icon('up')),
    el('div.window', { role: 'spinbutton', tabindex: '0', 'aria-label': `Wheel ${i + 1}`, 'aria-valuemin': '0', 'aria-valuemax': '9', onfocus: () => focusWheel(i) }, s),
    el('button.turn', { type: 'button', 'aria-label': `Wheel ${i + 1} down`, onclick: () => turn(i, -1) }, icon('down'))));
  const msg = el('p.lock-msg', { 'aria-live': 'assertive' }, p.text);
  const pull = el('button.btn.primary', { type: 'button', onclick: submit }, 'Pull the handle');
  const pad = el('div.pad', { role: 'group', 'aria-label': 'Keypad' }, [1, 2, 3, 4, 5, 6, 7, 8, 9, 0].map((d) => el('button.key', { type: 'button', onclick: () => press(d) }, String(d))));
  const face = el('div.lockface', {}, el('div.shackle', { 'aria-hidden': 'true' }), el('div.wheels', {}, wheels));
  const swipe = (w, i) => {
    let y = null;
    const win = w.querySelector('.window');
    win.addEventListener('pointerdown', (e) => { y = e.clientY; win.setPointerCapture(e.pointerId); });
    win.addEventListener('pointermove', (e) => { if (y !== null && Math.abs(e.clientY - y) > 26) { turn(i, e.clientY < y ? 1 : -1); y = e.clientY; } });
    ['pointerup', 'pointercancel'].forEach((t) => win.addEventListener(t, () => { y = null; }));
    win.addEventListener('wheel', (e) => { e.preventDefault(); turn(i, e.deltaY < 0 ? 1 : -1); }, { passive: false });
  };
  wheels.forEach(swipe);

  const draw = () => strips.forEach((s, i) => {
    s.style.transform = `translateY(${-digits[i] * 10}%)`;
    s.parentElement.setAttribute('aria-valuenow', String(digits[i]));
    wheels[i].classList.toggle('at', i === at);
  });
  const focusWheel = (i) => { at = i; draw(); };
  function turn(i, by) { if (locked) return; at = i; digits[i] = (digits[i] + by + 10) % 10; play('wheel'); draw(); }
  function press(d) { if (locked) return; digits[at] = d; at = (at + 1) % n; play('wheel'); draw(); }
  function submit() {
    if (locked) return;
    const r = attempt(id, digits.join(''));
    msg.textContent = r.text;
    if (!r.ok) {
      play('wrong');
      msg.className = 'lock-msg bad';
      face.classList.remove('shake'); void face.offsetWidth; face.classList.add('shake');
      return;
    }
    locked = true;
    m.dismissable = false;
    m.box.querySelector('.close').hidden = true;
    msg.className = 'lock-msg good';
    face.classList.add('opened');
    pull.disabled = true;
    pad.querySelectorAll('button').forEach((b) => { b.disabled = true; });
    play('unlock');
    complete(id);                                  // progress is saved before the animation finishes
    setTimeout(() => {
      pad.remove();
      pull.replaceWith(el('button.btn.primary', { type: 'button', onclick: () => { closeAll(); emit('enterRoom', p.opens); } }, p.openLabel),
        el('button.btn', { type: 'button', onclick: () => closeAll() }, 'Stay a while'));
      m.box.querySelector('.row .btn').focus();
    }, 1700);
  }
  m = openModal({
    title: p.title, cls: 'lock', pauses: false,
    body: [el('div.lock-art', { style: `background-image:url("${p.image}")` }, face), msg, pad, el('div.row', {}, pull)],
  });
  m.box.style.setProperty('--n', n);
  m.box.addEventListener('keydown', (e) => {
    if (/^\d$/.test(e.key)) press(+e.key);
    else if (e.key === 'ArrowUp' || e.key === 'ArrowDown') { e.preventDefault(); turn(at, e.key === 'ArrowUp' ? 1 : -1); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') focusWheel((at + (e.key === 'ArrowRight' ? 1 : n - 1)) % n);
    else if (e.key === 'Enter' && e.target.tagName !== 'BUTTON') submit();
  });
  draw();
}
export const initPuzzles = () => on('openPuzzle', openLock);
