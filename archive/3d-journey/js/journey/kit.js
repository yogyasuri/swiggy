// Reusable 3D pieces: text, dish tokens, flowing light paths, particles, letters and the phone body.
import * as T from '../../vendor/three/three.module.js';
import {art} from '../art.js';
import letters from './letters.js';
import {tw, ease} from './time.js';

export const C = {brand: '#FF5200', cream: '#FFEFE4', green: '#25B47E', deep: '#0E0806', dim: '#B79C8D', red: '#FF5A4D', gold: '#FFB35C', blue: '#8FB7FF'};
export const v3 = (x, y, z) => new T.Vector3(x, y, z);
export const time = {value: 0}, focus = {value: 12};
const FOG = `vec3 haze(vec3 c,float d){float f=1.-exp(-d*d*.00032);return mix(c,vec3(.0165,.0052,.0026),clamp(f,0.,1.));}`;

/* ---------- text and pictures ---------- */
const canvas = (w, h) => Object.assign(document.createElement('canvas'), {width: w, height: h});
function tex(c) { const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t; }
const flat = (map, o = {}) => new T.MeshBasicMaterial({map, transparent: true, depthWrite: false, fog: false, ...o});
/** One or two lines of text on a plane. `h` is the height of the first line in world units. */
export function label(text, {h = .3, color = C.cream, sub, subColor = C.dim, bg, border, weight = 700, max = 0, sprite, align = 'center'} = {}) {
  const px = 56, m = canvas(8, 8).getContext('2d'), f1 = `${weight} ${px}px Figtree`, f2 = `500 ${px * .72}px Figtree`, pad = bg || border ? 34 : 8;
  const cut = (s, f) => { m.font = f; if (!max) return s; const lim = max / h * px; if (m.measureText(s).width <= lim) return s; while (s.length > 2 && m.measureText(s + '…').width > lim) s = s.slice(0, -1); return s.trimEnd() + '…'; };
  text = cut(String(text), f1); m.font = f1; const w1 = m.measureText(text).width; if (sub) sub = cut(String(sub), f2); m.font = f2; const w2 = sub ? m.measureText(sub).width : 0;
  const w = Math.ceil(Math.max(w1, w2) + pad * 2), H = Math.ceil(px * 1.35 + (sub ? px * 1.02 : 0) + (bg || border ? 22 : 0)), c = canvas(w, H), g = c.getContext('2d');
  if (bg || border) { g.beginPath(); g.roundRect(2, 2, w - 4, H - 4, Math.min(30, H / 2)); if (bg) { g.fillStyle = bg; g.fill(); } if (border) { g.lineWidth = 4; g.strokeStyle = border; g.stroke(); } }
  g.textAlign = align; const x = align === 'left' ? pad : w / 2, y = px + (bg || border ? 12 : 0); g.fillStyle = color; g.font = f1; g.fillText(text, x, y); if (sub) { g.fillStyle = subColor; g.font = f2; g.fillText(sub, x, y + px * .98); }
  const k = h / px, size = [w * k, H * k];
  const o = sprite ? new T.Sprite(new T.SpriteMaterial({map: tex(c), transparent: true, depthWrite: false, depthTest: sprite !== 'top'})) : new T.Mesh(new T.PlaneGeometry(...size), flat(tex(c)));
  if (sprite) o.scale.set(...size, 1); o.userData.size = size; o.renderOrder = 5; return o;
}
const pics = new Map();
/** The app's own dish illustrations as round textures. */
function picture(kind) {
  if (pics.has(kind)) return pics.get(kind);
  const c = canvas(256, 256), t = tex(c), s = String(art(kind)), bg = s.match(/background:(#\w+)/)?.[1] || '#fff', im = new Image();
  im.onload = () => { const g = c.getContext('2d'); g.fillStyle = bg; g.fillRect(0, 0, 256, 256); g.drawImage(im, 0, 0, 256, 256); t.needsUpdate = true; };
  im.src = 'data:image/svg+xml,' + encodeURIComponent(s.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" ')); pics.set(kind, t); return t;
}
const disc = new T.CircleGeometry(.5, 48), rimG = new T.TorusGeometry(.515, .028, 8, 56), backG = new T.CylinderGeometry(.5, .5, .07, 48).rotateX(Math.PI / 2).translate(0, 0, -.04);
const rimM = new T.MeshStandardMaterial({color: '#ff5a08', emissive: '#ff5a00', emissiveIntensity: .25, metalness: .1, roughness: .5}), darkM = new T.MeshStandardMaterial({color: '#3a2219', metalness: .5, roughness: .4});
const group = new T.Group();
/** A thing that can be placed and moved: {x,y,z,s,o,ry}. Opacity reaches every child material. */
export class Actor extends T.Group {
  constructor(at = {}) { super(); this.p = {x: 0, y: 0, z: 0, s: 1, o: 1, ry: 0, rz: 0, ...at}; this.mats = []; }
  own(...os) { for (const o of os) { this.add(o); o.traverse(m => { if (m.material) { m.material = m.material.clone(); m.material.transparent = true; this.mats.push([m.material, m.material.opacity]); } }); } this.sync(); return this; }
  sync() { const p = this.p; this.position.set(p.x, p.y, p.z); this.scale.setScalar(Math.max(.0001, p.s)); this.rotation.set(0, p.ry, p.rz); this.visible = p.o > .004 && p.s > .002; for (const [m, o] of this.mats) m.opacity = o * p.o; }
  to(p, dur = .9, delay = 0, e = ease.io) { return tw(this.p, p, dur, {delay, e}); }
  set(p) { Object.assign(this.p, p); this.sync(); return this; }
}
export function dish(i, {sub, at, name = true} = {}) {
  const a = new Actor({s: .7, ...at}), pic = new T.Mesh(disc, new T.MeshBasicMaterial({map: picture(i.art), color: '#d9d2cd'}));
  pic.position.z = .004; a.own(pic, new T.Mesh(rimG, rimM), new T.Mesh(backG, darkM)); a.item = i;
  if (name) { const l = label(i.name, {h: .23, sub, subColor: C.gold, max: 1.55}); l.position.set(0, -.62 - l.userData.size[1] / 2, .02); a.own(l); a.tag = l; } return a;
}
export function text(t, o, at) { return new Actor(at).own(label(t, o)); }

/* ---------- glass and solid shapes ---------- */
export function rounded(w, h, r) { const s = new T.Shape(), x = -w / 2, y = -h / 2; s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h); s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r); s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y); return s; }
export const slab = (w, h, r, d, mat, bevel = .02) => new T.Mesh(new T.ExtrudeGeometry(rounded(w, h, r), {depth: d, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 3, curveSegments: 14}).translate(0, 0, -d / 2), mat);
export function basket(r = 1, color = C.brand) {
  const g = new T.Group(), pts = [[.05, -.62], [.62, -.6], [.74, -.5], [1, .1], [1.03, .1], [1.03, .16], [.96, .16]].map(([x, y]) => new T.Vector2(x * r, y * r));
  g.add(new T.Mesh(new T.LatheGeometry(pts, 56), new T.MeshStandardMaterial({color, metalness: .25, roughness: .38, side: T.DoubleSide})));
  const ring = new T.Mesh(new T.TorusGeometry(r * 1.0, r * .035, 10, 64).rotateX(Math.PI / 2), new T.MeshStandardMaterial({color: C.cream, emissive: color, emissiveIntensity: .7})); ring.position.y = .14 * r; g.add(ring);
  const h = new T.Mesh(new T.TorusGeometry(r * .92, r * .04, 10, 48, Math.PI), new T.MeshStandardMaterial({color: C.cream, metalness: .5, roughness: .3})); h.position.y = .14 * r; h.position.z = -.15 * r; g.add(h); return g;
}

/* ---------- flowing light paths ---------- */
/** Every connection in the journey is one of these: a set of thin tubes with light moving along them. */
export function flow(paths, {r = .035, speed = 1, gap = 1.6, base = .16} = {}) {
  const pos = [], u = [], col = [], dl = [], len = [], ix = []; const up = v3(0, 1, 0), t = v3(0, 0, 0), n = v3(0, 0, 0), b = v3(0, 0, 0), c = new T.Color();
  paths.forEach(({pts, color = C.brand, delay = 0, w = 1}) => {
    if (pts.length < 2) return; let L = 0; const start = pos.length / 3; c.set(color); const total = pts.reduce((s, p, i) => i ? s + p.distanceTo(pts[i - 1]) : 0, 0);
    pts.forEach((p, i) => {
      if (i) L += p.distanceTo(pts[i - 1]); t.subVectors(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)]).normalize(); n.crossVectors(t, Math.abs(t.y) > .97 ? v3(1, 0, 0) : up).normalize(); b.crossVectors(t, n);
      for (let k = 0; k < 5; k++) { const a = k / 5 * 6.283; pos.push(p.x + (n.x * Math.cos(a) + b.x * Math.sin(a)) * r * w, p.y + (n.y * Math.cos(a) + b.y * Math.sin(a)) * r * w, p.z + (n.z * Math.cos(a) + b.z * Math.sin(a)) * r * w); u.push(L); len.push(total); dl.push(delay); col.push(c.r, c.g, c.b); }
      if (i) for (let k = 0; k < 5; k++) { const q = start + i * 5, o = q - 5, k2 = (k + 1) % 5; ix.push(o + k, q + k, o + k2, q + k, q + k2, o + k2); }
    });
  });
  const g = new T.BufferGeometry(), A = (n, a, s) => g.setAttribute(n, new T.Float32BufferAttribute(a, s)); A('position', pos, 3); A('u', u, 1); A('len', len, 1); A('dl', dl, 1); A('col', col, 3); g.setIndex(ix);
  const m = new T.ShaderMaterial({transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: {t: time, reveal: {value: 0}, alpha: {value: 1}, speed: {value: speed}, gap: {value: gap}, base: {value: base}},
    vertexShader: `attribute float u,len,dl;attribute vec3 col;varying float vu,vl,vd;varying vec3 vc;void main(){vu=u;vl=len;vd=dl;vc=col;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: `uniform float t,reveal,alpha,speed,gap,base;varying float vu,vl,vd;varying vec3 vc;void main(){float head=clamp((reveal-vd)/max(.001,1.-vd),0.,1.)*vl;if(vu>head||reveal<=vd)discard;float f=fract((vu-t*speed)/gap);float d=pow(f,7.);float tip=smoothstep(.5,0.,head-vu)*step(head,vl-.01);gl_FragColor=vec4(vc*(base+d*1.3+tip*1.6)*alpha,1.);}`});
  const o = new T.Mesh(g, m); o.frustumCulled = false; const s = {r: 0, a: 1}; o.show = (dur = 1.4, delay = 0) => tw(s, {r: 1}, dur, {delay, e: ease.soft, step: () => { m.uniforms.reveal.value = s.r; }}); o.fade = (a = 0, dur = .5) => tw(s, {a}, dur, {step: () => { m.uniforms.alpha.value = s.a; o.visible = s.a > .01; }}); return o;
}
export const arc = (a, b, lift = 1, n = 26) => Array.from({length: n}, (_, i) => { const k = i / (n - 1), p = a.clone().lerp(b, k); p.y += Math.sin(k * Math.PI) * lift; return p; });
export function drop(o) { o.parent?.remove(o); o.traverse(m => { m.geometry && ![disc, rimG, backG].includes(m.geometry) && m.geometry.dispose(); for (const x of [m.material].flat()) if (x) { if (x.map && ![...pics.values()].includes(x.map)) x.map.dispose(); x.dispose(); } }); }

/** A shaft of light. */
export function shaft(h, r0, r1, color = C.brand, a = .22) {
  const m = new T.ShaderMaterial({transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending, uniforms: {c: {value: new T.Color(color)}, a: {value: a}, t: time},
    vertexShader: `varying vec2 q;varying vec3 n,e;void main(){q=uv;vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);e=normalize(-p.xyz);gl_Position=projectionMatrix*p;}`,
    fragmentShader: `uniform vec3 c;uniform float a,t;varying vec2 q;varying vec3 n,e;void main(){float f=pow(abs(dot(n,e)),1.8);float v=smoothstep(0.,.25,q.y)*smoothstep(1.,.35,q.y);gl_FragColor=vec4(c*f*v*a*(.9+.1*sin(q.x*40.+t*.6)),1.);}`});
  return new T.Mesh(new T.CylinderGeometry(r1, r0, h, 40, 1, true), m);
}

/* ---------- one particle field that changes shape ---------- */
export function particles(N = 4200) {
  const g = new T.BufferGeometry(), A = new Float32Array(N * 3), B = new Float32Array(N * 3), sd = new Float32Array(N); for (let i = 0; i < N; i++) sd[i] = Math.random();
  g.setAttribute('position', new T.BufferAttribute(A, 3)); g.setAttribute('b', new T.BufferAttribute(B, 3)); g.setAttribute('sd', new T.BufferAttribute(sd, 1));
  const u = {t: time, focus, mix: {value: 1}, px: {value: 800}, alpha: {value: 1}, swirl: {value: 1}, size: {value: 1}};
  const m = new T.ShaderMaterial({transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: u,
    vertexShader: `attribute vec3 b;attribute float sd;uniform float t,mix,px,swirl,focus,size;varying float va,vs;void main(){float k=smoothstep(0.,1.,clamp(mix*1.6-sd*.6,0.,1.));vec3 p=position+(b-position)*k;float w=sin(k*3.1416);p+=w*swirl*vec3(sin(sd*40.+t),cos(sd*23.+t*.7)*.7,sin(sd*61.));p+=.04*vec3(sin(t*.7+sd*90.),cos(t*.6+sd*70.),0.);
      vec4 q=modelViewMatrix*vec4(p,1.);float d=-q.z;float blur=min(3.,abs(d-focus)/focus*2.2);va=1./(1.+blur*blur*.9);vs=sd;gl_Position=projectionMatrix*q;gl_PointSize=min(26.,size*px*(.0021+.0016*sd)*(9./max(d,1.))*(1.+blur)*1.7);}`,
    fragmentShader: `uniform float alpha;varying float va,vs;void main(){float r=length(gl_PointCoord-.5);if(r>.5)discard;float s=smoothstep(.5,.05,r);vec3 c=vs>.82?vec3(1.,.9,.8):mix(vec3(1.,.14,.0),vec3(1.,.38,.08),vs);gl_FragColor=vec4(c*s*va*alpha*.62,1.);}`});
  const o = new T.Points(g, m); o.frustumCulled = false; const s = {k: 1};
  /** Moves every particle into a new shape given by fn(i, random) -> [x,y,z]. */
  o.shape = (fn, dur = 2.4, instant) => { const k = u.mix.value; for (let i = 0; i < N; i++) { const kk = T.MathUtils.smoothstep(Math.min(1, Math.max(0, k * 1.6 - sd[i] * .6)), 0, 1); for (let j = 0; j < 3; j++) A[i * 3 + j] += (B[i * 3 + j] - A[i * 3 + j]) * kk; B.set(fn(i, sd[i]), i * 3); } g.attributes.position.needsUpdate = g.attributes.b.needsUpdate = true;
    s.k = 0; u.mix.value = 0; return tw(s, {k: 1}, instant ? 0 : dur, {e: ease.lin, step: () => { u.mix.value = s.k; }}); };
  o.u = u; o.N = N; return o;
}

/* ---------- SWIGGY NEXT, as solid letters ---------- */
export function wordmark() {
  const g = new T.Group(), mats = [new T.MeshStandardMaterial({color: '#ff5a08', emissive: '#ff5a00', emissiveIntensity: .12, metalness: .1, roughness: .42}), new T.MeshStandardMaterial({color: '#fff4ec', emissive: '#ffd9c2', emissiveIntensity: .02, metalness: .3, roughness: .3})], out = [];
  const word = 'SWIGGY NEXT', widths = [...word].map(c => c === ' ' ? .32 : letters[c].w - .012), total = widths.reduce((a, b) => a + b, 0); let x = -total / 2;
  [...word].forEach((ch, i) => {
    if (ch !== ' ') {
      const p = new T.ShapePath(); for (const [op, a] of letters[ch].d) {
        if (op === 'm') p.moveTo(...a[0]); else if (op === 'l') p.lineTo(...a[0]); 
        else if (op === 'q') for (let k = 0; k < a.length - 1; k++) { const e = k === a.length - 2 ? a[k + 1] : [(a[k][0] + a[k + 1][0]) / 2, (a[k][1] + a[k + 1][1]) / 2]; p.quadraticCurveTo(...a[k], ...e); } }
      const geo = new T.ExtrudeGeometry(shapes(p), {depth: .16, bevelEnabled: true, bevelSize: .012, bevelThickness: .014, bevelSegments: 3, curveSegments: 10}).translate(-widths[i] / 2, -.35, -.08), a = new Actor(); a.own(new T.Mesh(geo, mats[i > 6 ? 1 : 0]));
      a.home = x + widths[i] / 2; a.set({x: a.home}); g.add(a); out.push(a);
    } x += widths[i];
  });
  g.letters = out; g.width = total; return g;
}
/** TrueType winding: outer contours run clockwise, holes the other way. */
function shapes(p) { const s = [], h = []; for (const q of p.subPaths) { const pts = q.getPoints(4); (T.ShapeUtils.isClockWise(pts) ? s : h).push(q); } const out = s.map(q => { const x = new T.Shape(); x.curves = q.curves; return x; }); for (const q of h) { const c = q.getPoints(1)[0]; const o = out.find(x => inside(c, x.getPoints(4))) || out[0]; const k = new T.Path(); k.curves = q.curves; o.holes.push(k); } return out; }
function inside(p, poly) { let r = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const a = poly[i], b = poly[j]; if ((a.y > p.y) !== (b.y > p.y) && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x) r = !r; } return r; }

/** The prototype's own mark (pin with a plus). */
export function mark() {
  const g = new Actor(), s = new T.Shape(); const X = x => (x - 20) / 20, Y = y => -(y - 20) / 20;
  s.moveTo(X(20), Y(7)); s.bezierCurveTo(X(25.8), Y(7), X(30), Y(11), X(30), Y(16.3)); s.bezierCurveTo(X(30), Y(23), X(20), Y(33), X(20), Y(33)); s.bezierCurveTo(X(20), Y(33), X(10), Y(23), X(10), Y(16.3)); s.bezierCurveTo(X(10), Y(11), X(14.2), Y(7), X(20), Y(7));
  const or = new T.MeshStandardMaterial({color: '#ff5a08', emissive: '#ff5a00', emissiveIntensity: .1, metalness: .15, roughness: .4}), wh = new T.MeshStandardMaterial({color: '#eee', emissive: '#ffe2d0', emissiveIntensity: .02, roughness: .3});
  const pin = new T.Mesh(new T.ExtrudeGeometry(s, {depth: .12, bevelEnabled: true, bevelSize: .015, bevelThickness: .02, bevelSegments: 3, curveSegments: 24}), wh); pin.position.z = .14;
  const a = slab(.45, .15, .07, .06, or, .008), b = slab(.15, .45, .07, .06, or, .008); a.position.set(0, .175, .31); b.position.set(0, .175, .31); g.own(slab(2, 2, .55, .24, or, .03), pin, a, b); return g;
}
export function phoneBody() {
  const g = new T.Group(), body = slab(2.54, 5.24, .4, .2, new T.MeshStandardMaterial({color: '#2b2522', metalness: .95, roughness: .22}), .035);
  const face = new T.Mesh(new T.ShapeGeometry(rounded(2.5, 5.2, .39), 14), new T.MeshStandardMaterial({color: '#050303', roughness: .15, metalness: .6})); face.position.z = .137;
  const scr = new T.Mesh(new T.ShapeGeometry(rounded(2.34, 5.04, .32), 14), new T.MeshBasicMaterial({color: '#c23c00'})); scr.position.z = .141;
  const l = label('swiggy next', {h: .3, weight: 800}); l.position.z = .15; const cam = new T.Mesh(new T.CylinderGeometry(.2, .2, .05, 32).rotateX(Math.PI / 2), new T.MeshStandardMaterial({color: '#0b0706', metalness: 1, roughness: .1})); cam.position.set(-.75, 2.05, -.15);
  const pin = mark().set({s: .42, y: .2, z: -.16, ry: Math.PI}); g.add(body, face, scr, l, cam, pin); g.screen = scr; g.word = l; return g;
}
export {T, FOG, group};
