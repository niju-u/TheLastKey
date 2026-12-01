/** Living light: firelight flicker, lightning, rain on the glass, dust and sparks. */
import { settings } from '../core/save.js';
import { play } from './audio.js';

let raf = 0, flashTimer = 0, cleanup = null;
const rnd = (a, b) => a + Math.random() * (b - a);

export function startAtmosphere(world, canvas, room) {
  const [W, H] = room.size, { window: pane, fire, flames } = room.effects;
  const dim = world.querySelector('.layer-dim'), flash = world.querySelector('.layer-flash');
  const g = canvas.getContext('2d');
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  canvas.width = W; canvas.height = H;
  const xs = pane.map((p) => p[0]), ys = pane.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const drop = () => ({ x: rnd(x0, x1), y: rnd(y0 - 40, y1), v: rnd(380, 700), l: rnd(8, 20), a: rnd(0.04, 0.16) });
  const bead = () => ({ x: rnd(x0, x1), y: rnd(y0, y1), v: rnd(4, 26), r: rnd(0.5, 1.3), w: rnd(0, 6) });
  const rain = Array.from({ length: 110 }, drop), beads = Array.from({ length: 46 }, bead);
  const dust = Array.from({ length: 46 }, () => ({ x: rnd(0, W), y: rnd(60, H), vx: rnd(-4, 5), vy: rnd(-4, 2), r: rnd(0.5, 1.5), p: rnd(0, 6) }));
  const sparks = [];
  const clip = new Path2D();
  pane.forEach(([x, y], i) => (i ? clip.lineTo(x, y) : clip.moveTo(x, y)));
  clip.closePath();
  let last = performance.now(), level = 0.2, target = 0.2, mx = 0, my = 0, px = 0, py = 0;

  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000), t = now / 1000;
    last = now;
    if (!calm) {
      if (Math.random() < dt * 9) target = Math.random() < 0.07 ? rnd(0.6, 0.95) : rnd(0, 0.5);
      level += (target - level) * Math.min(1, dt * 9);
      dim.style.opacity = level.toFixed(3);
      px += (mx - px) * dt * 3; py += (my - py) * dt * 3;
      world.style.transform = `translate3d(${px.toFixed(2)}px,${py.toFixed(2)}px,0) scale(1.012)`;
    }
    g.clearRect(0, 0, W, H);
    g.globalCompositeOperation = 'lighter';
    g.save();
    g.clip(clip);
    for (const d of rain) {
      d.y += d.v * dt; d.x -= d.v * dt * 0.06;
      if (d.y > y1) Object.assign(d, drop(), { y: y0 - 20 });
      g.strokeStyle = `rgba(170,195,230,${d.a})`;
      g.beginPath(); g.moveTo(d.x, d.y); g.lineTo(d.x + d.l * 0.06, d.y - d.l); g.stroke();
    }
    for (const b of beads) {
      b.y += b.v * dt * (Math.sin(t * 0.8 + b.w) > 0 ? 1.8 : 0.15);
      if (b.y > y1) Object.assign(b, bead(), { y: y0 });
      g.fillStyle = 'rgba(190,210,240,.32)';
      g.beginPath(); g.arc(b.x, b.y, b.r, 0, 7); g.fill();
    }
    g.restore();
    for (const d of dust) {
      d.x += (d.vx + Math.sin(t * 0.3 + d.p) * 3) * dt; d.y += d.vy * dt;
      if (d.x < -5) d.x = W + 4; if (d.x > W + 5) d.x = -4;
      if (d.y < 40) d.y = H; if (d.y > H + 5) d.y = 60;
      const warm = Math.max(0, 1 - Math.hypot(d.x - fire[0], d.y - fire[1]) / 420), cold = Math.max(0, 1 - Math.abs(d.x - 220) / 320);
      const a = (0.05 + 0.3 * warm + 0.22 * cold) * (0.55 + 0.45 * Math.sin(t * 0.9 + d.p));
      g.fillStyle = warm > cold ? `rgba(255,190,120,${a})` : `rgba(180,205,255,${a})`;
      g.beginPath(); g.arc(d.x, d.y, d.r, 0, 7); g.fill();
    }
    if (!calm && sparks.length < 14 && Math.random() < dt * 5) sparks.push({ x: fire[0] + rnd(-38, 38), y: fire[1] + rnd(-5, 16), vx: rnd(-9, 9), vy: rnd(-62, -24), life: rnd(0.5, 1.5) });
    for (let i = sparks.length - 1; i >= 0; i--) {
      const s = sparks[i];
      s.life -= dt; s.x += (s.vx + Math.sin(t * 7 + i) * 12) * dt; s.y += s.vy * dt;
      if (s.life <= 0 || s.y < 402) { sparks.splice(i, 1); continue; }
      g.fillStyle = `rgba(255,${150 + (s.life * 60 | 0)},60,${Math.min(0.9, s.life)})`;
      g.beginPath(); g.arc(s.x, s.y, 0.9, 0, 7); g.fill();
    }
    for (const [x, y] of [fire, ...flames]) {
      const r = (x === fire[0] ? 130 : 46) * (1 - level * 0.18), gr = g.createRadialGradient(x, y, 0, x, y, r);
      gr.addColorStop(0, `rgba(255,150,55,${0.15 * (1 - level * 0.6)})`);
      gr.addColorStop(1, 'rgba(255,120,30,0)');
      g.fillStyle = gr;
      g.fillRect(x - r, y - r, r * 2, r * 2);
    }
  }
  function lightning() {
    flashTimer = setTimeout(() => {
      if (settings.flashes && !document.hidden) {
        flash.classList.remove('strike');
        void flash.offsetWidth;
        flash.classList.add('strike');
        setTimeout(() => raf && play('thunder'), rnd(500, 2200));
      }
      lightning();
    }, rnd(16000, 42000));
  }
  const move = (e) => { if (e.pointerType === 'mouse') { mx = -(e.clientX / innerWidth - 0.5) * 7; my = -(e.clientY / innerHeight - 0.5) * 5; } };
  addEventListener('pointermove', move);
  cleanup = () => removeEventListener('pointermove', move);
  raf = requestAnimationFrame(frame);
  lightning();
}
export function stopAtmosphere() {
  cancelAnimationFrame(raf);
  clearTimeout(flashTimer);
  cleanup?.();
  raf = 0; cleanup = null;
}
