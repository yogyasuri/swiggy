import {$, S, api, html, put, onState, setState, render, current, rs, plural, on, toast} from './core.js';
import {icon} from './art.js';
import './ui.js';
import './pages/home.js'; import './pages/search.js'; import './pages/restaurant.js'; import './pages/instamart.js'; import './pages/cart.js'; import './pages/orders.js';
import './pages/nutrition.js'; import './pages/pass.js'; import './pages/groups.js'; import './pages/account.js'; import './pages/connect.js'; import './pages/ops.js'; import './pages/impact.js';

const NAV = [['#/search', 'search', 'Search'], ['#/instamart', 'bag', 'Instamart'], ['#/pass', 'pass', 'Meal Pass'], ['#/groups', 'group', 'Groups'], ['#/connect', 'spark', 'AI Connect'], ['#/account', 'user', 'Account']];
const TABS = [['#/', 'home', 'Home'], ['#/search', 'search', 'Search'], ['#/instamart', 'bag', 'Instamart'], ['#/groups', 'group', 'Groups'], ['#/connect', 'spark', 'AI'], ['#/account', 'user', 'Account']];
let last = '', lastCount = 0;
const cur = h => h === current() || (h === '#/groups' && current().startsWith('#/g/'));
const isCur = cur;
const link = (h, i, t, extra = '', cls = '') => { const c = isCur(h); return c ? html`<a class="${cls}" href="${h}" aria-current="page" aria-label="${t}">${icon(i)}<span class="t">${t}</span>${extra}</a>` : html`<a class="${cls}" href="${h}" aria-label="${t}">${icon(i)}<span class="t">${t}</span>${extra}</a>`; };
onState(st => {
  const u = st.user, a = u.addresses.find(x => x.id === u.address_id), c = st.cart, key = [current(), a.id, a.label, c.count, c.total].join('|');
  if (key !== last) {
    last = key;
    put($('#header'), html`<div class="hd"><a class="logo" href="#/" aria-label="Swiggy Next home"><img src="assets/icon.svg" alt="" width="36" height="36"><span>swiggy next</span></a><button class="loc" data-act="address" aria-label="Deliver to ${a.label}, ${a.line}. Change address"><b>${a.label}</b><span class="ell">${a.line}</span>${icon('down', 18)}</button>
      <nav aria-label="Primary">${NAV.map(n => link(...n))}${link('#/cart', 'cart', 'Cart', c.count ? html`<span class="badge ${c.count > lastCount ? 'pop' : ''}">${c.count}</span>` : '', 'keep')}</nav></div>`);
    put($('#tabs'), TABS.map(([h, i, t]) => { const x = html`${icon(i, 22)}<span>${t}</span>`; return isCur(h) ? html`<a href="${h}" aria-current="page">${x}</a>` : html`<a href="${h}">${x}</a>`; }));
    const show = c.count && !/^#\/(cart|order\/|ops|impact|connect|g\/)/.test(current());
    put($('#cartbar'), show ? html`<a href="#/cart"><span>${plural(c.count, 'item')} · ${rs(c.total)} with all charges</span><span>View cart</span></a>` : ''); lastCount = c.count;
  }
  const live = $('#live'); if (live) put(live, st.active.map(o => html`<a class="panel row between" style="margin-bottom:20px;border-color:var(--green)" href="#/order/${o.id}"><span class="row">${icon('bike', 28)}<span><b>${o.live.label}</b><br><span class="muted small">${o.restaurant}</span></span></span><span class="b">${o.live.eta_min} min ${icon('right', 18)}</span></a>`));
});
put($('#footer'), html`<div class="wrap"><div><p class="b">Swiggy Next</p><p class="muted small" style="margin-top:6px;max-width:52ch">A concept prototype. Restaurants, dishes, prices, nutrition values, orders and operational data are fictional. It isn't made by, connected to or endorsed by Swiggy, OpenAI or Anthropic.</p></div><div><p class="b">Discover</p><ul><li><a href="#/nutrition">Eat for your goals</a></li><li><a href="#/orders">Your orders</a></li><li><a href="#/pass">Meal Pass</a></li><li><a href="#/groups">Group orders</a></li></ul></div><div><p class="b">Behind the scenes</p><ul><li><button data-act="film">Watch the introduction</button></li><li><a href="#/ops">Fulfilment lab</a></li><li><a href="#/impact">Impact dashboard</a></li></ul></div></div>`);
// The introduction is a layer over the home page: it plays by itself once each time the page loads, and after that only when asked.
const film = async first => { try { (await import('./film/player.js')).open(first); } catch (e) { console.warn(e); document.documentElement.classList.remove('filming'); if (!first) toast('The introduction couldn’t load. Try again.', true); } };
const seen = () => { try { return localStorage.getItem('introduction') === 'off'; } catch { return false; } };   // tests switch it off; otherwise it plays once on every page load
on('film', () => film(false));
const opening = !seen() && !current().startsWith('#/g/');      // a friend's group invite goes straight to the group
if (opening) document.documentElement.classList.add('filming');
addEventListener('hashchange', () => { if ($('#dialog').open) $('#dialog').close(); render(); });
try { setState(await api('state')); if (opening) film(true); await render(); } catch (e) { put($('#main'), html`<div class="wrap empty"><h1>The app couldn't start</h1><p>${e.message}</p><button class="btn">Try again</button></div>`); $('#main button')?.addEventListener('click', () => location.reload()); }
setInterval(async () => { if (S.state?.active.length && $('#live') && !document.hidden) try { setState(await api('state')); } catch { /* retry next time */ } }, 6000);
