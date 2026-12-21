// The introduction's soundtrack. It follows the film: plays while the film plays, holds when it holds, fades out at the end. The track plays once per showing; only Replay starts it again.
const LEVEL = .6;          // sound is on at the start of every showing; turning it off lasts for that showing

export function music(src, changed) {
  const a = new Audio(src); a.preload = 'auto'; a.volume = 0;
  let want = false, off = false, blocked = false, broken = false, ended = false, played = false, timer = 0;
  a.addEventListener('ended', () => { played = true; });
  const fade = (to, ms, then) => { clearInterval(timer); const from = a.volume, t0 = performance.now(); timer = setInterval(() => { const p = Math.min(1, (performance.now() - t0) / ms); a.volume = from + (to - from) * p; if (p === 1) { clearInterval(timer); then?.(); } }, 30); };
  // Browsers may refuse sound until the visitor clicks or presses a key. The film carries on, and the music joins at that moment.
  const gesture = e => { if (!e.target.closest?.('[data-act=fsound],[data-act=fskip]') && e.key !== 'Escape') sync(900); };
  const listen = on => ['pointerdown', 'click', 'keydown'].forEach(n => document[on ? 'addEventListener' : 'removeEventListener'](n, gesture));
  const block = v => { if (v !== blocked) { blocked = v; listen(v); } changed(); };
  function sync(ms) {
    if (ended || broken || played) return;
    if (!want || off) return fade(0, ms, () => a.pause());
    a.play().then(() => { if (ended) return a.pause(); block(false); if (want && !off) fade(LEVEL, ms); }, e => { if (ended || e.name === 'AbortError') return; if (e.name === 'NotAllowedError') block(true); else { broken = true; console.warn('Music:', e.message); changed(); } });
  }
  return {
    play() { want = true; sync(900); }, hold() { want = false; sync(200); }, restart() { played = false; a.currentTime = 0; },
    toggle() { if (blocked && !off) return sync(300); off = !off; if (off && blocked) block(false); sync(300); changed(); },
    stop(ms) { if (ended) return; ended = true; listen(false); fade(0, ms, () => { a.pause(); a.removeAttribute('src'); a.load(); }); },
    get state() { return broken ? 'broken' : off ? 'off' : blocked ? 'blocked' : 'on'; }, get info() { return {paused: a.paused, time: a.currentTime, volume: a.volume, length: a.duration}; }
  };
}
