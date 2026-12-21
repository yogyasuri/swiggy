"""Search, personalisation, nutrition and budget combinations. Transparent rules, not a trained model."""
import difflib, itertools, re, time
from . import config as C, core
from .core import now, rs
from .catalog import RESTAURANTS, ITEMS, IM, CUISINES

NUM = {"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"myself":1,"me":1}
STOP = set("""a an the find me my some something suggest show get give want need i i'd i'll have for with and or to in of is it that please can could you would like restaurant restaurants
delivering delivery deliver within under below less than meal meals food dish dishes order ordering eat good best nice near nearby from at on up around about minutes mins min people person
rupees rs inr option options any more tonight today now previous last similar same filling dinner lunch breakfast snack snacks late night cheap budget hungry beverage drink drinks recommend looking what
should whats craving feel feeling us we our high low rich calorie calories protein healthy light balanced vegetarian veg vegan nonveg non only spicy hot sweet dessert cart add make be a's sources source
another other else different cheaper it's swiggy using per head each total""".split())
FOOD_WORDS = {"chicken","egg","eggs","kebab","mutton","fish"}


def parse(text, drop=()):
    t = " "+text.lower().replace(",", "").replace("₹", " rs ")+" "; q = dict(text=text, chips=[])
    def chip(key, label, **kv):
        if key not in drop: q.update(kv); q["chips"].append(dict(key=key, label=label))
    m = re.search(r"(?:under|below|less than|within|upto|up to|max(?:imum)?|budget(?: of)?|have|for|around)\s*(?:rs\.?|inr)\s*(\d{2,5})", t) or \
        re.search(r"(?:under|below|less than|upto|up to|budget(?: of)?|have)\s*(\d{2,5})(?!\s*(?:min|people|person|cal|kcal))", t) or re.search(r"(?:rs\.?|inr)\s*(\d{2,5})|(\d{2,5})\s*(?:rs|rupees|bucks)", t)
    if m:
        b = int(next(g for g in m.groups() if g)); each = bool(re.search(r"\b(each|per (?:head|person))\b", t))
        chip("budget", f"Under {rs(b)}"+(" each" if each else ""), budget=b, each=each)
    m = re.search(r"\b(\d{1,2}|one|two|three|four|five|six|seven|eight)\s*(?:people|persons?|of us|friends)\b", t) or re.search(r"\bfor (\d{1,2}|two|three|four|five|six|seven|eight)\b(?!\s*(?:rs|rupees|min))", t)
    if m:
        n = int(m[1]) if m[1].isdigit() else NUM[m[1]]
        if 1 <= n <= 12: chip("people", f"For {n}", people=n)
    m = re.search(r"(\d{1,2})\s*(?:-?\s*)(?:min|mins|minutes)\b", t)
    if m: chip("time", f"Within {m[1]} min", time=int(m[1]))
    if re.search(r"\bnon[- ]?veg(?:etarian)?\b", t): chip("diet", "Non-veg", diet="nonveg")
    elif re.search(r"\b(veg|vegetarian|vegan)\b", t): chip("diet", "Vegetarian", diet="veg")
    if re.search(r"\bprotein\b", t): chip("protein", "High protein", goal="protein")
    elif re.search(r"\b(low(?:er)?[- ]?calorie|light|low cal)\b", t): chip("lowcal", "Lower calorie", goal="lowcal")
    elif re.search(r"\b(balanced|healthy)\b", t): chip("balanced", "Balanced", goal="balanced")
    if re.search(r"\b(filling|hungry|heavy)\b", t): chip("filling", "Filling", filling=True)
    if re.search(r"\bspicy\b", t): chip("spicy", "Spicy", spicy=True)
    if re.search(r"\b(dessert|something sweet|sweet tooth)\b", t): chip("dessert", "Dessert", dessert=True)
    if re.search(r"\b(with|and|plus) (?:a |some |an? )?(?:cold |hot )?(beverage|drink|coffee|tea|lassi|juice|chai)\b", t): chip("beverage", "With a drink", beverage=True)
    for w in ("breakfast","lunch","dinner"):
        if w in t: chip("meal", w.title(), meal=w)
    if re.search(r"\b(previous|last|usual|similar)\b.*\b(order|meal)\b|my usual", t): chip("similar", "Like your last order", similar=True)
    for c in CUISINES:
        if re.search(rf"\b{re.escape(c.lower())}\b", t): chip("cuisine", c, cuisine=c); t = t.replace(c.lower(), " ")
    words = [w for w in re.findall(r"[a-z][a-z&']+", t.replace("-", " ")) if w not in STOP]
    if q.get("beverage"): words = [w for w in words if w not in ("coffee","tea","lassi","juice","chai","cold")]
    q["words"] = words
    if any(w in FOOD_WORDS for w in words) and "diet" not in q: q["diet"] = "egg" if set(words) & FOOD_WORDS <= {"egg","eggs"} else "nonveg_ok"
    return q


VOC = {}
def _hay(it):
    if it["id"] not in VOC:
        r = RESTAURANTS[it["rid"]]
        VOC[it["id"]] = [(3, re.findall(r"[a-z]+", it["name"].lower())), (1.6, re.findall(r"[a-z]+", it["category"].lower()+" "+" ".join(r["cuisines"]).lower())), (1.4, re.findall(r"[a-z]+", r["name"].lower())), (.6, re.findall(r"[a-z]+", it["desc"].lower()))]
    return VOC[it["id"]]


def _match(word, hay):
    best = 0; w = word.rstrip("s") if len(word) > 3 else word
    for wt, toks in hay:
        for t in toks:
            if t == word or t == w: best = max(best, wt)
            elif len(w) >= 2 and t.startswith(w): best = max(best, wt*.85)
            elif len(w) >= 4 and abs(len(t)-len(w)) <= 2 and difflib.SequenceMatcher(None, t, w).ratio() >= .8: best = max(best, wt*.6)
    return best


def allowed(diet, it):
    if diet in ("any", None, "nonveg_ok"): return True
    if diet == "nonveg": return it["diet"] == "nonveg"
    return it["diet"] == "veg" or (diet == "egg" and it["diet"] == "egg")


def is_meal(it): return not (it["beverage"] or it["dessert"] or it["side"])


# ------------------------------------------------------------ customer profile
def profile(u):
    """What past orders say about this customer, with recent orders counting for more."""
    cu, re_, it, n = {}, {}, {}, 0
    if not u["prefs"]["personalise"] or u.get("_anon"): return dict(cuisine={}, rest={}, item={}, times={}, n=0)
    times = {}
    for o in u["orders"]:
        w = .5**((now()-o["placed_at"])/86400/14); n += 1; h = time.localtime(o["placed_at"]).tm_hour
        if not o["rid"]: continue
        re_[o["rid"]] = re_.get(o["rid"], 0)+w
        for c in RESTAURANTS[o["rid"]]["cuisines"]: cu[c] = cu.get(c, 0)+w
        for l in o["lines"]: it[l["item_id"]] = it.get(l["item_id"], 0)+w; times.setdefault(l["item_id"], []).append(h)
    top = lambda d: {k: v/max(d.values()) for k, v in d.items()} if d else {}
    return dict(cuisine=top(cu), rest=top(re_), item=top(it), times=times, n=n)


def meal_now(h=None):
    h = time.localtime(now()).tm_hour if h is None else h
    return "breakfast" if 5 <= h < 11 else "lunch" if h < 16 else "snack" if h < 19 else "dinner"


FITS = {"breakfast": {"Breakfast","Dosa","Parathas"}, "snack": {"Snacks","Rolls","Momos","Light Meals","Burgers"},
        "lunch": {"Thali","Rice Bowls","Meals","Bowls","Biryani","Rice","Combos","Salads"}, "dinner": {"Thali","Rice Bowls","Meals","Bowls","Biryani","Mains","Noodles","Pizza","Combos","Rolls","Parathas"}}


def goal_fit(goal, it):
    n = it["nutrition"]
    if not n: return 0
    if goal == "protein": return min(1, n["protein"]/30)*min(1, (n["protein"]*4/max(1, n["kcal"]))/.18)
    if goal == "lowcal": return max(0, 1-n["kcal"]/650)
    if goal == "balanced":
        k = max(1, n["protein"]*4+n["carbs"]*4+n["fat"]*9); return max(0, 1-abs(n["protein"]*4/k-.2)*2.5-abs(n["fat"]*9/k-.28)*2)
    return 0


def score(u, p, it, pay=None, meal=None, goal=None):
    """Weighted features. The largest contributor becomes the explanation, so reasons are never decorative."""
    r = RESTAURANTS[it["rid"]]; pr = dict(u["prefs"], cuisines=[], fav_restaurants=[], goal="none", personalise=False) if u.get("_anon") else u["prefs"]; meal = meal or meal_now(); goal = goal or pr["goal"]; f = {}
    cu = max([p["cuisine"].get(c, 0) for c in r["cuisines"]]+[.7 if c in pr["cuisines"] else 0 for c in r["cuisines"]])
    f["repeat"] = 1.5*p["item"].get(it["id"], 0); f["rest"] = .8*max(p["rest"].get(r["id"], 0), .8 if r["id"] in pr["fav_restaurants"] else 0)
    f["cuisine"] = 1.1*cu; f["meal"] = .9 if it["category"] in FITS[meal] else 0
    f["goal"] = 1.2*goal_fit(goal, it) if goal != "none" else 0; f["rating"] = .5*(r["rating"]-3.5)
    if pay is not None: f["budget"] = .8 if pay <= pr["budget"] else -.012*(pay-pr["budget"])
    f["popular"] = .3 if it["popular"] else 0
    seen = [w for s in u["searches"][:5] for w in s["words"]] if pr["personalise"] else []
    f["search"] = .7 if any(_match(w, _hay(it)[:1]) > 2 for w in seen) else 0
    why = max(("repeat","rest","cuisine","goal","budget","search","meal"), key=lambda k: f.get(k, 0)); n = it["nutrition"]; h = p["times"].get(it["id"], [])
    evening = lambda: {"breakfast":"in the morning","lunch":"around lunch","snack":"in the early evening","dinner":"in the evening"}[meal_now(h[0])] if h else ""
    text = {"repeat": f"You've ordered this {len(h)} time{'s' if len(h) != 1 else ''}, usually {evening()}", "rest": f"From {r['name']}, one of your regulars",
            "cuisine": f"You often choose {max(r['cuisines'], key=lambda c: p['cuisine'].get(c, 0) or (.7 if c in pr['cuisines'] else 0))} food",
            "goal": {"protein": f"{n['protein']} g protein" if n else "", "lowcal": f"{n['kcal']} kcal" if n else "", "balanced": "Good balance of protein, carbs and fat"}.get(goal, "")+" fits your goal",
            "budget": f"Within your {rs(pr['budget'])} budget, all charges included", "search": "Matches something you searched for", "meal": f"Popular for {meal}"}[why]
    return sum(f.values()), text


def pool(u, diet=None, meals=True):
    d = diet or u["prefs"]["diet"]
    return [i for i in ITEMS.values() if i["in_stock"] and RESTAURANTS[i["rid"]]["open"] and allowed(d, i) and (not meals or is_meal(i)) and i["serves"] == 1]


def recommend(u, n=8, exclude=()):
    p = profile(u); out = []
    for i in pool(u):
        if i["id"] in exclude or i["id"] in u["dismissed"]: continue
        pay = core.payable(u, [(i["id"], 1)]); s, why = score(u, p, i, pay); out.append((s, why, i))
    out.sort(key=lambda x: -x[0]); per = {}; res = []
    for s, why, i in out:                       # at most two dishes per restaurant keeps the row varied
        if per.get(i["rid"], 0) < 2: per[i["rid"]] = per.get(i["rid"], 0)+1; res.append(core.item_view(u, i, why, round(s, 2)))
        if len(res) == n: break
    return res


def usuals(u):
    """Likely repeats: how often, how recently, and how close to the usual hour."""
    if not u["prefs"]["personalise"]: return []
    seen = {}; h = time.localtime(now()).tm_hour
    for o in u["orders"]:
        if not o["lines"]: continue
        k = (o["rid"], tuple(sorted(l["item_id"] for l in o["lines"]))); s = seen.setdefault(k, dict(order=o, n=0, s=0, hours=[])); oh = time.localtime(o["placed_at"]).tm_hour
        gap = min(abs(oh-h), 24-abs(oh-h)); s["n"] += 1; s["hours"].append(oh); s["s"] += .5**((now()-o["placed_at"])/86400/14)*(1.6 if gap <= 2 else 1)
    out = []
    for s in sorted(seen.values(), key=lambda s: -s["s"])[:6]:
        o = s["order"]; r = RESTAURANTS[o["rid"]]; items = [(l["item_id"], l["qty"]) for l in o["lines"]]; near = min(s["hours"], key=lambda x: abs(x-h)); ok = all(ITEMS[i]["in_stock"] for i, _ in items) and r["open"]
        c = core.empty_cart(); c.update(rid=o["rid"], use_reward=False, items=[dict(item_id=l["item_id"], qty=l["qty"], opts=l["opts"]) for l in o["lines"]])
        t = time.strftime("%-I %p", time.struct_time((2024,1,1,near,0,0,0,1,0)))
        out.append(dict(order=o["id"], restaurant=r["name"], rid=r["id"], open=r["open"], art=ITEMS[items[0][0]]["art"], items=[f"{q} × {ITEMS[i]['name']}" if q > 1 else ITEMS[i]["name"] for i, q in items],
                        total=core.quote(u, c, light=True)["total"], available=ok, eta=core.eta(u, r), reason=f"Ordered {s['n']} times, often around {t}" if s["n"] > 1 else f"Ordered once, around {t}"))
    return out


def by_budget(u, cap, n=12):
    """Dishes whose full delivered price fits, not just the menu price."""
    p = profile(u); xs = []
    for i in pool(u):
        pay = core.payable(u, [(i["id"], 1)]); s, why = score(u, p, i, pay); xs.append((pay, s, i, why if "budget" not in why else None))
    fit = sorted((x for x in xs if x[0] <= cap), key=lambda x: -x[1]); near = min((x[0] for x in xs), default=None); res = []; per = {}
    for pay, s, i, why in fit:
        if per.get(i["rid"], 0) < 3: per[i["rid"]] = per.get(i["rid"], 0)+1; res.append(core.item_view(u, i, why))
    return dict(cap=cap, count=len(fit), items=res[:n], cheapest=near)


# ------------------------------------------------------------------ combinations
def combos(u, q, rids=None, n=4):
    """Best baskets from one restaurant that fit the budget with every charge counted."""
    people = q.get("people") or 1; each = q.get("each"); cap = (q.get("budget") or u["prefs"]["budget"]*people*1.2)*(people if each else 1)
    diet = q.get("diet") or u["prefs"]["diet"]; p = profile(u); out = []; pay_of = {}
    for r in RESTAURANTS.values():
        if not r["open"] or (rids is not None and r["id"] not in rids) or (q.get("cuisine") and q["cuisine"] not in r["cuisines"]): continue
        e = core.eta(u, r)
        if q.get("time") and e["minutes"] > q["time"]: continue
        menu = [i for i in ITEMS.values() if i["rid"] == r["id"] and i["in_stock"] and allowed(diet, i)]; val = {}
        for i in menu:
            s, _ = score(u, p, i, None, q.get("meal"), q.get("goal"))
            if q.get("words"):
                m = sum(_match(w, _hay(i)) for w in q["words"]); s += m*1.5
            if q.get("filling"): s += 1 if i["filling"] else -.6
            if q.get("goal"): s += 1.6*goal_fit(q["goal"], i)
            if q.get("spicy"): s += .8 if i["spicy"] else -.2
            val[i["id"]] = s
        mains = sorted((i for i in menu if is_meal(i)), key=lambda i: -val[i["id"]]); one = [i for i in mains if i["serves"] == 1][:7]; big = [i for i in mains if i["serves"] > 1]
        if q.get("dessert"): one = sorted((i for i in menu if i["dessert"]), key=lambda i: -val[i["id"]])[:5]
        drinks = sorted((i for i in menu if i["beverage"]), key=lambda i: -val[i["id"]])[:4]; bases = []
        for a, b in itertools.combinations_with_replacement(one, 2):
            k = (people+1)//2; picks = {a["id"]: k}; picks[b["id"]] = picks.get(b["id"], 0)+people-k
            bases.append({i: v for i, v in picks.items() if v})
        for g in big:
            if g["serves"] >= people: bases.append({g["id"]: 1})
            else: bases += [{g["id"]: 1, a["id"]: people-g["serves"]} for a in one[:3]]
        opts = [[d] for d in drinks] if q.get("beverage") else [[]]+[[d] for d in drinks[:2]]
        for b in {tuple(sorted(x.items())): x for x in bases}.values():
            for dr in opts:
                picks = list(b.items())+[(d["id"], people) for d in dr]; pay = core.payable(u, picks)
                if pay > cap: continue
                mains_v = sum(val[i]*k for i, k in b.items())/sum(b.values()); variety = .25 if len(b) > 1 and people > 1 else 0
                s = mains_v+variety+(.3 if dr and not q.get("beverage") else 0)-.004*max(0, e["minutes"]-25)-(.4 if q.get("budget") and pay < cap*.45 else 0)-.35*pay/cap
                out.append((s, picks, pay, r, e))
    out.sort(key=lambda x: -x[0]); res = []; used = set()
    for s, picks, pay, r, e in out:
        key = r["id"]
        if key in used and len({x[3]["id"] for x in out}) >= n: continue
        if any(x["restaurant"]["id"] == key and x["items"][0]["id"] == picks[0][0] for x in res): continue
        used.add(key); its = [dict(id=i, name=ITEMS[i]["name"], qty=k, price=ITEMS[i]["price"], diet=ITEMS[i]["diet"], art=ITEMS[i]["art"]) for i, k in picks]; nt = [ITEMS[i]["nutrition"] for i, _ in picks]
        tot = {k: sum(x[k]*q_ for x, (_, q_) in zip(nt, picks)) for k in ("kcal","protein")} if all(nt) else None
        bits = []
        if q.get("goal") == "protein" and tot: bits.append(f"{round(tot['protein']/people)} g protein"+(" each" if people > 1 else ""))
        if q.get("filling") and all(ITEMS[i]["filling"] for i, _ in picks if is_meal(ITEMS[i])): bits.append("a full plate, not a snack")
        if any(p["rest"].get(r["id"], 0) > .5 for _ in (0,)): bits.append("from a place you order from often")
        bits.append(f"{rs(cap-pay)} under your budget" if q.get("budget") and cap-pay >= 1 else f"{rs(pay)} with every charge included")
        res.append(dict(items=its, restaurant=core.rest_view(u, r), total=pay, per_person=round(pay/people), eta=e, nutrition=tot, estimate=any(x and x["src"] == "estimate" for x in nt), reason=", ".join(bits)[:1].upper()+", ".join(bits)[1:], score=round(s, 2)))
        if len(res) == n: break
    return res


# ----------------------------------------------------------------------- search
def search(u, text, drop=(), f=None):
    f = f or {}; q = parse(text, drop); note = None; prefs = u["prefs"]
    diet = f.get("diet") or q.get("diet")
    if q.get("diet") in ("nonveg","nonveg_ok","egg") and prefs["diet"] == "veg" and not f.get("diet"): note = "Your vegetarian preference is paused for this search."
    diet = diet or prefs["diet"]; budget = f.get("budget") or q.get("budget"); tmax = f.get("time") or q.get("time"); people = q.get("people") or 1
    p = profile(u); dishes = []; rs_hit = {}; sim = None
    if q.get("similar"):
        last = next((o for o in u["orders"] if o["lines"]), None)
        if last: sim = ITEMS[last["lines"][0]["item_id"]]; note = f"Compared with {sim['name']} from {last['restaurant']}."
    structured = any(k in q for k in ("budget","goal","filling","spicy","dessert","similar","meal","time","cuisine","diet"))
    for i in ITEMS.values():
        r = RESTAURANTS[i["rid"]]
        if not allowed(diet, i): continue
        m = 0
        if q["words"]:
            hits = [_match(w, _hay(i)) for w in q["words"]]
            if min(hits) == 0 and sum(h > 0 for h in hits) < max(1, len(hits)-1): continue
            m = sum(hits)
            if not m: continue
        elif not structured: continue
        if q.get("cuisine") and q["cuisine"] not in r["cuisines"]: continue
        if q.get("spicy") and not i["spicy"]: continue
        if q.get("dessert") and not i["dessert"]: continue
        if q.get("filling") and not i["filling"]: continue
        if not q["words"] and not q.get("dessert") and not is_meal(i): continue
        if q.get("goal") and not i["nutrition"]: continue
        if q.get("goal") == "protein" and i["nutrition"]["protein"] < 18: continue
        if q.get("goal") == "lowcal" and i["nutrition"]["kcal"] > 400: continue
        if sim and (i["id"] == sim["id"] or (i["category"] != sim["category"] and not set(r["cuisines"]) & set(RESTAURANTS[sim["rid"]]["cuisines"]))): continue
        e = core.eta(u, r)
        if tmax and e["minutes"] > tmax: continue
        if f.get("rating") and r["rating"] < f["rating"]: continue
        if not r["open"] and not q["words"]: continue
        pay = core.payable(u, [(i["id"], 1)])
        cap = budget if people == 1 or q.get("each") else None
        if cap and pay > cap: continue
        s, why = score(u, p, i, pay, q.get("meal"), q.get("goal")); s += m*1.8+(0 if i["in_stock"] and r["open"] else -6)
        if q.get("goal"): why = {"protein": f"{i['nutrition']['protein']} g protein for {rs(pay)} delivered", "lowcal": f"{i['nutrition']['kcal']} kcal", "balanced": "Good balance of protein, carbs and fat"}[q["goal"]]; s += 1.5*goal_fit(q["goal"], i)
        if sim: s += 1.5 if i["category"] == sim["category"] else 0; why = f"Similar to {sim['name']}"+(", and costs less" if i["price"] < sim["price"] else "")
        dishes.append((s, pay, e["minutes"], r["rating"], core.item_view(u, i, why)))
        rs_hit[r["id"]] = max(rs_hit.get(r["id"], -9), s)
    sk = f.get("sort") or "relevance"
    dishes.sort(key={"price": lambda x: x[1], "time": lambda x: x[2], "rating": lambda x: -x[3]}.get(sk, lambda x: -x[0]))
    rest = [r for r in RESTAURANTS.values() if (r["id"] in rs_hit or (q["words"] and all(_match(w, [(1, re.findall('[a-z]+', r['name'].lower()+' '+' '.join(r['cuisines']).lower()))]) for w in q["words"])))
            and not (tmax and core.eta(u, r)["minutes"] > tmax) and not (f.get("rating") and r["rating"] < f["rating"]) and not (diet == "veg" and f.get("pure_veg") and not r["pure_veg"])]
    rest.sort(key=lambda r: (not r["open"], -rs_hit.get(r["id"], 0)))
    if q["words"]:
        im = sorted(((sum(_match(w, [(3, re.findall("[a-z]+", x["name"].lower())), (1, re.findall("[a-z]+", x["category"].lower()))]) for w in q["words"]), x) for x in IM.values()), key=lambda t: -t[0])
        im = [x for m, x in im if m > 1 and all(_match(w, [(1, re.findall("[a-z]+", (x["name"]+" "+x["category"]).lower()))]) for w in q["words"])][:8]
    else: im = []
    want = bool(q.get("budget") and not q["words"]) or people > 1 or q.get("beverage")
    cb = combos(u, dict(q, diet=diet, budget=budget, time=tmax), n=3) if want else []
    if text.strip():
        u["searches"] = [dict(text=text.strip()[:80], words=q["words"])]+[s for s in u["searches"] if s["text"].lower() != text.strip().lower()][:7]
        core.track(u, "searches")
        if budget: core.track(u, "searches_budget")
    return dict(q=text, chips=q["chips"], note=note, dishes=[d[4] for d in dishes[:24]], total=len(dishes), restaurants=[core.rest_view(u, r) for r in rest[:8]], products=im, combos=cb, people=people)


def suggest(u, text):
    t = text.strip().lower()
    if not t:
        return dict(recent=[s["text"] for s in u["searches"][:5]], ideas=["Filling veg meal under ₹200","High-protein dinner","Meal for three under ₹500","Similar to my last order","Something within 30 minutes"], items=[])
    out = []; last = t.split()[-1]
    for i in ITEMS.values():
        n = i["name"].lower()
        if (n.startswith(t) or any(w.startswith(t) for w in n.split()) or t in n) and allowed(u["prefs"]["diet"], i) and not any(o["label"] == i["name"] for o in out): out.append(dict(kind="dish", label=i["name"], sub=f"Dish, {RESTAURANTS[i['rid']]['name']}", art=i["art"], rank=0 if n.startswith(t) else 1))
    for r in RESTAURANTS.values():
        if t in r["name"].lower(): out.append(dict(kind="restaurant", label=r["name"], sub=", ".join(r["cuisines"]), id=r["id"], art=r["art"], rank=0))
    for c in CUISINES:
        if c.lower().startswith(t): out.append(dict(kind="cuisine", label=c, sub="Cuisine", art="thali", rank=0))
    for x in IM.values():
        if any(w.startswith(t) for w in x["name"].lower().split()): out.append(dict(kind="product", label=x["name"], sub=f"Instamart, {x['pack']}", art=x["art"], rank=1.5))
    out.sort(key=lambda o: o["rank"]); ideas = []
    if len(t) > 2 and out and out[0]["kind"] == "dish": ideas = [f"{last} under ₹200", f"{last} within 30 minutes"]
    return dict(recent=[], ideas=ideas, items=out[:7])


# --------------------------------------------------------------------- nutrition
def nutrition(u, goal="protein", cap=250, diet=None, kcal=None):
    diet = diet or u["prefs"]["diet"]; p = profile(u); out = []; unknown = 0
    for i in pool(u, diet):
        n = i["nutrition"]; pay = core.payable(u, [(i["id"], 1)])
        if pay > cap: continue
        if not n: unknown += 1; continue
        if kcal and n["kcal"] > kcal: continue
        g = goal_fit(goal, i) if goal != "filling" else min(1, n["kcal"]/700)*.6+min(1, n["protein"]/25)*.4
        if goal == "protein" and n["protein"] < 15 or goal == "lowcal" and n["kcal"] > 420: continue
        why = {"protein": f"{n['protein']} g protein, which is {rs(pay/n['protein'])} per gram delivered" if n["protein"] else "", "lowcal": f"{n['kcal']} kcal with {n['protein']} g protein", "balanced": f"{round(n['protein']*400/max(1,n['protein']*4+n['carbs']*4+n['fat']*9))}% of its energy comes from protein",
               "filling": f"{n['kcal']} kcal and {n['protein']} g protein for {rs(pay)} delivered"}[goal]
        out.append((g+.15*score(u, p, i, pay)[0]/5+.15*(1-pay/cap), core.item_view(u, i, why)))
    unknown += sum(1 for i in ITEMS.values() if not i["nutrition"] and i["serves"] > 1 and allowed(diet, i))
    out.sort(key=lambda x: -x[0])
    return dict(items=[x[1] for x in out[:18]], total=len(out), unknown=unknown)


# ----------------------------------------------------------------- complements
def complements(u):
    """A few add-ons with a stated reason. Dismissed ones stay away."""
    c = u["cart"]; out = []; have = {l["item_id"] for l in c["items"]}; him = {l["id"] for l in c["im"]}; gone = set(u["dismissed"]); diet = u["prefs"]["diet"]
    its = [ITEMS[i] for i in have]; hist = {}
    for o in u["orders"]:
        for l in o["im_lines"]: hist[l["id"]] = hist.get(l["id"], 0)+1
    if c["rid"]:
        menu = [i for i in ITEMS.values() if i["rid"] == c["rid"] and i["in_stock"] and i["id"] not in have and i["id"] not in gone and allowed(diet, i)]
        if not any(i["beverage"] for i in its):
            d = sorted((i for i in menu if i["beverage"]), key=lambda i: (-profile(u)["item"].get(i["id"], 0), i["price"]))[:1]
            sp = any(i["spicy"] for i in its)
            out += [dict(kind="food", id=i["id"], name=i["name"], price=i["price"], art=i["art"], diet=i["diet"], reason="Cools down a spicy meal" if sp else "Your cart has no drink yet") for i in d]
        q = core.quote(u); short = [o for o in q["offers"] if not o["eligible"] and 0 < o["short"] <= 45]
        if short:
            s = sorted((i for i in menu if i["price"] >= short[0]["short"] and not i["options"]), key=lambda i: i["price"])[:1]
            out += [dict(kind="food", id=i["id"], name=i["name"], price=i["price"], art=i["art"], diet=i["diet"], reason=f"Unlocks {short[0]['code']}: {short[0]['label'].lower()}") for i in s if i["id"] not in {x['id'] for x in out}]
    fee = "" if c["im"] else f", plus {rs(C.IM_DELIVERY)} Instamart delivery"
    cand = sorted((x for x in IM.values() if x["in_stock"] and x["id"] not in him and x["id"] not in gone and allowed(diet, x)), key=lambda x: -hist.get(x["id"], 0))
    pick = [x for x in cand if hist.get(x["id"])][:1]
    if c["rid"] and not pick and meal_now() in ("snack","dinner"): pick = [x for x in cand if "sweet" in x["tags"]][:1]
    if c["im"]:
        tg = {t for l in c["im"] for t in IM[l["id"]]["tags"]}
        pick += [x for x in cand if x not in pick and ("drink" in x["tags"] if "snack" in tg else "snack" in x["tags"])][:1]
    out += [dict(kind="im", id=x["id"], name=x["name"], price=x["price"], art=x["art"], diet=x["diet"], pack=x["pack"], reason=(f"You bought this {hist[x['id']]} time{'s' if hist[x['id']] > 1 else ''} before" if hist.get(x["id"]) else "Goes with what's in your cart")+fee) for x in pick]
    return out[:3]
