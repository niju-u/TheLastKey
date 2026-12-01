/** Full-screen story moments: the introduction and the chapter end. */
import { $, el } from '../core/dom.js';
import { data } from '../core/data.js';
import { state } from '../core/state.js';
import { format } from '../systems/timer.js';
import { play } from '../systems/audio.js';

let timer = 0;
export function hideCine() { clearTimeout(timer); $('#cine').hidden = true; $('#cine').replaceChildren(); }

export function playIntro(lines, done) {
  const box = el('div.cine-text'), root = $('#cine');
  let i = 0, finished = false;
  const finish = () => { if (!finished) { finished = true; clearTimeout(timer); done(); } };
  const next = () => {
    clearTimeout(timer);
    if (i >= lines.length) return finish();
    box.append(el('p', {}, lines[i++]));
    timer = setTimeout(next, 2400 + lines[i - 1].length * 45);
  };
  root.className = 'cine intro';
  root.replaceChildren(box, el('div.cine-foot', {},
    el('button.btn', { type: 'button', onclick: () => { play('tap'); next(); } }, 'Next'),
    el('button.btn.ghost', { type: 'button', onclick: () => { play('tap'); finish(); } }, 'Skip')));
  root.hidden = false;
  next();
  root.querySelector('button').focus();
}

export function chapterEnd(exit, { onReturn, onMenu }) {
  const r = data.rooms[state.room], found = r.evidence.filter((e) => state.evidence.includes(e)).length;
  const stat = (k, v) => el('div', {}, el('dt', {}, k), el('dd', {}, v));
  const left = r.evidence.length - found;
  const root = $('#cine');
  root.className = 'cine end';
  root.replaceChildren(
    el('div.end-bg', { style: `background-image:url("${exit.image}")` }),
    el('div.end-in', {},
      el('h2', {}, exit.title),
      exit.text.map((t) => el('p', {}, t)),
      el('dl', {}, stat('Evidence found', `${found} of ${r.evidence.length}`), stat('Hints used', String(state.hintsUsed.length)), stat('Wrong combinations', String(state.attempts)), stat('Time', format(state.seconds))),
      el('p.fine', {}, left ? 'The living room is still keeping something from you. What you find there will shape how this story ends.' : 'You found everything the living room was hiding. The house will remember that.'),
      el('div.row', {}, el('button.btn.primary', { type: 'button', onclick: onReturn }, 'Return to the Living Room'), el('button.btn', { type: 'button', onclick: onMenu }, 'Main menu'))));
  root.hidden = false;
  root.querySelector('.row button').focus();
}
