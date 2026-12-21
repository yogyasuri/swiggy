// One continuous 3D world. Sections are places in it, and navigation moves the camera between them.
import {T, C, v3, time, focus, Actor, particles, wordmark, mark, phoneBody, shaft, flow, arc, label, slab, basket, drop} from './kit.js';
import {EffectComposer} from '../../vendor/three/EffectComposer.js';
import {RenderPass} from '../../vendor/three/RenderPass.js';
import {UnrealBloomPass} from '../../vendor/three/UnrealBloomPass.js';
import {OutputPass} from '../../vendor/three/OutputPass.js';
import {City} from './city.js';
import {tw, tick, ease, reduced, wait} from './time.js';

export const AT = {phone: v3(-10, 6.2, 3), core: v3(11, 9, -3), title: v3(0, 14.6, -7), bars: v3(0, .1, -13)};
AT.s1 = AT.phone.clone().add(v3(4.3, 0, .4)); AT.s2 = AT.phone.clone().add(v3(-4.3, 0, .4)); AT.s3 = AT.core.clone().add(v3(0, -.2, 2.6));
export const PILLARS = [['customer', 'Frictionless Customer Experience', v3(-10, 6.2, 3)], ['student', 'Student-Centric Commerce', v3(-14.3, 6.2, 3.4)], ['delivery', 'Intelligent Fulfilment', v3(0, 1.5, 0)], ['ai', 'AI-Powered Commerce', v3(11, 9, -3)]];
export const CHAIN = [['Customer intent', v3(-15.6, 10.4, 1)], ['Personalised discovery', v3(-9.4, 10.3, -1)], ['AI-assisted selection', v3(6.6, 11.6, -4.5)], ['Cart', v3(14.6, 5.6, 2)], ['Demand aggregation', v3(10.6, 3.4, 6.4)], ['Hexagonal intelligence', v3(4.6, 2.6, 8.4)], ['Rider allocation', v3(-1.6, 2.2, 9.2)], ['Delivery', v3(-8, 1.6, 8.8)]];

export class World {
  constructor(canvas, onPick) {
    const r = this.r = new T.WebGLRenderer({canvas, antialias: false, powerPreference: 'high-performance'}); r.toneMapping = T.NeutralToneMapping; r.toneMappingExposure = 1.12; r.setClearColor(C.deep);
    const s = this.scene = new T.Scene(); s.background = new T.Color(C.deep); this.cam = new T.PerspectiveCamera(35, 1, .1, 220); this.view = {px: 0, py: 20, pz: 40, tx: 0, ty: 6, tz: 0, fov: 35, ox: 0, oy: 0}; this.mouse = {x: 0, y: 0, sx: 0, sy: 0};
    this.pad = {x: 0, y: 0}; this.quality = 2; this.q = []; this.ray = new T.Raycaster(); this.actors = new Set(); this.loops = new Set();
    this.sky(); this.lights(); this.city = new City(); s.add(this.city); this.dust = particles(); s.add(this.dust);
    this.letters = wordmark(); this.letters.scale.setScalar(2.35); this.letters.position.copy(AT.title); s.add(this.letters);
    this.logo = this.actor(mark().set({s: 0, x: 0, y: AT.title.y + 6, z: 0})); this.phone = phoneBody(); this.phone.position.copy(AT.phone); s.add(this.phone); this.turn = {y: .16};
    this.beam = shaft(6.2, .5, .05, C.brand, .5); this.beam.position.set(AT.phone.x, 3.1, AT.phone.z); s.add(this.beam); this.coreParts(); this.pass = this.actor(this.passCard()); this.pass.set({x: AT.s2.x, y: AT.s2.y, z: AT.s2.z, s: .62, ry: .5});
    this.stage = new T.Group(); s.add(this.stage); this.path = null; this.tags = [];
    const t = this.comp = new EffectComposer(r, new T.WebGLRenderTarget(4, 4, {type: T.HalfFloatType, samples: 4})); t.addPass(new RenderPass(s, this.cam)); this.bloom = new UnrealBloomPass(new T.Vector2(256, 256), .42, .5, 1); t.addPass(this.bloom); t.addPass(new OutputPass());
    this.onPick = onPick; this.size();
  }
  /** A warm glow on the horizon, as if the city lights the haze above it. */
  sky() { const m = new T.Mesh(new T.SphereGeometry(140, 40, 24), new T.ShaderMaterial({side: T.BackSide, depthWrite: false, vertexShader: `varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`, fragmentShader: `varying vec3 p;void main(){float h=max(0.,p.y);vec3 c=mix(vec3(.0165,.0052,.0026),vec3(.0035,.0018,.0016),smoothstep(0.,.5,h));c+=vec3(.05,.0135,.003)*exp(-pow((h-.07)*9.,2.))*(.55+.45*p.x*p.z);c+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9,78.2)))*43758.5)-.5)*.004;gl_FragColor=vec4(c,1.);}`})); m.frustumCulled = false; this.scene.add(m); }
  lights() {
    const s = this.scene; s.add(new T.HemisphereLight('#ffe2d0', '#2a0f06', .9)); const k = new T.DirectionalLight('#fff4ec', 2); k.position.set(6, 14, 16); s.add(k); const b = new T.DirectionalLight('#ff6a20', 2.2); b.position.set(-12, 6, -14); s.add(b);
    // soft boxes that show up as reflections on metal and glass
    const e = new T.Scene(), box = (x, y, z, w, h, c, i) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({color: new T.Color(c).multiplyScalar(i), side: T.DoubleSide})); m.position.set(x, y, z); m.lookAt(0, 0, 0); e.add(m); }; e.background = new T.Color('#120805');
    box(0, 7, 3, 9, 3, '#ffe9da', 6); box(-8, 1, 3, 2, 8, '#ff6a20', 5); box(8, 2, 2, 2, 8, '#ffd9c0', 3); box(0, -6, 2, 10, 2, '#ff4a00', 1.5); const p = new T.PMREMGenerator(this.r); s.environment = p.fromScene(e, .03).texture; s.environmentIntensity = .75; p.dispose();
  }
  actor(a, parent = this.scene) { parent.add(a); this.actors.add(a); return a; }
  put(a) { this.stage.add(a); this.actors.add(a); return a; }
  coreParts() {
    const g = this.core = new T.Group(); g.position.copy(AT.core); this.scene.add(g); const ico = new T.IcosahedronGeometry(1.25, 3); this.coreU = {t: time, busy: {value: 0}};
    g.add(this.coreMesh = new T.Mesh(ico, new T.ShaderMaterial({uniforms: this.coreU, transparent: true, vertexShader: `uniform float t,busy;varying vec3 n,e;varying float k;void main(){float a=sin(position.x*3.+t*1.3)*sin(position.y*3.4+t)*sin(position.z*3.1-t*.8);k=a;vec3 p=position*(1.+a*(.07+.16*busy));vec4 q=modelViewMatrix*vec4(p,1.);n=normalize(normalMatrix*normal);e=normalize(-q.xyz);gl_Position=projectionMatrix*q;}`,
      fragmentShader: `uniform float busy;varying vec3 n,e;varying float k;void main(){float f=pow(1.-abs(dot(normalize(n),normalize(e))),2.2);vec3 c=vec3(.16,.03,.004)+vec3(1.,.28,.03)*f*(1.3+busy)+vec3(1.,.55,.25)*max(0.,k)*(.6+busy*1.5);gl_FragColor=vec4(c,1.);}`})));
    this.coreWire = new T.LineSegments(new T.WireframeGeometry(new T.IcosahedronGeometry(1.62, 1)), new T.LineBasicMaterial({color: '#ff9a5c', transparent: true, opacity: .4})); g.add(this.coreWire);
    this.rings = [0, 1].map(i => { const m = new T.Mesh(new T.TorusGeometry(2 + i * .28, .014, 6, 120), new T.MeshBasicMaterial({color: i ? '#ffe0c8' : C.brand})); m.rotation.set(1.2 + i * .5, i * .7, 0); g.add(m); return m; });
  }
  passCard() {
    const a = new Actor(), m = new T.MeshStandardMaterial({color: '#f04c00', metalness: .25, roughness: .3}); const shine = new T.Mesh(new T.PlaneGeometry(3.3, 2), new T.ShaderMaterial({transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: {t: time}, vertexShader: `varying vec2 q;varying vec3 e;void main(){q=uv;vec4 p=modelViewMatrix*vec4(position,1.);e=normalize(-p.xyz)*normalMatrix;gl_Position=projectionMatrix*p;}`, fragmentShader: `uniform float t;varying vec2 q;varying vec3 e;void main(){float x=q.x+q.y*.5+e.x*1.4-t*.05;float b=pow(.5+.5*sin(x*9.),10.);vec2 w=abs(q-.5)*2.;float m=smoothstep(1.,.9,max(w.x,w.y));gl_FragColor=vec4(mix(vec3(1.,.5,.2),vec3(1.,.9,.7),q.y)*b*m*.4,1.);}`})); shine.position.z = .075;
    const t = label('MEAL PASS', {h: .3, weight: 900}), s = label('swiggy next', {h: .17, weight: 700, color: '#ffd9c2'}); t.position.set(-.62, -.62, .08); s.position.set(-.98, .7, .08); a.own(slab(3.4, 2.1, .2, .06, m, .02), t, s); a.add(shine); return a;
  }
  /** The eight-step journey of one order, from intent to delivery. */
  chain(on, dur = 3, from = 0) {
    if (on && !this.path) {
      const c = new T.CatmullRomCurve3(CHAIN.map(x => x[1]), false, 'catmullrom', .45); this.path = flow([{pts: c.getPoints(220), color: C.brand}], {r: .06, speed: 2.4, gap: 4.4, base: .22}); this.scene.add(this.path);
      this.tags = CHAIN.map(([t, p], i) => { const a = this.actor(new Actor({x: p.x, y: p.y, z: p.z, s: .3, o: 0}).own(new T.Mesh(new T.SphereGeometry(.2, 20, 14), new T.MeshBasicMaterial({color: C.cream})), new T.Mesh(new T.TorusGeometry(.38, .03, 8, 40), new T.MeshBasicMaterial({color: C.brand})))); if (i < from) return a; const l = label(`${i + 1}  ${t}`, {h: .46, sprite: 'top', bg: '#1b0d07', border: '#7a3517'}); l.position.y = .95; a.own(l); return a; });
      this.tags.forEach((t, i) => t.to({o: 1, s: 1}, .7, dur * i / 8, ease.back)); return this.path.show(dur);
    }
    if (!on && this.path) { const p = this.path, ts = this.tags; this.path = null; this.tags = []; p.fade(0, .6).then(() => drop(p)); ts.forEach(t => t.to({o: 0, s: .3}, .5).then(() => this.kill(t))); }
  }
  kill(a) { this.actors.delete(a); drop(a); }
  /** Clears whatever the last demonstration left on the stage. */
  sweep() { for (const o of [...this.stage.children]) { if (o instanceof Actor) { const a = o; a.gone = true; a.to({s: 0, o: 0}, .35, 0, ease.in).then(() => this.kill(a)); } else o.fade ? o.fade(0, .35).then(() => drop(o)) : drop(o); } this.loops.clear(); }
  title(on, dur = .9) { this.letters.letters.forEach((l, i) => l.to(on ? {s: 1, o: 1, y: 0, z: 0, ry: 0} : {s: .4, o: 0, z: -1.5, ry: -1}, dur, i * .04)); }

  /* ---------- camera ---------- */
  /** Distance needed to fit a w × h area into the part of the screen that isn't covered by a panel. */
  fit(w, h, fov = 35) { const k = 2 * Math.tan(fov * Math.PI / 360), W = this.W - this.pad.x, H = this.H - this.pad.y; return Math.max(h / (k * H / this.H), w / (k * W / this.H)); }
  /** Flies along a curve. `via` are points the camera passes on the way. */
  async fly({at, to, fov = 35, dur = 2.8, via = [], look = []}) {
    const v = this.view, P = new T.CatmullRomCurve3([v3(v.px, v.py, v.pz), ...via, at], false, 'catmullrom', .5), L = new T.CatmullRomCurve3([v3(v.tx, v.ty, v.tz), ...look, to], false, 'catmullrom', .5), s = {k: 0}, f0 = v.fov, a = v3(0, 0, 0), id = this.flight = (this.flight || 0) + 1;
    tw(v, {ox: this.pad.x / 2, oy: this.pad.y / 2}, dur);
    if (reduced() && this.shown) { this.r.domElement.animate([{opacity: .2}, {opacity: 1}], 200); }
    await tw(s, {k: 1}, dur, {e: ease.io, step: k => { if (id !== this.flight) return; P.getPoint(s.k, a); v.px = a.x; v.py = a.y; v.pz = a.z; L.getPoint(s.k, a); v.tx = a.x; v.ty = a.y; v.tz = a.z; v.fov = f0 + (fov - f0) * s.k + Math.sin(s.k * Math.PI) * (via.length ? 11 : 3); }}); this.shown = true; return id === this.flight;
  }
  size() {
    const w = this.W = innerWidth, h = this.H = innerHeight, d = Math.min(devicePixelRatio || 1, [.75, 1, 1.5][this.quality]); this.r.setPixelRatio(d); this.r.setSize(w, h, false); this.comp.setPixelRatio(d); this.comp.setSize(w, h); this.bloom.enabled = this.quality > 0; this.bloom.setSize(w * d / 2, h * d / 2); this.dust.u.px.value = h * d; this.cam.aspect = w / h;
  }
  pick(x, y) { this.ray.setFromCamera(new T.Vector2(x / this.W * 2 - 1, 1 - y / this.H * 2), this.cam); return this.ray; }
  /** CSS transform that pins a w × h px element onto the phone's screen. */
  pin(w, h) {
    this.phone.updateWorldMatrix(true, false); const s = new T.Matrix4().set(2.34 / w, 0, 0, -1.17, 0, -5.04 / h, 0, 2.52, 0, 0, 1, .15, 0, 0, 0, 1), vp = new T.Matrix4().set(this.W / 2, 0, 0, this.W / 2, 0, -this.H / 2, 0, this.H / 2, 0, 0, 1, 0, 0, 0, 0, 1);
    const n = v3(0, 0, 1).transformDirection(this.phone.matrixWorld), to = this.cam.position.clone().sub(this.phone.position); if (n.dot(to) < 0) return null;
    const m = vp.multiply(this.cam.projectionMatrix).multiply(this.cam.matrixWorldInverse).multiply(this.phone.matrixWorld).multiply(s), e = m.elements; for (const i of [2, 6, 8, 9, 11, 14]) e[i] = 0; e[10] = 1; const k = 1 / e[15]; return `matrix3d(${e.map(x => (x * k).toFixed(7)).join(',')})`;
  }
  frame(dt) {
    time.value += dt; tick(dt); const v = this.view, m = this.mouse, calm = reduced(), t = time.value; m.sx += (m.x - m.sx) * Math.min(1, dt * 3); m.sy += (m.y - m.sy) * Math.min(1, dt * 3);
    for (const f of this.loops) f(dt, t); this.city.update(dt, calm); for (const a of this.actors) a.sync(); for (const l of this.letters.letters) l.sync();
    const d = Math.hypot(v.px - v.tx, v.py - v.ty, v.pz - v.tz), sw = calm ? 0 : d * .012; this.cam.position.set(v.px + m.sx * d * .05 + Math.sin(t * .23) * sw, v.py - m.sy * d * .035 + Math.sin(t * .31) * sw * .6, v.pz); this.cam.lookAt(v.tx, v.ty, v.tz); this.cam.fov = v.fov; this.cam.setViewOffset(this.W, this.H, v.ox, v.oy, this.W, this.H); this.cam.updateMatrixWorld(); focus.value = d;
    this.phone.rotation.y = this.turn.y + (calm ? 0 : Math.sin(t * .5) * .015); if (!calm) { this.core.rotation.y = t * .12; this.rings[0].rotation.z = t * .3; this.rings[1].rotation.z = -t * .22; }
    this.comp.render(dt); this.watch(dt);
  }
  /** Lowers the resolution, then the glow, if frames take too long. */
  watch(dt) { if (dt > .3) return; this.q.push(dt); if (this.q.length < 50) return; const a = this.q.reduce((x, y) => x + y) / this.q.length; this.q = []; this.fps = Math.round(1 / a); if (a > .029 && this.quality > 0) { this.quality--; this.size(); } }
}
export {T, C, v3, Actor, label, basket, slab, flow, arc, drop, tw, ease, wait};
