/** Main menu. */
import { $, el } from '../core/dom.js';
import { data } from '../core/data.js';
import { readSave } from '../core/save.js';
import { unlock, play } from '../systems/audio.js';
import { openSettings } from './panels.js';
import { confirmBox } from './modal.js';

export function showMenu(actions) {
  const saved = readSave(data.game.startRoom);
  const item = (label, fn, sub) => el('button.mitem', { type: 'button', onclick: () => { unlock(); play('tap'); fn(); } }, label, sub && el('small', {}, sub));
  const start = () => (saved
    ? confirmBox({ title: 'Begin again?', text: 'You have a game in progress. Starting a new one will erase it.', yes: 'Start a new game', no: 'Keep my game', onYes: actions.newGame })
    : actions.newGame());
  $('#menu').replaceChildren(
    el('div.menu-bg', { 'aria-hidden': 'true' }),
    el('div.menu-in', {},
      el('h1', {}, el('span', {}, 'The'), 'Last Key'),
      el('nav', { 'aria-label': 'Main menu' },
        saved && item('Continue', actions.continueGame, data.rooms[saved.room]?.name),
        item('New Game', start),
        item('Settings', () => openSettings(false, actions))),
      el('p.menu-note', {}, 'Best played with headphones, in the dark.')));
  $('#menu').hidden = false;
}
export const hideMenu = () => { $('#menu').hidden = true; };
