/** Boot and screen flow: menu, introduction, room, chapter end. */
import { $, el } from './core/dom.js';
import { data, loadData } from './core/data.js';
import { state, fresh, load, commit, on } from './core/state.js';
import { readSave, saveNow, startAutosave, eraseSave } from './core/save.js';
import { run } from './core/effects.js';
import * as audio from './systems/audio.js';
import { enterRoom, leaveRoom } from './systems/room.js';
import { initInteraction, closePanel } from './ui/interaction.js';
import { initHud } from './ui/hud.js';
import { initPuzzles } from './ui/lock.js';
import { initTimer, setRunning } from './systems/timer.js';
import { initKeys } from './ui/keys.js';
import { initModals, closeAll } from './ui/modal.js';
import { initToasts } from './ui/toast.js';
import { showMenu, hideMenu } from './ui/menu.js';
import { playIntro, chapterEnd, hideCine } from './ui/cinematic.js';

const fadeEl = $('#fade');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let busy = false;

/** Run a screen change behind a fade to black, ignoring clicks meanwhile. */
async function through(change) {
  if (busy) return;
  busy = true;
  try {
    fadeEl.classList.add('on');
    await wait(650);
    await change();
  } finally {
    fadeEl.classList.remove('on');
    busy = false;
  }
}

async function showRoom() {
  hideMenu(); hideCine();
  await enterRoom(state.room);
  $('#game').hidden = false;
  audio.startAmbience();
  setRunning(true);
  if (!state.visitedRooms.includes(state.room)) {
    commit((s) => { s.visitedRooms.push(s.room); });
    run(data.rooms[state.room].onFirstEnter);
  }
}
function leaveGame() {
  setRunning(false);
  closeAll(); closePanel(); leaveRoom();
  $('#game').hidden = true;
}

export function newGame() {
  audio.unlock();
  return through(async () => {
    leaveGame(); hideMenu();
    load(fresh(data.game.startRoom));
    saveNow();
    audio.startAmbience();
    playIntro(data.game.intro, beginPlay);
  });
}
function beginPlay() {
  return through(async () => {
    commit((s) => { s.introSeen = true; });
    await showRoom();
  });
}
export function continueGame() {
  audio.unlock();
  return through(async () => {
    load(readSave(data.game.startRoom) ?? fresh(data.game.startRoom));
    if (state.introSeen) return showRoom();
    hideMenu();
    audio.startAmbience();
    playIntro(data.game.intro, beginPlay);
  });
}
export function toMenu() {
  return through(async () => {
    saveNow();
    leaveGame(); hideCine();
    audio.stopAmbience();
    load(null);
    showMenu(actions);
  });
}
export async function resetGame() {
  await through(async () => {
    leaveGame(); hideCine();
    audio.stopAmbience();
    load(null);
    eraseSave();
    showMenu(actions);
  });
}

/** Rooms can only be entered once unlocked; later chapters register in game.json. */
function enter(roomId) {
  if (!state.unlockedRooms.includes(roomId)) { audio.play('rattle'); return; }
  const exit = data.rooms[state.room].exits[roomId];
  audio.play('step');
  if (data.rooms[roomId]) {
    through(async () => { leaveGame(); commit((s) => { s.room = roomId; }); await showRoom(); });
  } else if (exit?.chapterEnd) {
    through(async () => {
      leaveGame();
      commit((s) => { if (!s.completed.includes(s.room)) s.completed.push(s.room); });
      audio.play('chime');
      chapterEnd(exit, { onReturn: () => through(showRoom), onMenu: toMenu });
    });
  }
}

const actions = { newGame, continueGame, toMenu, resetGame };

async function boot() {
  try {
    await loadData();
  } catch (err) {
    if (location.protocol !== 'file:') document.body.append(el('div.fatal', {}, el('h1', {}, 'The Last Key'), el('p', {}, `The house would not open. ${err.message}. Check your connection and reload.`)));
    return;
  }
  initModals(); initToasts(); initInteraction(); initHud(actions); initPuzzles(); initTimer(); initKeys(actions);
  startAutosave();
  on('enterRoom', enter);
  document.addEventListener('visibilitychange', () => (document.hidden ? audio.suspend() : audio.resume()));
  showMenu(actions);
}
boot();
