"""Simulated fulfilment engine.

Everything here runs on synthetic demand. The algorithms are real; the inputs are
not, so results show how the logic behaves, not what Swiggy would achieve.
"""
import heapq, itertools, math, random, time
from . import config as C, geo
from .catalog import RESTAURANTS

HOTSPOTS = [  # lat, lng, orders weight, spread km, profile
    (12.9345,77.6200,1.00,0.75,"student"),(12.9166,77.6101,0.85,0.80,"student"),(12.9121,77.6446,0.75,0.90,"office"),
    (12.9390,77.6290,0.60,0.60,"home"),(12.9290,77.5900,0.45,0.80,"home"),(12.9040,77.6250,0.40,0.80,"office"),(12.9255,77.6340,0.35,0.6,"home")]
PROFILE = {  # peaks: (hour, width, height)
    "student": [(9.5,1.2,.35),(13.2,1.1,.8),(17.2,1.1,.55),(20.4,1.3,1.0),(22.8,1.0,.7)],
    "office": [(9.2,.9,.4),(13.0,.9,1.0),(17.0,1.2,.5),(20.2,1.4,.6)],
    "home": [(9.0,1.2,.35),(13.3,1.4,.6),(20.5,1.5,1.0),(22.5,.9,.3)]}
CUISINE_MIX = {"student":{"North Indian":.24,"South Indian":.18,"Biryani":.18,"Fast Food":.24,"Chinese":.16},
               "office":{"North Indian":.28,"South Indian":.26,"Biryani":.16,"Fast Food":.14,"Chinese":.16},
               "home":{"North Indian":.3,"South Indian":.2,"Biryani":.24,"Fast Food":.14,"Chinese":.12}}
DAYS, SLOT0, NSLOT = 14, 32, 64          # 15-minute slots from 08:00 to 24:00
WINDOW = 30                              # planning window in minutes
NAMES = ["Ravi","Imran","Suresh","Lakshmi","Joseph","Manju","Arun","Fatima","Naveen","Kiran","Deepa","Salim","Ganesh","Anita","Vikram","Prakash"]


# ---------------------------------------------------------------- the world
def _build():
    cells = {}
    for q in range(-14, 15):
        for r in range(-11, 12):
            x, y = geo.center(q, r)
            if abs(x) <= 4.1 and abs(y) <= 3.0: cells[(q, r)] = dict(x=x, y=y)
    parents = {geo.parent(c) for c in cells}
    parents = {p for p in parents if sum(k in cells for k in geo.children(p)) >= 5}
    keep = {}
    for p in parents:
        for k in geo.children(p):
            x, y = geo.center(*k); keep[k] = dict(x=x, y=y, parent=p)
    for c, d in keep.items():
        ws = [(w*math.exp(-geo.dist((d["x"],d["y"]), geo.xy(la,ln))**2/(2*s*s)), pr) for la,ln,w,s,pr in HOTSPOTS]
        d["w"] = sum(w for w,_ in ws)+.02; d["mix"] = ws
    tot = sum(d["w"] for d in keep.values())
    for d in keep.values(): d["w"] /= tot
    return keep, sorted(parents)

CELLS, PARENTS = _build()
_rng = random.Random(7)
KITCHENS = [dict(id=r["id"], name=r["name"], xy=geo.xy(r["lat"], r["lng"]), prep=r["prep"], w=1.6, named=True) for r in RESTAURANTS.values() if r["open"]]
for k in range(34):                       # anonymous supply so the city is not fourteen kitchens
    la, ln, w, s, _ = _rng.choices(HOTSPOTS, [h[2] for h in HOTSPOTS])[0]
    x, y = geo.xy(la, ln); p = None
    while p is None or geo.cell_at(*p) not in CELLS: p = (x+_rng.gauss(0, s*.8), y+_rng.gauss(0, s*.8))
    KITCHENS.append(dict(id=f"k{k+1}", name=f"Kitchen {k+1}", xy=p, prep=_rng.randint(8, 19), w=_rng.uniform(.5,1.2), named=False))
for k in KITCHENS: k["cell"] = geo.cell_at(*k["xy"])


def curve(profile, h): return sum(a*math.exp(-(h-m)**2/(2*s*s)) for m,s,a in PROFILE[profile])


def rate(cell, h):
    """Expected orders per 15 minutes in a fine cell."""
    d = CELLS[cell]; num = sum(w*curve(p, h) for w,p in d["mix"]); den = sum(w for w,_ in d["mix"]) or 1
    return 62*d["w"]*(num/den+.04)


def poisson(rng, lam):
    if lam > 30: return max(0, round(rng.gauss(lam, math.sqrt(lam))))
    l = math.exp(-lam); k = 0; p = 1
    while True:
        p *= rng.random()
        if p <= l: return k
        k += 1


def _history():
    rng = random.Random(11); hist = {}
    base = {c: [rate(c, 8+s/4) for s in range(NSLOT)] for c in CELLS}
    day = [rng.uniform(.82, 1.18)*(1.18 if d % 7 in (5, 6) else 1) for d in range(DAYS)]
    wob = {(p, d): rng.uniform(.75, 1.3) for p in PARENTS for d in range(DAYS)}
    for c, d in CELLS.items():
        hist[c] = [[poisson(rng, base[c][s]*day[k]*wob[(d["parent"], k)]) for s in range(NSLOT)] for k in range(DAYS)]
    return hist

HIST = _history()


def _seasonal(cell, s, upto):
    """Recency-weighted average of the same time of day, over adjacent slots."""
    num = den = 0
    for back in range(1, 11):
        d = upto-back
        if d < 0: break
        w = .9**back
        for ds, dw in ((-1,.5),(0,1),(1,.5)):
            if 0 <= s+ds < NSLOT: num += w*dw*HIST[cell][d][s+ds]; den += w*dw
    return num/den if den else 0


_scache = {}
def seasonal(cell, s, upto=DAYS):
    k = (cell, s, upto)
    if k not in _scache:
        own = _seasonal(cell, s, upto); nb = [_seasonal(n, s, upto) for n in geo.neighbours(cell) if n in CELLS]
        _scache[k] = .6*own+.4*(sum(nb)/len(nb) if nb else own)      # borrow strength from neighbours
    return _scache[k]


_back = None
def backtest():
    """Hold out the last day and score coarse-cell, 30-minute forecasts."""
    global _back
    if _back: return _back
    e = n = a = 0; d = DAYS-1
    for p in PARENTS:
        ks = geo.children(p)
        for s in range(2, NSLOT-1, 2):
            act = sum(HIST[k][d][s]+HIST[k][d][s+1] for k in ks)
            live = sum(HIST[k][d][s-2]+HIST[k][d][s-1] for k in ks); exp = sum(seasonal(k, s-2, d)+seasonal(k, s-1, d) for k in ks)
            f = sum(seasonal(k, s, d)+seasonal(k, s+1, d) for k in ks)*(live+6)/(exp+6)
            y = sum(HIST[k][d-1][s]+HIST[k][d-1][s+1] for k in ks)
            e += abs(f-act); n += abs(y-act); a += act
    _back = dict(wape=round(100*e/a, 1), naive=round(100*n/a, 1), orders=a)
    return _back


# ------------------------------------------------------------------ helpers
class Sim:
    def __init__(s, traffic): s.kmpm = C.RIDER_KMPH/60/traffic
    def km(s, a, b): return geo.dist(a, b)*C.ROAD_FACTOR
    def mins(s, a, b): return s.km(a, b)/s.kmpm


def best_route(sim, orders, naive=False):
    """Exact search over every valid pick-up/drop-off sequence (at most 90 for three orders)."""
    n = len(orders); stops = [("p", i) for i in range(n)]+[("d", i) for i in range(n)]
    if naive: seqs = [tuple(x for i in range(n) for x in (("p", i), ("d", i)))]
    else: seqs = (q for q in itertools.permutations(stops) if all(q.index(("p", i)) < q.index(("d", i)) for i in range(n)))
    best = None
    for q in seqs:
        first = orders[q[0][1]]; pos = first["rxy"]; t = first["ready"]; dist = 0; done = {}
        for kind, i in q:
            o = orders[i]; to = o["rxy"] if kind == "p" else o["cxy"]
            d = sim.km(pos, to); dist += d; t += d/sim.kmpm; pos = to
            if kind == "p": t = max(t, o["ready"])
            else: t += C.HANDOVER_MIN/2; done[i] = t
        cost = sum(done.values())/n+dist*2+sum(3*max(0, done[i]+4-orders[i]["deadline"]) for i in done)
        if best is None or cost < best["cost"]: best = dict(cost=cost, seq=q, km=dist, done=done)
    return best


def hungarian(cost):
    """Minimum-cost assignment for n rows <= m columns."""
    n, m = len(cost), len(cost[0]); INF = 1e18
    u = [0]*(n+1); v = [0]*(m+1); p = [0]*(m+1); way = [0]*(m+1)
    for i in range(1, n+1):
        p[0] = i; j0 = 0; mv = [INF]*(m+1); used = [False]*(m+1)
        while True:
            used[j0] = True; i0 = p[j0]; delta = INF; j1 = 0
            for j in range(1, m+1):
                if not used[j]:
                    c = cost[i0-1][j-1]-u[i0]-v[j]
                    if c < mv[j]: mv[j] = c; way[j] = j0
                    if mv[j] < delta: delta = mv[j]; j1 = j
            for j in range(m+1):
                if used[j]: u[p[j]] += delta; v[j] -= delta
                else: mv[j] -= delta
            j0 = j1
            if p[j0] == 0: break
        while j0: j1 = way[j0]; p[j0] = p[j1]; j0 = j1
    out = [0]*n
    for j in range(1, m+1):
        if p[j]: out[p[j]-1] = j-1
    return out


# --------------------------------------------------------------- clustering
def make_zones(pred, resolution):
    """Dense coarse cells are worked as seven fine cells; quiet ones stay whole."""
    zones = {}
    dens = {p: sum(pred[k] for k in geo.children(p)) for p in PARENTS}
    cut = sorted(dens.values())[int(len(dens)*.6)]
    for p in PARENTS:
        split = resolution == "fine" or (resolution == "adaptive" and dens[p] >= cut)
        if split:
            for k in geo.children(p): zones[geo.cell_id(k, 9)] = [k]
        else: zones[geo.cell_id(p, 8)] = geo.children(p)
    return zones


def cluster(zones, load, kit, riders_n, sim):
    owner = {k: z for z, ks in zones.items() for k in ks}
    adj = {z: {owner[n] for k in ks for n in geo.neighbours(k) if n in owner}-{z} for z, ks in zones.items()}
    cen = {z: (sum(CELLS[k]["x"] for k in ks)/len(ks), sum(CELLS[k]["y"] for k in ks)/len(ks)) for z, ks in zones.items()}
    total = sum(load.values()); events = []
    K = max(4, min(12, round(riders_n/6)))                     # about six riders make a workable pool
    T = max(20.0, total/K); reach = 9*sim.kmpm/C.ROAD_FACTOR    # nine minutes' ride at current traffic
    seeds = []
    for z in sorted(zones, key=lambda z: -(load[z]/len(zones[z])*(1+.15*kit[z]))):
        if all(geo.dist(cen[z], cen[s]) > max(1.1, reach*.6) for s in seeds): seeds.append(z)
        if len(seeds) == K: break
    initial = {z: min(range(len(seeds)), key=lambda i: geo.dist(cen[z], cen[seeds[i]])) for z in zones}
    own = {}; cl = [0.0]*len(seeds); heap = [(0, i, s, 0.0) for i, s in enumerate(seeds)]; heapq.heapify(heap)
    while heap:                                                # grow outwards; busy clusters grow more slowly
        _, i, z, d = heapq.heappop(heap)
        if z in own: continue
        own[z] = i; cl[i] += load[z]
        for n in adj[z]:
            if n not in own:
                nd = d+geo.dist(cen[z], cen[n]); heapq.heappush(heap, (nd*(1+cl[i]/T), i, n, nd))
    names = {i: f"C{i+1}" for i in range(len(seeds))}; nxt = [len(seeds)]
    mem = lambda i: [z for z in own if own[z] == i]
    L = lambda i: sum(load[z] for z in mem(i))

    def connected(zs):
        zs = set(zs)
        if not zs: return False
        st = [next(iter(zs))]; seen = set(st)
        while st:
            for n in adj[st.pop()]:
                if n in zs and n not in seen: seen.add(n); st.append(n)
        return len(seen) == len(zs)

    def radius(zs):
        x = sum(cen[z][0] for z in zs)/len(zs); y = sum(cen[z][1] for z in zs)/len(zs)
        return max(geo.dist(cen[z], (x, y)) for z in zs)

    for _ in range(4):                                         # split anything overloaded
        big = max(set(own.values()), key=L); zs = mem(big)
        if L(big) <= 1.6*T or len(zs) < 4: break
        a = max(zs, key=lambda z: geo.dist(cen[z], cen[zs[0]])); b = max(zs, key=lambda z: geo.dist(cen[z], cen[a]))
        new = nxt[0]; nxt[0] += 1; names[new] = f"C{new+1}"; side = {}; acc = {big: 0.0, new: 0.0}; h = [(0, big, a), (0, new, b)]
        inside = set(zs)
        while h:
            _, i, z = heapq.heappop(h)
            if z in side: continue
            side[z] = i; acc[i] += load[z]
            for n in adj[z]:
                if n in inside and n not in side: heapq.heappush(h, (acc[i]+geo.dist(cen[n], cen[a if i == big else b]), i, n))
        was = L(big); own.update(side)
        events.append(dict(kind="split", text=f"{names[big]} split into {names[big]} and {names[new]}: {was:.0f} rider-minutes of expected work against a target of {T:.0f}."))
    for _ in range(8):                                         # merge quiet neighbours
        best = None; ids = sorted(set(own.values()))
        for i, j in itertools.combinations(ids, 2):
            if not any(own[n] == j for z in mem(i) for n in adj[z]): continue
            s = L(i)+L(j)
            if s < .8*T and radius(mem(i)+mem(j)) <= max(2.4, reach*1.4) and (best is None or s < best[0]): best = (s, i, j)
        if not best: break
        s, i, j = best
        if L(i) < L(j): i, j = j, i
        for z in mem(j): own[z] = i
        events.append(dict(kind="merge", text=f"{names[j]} merged into {names[i]}: together they need only {s:.0f} rider-minutes."))
    moved = 0
    for _ in range(14):                                        # hand border zones from busy to quiet clusters
        best = None
        for z in own:
            i = own[z]
            for j in {own[n] for n in adj[z]}-{i}:
                gain = L(i)-L(j)-load[z]
                if load[z] > 1 and gain > .25*T and (best is None or gain > best[0]):
                    rest = [y for y in mem(i) if y != z]
                    if connected(rest) and radius(mem(j)+[z]) <= max(2.4, reach*1.4): best = (gain, z, i, j)
        if not best: break
        _, z, i, j = best; own[z] = j; moved += 1
        if moved <= 4: events.append(dict(kind="rebalance", text=f"Cell {z} moved from {names[i]} to {names[j]} to even out workload."))
    if moved > 4: events.append(dict(kind="rebalance", text=f"{moved-4} more border cells rebalanced."))
    return dict(owner=own, initial={z: names[i] for z, i in initial.items()}, names=names, events=events, target=T, cen=cen, adj=adj)


# ------------------------------------------------------------------ the run
def run(hour=20.0, riders=48, traffic=1.0, demand=1.0, batching=True, resolution="adaptive", event=False, seed=1, max_extra=8):
    hour = max(8.5, min(23.5, float(hour))); sim = Sim(traffic); rng = random.Random(f"{seed}-{hour}-{demand}-{event}")
    s = int((hour-8)*4); s = min(s, NSLOT-3)
    ev = geo.xy(12.9166, 77.6101)
    boost = {c: demand*(1+(1.6*math.exp(-geo.dist((d["x"], d["y"]), ev)**2/.7) if event else 0)) for c, d in CELLS.items()}
    live = {c: poisson(rng, 2*rate(c, hour-.25)*boost[c]) for c in CELLS}
    exp_prev = {c: seasonal(c, s-2)+seasonal(c, s-1) for c in CELLS}; exp_next = {c: seasonal(c, s)+seasonal(c, s+1) for c in CELLS}
    pred = {}
    for p in PARENTS:
        ks = geo.children(p); ratio = (sum(live[k] for k in ks)+6)/(sum(exp_prev[k] for k in ks)+6)    # shrink towards normal when data is thin
        for k in ks: pred[k] = exp_next[k]*ratio
    # orders that actually arrive in the next half hour
    orders = []
    for c, d in CELLS.items():
        for _ in range(poisson(rng, 2*rate(c, hour+.25)*boost[c])):
            cx, cy = d["x"]+rng.uniform(-.25, .25), d["y"]+rng.uniform(-.25, .25)
            ks = rng.choices(KITCHENS, [k["w"]*math.exp(-geo.dist(k["xy"], (cx, cy))/.9)+1e-6 for k in KITCHENS])[0]
            t = rng.uniform(0, WINDOW); prep = max(5, ks["prep"]+rng.gauss(0, 1.5)); trip = sim.mins(ks["xy"], (cx, cy))
            orders.append(dict(t=t, rid=ks["id"], rname=ks["name"], rxy=ks["xy"], cxy=(cx, cy), cell=c, prep=prep, ready=t+prep,
                               actual=t+max(4, prep+rng.gauss(.8, 2)), deadline=t+min(60, prep+trip+14)))
    orders.sort(key=lambda o: o["t"])
    for i, o in enumerate(orders): o["i"] = i
    # riders drift towards yesterday's demand, not today's
    cs = list(CELLS); wt = [math.sqrt(sum(HIST[c][DAYS-1][max(0, s-4):s])+.15) for c in cs]
    fleet = []
    for i in range(int(riders)):
        c = rng.choices(cs, wt)[0]; busy = rng.random() < .3
        fleet.append(dict(id=f"R{i+1:02d}", name=NAMES[i % len(NAMES)], xy=(CELLS[c]["x"]+rng.uniform(-.2, .2), CELLS[c]["y"]+rng.uniform(-.2, .2)),
                          free=rng.uniform(3, 14) if busy else 0.0, busy=busy))
    # workload, zones and clusters
    zones = make_zones(pred, resolution); owner = {k: z for z, ks in zones.items() for k in ks}
    kit = {z: 0 for z in zones}
    for k in KITCHENS:
        if k["cell"] in owner: kit[owner[k["cell"]]] += 1
    svc = 1.0*1.3/sim.kmpm+C.HANDOVER_MIN+2.5                   # typical rider-minutes per order at current traffic
    load = {z: sum(pred[k] for k in ks)*svc for z, ks in zones.items()}
    cl = cluster(zones, load, kit, riders, sim); own = cl["owner"]; names = cl["names"]
    cof = lambda xy: own.get(owner.get(geo.cell_at(*xy)), min(own.values()))
    for r in fleet: r["c0"] = cof(r["xy"])
    CAP = WINDOW*.8; info = {}
    for i in sorted(set(own.values())):
        zs = [z for z in own if own[z] == i]; ld = sum(load[z] for z in zs)
        have = sum((WINDOW-r["free"])/WINDOW for r in fleet if r["c0"] == i)
        tot = ld or 1; ctr = (sum(cl["cen"][z][0]*load[z] for z in zs)/tot, sum(cl["cen"][z][1]*load[z] for z in zs)/tot)
        info[i] = dict(id=names[i], zones=len(zs), load=round(ld), pred=round(sum(pred[k] for z in zs for k in zones[z]), 1), kitchens=sum(kit[z] for z in zs),
                       need=ld/CAP, have=have, xy=ctr, idle=sum(1 for r in fleet if r["c0"] == i and not r["busy"]))
    # repositioning: only when the work it unlocks is worth twice the ride
    moves, held = [], []; gap = {i: v["need"]-v["have"] for i, v in info.items()}
    for r in fleet: r["xy1"] = r["xy"]; r["free1"] = r["free"]
    for _ in range(len(fleet)):
        i = max(gap, key=gap.get)
        if gap[i] < .75: break
        cand = [r for r in fleet if not r["busy"] and r["xy1"] == r["xy"] and gap[r["c0"]] < -.35 and r["c0"] != i]
        if not cand:
            held.append(f"{info[i]['id']} is short by {gap[i]:.1f} riders, and no neighbouring cluster has one to spare."); break
        r = min(cand, key=lambda r: geo.dist(r["xy"], info[i]["xy"])); m = sim.mins(r["xy"], info[i]["xy"]); worth = min(CAP, gap[i]*CAP)
        if worth < 2*m or m > 14:
            held.append(f"{r['id']} stays put: the ride to {info[i]['id']} takes {m:.0f} minutes and isn't worth it."); break
        r["xy1"] = (info[i]["xy"][0]+rng.uniform(-.2, .2), info[i]["xy"][1]+rng.uniform(-.2, .2)); r["free1"] = m; gap[r["c0"]] += 1; gap[i] -= 1
        moves.append(dict(rider=r["id"], frm=info[r["c0"]]["id"], to=info[i]["id"], min=round(m, 1), km=round(sim.km(r["xy"], r["xy1"]), 2), a=r["xy"], b=r["xy1"]))
    # batching
    solo = {o["i"]: best_route(sim, [o]) for o in orders}; batches = [[o] for o in orders]; routes = {}; rejected = {}; samples = []
    if batching:
        pairs = []
        for a, b in itertools.combinations(orders, 2):
            if geo.dist(a["cxy"], b["cxy"]) > 1.1: continue
            why = None
            if geo.dist(a["rxy"], b["rxy"]) > .8: why = "Restaurants too far apart"
            elif abs(a["ready"]-b["ready"]) > 8: why = "Ready at different times"
            else:
                rt = best_route(sim, [a, b]); extra = max(rt["done"][0]-solo[a["i"]]["done"][0], rt["done"][1]-solo[b["i"]]["done"][0])
                save = solo[a["i"]]["km"]+solo[b["i"]]["km"]-rt["km"]
                if extra > max_extra: why = f"Adds more than {max_extra} minutes for a customer"
                elif rt["done"][0]+3 > a["deadline"] or rt["done"][1]+3 > b["deadline"]: why = "Would miss a delivery deadline"
                elif save < .3: why = "Saves almost no distance"
                else: pairs.append((-save, a["i"], b["i"]))
                if why and len(samples) < 6 and not any(x["why"] == why for x in samples): samples.append(dict(a=a["i"]+1, b=b["i"]+1, why=why, extra=round(extra, 1)))
            if why: rejected[why] = rejected.get(why, 0)+1
        pairs.sort(); at = {o["i"]: k for k, o in enumerate(orders)}
        for _, x, y in pairs:
            i, j = at[x], at[y]
            if i == j or len(batches[i])+len(batches[j]) > 3: continue
            grp = batches[i]+batches[j]; rt = best_route(sim, grp)
            extra = max(rt["done"][k]-solo[o["i"]]["done"][0] for k, o in enumerate(grp))
            before = sum((routes[g] if g in routes else solo[batches[g][0]["i"]])["km"] for g in (i, j))
            if extra > max_extra or any(rt["done"][k]+3 > o["deadline"] for k, o in enumerate(grp)) or before-rt["km"] < .2: continue
            batches[i] = grp; batches[j] = []; routes.pop(j, None); routes[i] = rt
            for o in grp: at[o["i"]] = i
    jobs = []
    for k, b in enumerate(batches):
        if b:
            rt = routes.get(k) or solo[b[0]["i"]]; f = b[rt["seq"][0][1]]
            jobs.append(dict(orders=b, route=rt, start=f["rxy"], ready=f["ready"], naive_km=best_route(sim, b, True)["km"] if len(b) > 1 else rt["km"]))
    jobs.sort(key=lambda j: j["ready"])

    def execute(job, r, pos, free, depart_from):
        """Ride the route using actual (not predicted) kitchen times."""
        leave = max(free, depart_from); t = leave; dist = 0; wait = 0; done = []; ts = [pos]
        for kind, i in job["route"]["seq"]:
            o = job["orders"][i]; to = o["rxy"] if kind == "p" else o["cxy"]
            d = sim.km(pos, to); dist += d; t += d/sim.kmpm; pos = to; ts.append(to)
            if kind == "p":
                if o["actual"] > t: wait += o["actual"]-t; t = o["actual"]
                t += C.HANDOVER_MIN/2
            else: t += C.HANDOVER_MIN/2; done.append((o, t))
        return dict(rider=r["id"], leave=leave, end=t, pos=pos, km=dist, wait=wait, done=done, path=ts, job=job)

    def tally(trips, extra_km, extra_min, promise):
        n = sum(len(t["done"]) for t in trips) or 1; kms = sum(t["km"] for t in trips)+extra_km; eng = sum(t["end"]-t["leave"] for t in trips)+extra_min
        wait = sum(t["wait"] for t in trips); late = [t2 <= o["deadline"] for t in trips for o, t2 in t["done"]]
        err = [abs(promise[o["i"]]-(t2-o["t"])) for t in trips for o, t2 in t["done"]]; dur = sorted(t2-o["t"] for t in trips for o, t2 in t["done"])
        return dict(orders=n, avg_min=round(sum(dur)/n, 1), p90=round(dur[int(.9*(n-1))], 1), on_time=round(100*sum(late)/n, 1), km_per_order=round(kms/n, 2),
                    cost=round((kms*C.COST_PER_KM+eng*C.COST_PER_RIDER_MIN)/n, 1), wait=round(wait/n, 1), per_hour=round(n/(eng/60), 2), util=round(100*(eng-wait)/eng, 1),
                    eta_err=round(sum(err)/n, 1), trips=len(trips), batched=round(100*sum(len(t["done"]) for t in trips if len(t["done"]) > 1)/n, 1))

    # baseline: nearest free rider at the moment of ordering, one order per trip
    st = {r["id"]: [r["xy"], r["free"]] for r in fleet}; base = []; bp = {}
    for o in orders:
        fr = [r for r in fleet if st[r["id"]][1] <= o["t"]] or [min(fleet, key=lambda r: st[r["id"]][1])]
        r = min(fr, key=lambda r: geo.dist(st[r["id"]][0], o["rxy"])); x = st[r["id"]]
        tr = execute(dict(orders=[o], route=solo[o["i"]]), r, x[0], x[1], o["t"]); base.append(tr); st[r["id"]] = [tr["pos"], tr["end"]]
        bp[o["i"]] = o["prep"]+sim.mins(o["rxy"], o["cxy"])+C.HANDOVER_MIN+C.ETA_BUFFER_MIN
    # proposed: rolling five-minute assignment over all riders, timed to meet the food
    st = {r["id"]: [r["xy1"], r["free1"]] for r in fleet}; trips = []; pp = {}; cross = 0; example = None
    k = 0
    while k < len(jobs):
        w = [j for j in jobs[k:k+len(fleet)] if j["ready"] <= jobs[k]["ready"]+5]; k += len(w); cost = []
        for j in w:
            row = []
            for r in fleet:
                pos, free = st[r["id"]]; m = sim.mins(pos, j["start"]); arrive = max(free, j["orders"][0]["t"])+m; slip = max(0, arrive-j["ready"])
                late = sum(max(0, j["route"]["done"][i]+slip+2-o["deadline"]) for i, o in enumerate(j["orders"]))
                row.append(m*1.4+slip*1.6*len(j["orders"])+late*4+(1 if cof(pos) != cof(j["start"]) else 0))
            cost.append(row)
        for j, a, row in zip(w, hungarian(cost), cost):
            r = fleet[a]; pos, free = st[r["id"]]; m = sim.mins(pos, j["start"])
            near = min(fleet, key=lambda x: geo.dist(st[x["id"]][0], j["start"]))
            if not example and near is not r and st[near["id"]][1] > 1:
                example = dict(order=j["orders"][0]["i"]+1, chosen=r["id"], chosen_km=round(sim.km(pos, j["start"]), 1), nearest=near["id"], nearest_km=round(sim.km(st[near["id"]][0], j["start"]), 1),
                               nearest_free=round(max(0, st[near["id"]][1]-j["ready"]+sim.mins(st[near["id"]][0], j["start"])), 1))
            if cof(pos) != cof(j["start"]): cross += 1
            slip = max(0, max(free, j["orders"][0]["t"])+m-j["ready"])
            tr = execute(j, r, pos, free, max(min(o["t"] for o in j["orders"]), j["ready"]-m-.5)); trips.append(tr); st[r["id"]] = [tr["pos"], tr["end"]]
            for i, o in enumerate(j["orders"]): pp[o["i"]] = j["route"]["done"][i]-o["t"]+slip+C.HANDOVER_MIN/2+.8
    bm = tally(base, 0, 0, bp); om = tally(trips, sum(m["km"] for m in moves), sum(m["min"] for m in moves), pp)
    R = lambda p: [round(p[0], 3), round(p[1], 3)]
    trip_of = {o["i"]: (n, t["rider"]) for n, t in enumerate(trips) for o in t["job"]["orders"]}
    rider_jobs = {}
    for t in trips: rider_jobs[t["rider"]] = rider_jobs.get(t["rider"], 0)+len(t["done"])
    clusters = []
    for i, v in info.items():
        after = v["have"]+sum(m["to"] == v["id"] for m in moves)-sum(m["frm"] == v["id"] for m in moves); g = v["need"]-after
        clusters.append(dict(v, xy=R(v["xy"]), need=round(v["need"], 1), have=round(v["have"], 1), after=round(after, 1), gap=round(g, 1), status="short" if g > .75 else "surplus" if g < -.75 else "balanced"))
    zv = []
    for z, ks in zones.items():
        zk = [k for k in KITCHENS if k["cell"] in ks]; na = [t2-o["t"] for t in trips for o, t2 in t["done"] if o["cell"] in ks]
        nr = sum(1 for r in fleet if geo.cell_at(*r["xy"]) in ks); pz = sum(pred[k] for k in ks); mix = {}
        for k in ks:
            tw = sum(w for w, _ in CELLS[k]["mix"]) or 1
            for w, p in CELLS[k]["mix"]:
                for cu, sh in CUISINE_MIX[p].items(): mix[cu] = mix.get(cu, 0)+pred[k]*w/tw*sh
        ll = geo.latlng(*cl["cen"][z])
        zv.append(dict(id=z, res=9 if len(ks) == 1 else 8, cells=[R((CELLS[k]["x"], CELLS[k]["y"])) for k in ks], lat=round(ll[0], 4), lng=round(ll[1], 4), hist=round(sum(exp_next[k] for k in ks), 1),
                       live=sum(live[k] for k in ks), pred=round(pz, 1), kitchens=len(zk), kitchen_names=[k["name"] for k in zk if k["named"]], riders=nr, workload=round(load[z]), capacity=round(nr*CAP/svc, 1),
                       avg_min=round(sum(na)/len(na), 1) if na else None, cluster=names[own[z]], initial=cl["initial"][z], cuisines={c: round(v, 1) for c, v in sorted(mix.items(), key=lambda x: -x[1])}))
    kd = {}
    for c, p in pred.items():
        ws = [(k, k["w"]*math.exp(-geo.dist(k["xy"], (CELLS[c]["x"], CELLS[c]["y"]))/.9)) for k in KITCHENS]; tw = sum(w for _, w in ws)
        for k, w in ws: kd[k["id"]] = kd.get(k["id"], 0)+p*w/tw
    trend = [dict(h=8+q/4, v=round(sum(seasonal(c, q)+seasonal(c, min(NSLOT-1, q+1)) for c in CELLS), 1)) for q in range(0, NSLOT-1, 2)]
    return dict(params=dict(hour=hour, riders=int(riders), traffic=traffic, demand=demand, batching=batching, resolution=resolution, event=event, seed=seed, max_extra=max_extra), edge=geo.EDGE,
                zones=zv, clusters=clusters, events=cl["events"], target=round(cl["target"]), moves=[dict(m, a=R(m["a"]), b=R(m["b"])) for m in moves], held=held,
                kitchens=[dict(id=k["id"], name=k["name"], xy=R(k["xy"]), inside=k["cell"] in CELLS, named=k["named"], pred=round(kd[k["id"]], 1)) for k in KITCHENS],
                riders=[dict(id=r["id"], name=r["name"], xy=R(r["xy"]), xy1=R(r["xy1"]), busy=r["busy"], moved=r["xy"] != r["xy1"], orders=rider_jobs.get(r["id"], 0)) for r in fleet],
                orders=[dict(n=o["i"]+1, xy=R(o["cxy"]), rxy=R(o["rxy"]), r=o["rname"], trip=trip_of[o["i"]][0], rider=trip_of[o["i"]][1], t=round(o["t"])) for o in orders],
                trips=[dict(rider=t["rider"], orders=[o["i"]+1 for o in t["job"]["orders"]], path=[R(p) for p in t["path"]], km=round(t["km"], 2), naive_km=round(t["job"]["naive_km"], 2), route_km=round(t["job"]["route"]["km"], 2)) for t in trips],
                rejected=sorted(([k, v] for k, v in rejected.items()), key=lambda x: -x[1]), samples=samples, cross=cross, example=example, backtest=backtest(), trend=trend,
                baseline=bm, optimised=om, peak=max(trend, key=lambda x: x["v"])["h"], svc=round(svc, 1), _raw=dict(fleet=fleet, orders=orders, info=info, own=own, owner=owner, names=names, sim=sim, pred=pred, moves=moves))


# ------------------------------------------------- hooks used by the customer app
_state = {}
def current():
    """Engine state for right now, refreshed every ten minutes."""
    from .core import now
    t = time.localtime(now()); h = max(8.5, min(23.0, t.tm_hour+t.tm_min/60)); key = (t.tm_yday, round(h*6))
    if _state.get("key") != key: _state.update(key=key, run=run(hour=round(h*6)/6))
    return _state["run"]


def zone_delay(lat, lng):
    """Extra minutes when the customer's cluster is short of riders. Zero when it isn't."""
    raw = current()["_raw"]; c = raw["own"].get(raw["owner"].get(geo.cell_at(*geo.xy(lat, lng))))
    if c is None: return 0
    cid = raw["names"][c]; k = next(x for x in current()["clusters"] if x["id"] == cid)
    return max(0, min(8, round(2.5*k["gap"])))


def fulfil_order(rpt, cpt, prep, pooled=False):
    """Run one customer order through the engine: cell, cluster, rider, batch and route."""
    s = current(); raw = s["_raw"]; sim = raw["sim"]; a, b = geo.xy(*rpt), geo.xy(*cpt); cell = geo.cell_at(*b); z = raw["owner"].get(cell)
    o = dict(i=-1, t=0, prep=prep, ready=prep, actual=prep, rxy=a, cxy=b, deadline=prep+sim.mins(a, b)+20)
    rows = sorted(((sim.mins(r["xy1"], a)+max(0, r["free1"]+sim.mins(r["xy1"], a)-prep)*1.6, r) for r in raw["fleet"]), key=lambda x: x[0])
    r = rows[0][1]; near = min(raw["fleet"], key=lambda x: geo.dist(x["xy1"], a)); solo = best_route(sim, [o]); batch = None
    if pooled:
        for p in raw["orders"]:
            if geo.dist(p["cxy"], b) > 1.1 or geo.dist(p["rxy"], a) > .8: continue
            q = dict(p, ready=prep+min(3, abs(p["prep"]-prep)), deadline=1e9); rt = best_route(sim, [o, q]); extra = rt["done"][0]-solo["done"][0]
            save = solo["km"]+best_route(sim, [q])["km"]-rt["km"]
            if extra <= 8 and save > .3 and (not batch or save > batch["km_saved"]): batch = dict(with_order=p["i"]+1, extra_min=round(max(0, extra), 1), km_saved=round(save, 1))
    trip = solo["km"]
    return dict(cell=geo.cell_id(cell), zone=z, cluster=raw["names"][raw["own"][z]] if z else None, predicted=round(sum(raw["pred"].get(k, 0) for k in geo.children(geo.parent(cell))), 1),
                rider=dict(id=r["id"], name=r["name"], km=round(sim.km(r["xy1"], a), 1)), considered=len(raw["fleet"]), nearest=dict(id=near["id"], km=round(sim.km(near["xy1"], a), 1)),
                batch=batch, trip_km=round(trip, 1), travel_min=round(sim.mins(a, b)+(batch["extra_min"] if batch else 0), 1))
