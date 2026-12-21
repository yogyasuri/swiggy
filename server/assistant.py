"""Conversational ordering. A rule-based planner that works only through mcp.call, like a real assistant would."""
import re, secrets
from . import core, discover, mcp, orders
from .core import AppError, rs, now
from .catalog import ITEMS, IM, RESTAURANTS


class Turn:
    def __init__(s, u, who): s.u, s.who, s.trace, s.cards, s.actions = u, who, [], [], []
    def tool(s, name, **args):
        try: r = mcp.call(s.u, s.who, name, args); s.trace.append(dict(tool=name, args=args, ok=True)); return r
        except AppError as e: s.trace.append(dict(tool=name, args=args, ok=False, error=e.msg)); raise
    def say(s, text): return dict(role="assistant", text=text, trace=s.trace, cards=s.cards, actions=s.actions)


def ctx(u, who): return u["chats"].setdefault(who, dict(messages=[], last=None, options=[], pos=0, pending=None))


def chat(u, who, text):
    text = " ".join(str(text).split())[:300]
    if not text: raise AppError("Type a message first.")
    if who not in mcp.PROVIDERS: raise AppError("Unknown assistant.", 404)
    c = ctx(u, who); c["messages"].append(dict(role="user", text=text)); core.track(u, "ai_messages"); return _run(u, who, c, text)


def _run(u, who, c, text):
    t = Turn(u, who)
    try: m = plan(t, c, text)
    except mcp.NeedsPermission as e:
        c["pending"] = text; lab, desc = mcp.SCOPES[e.scope]
        t.actions = [dict(id="grant", scope=e.scope, label=f"Allow {lab.lower()}", primary=True), dict(id="deny", label="Not now")]
        m = t.say(f"I need your permission for this: {lab.lower()}. {desc}.")
    except AppError as e: m = t.say(e.msg)
    c["messages"].append(m); c["messages"] = c["messages"][-40:]
    return m


def act(u, who, action, value=None):
    """Buttons in the conversation."""
    c = ctx(u, who); t = Turn(u, who)
    for m in c["messages"]: m["actions"] = []                    # old buttons can't fire twice
    if action == "grant":
        if value not in mcp.SCOPES: raise AppError("Unknown permission.")
        u["perms"].setdefault(who, {})[value] = True; c["messages"].append(dict(role="user", text=f"Allowed: {mcp.SCOPES[value][0].lower()}")); p, c["pending"] = c["pending"], None
        return _run(u, who, c, p) if p else None
    if action == "deny":
        c["pending"] = None; m = t.say("No problem. I won't use that. I can still search restaurants and compare dishes for you."); c["messages"].append(m); return m
    say = {"approve": "Add it to my cart", "another": "Show me another option", "replace": "Yes, replace my cart", "confirm_change": "Confirm the change", "cancel_change": "Leave my order as it is", "im_add": "Add it from Instamart"}.get(action)
    if not say: raise AppError("That button has expired.")
    c["messages"].append(dict(role="user", text=say))
    try:
        if action == "approve": m = _approve(t, c, False)
        elif action == "replace": m = _approve(t, c, True)
        elif action == "another": m = _another(t, c)
        elif action == "im_add":
            cart = [dict(spinId=l["id"], quantity=l["qty"]) for l in u["cart"]["im"] if l["id"] != value]; t.tool("update_cart", items=cart+[dict(spinId=value, quantity=1)])
            t.actions = [dict(id="link", href="#/cart", label="Review cart", primary=True)]; m = t.say(f"Added {IM[value]['name']} to your Swiggy cart. It's a separate Instamart delivery.")
        elif action == "confirm_change":
            o = orders.confirm_add(u, value, True); ch = o["changes"][-1]; t.cards = [dict(kind="order", id=o["id"], restaurant=o["restaurant"], lines=[f"{l['qty']} × {l['name']}" for l in o["lines"]], total=o["total"])]
            t.actions = [dict(id="link", href=f"#/order/{o['id']}", label="Track order", primary=True)]; m = t.say(f"Done. {ch['text']} to your order. You'll pay {rs(ch['amount'])} more, so the new total is {rs(o['total'])}.")
        else: u["proposals"].pop(value, None); m = t.say("Okay, your order stays as it is.")
    except mcp.NeedsPermission as e:
        c["pending"] = "add it to my cart"; t.actions = [dict(id="grant", scope=e.scope, label=f"Allow {mcp.SCOPES[e.scope][0].lower()} access", primary=True), dict(id="deny", label="Not now")]
        m = t.say(f"Before I touch your cart, I need your permission. {mcp.SCOPES[e.scope][1]}.")
    except AppError as e: m = t.say(e.msg)
    c["messages"].append(m); return m


# ------------------------------------------------------------------- planning
def plan(t, c, text):
    s = text.lower()
    if re.search(r"\b(forgot|add|include|put)\b", s) and re.search(r"\b(existing|current|active|placed|live|running|my|last) order\b|\bto (?:my|the) order\b|forgot to add", s): return _modify(t, text)
    if re.search(r"\b(where|track|status|how long|when will)\b.*\b(order|food|rider|delivery)\b|\btrack\b", s): return _track(t)
    if re.search(r"\b(show|view|see|what'?s in|check)\b.*\bcart\b", s): return _show(t)
    if re.search(r"\b(clear|empty)\b.*\bcart\b", s): t.tool("flush_food_cart"); t.tool("clear_cart"); return t.say("Your cart is empty now.")
    if re.search(r"\b(remove|delete|drop)\b", s): return _remove(t, s)
    if re.search(r"^(yes|yep|yeah|ok(?:ay)?|sure|looks good|go ahead|perfect|do it)\b|\badd (?:it|this|that)\b|\bto my cart\b", s) and c["options"]: return _approve(t, c, False)
    if re.search(r"\b(compare|versus|vs)\b", s): return _compare(t, c, text)
    if re.search(r"\b(another|something else|different|next|other option)\b", s) and c["options"] and len(s.split()) < 9: return _another(t, c)
    if re.search(r"\b(place|confirm|checkout|check out|pay)\b.*\b(order)?\b", s) and re.search(r"\border\b|\bpay\b|\bcheck ?out\b", s):
        t.actions = [dict(id="link", href="#/cart", label="Go to checkout", primary=True)]; return t.say("You place and pay for the order yourself in Swiggy, so nothing is spent without you. Your cart is ready to review.")
    both = _split(text)
    if both: return _both(t, c, *both)
    if re.search(r"\b(grocer|groceries|instamart|milk|bread|chips|snacks|essentials|soap|toothpaste|notebook|fruit|bananas?)\b", s): return _grocery(t, text)
    q = discover.parse(text); keys = {x["key"] for x in q["chips"]}
    if re.search(r"\bcheaper\b", s) and c["options"]: q = dict(c["last"], budget=max(60, round(c["options"][c["pos"]]["total"]*.85)), text=c["last"]["text"]); keys = {"x"}
    elif c["last"] and keys and not q["words"] and len(s.split()) <= 6 and re.search(r"\b(make|only|under|within|but|with|veg|non)\b", s): q = dict(c["last"], **{k: v for k, v in q.items() if k not in ("words","text","chips")}, text=c["last"]["text"]+" "+text)
    if not keys and not q["words"]: return t.say("Tell me what you're in the mood for, your budget, or how many people are eating. For example: “I have ₹300, find a filling vegetarian dinner with a beverage.”")
    return _meal(t, c, q)


DEFAULT = {"breakfast": ["breakfast","paratha"], "lunch": ["thali","rice bowls"], "snack": ["snacks","rolls"], "dinner": ["thali","rice bowls"]}


def _meal(t, c, q):
    u = t.u; diet = q.get("diet") or (u["prefs"]["diet"] if mcp.perms(u, t.who).get("account") else "any")
    qs = [" ".join(q["words"])] if q["words"] else (["high protein"] if q.get("goal") == "protein" else [])+[q["cuisine"]] if q.get("cuisine") else ["high protein"] if q.get("goal") == "protein" else ["light"] if q.get("goal") == "lowcal" else ["dessert"] if q.get("dessert") else DEFAULT[q.get("meal") or discover.meal_now()]
    rids = []
    for x in qs:
        for i in t.tool("search_menu", query=x, vegFilter=1 if diet == "veg" else 0)["items"]:
            if i["restaurant_id"] not in rids and RESTAURANTS[i["restaurant_id"]]["open"]: rids.append(i["restaurant_id"])
    rids = rids[:4]
    for r in rids[:3]: t.tool("get_restaurant_menu", restaurantId=r)
    anon = not mcp.perms(u, t.who).get("account"); u["_anon"] = anon        # no permission, no use of past orders or tastes
    try: opts = discover.combos(u, dict(q, diet=diet), rids[:3], n=3) or discover.combos(u, dict(q, diet=diet), rids, n=3)
    finally: u["_anon"] = False
    c.pop("im", None)
    if not opts:
        c["options"] = []; loose = discover.combos(u, dict(q, diet=diet, budget=5000, time=None), rids, n=8); low = min(loose, key=lambda o: o["total"], default=None)
        return t.say("I couldn't find a match with those limits."+(f" The closest is {low['restaurant']['name']} at {rs(low['total'])}, arriving in about {low['eta']['minutes']} minutes. Raise the budget or time and I'll look again." if low else " Try a different dish or a wider budget."))
    c.update(last=q, options=opts, pos=0); m = _present(t, c, True)
    if anon: c["pending"] = q["text"]; m["actions"].append(dict(id="grant", scope="account", label="Use my taste profile"))
    return m


def _names(o): return " and ".join(f"{i['qty']} × {i['name']}" if i["qty"] > 1 else i["name"] for i in o["items"])


def _present(t, c, first):
    o = c["options"][c["pos"]]; rest = [x for k, x in enumerate(c["options"]) if k != c["pos"]] if first else []
    t.cards = [dict(o, kind="combo", pick=True)]+[dict(x, kind="combo", pick=False) for x in rest]
    both = bool(c.get("im")) and not first
    t.actions = [dict(id="approve", label="Add both to my cart" if both else "Add to Swiggy cart", primary=True)]+([dict(id="another", label="Show another")] if len(c["options"]) > 1 else [])
    lead = f"I compared {len(c['options'])} option{'s' if len(c['options']) > 1 else ''}. My pick is" if first else "Here's another:"
    return t.say(f"{lead} {_names(o)} from {o['restaurant']['name']}: about {rs(o['total'])} delivered in {o['eta']['low']}–{o['eta']['high']} minutes. {o['reason']}. {'Shall I add it to your cart with the groceries?' if both else 'Shall I add it to your cart?'}")


def _another(t, c):
    if not c["options"]: return t.say("Tell me what you'd like and I'll look.")
    c["pos"] = (c["pos"]+1) % len(c["options"]); return _present(t, c, False)


def _approve(t, c, replace):
    if not c["options"]: return t.say("There's nothing to add yet. Tell me what you'd like to eat.")
    o = c["options"][c["pos"]]; cart = t.tool("get_food_cart"); r = o["restaurant"]
    if cart["items"] and cart["restaurant"]["id"] != r["id"] and not replace:
        t.actions = [dict(id="replace", label="Replace my cart", primary=True), dict(id="deny", label="Keep it")]
        return t.say(f"Your cart already has items from {cart['restaurant']['name']}, and a cart holds one restaurant at a time. Replace them with {r['name']}?")
    same = cart["items"] if cart["items"] and cart["restaurant"]["id"] == r["id"] else []; want = [dict(menu_item_id=l["menu_item_id"], quantity=l["quantity"], options=l["options"]) for l in same]
    for i in o["items"]:
        hit = next((w for w in want if w["menu_item_id"] == i["id"]), None)
        if hit: hit["quantity"] += i["qty"]
        else: want.append(dict(menu_item_id=i["id"], quantity=i["qty"]))
    t.tool("update_food_cart", restaurantId=r["id"], cartItems=want); cart = t.tool("get_food_cart"); core.track(t.u, "ai_baskets"); c["options"] = []; im = c.pop("im", None) or []
    if im:
        have = {l["id"]: l["qty"] for l in t.u["cart"]["im"]}
        for i in im: have[i] = have.get(i, 0)+1
        t.tool("update_cart", items=[dict(spinId=k, quantity=v) for k, v in have.items()]); cart = t.tool("get_food_cart")
    t.cards = [dict(kind="cart", restaurant=cart["restaurant"]["name"], lines=[dict(name=i["name"], qty=i["quantity"], total=i["final_price"]) for i in cart["items"]+cart["instamart"]], total=cart["pricing"]["to_pay"], saved=cart["pricing"]["savings"])]
    t.actions = [dict(id="link", href="#/cart", label="Review and check out", primary=True)]
    return t.say(f"It's in your Swiggy cart. The total is {rs(cart['pricing']['to_pay'])} with every charge included. Review it and place the order in Swiggy when you're ready.")


def _show(t):
    c = t.tool("get_food_cart")
    if not c["items"] and not c["instamart"]: return t.say("Your cart is empty. What would you like to eat?")
    t.cards = [dict(kind="cart", restaurant=c["restaurant"]["name"] if c["restaurant"] else "Instamart", lines=[dict(name=i["name"], qty=i["quantity"], total=i["final_price"]) for i in c["items"]+c["instamart"]], total=c["pricing"]["to_pay"], saved=c["pricing"]["savings"])]
    t.actions = [dict(id="link", href="#/cart", label="Review and check out", primary=True)]; return t.say(f"Here's your cart. The total is {rs(c['pricing']['to_pay'])}.")


def _remove(t, s):
    c = t.tool("get_food_cart"); words = [w for w in re.findall(r"[a-z]+", s) if w not in ("remove","delete","drop","the","from","my","cart","please","a","one")]
    hit = next((i for i in c["items"] if any(w in i["name"].lower() for w in words)), None)
    if not hit: return t.say("I couldn't find that in your cart.")
    t.tool("update_food_cart", restaurantId=c["restaurant"]["id"], cartItems=[dict(menu_item_id=i["menu_item_id"], quantity=i["quantity"], options=i["options"]) for i in c["items"] if i is not hit])
    m = _show(t); m["text"] = f"Removed {hit['name']}. "+m["text"]; return m


def _track(t):
    os_ = t.tool("track_food_order")["orders"]
    if not os_: return t.say("You have no active orders right now.")
    o = os_[0]; t.actions = [dict(id="link", href=f"#/order/{o['orderId']}", label="Open tracking", primary=True)]
    return t.say(f"Your order from {o['title']}: {o['subtitle'].lower()}. It should arrive in about {o['etaText'].replace('mins', 'minutes')}.")


GROC = r"\b(grocery|groceries|instamart|milk|bread|eggs|chips|snacks|essentials|soap|toothpaste|notebook|fruit|bananas?)\b"
FOOD = r"\b(breakfast|lunch|dinner|meal|thali|biryani|dosa|pizza|something to eat)\b"
BASICS = ("milk", "bread", "bananas")         # what "some groceries" means until the student says otherwise


def _split(text):
    """“dinner under ₹200 and some groceries” is two requests: one for a restaurant, one for Instamart."""
    ps = [p for p in re.split(r"(?i)\s*(?:,|;|\band\b|\bplus\b|\balso\b)\s*", text) if p.strip()]
    im = [p for p in ps if re.search(GROC, p.lower()) and not re.search(FOOD, p.lower())]; food = [p for p in ps if p not in im]
    return (" and ".join(food), " and ".join(im)) if im and re.search(FOOD, " ".join(food).lower()) else None


def _both(t, c, food, groc):
    words = [w for w in re.findall(GROC, groc.lower()) if w not in ("grocery","groceries","instamart","essentials")]; got = []
    for q in words or BASICS:
        p = next((p for p in t.tool("search_products", query=q)["products"] if p["inStock"] and p["productId"] not in got), None)
        if p: got.append(p["productId"])
    m = _meal(t, c, discover.parse(food))
    if not got or not c["options"]: return m
    c["im"] = got; o = c["options"][0]; gs = core.quote(t.u, dict(core.empty_cart(), im=[dict(id=i, qty=1) for i in got]))
    t.cards.append(dict(kind="products", items=[dict(IM[i]) for i in got]))
    t.actions = [dict(id="approve", label="Add both to my cart", primary=True)]+[a for a in t.actions if a["id"] != "approve"]
    names = ", ".join(IM[i]["name"].lower() for i in got)
    if any(a["id"] == "grant" for a in t.actions): c["pending"] = f"{food} and {groc}"
    m.update(text=f"For dinner, my pick is {_names(o)} from {o['restaurant']['name']}: about {rs(o['total'])} delivered in {o['eta']['low']}–{o['eta']['high']} minutes. "
             f"{'From Instamart I found' if words else 'You didn’t name any groceries, so I picked basics:'} {names}, about {rs(gs['total'])} with charges. "
             "They come as two separate deliveries. Shall I add both to your cart? You'll see the exact total there before you pay.", actions=t.actions)
    return m


def _grocery(t, text):
    q = " ".join(w for w in discover.parse(text)["words"] if w not in ("groceries","grocery","instamart","essentials")) or "snacks"
    ps = [p for p in t.tool("search_products", query=q)["products"] if p["inStock"]][:3]
    if not ps: return t.say("I couldn't find that on Instamart. Try a product name, such as bananas or milk.")
    t.cards = [dict(kind="products", items=[dict(IM[p["productId"]]) for p in ps])]; return t.say("Here's what Instamart has. Instamart items arrive as a separate delivery from restaurant food.")


def _compare(t, c, text):
    parts = re.split(r"\b(?:and|vs\.?|versus|with|or)\b", re.sub(r"(?i)\bcompare\b", "", text.lower())); found = []
    for p in parts[:3]:
        if p.strip():
            i = next(iter(t.tool("search_menu", query=p.strip(), vegFilter=0)["items"]), None)
            if i and i["menu_item_id"] not in [f["id"] for f in found]: found.append(core.item_view(t.u, ITEMS[i["menu_item_id"]]))
    if len(found) < 2: return t.say("Name two dishes to compare, for example: compare rajma chawal and dal khichdi.")
    t.cards = [dict(kind="compare", items=found)]; cheap = min(found, key=lambda x: x["payable"]); fast = min(found, key=lambda x: x["eta"]["minutes"]); pr = [x for x in found if x["nutrition"]]
    top = max(pr, key=lambda x: x["nutrition"]["protein"]) if pr else None
    return t.say(f"{cheap['name']} costs least at {rs(cheap['payable'])} delivered, and {fast['name']} arrives soonest."+(f" {top['name']} has the most protein." if top else ""))


def _modify(t, text):
    st = t.tool("check_order_modification")
    if not st.get("orderId"): return t.say("You don't have an active order to change. I can add it to a new cart instead: just tell me what you'd like.")
    s = re.sub(r"\b(i|forgot|to|add|a|an|the|my|existing|current|active|order|can|you|it|please|include|put|one|some|and|in|into|last|placed|also|could)\b|[?.!,']", " ", text.lower()); want = " ".join(s.split())
    if not want: return t.say("What would you like to add to your order?")
    menu = [i for k in t.tool("get_restaurant_menu", restaurantId=st["restaurantId"])["categories"] for i in k["items"]] if st["eligible"] else []
    sc = lambda i: sum(w in i["name"].lower() for w in want.split())/len(want.split()); hit = max(menu, key=sc, default=None)
    if st["eligible"] and hit and sc(hit) >= .6 and hit["inStock"]:
        p = t.tool("propose_order_addition", orderId=st["orderId"], menu_item_id=hit["menu_item_id"], quantity=1)
        t.cards = [dict(kind="change", order=p["orderId"], restaurant=st["restaurantName"], item=p["item"], qty=p["quantity"], price=p["itemPrice"], gst=p["gst"], extra=p["extraToPay"], new_total=p["newTotal"], minutes_left=st["minutesLeft"])]
        t.actions = [dict(id="confirm_change", value=p["proposalId"], label=f"Confirm and pay {rs(p['extraToPay'])}", primary=True), dict(id="cancel_change", value=p["proposalId"], label="Leave it")]
        return t.say(f"{st['restaurantName']} can still add this. {p['item']} costs {rs(p['itemPrice'])} plus {rs(p['gst'])} GST, with no extra delivery fee. Your new total would be {rs(p['newTotal'])}. Nothing changes until you confirm.")
    why = st["reason"] if not st["eligible"] else f"{st['restaurantName']} doesn't have {want} available."
    alt = next((p for p in t.tool("search_products", query=want)["products"] if p["inStock"]), None)
    if alt:
        x = IM[alt["productId"]]; t.cards = [dict(kind="products", items=[dict(x)])]; t.actions = [dict(id="im_add", value=x["id"], label=f"Add {x['name']} for {rs(x['price'])}", primary=True), dict(id="deny", label="No thanks")]
        return t.say(f"I can't change that order. {why} Instamart has {x['name']} for {rs(x['price'])}, as a separate delivery with its own fee.")
    return t.say(f"I can't change that order. {why} I can start a new order for {want} if you'd like.")
