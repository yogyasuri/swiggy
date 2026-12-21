"""Delivery slots and demand pooling. A discount exists only when the cost model finds a saving."""
import math, time
from . import config as C, core, geo, ops
from .core import AppError, now, km, pt
from .catalog import RESTAURANTS

BOOKED = {}                    # (slot start, coarse cell) -> set of order ids
QUIET = 10                     # expected nearby orders below which two half-hours merge


def _near(u, h):
    """Expected orders within the customer's coarse cell and its neighbours, for 30 minutes."""
    c = geo.cell_at(*geo.xy(*pt(core.address(u)))); s = max(0, min(ops.NSLOT-2, int((h-8)*4)))
    if c not in ops.CELLS: return 0, 0, c
    home = geo.children(geo.parent(c)); ring = {n for k in home for n in geo.neighbours(k) if n in ops.CELLS}
    e = lambda ks: sum(ops.seasonal(k, s)+ops.seasonal(k, s+1) for k in ks if k in ops.CELLS)
    return e(home), e(ring | set(home)), geo.parent(c)


def _clock(ts): return time.strftime("%-I:%M %p", time.localtime(ts))


def slots(u, rid):
    """Windows for the next service hours: quiet neighbours merge, full ones close."""
    t = now(); lt = time.localtime(t); base = t-(lt.tm_min*60+lt.tm_sec)+(1800 if lt.tm_min >= 30 else 0); out = []; k = 2
    while len(out) < 8 and k < 60:
        st = int(base+k*1800); h = time.localtime(st).tm_hour+time.localtime(st).tm_min/60; k += 1
        if not 11 <= h < 23: continue
        home, near, cell = _near(u, h); span = 30
        if near < QUIET and h+1 <= 23:
            h2 = _near(u, h+.5); home += h2[0]; near += h2[1]; span = 60; k += 1
        cap = max(3, round(near*.45)); used = round(cap*min(1, near/30*(1+.25*math.sin(st/1800)))) + len(BOOKED.get((st, cell), ()))
        left = max(0, cap-used); p = _pool(u, rid, home, span)
        out.append(dict(id=str(st), start=st, end=st+span*60, label=f"{_clock(st)} – {_clock(st+span*60)}", day="Today" if time.localtime(st).tm_yday == lt.tm_yday else "Tomorrow",
                        capacity=cap, left=left, state="full" if not left else "limited" if left <= max(1, cap*.25) else "open", merged=span == 60, nearby_orders=round(near, 1), pool=p))
    opens = [s for s in out if s["left"]]
    if opens:
        max(opens, key=lambda s: (s["pool"]["customer_saving"], s["left"], -s["start"]))["recommended"] = True
        for s in out:
            if not s["left"]: s["alternative"] = min(opens, key=lambda x: abs(x["start"]-s["start"]))["label"]
    return out


def _pool(u, rid, home, span):
    if not rid: return dict(customer_saving=0, reason="Add a dish to see shared-delivery savings.")
    d = core.road_km(pt(core.address(u)), pt(RESTAURANTS[rid])); speed = C.RIDER_KMPH/60
    solo_km = C.DEADHEAD_KM+d; solo = solo_km*C.COST_PER_KM+(solo_km/speed+C.HANDOVER_MIN+C.PICKUP_WAIT_MIN)*C.COST_PER_RIDER_MIN
    near_share = min(.5, .12+.03*sum(1 for r in ops.KITCHENS if geo.dist(r["xy"], geo.xy(*pt(RESTAURANTS[rid]))) < .8))
    lam = home*near_share*.6                      # orders for nearby homes, from nearby kitchens, ready at a compatible time
    chance = 1-math.exp(-lam); pair_km = solo_km+.9
    pair = (pair_km*C.COST_PER_KM+(pair_km/speed+C.HANDOVER_MIN*1.5+C.PICKUP_WAIT_MIN)*C.COST_PER_RIDER_MIN)/2
    save = max(0, chance*(solo-pair)); cust = int(save*C.POOL_CUSTOMER_SHARE)
    ok = save >= C.POOL_MIN_SAVING and cust >= 2
    return dict(chance=round(chance*100), solo_cost=round(solo, 1), pooled_cost=round(pair, 1), expected_saving=round(save, 1), share=round(C.POOL_CUSTOMER_SHARE*100), customer_saving=cust if ok else 0,
                partners=round(lam, 1), extra_wait="up to 8 min", reason=None if ok else "Too few nearby orders are expected in this window for sharing to save anything.")


def find(u, sid, rid):
    s = next((s for s in slots(u, rid) if s["id"] == str(sid)), None)
    if not s: raise AppError("That delivery window has passed. Pick another one.", 409)
    return s


def choose(u, mode, sid=None):
    c = u["cart"]
    if mode not in ("now", "slot", "pool"): raise AppError("Pick a delivery option.")
    if not c["items"]: raise AppError("Add a dish first.")
    if mode == "now": c["delivery"] = dict(mode="now", slot=None); return
    s = find(u, sid, c["rid"])
    if not s["left"]: raise AppError(f"That window is full. {s.get('alternative', 'Another window')} has space.", 409)
    if mode == "pool" and not s["pool"]["customer_saving"]: raise AppError(s["pool"]["reason"])
    c["delivery"] = dict(mode=mode, slot=s["id"], label=s["label"], day=s["day"])


def pool_saving(u, sid, rid):
    try: return find(u, sid, rid)["pool"]
    except AppError: return dict(customer_saving=0, reason="Window no longer available")


def book(u, sid, oid):
    s = find(u, sid, u["cart"]["rid"])
    if not s["left"]: raise AppError("That window just filled up. Pick another one.", 409)
    BOOKED.setdefault((s["start"], _near(u, 12)[2]), set()).add(oid)
    return dict(start=s["start"], end=s["end"], label=s["label"], day=s["day"])
