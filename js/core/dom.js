/** Tiny DOM helpers. */
export const $ = (sel, root = document) => root.querySelector(sel);

export function el(tag, props = {}, ...children) {
  const [name, ...classes] = tag.split('.');
  const n = document.createElement(name || 'div');
  if (classes.length) n.className = classes.join(' ');
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else if (k in n && typeof v !== 'string') n[k] = v;
    else n.setAttribute(k, v === true ? '' : v);
  }
  n.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return n;
}

const PATHS = {
  gear: 'M12 8.6a3.4 3.4 0 1 0 0 6.8 3.4 3.4 0 0 0 0-6.8ZM10.6 3h2.8l.5 2.4 1.9.8 2-1.4 2 2-1.4 2 .8 1.9 2.4.5v2.6l-2.4.5-.8 1.9 1.4 2-2 2-2-1.4-1.9.8-.5 2.4h-2.8l-.5-2.4-1.9-.8-2 1.4-2-2 1.4-2-.8-1.9-2.4-.5v-2.6l2.4-.5.8-1.9-1.4-2 2-2 2 1.4 1.9-.8Z',
  pause: 'M8.5 5v14M15.5 5v14',
  book: 'M5 4.5h11.5A2.5 2.5 0 0 1 19 7v13H7.5A2.5 2.5 0 0 1 5 17.5Zm0 13A2.5 2.5 0 0 1 7.5 15H19M9 8h6M9 11h4',
  candle: 'M9.5 11h5v9h-5zM7 20h10M12 11V9M12 9c-1.8-1-1.8-2.800 0-5 1.800 2.200 1.800 4 0 5Z',
  close: 'M6 6l12 12M18 6 6 18',
  eye: 'M2.500 12S6 6 12 6s9.500 6 9.500 6-3.500 6-9.500 6-9.500-6-9.500-6ZM12 9.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5Z',
  hand: 'M8 12V6.500a1.500 1.500 0 0 1 3 0V11m0-5.500a1.500 1.500 0 0 1 3 0V11m0-4a1.500 1.500 0 0 1 3 0v7a6 6 0 0 1-6 6c-3 0-4.500-1.500-6-4l-1.800-3a1.400 1.400 0 0 1 2.400-1.400L8 14',
  lock: 'M6 11h12v9H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3M12 14.500v2.500',
  door: 'M6 21V3h12v18M4 21h16M14.500 12v1',
  key: 'M8 8.500a3.500 3.500 0 1 0 0 7 3.500 3.500 0 0 0 0-7ZM11.500 12H21v3M17.500 12v2.500',
  up: 'M6 15l6-6 6 6', down: 'M6 9l6 6 6-6',
};
export function icon(name) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('class', 'icon');
  s.setAttribute('aria-hidden', 'true');
  const p = document.createElementNS(s.namespaceURI, 'path');
  p.setAttribute('d', PATHS[name]);
  s.append(p);
  return s;
}
export const letter = (parts) => el('div.letter', {}, parts.map((p) => el('p', {}, p)));
