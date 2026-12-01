/** All sound is synthesised with Web Audio, so there are no files to license or download. */
import { settings } from '../core/save.js';

let ctx, master, amb, fx, noiseBuf, tickMode = 'none', tickTimer, crackleTimer;

export function unlock() {                    // call from a user gesture only
  if (ctx) { if (ctx.state === 'suspended') ctx.resume(); return; }
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  ctx = new AC();
  [master, amb, fx] = [0, 0, 0].map(() => ctx.createGain());
  amb.gain.value = 0;
  amb.connect(master); fx.connect(master); master.connect(ctx.destination);
  noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 4, ctx.sampleRate);
  const d = noiseBuf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  applyVolumes();
}
export function applyVolumes() {
  if (!ctx) return;
  const t = ctx.currentTime;
  master.gain.setTargetAtTime(settings.muted ? 0 : settings.master, t, 0.08);
  amb.gain.setTargetAtTime(settings.ambience, t, 0.8);
  fx.gain.setTargetAtTime(settings.effects, t, 0.08);
}
export const suspend = () => ctx?.state === 'running' && ctx.suspend();
export const resume = () => ctx?.state === 'suspended' && ctx.resume();

function noise(dest, { type = 'bandpass', freq = 800, q = 1, gain = 0.2, attack = 0.005, decay = 0.2, at = 0, to }) {
  const t = ctx.currentTime + at, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = noiseBuf; f.type = type; f.Q.value = q;
  f.frequency.setValueAtTime(freq, t);
  if (to) f.frequency.exponentialRampToValueAtTime(to, t + attack + decay);
  g.gain.setValueAtTime(0.0001, t);
  g.gain.linearRampToValueAtTime(gain, t + attack);
  g.gain.exponentialRampToValueAtTime(0.0001, t + attack + decay);
  s.connect(f).connect(g).connect(dest);
  s.start(t, Math.random() * 2);
  s.stop(t + attack + decay + 0.05);
}
function tone(dest, { freq = 440, to, type = 'sine', gain = 0.15, attack = 0.004, decay = 0.3, at = 0 }) {
  const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type; o.frequency.setValueAtTime(freq, t);
  if (to) o.frequency.exponentialRampToValueAtTime(to, t + decay);
  g.gain.setValueAtTime(0.0001, t);
  g.gain.linearRampToValueAtTime(gain, t + attack);
  g.gain.exponentialRampToValueAtTime(0.0001, t + attack + decay);
  o.connect(g).connect(dest);
  o.start(t); o.stop(t + attack + decay + 0.05);
}
function creak(at = 0, len = 1.2, base = 90, gain = 0.06) {
  const t = ctx.currentTime + at, o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  o.type = 'sawtooth'; f.type = 'bandpass'; f.Q.value = 7; f.frequency.value = base * 7;
  const steps = Math.ceil(len * 14);
  for (let i = 0; i <= steps; i++) {
    o.frequency.linearRampToValueAtTime(base * (0.4 + 0.35 * Math.sin(i * 0.7) + Math.random() * 0.3 + i / steps * 0.3), t + i / steps * len);
    g.gain.linearRampToValueAtTime(gain * Math.sin(Math.PI * i / steps) * (0.4 + Math.random() * 0.6) + 0.0001, t + i / steps * len);
  }
  o.connect(f).connect(g).connect(fx);
  o.start(t); o.stop(t + len);
}
const thud = (at, gain = 0.3) => { tone(fx, { freq: 110, to: 45, gain, decay: 0.25, at }); noise(fx, { type: 'lowpass', freq: 500, gain: gain * 0.6, decay: 0.12, at }); };
const click = (at, gain = 0.2) => { noise(fx, { freq: 2600, q: 3, gain, decay: 0.04, at }); tone(fx, { freq: 900, to: 400, type: 'triangle', gain: gain * 0.3, decay: 0.05, at }); };

const SOUNDS = {
  tap: () => noise(fx, { freq: 1400, q: 2, gain: 0.05, decay: 0.04 }),
  wood: () => { thud(0, 0.1); noise(fx, { freq: 600, gain: 0.05, decay: 0.15, at: 0.08 }); },
  cloth: () => { noise(fx, { freq: 500, q: 0.6, gain: 0.16, attack: 0.15, decay: 0.45, to: 1300 }); thud(0.5, 0.09); },
  paper: () => [0, 0.09, 0.2, 0.27].forEach((at) => noise(fx, { type: 'highpass', freq: 2800, gain: 0.07, attack: 0.02, decay: 0.09, at })),
  drawer: () => { noise(fx, { freq: 420, q: 1.5, gain: 0.16, attack: 0.2, decay: 0.4 }); thud(0.55, 0.14); },
  rattle: () => [0, 0.08, 0.17, 0.24].forEach((at) => click(at, 0.14)),
  pickup: () => [1320, 1980, 2640].forEach((freq, i) => tone(fx, { freq, gain: 0.05, decay: 0.8, at: i * 0.06 })),
  select: () => click(0, 0.07),
  wheel: () => click(0, 0.12),
  wrong: () => { thud(0, 0.28); [0.06, 0.13].forEach((at) => click(at, 0.12)); },
  unlock: () => { [0, 0.16, 0.29, 0.44].forEach((at) => click(at, 0.22)); thud(0.62, 0.35); [523, 659, 784].forEach((freq, i) => tone(fx, { freq, gain: 0.045, decay: 1.8, at: 0.75 + i * 0.12 })); },
  door: () => { thud(0.9, 0.25); creak(1.1, 2.4, 85, 0.11); },
  creak: () => creak(0, 1.6, 60, 0.09),
  step: () => { thud(0, 0.14); creak(0.05, 0.5, 110, 0.03); },
  thunder: () => { noise(fx, { type: 'lowpass', freq: 320, gain: 0.6, attack: 0.12, decay: 3.6, to: 50 }); noise(fx, { type: 'lowpass', freq: 130, gain: 0.5, attack: 0.5, decay: 3, at: 0.6 }); },
  chime: () => [146.8, 293.7, 440, 587.3].forEach((freq, i) => tone(fx, { freq, gain: 0.2 / (i + 1), decay: 4.5 - i * 0.7 })),
};
export function play(id) {
  if (!SOUNDS[id]) throw new Error(`Unknown sound "${id}"`);
  if (ctx && ctx.state !== 'closed') SOUNDS[id]();
}

let bed = null;
export function startAmbience() {
  if (!ctx || bed) return;
  bed = ctx.createGain();
  bed.connect(amb);
  bed.gain.setValueAtTime(0.0001, ctx.currentTime);
  bed.gain.linearRampToValueAtTime(1, ctx.currentTime + 4);
  const loop = (type, freq, q, gain, lfoRate, lfoDepth) => {
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noiseBuf; s.loop = true; f.type = type; f.frequency.value = freq; f.Q.value = q; g.gain.value = gain;
    const l = ctx.createOscillator(), lg = ctx.createGain();
    l.frequency.value = lfoRate; lg.gain.value = gain * lfoDepth;
    l.connect(lg).connect(g.gain); l.start();
    s.connect(f).connect(g).connect(bed); s.start(0, Math.random() * 3);
  };
  loop('lowpass', 900, 0.3, 0.11, 0.07, 0.3);       // rain on the roof
  loop('highpass', 4200, 0.2, 0.016, 0.11, 0.4);    // rain on the glass
  loop('bandpass', 260, 3, 0.07, 0.05, 0.9);        // wind in the chimney
  for (const [freq, gain] of [[41.2, 0.06], [61.9, 0.022], [43.1, 0.035]]) {   // room tone
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.value = freq; g.gain.value = gain;
    o.connect(g).connect(bed); o.start();
  }
  const crackle = () => {
    if (ctx.state === 'running') {
      const n = 1 + Math.random() * 4;
      for (let i = 0; i < n; i++) noise(bed, { freq: 1200 + Math.random() * 3200, q: 2, gain: 0.02 + Math.random() * 0.06, attack: 0.001, decay: 0.012 + Math.random() * 0.03, at: Math.random() * 0.5 });
    }
    crackleTimer = setTimeout(crackle, 250 + Math.random() * 900);
  };
  crackle();
  scheduleTick();
}
export function stopAmbience() {
  if (!bed) return;
  const old = bed;
  bed = null;
  clearTimeout(crackleTimer); clearTimeout(tickTimer);
  old.gain.setTargetAtTime(0, ctx.currentTime, 0.4);
  setTimeout(() => old.disconnect(), 2500);
}
export function setTicking(mode) { if (mode !== tickMode) { tickMode = mode; scheduleTick(); } }

const PATTERN = [0.8, 0.8, 1.9, 0.8, 2.6];            // three beats, a pause, two beats, a pause
let beat = 0;
function scheduleTick() {
  clearTimeout(tickTimer);
  if (!bed || tickMode === 'none') return;
  const step = tickMode === 'steady' ? 1 : PATTERN[beat % PATTERN.length];
  tickTimer = setTimeout(() => {
    if (ctx.state === 'running') {
      const f = beat % 2 ? 1500 : 1850;
      noise(bed, { freq: f, q: 6, gain: 0.16, attack: 0.001, decay: 0.03 });
      tone(bed, { freq: f / 6, gain: 0.04, decay: 0.07 });
    }
    beat++;
    scheduleTick();
  }, step * 1000);
}
