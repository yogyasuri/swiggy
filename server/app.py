"""HTTP layer: JSON API, MCP endpoints and static files. Standard library only."""
import gzip, json, mimetypes, os, re, traceback, urllib.parse
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from . import assistant, config as C, core, discover, film, fulfil, impact, mcp, ops, orders, social
from .core import AppError, as_int, track
from .catalog import RESTAURANTS, ITEMS, IM, CUISINES

WEB = (Path(__file__).resolve().parent.parent/"web").resolve()
AUDIO = Path(os.environ.get("AUDIO_DIR") or WEB.parent/"audio").resolve()          # drop one track here and the introduction plays it
SOUND = {".mp3":"audio/mpeg",".m4a":"audio/mp4",".aac":"audio/aac",".ogg":"audio/ogg",".opus":"audio/ogg",".wav":"audio/wav",".flac":"audio/flac",".webm":"audio/webm"}
ROUTES = []


def track_url():
    """The newest audio file in the folder, or None."""
    fs = [f for f in AUDIO.iterdir() if f.is_file() and f.suffix.lower() in SOUND and not f.name.startswith(".") and f.stat().st_size] if AUDIO.is_dir() else []
    if not fs: return None
    f = max(fs, key=lambda f: f.stat().st_mtime_ns); return f"audio/{urllib.parse.quote(f.name)}?v={f.stat().st_mtime_ns}"


def route(method, path):
    rx = re.compile("^"+re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", path)+"$")
    return lambda f: ROUTES.append((method, rx, f)) or f


def state(u):
    q = core.quote(u); act = orders.active(u)
    return dict(user=dict(name=u["name"], prefs=u["prefs"], addresses=[dict(a, hub=core.hub(a)) for a in u["addresses"]], address_id=u["address_id"], instructions=u["instructions"], payment=u["payment"], stamps=u["stamps"], stamps_goal=C.STAMPS_FOR_REWARD, reward=C.STAMP_REWARD, mealpass=u["mealpass"]),
                cart=q, active=[dict(id=o["id"], restaurant=o["restaurant"], live=orders.live(u, o)) for o in act], cuisines=CUISINES, areas=list(C.AREAS))


# ---- discovery
@route("GET", "/api/state")
def _(u, b, q): return state(u)

@route("GET", "/api/film")
def _(u, b, q): return dict(film.script(), music=track_url())

@route("GET", "/api/home")
def _(u, b, q):
    return dict(usuals=discover.usuals(u), picks=discover.recommend(u, 8), meal=discover.meal_now(), im=[IM[i] for i in ("im14","im9","im24","im20","im2","im22","im19","im25")], restaurants=[core.rest_view(u, r) for r in RESTAURANTS.values()])

@route("GET", "/api/budget")
def _(u, b, q): return discover.by_budget(u, as_int(q.get("cap", 150), 50, 1000, "budget"))

@route("GET", "/api/suggest")
def _(u, b, q): return discover.suggest(u, q.get("q", "")[:80])

@route("GET", "/api/search")
def _(u, b, q):
    f = {k: v for k, v in dict(sort=q.get("sort"), diet=q.get("diet"), time=int(q["time"]) if q.get("time", "").isdigit() else None, rating=4.3 if q.get("rating") else None, budget=int(q["budget"]) if q.get("budget", "").isdigit() else None).items() if v}
    return discover.search(u, q.get("q", "")[:200], tuple(filter(None, q.get("drop", "").split(","))), f)

@route("GET", "/api/restaurant/<rid>")
def _(u, b, q, rid):
    r = RESTAURANTS.get(rid)
    if not r: raise AppError("We couldn't find that restaurant.", 404)
    p = discover.profile(u); its = [dict(i, payable=core.payable(u, [(i["id"], 1)]), ordered=len(p["times"].get(i["id"], []))) for i in ITEMS.values() if i["rid"] == rid]
    return dict(restaurant=core.rest_view(u, r), items=its, cats=list(dict.fromkeys(i["category"] for i in its)))

@route("GET", "/api/instamart")
def _(u, b, q):
    h = {}
    for o in u["orders"]:
        for l in o["im_lines"]: h[l["id"]] = h.get(l["id"], 0)+1
    return dict(products=list(IM.values()), eta=core.im_eta(u), usuals=[dict(IM[k], times=v) for k, v in sorted(h.items(), key=lambda x: -x[1])], fee=C.IM_DELIVERY, free_over=C.IM_FREE_OVER)

@route("GET", "/api/nutrition")
def _(u, b, q):
    goal = q.get("goal", "protein"); diet = q.get("diet") or None
    if goal not in ("protein","lowcal","balanced","filling"): raise AppError("Unknown goal.")
    if diet and diet not in ("veg","egg","any"): raise AppError("Unknown diet.")
    track(u, "nutrition_views"); return discover.nutrition(u, goal, as_int(q.get("cap", 250), 50, 1000, "budget"), diet, as_int(q["kcal"], 100, 2000, "limit") if q.get("kcal") else None)

@route("GET", "/api/complements")
def _(u, b, q): return dict(items=discover.complements(u))

@route("POST", "/api/dismiss")
def _(u, b, q): u["dismissed"] = [str(b.get("id"))[:20]]+u["dismissed"][:50]; return state(u)

# ---- profile
@route("POST", "/api/prefs")
def _(u, b, q):
    p = u["prefs"]; opt = {"diet": ("veg","egg","any"), "goal": ("none","protein","lowcal","balanced")}
    for k, ok in opt.items():
        if k in b:
            if b[k] not in ok: raise AppError("Unknown preference.")
            p[k] = b[k]
    if "budget" in b: p["budget"] = as_int(b["budget"], 50, 1000, "budget")
    if "cuisines" in b: p["cuisines"] = [c for c in CUISINES if c in b["cuisines"]]
    if "order_times" in b: p["order_times"] = [t for t in ("breakfast","lunch","snack","dinner") if t in b["order_times"]]
    if "personalise" in b: p["personalise"] = bool(b["personalise"])
    if b.get("toggle_fav") in RESTAURANTS: f = p["fav_restaurants"]; f.remove(b["toggle_fav"]) if b["toggle_fav"] in f else f.append(b["toggle_fav"])
    if "instructions" in b: u["instructions"] = str(b["instructions"])[:120]
    if b.get("payment") in ("UPI","Card","Pay on delivery"): u["payment"] = b["payment"]
    if "name" in b: u["name"] = social.text(b["name"], 30, "your name")
    if b.get("clear_history"): u["orders"] = [o for o in u["orders"] if not o.get("history")]; u["searches"] = []; u["dismissed"] = []
    return state(u)

@route("POST", "/api/address")
def _(u, b, q):
    if b.get("select"):
        if not any(a["id"] == b["select"] for a in u["addresses"]): raise AppError("We couldn't find that address.", 404)
        u["address_id"] = b["select"]
    else:
        if b.get("area") not in C.AREAS: raise AppError("Pick an area we deliver to.")
        if len(u["addresses"]) >= 10: raise AppError("You can save up to 10 addresses.")
        la, ln = C.AREAS[b["area"]]; i = f"a{len(u['addresses'])+1}"
        u["addresses"].append(dict(id=i, label=social.text(b.get("label"), 20, "a label"), area=b["area"], line=social.text(b.get("line"), 80, "the address"), lat=la, lng=ln)); u["address_id"] = i
    d = u["cart"]["delivery"]
    if d["mode"] == "pool" or d["slot"]: u["cart"]["delivery"] = dict(mode="now", slot=None)          # slots depend on the area
    return state(u)

# ---- cart
@route("POST", "/api/cart/add")
def _(u, b, q): core.add_item(u, b.get("id"), b.get("qty", 1), b.get("opts"), bool(b.get("replace"))); return state(u)

@route("POST", "/api/cart/combo")
def _(u, b, q):
    its = b.get("items") or []
    if not isinstance(its, list) or not 0 < len(its) <= 10 or len({ITEMS.get(x.get("id"), {}).get("rid") for x in its}) != 1: raise AppError("That combination isn't available any more.")
    for n, x in enumerate(its): core.add_item(u, x["id"], x.get("qty", 1), None, bool(b.get("replace")) and n == 0)
    return state(u)

@route("POST", "/api/cart/line")
def _(u, b, q): core.set_line(u, b.get("key"), b.get("qty")); return state(u)

@route("POST", "/api/cart/im")
def _(u, b, q): core.set_im(u, b.get("id"), b.get("qty")); return state(u)

@route("POST", "/api/cart/options")
def _(u, b, q):
    c = u["cart"]
    if "coupon" in b:
        ok = ["auto","none"]+([o["code"] for o in RESTAURANTS[c["rid"]]["offers"]] if c["rid"] else [])
        if b["coupon"] not in ok: raise AppError("That offer doesn't apply to this restaurant.")
        c["coupon"] = b["coupon"]
    for k in ("use_pass","use_reward"):
        if k in b: c[k] = bool(b[k])
    if "handover" in b:
        if b["handover"] not in ("door", "hub"): raise AppError("Choose your door or the campus counter.")
        if b["handover"] == "hub" and not core.hub(core.address(u)): raise AppError("This address has no campus counter yet, so we'll bring it to your door.")
        c["handover"] = b["handover"]
    if "mode" in b: fulfil.choose(u, b["mode"], b.get("slot"))
    return state(u)

@route("POST", "/api/cart/clear")
def _(u, b, q): u["cart"] = core.empty_cart(); return state(u)

@route("GET", "/api/slots")
def _(u, b, q): return dict(slots=fulfil.slots(u, u["cart"]["rid"]), share=round(C.POOL_CUSTOMER_SHARE*100))

# ---- orders
@route("POST", "/api/order")
def _(u, b, q):
    o = orders.place(u, b.get("confirm"))
    if o["group"] in social.GROUPS: social.GROUPS[o["group"]]["order"] = o["id"]
    if isinstance(b.get("taps"), int) and isinstance(b.get("seconds"), int): u.setdefault("runs", []).append(dict(taps=min(999, max(0, b["taps"])), seconds=min(99999, max(0, b["seconds"])), items=len(o["lines"])+len(o["im_lines"])))
    return dict(order=orders.view(u, o), state=state(u))

@route("GET", "/api/orders")
def _(u, b, q): return dict(orders=[orders.view(u, o) for o in u["orders"]])

@route("GET", "/api/order/<oid>")
def _(u, b, q, oid): return orders.view(u, orders.find(u, oid))

@route("POST", "/api/order/<oid>/<what>")
def _(u, b, q, oid, what):
    o = orders.find(u, oid)
    if what == "reorder": r = orders.reorder(u, oid, bool(b.get("replace"))); return dict(r, state=state(u))
    if what == "confirm": return orders.view(u, orders.confirm_add(u, b.get("proposal"), b.get("confirm")))
    if o.get("history"): raise AppError("That order has already been delivered.")
    if what == "clock":
        if b.get("speed") not in (None, 0, 1, 20, 60): raise AppError("Unknown speed.")
        orders.set_clock(o, b.get("speed"), max(0, orders.live(u, o).get("lead_left", 0)) if b.get("skip") else None)
    elif what == "delay": orders.add_delay(u, o)
    elif what == "propose": return orders.propose_add(u, oid, b.get("id"), b.get("qty", 1))
    elif what == "collect": orders.collect(u, o, b.get("code"))
    elif what == "rate": o["rated"] = as_int(b.get("stars"), 1, 5, "rating")
    else: raise AppError("Unknown action.", 404)
    return orders.view(u, o)

# ---- meal pass and groups
@route("GET", "/api/pass")
def _(u, b, q): return social.plans(u)

@route("POST", "/api/pass/<what>")
def _(u, b, q, what):
    if what == "activate": social.activate(u, b.get("plan"), b.get("confirm"))
    elif what == "cancel": return dict(social.plans(u), **social.cancel(u), active=None)
    else: raise AppError("Unknown action.", 404)
    return social.plans(u)

@route("GET", "/api/groups")
def _(u, b, q): return dict(groups=[social.view(u, social.GROUPS[c]) for c in u["group_codes"] if c in social.GROUPS], restaurants=[core.rest_view(u, r) for r in RESTAURANTS.values() if r["open"]])

@route("POST", "/api/groups")
def _(u, b, q): return social.view(u, social.create(u, b.get("name"), b.get("kind"), b.get("rid"), b.get("budget"), b.get("host")))

@route("GET", "/api/group/<code>")
def _(u, b, q, code):
    g = social.get(code); v = social.view(u, g); return dict(v, menu=[i for i in ITEMS.values() if i["rid"] == g["rid"]])

@route("POST", "/api/group/<code>/<what>")
def _(u, b, q, code, what):
    g = social.get(code)
    if what == "join": social.join(u, code, b.get("name"))
    elif what == "item": social.set_item(g, u["id"], b.get("id"), b.get("qty"), b.get("opts"))
    elif what == "ready": social._open(g); m = social._member(g, u["id"]); m["ready"] = not m["ready"]
    elif what == "simulate": social.simulate_friends(u, g)
    elif what == "finalize": social.finalize(u, g, bool(b.get("replace")))
    elif what == "reopen": social.reopen(u, g)
    else: raise AppError("Unknown action.", 404)
    return social.view(u, g)

# ---- AI connect
def _connect(u):
    return dict(providers={k: dict(name=v, connected=k == "native" or k in u["perms"], perms=mcp.perms(u, k), token=u["tokens"].get(k)) for k, v in mcp.PROVIDERS.items()}, scopes=[dict(id=k, label=a, desc=d) for k, (a, d) in mcp.SCOPES.items()],
                tools={s: [dict(name=n, scope=t[0], read=t[1]) for n, t in ts.items()] for s, ts in mcp.TOOLS.items()})

@route("GET", "/api/connect")
def _(u, b, q): return _connect(u)

@route("GET", "/api/connect/live")
def _(u, b, q): return mcp.LiveClient().status()

@route("POST", "/api/connect/<who>")
def _(u, b, q, who):
    if who not in ("chatgpt","claude"): raise AppError("Unknown assistant.", 404)
    if b.get("disconnect"): u["perms"].pop(who, None); mcp.revoke(u, who); u["chats"].pop(who, None)
    elif "scope" in b:
        if b["scope"] not in mcp.SCOPES: raise AppError("Unknown permission.")
        u["perms"].setdefault(who, {})[b["scope"]] = bool(b.get("on"))
    elif b.get("token"): u["perms"].setdefault(who, {}); mcp.issue_token(u, who)
    else: u["perms"][who] = {k: k in (b.get("scopes") or []) for k in mcp.SCOPES}
    return _connect(u)

@route("GET", "/api/chat/<who>")
def _(u, b, q, who): return dict(messages=u["chats"].get(who, {}).get("messages", []))

@route("POST", "/api/chat/<who>")
def _(u, b, q, who):
    if who not in mcp.PROVIDERS or (who != "native" and who not in u["perms"]): raise AppError("Connect this assistant first.", 403)
    if b.get("reset"): u["chats"].pop(who, None)
    elif b.get("action"): assistant.act(u, who, b["action"], b.get("value"))
    else: assistant.chat(u, who, b.get("text", ""))
    return dict(messages=u["chats"].get(who, {}).get("messages", []), state=state(u))

# ---- behind the scenes
@route("GET", "/api/ops")
def _(u, b, q):
    def num(k, d, lo, hi):
        try: return max(lo, min(hi, float(q.get(k, d))))
        except ValueError: raise AppError(f"{k} isn't a number.")
    r = ops.run(hour=num("hour", 20, 8.5, 23.5), riders=int(num("riders", 48, 12, 90)), traffic=num("traffic", 1, .8, 2), demand=num("demand", 1, .4, 2), batching=q.get("batching") != "0", resolution=q.get("resolution") if q.get("resolution") in ("adaptive","fine","coarse") else "adaptive",
                event=q.get("event") == "1", seed=int(num("seed", 1, 1, 9999)), max_extra=int(num("max_extra", 8, 2, 15)))
    from . import geo
    a = core.address(u); x, y = geo.xy(a["lat"], a["lng"]); c = geo.cell_at(x, y)
    return dict({k: v for k, v in r.items() if k != "_raw"}, you=dict(xy=[x, y], cell=r["_raw"]["owner"].get(c), label=a["label"]))

@route("GET", "/api/impact")
def _(u, b, q): return impact.report(u)


PACKED = {}          # compressed copies of large static files

class Handler(BaseHTTPRequestHandler):
    server_version = "SwiggyNextPrototype"; protocol_version = "HTTP/1.1"
    def log_message(s, *a): pass

    def send(s, code, body, ctype="application/json; charset=utf-8", extra=()):
        s.send_response(code); s.send_header("Content-Type", ctype); s.send_header("Content-Length", str(len(body)))
        for k, v in (("X-Content-Type-Options","nosniff"),("Referrer-Policy","no-referrer"),("Cache-Control","no-cache"),("X-Frame-Options","DENY"),
                     ("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"))+tuple(extra): s.send_header(k, v)
        s.end_headers()
        if s.command != "HEAD": s.wfile.write(body)

    def js(s, code, obj, extra=()): s.send(code, json.dumps(obj, ensure_ascii=False).encode(), extra=extra)

    def body(s):
        n = int(s.headers.get("Content-Length") or 0)
        if n > 100_000: s.close_connection = True; raise AppError("That request is too large.", 413)
        raw = s.rfile.read(n) if n else b""
        if raw and "application/json" not in (s.headers.get("Content-Type") or ""): raise AppError("Send JSON.", 415)      # also blocks cross-site form posts
        try: return json.loads(raw or b"{}")
        except ValueError: raise AppError("That isn't valid JSON.")

    def host_ok(s):                                     # stops other sites reaching this server through DNS tricks
        h = (s.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]"); o = s.headers.get("Origin")
        good = h in ALLOWED; return good and (not o or urllib.parse.urlparse(o).netloc == s.headers.get("Host"))

    def handle_any(s):
        try:
            p = urllib.parse.urlparse(s.path); path = p.path
            if not s.host_ok(): return s.js(403, dict(error="Host not allowed."))
            if path.startswith("/mcp/"): return s.mcp(path[5:])
            if path.startswith("/audio/"): return s.audio(urllib.parse.unquote(path[7:]))
            if not path.startswith("/api/"): return s.static(path)
            b = s.body() if s.command == "POST" else {}
            if not isinstance(b, dict): raise AppError("Send a JSON object.")
            q = {k: v[0] for k, v in urllib.parse.parse_qs(p.query).items()}
            if path == "/api/connect/live": return s.js(200, mcp.LiveClient().status())      # network call: never hold the lock
            for m, rx, f in ROUTES:
                g = rx.match(path)
                if g and m == s.command:
                    with core.LOCK:
                        ck = cookies.SimpleCookie(s.headers.get("Cookie") or ""); sid = ck["sid"].value if "sid" in ck else None; u = core.USERS.get(sid); extra = ()
                        if not u: u = core.new_user(); extra = (("Set-Cookie", f"sid={u['id']}; Path=/; HttpOnly; SameSite=Strict"),)
                        try: r = f(u, b, q, **g.groupdict()); code = 200
                        except AppError as e: r = dict(error=e.msg, **e.extra); code = e.code
                        out = json.dumps(r, ensure_ascii=False).encode()
                    return s.send(code, out, extra=extra)
            s.js(404, dict(error="Not found."))
        except AppError as e: s.js(e.code, dict(error=e.msg, **e.extra))
        except (BrokenPipeError, ConnectionResetError): pass
        except Exception:
            traceback.print_exc(); s.js(500, dict(error="Something went wrong on our side. Please try again."))
    do_GET = do_POST = do_HEAD = handle_any

    def mcp(s, server):
        if server not in mcp.TOOLS: return s.js(404, dict(error="Unknown server."))
        if s.command != "POST": return s.send(405, b"{}", extra=(("Allow", "POST"),))
        b = s.body(); a = (s.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
        with core.LOCK:
            who = mcp.TOKENS.get(a)
            if not who: return s.js(401, dict(error="invalid_token", error_description="Create a token in Swiggy Next under AI Connect."), (("WWW-Authenticate", 'Bearer realm="swiggy-next-simulated"'),))
            r = mcp.rpc(core.USERS[who[0]], who[1], server, b)
        return s.send(202, b"") if r is None else s.js(200, r)

    def audio(s, name):                                 # browsers ask for music in pieces, so ranges are needed to loop and restart it
        f = (AUDIO/name).resolve()
        if f.parent != AUDIO or f.suffix.lower() not in SOUND or not f.is_file(): return s.js(404, dict(error="Not found."))
        n = f.stat().st_size; a, z, code, extra = 0, n-1, 200, (("Accept-Ranges","bytes"),); m = re.fullmatch(r"bytes=(\d*)-(\d*)", s.headers.get("Range") or "")
        if m and any(m.groups()):
            a, z = (int(m[1]), min(n-1, int(m[2] or n-1))) if m[1] else (max(0, n-int(m[2])), n-1)
            if a > z: return s.send(416, b"", extra=(("Content-Range", f"bytes */{n}"),))
            code = 206; extra += (("Content-Range", f"bytes {a}-{z}/{n}"),)
        with f.open("rb") as h: h.seek(a); data = h.read(z-a+1)
        s.send(code, data, SOUND[f.suffix.lower()], extra)

    def static(s, path):
        f = (WEB/urllib.parse.unquote(path).lstrip("/")).resolve() if path != "/" else WEB/"index.html"
        if not f.is_relative_to(WEB) or not f.is_file(): return s.js(404, dict(error="Not found."))
        data = f.read_bytes(); extra = ()
        if len(data) > 20000 and f.suffix in (".js",".css") and "gzip" in (s.headers.get("Accept-Encoding") or ""):
            k = (f, f.stat().st_mtime_ns); data = PACKED.get(k) or PACKED.setdefault(k, gzip.compress(data, 6)); extra = (("Content-Encoding","gzip"),("Vary","Accept-Encoding"))
        s.send(200, data, {".js":"text/javascript; charset=utf-8",".woff2":"font/woff2",".css":"text/css; charset=utf-8",".html":"text/html; charset=utf-8"}.get(f.suffix) or mimetypes.guess_type(f.name)[0] or "application/octet-stream", extra)


ALLOWED = {"localhost", "127.0.0.1", "::1"}
def serve(host="127.0.0.1", port=8080):
    if host not in ("127.0.0.1", "0.0.0.0"): ALLOWED.add(host)
    s = ThreadingHTTPServer((host, port), Handler); s.daemon_threads = True
    return s
