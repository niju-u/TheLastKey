/** Draws a room from its JSON: light layers, state patches, hotspots and responsive framing. */
import { $, el } from '../core/dom.js';
import { data, loadImage } from '../core/data.js';
import { state, check, on, firstMatch } from '../core/state.js';
import { settings } from '../core/save.js';
import { setTicking } from './audio.js';
import { startAtmosphere, stopAtmosphere } from './atmosphere.js';
import { openObject } from '../ui/interaction.js';

const NS = 'http://www.w3.org/2000/svg';
let room = null, world = null;

export const currentRoom = () => room;
const pct = (v, total) => `${(v / total) * 100}%`;

export async function enterRoom(id) {
  leaveRoom();
  room = data.rooms[id];
  const names = Object.keys(room.layers);
  const srcs = names.flatMap((l) => [room.layers[l], ...room.patches.map((p) => patchSrc(p, l))]);
  await Promise.all(srcs.map(loadImage));
  const [W, H] = room.size;
  const layers = names.map((l) => el(`div.layer.layer-${l}`, {},
    el('img', { src: room.layers[l], alt: '', draggable: false }),
    room.patches.map((p) => {
      const [x, y, w, h] = p.rect;
      return el('img.patch', { src: patchSrc(p, l), alt: '', draggable: false, 'data-patch': p.id, style: `left:${pct(x, W)};top:${pct(y, H)};width:${pct(w, W)};height:${pct(h, H)}` });
    })));
  const canvas = el('canvas.fx', { 'aria-hidden': 'true' });
  const tip = el('div.tip', { 'aria-hidden': 'true' });
  world = el('div.world', {}, layers, canvas, el('div.vignette'), hotspots(W, H, tip), markers(W, H), tip);
  const hint = el('p.pan-hint', { 'aria-hidden': 'true' }, 'Drag sideways to look around');
  const pan = el('div.pan', {}, world);
  ['touchmove', 'wheel'].forEach((t) => pan.addEventListener(t, () => hint.classList.add('gone'), { once: true, passive: true }));
  $('#stage').replaceChildren(pan, hint);
  refresh();
  layout();
  startAtmosphere(world, canvas, room);
}
export function leaveRoom() {
  stopAtmosphere();
  $('#stage').replaceChildren();
  room = world = null;
}
const patchSrc = (p, layer) => room.patchPath.replace('{id}', p.id).replace('{layer}', layer);

function hotspots(W, H, tip) {
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.setAttribute('class', 'hotspots');
  for (const obj of room.objects) {
    const p = document.createElementNS(NS, 'polygon');
    p.setAttribute('points', obj.shape.map((q) => q.join(',')).join(' '));
    for (const [k, v] of Object.entries({ role: 'button', tabindex: '0', 'aria-label': obj.name, 'data-object': obj.id })) p.setAttribute(k, v);
    p.addEventListener('click', () => openObject(obj));
    p.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openObject(obj); } });
    const show = () => {
      tip.textContent = obj.name;
      tip.style.left = pct(obj.marker[0], W); tip.style.top = pct(obj.marker[1], H);
      tip.classList.add('on');
      world.querySelector(`.marker[data-for="${obj.id}"]`)?.classList.add('hot');
    };
    const hide = () => { tip.classList.remove('on'); world?.querySelector(`.marker[data-for="${obj.id}"]`)?.classList.remove('hot'); };
    p.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && show());
    p.addEventListener('pointerleave', hide);
    p.addEventListener('focus', show);
    p.addEventListener('blur', hide);
    svg.append(p);
  }
  return svg;
}
const markers = (W, H) => el('div.markers', { 'aria-hidden': 'true' }, room.objects.map((o) =>
  el('i.marker', { 'data-for': o.id, style: `left:${pct(o.marker[0], W)};top:${pct(o.marker[1], H)}` })));

/** Reflect state (moved carpet, open clock, unlocked door) in the picture and the soundscape. */
export function refresh() {
  if (!room || !state) return;
  for (const p of room.patches) world.querySelectorAll(`[data-patch="${p.id}"]`).forEach((n) => n.classList.toggle('on', check(p.when)));
  setTicking(firstMatch(room.ambience.ticking)?.mode ?? 'none');
  world.classList.toggle('no-markers', !settings.markers);
}

/**
 * Landscape fills the screen. Portrait fits the height and pans sideways, so the room
 * stays large and hotspots stay big enough to touch.
 */
export function layout() {
  if (!world) return;
  const { clientWidth: w, clientHeight: h } = $('#stage');
  const ratio = room.size[0] / room.size[1], screen = w / h;
  let ww = Math.max(w, h * ratio);
  if (screen > ratio * 1.16) ww = h * ratio * 1.16;          // very wide: never crop more than a sliver
  const pan = world.parentElement;
  const ratioX = pan.scrollWidth > pan.clientWidth ? (pan.scrollLeft + w / 2) / pan.scrollWidth : 0.5;
  const first = !world.style.width;
  world.style.width = `${ww}px`;
  world.style.height = `${ww / ratio}px`;
  const pans = screen < ratio * 0.84;
  pan.classList.toggle('pans', pans);
  pan.scrollLeft = (first ? 0.5 : ratioX) * pan.scrollWidth - w / 2;
  if (!pans) pan.scrollLeft = (pan.scrollWidth - w) / 2;
}

on('changed', refresh);
on('settings', refresh);
new ResizeObserver(layout).observe($('#stage'));
