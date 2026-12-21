// Customer, student and assistant demonstrations. Each one loads real data from the app's API, draws a readable
// result in the panel, and (when 3D is available) acts out how the feature works.
import {$, S, api, html, raw, rs, plural, setState, withReplace, toast} from '../core.js';
import {ease, tw, wait} from './time.js';
import * as W from './kit.js';
const {T, Actor, C, v3} = W;
const row = (i, n, gap) => (i - (n - 1) / 2) * gap;
const sent = (n, one, many) => `${n} ${n === 1 ? one : many}`;
const pressed = b => raw(`aria-pressed="${b ? 'true' : 'false'}"`);
const src = n => n ? n.src === 'declared' ? 'restaurant value' : 'estimate' : 'not available';
const buyable = i => !i.options?.length;
const line = (i, extra) => html`<li><span><b>${i.name}</b><small>${i.restaurant?.name || ''}${extra ? html` · ${extra}` : ''}</small></span><span class="num b">${rs(i.payable)}</span>${buyable(i) ? html`<button class="jb sm" data-act="jadd" data-id="${i.id}" aria-label="Add ${i.name} to the cart">Add</button>` : html`<button class="jb sm ghost" data-act="jphone" data-h="#/restaurant/${i.rid}" aria-label="Choose options for ${i.name}">Choose</button>`}</li>`;
let pool = null; const all = async () => pool ||= (await api('budget?cap=300')).items;
const uniq = xs => [...new Map(xs.map(x => [x.id, x])).values()];

/* ================= Customer experience ================= */
const ASKS = ['Filling veg dinner with a drink under ₹250', 'High-protein lunch under ₹200', 'Something light within 30 minutes'];
export const search = {sec: 'customer', tab: 'Smart search', how: 'Your sentence becomes filters. Dishes that fail one drop out, and the rest are ranked by what you would really pay.',
  form: J => html`<form class="jform" data-submit="jsearch"><input name="q" class="jin" value="${J.q || ASKS[0]}" aria-label="What do you feel like eating?" maxlength="120"><button class="jb">Search</button></form><div class="jchips">${ASKS.slice(1).map(a => html`<button class="jc" data-act="jask" data-q="${a}">${a}</button>`)}</div>`,
  async load(J) { const q = J.q || ASKS[0], r = await api('search?q=' + encodeURIComponent(q)), a = await all(); return {q, r, a}; },
  body: ({r}) => html`<p class="jk">Understood as</p><div class="jchips">${r.chips.length ? r.chips.map(c => html`<span class="jc on">${c.label}</span>`) : html`<span class="jm">Dish or restaurant name</span>`}</div>
    <p class="jk">${sent(r.total, 'dish fits', 'dishes fit')}</p>${r.combos.length ? html`<ul class="jl">${r.combos.slice(0, 3).map((c, i) => html`<li><span><b>${c.items.map(x => x.name).join(' + ')}</b><small>${c.restaurant.name} · ${c.eta.low}–${c.eta.high} min</small></span><span class="num b">${rs(c.total)}</span><button class="jb sm" data-act="jcombo" data-i="${i}" aria-label="Add ${c.items.map(x => x.name).join(' and ')} to the cart">Add</button></li>`)}</ul>` : html`<ul class="jl">${r.dishes.slice(0, 4).map(d => line(d, `${d.eta.low}–${d.eta.high} min`))}</ul>`}${r.total ? '' : html`<p class="jm">Nothing fits all of that. Try a higher budget or fewer conditions.</p>`}<p class="jm">Prices include delivery, packing, tax and today's best offer.</p>`,
  phone: ({q}) => '#/search?q=' + encodeURIComponent(q),
  async play(J, {q, r, a}, ok) {
    const w = J.w, best = r.combos.length ? r.combos.slice(0, 3).map(c => ({...r.dishes.find(d => d.id === c.items[0].id), ...c.items[0], payable: c.total, extra: c.items[1]})) : r.dishes.slice(0, 3), ids = new Set(best.map(b => b.id)), fits = new Set(r.dishes.map(d => d.id));
    const others = uniq([...a.filter(x => !fits.has(x.id)), ...r.dishes.slice(3), ...a]).filter(x => !ids.has(x.id)).slice(0, 15 - best.length), crowd = [...others]; best.forEach((b, i) => crowd.splice(3 + i * 4, 0, b));
    const ts = crowd.map((d, i) => { const t = w.put(W.dish(d, {name: ids.has(d.id), sub: rs(d.payable) + ' delivered', at: {x: -3.6, y: 0, z: -.4, s: .1, o: 0}})); if (t.tag) t.tag.visible = false; t.to({x: row(i % 5, 5, 1.12), y: 1.15 - Math.floor(i / 5) * 1.3, s: .82, o: 1}, .8, i * .03, ease.out); return t; });
    const say = w.put(W.text(`“${q}”`, {h: .22, max: 5.2, color: '#fff'}, {y: 2.75, z: .3, o: 0})); await say.to({o: 1}, .5); await wait(.4); if (!ok()) return;
    const chips = r.chips.slice(0, 5), tags = chips.map((c, i) => w.put(W.text(c.label, {h: .2, bg: '#ff5200', color: '#fff'}, {x: 0, y: 2.7, z: .5, o: 0, s: .6}))); let X = 0; const ws = tags.map(t => t.children[0].userData.size[0] + .12), tot = ws.reduce((x, y) => x + y, 0), k = Math.min(1, 5.3 / tot);
    tags.forEach((t, i) => { t.to({x: (X + ws[i] / 2 - tot / 2) * k, y: 2.2, o: 1, s: k}, .7, i * .08, ease.back); X += ws[i]; }); await wait(.9);
    const fail = c => d => { if (ids.has(d.id)) return false; if (c.key === 'budget') return d.payable > +(c.label.match(/\d+/)?.[0] || 1e9); if (c.key === 'diet') return d.diet !== 'veg'; if (c.key === 'protein') return (d.nutrition?.protein || 0) < 20; if (c.key === 'filling') return !d.filling; if (c.key === 'lowcal') return !d.light; return !fits.has(d.id); };
    for (const [i, c] of chips.entries()) { if (!ok()) return; tags[i].to({s: k * 1.2}, .18).then(() => tags[i].to({s: k}, .3)); const f = fail(c), scan = w.put(new Actor({x: -2.9, y: -.15, z: .4, o: .9}).own(new T.Mesh(new T.PlaneGeometry(.035, 4.2), new T.MeshBasicMaterial({color: C.gold})))); scan.to({x: 2.9}, .55).then(() => scan.to({o: 0}, .2)); for (const t of ts) if (!t.out && f(t.item)) { t.out = 1; t.to({y: t.p.y - 4, o: 0, rz: t.p.x > 0 ? -1 : 1}, .7, (t.p.x + 2.9) / 5.8 * .5, ease.in); } await wait(.5); }
    if (!ok()) return; ts.filter(t => !ids.has(t.item.id)).forEach(t => t.to({s: 0, o: 0}, .4)); best.forEach((b, i) => { const t = ts.find(x => x.item.id === b.id); t.tag.visible = true; t.to({x: [0, -1.95, 1.95][i], y: i ? -.75 : .75, z: i ? 0 : .4, s: i ? 1.12 : 1.45, o: 1}, .9, i * .08, ease.back); if (b.extra) { const e = w.put(W.dish(b.extra, {name: false, at: {x: [.72, -1.45, 2.42][i], y: i ? -.3 : 1.35, z: .7, s: 0}})); e.to({s: i ? .62 : .75}, .5, .8 + i * .1, ease.back); } }); await wait(1);
  }};

export const personal = {sec: 'customer', tab: 'Personalised discovery', how: 'Change a preference and the home page reorganises around it. Each pick says why it is there.',
  form: () => { const p = S.state.user.prefs; return html`<fieldset class="jf"><legend>Eats</legend>${[['veg', 'Vegetarian'], ['egg', 'Egg too'], ['any', 'Everything']].map(([v, t]) => html`<button class="jc" data-act="jpref" data-k="diet" data-v="${v}" ${pressed(p.diet === v)}>${t}</button>`)}</fieldset><fieldset class="jf"><legend>Goal</legend>${[['none', 'None'], ['protein', 'High protein'], ['lowcal', 'Lower calorie'], ['balanced', 'Balanced']].map(([v, t]) => html`<button class="jc" data-act="jpref" data-k="goal" data-v="${v}" ${pressed(p.goal === v)}>${t}</button>`)}</fieldset><fieldset class="jf"><legend>Usual budget</legend>${[100, 200, 300].map(v => html`<button class="jc" data-act="jpref" data-k="budget" data-v="${v}" ${pressed(p.budget === v)}>${rs(v)}</button>`)}</fieldset>`; },
  load: async () => ({h: await api('home')}), phone: () => '#/',
  body: ({h}) => html`<p class="jk">Picked for you now</p><ul class="jl">${h.picks.slice(0, 4).map(d => line(d, d.reason))}</ul><p class="jm">This changes the demo profile's saved tastes, so the app in the phone changes too.</p>`,
  keep: true,
  async play(J, {h}, ok, fresh) {
    const w = J.w, xs = h.picks.slice(0, 6), at = i => ({x: row(i % 3, 3, 1.85), y: 1.35 - Math.floor(i / 3) * 2.5, z: 0, s: 1.2, o: 1, ry: 0}); if (fresh || !J.set) J.set = new Map();
    const now = new Set(xs.map(x => x.id)); for (const [id, t] of J.set) if (!now.has(id)) { J.set.delete(id); t.to({z: -3, s: .2, o: 0, ry: 2}, .7, 0, ease.in).then(() => w.kill(t)); }
    xs.forEach((d, i) => { let t = J.set.get(d.id); const isNew = !t; if (isNew) { t = w.put(W.dish(d, {sub: rs(d.payable) + ' delivered', at: {x: -3.8, y: 0, z: -1, s: .1, o: 0, ry: -2}})); J.set.set(d.id, t); } if (!isNew) tw(t.p, {z: 1.2}, .35, {e: ease.out}).then(() => ok() && t.to({z: 0}, .4)); t.to(isNew ? at(i) : {x: at(i).x, y: at(i).y}, .95, (isNew ? .25 : 0) + i * .06, isNew ? ease.back : ease.io); });
    await wait(1.4);
  }};

export const reorder = {sec: 'customer', tab: 'One-tap reorder', how: 'A past order is rebuilt as a new cart. Stock, prices and offers are checked again today.',
  async load(J) { const [h, o] = await Promise.all([api('home'), api('orders')]), us = h.usuals.slice(0, 4), u = us.find(x => x.order === J.usual) || us[0]; return {us, u, o: o.orders.find(x => x.id === u?.order)}; },
  form: (J, d) => d?.us?.length ? html`<div class="jchips" role="group" aria-label="Past orders">${d.us.map(u => html`<button class="jc" data-act="jusual" data-id="${u.order}" ${pressed(u === d.u)}>${u.items[0]}</button>`)}</div>` : '',
  body: ({u, o}) => u ? html`<p class="jk">${u.restaurant}</p><ul class="jl">${o.lines.map(l => html`<li><span><b>${l.qty} × ${l.name}</b></span><span class="num">${rs(l.total)}</span></li>`)}</ul><div class="jpair"><div><small>Paid last time</small><b>${rs(o.total)}</b></div><div><small>Today, delivered</small><b class="${u.total < o.total ? 'jgreen' : ''}">${rs(u.total)}</b></div></div><p class="jm">${u.reason}.</p><button class="jb wide" data-act="jreorder" data-id="${u.order}">Put it in my cart</button>` : html`<p class="jm">There are no past orders in this session.</p>`,
  phone: () => '#/',
  async play(J, {u, o}, ok) {
    if (!o) return; const w = J.w, n = o.lines.length, paper = new T.MeshStandardMaterial({color: '#fff3ea', roughness: .8}), rec = w.put(new Actor({x: -3.5, y: .3, z: 0, s: .3, o: 0, ry: 1}).own(W.slab(2.3, 3.2, .1, .03, paper, .006)));
    const add = (t, y, h, c = '#2a1710', x = 0) => { const l = W.label(t, {h, color: c, weight: 700, max: 2.05}); l.position.set(x, y, .04); rec.own(l); }; add(o.restaurant, 1.15, .22); add(new Date(o.placed_at * 1000).toLocaleDateString('en-IN', {day: 'numeric', month: 'long'}), .85, .15, '#8a6a5a'); o.lines.forEach((l, i) => add(`${l.qty} × ${l.name}`, .35 - i * .34, .17)); add(rs(o.total), -1.15, .28);
    await rec.to({x: 0, s: 1, o: 1, ry: 0}, 1, 0, ease.back); await wait(.45); if (!ok()) return;
    const bk = w.put(new Actor({y: -1.75, z: .6, s: 0}).own(W.basket(1.15))); bk.to({s: 1}, .7, .2, ease.back); const ts = o.lines.map((l, i) => w.put(W.dish({...l}, {name: false, at: {x: 0, y: .35 - i * .34, z: .2, s: 0}})));
    ts.forEach((t, i) => t.to({x: row(i, n, 1.8), y: 1.3, z: 1, s: 1.1}, .9, i * .12, ease.back)); rec.to({z: -2.2, y: 1.2, o: .22, s: .9}, 1); await wait(1.2); if (!ok()) return;
    const ck = ts.map((t, i) => w.put(W.text('In stock today', {h: .19, color: C.green}, {x: row(i, n, 1.8), y: .5, z: 1.1, o: 0}))); ck.forEach((c, i) => c.to({o: 1}, .4, i * .15)); await wait(.9); if (!ok()) return; ck.forEach(c => c.to({o: 0}, .3));
    await Promise.all(ts.map(async (t, i) => { await t.to({y: 1.7}, .3, i * .18, ease.out); await t.to({x: row(i, n, .8), y: -1.35, z: .55 + i * .1, s: .85}, .55, 0, ease.in); bk.to({s: 1.07}, .1).then(() => bk.to({s: 1}, .25)); })); if (!ok()) return;
    w.put(W.text(rs(u.total) + ' today', {h: .34, color: '#fff', sub: 'delivery and taxes included'}, {y: .35, z: 1, o: 0, s: .7})).to({o: 1, s: 1}, .6, 0, ease.back); rec.to({o: 0}, .5); await wait(.6);
  }};

export const both = {sec: 'customer', tab: 'Food + Instamart', how: 'One cart view, two deliveries. Restaurant food and groceries travel separately, and each charge is shown.',
  async load() { const h = await api('home'), f = h.picks.filter(buyable)[0] || h.picks[0], c = S.state.cart; return {f, im: h.im.slice(0, 2), cart: c.lines.length && c.im_lines.length ? c : null}; },
  body: ({f, im, cart}) => cart ? html`<p class="jk">Your cart, ${cart.shipments} deliveries</p><ul class="jl">${cart.charges.map(c => html`<li><span>${c.label}</span><span class="num">${rs(c.amount)}</span></li>`)}${cart.savings.map(c => html`<li><span class="jgreen">${c.label}</span><span class="num jgreen">−${rs(Math.abs(c.amount))}</span></li>`)}<li class="tot"><span><b>To pay</b></span><span class="num b">${rs(cart.total)}</span></li></ul><p class="jm">Food in ${cart.eta.low}–${cart.eta.high} min. Instamart in ${cart.im_eta.low}–${cart.im_eta.high} min.</p><button class="jb wide" data-act="jphone" data-h="#/cart">Show the cart in the phone</button>`
    : html`<ul class="jl"><li><span><b>${f.name}</b><small>From ${f.restaurant.name}, by restaurant delivery</small></span><span class="num">${rs(f.price)}</span></li>${im.map(p => html`<li><span><b>${p.name}</b><small>From Instamart, separate rider</small></span><span class="num">${rs(p.price)}</span></li>`)}</ul><button class="jb wide" data-act="jboth" data-f="${f.id}" data-im="${im.map(x => x.id).join()}">Build this cart</button><p class="jm">Swiggy's documented tools keep these as two carts, so the prototype doesn't pretend they arrive together.</p>`,
  phone: ({cart}) => cart ? '#/cart' : '#/instamart',
  async play(J, {f, im, cart}, ok) {
    const w = J.w, food = cart ? cart.lines.slice(0, 2) : [f], gro = cart ? cart.im_lines.slice(0, 2) : im, bk = w.put(new Actor({y: -.35, s: 0}).own(W.basket(1.2))); bk.to({s: 1}, .7, 0, ease.back);
    const tag = (t, x, c) => w.put(W.text(t, {h: .22, bg: '#1b0d07', border: c}, {x, y: 2.65, o: 0})).to({o: 1}, .5); tag('Restaurant food', -1.5, C.brand); tag('Instamart', 1.5, C.green);
    const mk = (l, x) => l.map((d, i) => { const t = w.put(W.dish(d, {name: true, at: {x: x * 2.2, y: 3.4, z: 0, s: .2, o: 0}})); t.to({x: x + row(i, l.length, 1.35) * .95, y: 1.5, s: 1, o: 1}, .8, i * .12, ease.back); return t; }); const a = mk(food, -1.5), b = mk(gro, 1.5); await wait(1.5); if (!ok()) return;
    [...a, ...b].forEach((t, i) => { t.tag.visible = false; t.to({x: row(i, a.length + b.length, .62), y: .15, z: .3, s: .72}, .7, i * .1, ease.in); }); await wait(1.3); if (!ok()) return;
    const lanes = W.flow([{pts: W.arc(v3(-.5, -.5, .4), v3(-2.2, -2.5, 1), .5), color: C.brand}, {pts: W.arc(v3(.5, -.5, .4), v3(2.2, -2.5, 1), .5), color: C.green}], {r: .04, speed: 1.2}); w.stage.add(lanes); lanes.show(1);
    a.forEach((t, i) => t.to({x: -2 + i * .5, y: -1.75, z: 1, s: .62}, 1, .3)); b.forEach((t, i) => t.to({x: 1.7 + i * .5, y: -1.75, z: 1, s: .62}, 1, .45)); w.put(W.text('Delivery 1', {h: .2, sub: 'restaurant rider'}, {x: -1.9, y: -2.65, z: 1, o: 0})).to({o: 1}, .5, .9); w.put(W.text('Delivery 2', {h: .2, sub: 'Instamart rider'}, {x: 1.9, y: -2.65, z: 1, o: 0})).to({o: 1}, .5, 1); await wait(1.4);
  }};

/* ================= Student commerce ================= */
const GOALS = {protein: ['High protein', i => i.nutrition.protein, 'g protein', 40], lowcal: ['Lower calorie', i => i.nutrition.kcal, 'kcal', 800]};
export const nutrition = {sec: 'student', tab: 'Nutrition', how: 'Nutrition rises out of each dish as layers. Every value says where it came from, and unknown values are left out.',
  form: J => html`<div class="jchips" role="group" aria-label="Goal">${Object.entries(GOALS).map(([k, g]) => html`<button class="jc" data-act="jgoal" data-v="${k}" ${pressed((J.goal || 'protein') === k)}>${g[0]}</button>`)}</div>`,
  async load(J) { const g = J.goal || 'protein', r = await api('nutrition?goal=' + g); return {g, xs: r.items.filter(i => i.nutrition).slice(0, 4), unknown: r.unknown}; }, phone: () => '#/nutrition',
  body: ({g, xs, unknown}) => html`<table class="jt"><thead><tr><th>Dish</th><th>${g === 'protein' ? 'Protein' : 'Calories'}</th><th>Delivered</th></tr></thead><tbody>${xs.map(i => html`<tr><th scope="row">${i.name}<small>${src(i.nutrition)}</small></th><td>${GOALS[g][1](i)}${g === 'protein' ? ' g' : ''}</td><td>${rs(i.payable)}</td></tr>`)}</tbody></table><p class="jm">${sent(unknown, 'dish has', 'dishes have')} no nutrition data and ${unknown === 1 ? 'is' : 'are'} not ranked. Layers are protein, carbs and fat in grams.</p>`,
  async play(J, {g, xs}, ok) {
    const w = J.w, [, val, unit] = GOALS[g], P = [['protein', C.green], ['carbs', C.gold], ['fat', C.brand]]; xs.forEach((d, i) => {
      const x = row(i, xs.length, 1.38), t = w.put(W.dish(d, {name: false, at: {x, y: 3, z: -.5, s: .2, o: 0}})); t.to({y: -1.75, z: 0, s: 1.05, o: 1}, .8, i * .1, ease.back); let y = -1.05;
      const name = w.put(W.text(d.name, {h: .17, max: 1.3, sub: src(d.nutrition), subColor: d.nutrition.src === 'declared' ? C.green : C.gold}, {x, y: -2.6, z: .1, o: 0})); name.to({o: 1}, .5, .7 + i * .1);
      P.forEach(([k, c], j) => { const h = d.nutrition[k] * .0175, a = new Actor({x, y: y + h / 2, z: 0, s: 1, o: .92}).own(new T.Mesh(new T.CylinderGeometry(.42, .42, h, 40), new T.MeshStandardMaterial({color: c, emissive: c, emissiveIntensity: .25, roughness: .35}))); w.put(a); const y0 = a.p.y; a.set({y: -1.4, s: .01}); a.to({y: y0, s: 1}, .8, .8 + i * .12 + j * .16, ease.back); if (h > .2) { const l = w.put(W.text(d.nutrition[k] + ' g', {h: .16, color: '#1a0c06', weight: 800}, {x, y: y0, z: .46, o: 0})); l.to({o: 1}, .3, 1.5 + i * .12 + j * .16); } y += h + .05; });
      w.put(W.text(`${val(d)}`, {h: .34, sub: unit}, {x, y: y + .5, o: 0})).to({o: 1}, .4, 1.7 + i * .12);
    }); await wait(2.4);
  }};

export const mealpass = {sec: 'student', tab: 'Meal Pass', how: 'The pass is weighed against your own order history, so you see when it pays off and when it doesn’t.',
  form: (J, d) => d ? html`<div class="jchips" role="group" aria-label="Plan">${d.p.plans.map(p => html`<button class="jc" data-act="jplan" data-v="${p.id}" ${pressed(p === d.pl)}>${p.name}</button>`)}</div>` : '',
  async load(J) { const p = await api('pass'); return {p, pl: p.plans.find(x => x.id === J.plan) || p.plans[1]}; }, phone: () => '#/pass',
  body: ({p, pl}) => html`<div class="jpair"><div><small>${pl.meals} meals, ${pl.days} days</small><b>${rs(pl.price)}</b></div><div><small>Per meal</small><b>${rs(pl.per_meal)}</b></div></div><ul class="jl"><li><span>You usually pay per meal</span><span class="num">${rs(pl.typical)}</span></li><li><span>Pays off after</span><span class="num">${Math.ceil(pl.break_even)} meals</span></li><li><span>Meals you'd likely use</span><span class="num">${pl.likely_meals}</span></li></ul><p class="jnote ${pl.likely_net >= 0 ? 'good' : 'bad'}">${pl.likely_net >= 0 ? `At your current habit you'd save about ${rs(pl.likely_net)}.` : `At your current habit you'd lose about ${rs(-pl.likely_net)}. We'd say skip this one.`}</p><p class="jm">Based on ${p.habit.eligible} past orders in the demo history.</p>`,
  async play(J, {pl}, ok) {
    const w = J.w, s = AT2(w); w.pass.set({o: 0, s: .2, ry: -2.6}); w.passOn = true; w.pass.to({x: s.x, y: s.y + 1.35, z: s.z + .8, s: 1, o: 1, ry: -.18}, 1.3, 0, ease.back); await wait(.9); if (!ok()) return;
    const t = w.put(W.text(pl.name, {h: .34, sub: `${pl.meals} meals for ${rs(pl.price)}`}, {y: -.35, z: .8, o: 0})); t.to({o: 1}, .5); const n = pl.meals, cols = n > 10 ? 10 : 5, be = Math.ceil(pl.break_even), g = new T.SphereGeometry(.17, 20, 14);
    for (let i = 0; i < n; i++) { const use = i < pl.likely_meals, a = w.put(new Actor({x: 0, y: 1.3, z: 1, s: 0}).own(new T.Mesh(g.clone(), new T.MeshStandardMaterial({color: use ? i >= be ? C.green : C.brand : '#49352b', emissive: use ? i >= be ? C.green : C.brand : '#000', emissiveIntensity: .5, roughness: .4})))); a.to({x: row(i % cols, cols, .5), y: -1.25 - Math.floor(i / cols) * .47, z: .6, s: 1}, .7, .1 + i * .035, ease.back); }
    await wait(1.2); if (!ok()) return; w.put(W.text(`Orange: earning it back. Green: saving. Grey: likely unused.`, {h: .15, color: C.dim, weight: 500}, {y: -1.25 - Math.ceil(n / cols) * .47 - .05, z: .6, o: 0})).to({o: 1}, .5);
  }};
const AT2 = w => w.stage.position;

export const groups = {sec: 'student', tab: 'Group ordering', how: 'Everyone fills a basket of their own. They merge into one order, and the bill is split by what each person chose.',
  async load(J) { if (J.group) try { return {g: await api('group/' + J.group)}; } catch { J.group = null; } return {g: null}; }, phone: ({g}) => g ? '#/g/' + g.code : '#/groups',
  form: (J, d) => d?.g ? '' : html`<button class="jb wide" data-act="jgroup">Start a demo group</button>`,
  body: ({g}) => g ? html`<p class="jk">${g.restaurant.name}, ${plural(g.members.length, 'person', 'people')}</p><ul class="jl">${g.members.map(m => html`<li><span><b>${m.name}</b> ${m.simulated ? html`<em class="jsim">Simulated</em>` : ''}<small>${m.items.map(i => `${i.qty} × ${i.name}`).join(', ') || 'Choosing'}</small></span><span class="num b">${rs(m.share)}</span></li>`)}<li class="tot"><span><b>Group total</b></span><span class="num b">${rs(g.total)}</span></li></ul><p class="jm">Shares include fees and discounts, and add up to the exact total.</p><button class="jb wide ghost" data-act="jgroup">Start another</button>` : html`<p class="jm">This creates a real group in the prototype with four simulated friends. The phone shows the group page you'd share.</p>`,
  async play(J, {g}, ok) {
    const w = J.w, ms = g ? g.members.filter(m => m.share) : ['You', 'Meera', 'Kabir', 'Joel', 'Asha'].map(name => ({name, share: 0, items: []})), n = ms.length;
    const bs = ms.map((m, i) => { const a = i / n * 6.283 + 1.57, b = w.put(new Actor({x: Math.cos(a) * 4, y: Math.sin(a) * 4, z: -1, s: 0, o: 1}).own(W.basket(.5, i ? '#c4460f' : C.brand))); b.a = a; b.to({x: Math.cos(a) * 1.95, y: Math.sin(a) * 1.85 - .1, z: 0, s: 1}, .9, i * .1, ease.back); const l = W.label(m.name, {h: .19, sub: m.items[0]?.name, max: 1.5}); l.position.y = -.68; b.own(l); if (m.items.length) { const menu = g.menu.find(x => x.id === m.items[0].item_id); const d = W.dish(menu, {name: false}); d.set({s: .62, y: .38, z: .1}); b.add(d); b.food = d; } return b; });
    await wait(1.7); if (!ok() || !g) return; const big = w.put(new Actor({y: -.2, z: .5, s: 0}).own(W.basket(1.25))); big.to({s: 1}, .7, 0, ease.back); await wait(.5); if (!ok()) return;
    const f = W.flow(bs.map(b => ({pts: W.arc(v3(b.p.x, b.p.y, .1), v3(0, .2, .6), .5), color: C.gold})), {r: .025, speed: 1.6, gap: .8}); w.stage.add(f); f.show(.7);
    bs.forEach((b, i) => { if (!b.food) return; b.remove(b.food); const d = w.put(b.food); d.set({x: b.p.x, y: b.p.y + .4, z: .2}); d.to({x: row(i, n, .42), y: .25, z: .8, s: .6}, .9, .3 + i * .12); }); await wait(1.7); if (!ok()) return; f.fade(0);
    bs.forEach((b, i) => { b.to({o: 0, s: .5}, .4); w.put(W.text(ms[i].name, {h: .24, color: '#fff', sub: rs(ms[i].share), subColor: '#fff', bg: '#0F7F55'}, {x: 0, y: 0, z: 1.2, o: 0, s: .4})).to({x: b.p.x * 1.02, y: b.p.y * 1.12, z: .5, o: 1, s: 1}, .8, i * .08, ease.back); }); w.put(W.text(rs(g.total), {h: .44, color: '#fff', weight: 800}, {y: -.55, z: 1.75, o: 0})).to({o: 1}, .5, .4); await wait(1);
  }};

/* ================= AI ecosystem ================= */
export const WHO = {native: 'Swiggy AI', chatgpt: 'ChatGPT', claude: 'Claude'};
const PERMS = [['cart', 'Use my cart'], ['orders', 'See order status'], ['account', 'Use my taste profile']];
export const AIASK = ['I have ₹300. Find a filling vegetarian dinner with a drink.', 'Suggest a high-protein dinner', 'Where is my order?'];
const NODES = [['Customer', -3.6, 1.55], ['Assistant', -1.35, 2.3], ['Permission', 1.0, 2.3], ['Swiggy tools', 3.2, 1.55], ['Menus and stock', 3.5, -.5], ['Cart', 1.6, -1.9], ['You confirm', -.9, -2.1], ['Order', -3.3, -1.3]];
const last = d => d.msgs.filter(m => m.role === 'assistant').at(-1);
export const assistant = {sec: 'ai', how: 'A request travels to the assistant, through your permissions, to the same tools the app uses. Only you can place the order.',
  tabs: true, tab: 'AI commerce',
  async load(J) { const c = await api('connect'), w = J.who; const on = c.providers[w].connected; return {c, w, on, perms: c.providers[w].perms, msgs: on ? (await api('chat/' + w)).messages : []}; }, phone: () => null,
  form: (J, d) => html`<div class="jseg" role="group" aria-label="Assistant">${Object.entries(WHO).map(([k, t]) => html`<button data-act="jwho" data-v="${k}" ${pressed(J.who === k)}>${t}</button>`)}</div><p class="jsimbar">${J.who === 'native' ? 'Rule-based assistant running in this prototype' : `Simulated ${WHO[J.who]} conversation. The tool calls are real, on demo data`}</p>`,
  body: (d, J) => { const m = last(d), u = d.msgs.filter(x => x.role === 'user').at(-1); return html`${d.w !== 'native' ? html`<fieldset class="jf"><legend>What ${WHO[d.w]} may do</legend>${PERMS.map(([k, t]) => html`<label class="jsw"><input type="checkbox" role="switch" data-change="jperm" data-k="${k}" ${raw(d.perms[k] ? 'checked' : '')}><span>${t}</span></label>`)}</fieldset>` : ''}
    ${u ? html`<div class="jchat"><p class="u">${u.text}</p>${m ? html`<p class="a">${m.text}</p>${m.cards.filter(c => c.kind === 'cart').map(c => html`<ul class="jl">${c.lines.map(l => html`<li><span>${l.qty} × ${l.name}</span><span class="num">${rs(l.total)}</span></li>`)}<li class="tot"><span><b>To pay</b></span><span class="num b">${rs(c.total)}</span></li></ul>`)}<div class="jchips">${m.actions.map(a => a.id === 'link' ? html`<button class="jb sm ${a.primary ? '' : 'ghost'}" data-act="jopen" data-h="${a.href}">${a.label}</button>` : html`<button class="jb sm ${a.primary ? '' : 'ghost'}" data-act="jact" data-a="${a.id}" data-v="${a.scope || a.value || ''}">${a.label}</button>`)}</div>${m.trace.length ? html`<details class="jtrace"><summary>${sent(m.trace.length, 'tool call', 'tool calls')}</summary><ol>${m.trace.map(t => html`<li><code>${t.tool}</code> ${t.ok ? '' : html`<span class="jred">${t.error}</span>`}</li>`)}</ol></details>` : ''}` : ''}</div>` : ''}
    <form class="jform" data-submit="jchat"><input name="text" class="jin" maxlength="300" autocomplete="off" aria-label="Message" placeholder="Ask for food in your own words"><button class="jb">Send</button></form>${u ? '' : html`<div class="jchips">${AIASK.map(a => html`<button class="jc" data-act="jsay" data-q="${a}">${a}</button>`)}</div>`}`; },
  /** Builds the loop of stations once, then sends light round it for each real tool call. */
  nodes(J) {
    const w = J.w; const at = i => v3(NODES[i][1], NODES[i][2], .2); J.node = NODES.map(([t], i) => { const p = at(i), a = w.put(new Actor({x: 0, y: 0, z: -1, s: 0}).own(new T.Mesh(new T.TorusGeometry(.4, .045, 10, 48), new T.MeshStandardMaterial({color: C.brand, emissive: C.brand, emissiveIntensity: .5})), new T.Mesh(new T.CircleGeometry(.36, 40), new T.MeshBasicMaterial({color: '#1d0d06', opacity: .92})))); const l = W.label(i === 1 ? WHO[J.who] : t, {h: .25}); l.position.y = -.68; a.own(l); const g = glyph(i); g.position.z = .06; a.own(g); a.to({x: p.x, y: p.y, z: p.z, s: 1}, .9, i * .07, ease.back); return a; });
    const link = (a, b) => { const p = at(a), q = at(b), d = q.clone().sub(p).normalize().multiplyScalar(.5); return {pts: W.arc(p.clone().add(d), q.clone().sub(d), .12), color: '#8a3a14'}; }; const f = W.flow(NODES.slice(1).map((_, i) => link(i, i + 1)), {r: .018, speed: .5, gap: 2, base: .5}); w.stage.add(f); f.show(1.2, .5); J.linkPts = (a, b) => link(a, b).pts;
  },
  async hop(J, a, b, color = C.gold, dur = .42) { const w = J.w, pts = J.linkPts(a, b), p = w.put(new Actor({...xyz(pts[0]), s: 1}).own(new T.Mesh(new T.SphereGeometry(.13, 16, 12), new T.MeshBasicMaterial({color})))); const s = {k: 0}; await tw(s, {k: 1}, dur, {e: ease.io, step: () => { const i = Math.min(pts.length - 1, Math.round(s.k * (pts.length - 1))); Object.assign(p.p, xyz(pts[i])); }}); p.to({o: 0, s: 2.4}, .3).then(() => !p.gone && w.kill(p)); const n = J.node[b]; n.to({s: 1.18}, .12).then(() => n.to({s: 1}, .3)); },
  async play(J, d, ok, fresh) {
    if (fresh || !J.node) this.nodes(J); if (!J.sent) return; J.sent = false; const w = J.w, m = last(d); if (!m) return; const busy = v => tw(w.coreU.busy, {value: v}, .6); busy(1); J.extra?.forEach(a => a.to({o: 0, s: .2}, .3).then(() => !a.gone && w.kill(a))); J.extra = [];
    const say = (t, i, c = C.cream) => { const a = w.put(W.text(t, {h: .19, color: c, bg: '#1b0d07', border: '#7a3517'}, {x: NODES[i][1], y: NODES[i][2] + .72, z: .5, o: 0, s: .7})); a.to({o: 1, s: 1}, .35, 0, ease.back); return a; };
    await wait(.3); await this.hop(J, 0, 1); if (!ok()) return;
    for (const t of m.trace.slice(0, 6)) { const l = say(t.tool, 3, t.ok ? C.cream : C.red); await this.hop(J, 1, 2, C.gold, .26); if (!ok()) return; if (!t.ok) { const s = say('Not allowed', 2, C.red); await wait(1.1); s.to({o: 0}, .3); l.to({o: 0}, .3); break; } await this.hop(J, 2, 3, C.green, .24); if (!ok()) return; await this.hop(J, 3, 4, C.green, .24); if (!ok()) return; l.to({o: 0, y: l.p.y + .3}, .3).then(() => !l.gone && w.kill(l)); }
    busy(0); const card = m.cards.find(c => c.kind === 'combo'), cart = m.cards.find(c => c.kind === 'cart'), its = card ? card.items : cart ? S.state.cart.lines : [];
    its.slice(0, 3).forEach((it, i, xs) => { const a = w.put(W.dish(it, {sub: rs(it.price ?? it.total), at: {x: NODES[4][1], y: NODES[4][2], z: .5, s: 0}})); J.extra.push(a); a.to({x: row(i, xs.length, 1.55), y: .15, z: 1.7, s: 1}, .8, i * .12, ease.back); });
    if (cart) { await wait(.9); if (!ok()) return; J.extra.forEach((a, i) => { a.tag.visible = false; a.to({x: NODES[5][1] + i * .3 - .2, y: NODES[5][2] + .25, z: .7, s: .5}, .7, i * .1); }); await this.hop(J, 4, 5, C.green); if (!ok()) return; await this.hop(J, 5, 6); if (!ok()) return; const s = say('Waiting for you', 6, C.gold); J.extra.push(s); }
  }};
const xyz = p => ({x: p.x, y: p.y, z: p.z});
/** Small solid symbols, one per station. */
function glyph(i) {
  const g = new T.Group(), M = new T.MeshStandardMaterial({color: C.cream, emissive: '#ffd9c2', emissiveIntensity: .25, roughness: .4}), add = (geo, x = 0, y = 0, z = 0) => { const m = new T.Mesh(geo, M); m.position.set(x, y, z); g.add(m); };
  if (i === 0 || i === 6) { add(new T.SphereGeometry(.09, 16, 12), 0, .1); add(new T.CapsuleGeometry(.1, .1, 6, 12), 0, -.1); }
  else if (i === 1) add(new T.IcosahedronGeometry(.18, 1)); else if (i === 2) { add(new T.BoxGeometry(.24, .18, .1), 0, -.05); add(new T.TorusGeometry(.085, .022, 8, 24, Math.PI), 0, .05); }
  else if (i === 3) for (const [x, y] of [[-.09, .09], [.09, .09], [-.09, -.09], [.09, -.09]]) add(new T.CylinderGeometry(.075, .075, .08, 6).rotateX(Math.PI / 2), x, y);
  else if (i === 4) for (const y of [.1, 0, -.1]) add(new T.BoxGeometry(.26, .045, .05), 0, y); else if (i === 5) { const b = W.basket(.2); b.position.y = .06; g.add(b); } else { add(new T.BoxGeometry(.2, .16, .1), 0, -.07); add(new T.ConeGeometry(.19, .15, 4).rotateY(Math.PI / 4), 0, .085); }
  return g;
}
export const list = {search, personal, reorder, both, nutrition, mealpass, groups, assistant};
