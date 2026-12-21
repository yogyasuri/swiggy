// Shared components and the actions they trigger.
import {$, $$, S, api, html, put, raw, rs, on, onState, setState, openDialog, closeDialog, withReplace, toast, go, render, plural, debounce} from './core.js';
import {art, icon, star} from './art.js';

export const diet = d => html`<span class="diet ${d}" role="img" aria-label="${{veg: 'Vegetarian', nonveg: 'Non-vegetarian', egg: 'Contains egg'}[d]}"></span>`;
export const etaText = e => `${e.low}–${e.high} min`;
export const nutri = n => n ? html`${n.kcal} kcal, ${n.protein} g protein <span class="tag">${n.src === 'declared' ? 'Restaurant value' : 'Estimate'}</span>` : html`Nutrition not available`;

// ---- add button / stepper, kept in sync with the cart everywhere on the page
export const adder = (i, kind = 'food') => html`<div class="add" data-add="${i.id}" data-kind="${kind}" data-name="${i.name}" data-opt="${i.options?.length ? 1 : ''}" data-off="${kind === 'food' ? (i.restaurant && !i.restaurant.open ? 'Closed' : i.in_stock ? '' : 'Sold out') : i.in_stock ? '' : 'Out of stock'}">${button(i.id, kind, i.name, i.options?.length, 0)}</div>`;
function button(id, kind, name, opt, qty, off) {
  if (off) return html`<span class="off">${off}</span>`;
  if (qty && !(opt && kind === 'food')) return html`<div class="step" role="group" aria-label="Quantity of ${name}"><button data-act="dec" data-id="${id}" data-kind="${kind}" aria-label="Remove one ${name}">−</button><span class="num" aria-live="polite">${qty}</span><button data-act="inc" data-id="${id}" data-kind="${kind}" aria-label="Add one more ${name}">+</button></div>`;
  return html`<button class="plus1" data-act="add" data-id="${id}" data-kind="${kind}" data-opt="${opt ? 1 : ''}" aria-label="Add ${name}">ADD${qty ? ` (${qty})` : ''}</button>${opt ? html`<small>Customisable</small>` : ''}`;
}
const qtyOf = (id, kind) => kind === 'im' ? S.state.cart.im_lines.find(l => l.id === id)?.qty || 0 : S.state.cart.lines.filter(l => l.item_id === id).reduce((a, l) => a + l.qty, 0);
onState(st => st && $$('[data-add]').forEach(el => {
  const d = el.dataset, q = qtyOf(d.add, d.kind), key = `${q}|${d.off}`; if (d.k === key) return;
  const focus = el.contains(document.activeElement); d.k = key; put(el, button(d.add, d.kind, d.name, d.opt, q, d.off)); if (focus) $('button:last-of-type', el)?.focus();
}));

async function addFood(id, qty, opts) {
  const st = await withReplace(replace => api('cart/add', {id, qty, opts, replace})); if (st) { setState(st); return true; }
}
on('add', async (el, d) => {
  if (d.kind === 'im') return setState(await api('cart/im', {id: d.id, qty: 1}));
  if (d.opt) return customise(d.id);
  await addFood(d.id, 1);
});
on('inc', async (el, d) => {
  if (d.kind === 'im') return setState(await api('cart/im', {id: d.id, qty: qtyOf(d.id, 'im') + 1}));
  await addFood(d.id, 1);
});
on('dec', async (el, d) => {
  if (d.kind === 'im') return setState(await api('cart/im', {id: d.id, qty: qtyOf(d.id, 'im') - 1}));
  const l = S.state.cart.lines.filter(l => l.item_id === d.id).pop(); if (l) setState(await api('cart/line', {key: l.key, qty: l.qty - 1}));
});

const itemCache = new Map();
export const remember = xs => { xs.forEach(i => itemCache.set(i.id, i)); return xs; };
async function customise(id) {
  let i = itemCache.get(id); if (!i) { const r = await api('restaurant/' + id.split('-')[0]); remember(r.items); i = itemCache.get(id); }
  await openDialog(html`<form class="sheet" data-submit="customise" data-id="${id}"><div><div class="row">${diet(i.diet)}<h2>${i.name}</h2></div><p class="muted">${i.desc}</p></div>
    ${i.options.map((g, n) => html`<fieldset style="border:0;padding:0;margin:0"><legend class="b">${g.name}${g.type === 'one' ? '' : ' (optional)'}</legend>
      ${g.choices.map((c, k) => html`<label class="choice"><input type="${g.type === 'one' ? 'radio' : 'checkbox'}" name="g${n}" value="${c.name}" data-price="${c.price}" data-change="optprice" ${raw(g.type === 'one' && !k ? 'checked' : '')}><span class="grow">${c.name}</span><span class="num">${c.price ? '+' + rs(c.price) : ''}</span></label>`)}</fieldset>`)}
    <div class="row between"><button type="button" class="btn ghost" data-act="close">Cancel</button><button class="btn" data-base="${i.price}" id="optbtn">Add for ${rs(i.price)}</button></div></form>`, `Customise ${i.name}`);
}
on('optprice', () => { const b = $('#optbtn'); b.textContent = `Add for ${rs(+b.dataset.base + $$('#dialog input:checked').reduce((a, x) => a + +x.dataset.price, 0))}`; });
let onCustom = null; export const setCustomHandler = f => { onCustom = f; };
on('customise', async f => {
  const opts = $$('input:checked', f).map(x => x.value), id = f.dataset.id; closeDialog();
  if (onCustom) return onCustom(id, opts);
  if (await addFood(id, 1, opts)) toast('Added to your cart');
});
export {customise};

on('combo', async (el, d) => {
  const items = JSON.parse(d.items), st = await withReplace(replace => api('cart/combo', {items, replace}));
  if (st) { setState(st); toast('Combination added to your cart'); }
});
on('reorder', async (el, d) => {
  const r = await withReplace(replace => api(`order/${d.id}/reorder`, {replace})); if (!r) return;
  setState(r.state);
  if (r.missing.length) {
    const m = r.missing[0];
    await openDialog(html`<div class="sheet"><h2>${m.name} is sold out</h2><p class="muted">The rest of your order is in the cart. Want one of these instead?</p>${m.alternatives.map(a => html`<div class="row between"><span>${a.name}</span><button class="btn ghost sm" data-act="alt" data-id="${a.id}">Add for ${rs(a.price)}</button></div>`)}<button class="btn" data-act="close">Continue to cart</button></div>`, 'Sold-out item');
  }
  go('#/cart');
});
on('alt', async (el, d) => { closeDialog(); if (await addFood(d.id, 1)) toast('Added to your cart'); });
on('fav', async (el, d) => { setState(await api('prefs', {toggle_fav: d.id})); const f = S.state.user.prefs.fav_restaurants.includes(d.id); $$(`[data-act=fav][data-id="${d.id}"]`).forEach(b => b.setAttribute('aria-pressed', f)); });

// ---- cards
export const dishCard = i => { remember([i]); return html`<article class="dish"><div class="pic">${art(i.art)}${adder(i)}</div><div class="stack" style="gap:5px;margin-top:9px">
  <div class="row top" style="gap:7px"><span style="margin-top:2px">${diet(i.diet)}</span><h3><a href="#/restaurant/${i.rid}?item=${i.id}">${i.name}</a></h3></div>
  <p class="price num">${rs(i.payable)} <small>delivered, ${rs(i.price)} on menu</small></p><p class="meta">${i.restaurant.name}, ${etaText(i.eta)}</p>
  ${i.reason && html`<p class="why">${icon('spark', 16)}<span>${i.reason}</span></p>`}</div></article>`; };
export const restCard = r => html`<div style="position:relative"><a class="rest ${r.open ? '' : 'closed'}" href="#/restaurant/${r.id}"><div class="pic">${art(r.art)}${r.offers[0] && r.open ? html`<span class="deal">${r.offers[0].label}</span>` : ''}</div>
  <div class="tx"><h3 class="ell">${r.name}</h3><p class="b" style="font-size:15px">${star} ${r.rating.toFixed(1)} <span class="muted cnt" style="font-weight:500">(${r.ratings})</span> · ${r.open ? etaText(r.eta) : `Opens ${r.opens_at}`}</p>
  <p class="muted small ell">${r.cuisines.join(', ')}</p><p class="muted small">${r.area}, ${r.eta.km} km · ${rs(r.cost_for_two)} for two</p>${r.pure_veg ? html`<span class="tag g" style="margin-top:5px">Pure veg</span>` : ''}</div></a>
  <button class="fav" data-act="fav" data-id="${r.id}" aria-pressed="${r.favourite ? 'true' : 'false'}" aria-label="Save ${r.name} as a favourite">${icon('heart')}</button></div>`;
export const prodCard = p => html`<article class="prod">${art(p.art)}<div><h3>${p.name}</h3><p class="muted tiny">${p.pack}</p></div><p class="price num">${rs(p.price)} ${p.mrp > p.price ? html`<s class="muted tiny">${rs(p.mrp)}</s>` : ''}</p>${adder(p, 'im')}</article>`;
export const comboCard = (c, pick, noAct) => html`<div class="combo ${pick ? 'pick' : ''}">${pick ? html`<span class="tag o" style="justify-self:start">Best match</span>` : ''}<div class="row top"><div style="width:52px;height:52px;flex:none">${art(c.items[0].art, 'rounded')}</div><div class="grow"><h3>${c.items.map(i => (i.qty > 1 ? i.qty + ' × ' : '') + i.name).join(' + ')}</h3><p class="muted small">${c.restaurant.name}, ${etaText(c.eta)}</p></div></div>
  <p class="price num">${rs(c.total)} <small>delivered${c.items.reduce((a, i) => a + i.qty, 0) > 2 && c.per_person !== c.total ? `, ${rs(c.per_person)} each` : ''}</small></p><p class="small muted">${c.reason}.${c.nutrition ? ` ${c.nutrition.kcal} kcal in total${c.estimate ? ', estimated' : ''}.` : ''}</p>
  ${noAct ? '' : html`<button class="btn sm" data-act="combo" data-items="${JSON.stringify(c.items.map(i => ({id: i.id, qty: i.qty})))}">Add for ${rs(c.total)}</button>`}</div>`;
export const head = (t, sub, more) => html`<div class="sechd"><div><h2>${t}</h2>${sub ? html`<p>${sub}</p>` : ''}</div>${more || ''}</div>`;
export const bill = q => html`${q.charges.map(c => html`<div class="bl"><span>${c.label}${c.note ? html`<br><small class="green">${c.note}</small>` : ''}</span><span class="num">${c.was ? html`<s>${rs(c.was)}</s>` : ''}${c.amount ? rs(c.amount) : 'Free'}</span></div>`)}${q.savings.map(s => html`<div class="bl sv"><span>${s.label}</span><span class="num">−${rs(s.amount)}</span></div>`)}`;

// ---- search box with suggestions
export const searchBox = (q = '', line) => html`<div class="sbox ${line ? 'outl' : ''}"><form data-submit="search" role="search">${icon('search', 24)}<input name="q" value="${q}" placeholder="Try “filling veg meal under ₹200”" aria-label="Search dishes, restaurants or groceries" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="sugg" aria-autocomplete="list"><button class="btn" aria-label="Search">Search</button></form><div id="sugg" class="sugg" role="listbox" hidden></div></div>`;
export const toSearch = q => '#/search?q=' + encodeURIComponent(q);
on('search', f => { const q = f.q.value.trim(); if (!q) return f.q.focus(); f.q.blur(); go(toSearch(q)); });
export function wireSearch(root) {
  const box = $('.sbox', root), inp = $('input', box), list = $('#sugg', box); let sel = -1, seq = 0;
  const close = () => { list.hidden = true; inp.setAttribute('aria-expanded', 'false'); inp.removeAttribute('aria-activedescendant'); sel = -1; };
  const load = async () => {
    const my = ++seq; let r; try { r = await api('suggest?q=' + encodeURIComponent(inp.value)); } catch { return; }
    if (my !== seq || document.activeElement !== inp) return;
    const text = (t, ic) => html`<div role="option" data-q="${t}"><span class="nopic">${icon(ic)}</span>${t}</div>`;
    const h = html`${r.items.map(i => html`<div role="option" data-q="${i.label}" data-rid="${i.kind === 'restaurant' ? i.id : ''}">${art(i.art)}<span class="grow"><b>${i.label}</b><br><span class="muted tiny">${i.sub}</span></span></div>`)}${r.recent.length ? html`<h4>Recent searches</h4>${r.recent.map(t => text(t, 'clock'))}` : ''}${r.ideas.length ? html`<h4>${r.items.length ? 'Narrow it down' : 'You can ask in your own words'}</h4>${r.ideas.map(t => text(t, 'spark'))}` : ''}`;
    put(list, h); const os = $$('[role=option]', list); os.forEach((o, n) => o.id = 'sg' + n); list.hidden = !os.length; inp.setAttribute('aria-expanded', String(!!os.length)); sel = -1;
  };
  const pick = o => { close(); inp.blur(); if (o.dataset.rid) go('#/restaurant/' + o.dataset.rid); else { inp.value = o.dataset.q; go(toSearch(o.dataset.q)); } };
  inp.addEventListener('focus', load); inp.addEventListener('input', debounce(load, 110)); inp.addEventListener('blur', () => setTimeout(close, 160));
  list.addEventListener('mousedown', e => { const o = e.target.closest('[role=option]'); if (o) { e.preventDefault(); pick(o); } });
  inp.addEventListener('keydown', e => {
    const os = $$('[role=option]', list); if (e.key === 'Escape') return close(); if (list.hidden || !os.length) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + os.length) % os.length; os.forEach((o, n) => o.setAttribute('aria-selected', n === sel)); inp.setAttribute('aria-activedescendant', 'sg' + sel); os[sel].scrollIntoView({block: 'nearest'}); }
    if (e.key === 'Enter' && sel >= 0) { e.preventDefault(); pick(os[sel]); }
  });
}

// ---- address picker, used from the header and checkout
on('address', async () => {
  const u = S.state.user;
  await openDialog(html`<div class="sheet"><h2>Where should we deliver?</h2><div class="stack">${u.addresses.map(a => html`<button class="opt" data-act="pickaddr" data-id="${a.id}" aria-pressed="${a.id === u.address_id ? 'true' : 'false'}"><span class="dot"></span><span><b>${a.label}</b><br><span class="muted small">${a.line}</span></span></button>`)}</div>
    <details><summary class="link">Add another address</summary><form data-submit="newaddr" class="stack" style="margin-top:12px"><label class="field">Label<input class="in" name="label" required maxlength="20" placeholder="Hostel, flat, office"></label><label class="field">Address<input class="in" name="line" required maxlength="80" placeholder="Building, street"></label><label class="field">Area<select class="in" name="area">${S.state.areas.map(a => html`<option>${a}</option>`)}</select></label><button class="btn">Save and deliver here</button></form></details></div>`, 'Delivery address');
});
on('pickaddr', async (el, d) => { setState(await api('address', {select: d.id})); closeDialog(); render(true); });
on('newaddr', async (f, d) => { setState(await api('address', d)); closeDialog(); render(true); });
