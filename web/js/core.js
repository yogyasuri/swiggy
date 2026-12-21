// Tiny runtime: escaped templates, API client, state, routing and dialogs.
export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];

class Raw { constructor(s) { this.s = s; } toString() { return this.s; } }
export const raw = s => new Raw(s);
const esc = v => String(v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const val = v => v == null || v === false || v === true ? '' : v instanceof Raw ? v.s : Array.isArray(v) ? v.map(val).join('') : esc(v);
/** Everything interpolated is escaped unless it came from html`` itself. */
export const html = (p, ...v) => new Raw(p.reduce((a, s, i) => a + s + (i < v.length ? val(v[i]) : ''), ''));
export const put = (el, h) => { if (el) el.innerHTML = val(h); };

export const rs = n => '₹' + Math.round(n).toLocaleString('en-IN');
export const plural = (n, w, p) => `${n} ${n === 1 ? w : p || w + 's'}`;
export const time = t => new Date(t * 1000).toLocaleTimeString('en-IN', {hour: 'numeric', minute: '2-digit'});
export const day = t => new Date(t * 1000).toLocaleDateString('en-IN', {day: 'numeric', month: 'short'});

export const S = {state: null, run: {taps: 0, start: 0}};
const subs = [];
export const onState = f => subs.push(f);
export function setState(st) { S.state = st; subs.forEach(f => f(st)); }

export async function api(path, body) {
  let r;
  try { r = await fetch('/api/' + path, body === undefined ? {} : {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}); }
  catch { throw Object.assign(new Error("Can't reach the server. Check that it's running, then try again."), {data: {}}); }
  const d = await r.json().catch(() => ({error: 'Unexpected response from the server.'}));
  if (!r.ok) throw Object.assign(new Error(d.error || 'Something went wrong.'), {data: d, code: r.status});
  return d;
}

/** Runs a cart change; if it would replace another restaurant's items, asks first. */
export async function withReplace(fn) {
  try { return await fn(false); }
  catch (e) {
    if (!e.data?.conflict) throw e;
    const ok = await confirmBox({title: 'Replace your cart?', text: `Your cart has items from ${e.data.current}. A cart holds one restaurant at a time, so adding from ${e.data.next} will remove them.`, yes: 'Replace cart', no: 'Keep my cart'});
    return ok ? fn(true) : null;
  }
}

export function toast(text, bad) {
  const d = document.createElement('div'); d.className = 'toast' + (bad ? ' bad' : ''); d.textContent = text; $('#toasts').append(d);
  while ($('#toasts').children.length > 2) $('#toasts').firstChild.remove();
  setTimeout(() => d.remove(), bad ? 6000 : 3000);
}

// actions: <button data-act="name" data-x="…">
const acts = {};
export const on = (name, f) => { acts[name] = f; };
document.addEventListener('click', async e => {
  if (e.target.closest('button,a,summary,label')) { S.run.taps++; S.run.start ||= Date.now(); }
  if (e.target === $('#dialog')) return closeDialog();
  const el = e.target.closest('[data-act]');
  if (!el || el.disabled || el.getAttribute('aria-disabled') === 'true') return;
  const f = acts[el.dataset.act]; if (!f) return;
  if (el.tagName !== 'INPUT') e.preventDefault();
  if (el.dataset.busy) return;
  el.dataset.busy = 1; const t = setTimeout(() => el.classList.add('busy'), 180);
  try { await f(el, el.dataset); } catch (err) { toast(err.message, true); if (!err.code) console.warn(err); }
  clearTimeout(t); delete el.dataset.busy; el.classList.remove('busy');
});
document.addEventListener('submit', async e => {
  const f = acts[e.target.dataset.submit]; if (!f) return;
  e.preventDefault();
  try { await f(e.target, Object.fromEntries(new FormData(e.target))); } catch (err) { toast(err.message, true); }
});
document.addEventListener('change', async e => {
  const f = acts[e.target.dataset?.change]; if (!f) return;
  try { await f(e.target, e.target.dataset); } catch (err) { toast(err.message, true); }
});

// dialogs
let done = null;
export function openDialog(h, label) {
  const d = $('#dialog'); put(d, h); d.setAttribute('aria-label', label || 'Dialog'); if (!d.open) d.showModal();
  return new Promise(r => { done = r; });
}
export function closeDialog(v) { const d = $('#dialog'); const f = done; done = null; if (d.open) d.close(); f?.(v); }
$('#dialog').addEventListener('close', () => { const f = done; done = null; f?.(); });
on('close', (el, d) => closeDialog(d.value));
export const confirmBox = ({title, text, yes, no = 'Cancel'}) => openDialog(html`<div class="sheet"><h2>${title}</h2><p>${text}</p><div class="row end"><button class="btn ghost" data-act="close">${no}</button><button class="btn" data-act="close" data-value="yes">${yes}</button></div></div>`, title).then(v => v === 'yes');

// routing
const routes = []; let cleanup = null, turn = 0;
export const page = (rx, f) => routes.push([rx, f]);
export const go = h => { if (location.hash === h) render(); else location.hash = h; };
export const query = () => new URLSearchParams(location.hash.split('?')[1] || '');
export const current = () => location.hash.split('?')[0] || '#/';
/** Each page returns {title, body, ready?(root), leave?()}. Late results from an old page are dropped. */
export async function render(keep) {
  const my = ++turn, path = current(); cleanup?.(); cleanup = null;
  const hit = routes.map(([rx, f]) => [path.match(rx), f]).find(x => x[0]); const main = $('#main');
  const slow = setTimeout(() => { if (my === turn && !keep) put(main, skeleton()); }, 120);
  let out;
  try { out = hit ? await hit[1](...hit[0].slice(1).map(decodeURIComponent)) : {title: 'Page not found', body: html`<div class="wrap empty"><h1>We couldn't find that page</h1><a class="btn" href="#/">Go to home</a></div>`}; }
  catch (e) { out = {title: 'Problem', body: html`<div class="wrap empty"><h1>${e.code === 404 ? 'Not found' : 'That didn’t load'}</h1><p>${e.message}</p><div class="row center"><button class="btn" data-act="reload">Try again</button><a class="btn ghost" href="#/">Go to home</a></div></div>`}; }
  clearTimeout(slow); if (my !== turn) return out?.leave?.();
  const y = scrollY; put(main, out.body); document.title = `${out.title} · Swiggy Next (concept)`; cleanup = out.leave || null;
  scrollTo(0, keep ? y : 0); subs.forEach(f => f(S.state)); await out.ready?.(main);
}
on('reload', () => render()); on('skip', () => $('#main').focus());
export const skeleton = () => html`<div class="wrap" aria-busy="true" aria-label="Loading"><div class="sk" style="height:44px;width:46%"></div><div class="grid cards">${Array.from({length: 8}, () => html`<div><div class="sk" style="height:150px"></div><div class="sk line"></div><div class="sk line short"></div></div>`)}</div></div>`;
/** Wraps a loader so that only the most recent call may draw; older, slower replies are dropped. */
export const latest = () => { let n = 0; return async p => { const my = ++n, r = await p; return my === n ? r : null; }; };
export const debounce = (f, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => f(...a), ms); }; };
