"""Commerce tool layer shared by every assistant.

`food` and `im` reuse the tool names and main fields documented at
https://mcp.swiggy.com/builders/docs/ but answer from the demo catalogue.
`next` holds two PROPOSED tools for changing a placed order; Swiggy documents no
such tool. Orders cannot be placed or changed through any tool here: both need a
click inside the Swiggy interface.
"""
import json, os, secrets, urllib.error, urllib.request
from . import core, discover, orders
from .core import AppError, address
from .catalog import RESTAURANTS, ITEMS, IM

SCOPES = {"account": ("Taste profile", "Your saved preferences and past favourites"), "address": ("Saved addresses", "Labels and areas, to check who delivers to you"),
          "cart": ("Cart", "See, add and remove cart items"), "orders": ("Order status", "Active and past orders"), "changes": ("Order changes", "Prepare changes to a live order. You still confirm each one")}
PROVIDERS = {"native": "Swiggy AI", "chatgpt": "ChatGPT", "claude": "Claude"}
S = lambda **p: dict(type="object", properties=p)
s_, n_, a_ = dict(type="string"), dict(type="number"), dict(type="array", items=dict(type="object"))
TOOLS = {  # server -> name -> (scope, read only, description, schema, required)
 "food": {
  "get_addresses": ("address", True, "List saved delivery addresses.", S(), []),
  "search_restaurants": (None, True, "Find restaurants by name or cuisine.", S(query=s_, addressId=s_, offset=n_), ["query"]),
  "search_menu": (None, True, "Find dishes. vegFilter 1 returns vegetarian dishes only.", S(query=s_, addressId=s_, restaurantIdOfAddedItem=s_, vegFilter=n_, offset=n_), ["query"]),
  "get_restaurant_menu": (None, True, "Browse one restaurant's menu.", S(restaurantId=s_, addressId=s_), ["restaurantId"]),
  "get_food_cart": ("cart", True, "Show the food cart with every charge.", S(addressId=s_), []),
  "update_food_cart": ("cart", False, "Set the food cart for one restaurant. cartItems is the complete list, each {menu_item_id, quantity, options?}. A different restaurantId replaces the cart: ask the user first.", S(restaurantId=s_, cartItems=a_, addressId=s_), ["restaurantId","cartItems"]),
  "flush_food_cart": ("cart", False, "Empty the food cart.", S(), []),
  "fetch_food_coupons": ("cart", True, "List offers for the current cart.", S(), []),
  "get_food_orders": ("orders", True, "List past and active food orders.", S(activeOnly=dict(type="boolean")), []),
  "track_food_order": ("orders", True, "Track one order, or all active ones.", S(orderId=s_), [])},
 "im": {
  "search_products": (None, True, "Search groceries and essentials.", S(query=s_, addressId=s_), ["query"]),
  "your_go_to_items": ("account", True, "Products this customer buys often.", S(addressId=s_), []),
  "get_cart": ("cart", True, "Show the Instamart cart.", S(), []),
  "update_cart": ("cart", False, "Set the Instamart cart. items is the complete list, each {spinId, quantity}.", S(items=a_, selectedAddressId=s_), ["items"]),
  "clear_cart": ("cart", False, "Empty the Instamart cart.", S(), [])},
 "next": {
  "check_order_modification": ("orders", True, "PROPOSED: check whether a live order can still be changed.", S(orderId=s_), []),
  "propose_order_addition": ("changes", False, "PROPOSED: price an addition to a live order. Nothing changes until the customer confirms in Swiggy.", S(orderId=s_, menu_item_id=s_, quantity=n_), ["orderId","menu_item_id"])}}


class NeedsPermission(AppError):
    def __init__(s, scope): super().__init__(f"Permission needed: {SCOPES[scope][0].lower()}.", 403, scope=scope); s.scope = scope


def perms(u, who):
    return {k: True for k in SCOPES} if who == "native" else u["perms"].get(who, {})


def _dish(u, i):
    r = RESTAURANTS[i["rid"]]
    return dict(menu_item_id=i["id"], name=i["name"], price=i["price"], isVeg=i["diet"] == "veg", inStock=int(i["in_stock"]), restaurant_id=r["id"], restaurant_name=r["name"], rating=r["rating"], description=i["desc"],
                category=i["category"], addons=[g for g in i["options"]], hasAddons=bool(i["options"]))


def _rest(u, r):
    e = core.eta(u, r)
    return dict(id=r["id"], name=r["name"], cuisines=r["cuisines"], avgRating=r["rating"], totalRatings=r["ratings"], costForTwo=core.rs(r["cost_for_two"]), areaName=r["area"], distanceKm=e["km"], deliveryTimeMinutes=e["minutes"],
                deliveryTimeRange=f"{e['low']}-{e['high']} mins", veg=r["pure_veg"], offer=r["offers"][0]["label"] if r["offers"] else None, availabilityStatus="OPEN" if r["open"] else "CLOSED", nextOpenTime=r["opens_at"])


def _cart(u):
    q = core.quote(u); g = {c["id"]: c["amount"] for c in q["charges"]}
    return dict(restaurant=q["restaurant"], items=[dict(menu_item_id=l["item_id"], name=l["name"], quantity=l["qty"], options=l["opts"], final_price=l["total"]) for l in q["lines"]], item_count=sum(l["qty"] for l in q["lines"]),
                instamart=[dict(spinId=l["id"], name=l["name"], quantity=l["qty"], final_price=l["total"]) for l in q["im_lines"]],
                pricing=dict(item_total=g.get("food", 0), delivery_charge=g.get("delivery", 0), taxes_and_charges=g.get("gst", 0)+g.get("packing", 0)+g.get("platform", 0), savings=q["saved"], to_pay=q["total"]), offers=dict(coupon_applied=q["applied"]))


def call(u, who, name, args):
    """Run one tool as `who`. Scope checks happen here, so no caller can skip them."""
    srv = next((s for s, t in TOOLS.items() if name in t), None)
    if not srv: raise AppError(f"Unknown tool {name}.", 404)
    scope, _, _, _, need = TOOLS[srv][name]; args = args if isinstance(args, dict) else {}
    if scope and not perms(u, who).get(scope): raise NeedsPermission(scope)
    for k in need:
        if args.get(k) in (None, ""): raise AppError(f"{name} needs {k}.")
    if name == "get_addresses": return dict(addresses=[dict(addressId=a["id"], label=a["label"], area=a["area"], selected=a["id"] == u["address_id"]) for a in u["addresses"]])
    if name in ("search_restaurants", "search_menu"):
        keep = u["searches"], dict(u["events"]); f = {"diet": "veg"} if args.get("vegFilter") == 1 else {"diet": "any"} if name == "search_menu" and "vegFilter" in args else None
        r = discover.search(u, str(args["query"])[:200], f=f); u["searches"], u["events"] = keep               # assistant look-ups don't rewrite search history
        if name == "search_restaurants":
            return dict(query=args["query"], restaurants=[_rest(u, RESTAURANTS[x["id"]]) for x in r["restaurants"]], dishes=[dict(id=d["id"], name=d["name"], price=d["price"], restaurantId=d["rid"]) for d in r["dishes"][:5]], totalRestaurants=len(r["restaurants"]), hasMore=False)
        ds = [d for d in r["dishes"] if not args.get("restaurantIdOfAddedItem") or d["rid"] == args["restaurantIdOfAddedItem"]]
        return dict(query=args["query"], items=[_dish(u, ITEMS[d["id"]]) for d in ds[:15]], totalItems=len(ds), hasMore=len(ds) > 15)
    if name == "get_restaurant_menu":
        r = RESTAURANTS.get(args["restaurantId"])
        if not r: raise AppError("No restaurant has that ID.", 404)
        cats = {}
        for i in ITEMS.values():
            if i["rid"] == r["id"]: cats.setdefault(i["category"], []).append(_dish(u, i))
        return dict(restaurant=_rest(u, r), categories=[dict(name=k, items=v) for k, v in cats.items()])
    if name in ("get_food_cart", "get_cart"): return _cart(u)
    if name == "update_food_cart":
        c = u["cart"]; rid = args["restaurantId"]; items = args["cartItems"]; old = dict(c, items=[dict(l) for l in c["items"]], delivery=dict(c["delivery"]))
        if not isinstance(items, list) or len(items) > 40 or not all(isinstance(x, dict) for x in items): raise AppError("cartItems must be a list of items.")
        if any(ITEMS.get(x.get("menu_item_id"), {}).get("rid") != rid for x in items): raise AppError("Every item must be on that restaurant's menu.")
        try:
            c.update(items=[], rid=None, group=None, use_pass=False)
            if old["rid"] != rid: c["delivery"] = dict(mode="now", slot=None)
            for x in items: core.add_item(u, x["menu_item_id"], x.get("quantity", 1), x.get("options"))
        except AppError: u["cart"].clear(); u["cart"].update(old); raise                # all or nothing
        return _cart(u)
    if name == "flush_food_cart": u["cart"].update(items=[], rid=None, group=None, use_pass=False, delivery=dict(mode="now", slot=None)); return _cart(u)
    if name == "fetch_food_coupons": return dict(coupons=core.quote(u)["offers"])
    if name == "get_food_orders":
        act = {o["id"] for o in orders.active(u)}
        return dict(orders=[dict(orderId=o["id"], restaurantName=o["restaurant"], items=[f"{l['qty']} x {l['name']}" for l in o["lines"]], total=o["total"], active=o["id"] in act) for o in u["orders"] if not args.get("activeOnly") or o["id"] in act][:10])
    if name == "track_food_order":
        os_ = [orders.find(u, args["orderId"])] if args.get("orderId") else orders.active(u)
        return dict(orders=[(lambda l: dict(orderId=o["id"], title=o["restaurant"], subtitle=l["label"], etaText=f"{l.get('eta_min', 0)} mins", orderStatus=l["status"]))(orders.live(u, o)) for o in os_])
    if name == "search_products":
        keep = u["searches"], dict(u["events"]); r = discover.search(u, str(args["query"])[:200], f={"diet": "any"}); u["searches"], u["events"] = keep
        return dict(products=[dict(productId=x["id"], displayName=x["name"], inStock=x["in_stock"], variations=[dict(spinId=x["id"], quantityDescription=x["pack"], price=dict(mrp=x["mrp"], offerPrice=x["price"]))]) for x in r["products"]])
    if name == "your_go_to_items":
        h = {}
        for o in u["orders"]:
            for l in o["im_lines"]: h[l["id"]] = h.get(l["id"], 0)+1
        return dict(products=[dict(productId=k, displayName=IM[k]["name"], timesBought=v) for k, v in sorted(h.items(), key=lambda x: -x[1])])
    if name == "update_cart":
        items = args["items"]
        if not isinstance(items, list) or not all(isinstance(x, dict) and x.get("spinId") in IM for x in items): raise AppError("Every item needs a valid spinId.")
        old = u["cart"]["im"]; u["cart"]["im"] = []
        try:
            for x in items: core.set_im(u, x["spinId"], x.get("quantity", 1))
        except AppError: u["cart"]["im"] = old; raise
        return _cart(u)
    if name == "clear_cart": u["cart"]["im"] = []; return _cart(u)
    if name == "check_order_modification":
        o = orders.find(u, args["orderId"]) if args.get("orderId") else next(iter(orders.active(u)), None)
        if not o: return dict(eligible=False, reason="There's no active order.")
        w = orders.modify_window(o) if not o.get("history") else dict(ok=False, reason="That order has already been delivered.")
        return dict(orderId=o["id"], restaurantId=o["rid"], restaurantName=o["restaurant"], eligible=w["ok"], reason=w.get("reason"), minutesLeft=w.get("minutes_left"))
    if name == "propose_order_addition":
        p = orders.propose_add(u, args["orderId"], args["menu_item_id"], args.get("quantity", 1))
        return dict(proposalId=p["id"], orderId=p["order"], item=p["name"], quantity=p["qty"], itemPrice=p["price"], gst=p["gst"], extraToPay=p["extra"], newTotal=p["new_total"], status="AWAITING_CUSTOMER_CONFIRMATION")


# ------------------------------------------------------------ MCP over HTTP
def rpc(u, who, server, msg):
    """Minimal stateless streamable-HTTP MCP server. Returns None for notifications."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0": return dict(jsonrpc="2.0", id=None, error=dict(code=-32600, message="Invalid request"))
    m, i, p = msg.get("method"), msg.get("id"), msg.get("params") or {}
    if i is None: return None
    ok = lambda r: dict(jsonrpc="2.0", id=i, result=r)
    if m == "initialize":
        v = p.get("protocolVersion"); v = v if v in ("2025-03-26","2025-06-18","2025-11-25") else "2025-06-18"
        return ok(dict(protocolVersion=v, capabilities=dict(tools={}), serverInfo=dict(name=f"swiggy-next-{server}-SIMULATED", version="0.1.0"),
                       instructions="Simulated prototype with fictional restaurants and prices. Tell the user the data is demo data. Confirm with the user before changing a cart. Orders are placed by the user inside the Swiggy Next prototype, never by a tool."))
    if m == "ping": return ok({})
    if m == "tools/list":
        return ok(dict(tools=[dict(name=n, title=n.replace("_", " ").capitalize(), description="[Simulated] "+d, inputSchema=dict(sc, required=req) if req else sc,
                                   annotations=dict(readOnlyHint=ro, destructiveHint=not ro, idempotentHint=True, openWorldHint=False)) for n, (_, ro, d, sc, req) in TOOLS[server].items()]))
    if m == "tools/call":
        n = p.get("name")
        if n not in TOOLS[server]: return dict(jsonrpc="2.0", id=i, error=dict(code=-32602, message=f"Unknown tool: {n}"))
        try:
            d = call(u, who, n, p.get("arguments") or {})
            return ok(dict(content=[dict(type="text", text=json.dumps(d, ensure_ascii=False))], structuredContent=d))
        except AppError as e:
            hint = " The customer can allow it in Swiggy Next, under AI Connect." if isinstance(e, NeedsPermission) else ""
            return ok(dict(isError=True, content=[dict(type="text", text=json.dumps(dict(success=False, error=dict(message=e.msg+hint)), ensure_ascii=False))]))
    return dict(jsonrpc="2.0", id=i, error=dict(code=-32601, message="Method not found"))


def issue_token(u, who):
    revoke(u, who); t = "sim_"+secrets.token_urlsafe(24); u["tokens"][who] = t; TOKENS[t] = (u["id"], who); return t
def revoke(u, who): TOKENS.pop(u["tokens"].pop(who, None), None)
TOKENS = {}


class LiveClient:
    """Client for a real MCP server. Needs a customer's OAuth token in SWIGGY_MCP_TOKEN.

    Tested against this project's own server and, unauthenticated, against
    mcp.swiggy.com (which answers 401). Never tested with a signed-in account.
    """
    def __init__(s, url="https://mcp.swiggy.com/food", token=None): s.url, s.token, s.n = url, token or os.environ.get("SWIGGY_MCP_TOKEN"), 0
    def _post(s, method, params):
        s.n += 1; h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "User-Agent": "mcp-client/0.1", "MCP-Protocol-Version": "2025-06-18"}
        if s.token: h["Authorization"] = "Bearer "+s.token
        rq = urllib.request.Request(s.url, json.dumps(dict(jsonrpc="2.0", id=s.n, method=method, params=params)).encode(), h)
        with urllib.request.urlopen(rq, timeout=8) as r: body = r.read().decode()
        if body.lstrip().startswith(("event:", "data:")): body = [l[5:] for l in body.splitlines() if l.startswith("data:")][-1]
        d = json.loads(body)
        if "error" in d: raise AppError(d["error"].get("message", "MCP error"))
        return d["result"]
    def initialize(s): return s._post("initialize", dict(protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="mcp-client", version="0.1")))
    def tools(s): return s._post("tools/list", {})["tools"]
    def call(s, name, args): return s._post("tools/call", dict(name=name, arguments=args))
    def status(s):
        try: s.initialize(); return dict(reachable=True, signed_in=True, message="Connected and signed in.")
        except urllib.error.HTTPError as e:
            if e.code == 401: return dict(reachable=True, signed_in=False, message="Swiggy's real MCP server is online and asks for a customer sign-in (phone and OTP). This prototype has no sign-in, so it uses simulated data.")
            return dict(reachable=True, signed_in=False, message=f"The server answered with HTTP {e.code}.")
        except Exception: return dict(reachable=False, signed_in=False, message="Couldn't reach Swiggy's MCP server from this machine.")
