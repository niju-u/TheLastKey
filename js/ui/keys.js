/** Global keyboard shortcuts while a room is on screen. */
import { $ } from '../core/dom.js';
import { state, ui } from '../core/state.js';
import { select, clearSelection } from '../systems/inventory.js';
import { openJournal, openHint, openPause } from './panels.js';
import { anyOpen } from './modal.js';
import { panelOpen, closePanel } from './interaction.js';

export function initKeys(actions) {
  document.addEventListener('keydown', (e) => {
    if ($('#game').hidden || !state || anyOpen() || e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key.toLowerCase();
    if (k === 'escape') { if (panelOpen()) closePanel(); else if (ui.selected) clearSelection(); else openPause(actions); }
    else if (k === 'j') openJournal();
    else if (k === 'h') openHint();
    else if (k === 'p') openPause(actions);
    else if (/^[1-6]$/.test(k) && state.inventory[k - 1]) select(state.inventory[k - 1]);
  });
}
