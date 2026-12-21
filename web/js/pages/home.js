import {$, $$, S, api, html, page, on, put, rs, raw, setState, latest} from '../core.js';
import {art, icon} from '../art.js';
import {dishCard, restCard, prodCard, head, searchBox, wireSearch, toSearch, etaText} from '../ui.js';

const MIND = [['Thali', 'thali'], ['Biryani', 'biryani'], ['Dosa', 'dosa'], ['Rolls', 'roll'], ['Parathas', 'paratha'], ['Noodles', 'noodles'], ['Pizza', 'pizza'], ['Burgers', 'burger'], ['Momos', 'momo'], ['Salads', 'salad'], ['Coffee', 'cup'], ['Desserts', 'dessert']];
const ASK = {breakfast: "What's for breakfast?", lunch: "What's for lunch?", snack: 'Fancy a snack?', dinner: "What's for dinner?"};
const newest = latest();
let rests = [], filt = {}, cap = 150;

export const restGrid = (xs, f = {}) => {
  let r = xs.filter(x => (!f.fast || x.eta.minutes <= 30) && (!f.top || x.rating >= 4.3) && (!f.veg || x.pure_veg) && (!f.offer || x.offers.length) && (!f.open || x.open) && (!f.cheap || x.cost_for_two <= 250));
  const s = {time: (a, b) => a.eta.minutes - b.eta.minutes, rating: (a, b) => b.rating - a.rating, price: (a, b) => a.cost_for_two - b.cost_for_two, distance: (a, b) => a.eta.km - b.eta.km}[f.sort];
  if (s) r = [...r].sort(s); return [...r].sort((a, b) => b.open - a.open);
};
const chip = (k, t) => html`<button class="chip" data-act="rf" data-k="${k}" aria-pressed="${filt[k] ? 'true' : 'false'}">${t}</button>`;
function drawRests() {
  put($('#rests'), html`<div class="row wrapx" style="margin-bottom:20px;gap:8px"><select class="chip" data-change="rsort" aria-label="Sort restaurants">${[['', 'Sort: relevance'], ['time', 'Fastest first'], ['rating', 'Highest rated'], ['price', 'Lowest cost'], ['distance', 'Nearest first']].map(([v, t]) => html`<option value="${v}" ${raw(filt.sort === v ? 'selected' : '')}>${t}</option>`)}</select>${chip('fast', 'Under 30 min')}${chip('cheap', 'Under ₹250 for two')}${chip('top', 'Rated 4.3+')}${chip('veg', 'Pure veg')}${chip('offer', 'Offers')}</div>
    ${(x => x.length ? html`<div class="grid cards">${x.map(restCard)}</div>` : html`<p class="muted">No restaurants match all of these filters. Remove one to see more.</p>`)(restGrid(rests, filt))}`);
}
on('rf', (el, d) => { filt[d.k] = !filt[d.k]; drawRests(); $(`[data-act=rf][data-k=${d.k}]`)?.focus(); });
on('rsort', el => { filt.sort = el.value; drawRests(); });

async function drawBudget() {
  const r = await newest(api('budget?cap=' + cap)); if (!r || !$('#budget')) return;
  $$('[data-act=cap]').forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.v === cap)));
  put($('#budget'), r.items.length ? html`<div class="scroll">${r.items.map(dishCard)}</div>` : html`<p class="muted">Nothing reaches you for ${rs(cap)} or less with delivery and taxes included. The lowest total right now is ${rs(r.cheapest)}.</p>`);
  setState(S.state);
}
on('cap', async (el, d) => { cap = +d.v; await drawBudget(); });

page(/^#\/$/, async () => {
  const h = await api('home'); rests = h.restaurants; const b = S.state.user.prefs.budget;
  const ideas = ['Filling veg meal under ₹200', 'High-protein ' + (h.meal === 'snack' ? 'snack' : h.meal), 'Meal for three under ₹500', 'Something within 30 minutes'];
  return {title: 'Home', body: html`<div class="hero"><div class="wrap"><h1>${ASK[h.meal]}</h1>${searchBox()}<div class="ideas">${ideas.map(i => html`<a class="chip" href="${toSearch(i)}">${i}</a>`)}</div><button class="xplore" data-act="film">${icon('play', 18)} Watch the introduction</button></div></div>
  <div class="wrap"><div id="live"></div>
  ${h.usuals.length ? html`<section>${head('Your usuals', 'One tap refills your cart, customisations included')}<div class="scroll">${h.usuals.map(x => html`<article class="usual"><div class="row top">${art(x.art)}<div class="grow"><h3>${x.items.join(', ')}</h3><p class="muted small">${x.restaurant}, ${etaText(x.eta)}</p><p class="muted tiny" style="margin-top:3px">${x.reason}</p></div></div><button class="btn wide" data-act="reorder" data-id="${x.order}">${icon('repeat')} Reorder for ${rs(x.total)}</button></article>`)}</div></section>` : ''}
  <section class="sec">${head("What's on your mind?")}<div class="scroll mind">${MIND.map(([n, a]) => html`<a href="${toSearch(n)}">${art(a)}${n}</a>`)}</div></section>
  <section class="sec">${head('Meals by what you really pay', 'Delivery, packing, taxes and today’s best offer are already in the price')}<div class="scroll chips" role="group" aria-label="Budget">${[100, 150, 200, 300].map(v => html`<button class="chip" data-act="cap" data-v="${v}" aria-pressed="${v === cap ? 'true' : 'false'}">Under ${rs(v)}</button>`)}</div><div id="budget"><div class="sk" style="height:250px"></div></div></section>
  <section class="sec">${head('Picked for you', S.state.user.prefs.personalise ? `Based on your orders, tastes and ${rs(b)} budget` : 'Based on your saved tastes only', html`<a class="link" href="#/account">Edit tastes</a>`)}<div class="scroll">${h.picks.map(dishCard)}</div></section>
  <section class="sec">${head('From Instamart', 'Snacks and essentials, delivered separately from restaurant food', html`<a class="link" href="#/instamart">See all</a>`)}<div class="scroll">${h.im.map(prodCard)}</div></section>
  <section class="sec">${head('More ways to order')}<div class="grid cards wide1">${[['nutrition', 'salad', 'Eat for your goals', 'Compare protein, calories and price side by side'], ['pass', 'thali', 'Meal Pass', 'Prepay for meals and see if it pays off for you'], ['groups', 'pizza', 'Order as a group', 'One link, one basket, a clear split'], ['connect', 'roll', 'Order by chatting', 'Use Swiggy AI, ChatGPT or Claude']].map(([p, a, t, d]) => html`<a class="panel row top" href="#/${p}"><span style="width:60px;height:60px;flex:none;border-radius:14px;overflow:hidden">${art(a)}</span><span><h3>${t}</h3><span class="muted small">${d}</span></span></a>`)}</div></section>
  <section class="sec">${head('Restaurants near ' + S.state.user.addresses.find(a => a.id === S.state.user.address_id).area)}<div id="rests"></div></section></div>`,
  async ready(root) { wireSearch(root); drawRests(); await drawBudget(); }};
});
