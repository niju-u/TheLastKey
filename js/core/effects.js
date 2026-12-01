/** Runs the declarative effects that rooms, items and puzzles list in JSON. */
import { state, commit, emit, ui } from './state.js';
import { data } from './data.js';
import { play } from '../systems/audio.js';

const add = (list, id) => (list.includes(id) ? false : !!list.push(id));

const handlers = {
  setFlag: (id) => commit((s) => { s.flags[id] = true; }, 'world'),
  giveItem(id) {
    if (state.collected.includes(id)) return;        // never collected twice
    commit((s) => { s.inventory.push(id); s.collected.push(id); }, 'inventory');
    play('pickup');
    emit('toast', { text: `${data.items[id].name} added`, icon: 'key' });
  },
  removeItem(id) {
    if (ui.selected === id) ui.selected = null;
    commit((s) => { s.inventory = s.inventory.filter((i) => i !== id); }, 'inventory');
  },
  journal(id) {
    if (state.journal.includes(id)) return;
    commit((s) => { s.journal.push(id); s.journalUnread.push(id); }, 'journal');
    emit('toast', { text: `Journal: ${data.journal[id].title}`, icon: 'book' });
  },
  evidence: (id) => commit((s) => { add(s.evidence, id); }),
  unlockRoom: (id) => commit((s) => { add(s.unlockedRooms, id); }),
  sound: (id) => play(id),
  openPuzzle: (id) => emit('openPuzzle', id),
  enterRoom: (id) => emit('enterRoom', id),
};

export function run(effects = []) {
  for (const effect of effects) {
    for (const [type, value] of Object.entries(effect)) {
      if (!handlers[type]) throw new Error(`Unknown effect "${type}"`);
      handlers[type](value);
    }
  }
}
