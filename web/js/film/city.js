// The fulfilment map: one canvas, drawn from the real output of the prototype's engine (/api/ops) at any moment t.
import {RAMP} from './art.js';
const K = 72, CX = 280, CY = 230, P = ([x, y]) => [CX + x * K, CY - y * K], mix = (a, b, p) => [a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p];
const u = (t, a, d) => Math.min(1, Math.max(0, (t - a) / d)), ease = p => p < .5 ? 4 * p ** 3 : 1 - (2 - 2 * p) ** 3 / 2;
const ROADS = [[[-20, 120], [180, 150], [360, 90], [580, 130]], [[-20, 330], [160, 290], [380, 340], [580, 290]], [[110, -20], [150, 160], [90, 320], [140, 480]], [[400, -20], [360, 160], [430, 300], [380, 480]], [[-20, 220], [240, 230], [320, 210], [580, 220]], [[260, -20], [250, 140], [290, 330], [250, 480]]];

const shade = (h, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(h.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');

export function city(cv, ops, F) {
  const g = cv.getContext('2d'), dens = z => z.pred / z.cells.length, top = Math.max(...ops.zones.map(dens)), zones = ops.zones.map(z => { const hs = z.cells.map(P), m = hs[0]; return {hs: hs.map(h => ({m: h, c: Array.from({length: 6}, (_, i) => { const a = Math.PI / 3 * i + Math.PI / 6; return [h[0] + ops.edge * K * Math.cos(a), h[1] + ops.edge * K * Math.sin(a)]; })})), m, f: RAMP[Math.min(5, Math.floor(Math.sqrt(dens(z) / top) * 5.99))], k: z.cluster, tall: dens(z) / top}; }).map(z => ({...z, s1: shade(z.f, .8), s2: shade(z.f, .67)}));
  const by = new Map(ops.orders.map(o => [o.n, {...o, p: P(o.xy)}])), trips = ops.trips.map(t => ({path: t.path.map(P), os: t.orders.map(n => by.get(n)).filter(Boolean)})), shared = trips.filter(t => t.os.length > 1);
  shared.forEach(t => { const m = t.os.reduce((a, o) => [a[0] + o.p[0] / t.os.length, a[1] + o.p[1] / t.os.length], [0, 0]); t.m = m; t.os.forEach(o => { o.to = mix(o.p, m, Math.min(.72, Math.max(0, 1 - 11 / (Math.hypot(o.p[0] - m[0], o.p[1] - m[1]) || 1)))); }); });
  // borders between clusters: edges that only one cell of a cluster owns
  const seen = {}; zones.forEach(z => z.hs.forEach(h => h.c.forEach((a, i) => { const b = h.c[(i + 1) % 6], x = (a[0] + b[0]) / 2, y = (a[1] + b[1]) / 2, l = seen[z.k] ||= [], twin = l.find(e => Math.abs(e.x - x) + Math.abs(e.y - y) < 4); if (twin) twin.n++; else l.push({x, y, n: 1, h, e: [a, b]}); }))); Object.values(seen).flat().filter(x => x.n === 1).forEach(x => (x.h.rim ||= []).push(x.e));
  const dot = (q, r, f, s) => { g.beginPath(); g.arc(...q, r, 0, 7); g.fillStyle = f; g.fill(); if (s) { g.lineWidth = 2; g.strokeStyle = s; g.stroke(); } };
  const cells = zones.flatMap(z => z.hs.map(h => ({...h, z}))), under = p => { let b = cells[0], d = 1e9; for (const h of cells) { const e = (h.m[0] - p[0]) ** 2 + (h.m[1] - p[1]) ** 2; if (e < d) { d = e; b = h; } } return b.z.up || 0; };
  // the camera: flat from above at first, then it leans back and drifts around the city
  let sy = 0, cy = 1, st = 0, ct = 1, zoom = 1, drop = 0;
  const camera = t => { const k = ease(u(t, F[1] + 300, 1700)), yaw = k * (-.46 + (t - F[1]) * .000019), tilt = k * .92; sy = Math.sin(yaw); cy = Math.cos(yaw); st = Math.sin(tilt); ct = Math.cos(tilt); zoom = 1 - .17 * k; drop = 24 * k; return k; };
  const spin = ([x, y]) => [(x - CX) * cy - (y - CY) * sy, (x - CX) * sy + (y - CY) * cy];
  const V = (p, z = 0) => { const [x, y] = spin(p), f = 1200 / (1200 - y * st - z * ct) * zoom; return [CX + x * f, CY + drop + (y * ct - z * st) * f]; }, on = p => V(p, under(p));
  const flight = (path, p, lift) => { const d = path.slice(1).map((b, i) => Math.hypot(b[0] - path[i][0], b[1] - path[i][1])); let l = p * d.reduce((a, b) => a + b, 0); const out = []; for (let i = 0; i < d.length && l > 0; i++) { const a = path[i], b = path[i + 1], za = under(a), zb = under(b), e = d[i] ? Math.min(1, l / d[i]) : 1, n = 9; for (let j = i ? 1 : 0; j <= n; j++) { const s = e * j / n; out.push(V(mix(a, b, s), za + (zb - za) * s + Math.sin(Math.PI * s) * Math.min(38, d[i] * .32) * lift)); } l -= d[i]; } return out.length ? out : [on(path[0])]; };
  const orders = [...by.values()]; let was = -1;
  const draw = t => {
    if (t === was || (t > F[5] + 700 && was > F[5] + 700)) return; was = t; g.setTransform(2, 0, 0, 2, 0, 0); g.clearRect(0, 0, 560, 460); g.lineCap = g.lineJoin = 'round'; const lean = camera(t);
    const hexes = u(t, F[1], 500), clus = u(t, F[2], 700), pull = ease(u(t, F[2] + 900, 1600)), ride = ease(u(t, F[3] + 900, 2300)), run = u(t, F[4] + 300, 3600);
    zones.forEach(z => { const far = Math.hypot(z.m[0] - CX, z.m[1] - CY) * 4; z.k0 = ease(u(t, F[1] + far, 500)); z.up = (5 + 125 * z.tall) * ease(u(t, F[1] + 700 + far, 1100)); });
    g.globalAlpha = 1 - hexes; g.strokeStyle = '#E4E5EA'; g.lineWidth = 9 * u(t, 100, 700); if (hexes < 1) ROADS.forEach(r => { g.beginPath(); g.moveTo(...r[0]); g.bezierCurveTo(...r[1], ...r[2], ...r[3]); g.stroke(); });
    if (hexes) { const order = cells.map(h => [spin(h.m)[1], h]).sort((a, b) => a[0] - b[0]); order.forEach(([, h]) => { const z = h.z, k = z.k0 * .95; if (!k) return; const c = h.c.map(p => mix(h.m, p, k)), top = c.map(p => V(p, z.up)); g.globalAlpha = 1;
      if (z.up > 1 && lean) c.forEach((a, i) => { const j = (i + 1) % 6, b = c[j], m = spin([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]), n = spin(h.m); if (m[1] - n[1] < 1) return; const A = V(a), B = V(b); g.fillStyle = m[0] > n[0] + 2 ? z.s2 : z.s1; g.beginPath(); g.moveTo(...top[i]); g.lineTo(...top[j]); g.lineTo(...B); g.lineTo(...A); g.fill(); });
      g.fillStyle = z.f; g.beginPath(); top.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.closePath(); g.fill();
      if (clus && h.rim) { g.globalAlpha = clus * .8; g.strokeStyle = '#1D1F27'; g.lineWidth = 1.7; g.beginPath(); h.rim.forEach(([a, b]) => { g.moveTo(...V(a, z.up)); g.lineTo(...V(b, z.up)); }); g.stroke(); } }); }
    g.globalAlpha = .9; ops.kitchens.forEach(k => { const [x, y] = on(P(k.xy)), s = 4 * u(t, 500, 500); g.fillStyle = '#8A8E99'; g.fillRect(x - s, y - s, s * 2, s * 2); });
    if (run) trips.forEach((T, i) => { const many = T.os.length > 1, q = flight(T.path, ease(u(run, i % 9 * .03, .75)), lean); T.tip = q[q.length - 1]; g.globalAlpha = many ? 1 : .16; g.strokeStyle = many ? '#0F7F55' : '#1D1F27'; g.lineWidth = many ? 3.4 : 1.6; g.beginPath(); q.forEach((a, j) => j ? g.lineTo(...a) : g.moveTo(...a)); g.stroke(); });
    shared.forEach((T, i) => { const k = u(t, F[2] + 2100 + i * 50, 400) * (1 - run); if (k) { const q = on(T.m); g.globalAlpha = k; g.beginPath(); g.ellipse(q[0], q[1], 17 * k, 17 * k * ct, 0, 0, 7); g.strokeStyle = '#0F7F55'; g.lineWidth = 2.5; g.stroke(); } });
    orders.map((o, i) => ({o, i, p: o.to ? mix(o.p, o.to, pull * (1 - ease(u(t, F[4], 500)))) : o.p})).forEach(({o, i, p}) => { const k = u(t, 900 + i * 27, 260); if (!k) return; g.globalAlpha = 1; dot(on(p), 4.6 * k + 5 * k * (1 - u(t, 900 + i * 27, 700)), o.to && pull > .1 ? '#0F7F55' : '#D14300', '#fff'); });
    if (t > F[3]) ops.riders.forEach((r, i) => { const k = u(t, F[3] + 100 + i * 12, 300), a = P(r.xy), b = P(r.xy1), q = on(mix(a, b, ride)); if (r.moved && ride > 0 && ride < 1) { g.globalAlpha = .7; g.strokeStyle = '#1D1F27'; g.lineWidth = 2; g.setLineDash([2, 6]); g.beginPath(); flight([a, b], 1, lean).forEach((x, j) => j ? g.lineTo(...x) : g.moveTo(...x)); g.stroke(); g.setLineDash([]); } g.globalAlpha = k * (1 - run * .8); const s = (r.moved ? 7 : 5.5) * k; g.beginPath(); g.roundRect(q[0] - s, q[1] - s, s * 2, s * 2, 3); g.fillStyle = r.moved ? '#1D1F27' : '#565A64'; g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 2; g.stroke(); });
    if (run > 0 && run < 1) shared.forEach(T => T.tip && dot(T.tip, 7, '#1D1F27', '#fff'));
    g.globalAlpha = 1;
  };
  const you = P(ops.you.xy); return {draw, you, shift: () => { const q = on(you); return [q[0] - you[0], q[1] - you[1]]; }};
}
