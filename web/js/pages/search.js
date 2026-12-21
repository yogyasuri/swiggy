import {$, S, api, html, page, on, put, plural, query, raw, setState, rs, go, latest} from '../core.js';
import {dishCard, restCard, prodCard, comboCard, head, searchBox, wireSearch, toSearch} from '../ui.js';
import {icon} from '../art.js';
const newest = latest();
let f = {}, drop = [], q = '';
async function draw() {
  const p = new URLSearchParams({q, drop: drop.join(',')}); Object.entries(f).forEach(([k, v]) => v && p.set(k, v));
  const r = await newest(api('search?' + p)); if (!r || !$('#results')) return; const none = !r.dishes.length && !r.restaurants.length && !r.products.length && !r.combos.length;
  const t = (k, v, l) => html`<button class="chip" data-act="sf" data-k="${k}" data-v="${v}" aria-pressed="${f[k] == v ? 'true' : 'false'}">${l}</button>`;
  put($('#results'), html`${r.chips.length ? html`<div class="row wrapx" style="gap:8px;margin-top:16px"><span class="muted small">Understood as</span>${r.chips.map(c => html`<button class="chip flat" data-act="dropchip" data-k="${c.key}" aria-label="Remove filter ${c.label}">${c.label} ${icon('x', 14)}</button>`)}</div>` : ''}
    <div class="row wrapx" style="gap:8px;margin:14px 0 4px"><select class="chip" data-change="ssort" aria-label="Sort dishes">${[['', 'Sort: best match'], ['price', 'Lowest total'], ['time', 'Fastest'], ['rating', 'Highest rated']].map(([v, l]) => html`<option value="${v}" ${raw((f.sort || '') === v ? 'selected' : '')}>${l}</option>`)}</select>${t('diet', 'veg', 'Veg only')}${t('time', 30, 'Under 30 min')}${t('budget', 200, 'Under ₹200')}${t('rating', 1, 'Rated 4.3+')}</div>
    ${r.note ? html`<p class="muted small" style="margin-top:10px">${r.note}</p>` : ''}
    ${r.combos.length ? html`<section class="sec">${head(r.people > 1 ? `Meals for ${r.people}` : 'Combinations that fit', 'Each total includes every charge')}<div class="combos">${r.combos.map((c, i) => comboCard(c, i === 0))}</div></section>` : ''}
    ${r.dishes.length ? html`<section class="sec">${head(plural(r.total, 'dish', 'dishes'))}<div class="grid cards">${r.dishes.map(dishCard)}</div></section>` : ''}
    ${r.products.length ? html`<section class="sec">${head('On Instamart', 'Arrives as a separate delivery')}<div class="scroll">${r.products.map(prodCard)}</div></section>` : ''}
    ${r.restaurants.length ? html`<section class="sec">${head('Restaurants')}<div class="grid cards">${r.restaurants.map(restCard)}</div></section>` : ''}
    ${none ? html`<div class="empty"><h2>Nothing matches “${q}”</h2><p class="muted">${r.chips.length ? 'Remove one of the filters above, or raise your budget.' : 'Check the spelling, or describe what you want in other words.'}</p><a class="btn" href="${toSearch('Filling meal under ₹200')}">Show filling meals under ₹200</a></div>` : ''}`);
  setState(S.state);
}
on('sf', async (el, d) => { f[d.k] = f[d.k] == d.v ? null : d.v; await draw(); });
on('ssort', async el => { f.sort = el.value; await draw(); });
on('dropchip', async (el, d) => { drop.push(d.k); await draw(); });
page(/^#\/search$/, async () => {
  q = query().get('q') || ''; f = {}; drop = [];
  return {title: q || 'Search', body: html`<div class="wrap"><h1 class="skip">Search</h1>${searchBox(q, true)}<div id="results">${q ? html`<div class="sk" style="height:300px;margin-top:20px"></div>` : ''}</div></div>`,
    async ready(root) { wireSearch(root); if (q) await draw(); else $('input', root).focus(); }};
});
