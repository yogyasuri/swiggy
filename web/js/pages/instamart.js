import {$, S, api, html, page, on, put, rs, setState, debounce} from '../core.js';
import {prodCard, head} from '../ui.js';
let D, cat = '', q = '';
function draw() {
  const xs = D.products.filter(p => (!cat || p.category === cat) && (!q || (p.name + ' ' + p.category).toLowerCase().includes(q)));
  put($('#prods'), xs.length ? html`<div class="grid cards" style="grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:14px">${xs.map(prodCard)}</div>` : html`<p class="muted">No products match. Try another word or category.</p>`); setState(S.state);
}
on('icat', (el, d) => { cat = d.c; document.querySelectorAll('[data-act=icat]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.c === cat))); draw(); });
page(/^#\/instamart$/, async () => {
  D = await api('instamart'); cat = q = ''; const cats = [...new Set(D.products.map(p => p.category))];
  return {title: 'Instamart', body: html`<div class="wrap"><h1>Instamart</h1><p class="muted" style="margin:6px 0 18px">Arrives in about ${D.eta.low}–${D.eta.high} min, separately from restaurant food. ${rs(D.fee)} delivery, free above ${rs(D.free_over)}.</p><input class="in" id="iq" type="search" placeholder="Search groceries and essentials" aria-label="Search Instamart" style="max-width:520px">
    ${D.usuals.length ? html`<section class="sec">${head('You buy these often')}<div class="scroll">${D.usuals.map(prodCard)}</div></section>` : ''}
    <section class="sec"><div class="scroll chips"><button class="chip" data-act="icat" data-c="" aria-pressed="true">Everything</button>${cats.map(c => html`<button class="chip" data-act="icat" data-c="${c}" aria-pressed="false">${c}</button>`)}</div><div id="prods" style="margin-top:10px"></div></section></div>`,
    ready() { draw(); $('#iq').addEventListener('input', debounce(e => { q = e.target.value.trim().toLowerCase(); draw(); }, 100)); }};
});
