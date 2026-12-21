// The introduction: a layer over the app that plays ten scenes, then hands over to the real home page beneath it.
import {S, api, html, put, on, current, raw} from '../core.js';
import {icon} from '../art.js';
import {Clip, spots, travel} from './engine.js';
import {SCENES} from './scenes.js';
import {music} from './music.js';

const calm = matchMedia('(prefers-reduced-motion:reduce)'), narrow = matchMedia('(max-width:820px)'), HERO = 750, PACE = 1.5, SPEEDS = [1, 1.5, 2];
let F = null;
const words = s => s.split(' ').map(w => html`<span class="w"><span>${w}</span></span> `);
const load = () => new Promise((ok, no) => { if (document.querySelector('link[href="css/film.css"]')) return ok(); const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = 'css/film.css'; l.onload = ok; l.onerror = no; document.head.append(l); });

export async function open(first) {
  if (F) return; F = {i: -1, t: 0, on: false, rate: 1, speed: 1, back: document.activeElement, first, raf: 0};
  try {
    const [film, home, ops] = await Promise.all([api('film'), api('home'), api('ops'), load(), document.fonts.ready]); F.d = {...film, home, ops, state: S.state};
  } catch (e) { F = null; throw e; }
  const el = F.el = document.createElement('section'); el.className = 'fm'; el.setAttribute('aria-label', 'Introduction to Swiggy Next'); el.tabIndex = -1;
  put(el, html`<header class="fm-top"><span class="logo"><img src="assets/icon.svg" alt="" width="32" height="32"><span>swiggy next</span></span><p class="fm-note">Concept prototype with simulated data. Not affiliated with Swiggy.</p><button class="fm-snd" data-act="fsound" hidden></button><button class="btn ghost sm" data-act="fskip"><span class="lg">Skip introduction, open the prototype</span><span class="sm-only">Skip</span></button><button class="fm-x" data-act="fskip" aria-label="Close the introduction">${icon('x', 24)}</button></header>
    <div class="fm-stage"></div>
    <footer class="fm-bar"><div class="fm-seg" role="group" aria-label="Scenes">${SCENES.map((s, i) => html`<button data-act="fgo" data-i="${i}" aria-label="Scene ${i + 1}: ${s.name}"><i><b></b></i><span>${s.name}</span></button>`)}</div>
      <div class="fm-ctl"><button data-act="fprev" aria-label="Previous scene">${icon('prev', 24)}</button><button class="play" data-act="fplay"></button><button data-act="fnext" aria-label="Next scene">${icon('next', 24)}</button><button data-act="freplay" aria-label="Replay from the start">${icon('repeat', 22)}<span class="lg">Replay</span></button><button data-act="fspeed" class="num" aria-label="Speed: normal">1×</button><p class="fm-now"></p></div></footer>`);
  F.stage = el.querySelector('.fm-stage'); F.hid = [...document.body.children].filter(x => !['SCRIPT', 'DIALOG'].includes(x.tagName) && x.id !== 'toasts' && !x.inert); F.hid.forEach(x => { x.inert = true; });
  document.body.append(el); document.documentElement.classList.add('filming', 'filmed'); el.focus({preventScroll: true});
  addEventListener('keydown', keys); addEventListener('resize', fit); document.addEventListener('visibilitychange', hush); addEventListener('hashchange', left);
  window.film = {get scene() { return F ? F.i + 1 : 0; }, get t() { return F?.t; }, get playing() { return !!F?.on; }, get dur() { return SCENES[F.i].dur; }, set rate(v) { F.rate = v; }, get music() { return F?.snd && {state: F.snd.state, ...F.snd.info}; }, show(i, t) { show(i - 1, t); set(false); }};
  if (F.d.music) { F.snd = music(F.d.music, sound); sound(); }
  show(0, 0); if (calm.matches) { F.still = true; el.classList.add('calm'); seekTo(stops(0)[0]); set(false); } else set(true);
}

function sound() {
  const b = F?.el.querySelector('.fm-snd'), s = F?.snd?.state; if (!b || !s) return; b.hidden = s === 'broken'; b.dataset.state = s;
  const say = {on: 'Sound on', off: 'Sound off', blocked: 'Click for sound'}[s]; put(b, html`${icon(s === 'on' ? 'sound' : 'mute', 24)}<span class="lg">${say}</span>`); b.setAttribute('aria-label', s === 'on' ? 'Turn the music off' : 'Turn the music on');
}
function show(i, t = 0) {
  const s = SCENES[i], from = F.root ? spots(F.root) : new Map(), old = F.root; F.old?.remove(); F.oldClip?.end(); F.old = old; F.oldClip = F.clip;
  const m = narrow.matches, x = {d: F.d, m, S}, root = document.createElement('div'); root.className = `fm-scene fs-${s.id}`; root.dataset.scene = i + 1;
  put(root, html`${s.full ? '' : html`<div class="fm-vis" inert aria-hidden="true"><div class="fm-box">${s.build(x)}</div></div>`}<div class="fm-text ${s.full || ''}">${s.full ? s.build(x) : s.text.map(p => html`<div class="fm-p">${p.k ? html`<p class="fm-k">${p.k}</p>` : ''}<h2>${words(p.h)}</h2>${p.p ? html`<p class="fm-d">${p.p}</p>` : ''}${p.why ? html`<p class="fm-why"><b>Why it happens</b>${p.why}</p>` : ''}${p.more || ''}</div>`)}</div>`);
  if (old) { old.style.zIndex = 1; old.inert = true; } root.style.zIndex = 2; F.stage.append(root); F.root = root; F.i = i; F.m = m; size();
  const c = F.clip = new Clip(root); root.querySelectorAll('.fm-p').forEach((p, n) => {
    const a = s.text[n].at, z = s.text[n + 1]?.at ?? Infinity; c.on(p, 'gone', -1, a).on(p, 'past', z, Infinity);
    c.in(p.querySelectorAll('.w>span'), a, {y: 34, rx: -85, dur: 560, gap: 42}).in(p.querySelectorAll('.fm-k'), a, {y: 0, x: -14}).in(p.querySelectorAll('.fm-d'), a + 320, {y: 12}).in(p.querySelectorAll('.fm-why'), a + 700, {y: 12, rx: -60}).in(p.querySelectorAll('.fm-row'), a + 500, {y: 12, gap: 180}); if (z < Infinity) c.out(p, z - 300, {y: -10, dur: 280});
  });
  s.cue(c, x); c.seek(0); if (old) { travel(c, from); c.run(old, [{opacity: 1}, {opacity: 0}], 0, 420); }
  F.el.querySelectorAll('.fm-seg button').forEach((b, n) => { b.classList.toggle('done', n < i); if (n === i) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
  F.fill = F.el.querySelector('.fm-seg [aria-current] b'); F.el.querySelectorAll('.fm-seg b').forEach(b => { b.style.transform = ''; });
  put(F.el.querySelector('.fm-now'), html`<b>${i + 1} of ${SCENES.length}</b><span class="lg">${s.name}</span>`); F.el.dataset.scene = i + 1; seekTo(t);
}
function seekTo(t) { F.t = Math.max(0, Math.min(t, SCENES[F.i].dur)); F.clip.seek(F.t); F.fill.style.transform = `scaleX(${F.t / SCENES[F.i].dur})`; if (F.old && F.t > 430) { F.old.remove(); F.oldClip?.end(); F.old = F.oldClip = null; } }
const stops = i => SCENES[i].stops || SCENES[i].text?.slice(1).map(p => p.at - 320).concat(SCENES[i].dur - 200) || [SCENES[i].dur - 200];

function size() {
  if (!F?.root) return; if (narrow.matches !== F.m && F.i >= 0) return show(F.i, F.t);
  const v = F.root.querySelector('.fm-vis'), b = F.root.querySelector('.fm-box'); if (!v) return;
  const [w, h] = [560, 520], k = Math.min(1.5, v.clientWidth / w, v.clientHeight / h); b.style.transform = `translate(${(v.clientWidth - w * k) / 2}px,${(v.clientHeight - h * k) / 2}px) scale(${k})`;
}
const fit = () => { size(); if (F?.clip && !F.on) F.clip.seek(F.t); };
function set(playing) {
  F.on = playing; const b = F.el.querySelector('.play'), done = F.i === SCENES.length - 1 && F.t >= SCENES[F.i].dur; put(b, html`${icon(playing ? 'pause' : 'play', 26)}<span>${playing ? 'Pause' : F.t || F.i ? 'Resume' : 'Play'}</span>`); b.setAttribute('aria-pressed', String(!playing)); F.el.classList.toggle('held', !playing && !done);
  F.snd?.[playing ? 'play' : 'hold'](); cancelAnimationFrame(F.raf); if (!playing) return; let last = performance.now();
  const tick = now => { if (!F?.on) return; const dt = Math.min(80, now - last) * PACE * F.speed * F.rate; last = now; if (F.t + dt >= SCENES[F.i].dur) { if (F.i < SCENES.length - 1) show(F.i + 1); else { seekTo(SCENES[F.i].dur); return finish(); } } else seekTo(F.t + dt); F.raf = requestAnimationFrame(tick); };
  F.raf = requestAnimationFrame(tick);
}
function step(d) {                                   // with reduced motion, each press shows the next settled picture
  if (!F.still) { const n = F.i + d; if (n >= SCENES.length) return finish(); const to = Math.max(0, n); return show(to, F.on ? 0 : stops(to)[0]); }
  const all = SCENES.flatMap((_, i) => stops(i).map(t => [i, t])), at = all.findIndex(([i, t]) => i === F.i && t >= F.t - 1), n = all[Math.max(0, at + d)]; if (!n) return finish(); if (n[0] !== F.i) show(n[0], n[1]); else seekTo(n[1]);
}

/** Skipping is a quick fade. The film's own ending lands on the home page's orange header. */
async function finish(skip) {
  if (!F || F.leaving) return; F.leaving = true; F.on = false; cancelAnimationFrame(F.raf); F.snd?.stop(skip ? 260 : 1400); 
  const el = F.el, hero = document.querySelector('#main .hero'); scrollTo(0, 0); F.hid.forEach(x => { x.inert = false; }); document.documentElement.classList.remove('filming', 'filmed');
  const wait = a => a.finished.catch(() => {});
  if (!skip && hero && !calm.matches && F.i === SCENES.length - 1) {
    const f = document.createElement('div'); f.className = 'fm-field'; const st = F.stage.getBoundingClientRect(), r = hero.getBoundingClientRect(); document.body.append(f);
    el.style.background = 'none'; F.root.querySelector('.fm-sun').style.visibility = 'hidden'; F.root.style.background = 'none'; [...el.querySelectorAll('.fm-top,.fm-bar,.fm-scene>*')].forEach(x => x.animate([{opacity: 1}, {opacity: 0}], {duration: 320, fill: 'forwards'}));
    const cut = q => `inset(${q.top}px ${innerWidth - q.right}px ${Math.max(0, innerHeight - q.bottom)}px ${q.left}px)`;
    await wait(f.animate([{clipPath: cut(st)}, {clipPath: cut(r)}], {duration: HERO, easing: 'cubic-bezier(.6,0,.15,1)', fill: 'forwards'})); await wait(f.animate([{opacity: 1}, {opacity: 0}], {duration: 320, fill: 'forwards'})); f.remove();
  } else if (!calm.matches) await wait(el.animate([{opacity: 1}, {opacity: 0}], {duration: 260, fill: 'forwards'}));
  close();
}
function close() { if (!F) return; F.on = false; cancelAnimationFrame(F.raf); F.clip?.end(); F.el.remove(); F.hid.forEach(x => { x.inert = false; }); document.documentElement.classList.remove('filming', 'filmed'); removeEventListener('keydown', keys); removeEventListener('resize', fit); document.removeEventListener('visibilitychange', hush); removeEventListener('hashchange', left); F.snd?.stop(260); const b = F.back; F = null; (b?.isConnected && b !== document.body ? b : document.querySelector('#main')).focus({preventScroll: true}); }
function left() { if (F && !F.leaving) { F.leaving = true; close(); } }                     // the browser's back button leaves the film
function hush() { if (document.hidden && F?.on) { F.resume = true; set(false); } else if (!document.hidden && F?.resume) { F.resume = false; set(true); } }
function keys(e) {
  if (e.altKey || e.ctrlKey || e.metaKey) return; const k = e.key;
  if (k === 'Escape') finish(true); else if (k === 'ArrowRight') step(1); else if (k === 'ArrowLeft') step(-1); else if (k === 'm') F.snd?.toggle(); else if ((k === ' ' || k === 'k') && !(k === ' ' && e.target.closest?.('button'))) { e.preventDefault(); toggle(); }
}
const toggle = () => { if (F.still) { F.still = false; F.el.classList.remove('calm'); } set(!F.on); };
on('fplay', toggle); on('fprev', () => step(-1)); on('fnext', () => step(1)); on('fgo', (el, d) => show(+d.i, F.on ? 0 : stops(+d.i)[0]));
on('fsound', () => F.snd?.toggle()); on('freplay', () => { F.snd?.restart(); show(0, F.still ? stops(0)[0] : 0); if (!F.still) set(true); }); on('fskip', () => finish(true)); on('fdone', () => finish());
on('fspeed', el => { F.speed = SPEEDS[(SPEEDS.indexOf(F.speed) + 1) % SPEEDS.length]; el.textContent = F.speed + '×'; el.setAttribute('aria-label', F.speed === 1 ? 'Speed: normal' : `Speed: ${F.speed} times`); });
