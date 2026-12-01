/** Central game state. Every change goes through commit(), which notifies and saves. */
const VERSION = 1;
const listeners = new Map();

export const fresh = (startRoom) => ({
  version: VERSION, started: Date.now(), room: startRoom, introSeen: false,
  inventory: [], collected: [], flags: {}, journal: [], journalUnread: [], evidence: [],
  unlockedRooms: [startRoom], visitedRooms: [], hintsUsed: [], solved: [], attempts: 0, seconds: 0, completed: [],
});

export let state = null;
export const ui = { selected: null };          // transient: never saved

export function load(next) { state = next; ui.selected = null; emit('loaded'); }
export function commit(change, ...events) { change(state); events.forEach((e) => emit(...[].concat(e))); emit('changed'); }

export function on(event, fn) { (listeners.get(event) ?? listeners.set(event, []).get(event)).push(fn); }
export function emit(event, data) { (listeners.get(event) ?? []).forEach((fn) => fn(data)); }

/** Conditions are strings like "flag:x", "item:x", "journal:x"; a leading "!" negates. All must hold. */
export function check(conditions = []) {
  return conditions.every((c) => {
    const not = c.startsWith('!');
    const [kind, id] = (not ? c.slice(1) : c).split(':');
    const value = { flag: () => !!state.flags[id], item: () => state.inventory.includes(id), journal: () => state.journal.includes(id) }[kind]?.();
    if (value === undefined) throw new Error(`Unknown condition "${c}"`);
    return value !== not;
  });
}
export const firstMatch = (list) => list.find((x) => check(x.when));
