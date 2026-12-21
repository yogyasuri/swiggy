import {$, $$, S, api, html, page, on, put, rs, query, raw, setState, debounce} from '../core.js';
import {art, icon, star} from '../art.js';
import {diet, adder, remember, etaText} from '../ui.js';
let R = null, f = {};
const line = i => html`<div class="menuitem ${i.in_stock ? '' : 'out'}" id="${i.id}"><div class="grow stack" style="gap:5px;align-content:start"><div class="row" style="gap:8px">${diet(i.diet)}${i.popular ? html`<span class="tag o">Popular</span>` : ''}${i.ordered ? html`<span class="tag g">Ordered ${i.ordered} time${i.ordered > 1 ? 's' : ''}</span>` : ''}</div><h3>${i.name}</h3><p class="price num">${rs(i.price)} ${i.beverage || i.side ? '' : html`<small>${rs(i.payable)} delivered on its own</small>`}</p><p class="muted small">${i.desc}${i.serves > 1 ? `. Serves ${i.serves}` : ''}</p>
  <p class="muted tiny">${i.nutrition ? html`${i.nutrition.kcal} kcal, ${i.nutrition.protein} g protein (${i.nutrition.src === 'declared' ? 'restaurant value' : 'estimate'})` : 'Nutrition not available'}</p></div><div class="pic">${art(i.art)}${adder(Object.assign({}, i, {restaurant: R.restaurant}))}</div></div>`;
function draw() {
  const m = R.items.filter(i => (!f.veg || i.diet === 'veg') && (!f.pop || i.popular) && (!f.q || (i.name + ' ' + i.desc + ' ' + i.category).toLowerCase().includes(f.q)));
  const cats = [...(f.q || f.pop ? [] : [['Popular here', m.filter(i => i.popular && i.in_stock)]]), ...R.cats.map(c => [c, m.filter(i => i.category === c)])].filter(c => c[1].length);
  put($('#menu'), cats.length ? cats.map(([c, xs], n) => html`<details class="cat" open><summary id="c${n}">${c} (${xs.length}) ${icon('down')}</summary>${xs.map(line)}</details>`) : html`<p class="muted" style="padding:32px 0">No dishes match. Clear the search or filters to see the full menu.</p>`);
  put($('#jump'), cats.map(([c], n) => html`<button class="chip flat" data-act="jump" data-n="${n}">${c}</button>`)); setState(S.state);
}
on('mf', (el, d) => { f[d.k] = !f[d.k]; el.setAttribute('aria-pressed', String(f[d.k])); draw(); });
on('jump', (el, d) => { const t = $('#c' + d.n); scrollTo({top: t.getBoundingClientRect().top + scrollY - 200, behavior: 'smooth'}); });
page(/^#\/restaurant\/(\w+)$/, async id => {
  R = await api('restaurant/' + id); remember(R.items); const r = R.restaurant; f = {};
  return {title: r.name, body: html`<div class="wrap narrow"><div class="row between top"><div class="stack" style="gap:6px"><h1>${r.name}</h1><p class="b">${star} ${r.rating.toFixed(1)} <span class="muted" style="font-weight:500">(${r.ratings} ratings)</span> · ${rs(r.cost_for_two)} for two</p><p class="muted">${r.cuisines.join(', ')}. ${r.area}, ${r.eta.km} km away.</p><p><b>${r.open ? `Arrives in ${etaText(r.eta)}` : `Closed. Opens at ${r.opens_at}`}</b> <span class="muted">· ${rs(r.delivery_fee)} delivery</span></p></div><button class="fav" style="position:static;box-shadow:inset 0 0 0 1px var(--line)" data-act="fav" data-id="${r.id}" aria-pressed="${r.favourite ? 'true' : 'false'}" aria-label="Save as a favourite">${icon('heart')}</button></div>
    <div class="row wrapx" style="margin-top:14px;gap:8px">${r.offers.map(o => html`<span class="tag g">${icon('tag', 14)} ${o.label}, applied automatically</span>`)}${r.pass_ok ? html`<a class="tag o" href="#/pass">Meal Pass accepted</a>` : ''}</div>
    <div class="menubar" style="margin-top:16px"><div class="row" style="gap:8px"><label class="grow"><input class="in" id="mq" type="search" placeholder="Search in ${r.name}" aria-label="Search this menu"></label>${r.pure_veg ? '' : html`<button class="chip" data-act="mf" data-k="veg" aria-pressed="false">Veg</button>`}<button class="chip" data-act="mf" data-k="pop" aria-pressed="false">Popular</button></div><div class="scroll chips" id="jump" style="padding-bottom:4px"></div></div><div id="menu"></div></div>`,
    ready() {
      if (S.state.user.prefs.diet === 'veg' && !r.pure_veg) { f.veg = true; $('[data-k=veg]').setAttribute('aria-pressed', 'true'); }
      const it = query().get('item'), x = R.items.find(i => i.id === it); if (x && x.diet !== 'veg' && f.veg) { f.veg = false; $('[data-k=veg]')?.setAttribute('aria-pressed', 'false'); }
      draw(); $('#mq').addEventListener('input', debounce(e => { f.q = e.target.value.trim().toLowerCase(); draw(); }, 100));
      if (x) $$('#' + CSS.escape(it)).pop()?.scrollIntoView({block: 'center'});
    }};
});
