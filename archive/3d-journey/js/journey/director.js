// The journey itself: seven places, the camera moves between them, the opening film, and the panels beside the 3D world.
import {$, $$, S, api, html, put, on, raw, rs, plural, latest, debounce, setState, withReplace, toast} from '../core.js';
import {icon} from '../art.js';
import {list as DEMOS, WHO} from './demos.js';
import {begin, wait, skip, tw, ease, reduced} from './time.js';

export const SECTIONS = [['overview', 'Executive overview'], ['customer', 'Customer experience'], ['student', 'Student commerce'], ['delivery', 'Delivery intelligence'], ['ai', 'AI ecosystem'], ['operations', 'Operations dashboard'], ['impact', 'Business impact']];
const IDS = SECTIONS.map(s => s[0]), LEAD = {
  overview: 'A simpler Swiggy in the customer’s hands, and a smarter network behind it. Follow one order from a craving to a doorstep.',
  customer: 'Fewer decisions, honest prices, and no repeated work.', student: 'Good food on a student budget. No campus needed.',
  delivery: 'Pull back from one order and the whole city comes into view.', ai: 'Ask in your own words. Stay in control of what happens next.',
  operations: 'The same orders, seen from behind the scenes.', impact: 'What changes for customers also changes the cost of delivering.'};
const J = {w: null, sec: null, demo: null, D: null, who: 'claude', tour: false, step: 0, tab: 'story', par: {hour: 20, riders: 48, demand: 1, traffic: 1, batching: 1}, data: null};
let W3 = null, raf = 0, lastT = 0, root = null, ok = () => true, frame = null, booted = false, booting = null;
const mobile = () => innerWidth < 860;
const hr = h => { const m = Math.round(h * 60), H = Math.floor(m / 60) % 24; return `${H % 12 || 12}:${String(m % 60).padStart(2, '0')} ${H < 12 ? 'am' : 'pm'}`; };
const pressed = b => raw(`aria-pressed="${b ? 'true' : 'false'}"`);
const go = s => { const h = '#/next/' + s; if (location.hash === h) arrive(s); else location.hash = h; };

/* ---------- shell ---------- */
function shell() {
  root = document.createElement('div'); root.id = 'journey'; document.body.append(root);
  put(root, html`<canvas id="jcv" aria-hidden="true"></canvas><div id="jphone" hidden><iframe title="The working app, shown on a phone" tabindex="-1"></iframe></div><div class="jvig" aria-hidden="true"></div>
    <header class="jtop"><a class="jlogo" href="#/next/overview"><img src="assets/icon.svg" alt="" width="30" height="30"><b>swiggy next</b></a><p class="jnotice">Concept prototype. Simulated data. Not affiliated with Swiggy.</p><button class="jb sm ghost" data-act="jflat">${localStorage.jflat ? 'Turn on 3D' : 'Simple view'}</button><a class="jb sm" href="#/">Open the app</a></header>
    <div id="jcap" aria-hidden="true"></div><section id="jpanel" aria-live="polite" aria-label="About this section"></section><div id="jtour" role="region" aria-label="Guided tour" hidden></div>
    <nav id="jnav" aria-label="Journey">${SECTIONS.map(([k, t], i) => html`<a href="#/next/${k}" data-k="${k}"><i>${i + 1}</i><span>${t}</span></a>`)}</nav><div id="jload" role="status"><img src="assets/icon.svg" alt="" width="64" height="64"><p>Building the city</p></div><button id="jskip" class="jb ghost" data-act="jskip" hidden>Skip intro</button>`);
  frame = $('iframe', root);
  root.addEventListener('pointermove', e => { if (J.w && e.pointerType !== 'touch') { J.w.mouse.x = e.clientX / innerWidth * 2 - 1; J.w.mouse.y = e.clientY / innerHeight * 2 - 1; root.style.setProperty('--mx', J.w.mouse.x.toFixed(3)); root.style.setProperty('--my', J.w.mouse.y.toFixed(3)); } });
  $('#jcv').addEventListener('click', e => pick(e.clientX, e.clientY));
}
async function boot() {
  if (!root) shell(); root.hidden = false; document.body.classList.add('in-journey');
  if (!booted) {
    J.D = await opsData(); await document.fonts.load('700 40px Figtree', 'Swiggy ₹').catch(() => {});
    if (!localStorage.jflat) try {
      W3 = await import('./world.js'); J.w = new W3.World($('#jcv')); J.w.city.load(J.D); J.kit = await import('./kit.js'); J.w.frame(.016);
      $('#jcv').addEventListener('webglcontextlost', e => { e.preventDefault(); flat(); toast('3D stopped working, so this is the simple view.', true); });
    } catch (e) { console.info('3D is unavailable, using the simple view:', e.message); J.w = null; }
    if (!J.w) flat(); booted = true; $('#jload').remove(); addEventListener('resize', debounce(() => { if (!J.w) return; J.w.size(); padding(); const s = shot(J.sec); if (s && J.sec !== 'intro') J.w.fly({...s, dur: 0}); }, 120));
  }
  cancelAnimationFrame(raf); lastT = performance.now(); if (J.w) raf = requestAnimationFrame(loop);
}
function flat() { J.w = null; cancelAnimationFrame(raf); root.classList.add('flat'); $('#jflat')?.remove(); }
function loop(t) { raf = requestAnimationFrame(loop); const dt = Math.min(.1, (t - lastT) / 1000); lastT = t; if (document.hidden || !dt) return; J.w.frame(dt); root.dataset.fps = J.w.fps || ''; pinPhone(); }
export function close() { cancelAnimationFrame(raf); begin(); clearTimeout(J.timer); J.sec = null; root && (root.hidden = true); document.body.classList.remove('in-journey'); }

/* ---------- the live app on the phone ---------- */
const PW = 390, PH = 840; let phoneOn = false;
async function phone(h) {
  if (!h || mobile()) return; const f = frame;
  if (!f.getAttribute('src')) { f.src = './' + h; return; }
  try { const w = f.contentWindow; w.location.hash = h; await w.refreshNext?.(); } catch { f.src = './' + h; }
}
function showPhone(v) { phoneOn = v && !mobile(); $('#jphone').hidden = !phoneOn; }
function pinPhone() { if (!phoneOn) return; const m = J.w.pin(PW, PH), el = $('#jphone'); el.style.visibility = m ? '' : 'hidden'; if (m) el.style.transform = m; }

/* ---------- camera positions ---------- */
function padding() { if (!J.w) return; const m = mobile(); J.w.pad = m ? {x: 0, y: Math.min(innerHeight * .46, 400)} : {x: J.sec === 'intro' ? 0 : 430, y: 60}; }
function shot(sec, step = J.step) {
  const w = J.w; if (!w) return null; const {v3, AT} = W3, m = mobile(), P = AT.phone;
  if (sec === 'overview') { const d = w.fit(m ? 32 : 37, m ? 20 : 19); return {at: v3(-3.6, 7.5 + d * .24, d * .95), to: v3(-1, 7.4, 0)}; }
  if (sec === 'customer') { const to = m ? AT.s1.clone() : P.clone().add(v3(2.85, 0, 0)), d = m ? w.fit(5.9, 6.6) : w.fit(9.2, 6.9); return {at: to.clone().add(v3(m ? 0 : .7, .35, d)), to}; }
  if (sec === 'student') { const to = m ? AT.s2.clone() : P.clone().add(v3(-2.85, 0, 0)), d = m ? w.fit(5.9, 6.6) : w.fit(9.2, 6.9); return {at: to.clone().add(v3(m ? 0 : -.7, .35, d)), to}; }
  if (sec === 'ai') { const to = AT.s3.clone(), d = w.fit(9.2, 7); return {at: to.clone().add(v3(0, .5, d)), to}; }
  if (sec === 'operations') { const d = w.fit(26, 17); return {at: v3(-d * .32, d * .5, d * .78), to: v3(0, 0, .5)}; }
  if (sec === 'impact') { const d = w.fit(30, 19); return {at: v3(0, 5 + d * .3, d * .92), to: v3(0, 4.8, -4)}; }
  const d = w.fit(27.5, 21); return [{at: v3(d * .16, d * .16, d * .5), to: v3(0, .6, -1)}, {at: v3(0, d * .86, d * .46), to: v3(0, 0, 0)}, {at: v3(0, d * .82, d * .52), to: v3(0, 0, 0)}, {at: v3(-d * .3, d * .55, d * .7), to: v3(0, .4, 0)}, {at: v3(-d * .12, d * .62, d * .7), to: v3(0, 0, 0)},
    {at: v3(d * .05, d * .74, d * .62), to: v3(0, 0, 0)}, {at: v3(d * .1, d * .8, d * .52), to: v3(0, 0, 0)}, {at: v3(d * .22, d * .66, d * .62), to: v3(0, 0, 0)}, {at: v3(d * .05, d * .78, d * .56), to: v3(0, 0, 0)}, {at: v3(-d * .22, d * .62, d * .7), to: v3(0, 0, 0)}][step];
}
/** Points the camera passes through, so each move shows how two sections connect. */
function via(a, b) {
  const {v3} = W3, V = {
    'overview>customer': [[-6, 12, 24], [-7.5, 8.5, 15]], 'customer>student': [[-9.6, 7.4, 17]], 'student>customer': [[-10.4, 7.4, 17]], 'student>delivery': [[-11, 11, 17], [-3, 15, 21]], 'customer>delivery': [[-7, 11, 18]],
    'delivery>ai': [[4, 14, 20], [9.5, 11.5, 15]], 'ai>operations': [[13, 7.5, 13], [8, 7, 19]], 'operations>impact': [[-2, 18, 28]], 'intro>overview': []}[a + '>' + b];
  if (V) return V.map(p => v3(...p)); const v = J.w.view, s = shot(b); if (!s) return []; const m = v3(v.px, v.py, v.pz).lerp(s.at, .5); return [m.add(v3(0, 4, 6))];
}

/* ---------- arriving somewhere ---------- */
export async function arrive(sec) {
  const first = !booted; booting ||= boot().finally(() => { booting = null; }); const mineAt = J.want = sec || ''; await booting; if (J.want !== mineAt) return;
  if (!sec || !IDS.includes(sec)) { if (J.w && !reduced() && (!localStorage.jseen || J.replay)) { J.replay = false; return intro(); } sec = 'overview'; }
  const from = J.sec; ok = begin(); const mine = ok; clearTimeout(J.timer); J.sec = sec; J.demo = null; J.data = null; J.node = null; J.set = null; J.sel = null; root.dataset.section = ''; $('#jskip').hidden = true; cap(); document.title = `${SECTIONS[IDS.indexOf(sec)][1]} · Swiggy Next (concept)`;
  $$('#jnav a').forEach(a => a.dataset.k === sec ? a.setAttribute('aria-current', 'step') : a.removeAttribute('aria-current')); const cur = $('#jnav [aria-current]'); cur.parentNode.scrollTo({left: cur.offsetLeft - innerWidth / 2 + 40, behavior: 'smooth'}); drawTour(); const p = $('#jpanel'); p.classList.add('off'); await new Promise(r => setTimeout(r, from && !reduced() ? 180 : 0)); if (!mine()) return;
  const w = J.w; if (['customer', 'student'].includes(sec)) J.demo = {customer: 'search', student: 'nutrition'}[sec]; if (sec === 'ai') J.demo = 'assistant'; J.step = 0; J.tab = 'story'; padding(); let flight = null;
  if (w) {
    w.sweep(); const near = ['customer', 'student'].includes(sec); if (!near) showPhone(false); pose(sec); const s = shot(sec), v = from ? via(from, sec) : [];
    if (from === 'customer' && sec === 'student' || from === 'student' && sec === 'customer') tw(w.turn, {y: w.turn.y + (sec === 'student' ? -Math.PI * 2 - .32 : Math.PI * 2 + .32)}, 2.1).then(() => { w.turn.y = sec === 'student' ? -.16 : .16; }); else w.turn.y = sec === 'student' ? -.16 : .16;
    flight = w.fly({...s, via: v, dur: from ? v.length > 1 ? 3 : 2.3 : 1.2});
  }
  await panel(mine); if (!mine()) return; if (flight) { await Promise.race([flight, wait(1.3)]); } if (!mine()) return; p.classList.remove('off'); root.dataset.section = sec; if (flight) await flight; if (!mine()) return; ACT[sec]?.(mine);
}
/** Sets the world up for a section. The camera then flies through it. */
function pose(sec) {
  const w = J.w, {v3, AT, CHAIN} = W3, c = w.city; w.stage.position.copy(sec === 'student' ? AT.s2 : sec === 'ai' ? AT.s3 : AT.s1); w.title(sec === 'overview'); w.chain(false); w.chain(['overview', 'impact'].includes(sec), 2.6, sec === 'impact' ? 3 : 0); w.passOn = false;
  w.pass.to(sec === 'overview' ? {x: AT.s2.x, y: AT.s2.y, z: AT.s2.z, s: .62, ry: .5, o: 1} : {o: 0, s: .2}, .8); tw(w.coreU.busy, {value: 0}, .5); w.logo.to({s: 0, o: 0}, .4); w.core.visible = true; w.beam.visible = ['overview', 'customer', 'student'].includes(sec); w.coreMesh.visible = w.coreWire.visible = true; const big = k => ({x: k, y: k, z: k}), city = ['delivery', 'operations'].includes(sec); tw(w.core.scale, big(sec === 'ai' ? .62 : city ? .001 : 1), 1.4); tw(w.phone.scale, big(city ? .001 : 1), city ? 1.6 : .9, {delay: city ? .5 : 0});
  c.clear(); clearRiders(); c.tall = ['overview', 'ai', 'impact'].includes(sec) ? .8 : 1; c.youTag.to({o: ['delivery', 'operations'].includes(sec) ? 1 : 0}, .6); const hex = !['customer', 'student', 'delivery'].includes(sec); if (sec === 'delivery') c.morph(false, 1); else c.morph(hex, hex ? 2.6 : 1.6);
  c.show(sec === 'operations' ? {heat: 'live', low: true, orders: true, upto: 0, riders: true, moved: true} : hex ? {heat: 'pred'} : {}); const R = Math.random, homes = c.homes, u = w.dust.u; tw(u.alpha, {value: sec === 'ai' ? .9 : sec === 'overview' ? .8 : .4}, .8); u.swirl.value = 1.2; u.size.value = sec === 'overview' || sec === 'impact' ? 1.5 : 1;
  if (sec === 'overview' || sec === 'impact') { const pts = new W3.T.CatmullRomCurve3(CHAIN.map(x => x[1]), false, 'catmullrom', .45).getPoints(300); w.dust.shape((i, s) => { const p = pts[Math.floor(R() * 300)], r = R() ** 2 * .9, a = R() * 6.283; return [p.x + Math.cos(a) * r, p.y + Math.sin(a) * r, p.z + (R() - .5) * r]; }, 2.6); }
  else if (sec === 'ai') { const hot = c.cells.filter(x => x.zone).sort((a, b) => b.zone.pred / b.zone.cells.length - a.zone.pred / a.zone.cells.length).slice(0, 26).map(x => W3.arc(v3(x.x, 1.5, x.z), AT.core.clone(), 2.5, 40)); w.dust.shape(i => { const p = hot[i % 26][Math.floor(R() ** .7 * 39.9)]; return [p.x + (R() - .5) * .3, p.y + (R() - .5) * .3, p.z + (R() - .5) * .3]; }, 2.8); c.paths('up', hot.map((pts, i) => ({pts, color: i % 3 ? '#ff5200' : '#ffb35c', delay: i / 60})), {r: .03, speed: 3, gap: 4, base: .06}, 2.4); }
  else w.dust.shape(() => { const h = homes[Math.floor(R() * homes.length)]; return [h[0], h[3] + .1 + R() * .5, h[1]]; }, 2.4);
}
const clearRiders = () => J.w?.city.riders.forEach(q => { q.go = null; });

/* ---------- panels ---------- */
const headr = (n = SECTIONS.find(s => s[0] === J.sec)[1]) => html`<h1>${n}</h1><p class="jlead">${LEAD[J.sec]}</p>`;
async function panel(mine = ok) { const f = {overview: pOverview, delivery: pDelivery, operations: pOps, impact: pImpact}[J.sec]; if (f) { const h = await f(); if (mine()) put($('#jpanel'), h); } else await demo(mine, true); }
function pOverview() {
  return html`${headr('Swiggy Next')}<div class="jrow"><button class="jb big" data-act="jtour">Explore Swiggy Next</button><button class="jb ghost" data-act="jintro" ${J.w ? '' : raw('hidden')}>Replay the opening</button></div>
  <ul class="jpill">${[['customer', 'Frictionless customer experience', 'Search, reorder and pay without surprises'], ['student', 'Student-centric commerce', 'Budgets, nutrition, Meal Pass and groups'], ['delivery', 'Intelligent fulfilment', 'A live forecast on a hexagon grid'], ['ai', 'AI-powered commerce', 'One set of tools for every assistant']].map(([k, t, s]) => html`<li><a href="#/next/${k}"><b>${t}</b><small>${s}</small></a></li>`)}</ul><p class="jm">Everything here runs on the working prototype with simulated data. Swiggy's own systems weren't changed.</p>`;
}
async function demo(mine, fresh) {
  const d = DEMOS[J.demo], tabs = Object.entries(DEMOS).filter(([, x]) => x.sec === J.sec), p = $('#jpanel');
  if (fresh || !$('#jbody')) put(p, html`${headr()}${tabs.length > 1 ? html`<div class="jtabs" role="group" aria-label="Demonstrations">${tabs.map(([k, x]) => html`<button data-act="jdemo" data-k="${k}" ${pressed(k === J.demo)}>${x.tab}</button>`)}</div>` : ''}<p class="jhow">${d.how}</p><div id="jform">${d.form ? d.form(J, null) : ''}</div><div id="jbody" class="jload">Loading</div>${d.phone ? html`<button class="jlink" id="jopen" data-act="jopen">Open this in the full app ${icon('right', 16)}</button>` : ''}`);
  let data; try { data = await d.load(J); } catch (e) { if (mine()) put($('#jbody'), html`<p class="jnote bad">${e.message}</p>`); return; } if (!mine()) return; J.data = data; put($('#jform'), d.form ? d.form(J, data) : ''); put($('#jbody'), d.body(data, J)); $('#jbody').className = ''; const h = d.phone?.(data); if ($('#jopen')) $('#jopen').dataset.h = h || '#/connect'; phone(h);
}
async function act(fresh, mine = ok) { const d = DEMOS[J.demo]; if (J.w && J.data) { root.dataset.playing = J.demo; try { await d.play(J, J.data, mine, fresh); } finally { if (mine()) root.dataset.playing = ''; } } }
/** Runs the current demonstration again, usually after the visitor changed something. */
async function again(fresh) {
  const mine = ok = begin(), d = DEMOS[J.demo]; const active = document.activeElement, f = active?.closest('#jpanel') && [active.dataset.act, active.dataset.k, active.dataset.v || active.dataset.q || active.dataset.id]; const keep = d.keep && !fresh, aiOn = J.demo === 'assistant' && J.node;
  await demo(mine, fresh); if (!mine()) return; if (f?.[0]) $$(`[data-act=${f[0]}]`, $('#jpanel')).find(b => b.dataset.k === f[1] && (b.dataset.v || b.dataset.q || b.dataset.id) === f[2])?.focus();
  if (J.w) { if (!keep && !aiOn) J.w.sweep(); if (J.demo !== 'mealpass' && J.sec === 'student') J.w.pass.to({o: 0, s: .2}, .4); if (!keep && !aiOn) await wait(.2); } if (mine()) await act(!keep && !aiOn, mine);
}
const ACT = {customer: m => { showPhone(true); act(true, m); }, student: m => { showPhone(true); act(true, m); }, ai: m => act(true, m), delivery: () => play(0), operations: () => replay(), impact: () => bars()};

/* ---------- delivery intelligence ---------- */
const q = p => 'ops?' + Object.entries(p).map(([k, v]) => k + '=' + v).join('&');
const opsData = () => api(q(J.par));
const shared = D => D.trips.filter(t => t.orders.length > 1), nShared = D => shared(D).reduce((a, t) => a + t.orders.length, 0);
const STEPS = [
  ['The city', D => `One evening around ${hr(D.params.hour)}. Each light is a place someone could order from. The streets are stylised; the areas are in Bengaluru.`],
  ['Rising above it', D => `${D.kitchens.filter(k => k.inside).length} kitchens, ${D.riders.length} riders, and thousands of possible doorsteps.`],
  ['A grid of hexagons', D => `The map becomes ${D.zones.length} working cells. Busy areas use small hexagons. Quiet ones join seven into one larger cell.`],
  ['Demand lights up', () => `Taller and brighter cells expect more orders in the next half hour. The forecast mixes the usual pattern with what is happening now.`],
  ['Orders arrive', D => `${D.orders.length} orders land across the city in 30 minutes.`],
  ['Compatible orders meet', D => D.params.batching ? `${nShared(D)} orders can share ${shared(D).length} trips. Restaurants must be close, food ready together, and nobody waits more than ${D.params.max_extra} extra minutes.` : 'Sharing is switched off, so every order travels alone.'],
  ['Riders take position', D => `${D.clusters.filter(c => c.status === 'short').length} clusters are short of riders. ${plural(D.moves.length, 'rider')} ${D.moves.length === 1 ? 'moves' : 'move'}, only where the work gained is worth at least twice the ride.`],
  ['Orders find riders', D => D.example ? `All orders and riders are matched together. ${D.example.chosen} takes order ${D.example.order} from ${D.example.chosen_km} km away, because the nearest rider is better used elsewhere.` : 'All orders and riders are matched together, not one at a time.'],
  ['Routes are drawn', D => { const s = shared(D).reduce((a, t) => a + t.naive_km - t.route_km, 0); return D.params.batching ? `Green routes carry more than one order. The best stop order saves ${s.toFixed(1)} km against separate trips.` : 'One route per order. Turn sharing on to see them combine.'; }],
  ['The effect', D => `Delivery cost per order goes from ${rs(D.baseline.cost)} to ${rs(D.optimised.cost)}, against a simple nearest-rider rule on the same orders.`]];
const effect = D => html`<table class="jt"><thead><tr><th></th><th>Simple rule</th><th>Engine</th></tr></thead><tbody>${[['Cost per order', 'cost', rs], ['On time', 'on_time', v => v + '%'], ['Average delivery', 'avg_min', v => v + ' min'], ['Orders per rider-hour', 'per_hour', v => v], ['Km per order', 'km_per_order', v => v]].map(([t, k, f]) => html`<tr><th scope="row">${t}</th><td>${f(D.baseline[k])}</td><td><b>${f(D.optimised[k])}</b></td></tr>`)}</tbody></table>`;
const slide = (k, t, min, max, st, f) => html`<label class="jrange"><span>${t}<b>${f(J.par[k])}</b></span><input type="range" min="${min}" max="${max}" step="${st}" value="${J.par[k]}" data-par="${k}"></label>`;
const FM = {hour: hr, riders: v => v, demand: v => Math.round(v * 100) + '%', traffic: v => v < 1 ? 'Light' : v < 1.25 ? 'Normal' : v < 1.6 ? 'Heavy' : 'Very heavy'};
function cell() { const z = J.D.zones.find(x => x.id === J.sel), top = [...J.D.zones].sort((a, b) => b.pred - a.pred).slice(0, 12); return html`<label class="jrange"><span>Inspect a cell</span><select class="jin" data-change="jcell"><option value="">${J.w ? 'Select on the map, or choose here' : 'Choose a cell'}</option>${top.map((x, i) => html`<option value="${x.id}" ${raw(x.id === J.sel ? 'selected' : '')}>Busiest ${i + 1}: ${x.id}</option>`)}${z && !top.includes(z) ? html`<option value="${z.id}" selected>${z.id}</option>` : ''}</select></label>${z ? html`<ul class="jl jcell"><li><span>Expected orders, next 30 min</span><span class="num b">${z.pred}</span></li><li><span>Orders in the last 30 min</span><span class="num b">${z.live}</span></li><li><span>Riders here</span><span class="num b">${z.riders}</span></li><li><span>Kitchens</span><span class="num b">${z.kitchens}</span></li><li><span>Cluster</span><span class="b">${z.cluster}, ${J.D.clusters.find(c => c.id === z.cluster)?.status}</span></li></ul>` : ''}`; }
function pDelivery() {
  const D = J.D, T = J.tab;
  return html`${headr()}<div class="jtabs" role="group" aria-label="Views">${[['story', 'Walk through'], ['try', 'Change it'], ['compare', 'Compare']].map(([k, t]) => html`<button data-act="jview" data-k="${k}" ${pressed(T === k)}>${t}</button>`)}</div>
  ${T === 'story' ? html`<div class="jstep"><p class="jk">Step ${J.step + 1} of ${STEPS.length}</p><h2>${STEPS[J.step][0]}</h2><p>${STEPS[J.step][1](D)}</p></div>${J.step === 9 ? effect(D) : ''}<div class="jdots" role="group" aria-label="Steps">${STEPS.map((s, i) => html`<button data-act="jstep" data-i="${i}" aria-label="Step ${i + 1}: ${s[0]}" title="${s[0]}" ${pressed(i === J.step)}></button>`)}</div><div class="jrow"><button class="jb sm ghost" data-act="jplay">${J.playing ? 'Pause' : J.step === 9 ? 'Play again' : 'Play'}</button>${J.step >= 3 ? html`<button class="jb sm ghost" data-act="jview" data-k="try">Change the conditions</button>` : ''}</div>`
  : T === 'try' ? html`<div class="jctl">${slide('demand', 'Demand', .4, 2, .1, FM.demand)}${slide('riders', 'Riders on shift', 12, 90, 2, FM.riders)}${slide('traffic', 'Traffic', .8, 2, .1, FM.traffic)}${slide('hour', 'Time', 8.5, 23.5, .5, FM.hour)}<label class="jsw"><input type="checkbox" role="switch" data-change="jshare" ${raw(J.par.batching ? 'checked' : '')}><span>Allow shared trips</span></label></div><fieldset class="jf"><legend>Show</legend>${[['heat', 'Demand'], ['orders', 'Orders'], ['riders', 'Riders'], ['clusters', 'Clusters'], ['routes', 'Routes']].map(([k, t]) => html`<button class="jc" data-act="jlay" data-k="${k}" ${pressed(J.lay[k])}>${t}</button>`)}</fieldset>${cell()}<div id="jeff">${effect(D)}</div>`
  : html`<div class="jchips" role="group" aria-label="Scenario">${[['base', 'Nearest rider'], ['solo', 'Engine, no sharing'], ['full', 'Full engine']].map(([k, t]) => html`<button class="jc" data-act="jscn" data-k="${k}" ${pressed((J.scn || 'full') === k)}>${t}</button>`)}</div>${J.cmp ? html`<table class="jt"><thead><tr><th></th><th>Nearest rider</th><th>No sharing</th><th>Full engine</th></tr></thead><tbody>${[['Cost', 'cost', rs], ['On time', 'on_time', v => v + '%'], ['Average', 'avg_min', v => v + ' min'], ['Km per order', 'km_per_order', v => v], ['Trips', 'trips', v => v]].map(([t, k, f]) => html`<tr><th scope="row">${t}</th>${[J.cmp.solo.baseline, J.cmp.solo.optimised, J.cmp.full.optimised].map(m => html`<td>${f(m[k])}</td>`)}</tr>`)}</tbody></table><p class="jm">Same orders, same riders. Most of the gain comes from timing and matching. Sharing lowers cost further and can add a little time.</p>` : html`<p class="jm">Working it out</p>`}`}
  <p class="jsimbar">Simulated orders and riders. The forecast, clusters, matching and routes are computed live.</p>`;
}
J.lay = {heat: true, orders: true, riders: true, clusters: false, routes: false};
const routes = (D, all = true) => { const c = J.w.city; return D.trips.filter(t => all || t.orders.length > 1).map((t, i) => ({pts: c.route(t.path.slice(1)), color: t.orders.length > 1 ? '#25B47E' : '#8a3a14', w: t.orders.length > 1 ? 1.5 : .7, delay: i / D.trips.length * .5})); };
function drive(D, only) { const c = J.w.city, by = new Map(); D.trips.forEach(t => by.has(t.rider) || by.set(t.rider, t)); c.riders.forEach((r, i) => { const t = by.get(r.r.id); if (!t) return; r.track = c.route(t.path, .12); r.off = i * .137; }); J.w.loops.clear(); if (reduced()) return; J.w.loops.add((dt, T) => c.riders.forEach(r => { if (!r.track) return; const k = (T * .055 + r.off) % 1 * (r.track.length - 1), i = Math.floor(k), a = r.track[i], b = r.track[Math.min(i + 1, r.track.length - 1)]; r.go = a.clone().lerp(b, k - i); })); }
function scene(i) {
  const w = J.w; if (!w) return; const c = w.city, D = J.D; w.loops.clear(); clearRiders(); c.clear(); if (i < 2) c.morph(false, 1.4); else c.morph(true, i === 2 ? 3.4 : 1.2);
  c.show([{}, {}, {heat: 'flat', clusters: 'zone'}, {heat: 'pred'}, {heat: 'live', low: true, orders: true}, {heat: 'flat', orders: true}, {status: true, clusters: true, riders: true, moved: false}, {heat: 'flat', orders: true, riders: true, moved: true}, {heat: 'flat', orders: true, riders: true, moved: true}, {heat: 'flat', orders: true, riders: true, moved: true}][i]);
  tw(w.dust.u.alpha, {value: i < 2 ? .45 : 0}, .8); const byN = new Map(D.orders.map(o => [o.n, o]));
  if (i === 5) c.paths('pair', shared(D).flatMap((t, k) => t.orders.slice(1).map((n, j) => ({pts: W3.arc(c.at(byN.get(t.orders[j]).xy), c.at(byN.get(n).xy), 1.2), color: C.green, delay: k / 40 % .6}))), {r: .05, speed: 1.1, gap: 1.4, base: .35}, 2);
  if (i === 6) { c.paths('move', D.moves.map((m, k) => ({pts: W3.arc(c.at(m.a, .5), c.at(m.b, .5), 1.8), color: C.green, delay: k * .06})), {r: .06, speed: 2, gap: 1.6, base: .4}, 1.6); const mine = ok; wait(1.3).then(() => { if (mine() && J.step === 6) { c.view.moved = true; c.placeRiders(); } }); }
  if (i === 7) c.paths('match', D.trips.map((t, k) => ({pts: W3.arc(c.at(t.path[0]), c.at(t.path[1]), .7), color: k % 4 ? '#ff5200' : '#ffb35c', delay: k / D.trips.length * .6})), {r: .032, speed: 1.4, gap: 1.2, base: .3}, 2.4);
  if (i >= 8) { c.paths('route', routes(D), {r: .032, speed: 1.3, gap: 1.8, base: .3}, 2.2); if (i === 9) drive(D); }
}
const C = {green: '#25B47E'};
async function play(from) { const mine = ok = begin(); J.playing = true; J.tab = 'story'; for (let i = from; i < STEPS.length; i++) { J.step = i; redraw(); scene(i); J.w?.fly({...shot('delivery', i), dur: i < 2 ? 2.6 : 2.2}); if (i === STEPS.length - 1) break; await wait(!J.w || reduced() ? 0 : i === 0 ? 3.4 : 4.6); if (!mine()) return; if (reduced() || !J.w) break; } J.playing = false; redraw(); }
function redraw() { const a = document.activeElement?.closest('#jpanel') && document.activeElement.dataset, y = $('#jpanel').scrollTop; put($('#jpanel'), pDelivery()); $('#jpanel').scrollTop = y; if (a?.act) $$(`[data-act=${a.act}]`, $('#jpanel')).find(b => b.dataset.k === a.k && b.dataset.i === a.i)?.focus(); wire(); }
function free() { const c = J.w?.city, l = J.lay, D = J.D; if (!c) return; J.w.loops.clear(); clearRiders(); c.clear(); c.morph(true, .8); c.show({heat: l.heat ? 'pred' : 'flat', low: l.routes || l.clusters, orders: l.orders, riders: l.riders, clusters: l.clusters, status: l.clusters && !l.heat, moved: true}); tw(J.w.dust.u.alpha, {value: 0}, .5); if (l.routes) { c.paths('route', routes(D), {r: .032, speed: 1.3, base: .3}, 1.2); if (l.riders) drive(D); } if (J.sel) c.select(D.zones.find(z => z.id === J.sel)); }
const newest = latest();
const refresh = debounce(async () => { const D = await newest(opsData()); if (!D || J.sec !== 'delivery') return; J.D = D; J.cmp = null; if (J.w) { J.w.city.load(D); free(); } put($('#jeff'), effect(D)); if (!D.zones.some(z => z.id === J.sel)) J.sel = null; }, 160);
function wire() { $$('#jpanel [data-par]').forEach(e => e.addEventListener('input', () => { J.par[e.dataset.par] = +e.value; $('b', e.parentNode).textContent = FM[e.dataset.par](+e.value); refresh(); })); }
function pick(x, y) {
  const w = J.w; if (!w) return;
  if (J.sec === 'overview') { for (const [k, , p] of W3.PILLARS) { const s = p.clone().project(w.cam); if (Math.hypot((s.x + 1) / 2 * w.W - x, (1 - s.y) / 2 * w.H - y) < (k === 'delivery' ? 190 : 90)) return go(k); } }
  if (J.sec === 'delivery') { const z = w.city.pickAt(w.pick(x, y)); if (!z) return; ok = begin(); J.playing = false; J.sel = z.id; w.city.select(z); if (J.tab !== 'try') { J.tab = 'try'; } redraw(); }
}
on('jstep', (e, d) => { ok = begin(); J.playing = false; J.step = +d.i; redraw(); scene(J.step); J.w?.fly({...shot('delivery'), dur: 1.8}); });
on('jplay', () => { if (J.playing) { ok = begin(); J.playing = false; redraw(); } else play(J.step === 9 ? 0 : J.step); });
on('jview', async (e, d) => { ok = begin(); const mine = ok; J.playing = false; J.tab = d.k; redraw(); if (d.k === 'story') { scene(J.step); J.w?.fly({...shot('delivery'), dur: 1.6}); } else { J.w?.fly({...shot('delivery', d.k === 'try' ? 4 : 8), dur: 1.6}); if (d.k === 'try') free(); else { if (!J.cmp) { const [solo, full] = await Promise.all([api(q({...J.par, batching: 0})), api(q({...J.par, batching: 1}))]); if (!mine()) return; J.cmp = {solo, full}; redraw(); } scenario(); } } });
function scenario() { const c = J.w?.city; if (!c) return; const k = J.scn || 'full', D = k === 'full' ? J.cmp.full : J.cmp.solo; J.w.loops.clear(); clearRiders(); c.load(D); c.morph(true, .8); c.show({heat: 'flat', orders: true, riders: true, moved: k !== 'base'}); c.paths('route', k === 'base' ? D.orders.map((o, i) => ({pts: c.route([o.rxy, o.xy]), color: C2.red, w: .8, delay: i / 220})) : routes(D), {r: .032, speed: 1.3, base: .3}, 1.8); if (k !== 'base') drive(D); }
const C2 = {red: '#ff5a4d'};
on('jscn', (e, d) => { J.scn = d.k; redraw(); scenario(); });
on('jlay', (e, d) => { J.lay[d.k] = !J.lay[d.k]; redraw(); free(); });
on('jshare', async e => { J.par.batching = e.checked ? 1 : 0; refresh(); });
on('jcell', e => { J.sel = e.value || null; J.w?.city.select(J.D.zones.find(z => z.id === J.sel)); redraw(); });

/* ---------- operations ---------- */
const SPAN = 45;
function timetable(D) { const byN = new Map(D.orders.map(o => [o.n, o])); return D.trips.map(t => { const os = t.orders.map(n => byN.get(n)), a = Math.max(...os.map(o => o.t)) + 7; return {...t, os, a, b: a + Math.max(4, t.km / 20 * 60 + 3 * t.orders.length)}; }); }
function pOps() { J.tt = timetable(J.D); return html`${headr()}<div class="jclock"><b id="oclk">0 min</b><input type="range" min="0" max="${SPAN}" step="0.5" value="0" id="orng" aria-label="Minutes since the start"><button class="jb sm ghost" data-act="jrun">Pause</button></div><div class="jstats" id="ostat"></div><p class="jk">Signals</p><ol class="jfeed" id="ofeed"></ol><p class="jk">Clusters</p><div class="jclu">${J.D.clusters.map(c => html`<span class="${c.status}">${c.id} ${c.status === 'short' ? 'short ' + c.gap : c.status === 'surplus' ? 'spare ' + -c.gap : 'balanced'}</span>`)}</div><button class="jlink" data-act="jopen" data-h="#/ops">Open the full Fulfilment lab ${icon('right', 16)}</button><p class="jsimbar">Replay of simulated orders. Trip start times are approximated.</p>`; }
function opsAt(t) {
  const D = J.D, tt = J.tt, act = tt.filter(x => x.a <= t && x.b > t), done = tt.filter(x => x.b <= t).reduce((a, x) => a + x.orders.length, 0), got = D.orders.filter(o => o.t <= t).length, c = J.w?.city;
  if ($('#oclk')) { $('#oclk').textContent = Math.floor(t) + ' min'; if (document.activeElement !== $('#orng')) $('#orng').value = t; put($('#ostat'), html`${[['Orders in', got], ['On the road', act.reduce((a, x) => a + x.orders.length, 0)], ['Delivered', done], ['Riders busy', act.length + ' of ' + D.riders.length]].map(([k, v]) => html`<div><b>${v}</b><small>${k}</small></div>`)}`);
    const ev = [...D.orders.filter(o => o.t <= t).slice(-4).map(o => [o.t, `Order ${o.n} from ${o.r}`, '']), ...tt.filter(x => x.a <= t).sort((a, b) => a.a - b.a).slice(-4).map(x => [x.a, `${x.rider} leaves with ${x.orders.length > 1 ? x.orders.length + ' orders' : 'order ' + x.orders[0]}`, x.orders.length > 1 ? 's' : 'g']), ...tt.filter(x => x.b <= t).sort((a, b) => a.b - b.b).slice(-3).map(x => [x.b, `${x.rider} finishes ${x.orders.length > 1 ? x.orders.length + ' deliveries' : 'order ' + x.orders[0]}`, 'd'])].sort((a, b) => b[0] - a[0]).slice(0, 6); put($('#ofeed'), ev.map(([m, x, k]) => html`<li class="${k}"><i>${Math.floor(m)} min</i>${x}</li>`)); }
  if (c) { c.view.upto = t; const gone = new Set(tt.filter(x => x.b <= t).flatMap(x => x.orders)); c.orders.forEach(o => { const v = o.o.t <= t && !gone.has(o.o.n); if (v && !o.on) o.y = 7; o.on = v; }); c.riders.forEach(r => { const x = act.find(k => k.rider === r.r.id); if (!x) { r.go = null; return; } x.track ||= c.route(x.path, .12); const k = (t - x.a) / (x.b - x.a) * (x.track.length - 1), i = Math.floor(k); r.go = x.track[i].clone().lerp(x.track[Math.min(i + 1, x.track.length - 1)], k - i); }); }
}
function replay() { const c = J.w?.city; J.t = 0; J.run = !reduced(); let shown = -1; if (!J.run) $('[data-act=jrun]').textContent = 'Play'; $('#orng').addEventListener('input', e => { J.t = +e.target.value; opsAt(J.t); }); if (c) c.paths('route', routes(J.D), {r: .02, speed: 1, gap: 2.4, base: .1}, 2.5); opsAt(reduced() ? J.t = 20 : 0);
  const step = dt => { if (!J.run || J.sec !== 'operations') return; J.t += dt * 1.25; if (J.t > SPAN) J.t = 0; const k = Math.floor(J.t * 4); if (k !== shown) { shown = k; opsAt(J.t); } }; if (J.w) J.w.loops.add(step); else { clearInterval(J.iv); J.iv = setInterval(() => step(.25), 250); } }
on('jrun', e => { J.run = !J.run; e.textContent = J.run ? 'Pause' : 'Play'; });

/* ---------- impact ---------- */
const MET = [['cost', 'Cost per order', v => rs(v), 'down'], ['on_time', 'On time', v => Math.round(v) + '%', 'up'], ['per_hour', 'Orders per rider-hour', v => v.toFixed(1), 'up'], ['km_per_order', 'Km per order', v => v.toFixed(1), 'down']];
async function pImpact() {
  const R = J.R = await api('impact'), T = J.tab, i = J.pk ?? 2, m = R.simulated[i], s = R.session; if (T === 'story') J.tab = 'sim'; const t = J.tab;
  return html`${headr()}<div class="jtabs" role="group" aria-label="Kinds of number">${[['sim', 'Simulated'], ['goal', 'Targets'], ['now', 'This session']].map(([k, x]) => html`<button data-act="jimp" data-k="${k}" ${pressed(t === k)}>${x}</button>`)}</div>
  ${t === 'sim' ? html`<div class="jchips" role="group" aria-label="Period">${R.simulated.map((x, k) => html`<button class="jc" data-act="jpeak" data-k="${k}" ${pressed(k === i)}>${x.label}</button>`)}</div><table class="jt"><thead><tr><th></th><th>Simple rule</th><th>Engine</th></tr></thead><tbody>${[...MET, ['avg_min', 'Average delivery', v => v.toFixed(1) + ' min']].map(([k, x, f]) => html`<tr><th scope="row">${x}</th><td>${f(m.metrics[k].before)}</td><td><b>${f(m.metrics[k].after)}</b></td></tr>`)}</tbody></table><p class="jnote">Averages of ${m.runs} simulated runs. The comparison is a plain nearest-rider rule, not Swiggy's dispatch, so these aren't gains Swiggy should expect.</p>`
  : t === 'goal' ? html`<table class="jt"><thead><tr><th>Measure</th><th>Assumed</th><th>Target</th></tr></thead><tbody>${R.hypotheses.slice(0, 6).map(h => html`<tr><th scope="row">${h.metric}<small>${h.feature}</small></th><td>${h.today}${h.unit}</td><td><b>${h.target}${h.unit}</b></td></tr>`)}</tbody></table><p class="jnote">Both columns are assumptions for planning tests. Neither comes from Swiggy.</p>`
  : html`<div class="jstats">${[['Searches', s.searches], ['Added to cart', s.adds], ['Orders placed', s.orders], ['Reorders', s.reorders], ['Groups', s.groups], ['AI messages', s.ai_messages]].map(([k, v]) => html`<div><b>${v}</b><small>${k}</small></div>`)}</div><p class="jm">Counted from what you did in this session of the prototype.</p>`}<div class="jrow"><button class="jb" data-act="jopen" data-h="#/">Try the app yourself</button><button class="jlink" data-act="jopen" data-h="#/impact">Full Impact dashboard ${icon('right', 16)}</button></div>`;
}
function bars() {
  const w = J.w; if (!w || !J.R) return; const {T, label} = J.kit, {Actor, AT} = W3, m = J.R.simulated[J.pk ?? 2].metrics; w.sweep(); w.stage.position.copy(AT.bars);
  MET.forEach(([k, t, f], i) => { const x = (i - 1.5) * 5 - 2.6, a = m[k].before, b = m[k].after, M = Math.max(a, b), mk = (v, dx, c, d) => { const h = Math.max(.1, v / M * 5.4), o = w.put(new Actor({x: x + dx, s: 1, o: 0}).own(new T.Mesh(new T.CylinderGeometry(.92, .92, 1, 6).translate(0, .5, 0), new T.MeshStandardMaterial({color: c, emissive: c, emissiveIntensity: .28, roughness: .35, metalness: .2})))); const g = o.children[0], s = {h: .01}; g.scale.y = .01; o.to({o: 1}, .4, d); tw(s, {h}, 1.2, {delay: d, step: () => { g.scale.y = s.h; }}); w.put(new Actor({x: x + dx, y: h + .5, z: .5, o: 0}).own(label(f(v), {h: .72, weight: 800, color: '#fff'}))).to({o: 1}, .4, d + .9); };
    mk(a, -.98, '#6b4a3a', i * .15); mk(b, .98, i % 2 ? '#25B47E' : '#FF5200', .5 + i * .15); w.put(new Actor({x, y: 7.7, z: .5, o: 0}).own(label(t, {h: .56, sub: 'simple rule, then engine'}))).to({o: 1}, .5, i * .15); });
}
on('jimp', async (e, d) => { J.tab = d.k; put($('#jpanel'), await pImpact()); $(`[data-act=jimp][data-k=${d.k}]`)?.focus(); if (d.k === 'sim') bars(); else J.w?.sweep(); });
on('jpeak', async (e, d) => { J.pk = +d.k; put($('#jpanel'), await pImpact()); $(`[data-act=jpeak][data-k="${d.k}"]`)?.focus(); bars(); });

/* ---------- demo controls ---------- */
on('jdemo', (e, d) => { J.demo = d.k; J.set = null; again(true); });
on('jsearch', (f, d) => { J.q = d.q.trim(); again(); }); on('jask', (e, d) => { J.q = d.q; again(); });
on('jpref', async (e, d) => { setState(await api('prefs', {[d.k]: d.k === 'budget' ? +d.v : d.v})); await again(); });
on('jusual', (e, d) => { J.usual = d.id; again(); }); on('jgoal', (e, d) => { J.goal = d.v; again(); }); on('jplan', (e, d) => { J.plan = d.v; again(); });
on('jgroup', async () => { const r = (await api('groups')).restaurants[0]; let g = await api('groups', {name: 'Study group', kind: 'friends', rid: r.id, host: 'You'}); const menu = (await api('group/' + g.code)).menu; await api(`group/${g.code}/item`, {id: menu[0].id, qty: 1, opts: []}).catch(() => {}); g = await api(`group/${g.code}/simulate`, {}); J.group = g.code; again(); });
const added = async (st, t) => { setState(st); toast(t); await phone('#/cart'); };
on('jadd', async (e, d) => { const s = await withReplace(replace => api('cart/add', {id: d.id, qty: 1, replace})); if (s) await added(s, 'Added to your cart'); });
on('jcombo', async (e, d) => { const c = J.data.r.combos[+d.i], s = await withReplace(replace => api('cart/combo', {items: c.items.map(x => ({id: x.id, qty: x.qty})), replace})); if (s) await added(s, 'Added to your cart'); });
on('jboth', async (e, d) => { const s = await withReplace(replace => api('cart/add', {id: d.f, qty: 1, replace})); if (!s) return; let st = s; for (const id of d.im.split(',')) st = await api('cart/im', {id, qty: 1}); setState(st); again(); });
on('jreorder', async (e, d) => { const r = await withReplace(replace => api(`order/${d.id}/reorder`, {replace})); if (r) await added(r.state, r.missing.length ? `${r.missing[0].name} is sold out. The rest is in your cart` : 'Your usual is in the cart'); });
on('jphone', (e, d) => mobile() || !J.w ? leaveTo(d.h) : phone(d.h)); on('jopen', (e, d) => leaveTo(d.h));
/** Leaves the journey by flying into the phone. */
async function leaveTo(h) { if (J.w && !reduced()) { ok = begin(); const {AT, v3} = W3, near = ['customer', 'student'].includes(J.sec); $('#jpanel').classList.add('off'); const P = near ? AT.phone : null, v = J.w.view, dir = near ? P.clone().add(v3(0, 0, 1.6)) : v3(v.px, v.py, v.pz).lerp(v3(v.tx, v.ty, v.tz), .6); J.w.pad = {x: 0, y: 0}; await J.w.fly({at: dir, to: P || v3(v.tx, v.ty, v.tz), fov: 60, dur: .8}); } showPhone(false); location.hash = h; }
on('jwho', async (e, d) => { J.who = d.v; J.node = null; J.extra = []; J.w?.sweep(); await again(true); });
async function consent() { const c = await api('connect'); if (!c.providers[J.who].connected) await api('connect/' + J.who, {scopes: []}); }
on('jperm', async (e, d) => { await consent(); await api('connect/' + J.who, {scope: d.k, on: e.checked}); toast(`${WHO[J.who]}: ${e.checked ? 'allowed' : 'switched off'}`); });
async function talk(body) { await consent(); $('#jbody').classList.add('busy'); try { const r = await api('chat/' + J.who, body); if (r.state) setState(r.state); J.sent = true; } finally { $('#jbody').classList.remove('busy'); } await again(); }
on('jchat', (f, d) => { const t = d.text.trim(); if (t) return talk({text: t}); }); on('jsay', (e, d) => talk({text: d.q})); on('jact', (e, d) => talk({action: d.a, value: d.v}));

/* ---------- guided tour ---------- */
function drawTour() { const t = $('#jtour'), i = IDS.indexOf(J.sec); t.hidden = !J.tour; root.classList.toggle('touring', J.tour); if (!J.tour) return; put(t, html`<div class="jprog" role="progressbar" aria-label="Tour progress" aria-valuemin="1" aria-valuemax="7" aria-valuenow="${i + 1}"><i style="width:${(i + 1) / 7 * 100}%"></i></div><span class="jcount">${i + 1} of 7</span><button class="jb sm ghost" data-act="jprev" ${raw(i ? '' : 'disabled')}>Previous</button><button class="jb sm" data-act="jnext">${i === 6 ? 'Finish' : 'Next'}</button><button class="jb sm ghost" data-act="jhurry">Skip animation</button><button class="jb sm ghost" data-act="jexit">Exit tour</button>`); }
const hop = n => { const i = IDS.indexOf(J.sec) + n; if (i > 6) { J.tour = false; drawTour(); return go('overview'); } if (i >= 0) go(IDS[i]); };
on('jtour', () => { J.tour = true; go('customer'); }); on('jnext', () => hop(1)); on('jprev', () => hop(-1)); on('jexit', () => { J.tour = false; drawTour(); }); on('jhurry', () => skip());
on('jflat', () => { if (localStorage.jflat) delete localStorage.jflat; else localStorage.jflat = 1; location.reload(); });
addEventListener('keydown', e => { if (!root || root.hidden || $('#dialog').open || e.target.closest('input,select,textarea,[role=switch]')) return; if (J.sec === 'intro' && ['Escape', ' ', 'Enter'].includes(e.key)) { e.preventDefault(); return endIntro(); } if (e.key === 'ArrowRight') hop(1); else if (e.key === 'ArrowLeft') hop(-1); else if (e.key === 'Escape' && J.tour) { J.tour = false; drawTour(); } });

/* ---------- opening film ---------- */
function cap(t, sub, side = '') { const c = $('#jcap'); if (!t) { c.className = ''; return; } put(c, html`<p>${[...t.split(' ')].map((x, i) => html`<span style="--i:${i}">${x}</span> `)}</p>${sub ? html`<small>${sub}</small>` : ''}`); c.className = ''; void c.offsetWidth; c.className = 'on ' + side; }
function endIntro() { localStorage.jseen = 1; begin(); go('overview'); }
on('jskip', endIntro); on('jintro', () => { J.replay = true; J.tour = false; drawTour(); if (location.hash === '#/next') arrive(''); else location.hash = '#/next'; });
async function intro() {
  const mine = ok = begin(), w = J.w, {v3, AT, T, CHAIN} = W3, {label, Actor: A} = J.kit, L = v3(0, AT.title.y + 6, 0), R = Math.random; J.sec = 'intro'; root.dataset.section = 'intro'; showPhone(false); $('#jpanel').classList.add('off'); root.classList.add('film'); $('#jskip').hidden = false; padding(); document.title = 'Swiggy Next (concept)';
  const end = () => { root.classList.remove('film'); }; const alive = () => { if (!mine()) end(); return mine(); };
  w.sweep(); w.chain(false); w.city.clear(); w.city.show({}); w.city.morph(false, 0); w.pass.set({o: 0, s: .2}); w.title(false, 0); w.letters.letters.forEach(l => l.set({o: 0})); w.logo.set({x: L.x, y: L.y, z: 0, s: 0, o: 0, ry: -2.4}); w.beam.visible = false; w.phone.scale.setScalar(1); w.coreMesh.visible = w.coreWire.visible = false; w.core.visible = false; w.dust.u.alpha.value = 0; w.dust.u.size.value = 1.25; w.dust.u.swirl.value = 2.6;
  // 1. scattered orders gather into the mark
  await w.fly({at: v3(-7, L.y + 3, 24), to: L, dur: 0}); w.dust.shape(() => { const r = 5 + R() * 12, a = R() * 6.283, b = Math.acos(2 * R() - 1); return [r * Math.sin(b) * Math.cos(a), L.y + r * Math.cos(b) * .7, r * Math.sin(b) * Math.sin(a)]; }, 0, true); tw(w.dust.u.alpha, {value: 1}, 1.2);
  w.fly({at: v3(0, L.y, w.fit(6, 5)), to: L, dur: 4}); await wait(1); if (!alive()) return; const pin = []; while (pin.length < 1400) { const x = R() * 2 - 1, y = R() * 2 - 1, a = Math.abs(x), b = Math.abs(y); if (a > .72 && b > .72 && Math.hypot(a - .72, b - .72) > .28) continue; pin.push([x * 1.5, L.y + y * 1.5, .3 + R() * .1]); }
  w.dust.shape(i => pin[i % 1400], 2.2); await wait(1.7); if (!alive()) return; w.logo.to({s: 1.5, o: 1, ry: 0}, 1.3, 0, ease.back); await wait(.7); tw(w.dust.u.alpha, {value: .35}, .8); w.dust.shape(() => { const a = R() * 6.283, r = 2.6 + R() ** 2 * 5; return [Math.cos(a) * r, L.y + Math.sin(a) * r * .5, Math.sin(a) * r * .6]; }, 1.8); await wait(1.2); if (!alive()) return;
  // 2. the name
  w.fly({at: v3(0, AT.title.y + .9, AT.title.z + w.fit(21, 8)), to: v3(0, AT.title.y - .5, AT.title.z), dur: 2.4, fov: 32}); w.logo.to({y: AT.title.y + 2.7, z: AT.title.z, s: .8, ry: Math.PI * 2}, 2.2); await wait(.7); if (!alive()) return;
  w.letters.letters.forEach((l, i) => { l.set({z: 7, y: -1.2, ry: 2.2, s: .4, o: 0}); l.to({z: 0, y: 0, ry: 0, s: 1, o: 1}, 1.15, i * .075, ease.back); }); await wait(1.9); if (!alive()) return; const tag = w.actor(new A({x: 0, y: AT.title.y - 2, z: AT.title.z + .3, s: .8, o: 0}).own(label('Reimagining customer experience and intelligent fulfilment', {h: .56, weight: 600}))); tag.to({o: 1, s: 1}, .8); await wait(1.7); const kill = () => tag.to({o: 0}, .4).then(() => w.kill(tag)); if (!alive()) return kill();
  // 3. four pillars, visited in one move
  kill(); w.logo.to({s: 0, o: 0}, .7); w.beam.visible = true; w.phone.visible = true; const homes = w.city.homes; tw(w.dust.u.alpha, {value: .5}, 1); w.dust.shape(() => { const h = homes[Math.floor(R() * homes.length)]; return [h[0], h[3] + .1, h[1]]; }, 3);
  const see = async (p, dy, d, t, s, n, side) => { cap(); w.fly({at: v3(p.x + n, p.y + dy, p.z + d), to: p, dur: 1.6, via: [v3((w.view.px + p.x) / 2, Math.max(w.view.py, p.y) + 2, Math.max(w.view.pz, p.z + d) + 3)]}); await wait(1); if (!alive()) return false; cap(t, s, side); await wait(1.65); return alive(); }; const D = w.fit(9.5, 7.5);
  if (!await see(AT.phone, .5, D, 'Frictionless Customer Experience', 'Say what you want. See what you’ll pay.', 1.5)) return; w.pass.to({x: AT.s2.x, y: AT.s2.y, z: AT.s2.z, s: 1, o: 1, ry: .35}, 1.2, .2, ease.back);
  if (!await see(AT.s2, .4, D, 'Student-Centric Commerce', 'Made for real budgets, not one campus.', -1.5)) return; w.city.morph(true, 2.6); w.city.show({heat: 'pred'});
  if (!await see(v3(0, 1, 0), 9, w.fit(18, 12) * .8, 'Intelligent Fulfilment Infrastructure', 'Demand, riders and routes, planned together.', 3)) return; w.core.visible = w.coreMesh.visible = w.coreWire.visible = true; w.core.scale.setScalar(.01); tw(w.core.scale, {x: 1, y: 1, z: 1}, 1.4, {e: ease.back});
  if (!await see(AT.core, .4, D, 'AI-Powered Commerce', 'One set of tools, any assistant.', -1)) return;
  // 4. the ecosystem, then hand over
  cap(); end(); localStorage.jseen = 1; go('overview');
}
