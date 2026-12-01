/** Loads the JSON that defines the game. */
export const data = { rooms: {} };

async function json(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`Could not load ${url} (${r.status})`);
  return r.json();
}
export async function loadData() {
  const [game, items, journal, puzzles] = await Promise.all(['game', 'items', 'journal', 'puzzles'].map((n) => json(`data/${n}.json`)));
  Object.assign(data, { game, items, journal, puzzles });
  await Promise.all(Object.entries(game.rooms).map(async ([id, url]) => { data.rooms[id] = await json(url); }));
}
export const loadImage = (src) => new Promise((resolve, reject) => {
  const i = new Image();
  i.onload = () => resolve(i);
  i.onerror = () => reject(new Error(`Could not load ${src}`));
  i.src = src;
});
