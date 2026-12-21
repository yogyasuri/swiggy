"""Order placement, simulated tracking and changes to a live order."""
import secrets
from . import config as C, core
from .core import AppError, now, rs, track
from .catalog import RESTAURANTS, ITEMS

STAGES = [("placed","Order placed"),("accepted","Restaurant accepted"),("preparing","Food is being prepared"),
          ("assigned","Rider assigned"),("picked","Picked up"),("nearby","Almost there"),("delivered","Delivered")]


def place(u, confirm):
    if confirm is not True:
        raise AppError("Please confirm the order before it is placed.")
    q = core.quote(u)
    if not q["count"]:
        raise AppError("Your cart is empty.")
    if q["lines"] and not all(l["in_stock"] for l in q["lines"]):
        raise AppError("One of your dishes has sold out. Remove it to continue.")
    from . import fulfil, ops
    c = u["cart"]; oid = "SIM-"+secrets.token_hex(3).upper()
    o = dict(id=oid, rid=c["rid"], restaurant=q["restaurant"]["name"] if q["restaurant"] else "Instamart", lines=q["lines"], im_lines=q["im_lines"],
             total=q["total"], charges=q["charges"], savings=q["savings"], saved=q["saved"], placed_at=now(), history=False, rated=None,
             address=core.address(u), instructions=u["instructions"], payment=u["payment"], group=c.get("group"),
             delivery=dict(c["delivery"]), clock=dict(sim=0.0, at=now(), speed=C.DEMO_SPEED), delay=0, changes=[], stamped=False)
    if c.get("handover") == "hub" and core.hub(core.address(u)):
        o["handover"] = dict(core.hub(core.address(u)), otp=f"{secrets.randbelow(9000)+1000}", collected=False, tries=0)
        track(u, "orders_hub")
    if q["lines"]:
        r = RESTAURANTS[c["rid"]]
        lead = 0
        if c["delivery"]["mode"] != "now":
            s = fulfil.book(u, c["delivery"]["slot"], oid)
            o["slot"] = s; lead = max(0, (s["start"]-now())/60-r["prep"]-5)
        f = ops.fulfil_order(core.pt(r), core.pt(core.address(u)), r["prep"], pooled=c["delivery"]["mode"] == "pool")
        o["fulfil"] = f
        o["plan"] = dict(lead=lead, accept=1, prep=r["prep"], travel=f["travel_min"], km=f["trip_km"])
    if q["im_lines"]:
        o["im_plan"] = dict(pack=3, travel=max(5, core.im_eta(u)["minutes"]-3))
    if c["use_pass"] and any(s["id"] == "pass" for s in q["savings"]):
        p = u["mealpass"]; p["credits"] -= 1
        amt = next(s["amount"] for s in q["savings"] if s["id"] == "pass")
        p["usage"].insert(0, dict(order=oid, restaurant=o["restaurant"], amount=amt, at=now()))
    if any(s["id"] == "reward" for s in q["savings"]):
        u["stamps"] -= C.STAMPS_FOR_REWARD
    u["orders"].insert(0, o)
    u["cart"] = core.empty_cart()
    track(u, "orders")
    if q["im_lines"] and q["lines"]: track(u, "orders_cross_category")
    if c.get("group"): track(u, "orders_group")
    return o


def find(u, oid):
    o = next((o for o in u["orders"] if o["id"] == oid), None)
    if not o:
        raise AppError("We couldn't find that order.", 404)
    return o


def sim_minutes(o):
    k = o["clock"]
    return k["sim"]+(now()-k["at"])*k["speed"]/60


def set_clock(o, speed=None, skip=None):
    s = sim_minutes(o)
    if skip: s += skip
    o["clock"] = dict(sim=s, at=now(), speed=o["clock"]["speed"] if speed is None else speed)


def marks(o):
    p = o["plan"]; prep = p["prep"]+o["delay"]
    a = p["lead"]+p["accept"]; ready = a+0.5+prep
    return dict(placed=0, accepted=a, preparing=a+0.5, assigned=a+0.5+prep*0.45, picked=ready+1,
                nearby=ready+1+p["travel"]*0.8, delivered=ready+1+p["travel"]+2)


def live(u, o):
    """Everything the tracking page needs, derived from the order's own clock."""
    if o.get("history"):
        return dict(id=o["id"], active=False, status="delivered", label="Delivered")
    t = sim_minutes(o); out = dict(id=o["id"], sim=round(t, 1), speed=o["clock"]["speed"])
    if o.get("plan"):
        m = marks(o); st = [k for k, _ in STAGES if t >= m[k]][-1]
        steps = [dict(id=k, label=l, done=t >= m[k], at=round(m[k], 1)) for k, l in STAGES]
        scheduled = o["plan"]["lead"] > 0 and t < o["plan"]["lead"]
        prog = 0 if t < m["picked"] else min(1, (t-m["picked"])/max(.1, m["delivered"]-m["picked"]))
        out.update(status="scheduled" if scheduled else st, label="Scheduled" if scheduled else dict(STAGES)[st], steps=steps,
                   eta_min=max(0, round(m["delivered"]-t)), rider_progress=round(prog, 3), original_eta=round(m["delivered"]-o["delay"]),
                   delay=o["delay"], active=st != "delivered", lead_left=max(0, round(o["plan"]["lead"]-t)))
        out["modify"] = modify_window(o, t)
    im = o.get("im_plan")
    if im:
        done = im["pack"]+im["travel"]
        out["instamart"] = dict(status="delivered" if t >= done else "on_the_way" if t >= im["pack"] else "packing", eta_min=max(0, round(done-t)))
        if not o.get("plan"):
            out.update(status=out["instamart"]["status"], label={"delivered":"Delivered","on_the_way":"On the way","packing":"Packing"}[out["instamart"]["status"]],
                       steps=[], eta_min=out["instamart"]["eta_min"], active=t < done, delay=0)
        out["active"] = out["active"] or t < done
    h = o.get("handover")
    if h: _at_hub(out, h, bool(im))
    if not out["active"] and not o["stamped"]:
        o["stamped"] = True; u["stamps"] += 1
    return out


def _at_hub(out, h, im):
    """The rider hands over once at the counter; the order only finishes when the student gives the code."""
    here = not out["active"]
    for s in out["steps"]:
        if s["id"] == "nearby": s["label"] = "Almost at the counter"
        if s["id"] == "delivered": s["label"] = f"At {h['name']}"
    if out["steps"]: out["steps"].append(dict(id="collected", label="Collected with your code", done=h["collected"], at=None))
    if here and h["collected"]: out.update(status="collected", label="Collected")
    elif here: out.update(status="ready", label="Ready to collect", active=True, eta_min=0)
    elif out["status"] == "delivered": out.update(label="Food is at the counter" if im else "At the counter")
    elif out["status"] == "nearby": out.update(label="Almost at the counter")
    out["handover"] = dict(name=h["name"], line=h["line"], collected=h["collected"], ready=here, otp=h["otp"] if here and not h["collected"] else None)


def collect(u, o, code):
    """What the counter does: check the code before the bag changes hands."""
    h = o.get("handover")
    if not h: raise AppError("This order is coming to your door, so there's nothing to collect.")
    if h["collected"]: raise AppError("This order has already been collected.", 409)
    if live(u, o)["status"] != "ready": raise AppError("Your order isn't at the counter yet.", 409)
    if h["tries"] >= 5: raise AppError("Too many wrong codes. The counter will need to check your ID.", 429)
    if not isinstance(code, str) or not secrets.compare_digest(code.strip().encode(), h["otp"].encode()):
        h["tries"] += 1; raise AppError("That code doesn't match this order.", 403)
    h["collected"] = True


def view(u, o):
    return dict({k: v for k, v in o.items() if k not in ("clock", "handover")}, live=live(u, o))


def active(u):
    return [o for o in u["orders"] if not o.get("history") and live(u, o)["active"]]


def add_delay(u, o, mins=6):
    if not o.get("plan") or sim_minutes(o) >= marks(o)["picked"]:
        raise AppError("The food has already been picked up, so a kitchen delay no longer applies.")
    o["delay"] += mins


# ------------------------------------------------------- changing a live order
def modify_window(o, t=None):
    if not o.get("plan"):
        return dict(ok=False, reason="Instamart orders are packed within minutes, so they can't be changed.")
    t = sim_minutes(o) if t is None else t
    m = marks(o); cut = m["preparing"]+(o["plan"]["prep"])*C.MODIFY_PREP_FRACTION
    if o.get("group"):
        return dict(ok=False, reason="Group orders are locked once they're placed.")
    if t >= cut:
        return dict(ok=False, reason="The kitchen is too far along to add anything." if t < m["picked"] else "Your food has already been picked up.")
    return dict(ok=True, minutes_left=round(cut-t, 1))


def propose_add(u, oid, item_id, qty=1):
    o = find(u, oid); qty = core.as_int(qty, 1, 10)
    if o.get("history"):
        raise AppError("That order has already been delivered.")
    w = modify_window(o)
    if not w["ok"]:
        raise AppError(w["reason"], 409)
    it = ITEMS.get(item_id)
    if not it or it["rid"] != o["rid"]:
        raise AppError(f"{o['restaurant']} doesn't have that on its menu.")
    if not it["in_stock"]:
        raise AppError(f"{it['name']} is sold out at {o['restaurant']}.")
    amt = it["price"]*qty; gst = round(amt*C.FOOD_GST)
    pid = secrets.token_urlsafe(12)
    pr = dict(id=pid, kind="modify", order=oid, item_id=item_id, name=it["name"], qty=qty, price=amt, gst=gst, extra=amt+gst,
              old_total=o["total"], new_total=o["total"]+amt+gst, restaurant=o["restaurant"], expires=now()+300)
    u["proposals"][pid] = pr
    return pr


def confirm_add(u, pid, confirm):
    pr = u["proposals"].get(pid)
    if not pr or pr["kind"] != "modify":
        raise AppError("That request has expired. Please ask again.", 404)
    if confirm is not True:
        raise AppError("This change needs your confirmation.")
    o = find(u, pr["order"]); w = modify_window(o)
    if pr["expires"] < now() or not w["ok"]:
        u["proposals"].pop(pid)
        raise AppError(w.get("reason") or "That request has expired. Please ask again.", 409)
    u["proposals"].pop(pid)                    # single use: a double click can't charge twice
    it = ITEMS[pr["item_id"]]
    o["lines"].append(dict(item_id=it["id"], name=it["name"], diet=it["diet"], art=it["art"], qty=pr["qty"], opts=[], unit=it["price"],
                           total=pr["price"], in_stock=True, added=True))
    for ch in o["charges"]:
        if ch["id"] == "food": ch["amount"] += pr["price"]
        if ch["id"] == "gst": ch["amount"] += pr["gst"]
    o["total"] = pr["new_total"]
    o["changes"].append(dict(text=f"Added {pr['qty']} × {it['name']}", amount=pr["extra"], at=now()))
    track(u, "orders_modified")
    return o


def reorder(u, oid, replace=False):
    """Rebuild a past basket. Unavailable dishes come back with alternatives instead of vanishing."""
    o = find(u, oid); missing = []
    if not o["lines"]:
        for l in o["im_lines"]:
            core.set_im(u, l["id"], l["qty"])
        return dict(missing=[])
    r = RESTAURANTS[o["rid"]]
    if not r["open"]:
        raise AppError(f"{r['name']} is closed. It opens at {r['opens_at']}.")
    c = u["cart"]
    if c["items"] and c["rid"] != o["rid"] and not replace:
        raise AppError(f"Your cart has items from {RESTAURANTS[c['rid']]['name']}. A cart holds one restaurant at a time.", 409, conflict=True,
                       current=RESTAURANTS[c["rid"]]["name"], next=r["name"])
    c["items"] = []; c["rid"] = None; c["group"] = None
    for l in o["lines"]:
        it = ITEMS[l["item_id"]]
        if it["in_stock"]:
            core.add_item(u, it["id"], l["qty"], l["opts"])
        else:
            alts = sorted((x for x in ITEMS.values() if x["rid"] == it["rid"] and x["in_stock"] and x["id"] != it["id"] and x["beverage"] == it["beverage"]
                           and (it["diet"] != "veg" or x["diet"] == "veg")),
                          key=lambda x: (x["category"] != it["category"], abs(x["price"]-it["price"])))[:3]
            missing.append(dict(name=it["name"], qty=l["qty"], alternatives=[dict(id=a["id"], name=a["name"], price=a["price"]) for a in alts]))
    track(u, "reorders")
    return dict(missing=missing)
