#!/usr/bin/env python3
"""End-to-end journeys in real browsers. Start the app first, then:
   BASE=http://localhost:8080/ python3 tests/journeys.py [names] [--desktop | --mobile] [--shots DIR]"""
import sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from browser import Browser, By

SHOTS = sys.argv[sys.argv.index("--shots")+1] if "--shots" in sys.argv else None
def shot(b, n):
    if SHOTS: b.shot(f"{SHOTS}/{n}.png")
total = "[...document.querySelectorAll('.bl.tot .num')].pop().innerText"


def a_frictionless(b):
    b.go("#/"); b.sees("Your usuals"); b.sees("Picked for you"); b.type(".sbox input", "pan"); b.sees("Paneer Tikka Roll"); shot(b, "A0-suggest")
    b.type(".sbox input", "Filling veg meal under ₹200"); b.click(".sbox button"); b.sees("Understood as"); b.sees("Combinations that fit"); n = b.js("document.querySelector('.sechd h2').innerText")
    b.click(".chip.flat", "Under ₹200"); time.sleep(.5); assert not b.js("[...document.querySelectorAll('.chip.flat')].some(c=>c.innerText.includes('Under ₹200'))"), n
    b.click(".dish .plus1", n=1); b.wait("document.querySelector('.badge')?.innerText=='1'"); b.click("#cartbar a"); b.sees("Goes well with this"); shot(b, "A1-cart"); assert b.js("document.querySelector('#cart .step').offsetWidth") < 130, "stepper covers the dish name"
    b.click("[data-act=cadd]", n=0); time.sleep(.5); b.hash("#/instamart"); b.click("#prods .plus1", n=2); b.hash("#/cart"); b.sees("This is two deliveries")
    b.click(".chip", "Card"); t = b.js(total); b.click("[data-act=place]"); b.sees("Order placed"); assert t in b.text() or t[1:] in b.text().replace(",", ""), t

def a_tracking(b):
    b.go("#/restaurant/r11"); b.click(".menuitem .plus1", n=0); b.hash("#/cart"); b.click("[data-act=place]"); b.sees("Order placed")
    b.click("[data-act=delay]"); b.sees("The kitchen needs 6 more minutes"); shot(b, "A2-track"); b.click(".seg button", "60×"); b.sees("Picked up", 60); shot(b, "A3-ride"); b.sees("How was it?", 60); b.click("[data-act=rate]", "5"); b.sees("Thanks for rating")

def a_reorder(b):
    b.go("#/"); n = b.js("[...document.querySelectorAll('[data-act=reorder]')].filter(e=>e.getClientRects().length).findIndex(e=>{let p=e;while(p.parentElement.querySelectorAll('[data-act=reorder]').length==1)p=p.parentElement;return p.innerText.includes('Protein Dabba')})"); assert n >= 0, "the usual dinner isn't offered"
    b.click("[data-act=reorder]", n=n); b.sees("Your cart"); b.sees("Protein Dabba"); b.click("[data-act=cq][aria-label^='Add one more']"); b.sees("2"); b.click("[data-act=coupon]") if b.js("!!document.querySelector('details[open] [data-act=coupon]')") else None
    b.click("[data-act=place]"); b.sees("Order placed")
    b.hash("#/restaurant/r1"); b.click(".menuitem .plus1", n=1); b.sees("Ghee roast"); b.click(".choice", "Ghee roast"); b.sees("Add for ₹95"); b.click("#optbtn"); b.sees("Added to your cart")
    b.hash("#/restaurant/r4"); b.click(".menuitem .plus1", n=1); b.sees("Replace your cart?"); b.click("#dialog button", "Keep my cart"); assert b.js("document.querySelector('.badge').innerText") == "1"

def b_nutrition(b):
    b.go("#/nutrition"); b.sees("High protein"); b.click(".chip", "Lower calorie"); b.sees("kcal with"); b.click(".chip", "High protein"); time.sleep(.6); b.click("[data-act=cmp]", n=0); b.click("[data-act=cmp]", n=1); b.sees("Price per 10 g protein"); shot(b, "B-nutrition"); b.click("#nres .plus1", n=1); b.wait("document.querySelector('.badge')")

def c_mealpass(b):
    b.go("#/pass"); b.click("[data-act=planopen]", n=1); b.sees("Unused credits expire"); b.click("#dialog button", "Start for"); b.sees("of 15 meals left"); b.hash("#/restaurant/r2"); b.click(".menuitem .plus1", n=2); b.hash("#/cart"); b.click(".sw"); b.sees("Meal Pass credit"); b.click("[data-act=place]"); b.sees("Order placed"); b.hash("#/pass"); b.sees("covered"); assert "14" in b.js("document.querySelector('.passcard').innerText"); shot(b, "C-pass"); b.click("[data-act=passcancel]"); b.click("#dialog button", "Cancel pass"); b.sees("Past passes")

def d_group(b):
    f = Browser(390, 844)
    try:
        b.go("#/groups"); b.type("[name=name]", "Quiz <b>club</b>"); b.type("[name=host]", "Host"); b.click(".opt", "Club or society"); b.click("form button", "Create group"); b.sees("Invite people"); assert not b.js("!!document.querySelector('h1 b')"), "HTML in names must be escaped"
        code = b.js("document.querySelector('.code').innerText"); f.go("#/g/"+code); f.type("[name=name]", "Asha"); f.click("form button", "Join"); f.sees("Add your food"); f.click("[data-act=gq]", n=0); f.click("button", "I'm done choosing"); b.sees("Asha"); b.sees("1 ready"); b.click("button", "Add simulated friends"); b.sees("Meera"); b.click("[data-act=gq]", n=2)
        b.sees("Free delivery for"); shot(b, "D-group"); shot(f, "D-group-friend"); b.click("[data-act=gfinal]"); b.sees("Your cart"); f.sees("The basket is locked"); b.click("[data-act=place]"); b.sees("Order placed"); f.sees("This order is on its way"); er = f.errors(); assert not er, er
    finally: f.close()

def e_slots(b):
    b.go("#/restaurant/r5"); b.click(".menuitem .plus1", n=1); b.hash("#/cart"); b.click("[data-act=mode][data-mode=slot]"); b.sees("left"); b.click("[data-act=mode][data-mode=pool]"); b.sees("Shared-delivery saving"); b.click("summary", "How is this saving"); b.sees("chance of a match"); shot(b, "E-slots"); b.click("[data-act=slot]:not([aria-disabled=true])", n=1 if b.w < 600 else 2); time.sleep(.3); b.click("[data-act=place]"); b.sees("The kitchen starts in about"); b.click("[data-act=skiplead]"); b.sees("Simulate a kitchen delay"); b.wait("!document.querySelector('h1').innerText.includes('Scheduled')")

def f_ops(b):
    b.go("#/ops"); b.sees("Before and after")
    for i, t in enumerate(["split into", "came in during", "busiest", "held-out day", "clusters of roughly", "Before anyone moves", "rider", "matched to riders", "share", "Every valid stop", "Same orders"]):
        b.click(f"[data-act=ostep][data-i='{i}']"); b.wait(f"document.querySelector('#say').innerText.includes({t!r})", msg=f"step {i} {t}")
        if i in (1, 4, 6, 8, 9): shot(b, f"F{i}")
    b.js("document.querySelectorAll('.hex')[20].dispatchEvent(new MouseEvent('click',{bubbles:true}))"); b.sees("Orders its riders can take"); before = b.js("document.querySelector('.bars').innerText")
    b.d.execute_script("const r=document.querySelector('input[data-k=riders]');r.value=20;r.dispatchEvent(new Event('change',{bubbles:true}))"); b.wait(f"document.querySelector('.bars').innerText!=={before!r}"); b.click("[data-act=olay]", "Rider shortages"); b.click(".sw", "Allow shared trips"); time.sleep(.6); b.click("[data-act=ostep][data-i='8']"); b.sees("Batching is switched off"); b.click("[data-act=ores]", "Large"); time.sleep(.5); b.click("#playb"); time.sleep(.4); b.click("#playb")

def g_ai(b):
    for who in ("chatgpt", "claude"):
        b.go("#/connect"); b.click(f"[data-act=cwho][data-k={who}]"); b.click("[data-act=cconnect]"); b.click("#dialog button", "Connect"); b.sees("Simulated conversation"); b.type("#cform input", "I have ₹300. Find a filling vegetarian dinner with a beverage."); b.click("#cform button"); b.sees("My pick is"); shot(b, f"G-{who}")
        b.click("[data-act=cact]", "Add to Swiggy cart"); b.sees("I need your permission"); b.click("[data-act=cact]", "Allow cart access"); b.sees("in your Swiggy cart", 10); b.click(".msg a", "Review and check out"); b.sees("Place order"); b.click("[data-act=place]"); b.sees("Order placed")
    b.go("#/connect"); b.click("[data-act=cwho][data-k=claude]"); b.click("summary", "Use the real Claude"); b.click("[data-act=ctoken]"); b.sees("claude mcp add"); b.click("[data-act=cdis]"); b.click("#dialog button", "Disconnect"); b.sees("Order from Claude")

def h_modify(b):
    b.go("#/restaurant/r11"); b.click(".menuitem .plus1", n=0); b.hash("#/cart"); b.click("[data-act=place]"); b.sees("Order placed"); b.click(".seg button", "Pause"); b.hash("#/connect"); b.click("[data-act=csay]", "I forgot to add a cold coffee"); b.sees("Nothing changes until you confirm"); shot(b, "H-modify"); b.click("[data-act=cact]", "Confirm and pay"); b.sees("Added 1 × Cold Coffee"); b.click(".msg a", "Track order"); b.sees("Cold Coffee"); b.click("[data-act=modopen]"); b.click("[data-act=modpick]", n=0); b.sees("Extra to pay"); b.click("#dialog button", "Leave it")
    b.click(".seg button", "60×"); b.sees("Your food has already been picked up", 45); b.hash("#/connect"); b.type("#cform input", "Add a cold coffee to my current order"); b.click("#cform button"); b.sees("I can't change that order"); b.click("[data-act=cact]", "Add Cold Coffee Bottle"); b.sees("separate Instamart delivery")

def i_account(b):
    b.go("#/account"); b.click("[data-act=pset]", "Everything"); b.click("[data-act=ptog]", "Biryani"); b.click(".sw"); b.hash("#/"); b.sees("Based on your saved tastes only"); assert "Your usuals" not in b.text(); b.click("[data-act=address]"); b.click(".opt", "Library"); b.sees("Restaurants near HSR Layout"); b.click("[data-act=address]"); b.click("summary", "Add another"); b.type("[name=label]", "Hostel"); b.type("[name=line]", "Block C"); b.click("form button", "Save and deliver"); b.wait("document.querySelector('.loc').innerText.includes('Hostel')"); b.click("[data-act=rf]", "Pure veg"); b.hash("#/g/ZZZZZZ"); b.sees("doesn't match an open group"); b.hash("#/impact"); b.sees("Customer targets, hypothetical"); b.click("[data-act=ipart]", "Quiet afternoon"); b.sees("slower")

def j_handover(b):
    b.go("#/restaurant/r11"); b.click(".menuitem .plus1", n=0); b.hash("#/cart"); b.sees("Deliver to Room"); t = b.js(total); b.click("[data-act=handover][data-v=hub]"); b.sees("Collect at Hostel Gate counter"); assert b.js(total) == t; shot(b, "J0-cart")
    b.click("[data-act=place]"); b.sees("Your one-time code appears here"); assert not b.js("!!document.querySelector('.otp')"); b.click(".seg button", "60×"); b.sees("Ready to collect", 60); shot(b, "J1-code"); code = b.js("document.querySelector('.otp .code').innerText")
    b.type(".otp input", "0000"); b.click(".otp .btn"); b.sees("doesn't match"); b.type(".otp input", code); b.click(".otp .btn"); b.sees("Collected from Hostel Gate counter"); b.sees("How was it?"); shot(b, "J2-done")

def k_dinner_and_groceries(b):
    b.go("#/connect"); b.type("#cform input", "I need dinner under ₹200 and some groceries for tonight."); b.click("#cform button"); b.sees("two separate deliveries", 10); shot(b, "K0-ask"); b.click("[data-act=cact]", "Add both to my cart"); b.sees("in your Swiggy cart", 10); b.click(".msg a", "Review and check out"); b.sees("This is two deliveries"); b.sees("Place order")

ALL = [j_handover, k_dinner_and_groceries, a_frictionless, a_tracking, a_reorder, b_nutrition, c_mealpass, d_group, e_slots, f_ops, g_ai, h_modify, i_account]
def run(j):
    f, size = j; b = Browser(*size); t = time.time(); n = f"{f.__name__} {size[0]}px"
    try:
        f(b); er = [e for e in b.errors() if "status of 40" not in e]; assert not er, er; return n, True, f"{time.time()-t:.0f}s"
    except Exception as e:
        try: b.shot(f"{SHOTS or '/tmp'}/FAIL-{f.__name__}-{size[0]}.png", False)
        except Exception: pass
        return n, False, traceback.format_exc()[-1500:]
    finally: b.close()

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--") and a != SHOTS]
    sizes = [s for s in ((1366, 850), (390, 844)) if not ("--desktop" in sys.argv and s[0] < 600 or "--mobile" in sys.argv and s[0] > 600)]; js = [(f, s) for s in sizes for f in ALL if not names or any(n in f.__name__ for n in names)]
    with ThreadPoolExecutor(7) as ex: res = list(ex.map(run, js))
    for n, ok, m in res: print("PASS" if ok else "FAIL", n, m)
    sys.exit(not all(r[1] for r in res))
