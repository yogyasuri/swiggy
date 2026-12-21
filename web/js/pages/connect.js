import {$, S, api, html, page, on, put, rs, raw, setState, openDialog, closeDialog, toast, confirmBox, query} from '../core.js';
import {art, icon} from '../art.js';
import {comboCard, prodCard, diet, etaText} from '../ui.js';
const SAY = ['I have ₹300. Find a filling vegetarian dinner with a beverage.', 'Suggest a high-protein dinner', 'Compare rajma chawal and dal khichdi', 'I forgot to add a cold coffee. Can you add it to my existing order?', 'Where is my order?'];
const REAL = {
  chatgpt: {how: html`<p>Swiggy already offers official <b>Swiggy Food</b> and <b>Swiggy Instamart</b> plugins in ChatGPT's plugin directory. You install the plugin and sign in with your phone number and OTP. ChatGPT asks you to confirm actions such as placing an order.</p><p><a class="link" href="https://mcp.swiggy.com/builders/docs/start/consumer/use-in-ai-client/" target="_blank" rel="noopener noreferrer">Swiggy's setup guide</a></p>`,
    local: html`<p class="muted">ChatGPT connects from OpenAI's servers, so it can't reach a server running on your computer. To try this prototype there, you'd need to host it on a public HTTPS address with OAuth.</p>`},
  claude: {how: html`<p>Swiggy runs official MCP servers that Claude can use as connectors: <code>mcp.swiggy.com/food</code> and <code>mcp.swiggy.com/im</code>. You add them in Claude and sign in with your phone number and OTP.</p><p><a class="link" href="https://mcp.swiggy.com/builders/docs/start/consumer/use-in-ai-client/" target="_blank" rel="noopener noreferrer">Swiggy's setup guide</a></p>`}};
let D, who = 'native', msgs = [];
const name = () => D.providers[who].name;
function card(c) {
  if (c.kind === 'combo') return comboCard(c, c.pick, true);
  if (c.kind === 'products') return html`<div class="scroll" style="margin:0;padding:4px 0">${c.items.map(prodCard)}</div>`;
  if (c.kind === 'cart') return html`<div class="combo"><h3>${c.restaurant}</h3>${c.lines.map(l => html`<div class="bl"><span>${l.qty} × ${l.name}</span><span class="num">${rs(l.total)}</span></div>`)}<div class="bl tot"><span>To pay</span><span class="num">${rs(c.total)}</span></div>${c.saved ? html`<span class="tag g" style="justify-self:start">Saves ${rs(c.saved)}</span>` : ''}</div>`;
  if (c.kind === 'change') return html`<div class="combo pick"><h3>Add to ${c.order}</h3><div class="bl"><span>${c.qty} × ${c.item}</span><span class="num">${rs(c.price)}</span></div><div class="bl"><span>GST</span><span class="num">${rs(c.gst)}</span></div><div class="bl tot"><span>Extra to pay</span><span class="num">${rs(c.extra)}</span></div><p class="muted tiny">Changes close in about ${Math.max(1, Math.round(c.minutes_left))} min of order time.</p></div>`;
  if (c.kind === 'order') return html`<div class="combo"><h3>${c.restaurant}, ${c.id}</h3><p class="small">${c.lines.join(', ')}</p><b class="num">${rs(c.total)}</b></div>`;
  if (c.kind === 'compare') return html`<div class="combo tw"><table><thead><tr><th></th>${c.items.map(i => html`<th style="color:var(--ink)">${i.name}<br><span class="muted tiny">${i.restaurant.name}</span></th>`)}</tr></thead><tbody>${[['Delivered', i => rs(i.payable)], ['Arrives', i => etaText(i.eta)], ['Protein', i => i.nutrition ? i.nutrition.protein + ' g' : 'Unknown'], ['Calories', i => i.nutrition ? i.nutrition.kcal : 'Unknown'], ['Rating', i => i.restaurant.rating]].map(([t, g]) => html`<tr><th scope="row">${t}</th>${c.items.map(i => html`<td class="num">${g(i)}</td>`)}</tr>`)}</tbody></table></div>`;
}
const msg = m => m.role === 'user' ? html`<div class="msg user">${m.text}</div>` : html`<div class="msg assistant"><div class="t">${m.text}</div>${m.cards.length ? html`<div class="${m.cards[0].kind === 'combo' ? 'combos' : ''}">${m.cards.map(card)}</div>` : ''}${m.actions.length ? html`<div class="row wrapx" style="gap:8px">${m.actions.map(a => a.id === 'link' ? html`<a class="btn sm" href="${a.href}">${a.label}</a>` : html`<button class="btn sm ${a.primary ? '' : 'ghost'}" data-act="cact" data-a="${a.id}" data-v="${a.scope || a.value || ''}">${a.label}</button>`)}</div>` : ''}
  ${m.trace.length ? html`<details class="trace"><summary>${m.trace.length} tool call${m.trace.length > 1 ? 's' : ''}</summary><ul>${m.trace.map(t => html`<li><code>${t.tool}(${JSON.stringify(t.args)})</code> ${t.ok ? '' : html`<span class="red tiny">${t.error}</span>`}</li>`)}</ul></details>` : ''}</div>`;
function drawMsgs(typing) {
  const el = $('#msgs'); if (!el) return;
  put(el, html`${msgs.length ? '' : html`<div class="msg assistant"><div class="t">Tell me what you feel like eating, your budget, or who you're feeding.</div><div class="row wrapx" style="gap:8px">${SAY.map(t => html`<button class="chip" style="white-space:normal;text-align:left" data-act="csay" data-t="${t}">${t}</button>`)}</div></div>`}${msgs.map(msg)}${typing ? html`<div class="typing" aria-label="Looking"><i></i><i></i><i></i></div>` : ''}`);
  setState(S.state); el.scrollTop = el.scrollHeight;
}
function drawSide() {
  const p = D.providers[who];
  put($('#side'), html`<div class="prov" role="group" aria-label="Choose an assistant">${Object.entries(D.providers).map(([k, v]) => html`<button class="opt" data-act="cwho" data-k="${k}" aria-pressed="${k === who ? 'true' : 'false'}"><span class="dot"></span><span><b>${v.name}</b><br><span class="muted tiny">${k === 'native' ? 'Built into Swiggy' : v.connected ? 'Connected (simulated)' : 'Not connected'}</span></span></button>`)}</div>
    ${who === 'native' ? html`<p class="muted small">Swiggy AI runs inside your account. It still can't place an order or change one without your tap.</p>` : p.connected ? html`<div class="panel stack"><h3>What ${p.name} can use</h3>${D.scopes.map(s => html`<label class="sw"><input type="checkbox" role="switch" data-change="cperm" data-s="${s.id}" ${raw(p.perms[s.id] ? 'checked' : '')}><span class="small"><b>${s.label}</b><br><span class="muted">${s.desc}</span></span></label>`)}<p class="muted tiny">Never shared: payment details, phone number, sign-in codes. Placing orders is never available to an assistant.</p><button class="link" data-act="cdis">Disconnect</button></div>` : ''}
    ${who === 'native' ? '' : html`<details class="panel small"><summary class="b">Use the real ${p.name}</summary><div class="stack" style="margin-top:12px">${REAL[who].how}<button class="btn ghost sm" data-act="clive">Check Swiggy's live server</button><div id="live2" role="status"></div><hr style="border:0;border-top:1px solid var(--line);width:100%"><b>Try this prototype's own simulated server</b>${REAL[who].local || (p.connected ? html`<p class="muted">This prototype runs a working MCP server with demo data. Create a token, then add it to Claude Code:</p>${p.token ? html`<pre>claude mcp add --transport http swiggy-sim \\
  ${location.origin}/mcp/food \\
  --header "Authorization: Bearer ${p.token}"</pre><p class="muted tiny">Treat the token like a password. Disconnecting cancels it.</p>` : html`<button class="btn ghost sm" data-act="ctoken">Create token</button>`}` : html`<p class="muted">Connect Claude above first.</p>`)}</div></details>`}`);
  put($('#chead'), html`<div><b>${p.name}</b><p class="muted tiny">${who === 'native' ? 'Rule-based assistant with demo data' : `Simulated conversation. This isn't the real ${p.name}`}</p></div>${msgs.length ? html`<button class="link small" data-act="creset">Start over</button>` : ''}`);
  const gate = who !== 'native' && !p.connected; $('#cform').hidden = gate;
  if (gate) put($('#msgs'), html`<div class="empty" style="padding-top:32px">${art('roll')}<h2>Order from ${p.name}</h2><p class="muted" style="max-width:44ch">Ask for food in your own words. ${p.name} searches Swiggy and fills your cart. You review and pay in Swiggy.</p><button class="btn" data-act="cconnect">Connect ${p.name}</button></div>`);
}
async function pick(k) { who = k; D = await api('connect'); msgs = D.providers[k].connected ? (await api('chat/' + k)).messages : []; if (D.providers[k].connected) drawMsgs(); drawSide(); }
on('cwho', (el, d) => pick(d.k));
on('cconnect', async () => {
  const n = name(), v = await openDialog(html`<form class="sheet" data-submit="cgrant"><h2>Let ${n} use your Swiggy account?</h2><p class="muted small">This simulates the permission step. Choose what to share. You can change it at any time, and ${n} will ask again if it needs more.</p>${D.scopes.map(s => html`<label class="sw"><input type="checkbox" role="switch" name="${s.id}"><span class="small"><b>${s.label}</b><br><span class="muted">${s.desc}</span></span></label>`)}<div class="row end"><button type="button" class="btn ghost" data-act="close">Cancel</button><button class="btn">Connect</button></div></form>`, 'Permissions');
});
on('cgrant', async (f, d) => { D = await api('connect/' + who, {scopes: Object.keys(d)}); closeDialog(); await pick(who); toast(`${name()} connected (simulated)`); });
on('cperm', async (el, d) => { D = await api('connect/' + who, {scope: d.s, on: el.checked}); });
on('cdis', async () => { if (await confirmBox({title: `Disconnect ${name()}?`, text: 'It loses access right away and this conversation is deleted.', yes: 'Disconnect'})) { await api('connect/' + who, {disconnect: true}); await pick(who); } });
on('ctoken', async () => { D = await api('connect/' + who, {token: true}); drawSide(); $('#side details').open = true; });
on('clive', async () => { put($('#live2'), html`<p class="muted">Checking…</p>`); const r = await api('connect/live'); put($('#live2'), html`<p class="tag ${r.reachable ? 'y' : 'r'}" style="font-size:13px">${r.message}</p>`); });
on('creset', async () => { await api('chat/' + who, {reset: true}); msgs = []; drawMsgs(); drawSide(); });
async function send(body, echo) {
  if (echo) msgs.push({role: 'user', text: echo}); drawMsgs(true); const w = who, t0 = Date.now();
  try { const r = await api('chat/' + w, body); await new Promise(f => setTimeout(f, Math.max(0, 450 - (Date.now() - t0)))); if (w !== who) return; S.state = r.state; msgs = r.messages; }
  finally { drawMsgs(); D = await api('connect'); if ($('#side')) { const o = $('#side details')?.open; drawSide(); if (o) $('#side details').open = true; } }
}
on('csay', (el, d) => send({text: d.t}, d.t));
on('csend', async (f, d) => { const t = d.text.trim(); if (!t) return; f.reset(); await send({text: t}, t); $('#cform input')?.focus(); });
on('cact', (el, d) => send({action: d.a, value: d.v}));
page(/^#\/connect$/, async () => ({title: 'AI Connect', body: html`<div class="wrap"><h1>AI Connect</h1><p class="muted" style="margin:6px 0 22px;max-width:66ch">Order by chatting, with the assistant you already use. Your cart stays in Swiggy, and so does checkout.</p><div class="chatw"><div class="stack" id="side"></div><section class="chat" aria-label="Conversation"><div class="hdr" id="chead"></div><div class="msgs" id="msgs" aria-live="polite"></div><form id="cform" data-submit="csend"><input class="in" name="text" maxlength="300" autocomplete="off" placeholder="Filling dinner under ₹250…" aria-label="Message"><button class="btn" aria-label="Send">${icon('send')}</button></form></section></div></div>`, ready: () => pick(who)}));
