#!/usr/bin/env python3
"""The introduction, in real browsers. Start the app first, then:
   BASE=http://localhost:8080/ python3 tests/film.py [names]"""
import sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from browser import Browser, BASE

SAY = {1: ["Making student ordering effortless and delivery fulfilment intelligent."], 2: ["The order stops at the gate", "Campus is a long way from the kitchens", "The app makes simple needs feel like work", "Why it happens"],
       3: ["A simpler student experience, supported by smarter fulfilment", "A student-first screen", "Smart ordering and discovery", "Food and Instamart together", "Nutrition and meal planning", "Meal Pass", "Group and club ordering", "Scheduled slots and pooling", "Campus handover with a code", "AI-assisted ordering", "Intelligent delivery allocation"],
       4: ["Personalised home page", "One-tap reorder", "Smart search", "Affordable meals", "Food and groceries", "Nutrition", "Unified basket", "Simple checkout", "Order tracking"], 5: ["Meal Pass", "Group ordering", "Nutrition", "Unified cart", "Scheduled slots"],
       6: ["Customer orders", "Demand aggregation", "Delivery clustering", "Rider allocation", "Optimised fulfilment", "fund student discounts"], 7: ["Works here", "Tested", "Simulated", "Not connected", "could use the same authorised tools"], 8: ["What the student sees", "What happens behind it", "Each side makes the other better"],
       9: ["Less navigation friction", "Improved meal planning", "Potentially higher ordering frequency", "Better access to underserved campuses", "not measured results"], 10: ["This is Swiggy Next.", "powered by intelligent fulfilment"]}
flat = lambda s: " ".join(s.split()).lower()
def start(b, path=""): b.d.get(BASE+path); b.wait("!!window.film&&film.scene==1", 20)
def gone(b): b.wait("!document.querySelector('.fm')", 15); b.sees("Your usuals"); assert not b.js("[...document.body.children].some(e=>e.inert)"), "the app is still locked"

def plays_through(b):
    """Untouched, it runs all ten scenes in order and lands in the working app. Sped up."""
    start(b); assert b.js("film.playing") and b.js("document.querySelector('#main').inert"); b.d.execute_script("film.rate=5"); seen = []; said = {i: "" for i in SAY}; end = time.time()+60
    while b.js("!!document.querySelector('.fm')") and time.time() < end:
        r = b.js("window.film.scene?[film.scene,document.querySelector('.fm-stage').innerText]:null")
        if r:
            if r[0] not in seen: seen.append(r[0])
            said[r[0]] += " "+flat(r[1])
    assert seen == list(range(1, 11)), seen; gone(b); assert b.js("scrollY") == 0 and b.js("document.querySelector('.hero').getBoundingClientRect().height") > 100
    b.type(".sbox input", "dosa"); b.click(".sbox button"); b.sees("Masala Dosa"); b.hash("#/instamart"); b.hash("#/"); assert not b.js("!!document.querySelector('.fm')"), "replayed on navigation"
    b.d.execute_script("localStorage.setItem('introduction','seen')")   # left behind by an earlier version
    for load in (b.d.refresh, lambda: (b.d.switch_to.new_window("tab"), b.d.get(BASE))): load(); b.wait("!!window.film&&film.scene==1&&film.playing", 20); b.click(".fm-x"); gone(b); time.sleep(.6); assert not b.js("!!document.querySelector('.fm')"), "played twice"
    b.click("[data-act=film]", "Watch the introduction"); b.wait("film.scene==1&&film.playing"); b.click(".fm-x"); gone(b)

def controls(b):
    start(b); time.sleep(.8); b.click("[data-act=fplay]"); t = b.js("film.t"); time.sleep(.5); assert b.js("film.t") == t > 0, "pause doesn't hold"; b.sees("Resume")
    b.click("[data-act=fplay]"); time.sleep(.5); assert b.js("film.t") > t; b.sees("Pause"); b.d.execute_script("film.rate=.05;film.show(1,100)"); b.click("[data-act=fplay]"); b.click("[data-act=fnext]"); assert b.js("film.scene") == 2 and b.js("film.playing"); b.click("[data-act=fnext]"); b.click("[data-act=fprev]"); assert b.js("film.scene") == 2
    b.click(".fm-seg button", n=6); assert b.js("film.scene") == 7; b.click("[data-act=fplay]"); b.click("[data-act=fnext]"); assert b.js("film.scene") == 8 and not b.js("film.playing"); assert len(flat(b.js("document.querySelector('.fm-stage').innerText"))) > 40, "blank while paused"
    b.click("[data-act=fspeed]"); b.sees("1.5×"); b.click("[data-act=freplay]"); assert b.js("film.scene") == 1 and b.js("film.playing")
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.common.action_chains import ActionChains as A
    k = lambda x: (b.d.execute_script("document.querySelector('.fm').focus()"), A(b.d).send_keys(x).perform(), time.sleep(.15)); k(Keys.ARROW_RIGHT); assert b.js("film.scene") == 2; k(Keys.SPACE); assert not b.js("film.playing"); k(Keys.ARROW_LEFT); assert b.js("film.scene") == 1; k(Keys.ESCAPE); gone(b)
    b.go("#/cart"); assert not b.js("!!document.querySelector('.fm')")

def content(b):
    """Every point of the story appears, stays inside the frame and is readable at each settled moment."""
    start(b); 
    for i in SAY:
        b.js(f"film.show({i},0)"); d = b.js("film.dur"); said = ""
        for n in range(1, int(d/700)+1):
            t = min(d-50, n*700); b.js(f"film.show({i},{t})"); said += " "+flat(b.js("document.querySelector('.fm-scene:last-child').innerText"))
            if n % 3 == 0:
                bad = b.js("""(()=>{const s=document.querySelector('.fm-stage').getBoundingClientRect(),v=document.querySelector('.fm-scene:last-child .fm-vis')?.getBoundingClientRect();return [...document.querySelectorAll('.fm-scene:last-child .fm-p:not(.gone):not(.past) :is(h2,.fm-d,.fm-why,li),.fm-win2 li,.fm-foot,.fm-open>*')].filter(e=>e.checkVisibility({visibilityProperty:true})).map(e=>[e.innerText.slice(0,40),e.getBoundingClientRect()]).filter(([,r])=>r.bottom>s.bottom+36||r.top<s.top-40||r.right>innerWidth+1||(v&&innerWidth<821&&r.top<v.bottom-36)).map(x=>x[0])})()""")
                assert not bad, (i, t, bad)
        for x in SAY[i]: assert flat(x) in said, (i, x)
    assert b.js("innerWidth") == b.w and b.js("document.documentElement.scrollWidth") <= b.w, "wider than the screen"
    assert not b.js("[...document.querySelectorAll('.fm-top>*,.fm-ctl>*')].filter(e=>e.offsetWidth&&e.getBoundingClientRect().right>innerWidth).length"), "a control is cut off"

def calm(b):
    """Reduced motion: nothing moves by itself. Next walks through still pictures to the end."""
    start(b); t = b.js("film.t"); time.sleep(.6); assert b.js("film.t") == t and not b.js("film.playing"); b.sees("Making student ordering effortless"); seen = []; n = 0
    while b.js("!!document.querySelector('.fm')") and n < 70: seen.append(b.js("film.scene")); b.js("document.querySelector('[data-act=fnext]').click()"); time.sleep(.06); n += 1
    assert sorted(set(seen)) == list(range(1, 11)) and n > 35, (n, seen); gone(b)

def music(b):
    """The soundtrack follows the film. Needs a server whose audio folder holds a track. Blocked at first, as in a normal browser."""
    m = lambda k: b.js("film.music."+k); b.d.get(BASE); time.sleep(3); b.wait("film.scene>=1&&film.music?.state=='blocked'"); assert b.js("film.playing") and m("paused"), "a blocked track must not stop the film"
    b.click(".fm-now" if b.w > 820 else ".fm-note"); b.wait("film.music.state=='on'&&film.music.volume>.55&&film.music.time>.3"); assert not b.js("[...document.querySelectorAll('.fm-top>*')].filter(e=>e.offsetWidth&&e.getBoundingClientRect().right>innerWidth).length"); b.shot(f"/tmp/film-music-{b.w}.png", False)
    b.click("[data-act=fplay]"); b.wait("film.music.paused"); t = m("time"); time.sleep(.4); assert m("time") == t; b.click("[data-act=fplay]"); b.wait("!film.music.paused&&film.music.time>"+str(t))
    b.js("film.show(1,0)"); b.d.execute_script("film.rate=.05"); b.click("[data-act=fplay]"); t = m("time"); b.click("[data-act=freplay]"); assert m("time") < max(1.2, t), "replay restarts it"
    b.d.execute_script("const p=HTMLMediaElement.prototype,o=p.play;p.play=function(){window.aud=this;return o.call(this)}"); b.click("[data-act=fplay]"); b.click("[data-act=fplay]"); b.wait("window.aud&&!aud.paused"); b.d.execute_script("aud.currentTime=aud.duration-.4"); b.wait("aud.ended"); time.sleep(.5)
    b.click("[data-act=fplay]"); b.click("[data-act=fplay]"); time.sleep(.6); assert b.js("film.playing") and b.js("aud.ended"), "the track repeated"; b.click("[data-act=freplay]"); b.wait("!film.music.paused&&film.music.time<5")
    b.click(".fm-snd"); b.wait("film.music.state=='off'&&film.music.paused"); assert b.js("film.playing"); b.d.refresh(); b.wait("window.film?.scene==1"); time.sleep(.5); assert m("state") != "off", "sound must be on by default"
    b.click(".fm-now" if b.w > 820 else ".fm-note"); b.wait("!film.music.paused&&film.music.volume>.55"); b.d.execute_script("const p=HTMLMediaElement.prototype,o=p.pause;window.stopped=0;p.pause=function(){stopped++;return o.call(this)}"); b.click(".fm-x"); gone(b); b.wait("stopped>0")

def smooth(b):
    """Real time on the graphics card: frame rate while the busiest scenes play."""
    start(b); out = []
    for i, t in ((1, 2000), (2, 11500), (3, 20000), (4, 9000), (6, 10000), (6, 19800), (8, 11500), (10, 700)):
        b.js(f"film.show({i},{t})"); b.click("[data-act=fplay]"); b.d.execute_script("window.fs=[];let l=performance.now();const f=n=>{fs.push(n-l);l=n;requestAnimationFrame(f)};requestAnimationFrame(f)") if not out else b.d.execute_script("fs.length=0")
        time.sleep(1.3); out.append((i, *b.js("(()=>{const x=fs.slice(3).sort((a,b)=>a-b);return [Math.round(1000*x.length/x.reduce((a,b)=>a+b,0)),Math.round(x[Math.floor(x.length*.95)])]})()"))); b.click("[data-act=fplay]")
    b.note = "scene, fps, slow frame ms: "+str(out); assert min(o[1] for o in out) >= 30, out

ALL = [(plays_through, 1366, 768), (plays_through, 390, 844), (controls, 1366, 768), (controls, 390, 844), (content, 1366, 768), (content, 1280, 640), (content, 390, 844), (content, 360, 660), (calm, 1366, 768), (calm, 390, 844), (music, 1366, 768), (music, 360, 660)]
def run(j):
    f, w, h = j; b = Browser(w, h, gpu=f is smooth, flags=("--force-prefers-reduced-motion",) if f is calm else ("--autoplay-policy=document-user-activation-required",) if f is music else (), film=True); t = time.time(); n = f"{f.__name__} {w}×{h}"; b.note = ""
    try: f(b); er = [e for e in b.errors() if "status of 40" not in e]; assert not er, er; return n, True, f"{time.time()-t:.0f}s {b.note}"
    except Exception:
        try: b.shot(f"/tmp/FAIL-film-{f.__name__}-{w}.png", False)
        except Exception: pass
        return n, False, traceback.format_exc()[-1200:]
    finally: b.close()

if __name__ == "__main__":
    names = sys.argv[1:]; js = [j for j in ALL if not names or any(n in j[0].__name__ for n in names)]
    with ThreadPoolExecutor(7) as ex: res = list(ex.map(run, sorted(js, key=lambda j: j[0] is not content)))
    if not names or "smooth" in names: res += [run((smooth, 1366, 768)), run((smooth, 390, 844))]     # alone, so other browsers don't slow it down
    for n, ok, m in res: print("PASS" if ok else "FAIL", n, m)
    sys.exit(not all(r[1] for r in res))
