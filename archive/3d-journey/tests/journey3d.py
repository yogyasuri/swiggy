"""Tests the cinematic journey with real clicks: python3 tests/journey3d.py [names] [--desktop | --mobile] [--no-gpu] [--shots DIR]
Start the server first: python3 run.py --port 8123"""
import os, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from browser import Browser, BASE
SHOTS = sys.argv[sys.argv.index("--shots")+1] if "--shots" in sys.argv else None
IDS = ["overview", "customer", "student", "delivery", "ai", "operations", "impact"]
J = "document.querySelector('#journey')"
def at(b, s, t=20): b.wait(f"{J}?.dataset.section=='{s}'", t, "section "+s); b.wait("getComputedStyle(document.querySelector('#jpanel')).visibility=='visible'", 5); time.sleep(.6)
def open_(b, s, q=""): b.d.get("about:blank"); b.d.get(BASE+q+"#/next/"+s); at(b, s)
def shot(b, n):
    if SHOTS: b.shot(f"{SHOTS}/{n}-{b.w}.png", False)
def three(b): return b.js("!document.querySelector('#journey').classList.contains('flat')")
def idle(b, t=15): b.wait(f"!{J}.dataset.playing", t, "demonstration to finish")
def panel(b): return b.js("document.querySelector('#jpanel').innerText")
def cart(b): return b.d.execute_async_script("const d=arguments[0];fetch('/api/state').then(r=>r.json()).then(s=>d(s))")

def film(b):
    b.d.get("about:blank"); b.d.get(BASE); b.wait(f"{J}?.dataset.section=='intro'", 15); time.sleep(5); shot(b, "film"); b.wait(f"{J}.dataset.section=='overview'", 30); assert "Explore Swiggy Next" in panel(b)
    b.d.get("about:blank"); b.d.get(BASE); at(b, "overview")                                  # it plays once, then only on request
    b.click("[data-act=jintro]"); b.wait(f"{J}.dataset.section=='intro'"); time.sleep(1); b.click("#jskip"); at(b, "overview")
def tour(b):
    open_(b, "overview"); b.click("[data-act=jtour]")
    for i, s in enumerate(IDS[1:], 2):
        at(b, s); assert f"{i} of 7" in b.text(), s; assert b.js("location.hash") == "#/next/"+s; shot(b, "tour-"+s)
        if s == "delivery": b.click("[data-act=jprev]"); at(b, "student"); b.click("[data-act=jnext]"); at(b, "delivery")
        if s == "ai": b.click("[data-act=jhurry]")
        if s != "impact": b.click("[data-act=jnext]")
    b.click("[data-act=jnext]"); at(b, "overview"); assert b.js("document.querySelector('#jtour').hidden")
    b.click("[data-act=jtour]"); at(b, "customer"); b.click("[data-act=jexit]"); assert b.js("document.querySelector('#jtour').hidden")
    b.click("#jnav a[data-k=impact]"); at(b, "impact"); b.d.back(); at(b, "customer")
def customer(b):
    open_(b, "customer"); idle(b); shot(b, "search"); assert "Vegetarian" in panel(b); b.type("#jpanel input[name=q]", "dosa under 150"); b.click("#jpanel form button"); b.wait("/Under ₹150/.test(document.querySelector('#jbody').innerText)"); idle(b)
    b.click("[data-act=jdemo][data-k=personal]"); idle(b); before = panel(b); b.click("[data-act=jpref][data-v=any]"); b.click("[data-act=jpref][data-v='300']"); time.sleep(.8); idle(b); assert panel(b) != before; shot(b, "personal"); assert cart(b)["user"]["prefs"]["budget"] == 300
    b.click("[data-act=jdemo][data-k=reorder]"); b.click("[data-act=jreorder]"); time.sleep(1); s = cart(b)["cart"]; assert s["count"] == 2, s
    if b.w > 860 and three(b): b.wait("document.querySelector('#jphone iframe').contentWindow.location.hash=='#/cart' && /Protein Dabba/.test(document.querySelector('#jphone iframe').contentDocument.body.innerText)", 8, "the phone to show the same cart")
    b.click("[data-act=jdemo][data-k=both]"); b.click("[data-act=jboth]"); time.sleep(.6)
    if b.js("document.querySelector('#dialog').open"): b.click("#dialog [data-value=yes]")
    b.sees("2 deliveries"); idle(b); shot(b, "both"); assert cart(b)["cart"]["shipments"] == 2
def student(b):
    open_(b, "student"); idle(b); shot(b, "nutrition"); b.click("[data-act=jgoal][data-v=lowcal]"); b.wait("/Calories/.test(document.querySelector('#jbody').innerText)"); idle(b)
    b.click("[data-act=jdemo][data-k=mealpass]"); idle(b); b.click("[data-act=jplan][data-v=month30]"); b.wait("/skip this one/.test(document.querySelector('#jbody').innerText)"); idle(b); shot(b, "pass")
    b.click("[data-act=jdemo][data-k=groups]"); time.sleep(.4); b.click("[data-act=jgroup]"); b.sees("Group total"); idle(b); shot(b, "group")
def delivery(b):
    open_(b, "delivery"); b.sees("Step 2 of 10", 12); b.click("[data-act=jstep][data-i='6']"); b.sees("Riders take position"); time.sleep(2.2); shot(b, "clusters"); b.click("[data-act=jstep][data-i='9']"); b.sees("Orders per rider-hour"); time.sleep(2); shot(b, "effect")
    b.click("[data-act=jview][data-k=try]"); time.sleep(1.8); old = b.js("document.querySelector('#jeff').innerText"); b.js("(e=>{e.value=1.6;e.dispatchEvent(new Event('input',{bubbles:true}));return 1})(document.querySelector('[data-par=demand]'))"); b.wait(f"document.querySelector('#jeff').innerText!={old!r}".replace("\\t", "\\t"), 6)
    old = b.js("document.querySelector('#jeff').innerText"); b.click(".jsw"); b.wait("document.querySelector('#jeff').innerText!="+__import__("json").dumps(old), 6)
    if three(b):
        x, y = (480, 400) if b.w > 860 else (195, 260); time.sleep(1); b.js(f"document.querySelector('#jcv').dispatchEvent(new MouseEvent('click',{{clientX:{x},clientY:{y},bubbles:true}}))"); b.sees("Expected orders", 4)
    b.click("[data-act=jview][data-k=compare]"); b.sees("Full engine"); b.click("[data-act=jscn][data-k=base]"); time.sleep(1.5); shot(b, "compare")
def ai(b):
    open_(b, "ai"); time.sleep(1); b.click("[data-act=jsay]"); b.sees("Shall I add it"); idle(b); shot(b, "ai-find"); b.click("[data-act=jact]", "Add to Swiggy cart"); b.sees("need your permission"); assert cart(b)["cart"]["count"] == 0; idle(b); shot(b, "ai-blocked")
    b.click("[data-act=jact]", "Allow cart access"); b.sees("in your Swiggy cart"); idle(b); shot(b, "ai-cart"); s = cart(b); assert s["cart"]["count"] == 2 and not s["active"]
    b.click("[data-act=jwho][data-v=chatgpt]"); b.sees("Simulated ChatGPT"); time.sleep(.8); b.click("[data-act=jsay]"); b.sees("Shall I add it"); assert not cart(b)["active"]
    b.click("[data-act=jwho][data-v=claude]"); b.wait("/To pay/.test(document.querySelector('#jpanel').innerText)"); b.click("[data-act=jopen]"); b.wait("location.hash=='#/cart' && !document.body.classList.contains('in-journey')"); b.sees("Place order")
def operations(b):
    open_(b, "operations"); time.sleep(4); shot(b, "ops"); a = b.js("+document.querySelector('.jstats b').innerText"); assert a > 0, a; b.click("[data-act=jrun]"); x = b.js("document.querySelector('#oclk').innerText"); time.sleep(1.2); assert x == b.js("document.querySelector('#oclk').innerText")
    b.js("(e=>{e.value=44;e.dispatchEvent(new Event('input'));return 1})(document.querySelector('#orng'))"); time.sleep(.3); assert int(b.js("document.querySelector('.jstats b').innerText")) == 107
    b.click("#jnav a[data-k=impact]"); at(b, "impact"); assert "not Swiggy's dispatch" in panel(b); time.sleep(2); shot(b, "impact"); b.click("[data-act=jpeak][data-k='0']"); b.click("[data-act=jimp][data-k=goal]"); b.sees("Both columns are assumptions"); b.click("[data-act=jimp][data-k=now]"); b.sees("Counted from what you did")
def simple(b):
    b.d.get(BASE+"#/search"); b.js("(localStorage.jflat=1)")
    for s in IDS: open_(b, s); assert not three(b); assert len(panel(b)) > 150, s
    open_(b, "delivery"); shot(b, "simple"); open_(b, "ai"); b.click("[data-act=jsay]"); b.sees("Shall I add it"); customer(b)
def calm(b):
    b.d.execute_cdp_cmd("Emulation.setEmulatedMedia", dict(features=[dict(name="prefers-reduced-motion", value="reduce")])); b.d.get("about:blank"); b.d.get(BASE); at(b, "overview")
    t = time.time(); [(b.click(f"#jnav a[data-k={s}]"), at(b, s)) for s in IDS[1:]]; assert time.time()-t < 20; shot(b, "calm")

ALL = [film, tour, customer, student, delivery, ai, operations, simple, calm]
def run(j):
    f, size = j; b = Browser(*size, gpu="--no-gpu" not in sys.argv); t = time.time(); n = f"{f.__name__} {size[0]}px"
    try:
        f(b); fps = b.js(f"{J}?.dataset.fps||''")
        assert b.js("document.documentElement.scrollWidth<=innerWidth"), "sideways scroll"; er = [e for e in b.errors() if "status of 40" not in e]; assert not er, er; return n, True, f"{time.time()-t:.0f}s {fps and fps+' fps'}"
    except Exception:
        try: b.shot(f"{SHOTS or '/tmp'}/FAIL-{f.__name__}-{size[0]}.png", False)
        except Exception: pass
        return n, False, traceback.format_exc()[-900:]
    finally: b.close()
if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--") and a != SHOTS]
    sizes = [s for s in ((1366, 850), (390, 844)) if not ("--desktop" in sys.argv and s[0] < 600 or "--mobile" in sys.argv and s[0] > 600)]
    with ThreadPoolExecutor(5) as ex: res = list(ex.map(run, [(f, s) for s in sizes for f in ALL if not names or f.__name__ in names]))
    for n, ok, m in res: print("PASS" if ok else "FAIL", n, m)
    sys.exit(not all(r[1] for r in res))
