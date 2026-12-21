// The city: buildings that become a hexagon grid, driven by the fulfilment engine's own output (/api/ops).
import {T, C, FOG, v3, time, flow, arc, drop, label, Actor} from './kit.js';
import {tw, ease, begin} from './time.js';
export const K = 3;                                   // world units per kilometre
const RAMP = ['#38180d', '#672509', '#a33306', '#ff5200', '#ff8a3c', '#ffd2a6'].map(c => new T.Color(c));
const ramp = (t, out) => { const x = Math.min(.9999, Math.max(0, t)) * (RAMP.length - 1), i = Math.floor(x); return out.copy(RAMP[i]).lerp(RAMP[i + 1], x - i); };
const rnd = s => { const x = Math.sin(s * 127.1) * 43758.5453; return x - Math.floor(x); };

export class City extends T.Group {
  constructor() {
    super(); this.cells = []; this.view = {heat: 'none', orders: false, riders: false, clusters: false, status: false, moved: false}; this.wave = {r: 0, h: 0}; this.lines = {}; this.sel = null; this.D = null; this.clock = null;
    const ground = new T.Mesh(new T.CircleGeometry(135, 72).rotateX(-Math.PI / 2), new T.ShaderMaterial({uniforms: {}, vertexShader: `varying vec3 w;varying float d;void main(){w=position;vec4 p=modelViewMatrix*vec4(position,1.);d=-p.z;gl_Position=projectionMatrix*p;}`,
      fragmentShader: `varying vec3 w;varying float d;${FOG}float ln(float x,float g,float t){float a=abs(fract(x/g)-.5)*g;return smoothstep(t+.02,t,abs(a-g*.5));}
      void main(){vec2 p=w.xz;p+=.5*vec2(sin(p.y*.22),cos(p.x*.19));float r=max(ln(p.x,2.4,.05),ln(p.y,2.1,.05));float m=max(ln(p.x+p.y*.35,9.,.09),ln(p.y-p.x*.2,8.,.09));float e=smoothstep(26.,9.,length(w.xz));vec3 c=vec3(.007,.0035,.0025)+vec3(.09,.03,.008)*r*e*.5+vec3(.5,.14,.02)*m*e*.55;gl_FragColor=vec4(haze(c,d),1.);}`})); ground.position.y = -.03; this.add(ground);
  }
  /** Takes engine output. The first call builds the city, later calls only change it. */
  load(D) {
    this.D = D; if (!this.cells.length) this.build(D);
    const byCell = new Map(); D.zones.forEach((z, zi) => z.cells.forEach(c => byCell.set(key(c[0] * K, -c[1] * K), [z, zi])));
    for (const c of this.cells) { const hit = byCell.get(key(c.x, c.z)); c.zone = hit?.[0]; }
    this.cl = Object.fromEntries(D.clusters.map(c => [c.id, c])); this.maxP = Math.max(...D.zones.map(z => z.pred / z.cells.length)); this.maxL = Math.max(...D.zones.map(z => z.live / z.cells.length), 1);
    this.orders = D.orders.map(o => ({o, x: o.xy[0] * K, z: -o.xy[1] * K, y: 9, s: 0})); this.riders = D.riders.map(r => ({r, x: r.xy[0] * K, z: -r.xy[1] * K, y: .5, s: 0}));
    this.you = v3(D.you.xy[0] * K, 0, -D.you.xy[1] * K); this.paint(); this.placeOrders(); this.placeRiders();
  }
  build(D) {
    D.zones.forEach(z => z.cells.forEach(c => this.cells.push({x: c[0] * K, z: -c[1] * K, h: .02, th: .02, c: new T.Color('#1a0c07'), tc: new T.Color('#1a0c07')})));
    this.R = D.edge * K; const n = this.cells.length;
    for (const c of this.cells) c.d = Math.hypot(c.x - D.you.xy[0] * K, c.z + D.you.xy[1] * K);
    this.hexM = new T.ShaderMaterial({uniforms: {t: time, on: {value: 0}}, vertexShader: `attribute vec3 ic;attribute float pick;varying vec3 vc,l,n;varying float d,vp,hh;void main(){vc=ic;vp=pick;l=position;n=normalize(mat3(instanceMatrix)*normal);hh=instanceMatrix[1][1];vec4 p=modelViewMatrix*instanceMatrix*vec4(position,1.);d=-p.z;gl_Position=projectionMatrix*p;}`,
      fragmentShader: `uniform float t,on;varying vec3 vc,l,n;varying float d,vp,hh;${FOG}void main(){if(on<.01)discard;float hx=max(abs(l.x),abs(l.x)*.5+abs(l.z)*.866);float rim=smoothstep(.80,.862,hx);float top=step(.5,n.y);vec3 c=vc*(top>.5?.5+.35*rim:.1+.42*pow(l.y,2.)*(.6+.4*max(0.,dot(n,normalize(vec3(.4,.2,1.))))));c+=top*rim*(vc*.7+vec3(.05,.016,.006));c+=vp*(top*.35+.12)*vec3(1.,.8,.6)*(.75+.25*sin(t*4.));gl_FragColor=vec4(haze(c*on,d),1.);}`});
    this.hex = new T.InstancedMesh(new T.CylinderGeometry(1, 1, 1, 6).translate(0, .5, 0), this.hexM, n); this.hex.frustumCulled = false;
    this.hex.geometry.setAttribute('ic', this.ic = new T.InstancedBufferAttribute(new Float32Array(n * 3), 3)); this.hex.geometry.setAttribute('pick', this.pk = new T.InstancedBufferAttribute(new Float32Array(n), 1)); this.add(this.hex);
    // buildings: a stylised skyline, taller where the engine's demand history is higher
    const maxH = Math.max(...D.zones.map(z => z.hist / z.cells.length)), list = [];
    D.zones.forEach((z, zi) => z.cells.forEach((c, ci) => { for (let i = 0; i < 12; i++) { const s = zi * 91 + ci * 17 + i, a = rnd(s) * 6.283, r = Math.sqrt(rnd(s + .3)) * this.R * .82, q = z.hist / z.cells.length / maxH; list.push([c[0] * K + Math.cos(a) * r, -c[1] * K + Math.sin(a) * r, .1 + rnd(s + .7) * .17, .12 + rnd(s + .9) ** 2 * (.4 + 2.3 * q), .1 + rnd(s + .5) * .17]); } }));
    this.homes = list; const b = this.bld = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1).translate(0, .5, 0), new T.ShaderMaterial({uniforms: {t: time, wave: {value: 0}, o: {value: new T.Vector2(D.you.xy[0] * K, -D.you.xy[1] * K)}},
      vertexShader: `uniform float wave;uniform vec2 o;varying vec3 w,n;varying float d,s,g;void main(){vec4 q=instanceMatrix*vec4(0.,0.,0.,1.);g=1.-smoothstep(wave-2.5,wave,length(q.xz-o)+2.5);g=1.-g;vec4 p=instanceMatrix*vec4(position,1.);p.y*=g;w=p.xyz;s=fract(sin(dot(q.xz,vec2(12.9,78.2)))*43758.5);n=normal;vec4 e=modelViewMatrix*p;d=-e.z;gl_Position=projectionMatrix*e;}`,
      fragmentShader: `varying vec3 w,n;varying float d,s,g;${FOG}float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}void main(){if(g<.01)discard;vec3 c=vec3(.075,.036,.024)*(.45+1.*max(0.,dot(n,normalize(vec3(.5,.7,.6)))))+vec3(.1,.03,.006)*smoothstep(.5,0.,w.y);if(abs(n.y)<.5){vec2 u=vec2((abs(n.x)>.5?w.z:w.x)*15.,w.y*13.);vec2 f=fract(u);float lit=step(.62,h(floor(u)+s*40.));c+=lit*step(.25,f.x)*step(f.x,.75)*step(.3,f.y)*step(f.y,.75)*mix(vec3(1.,.42,.1),vec3(1.,.72,.42),s)*.55;}else c+=vec3(.07,.026,.012);gl_FragColor=vec4(haze(c,d),1.);}`}), list.length);
    const m = new T.Matrix4(); list.forEach((x, i) => b.setMatrixAt(i, m.makeScale(x[2], x[3], x[4]).setPosition(x[0], 0, x[1]))); b.frustumCulled = false; this.add(b);
    const pin = (geo, color, n, em = .9) => { const o = new T.InstancedMesh(geo, new T.MeshStandardMaterial({color, emissive: color, emissiveIntensity: em, roughness: .4}), n); o.frustumCulled = false; o.instanceMatrix.setUsage(T.DynamicDrawUsage); this.add(o); return o; };
    this.oM = pin(new T.SphereGeometry(.13, 14, 10), '#ffffff', 400, .3); this.rM = pin(new T.ConeGeometry(.16, .42, 5).rotateX(Math.PI).translate(0, .3, 0), '#ffffff', 90, .4);
    const ks = D.kitchens.filter(k => k.inside); this.kM = pin(new T.BoxGeometry(.22, .22, .22), C.gold, ks.length, .3); const kk = this.kitch = ks.map(k => ({x: k.xy[0] * K, z: -k.xy[1] * K})); this.kc = kk.map(k => this.near(k.x, k.z));
    this.setYou(D);
  }
  setYou(D) { this.youTag = new Actor({y: 2.4}).own(label('You', {h: .42, bg: '#FF5200', color: '#fff', sprite: 'top'})); this.youTag.set({x: D.you.xy[0] * K, z: -D.you.xy[1] * K, o: 0}); this.add(this.youTag); }
  near(x, z) { let b = null, m = 9; for (const c of this.cells) { const d = Math.hypot(c.x - x, c.z - z); if (d < m) { m = d; b = c; } } return m < this.R * 1.15 ? b : null; }
  ground(x, z) { return this.near(x, z)?.th * Math.min(1, this.wave.h) || .02; }

  /** Chooses what the city shows. Anything not named goes back to off. */
  show(v) { this.view = {heat: 'none', orders: false, riders: false, clusters: false, status: false, moved: false, ...v}; if (!this.D) return; this.paint(); this.placeOrders(); this.placeRiders(); this.fences(); }
  paint() {
    const v = this.view, D = this.D;
    for (const c of this.cells) {
      const z = c.zone; if (!z) continue; const k = z.cells.length, cl = this.cl[z.cluster];
      const q = v.heat === 'live' ? z.live / k / this.maxL : z.pred / k / this.maxP;
      if (v.status) { c.tc.set(cl.status === 'short' ? '#b3261a' : cl.status === 'surplus' ? '#2f63b8' : '#4a2a1c'); c.th = .25; }
      else if (v.heat === 'none' || v.heat === 'flat') { c.tc.set(v.heat === 'flat' ? '#2c140b' : '#32170c').multiplyScalar(k > 1 ? .75 : 1); c.th = .12; }
      else { ramp(Math.sqrt(q), c.tc); c.th = v.low ? .1 + q * .5 : .15 + Math.sqrt(q) * 2.9; }
      if (this.tall) c.th *= this.tall;
    }
  }
  placeOrders() { const v = this.view; this.orders.forEach((q, i) => { const on = v.orders && (v.upto == null || q.o.t <= v.upto); if (on && !q.on) { q.y = 7 + i % 5; q.dl = i * .012; } q.on = on; q.ty = this.ground(q.x, q.z) + .2; }); }
  placeRiders() { this.riders.forEach(q => { const at = this.view.moved ? q.r.xy1 : q.r.xy; q.tx = at[0] * K; q.tz = -at[1] * K; q.ty = this.ground(q.tx, q.tz) + .06; }); }
  /** Draws glowing walls round each cluster. */
  fences() {
    if (this.fence) { const f = this.fence; this.fence = null; f.fade(0, .35).then(() => drop(f)); } this.tags?.forEach(t => t.to({o: 0}, .3).then(() => drop(t))); this.tags = [];
    if (!this.view.clusters) return; const of = z => this.view.clusters === 'zone' ? z.id : z.cluster;
    const R = this.R, at = new Map(this.cells.map(c => [key(c.x, c.z), c])), segs = [];
    for (const c of this.cells) for (let k = 0; k < 6; k++) { const a = (60 * k) * Math.PI / 180, H = R * 1.7320508, nx = c.x + H * Math.cos(a), nz = c.z + H * Math.sin(a), n = this.near2(nx, nz); if (n && of(n.zone) === of(c.zone)) continue; if (n && (n.x > c.x || (n.x === c.x && n.z > c.z))) continue;
      const p = s => v3(c.x + R * Math.cos(a + s * Math.PI / 6), .06 + Math.max(c.th, n?.th || 0), c.z + R * Math.sin(a + s * Math.PI / 6)); segs.push({pts: [p(-1), p(1)], color: C.cream, w: 1}); }
    this.fence = flow(segs, {r: .045, speed: .25, gap: 4, base: .55}); this.add(this.fence); this.fence.show(1);
    if (this.view.clusters === 'zone') return;
    this.tags = this.D.clusters.map(c => { const t = new Actor({x: c.xy[0] * K, z: -c.xy[1] * K, y: 1.5, o: 0}).own(label(this.view.status ? `${c.id} ${c.status === 'short' ? 'short ' + c.gap : c.status === 'surplus' ? 'spare ' + -c.gap : 'balanced'}` : c.id, {h: .44, bg: '#190c07', border: c.status === 'short' && this.view.status ? C.red : '#ffb98f', sprite: 'top'})); this.add(t); t.to({o: 1, y: 1.2}, .8, .3); return t; });
  }
  near2(x, z) { for (const c of this.cells) if (Math.abs(c.x - x) < .12 && Math.abs(c.z - z) < .12) return c; }
  /** Adds a named set of light paths, replacing the previous one of that name. */
  paths(name, list, o = {}, dur = 1.6) { this.clear(name); if (!list?.length) return; const f = flow(list, o); this.lines[name] = f; this.add(f); return f.show(dur); }
  clear(...names) { for (const n of names.length ? names : Object.keys(this.lines)) { const f = this.lines[n]; if (f) { delete this.lines[n]; f.fade(0, .4).then(() => drop(f)); } } }
  at = (p, y = .35) => v3(p[0] * K, y + this.ground(p[0] * K, -p[1] * K), -p[1] * K);
  route(path, y = .3) { const out = []; path.forEach((p, i) => { const q = this.at(p, y); if (i) { const l = out[out.length - 1], n = Math.max(2, Math.ceil(l.distanceTo(q) / .5)); for (let k = 1; k <= n; k++) { const m = l.clone().lerp(q, k / n); out.push(m); } } else out.push(q); }); return out; }
  morph(on, dur = 3.2) { const u = this.bld.material.uniforms.wave; return Promise.all([tw(this.wave, {r: on ? 40 : 0, h: on ? 1 : 0}, dur, {e: ease.soft, step: () => { u.value = this.wave.r; this.hexM.uniforms.on.value = Math.min(1, this.wave.h * 6); }})]); }
  pickAt(ray) { if (this.wave.h < .5) return null; const h = ray.intersectObject(this.hex)[0]; return h ? this.cells[h.instanceId]?.zone : null; }
  select(z) { this.sel = z?.id || null; this.cells.forEach((c, i) => this.pk.setX(i, c.zone?.id === this.sel ? 1 : 0)); this.pk.needsUpdate = true; }

  update(dt, fast) {
    if (!this.cells.length) return; const m = M, k = fast ? 1 : 1 - Math.exp(-dt * 5), up = this.wave.h > .01;
    this.hex.visible = up;
    if (up) { this.cells.forEach((c, i) => { const on = this.wave.r > c.d * 1.15 ? 1 : 0; c.h += (c.th * on + .01 - c.h) * k; c.c.lerp(c.tc, k); m.makeScale(this.R * .965, c.h, this.R * .965).setPosition(c.x, 0, c.z); this.hex.setMatrixAt(i, m); this.ic.setXYZ(i, c.c.r, c.c.g, c.c.b); }); this.hex.instanceMatrix.needsUpdate = true; this.ic.needsUpdate = true; this.hex.boundingSphere = null; }
    let n = 0; for (const q of this.orders) { if (q.dl > 0) { q.dl -= dt; continue; } q.s += ((q.on ? 1 : 0) - q.s) * k; if (q.s < .02) continue; q.y += (q.ty - q.y) * (fast ? 1 : 1 - Math.exp(-dt * 7)); m.makeScale(q.s, q.s, q.s).setPosition(q.x, q.y, q.z); this.oM.setMatrixAt(n, m); this.oM.setColorAt(n++, q.o.t > (this.view.upto ?? 99) - 1.5 && this.view.upto != null ? OR : WH); } this.oM.count = n; this.oM.instanceMatrix.needsUpdate = true; if (this.oM.instanceColor) this.oM.instanceColor.needsUpdate = true;
    n = 0; for (const q of this.riders) { q.s += ((this.view.riders ? 1 : 0) - q.s) * k; if (q.s < .02) continue; const g = fast ? 1 : 1 - Math.exp(-dt * 1.8); if (q.go) { q.x = q.go.x; q.z = q.go.z; q.y = q.go.y; } else { q.x += (q.tx - q.x) * g; q.z += (q.tz - q.z) * g; q.y += (q.ty - q.y) * g; } m.makeScale(q.s, q.s, q.s).setPosition(q.x, q.y, q.z); this.rM.setMatrixAt(n, m); this.rM.setColorAt(n++, q.go ? GR : q.r.busy ? DM : BL); } this.rM.count = n; this.rM.instanceMatrix.needsUpdate = true; if (this.rM.instanceColor) this.rM.instanceColor.needsUpdate = true;
    this.kitch.forEach((q, i) => { const c = this.kc[i], y = Math.max(.12, (c?.h || 0) + .11), s = Math.min(1, this.wave.h * 1.2) * (this.view.riders || this.view.orders ? 1 : .01); m.makeScale(s, s, s).setPosition(q.x, y, q.z); this.kM.setMatrixAt(i, m); }); this.kM.instanceMatrix.needsUpdate = true;
    this.youTag.p.y += ((this.near(this.youTag.p.x, this.youTag.p.z)?.h || 0) + 1.1 - this.youTag.p.y) * k; this.youTag.sync(); this.tags?.forEach(t => t.sync());
  }
}
const M = new T.Matrix4(), WH = new T.Color('#fff3ea'), OR = new T.Color('#ff7a30'), BL = new T.Color('#5b9bff'), DM = new T.Color('#6b7690'), GR = new T.Color('#31d796');
const key = (x, z) => Math.round(x * 10) + ',' + Math.round(z * 10);
export {arc};
