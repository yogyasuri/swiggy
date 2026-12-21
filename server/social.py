"""Meal Pass, group ordering and the single loyalty rule."""
import secrets
from . import config as C, core
from .core import AppError, now, rs
from .catalog import RESTAURANTS, ITEMS

PLANS = {  # price is paid up front; a credit covers one dish up to `cap` plus that order's delivery
    "week5": dict(id="week5", name="Weekday 5", meals=5, days=7, price=549, cap=120, for_="Lunch or dinner on weekdays"),
    "month15": dict(id="month15", name="Monthly 15", meals=15, days=30, price=1499, cap=130, for_="Ordering three or four times a week"),
    "month30": dict(id="month30", name="Monthly 30", meals=30, days=30, price=2799, cap=140, for_="One meal every day"),
}


def _habit(u):
    """Average dish price and delivery fee from this customer's own recent orders."""
    past = [o for o in u["orders"] if o.get("lines")]
    recent = [o for o in past if o["placed_at"] > now()-30*86400]
    top = [max(l["unit"] for l in o["lines"]) for o in recent] or [120]
    elig = [o for o in recent if RESTAURANTS[o["rid"]]["pass_ok"]]
    return dict(orders=len(recent), eligible=len(elig), avg_dish=round(sum(top)/len(top)), fee=C.DELIVERY_BASE)


def plans(u):
    h = _habit(u); out = []
    for p in PLANS.values():
        per = p["price"]/p["meals"]
        typical = min(h["avg_dish"], p["cap"])*(1+C.FOOD_GST)+h["fee"]      # what a credit replaces for this customer
        need = p["price"]/typical
        likely = min(p["meals"], round(h["eligible"]*p["days"]/30))
        out.append(dict({k: v for k, v in p.items() if k != "for_"}, best_for=p["for_"], per_meal=round(per), typical=round(typical),
                        break_even=min(99, -(-need//1)), reachable=need <= p["meals"], likely_meals=likely, likely_net=round(likely*typical-p["price"]),
                        max_net=round(p["meals"]*typical-p["price"])))
    return dict(plans=out, habit=h, active=u["mealpass"], history=u["pass_history"],
                eligible=[dict(id=r["id"], name=r["name"], art=r["art"]) for r in RESTAURANTS.values() if r["pass_ok"]])


def activate(u, pid, confirm):
    if pid not in PLANS: raise AppError("Pick one of the available plans.", 404)
    if confirm is not True: raise AppError("Please review the price and terms first.")
    if core.fulfil_pass(u): raise AppError("You already have an active Meal Pass.", 409)
    p = PLANS[pid]
    u["mealpass"] = dict(plan=pid, name=p["name"], credits=p["meals"], meals=p["meals"], cap=p["cap"], price=p["price"], started=now(),
                         expires=now()+p["days"]*86400, usage=[])
    core.track(u, "mealpass")
    return u["mealpass"]


def cancel(u):
    p = u["mealpass"]
    if not p: raise AppError("There's no active Meal Pass to cancel.", 404)
    refund = round(p["price"]*p["credits"]/p["meals"])       # unused credits, pro rata
    u["pass_history"].insert(0, dict(name=p["name"], refund=refund, used=p["meals"]-p["credits"], at=now()))
    u["mealpass"] = None; u["cart"]["use_pass"] = False
    return dict(refund=refund)


# ------------------------------------------------------------------- groups
GROUPS = {}
KINDS = {"friends": ("Friends", 12), "flat": ("Shared flat", 10), "club": ("Club or society", 60), "event": ("Event", 100)}


def text(v, n, what):
    v = " ".join(str(v or "").split())[:n]
    if not v: raise AppError(f"Add {what}.")
    return v


def create(u, name, kind, rid, budget=None, host_name=None):
    if kind not in KINDS: raise AppError("Pick what the group is for.")
    r = RESTAURANTS.get(rid)
    if not r or not r["open"]: raise AppError("Pick a restaurant that's open now.")
    b = core.as_int(budget, 50, 5000, "budget") if budget not in (None, "", 0) else None
    code = "".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(6))
    g = dict(code=code, name=text(name, 40, "a name for the group"), kind=kind, rid=rid, host=u["id"], budget=b, status="open", created=now(),
             members=[dict(id=u["id"], name=text(host_name or u["name"], 24, "your name"), ready=False, simulated=False)], items=[], order=None)
    GROUPS[code] = g; u["group_codes"].insert(0, code); core.track(u, "groups")
    return g


def get(code):
    g = GROUPS.get(str(code).upper())
    if not g: raise AppError("That invite code doesn't match an open group.", 404)
    return g


def _member(g, uid):
    m = next((m for m in g["members"] if m["id"] == uid), None)
    if not m: raise AppError("Join the group first.", 403)
    return m


def _open(g):
    if g["status"] != "open": raise AppError("The host has closed this group for changes.", 409)


def join(u, code, name):
    g = get(code); _open(g)
    if any(m["id"] == u["id"] for m in g["members"]): return g
    if len(g["members"]) >= KINDS[g["kind"]][1]: raise AppError("This group is full.", 409)
    if any(m["name"].lower() == text(name, 24, "your name").lower() for m in g["members"]): raise AppError("Someone in the group already uses that name. Add an initial.")
    g["members"].append(dict(id=u["id"], name=text(name, 24, "your name"), ready=False, simulated=False))
    u["group_codes"].insert(0, g["code"])
    return g


def _spent(g, uid):
    return sum((ITEMS[l["item_id"]]["price"]+core.price_options(ITEMS[l["item_id"]], l["opts"])[1])*l["qty"] for l in g["items"] if l["by"] == uid)


def set_item(g, uid, item_id, qty, opts=None):
    _open(g); m = _member(g, uid); it = ITEMS.get(item_id)
    if not it or it["rid"] != g["rid"]: raise AppError("That dish isn't on this restaurant's menu.")
    if not it["in_stock"]: raise AppError(f"{it['name']} is sold out right now.")
    qty = core.as_int(qty, 0, 20); names, extra = core.price_options(it, opts)
    keep = [l for l in g["items"] if not (l["by"] == uid and l["item_id"] == item_id)]
    if qty and g["budget"]:
        others = sum((ITEMS[l["item_id"]]["price"]+core.price_options(ITEMS[l["item_id"]], l["opts"])[1])*l["qty"] for l in keep if l["by"] == uid)
        if others+(it["price"]+extra)*qty > g["budget"]:
            raise AppError(f"That goes over the {rs(g['budget'])} per-person food budget.", 409)
    if qty: keep.append(dict(by=uid, item_id=item_id, qty=qty, opts=names))
    g["items"] = keep; m["ready"] = False


def simulate_friends(u, g):
    """Demo helper: adds participants who are always labelled as simulated."""
    _open(g)
    if g["host"] != u["id"]: raise AppError("Only the host can do this.", 403)
    import random
    menu = [i for i in ITEMS.values() if i["rid"] == g["rid"] and i["in_stock"] and not i["beverage"] and not i["side"] and i["serves"] == 1]
    if g["budget"]: menu = [i for i in menu if i["price"] <= g["budget"]] or sorted(menu, key=lambda i: i["price"])[:1]
    n = 0
    for nm in ("Meera", "Kabir", "Joel"):
        if any(m["name"] == nm for m in g["members"]) or len(g["members"]) >= KINDS[g["kind"]][1]: continue
        uid = "sim-"+secrets.token_hex(4)
        g["members"].append(dict(id=uid, name=nm, ready=False, simulated=True))
        try: set_item(g, uid, random.choice(menu)["id"], 1)
        except AppError: pass
        g["members"][-1]["ready"] = True; n += 1
    if not n: raise AppError("The simulated friends have already joined.")


def view(u, g):
    r = RESTAURANTS[g["rid"]]; c = core.empty_cart(); c["use_reward"] = False
    host = core.USERS[g["host"]]
    c["rid"] = g["rid"]; c["items"] = [dict(l, key=None) for l in g["items"]]
    q = core.quote(host, c, light=True)
    food = sum(_spent(g, m["id"]) for m in g["members"]) or 1
    eaters = [m for m in g["members"] if _spent(g, m["id"])]
    shared = q["total"]-food if g["items"] else 0
    ms = []; alloc = 0
    for m in g["members"]:
        s = _spent(g, m["id"])
        share = round(s+shared*s/food) if s else 0          # fees and discounts follow what each person ordered
        if m in eaters and m is eaters[-1]: share = q["total"]-alloc
        alloc += share
        ms.append(dict(name=m["name"], you=m["id"] == u["id"], host=m["id"] == g["host"], ready=m["ready"], simulated=m["simulated"], food=s, share=share,
                       items=[dict(item_id=l["item_id"], name=ITEMS[l["item_id"]]["name"], qty=l["qty"], opts=l["opts"] if ITEMS[l["item_id"]]["options"] else []) for l in g["items"] if l["by"] == m["id"]]))
    return dict(code=g["code"], name=g["name"], kind=KINDS[g["kind"]][0], capacity=KINDS[g["kind"]][1], budget=g["budget"], status=g["status"],
                restaurant=dict(id=r["id"], name=r["name"], art=r["art"], area=r["area"]), members=ms, is_host=g["host"] == u["id"],
                joined=any(m["id"] == u["id"] for m in g["members"]), total=q["total"] if g["items"] else 0, charges=q["charges"], savings=q["savings"], saved=q["saved"],
                eta=q["eta"], ready=sum(m["ready"] for m in ms), order=g["order"])


def finalize(u, g, replace=False):
    if g["host"] != u["id"]: raise AppError("Only the host can finalise the order.", 403)
    if g["status"] != "open": raise AppError("This group is already finalised.", 409)
    if not g["items"]: raise AppError("Nobody has added a dish yet.")
    if u["cart"]["items"] and not replace:
        raise AppError(f"Your own cart has items from {RESTAURANTS[u['cart']['rid']]['name']}. Replace them with the group order?", 409, conflict=True,
                       current=RESTAURANTS[u["cart"]["rid"]]["name"], next=RESTAURANTS[g["rid"]]["name"]+" (group)")
    names = {m["id"]: m["name"] for m in g["members"]}
    u["cart"] = dict(core.empty_cart(), im=u["cart"]["im"], rid=g["rid"], group=g["code"],
                     items=[dict(key=secrets.token_hex(4), item_id=l["item_id"], qty=l["qty"], opts=l["opts"], by=names[l["by"]]) for l in g["items"]])
    g["status"] = "finalised"


def reopen(u, g):
    if g["host"] != u["id"]: raise AppError("Only the host can reopen the group.", 403)
    if g["order"]: raise AppError("This group order has already been placed.", 409)
    g["status"] = "open"
    if u["cart"]["group"] == g["code"]:
        u["cart"].update(items=[], rid=None, group=None, delivery=dict(mode="now", slot=None))
