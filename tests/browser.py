"""Small Selenium helper shared by the browser tests. Needs chromium and chromedriver."""
import json, os, shutil, time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By

BASE = os.environ.get("BASE", "http://localhost:8123/")


class Browser:
    def __init__(s, w=1366, h=850, gpu=False, flags=(), film=False):
        o = webdriver.ChromeOptions(); o.binary_location = shutil.which("chromium") or shutil.which("google-chrome")
        for a in ("--headless=new", "--no-sandbox", "--hide-scrollbars", *(("--use-angle=gl-egl", "--ignore-gpu-blocklist") if gpu else ("--disable-gpu",)), *flags): o.add_argument(a)
        o.set_capability("goog:loggingPrefs", {"browser": "ALL"})
        s.d = webdriver.Chrome(options=o, service=Service(shutil.which("chromedriver"))); s.w, s.h = w, h
        s.d.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", dict(width=w, height=h, deviceScaleFactor=1, mobile=w < 600)); s.d.set_script_timeout(15)
        if not film: s.d.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", dict(source="try{localStorage.setItem('introduction','off')}catch{}"))       # the introduction has its own tests
    def go(s, path): s.d.get("about:blank"); s.d.get(BASE+path); s.wait("document.querySelector('#main')?.children.length && !document.querySelector('[aria-busy]')")
    def hash(s, h): s.js(f"location.hash={json.dumps(h)}"); time.sleep(.25); s.wait("!document.querySelector('[aria-busy]')")
    def js(s, code): return s.d.execute_script("return ("+code+")")
    def wait(s, cond, t=8, msg=None):
        end = time.time()+t
        while time.time() < end:
            try:
                if s.js(cond): return True
            except Exception: pass
            time.sleep(.08)
        raise AssertionError(f"timed out: {msg or cond}\n--- page text ---\n{s.text()[:900]}")
    def text(s): return s.d.find_element(By.TAG_NAME, "body").text
    def sees(s, t, wait=8): s.wait(f"document.body.innerText.toLowerCase().includes({json.dumps(t.lower())})", wait, f"text “{t}”")
    def click(s, css=None, text=None, n=0):
        """A real mouse click on a visible element, so covered or hidden controls fail the test."""
        q = f"""[...document.querySelectorAll({json.dumps(css or 'button,a,summary')})].filter(e=>e.getClientRects().length&&(!{json.dumps(text)}||e.innerText.replace(/\\s+/g,' ').includes({json.dumps(text)})))"""
        s.wait(q+f".length>{n}", msg=f"click {css} {text}")
        s.js(q+f"[{n}].scrollIntoView({{block:'center',inline:'center'}})"); time.sleep(.12); e = s.js(q+f"[{n}]"); e.click(); time.sleep(.2)
    def type(s, css, v): e = s.d.find_element(By.CSS_SELECTOR, css); e.clear(); e.send_keys(v)
    def shot(s, path, full=True):
        a = dict(format="png")
        if full:
            h = s.js("document.documentElement.scrollHeight"); a.update(captureBeyondViewport=True, clip=dict(x=0, y=0, width=s.w, height=min(h, 5000), scale=1))
        import base64; open(path, "wb").write(base64.b64decode(s.d.execute_cdp_cmd("Page.captureScreenshot", a)["data"]))
    def errors(s): return [l["message"] for l in s.d.get_log("browser") if l["level"] in ("SEVERE", "WARNING") and "favicon" not in l["message"]]
    def close(s): s.d.quit()
