// A seekable timeline: every movement is a function of the scene clock, so pause, replay and previous/next are always exact.
const EASE = 'cubic-bezier(.2,.75,.2,1)', list = x => x == null ? [] : x instanceof Element ? [x] : [...x];

export class Clip {
  constructor(root) { this.root = root; this.an = []; this.fx = []; }
  $(q) { return this.root.querySelector(q); }
  $$(q) { return [...this.root.querySelectorAll(q)]; }
  pick(x) { return typeof x === 'string' ? this.$$(x) : list(x); }
  #add(el, kf, at, dur, easing, fill) { const a = el.animate(kf, {delay: at, duration: Math.max(1, dur), easing, fill}); a.pause(); this.an.push({a, s: at, e: at + dur, z: -1}); }
  /** Appear from an offset. `gap` staggers a list. */
  in(x, at, {x: dx = 0, y = 22, s = 1, r = 0, rx = 0, ry = 0, dur = 620, gap = 0, ease = EASE} = {}) {
    this.pick(x).forEach((el, i) => this.#add(el, [{opacity: 0, transform: `${rx || ry ? 'perspective(900px) ' : ''}translate(${dx}px,${y}px) scale(${s}) rotate(${r}deg)${rx || ry ? ` rotateX(${rx}deg) rotateY(${ry}deg)` : ''}`}, {opacity: 1, transform: 'none'}], at + i * gap, dur, ease, 'both')); return this;
  }
  /** Move on from wherever it is. Later calls win over earlier ones. */
  to(x, kf, at, dur = 620, {gap = 0, ease = EASE} = {}) { this.pick(x).forEach((el, i) => this.#add(el, [typeof kf === 'function' ? kf(el, i) : kf], at + i * gap, dur, ease, 'forwards')); return this; }
  out(x, at, {y = -14, s = 1, dur = 380, gap = 0} = {}) { return this.to(x, {opacity: 0, transform: `translate(0,${y}px) scale(${s})`}, at, dur, {gap, ease: 'ease-in'}); }
  /** Keyframes from start to finish, held on both sides. */
  run(x, kf, at, dur, {gap = 0, ease = 'linear', fill = 'both'} = {}) { this.pick(x).forEach((el, i) => this.#add(el, kf, at + i * gap, dur, ease, fill)); return this; }
  line(x, at, dur = 800, o = {}) { this.pick(x).forEach(p => { p.setAttribute('pathLength', 1); p.style.strokeDasharray = '1 1'; }); return this.run(x, [{strokeDashoffset: 1}, {strokeDashoffset: 0}], at, dur, {ease: 'ease-in-out', ...o}); }
  /** A class that is present between two moments. */
  on(x, cls, from, to = Infinity) { const els = this.pick(x); this.fx.push(t => els.forEach(el => el.classList.toggle(cls, t >= from && t < to))); return this; }
  /** f(progress 0..1, t) for text, numbers and canvas. */
  draw(f, from = 0, to = from + 1) { let last = null; this.fx.push(t => { const p = Math.min(1, Math.max(0, (t - from) / (to - from))); if (p !== last || (p > 0 && p < 1)) { last = p; f(p, t); } }); return this; }
  every(f) { this.fx.push(f); return this; }
  /** Turn slowly in 3D. `deep` gives the card a solid edge on the side that faces away. Uses `rotate`, so it adds to other movement. */
  sway(x, {ry = 8, rx = 4, every = 5200, lean = 0, tip = 0, deep = 0, edge = '#C9CBD3', shade = '0 18px 40px rgb(29 31 39/.16)', from = 0, to = Infinity} = {}) {
    this.pick(x).forEach((el, i) => { let was = ''; this.fx.push(t => { if (t < from - 100 || t > to + 700) return; const a = t / every * 2 * Math.PI + i * 1.7, Y = lean + ry * Math.sin(a), X = tip + rx * Math.cos(a * .8), n = Math.hypot(X, Y) || 1; el.style.rotate = `${(X / n).toFixed(4)} ${(Y / n).toFixed(4)} 0 ${n.toFixed(2)}deg`;
      if (!deep) return; const k = Math.round(-Y / 6 * 4) / 4, v = Math.round(X / 6 * 4) / 4, key = k + '|' + v; if (key !== was) { was = key; el.style.boxShadow = Array.from({length: deep}, (_, j) => `${(k * (j + 1) / 2).toFixed(2)}px ${(v * (j + 1) / 2).toFixed(2)}px 0 ${edge}`).join() + ',' + shade; } }); }); return this;
  }
  type(el, text, from, dur) { return this.draw(p => { el.textContent = text.slice(0, Math.round(p * text.length)); }, from, from + dur); }
  count(el, a, b, from, dur, fmt) { return this.draw(p => { el.textContent = fmt(a + (b - a) * (1 - (1 - p) ** 3)); }, from, from + dur); }
  seek(t) {
    for (const x of this.an) { const z = t < x.s ? 0 : t > x.e ? 2 : 1; if (z === 1 || z !== x.z) { x.a.currentTime = t; x.z = z; } }
    for (const f of this.fx) f(t);
  }
  end() { for (const x of this.an) x.a.cancel(); this.an = []; this.fx = []; }
}

/** Shared elements: whatever is on screen in both scenes travels from its old place to its new one. */
export const spots = root => new Map([...root.querySelectorAll('[data-match]')].filter(e => e.checkVisibility({opacityProperty: true, visibilityProperty: true})).map(e => [e.dataset.match, {el: e, r: e.getBoundingClientRect()}]));
export function travel(clip, from, dur = 950) {
  for (const el of clip.$$('[data-match]')) {
    const o = from.get(el.dataset.match); if (!o || !o.r.width || !o.r.height) continue;
    const n = el.getBoundingClientRect(); if (!n.width || !n.height || !el.checkVisibility({opacityProperty: true})) continue;
    const k = n.width / (el.offsetWidth || n.width), s = Math.sqrt(o.r.width * o.r.height / (n.width * n.height)), dx = (o.r.left + o.r.width / 2 - n.left - n.width / 2) / k, dy = (o.r.top + o.r.height / 2 - n.top - n.height / 2) / k;
    clip.run(el, [{transform: `translate(${dx}px,${dy}px) scale(${s})`}, {transform: 'none'}], 0, dur, {ease: 'cubic-bezier(.55,.05,.15,1)', fill: 'none'}); o.el.style.visibility = 'hidden';
  }
}
