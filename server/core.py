"""User state, pricing, cart and delivery estimates."""
import math, secrets, threading, time
from . import config as C
from .catalog import RESTAURANTS, ITEMS, IM

LOCK = threading.RLock()
USERS = {}
_clock_offset = 0.0


class AppError(Exception):
    def __init__(self, msg, code=400, **extra):
        super().__init__(msg); self.msg, self.code, self.extra = msg, code, extra


def now():
    return time.time() + _clock_offset


def advance_clock(seconds):          # used by tests only
    global _clock_offset
    _clock_offset += seconds


def rs(n):
    return f"₹{int(round(n))}"


# --------------------------------------------------------------------- geo
def km(a, b):
    """Straight-line distance; the projection is ample at city scale."""
    y = (a[0]-b[0])*110.574
    x = (a[1]-b[1])*111.320*math.cos(math.radians((a[0]+b[0])/2))
    return math.hypot(x, y)


def road_km(a, b):
    return km(a, b)*C.ROAD_FACTOR


# -------------------------------------------------------------------- users
def _seed_orders():
    """A clearly fictional history so personalisation has something to learn from."""
    hist = [  # days ago, hour, restaurant, [(item no, qty)], instamart ids
        (1,20,"r2",[(2,1),(9,1)],[]), (3,13,"r10",[(4,1)],[]), (4,20,"r2",[(2,1)],["im14"]),
        (6,17,"r11",[(1,1),(6,1)],[]), (8,20,"r7",[(2,1),(8,1)],[]), (10,9,"r1",[(2,1),(9,1)],[]),
        (12,20,"r2",[(2,1),(9,1)],[]), (15,21,"r6",[(1,1)],["im24"]), (18,13,"r2",[(3,1)],[]),
        (21,17,"r11",[(1,1),(6,1)],["im14"]), (24,20,"r4",[(1,1)],[]),
    ]
    out = []
    for n,(d,h,rid,its,ims) in enumerate(hist):
        t = time.localtime(time.time()-d*86400)
        ts = time.mktime((t.tm_year,t.tm_mon,t.tm_mday,h,10+n,0,0,0,-1))
        lines = [dict(item_id=f"{rid}-{k}",qty=q,opts=[],art=ITEMS[f"{rid}-{k}"]["art"],diet=ITEMS[f"{rid}-{k}"]["diet"],name=ITEMS[f"{rid}-{k}"]["name"],
                      unit=ITEMS[f"{rid}-{k}"]["price"],total=ITEMS[f"{rid}-{k}"]["price"]*q) for k,q in its]
        im = [dict(id=i,qty=1,name=IM[i]["name"],unit=IM[i]["price"],total=IM[i]["price"]) for i in ims]
        food = sum(l["total"] for l in lines); r = RESTAURANTS[rid]
        tot = round(food*(1+C.FOOD_GST)+C.PACKING_FEE+C.DELIVERY_BASE+C.PLATFORM_FEE+sum(l["total"] for l in im)+(C.IM_DELIVERY if im else 0))
        out.append(dict(id=f"SIM-H{100+n}",rid=rid,restaurant=r["name"],lines=lines,im_lines=im,total=tot,
                        placed_at=ts,history=True,rated=None))
    return out


def new_user(name="Demo student"):
    uid = secrets.token_urlsafe(18)
    u = dict(id=uid, name=name,
        prefs=dict(diet="veg", budget=200, cuisines=["North Indian","South Indian"], fav_restaurants=["r2"],
                   goal="protein", order_times=["dinner"], personalise=True),
        addresses=[dict(id="a1",label="Room",area="Koramangala",line="2nd floor, 5th Block, Koramangala",lat=12.9345,lng=77.6200),
                   dict(id="a2",label="Shared flat",area="BTM Layout",line="16th Main, BTM 2nd Stage",lat=12.9160,lng=77.6120),
                   dict(id="a3",label="Library",area="HSR Layout",line="27th Main, HSR Sector 1",lat=12.9130,lng=77.6400)],
        address_id="a1", instructions="Leave at the door", payment="UPI",
        cart=empty_cart(), orders=_seed_orders(), mealpass=None, pass_history=[], stamps=3,
        searches=[], events={}, dismissed=[], proposals={}, perms={}, tokens={}, chats={}, group_codes=[])
    USERS[uid] = u
    return u


def empty_cart():
    return dict(rid=None, items=[], im=[], coupon="auto", use_pass=False, use_reward=True, group=None, handover="door",
                delivery=dict(mode="now", slot=None))


def hub(a):
    h = C.HUBS.get(a["area"]); return dict(name=h[0], line=h[1]) if h else None


def track(u, ev, n=1):
    u["events"][ev] = u["events"].get(ev, 0)+n


def address(u):
    return next(a for a in u["addresses"] if a["id"] == u["address_id"])


def pt(o):
    return (o["lat"], o["lng"])


# ---------------------------------------------------------------- estimates
def eta(u, r, extra=0):
    from . import ops
    d = road_km(pt(address(u)), pt(r))
    mins = r["prep"]+d/C.RIDER_KMPH*60+C.HANDOVER_MIN+C.ETA_BUFFER_MIN+ops.zone_delay(*pt(address(u)))+extra
    m = int(round(mins))
    return dict(km=round(d, 1), minutes=m, low=max(10, m-3), high=m+4)


def im_eta(u):
    from . import ops
    m = int(round(11+ops.zone_delay(*pt(address(u)))/2))
    return dict(minutes=m, low=m-2, high=m+4)


def delivery_fee(dist):
    return int(round(C.DELIVERY_BASE+max(0, dist-C.DELIVERY_BASE_KM)*C.DELIVERY_PER_KM))


# ------------------------------------------------------------------ options
def price_options(item, opts):
    """Validate the chosen options against the menu and return (names, extra)."""
    names, extra = [], 0
    chosen = [str(o) for o in (opts or [])]
    known = {c["name"] for g in item["options"] for c in g["choices"]}
    if any(c not in known for c in chosen):
        raise AppError("That customisation isn't on this menu any more.")
    for g in item["options"]:
        picks = [c for c in g["choices"] if c["name"] in chosen]
        if g["type"] == "one":
            picks = picks[:1] or g["choices"][:1]
        for c in picks:
            names.append(c["name"]); extra += c["price"]
    return names, extra


def as_int(v, lo, hi, what="quantity"):
    try:
        v = int(v)
    except (TypeError, ValueError):
        raise AppError(f"That {what} isn't a number.")
    if not lo <= v <= hi:
        raise AppError(f"Choose a {what} between {lo} and {hi}.")
    return v


# --------------------------------------------------------------------- cart
def add_item(u, item_id, qty=1, opts=None, replace=False):
    it = ITEMS.get(item_id)
    if not it:
        raise AppError("We couldn't find that dish.", 404)
    qty = as_int(qty, 1, 50)
    r = RESTAURANTS[it["rid"]]
    if not r["open"]:
        raise AppError(f"{r['name']} is closed. It opens at {r['opens_at']}.")
    if not it["in_stock"]:
        raise AppError(f"{it['name']} is sold out right now.")
    c = u["cart"]
    if c["rid"] and c["rid"] != it["rid"] and c["items"]:
        if not replace:
            raise AppError(f"Your cart has items from {RESTAURANTS[c['rid']]['name']}. A cart holds one restaurant at a time.",
                           409, conflict=True, current=RESTAURANTS[c["rid"]]["name"], next=r["name"])
        c["items"] = []; c["group"] = None
    names, _ = price_options(it, opts)
    c["rid"] = it["rid"]
    for l in c["items"]:
        if l["item_id"] == item_id and l["opts"] == names:
            l["qty"] = as_int(l["qty"]+qty, 1, 50); break
    else:
        c["items"].append(dict(key=secrets.token_hex(4), item_id=item_id, qty=qty, opts=names))
    track(u, "add_to_cart")


def set_line(u, key, qty):
    c = u["cart"]; qty = as_int(qty, 0, 50)
    if not any(l["key"] == key for l in c["items"]):
        raise AppError("That item is no longer in your cart.", 404)
    for l in c["items"]:
        if l["key"] == key:
            l["qty"] = qty
    c["items"] = [l for l in c["items"] if l["qty"] > 0]
    if not c["items"]:
        c["rid"] = None; c["group"] = None; c["use_pass"] = False
        c["delivery"] = dict(mode="now", slot=None)


def set_im(u, pid, qty):
    p = IM.get(pid)
    if not p:
        raise AppError("We couldn't find that product.", 404)
    qty = as_int(qty, 0, 12)
    if qty and not p["in_stock"]:
        raise AppError(f"{p['name']} is out of stock.")
    im = [l for l in u["cart"]["im"] if l["id"] != pid]
    had = len(im) != len(u["cart"]["im"])
    if qty:
        old = next((k for k, l in enumerate(u["cart"]["im"]) if l["id"] == pid), len(im))
        im.insert(old, dict(id=pid, qty=qty))
        if not had:
            track(u, "add_instamart")
    u["cart"]["im"] = im


# ------------------------------------------------------------------ pricing
def _offer_value(o, food, fee):
    if food < o["min"]:
        return None
    d = min(o["cap"], food*o["pct"]/100) if o["pct"] else 0
    return dict(discount=round(d), delivery=fee if o["free_delivery"] else 0)


def quote(u, cart=None, light=False):
    """The single source of truth for money. Every charge is a visible line."""
    from . import fulfil
    c = cart or u["cart"]
    lines, im_lines, charges, savings = [], [], [], []
    food = 0; res = None; est = None
    fee = 0
    if c["items"]:
        r = RESTAURANTS[c["rid"]]
        for l in c["items"]:
            it = ITEMS[l["item_id"]]
            names, extra = price_options(it, l["opts"])
            unit = it["price"]+extra
            food += unit*l["qty"]
            lines.append(dict(key=l.get("key"), item_id=it["id"], name=it["name"], diet=it["diet"], art=it["art"], qty=l["qty"],
                              opts=names if it["options"] else [], unit=unit, total=unit*l["qty"], in_stock=it["in_stock"], by=l.get("by")))
        est = eta(u, r)
        fee = delivery_fee(est["km"])
        res = dict(id=r["id"], name=r["name"], area=r["area"], open=r["open"], pass_ok=r["pass_ok"])
        charges.append(dict(id="food", label="Food total", amount=food))

    # offers: take the best one, or the one the customer picked
    best = None; offers = []
    for o in (RESTAURANTS[c["rid"]]["offers"] if c["items"] else []):
        v = _offer_value(o, food, fee)
        offers.append(dict(code=o["code"], label=o["label"], eligible=v is not None, short=max(0, o["min"]-food),
                           value=(v["discount"]+v["delivery"]) if v else 0))
        if v and c["coupon"] in ("auto", o["code"]) and (not best or v["discount"]+v["delivery"] > best[1]["discount"]+best[1]["delivery"]):
            best = (o, v)
    disc = 0; free_delivery = None
    if best:
        o, v = best
        if v["discount"]:
            disc = v["discount"]; savings.append(dict(id="offer", label=f"Offer {o['code']}", amount=disc))
        if v["delivery"]:
            free_delivery = f"Free delivery with {o['code']}"

    # Meal Pass: one credit covers one dish up to the plan cap, and that order's delivery
    p = fulfil_pass(u); pass_info = None
    if p and c["items"] and res["pass_ok"]:
        top = max(l["unit"] for l in lines)
        cover = min(top, p["cap"], food-disc)
        pass_info = dict(available=True, credits=p["credits"], covers=round(cover), cap=p["cap"], used=c["use_pass"])
        if c["use_pass"]:
            savings.append(dict(id="pass", label="Meal Pass credit", amount=round(cover)))
            free_delivery = free_delivery or "Free delivery with Meal Pass"
    people = len({l.get("by") for l in c["items"] if l.get("by")})
    if people >= C.GROUP_FREE_DELIVERY_PEOPLE:
        free_delivery = free_delivery or f"Free delivery for {people} people ordering together"

    slot_info = None
    if c["items"]:
        taxable = max(0, food-sum(s["amount"] for s in savings))
        charges.append(dict(id="packing", label="Restaurant packing", amount=C.PACKING_FEE))
        charges.append(dict(id="gst", label="GST on food (5%)", amount=round(taxable*C.FOOD_GST)))
        charges.append(dict(id="delivery", label=f"Delivery, {est['km']} km", amount=0 if free_delivery else fee,
                            was=fee if free_delivery else None, note=free_delivery))
        if c["delivery"]["mode"] == "pool" and not light:
            pool = fulfil.pool_saving(u, c["delivery"].get("slot"), c["rid"])
            cut = min(pool["customer_saving"], 0 if free_delivery else fee)
            slot_info = dict(pool, applied=cut)
            if cut:
                savings.append(dict(id="pool", label="Shared-delivery saving", amount=cut))
    im_total = 0
    if c["im"]:
        for l in c["im"]:
            x = IM[l["id"]]
            im_total += x["price"]*l["qty"]
            im_lines.append(dict(id=x["id"], name=x["name"], pack=x["pack"], art=x["art"], qty=l["qty"], unit=x["price"], mrp=x["mrp"], total=x["price"]*l["qty"]))
        charges.append(dict(id="im", label="Instamart total", amount=im_total))
        f = 0 if im_total >= C.IM_FREE_OVER else C.IM_DELIVERY
        charges.append(dict(id="im_delivery", label="Instamart delivery", amount=f, was=C.IM_DELIVERY if not f else None,
                            note=None if f else f"Free above {rs(C.IM_FREE_OVER)}"))
    if charges:
        charges.append(dict(id="platform", label="Platform fee", amount=C.PLATFORM_FEE))
    gross = sum(x["amount"] for x in charges)
    if u["stamps"] >= C.STAMPS_FOR_REWARD and c["items"] and c["use_reward"]:
        cut = min(C.STAMP_REWARD, max(0, gross-sum(s["amount"] for s in savings)))
        if cut:
            savings.append(dict(id="reward", label=f"Reward for {C.STAMPS_FOR_REWARD} orders", amount=cut))
    saved = sum(s["amount"] for s in savings)
    return dict(restaurant=res, lines=lines, im_lines=im_lines, charges=charges, savings=savings, saved=saved, total=max(0, gross-saved),
                offers=offers, applied=best[0]["code"] if best else None, coupon=c["coupon"], eta=est, im_eta=im_eta(u) if im_lines else None,
                pass_info=pass_info, slot=slot_info, delivery=c["delivery"], handover=c.get("handover", "door"), people=people, group=c.get("group"),
                shipments=(1 if lines else 0)+(1 if im_lines else 0), count=sum(l["qty"] for l in lines)+sum(l["qty"] for l in im_lines))


def fulfil_pass(u):
    p = u["mealpass"]
    if p and p["credits"] > 0 and p["expires"] > now():
        return p
    return None


def payable(u, picks):
    """All-in price of a would-be order: [(item_id, qty)], single restaurant."""
    c = empty_cart(); c["use_reward"] = False
    c["rid"] = ITEMS[picks[0][0]]["rid"]
    c["items"] = [dict(item_id=i, qty=q, opts=[]) for i, q in picks]
    return quote(u, c, light=True)["total"]


# -------------------------------------------------------------------- views
def rest_view(u, r):
    e = eta(u, r)
    return dict({k: r[k] for k in ("id","name","cuisines","area","rating","ratings","cost_for_two","pure_veg","open","opens_at","pass_ok","art","offers")},
                eta=e, delivery_fee=delivery_fee(e["km"]), favourite=r["id"] in u["prefs"]["fav_restaurants"])


def item_view(u, it, reason=None, score=None):
    r = RESTAURANTS[it["rid"]]
    e = eta(u, r)
    return dict(it, restaurant=dict(id=r["id"], name=r["name"], rating=r["rating"], open=r["open"], area=r["area"]), eta=e,
                payable=payable(u, [(it["id"], 1)]), reason=reason, score=score)
