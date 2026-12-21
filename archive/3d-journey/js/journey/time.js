// A small choreography timeline: tweens, waits, runs that can be cancelled, and an instant "skip".
export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
export const ease = {
  io: t => t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2, out: t => 1 - (1 - t) ** 3, in: t => t * t * t, lin: t => t,
  back: t => 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2, soft: t => t * t * (3 - 2 * t)};
const live = new Set(); let hurry = false;

/** Animates numeric properties. Resolves when finished, or at once when motion is reduced or skipped. */
export function tw(o, to, dur = 1, {delay = 0, e = ease.io, step} = {}) {
  return new Promise(done => {
    for (const x of live) if (x.o === o) { for (const k in to) delete x.to[k]; }
    const x = {o, to: {...to}, from: null, t: -delay, dur, e, step, done};
    if (hurry || reduced() || dur + delay === 0) return end(x);
    live.add(x);
  });
}
function end(x) { Object.assign(x.o, x.to); x.step?.(1); live.delete(x); x.done(); }
export function tick(dt) {
  for (const x of [...live]) {
    x.t += dt; if (x.t < 0) continue;
    x.from ||= Object.fromEntries(Object.keys(x.to).map(k => [k, x.o[k]]));
    if (x.t >= x.dur) { end(x); continue; }
    const k = x.e(x.t / x.dur); for (const p in x.to) x.o[p] = x.from[p] + (x.to[p] - x.from[p]) * k; x.step?.(k);
  }
}
export const wait = s => tw({}, {}, s);
/** Finishes everything that is moving, and keeps later steps instant until the next `begin()`. */
export function skip() { hurry = true; for (const x of [...live]) end(x); }
export const moving = () => live.size > 0;
let turn = 0;
/** Starts a new piece of choreography. `ok()` turns false once another one has started. */
export function begin() { hurry = false; const my = ++turn; return () => my === turn; }
