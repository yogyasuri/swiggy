"""Server tests: python3 -m unittest tests.test_server"""
import http.client, json, threading, unittest
from server import app, assistant, config as C, core, discover, fulfil, geo, mcp, ops, orders, social
from server.catalog import RESTAURANTS, ITEMS, IM
from server.core import AppError


def user(): return core.new_user()


class Pricing(unittest.TestCase):
    def test_every_total_adds_up(self):
        u = user()
        for i in ITEMS.values():
            if not i["in_stock"] or not RESTAURANTS[i["rid"]]["open"]: continue
            u["cart"] = core.empty_cart(); core.add_item(u, i["id"], 2); q = core.quote(u)
            self.assertEqual(q["total"], sum(c["amount"] for c in q["charges"])-sum(s["amount"] for s in q["savings"])); self.assertGreater(q["total"], 0)
    def test_best_offer_is_automatic_and_removable(self):
        u = user(); core.add_item(u, "r2-1"); q = core.quote(u); self.assertEqual(q["applied"], "DABBA25"); u["cart"]["coupon"] = "none"; self.assertGreater(core.quote(u)["total"], q["total"])
    def test_one_restaurant_per_cart(self):
        u = user(); core.add_item(u, "r2-1")
        with self.assertRaises(AppError) as e: core.add_item(u, "r1-1")
        self.assertTrue(e.exception.extra["conflict"]); core.add_item(u, "r1-1", replace=True); self.assertEqual(core.quote(u)["restaurant"]["id"], "r1")
    def test_bad_input_is_refused(self):
        u = user()
        for a in (("nope", 1), ("r2-1", -3), ("r2-1", "x"), ("r14-3", 1), ("r12-1", 1)):
            with self.assertRaises(AppError): core.add_item(u, *a)
        with self.assertRaises(AppError): core.add_item(u, "r2-1", 1, ["Free gold"])
    def test_options_change_the_price(self):
        u = user(); core.add_item(u, "r4-1", 1, ["Whole wheat", "Cheese"]); self.assertEqual(core.quote(u)["lines"][0]["unit"], 129+10+20)
    def test_reward_used_once(self):
        u = user(); u["stamps"] = 5; core.add_item(u, "r2-1"); self.assertIn("reward", [s["id"] for s in core.quote(u)["savings"]]); orders.place(u, True); self.assertEqual(u["stamps"], 0)


class Discovery(unittest.TestCase):
    def test_brief_queries(self):
        u = user(); r = discover.search(u, "Find a filling vegetarian meal under ₹200."); self.assertTrue(r["dishes"])
        for d in r["dishes"]: self.assertLessEqual(d["payable"], 200); self.assertEqual(d["diet"], "veg"); self.assertTrue(d["filling"])
        self.assertTrue(all(d["nutrition"]["protein"] >= 18 for d in discover.search(u, "Suggest a high-protein dinner.")["dishes"])); self.assertTrue(discover.search(u, "Suggest a high-protein dinner.")["dishes"])
        r = discover.search(u, "Suggest a meal for three people under ₹500."); self.assertTrue(r["combos"])
        for c in r["combos"]: self.assertLessEqual(c["total"], 500); self.assertGreaterEqual(sum(i["qty"]*ITEMS[i["id"]]["serves"] for i in c["items"] if discover.is_meal(ITEMS[i["id"]])), 3)
        self.assertTrue(all(d["eta"]["minutes"] <= 30 for d in discover.search(u, "Find restaurants delivering within 30 minutes.")["dishes"])); self.assertTrue(discover.search(u, "Find something similar to my previous order.")["dishes"])
    def test_combo_price_equals_cart_price(self):
        u = user()
        for c in discover.search(u, "meal for 4 under 700")["combos"]:
            u["cart"] = core.empty_cart()
            for i in c["items"]: core.add_item(u, i["id"], i["qty"])
            self.assertEqual(core.quote(u)["total"], c["total"])
    def test_typos_and_chip_removal(self):
        u = user(); self.assertIn("Paneer Tikka Roll", [d["name"] for d in discover.search(u, "panner tikka rol")["dishes"][:3]])
        self.assertGreater(discover.search(u, "veg meal under 100", ("budget",))["total"], discover.search(u, "veg meal under 100")["total"])
    def test_diet_is_a_hard_filter(self):
        u = user(); self.assertTrue(all(d["diet"] == "veg" for d in discover.recommend(u, 20)+discover.by_budget(u, 300)["items"]+discover.nutrition(u)["items"]))
    def test_preferences_change_ranking(self):
        u = user(); a = [d["id"] for d in discover.recommend(u)]; u["prefs"].update(personalise=False, cuisines=["Chinese"], fav_restaurants=[], goal="none"); self.assertNotEqual(a, [d["id"] for d in discover.recommend(u)])
    def test_unknown_nutrition_never_shown_as_a_number(self):
        r = discover.nutrition(user(), "filling", 1000, "any"); self.assertTrue(all(i["nutrition"] for i in r["items"])); self.assertGreater(r["unknown"], 0)


class Orders(unittest.TestCase):
    def order(self, item="r2-1"): u = user(); core.add_item(u, item); return u, orders.place(u, True)
    def test_needs_confirmation(self):
        u = user(); core.add_item(u, "r2-1")
        with self.assertRaises(AppError): orders.place(u, None)
    def test_runs_to_delivery_and_stamps_once(self):
        u, o = self.order(); seen = []
        for _ in range(60):
            s = orders.live(u, o)["status"]
            if s not in seen: seen.append(s)
            orders.set_clock(o, skip=1)
        self.assertEqual(seen, [k for k, _ in orders.STAGES]); self.assertEqual(u["stamps"], 4)
    def test_modification_once_then_closed(self):
        u, o = self.order(); before = o["total"]; p = orders.propose_add(u, o["id"], "r2-8"); self.assertEqual(o["total"], before)
        with self.assertRaises(AppError): orders.confirm_add(u, p["id"], False)
        orders.confirm_add(u, p["id"], True); self.assertEqual(o["total"], before+p["extra"]); self.assertEqual(o["total"], sum(c["amount"] for c in o["charges"])-sum(s["amount"] for s in o["savings"]))
        with self.assertRaises(AppError): orders.confirm_add(u, p["id"], True)
        late = orders.propose_add(u, o["id"], "r2-8"); orders.set_clock(o, skip=12)
        with self.assertRaises(AppError): orders.confirm_add(u, late["id"], True)
        with self.assertRaises(AppError): orders.propose_add(u, o["id"], "r1-1")
    def test_reorder_restores_basket(self):
        u = user(); h = u["orders"][0]; orders.reorder(u, h["id"]); self.assertEqual([l["item_id"] for l in u["cart"]["items"]], [l["item_id"] for l in h["lines"]])
    def test_reorder_offers_alternatives(self):
        u = user(); ITEMS["r2-2"]["in_stock"] = False
        try: m = orders.reorder(u, u["orders"][0]["id"])["missing"]; self.assertTrue(m[0]["alternatives"])
        finally: ITEMS["r2-2"]["in_stock"] = True


class Handover(unittest.TestCase):
    def ready(self, hub=True):
        u = user(); core.add_item(u, "r2-1"); u["cart"]["handover"] = "hub" if hub else "door"; return u, orders.place(u, True)
    def test_door_is_the_default_and_price_is_the_same(self):
        u = user(); core.add_item(u, "r2-1"); t = core.quote(u)["total"]; self.assertEqual(core.quote(u)["handover"], "door"); u["cart"]["handover"] = "hub"; self.assertEqual(core.quote(u)["total"], t)
        u, o = self.ready(False); orders.set_clock(o, 0, 500); self.assertEqual(orders.live(u, o)["status"], "delivered")
        with self.assertRaises(AppError): orders.collect(u, o, "1234")
    def test_code_appears_only_at_the_counter_and_finishes_the_order(self):
        u, o = self.ready(); s = u["stamps"]; code = o["handover"]["otp"]; self.assertNotIn(code, json.dumps(orders.view(u, o)["live"])); self.assertNotIn("handover", {k for k in orders.view(u, o) if k != "live"})
        with self.assertRaises(AppError): orders.collect(u, o, code)
        orders.set_clock(o, 0, 500); l = orders.live(u, o); self.assertEqual((l["status"], l["active"], l["handover"]["otp"]), ("ready", True, code)); self.assertEqual(u["stamps"], s)
        with self.assertRaises(AppError): orders.collect(u, o, "0000")
        orders.collect(u, o, code); l = orders.live(u, o); self.assertEqual((l["status"], l["active"], l["handover"]["otp"]), ("collected", False, None)); self.assertEqual(u["stamps"], s+1)
        with self.assertRaises(AppError): orders.collect(u, o, code)
    def test_guessing_is_limited(self):
        u, o = self.ready(); orders.set_clock(o, 0, 500)
        for bad in ("0000", "0001", None, 1234, "9"):
            with self.assertRaises(AppError): orders.collect(u, o, bad)
        with self.assertRaises(AppError): orders.collect(u, o, o["handover"]["otp"])
    def test_groceries_only(self):
        u = user(); u["cart"]["im"] = [dict(id="im1", qty=1)]; u["cart"]["handover"] = "hub"; o = orders.place(u, True); orders.set_clock(o, 0, 500); self.assertEqual(orders.live(u, o)["status"], "ready"); orders.collect(u, o, o["handover"]["otp"]); self.assertFalse(orders.live(u, o)["active"])


class PassAndGroups(unittest.TestCase):
    def test_pass_covers_one_dish_and_delivery(self):
        u = user(); social.activate(u, "month15", True); core.add_item(u, "r2-3"); core.quote(u); u["cart"]["use_pass"] = True; q = core.quote(u)
        self.assertEqual(next(c["amount"] for c in q["charges"] if c["id"] == "delivery"), 0); orders.place(u, True); self.assertEqual(u["mealpass"]["credits"], 14); self.assertEqual(social.cancel(u)["refund"], round(1499*14/15))
    def test_group_split_adds_up(self):
        h, g2 = user(), user(); g = social.create(h, "Night", "club", "r4", 200, "Host"); social.join(g2, g["code"], "Asha"); social.set_item(g, h["id"], "r4-1", 1); social.set_item(g, g2["id"], "r4-4", 2); social.simulate_friends(h, g); v = social.view(h, g)
        self.assertEqual(sum(m["share"] for m in v["members"]), v["total"]); self.assertEqual(next(c["amount"] for c in v["charges"] if c["id"] == "delivery"), 0)
        with self.assertRaises(AppError): social.set_item(g, g2["id"], "r4-1", 3)
        with self.assertRaises(AppError): social.finalize(g2, g)
        social.finalize(h, g); self.assertEqual(core.quote(h)["total"], v["total"])
        with self.assertRaises(AppError): social.set_item(g, g2["id"], "r4-2", 1)


class Engine(unittest.TestCase):
    def test_grid_tiles_exactly(self):
        self.assertEqual(len(ops.CELLS), 7*len(ops.PARENTS))
        for c in ops.CELLS: self.assertEqual(geo.cell_at(*geo.center(*c)), c); self.assertEqual(sum(geo.is_parent_centre(*n) for n in [c]+geo.neighbours(c)), 1)
    def test_hungarian_is_optimal(self):
        import itertools, random
        for s in range(30):
            r = random.Random(s); c = [[r.randint(0, 40) for _ in range(6)] for _ in range(4)]; a = ops.hungarian(c); self.assertEqual(len(set(a)), 4)
            self.assertEqual(sum(c[i][a[i]] for i in range(4)), min(sum(c[i][p[i]] for i in range(4)) for p in itertools.permutations(range(6), 4)))
    def test_run_invariants(self):
        for kw in (dict(), dict(hour=13, riders=30), dict(traffic=1.8, event=True), dict(resolution="fine"), dict(resolution="coarse", riders=14)):
            r = ops.run(**kw); n = len(r["orders"]); served = sorted(i for t in r["trips"] for i in t["orders"]); self.assertEqual(served, list(range(1, n+1))); self.assertTrue(all(len(t["orders"]) <= 3 for t in r["trips"]))
            z = {c for x in r["zones"] for c in map(tuple, x["cells"])}; self.assertEqual(len(z), len(ops.CELLS)); self.assertEqual({x["cluster"] for x in r["zones"]}, {c["id"] for c in r["clusters"]})
    def test_clusters_stay_connected(self):
        for h in (9, 13, 17, 20, 23):
            r = ops.run(hour=h); raw = r["_raw"]
            for i in set(raw["own"].values()):
                cs = {c for c in ops.CELLS if raw["own"][raw["owner"][c]] == i}; st = [next(iter(cs))]; seen = set(st)
                while st:
                    for n in geo.neighbours(st.pop()):
                        if n in cs and n not in seen: seen.add(n); st.append(n)
                self.assertEqual(seen, cs)
    def test_inputs_matter(self):
        a, b = ops.run(), ops.run(event=True); self.assertGreater(len(b["orders"]), len(a["orders"])); self.assertEqual(ops.run(batching=False)["optimised"]["batched"], 0); self.assertGreater(a["optimised"]["batched"], 0)
        self.assertGreater(ops.run(max_extra=12)["optimised"]["batched"], ops.run(max_extra=2)["optimised"]["batched"]); self.assertEqual(ops.run()["optimised"], a["optimised"])
    def test_forecast_beats_naive(self): b = ops.backtest(); self.assertLess(b["wape"], b["naive"])
    def test_pool_discount_never_exceeds_saving(self):
        u = user()
        for i in ("r2-1", "r7-1", "r5-1", "r1-1"):
            core.add_item(u, i, replace=True)
            for s in fulfil.slots(u, u["cart"]["rid"]): p = s["pool"]; self.assertLessEqual(p["customer_saving"], p["expected_saving"])
    def test_slot_capacity_and_booking(self):
        u = user(); core.add_item(u, "r5-1"); s = next(s for s in fulfil.slots(u, "r5") if s["left"] and s["pool"]["customer_saving"]); fulfil.choose(u, "pool", s["id"]); self.assertTrue(core.quote(u)["slot"]["applied"]); o = orders.place(u, True)
        self.assertEqual(o["slot"]["label"], s["label"]); self.assertEqual(next(x for x in fulfil.slots(u, "r5") if x["id"] == s["id"])["left"], s["left"]-1)


class Assistants(unittest.TestCase):
    def test_permissions_are_enforced(self):
        u = user(); u["perms"]["claude"] = {}; core.add_item(u, "r2-1")
        for t in ("get_food_cart", "get_food_orders", "get_addresses", "your_go_to_items"):
            with self.assertRaises(mcp.NeedsPermission): mcp.call(u, "claude", t, {})
        self.assertTrue(mcp.call(u, "claude", "search_menu", {"query": "thali"})["items"])
    def test_no_tool_places_an_order(self):
        names = {n for t in mcp.TOOLS.values() for n in t}; self.assertFalse(names & {"place_food_order", "checkout", "confirm_order"})
    def test_basket_journey(self):
        u = user(); u["perms"]["chatgpt"] = {}; m = assistant.chat(u, "chatgpt", "I have ₹300. Find a filling vegetarian dinner with a beverage."); c = next(x for x in m["cards"] if x["pick"]); self.assertLessEqual(c["total"], 300); self.assertTrue(any(ITEMS[i["id"]]["beverage"] for i in c["items"])); self.assertFalse(u["cart"]["items"])
        assistant.act(u, "chatgpt", "approve"); self.assertFalse(u["cart"]["items"]); assistant.act(u, "chatgpt", "grant", "cart"); self.assertEqual(core.quote(u)["total"], c["total"])
    def test_failed_cart_update_changes_nothing(self):
        u = user(); core.add_item(u, "r2-1")
        with self.assertRaises(AppError): mcp.call(u, "native", "update_food_cart", dict(restaurantId="r14", cartItems=[dict(menu_item_id="r14-1", quantity=1), dict(menu_item_id="r14-3", quantity=1)]))
        self.assertEqual([l["item_id"] for l in u["cart"]["items"]], ["r2-1"])
    def test_dinner_and_groceries_in_one_sentence(self):
        u = user(); m = assistant.chat(u, "native", "I need dinner under ₹200 and some groceries for tonight."); self.assertEqual([c["kind"] for c in m["cards"]][-1], "products"); self.assertLessEqual(m["cards"][0]["total"], 200); self.assertEqual(core.quote(u)["count"], 0)
        self.assertIn("two separate deliveries", m["text"]); assistant.act(u, "native", "approve"); q = core.quote(u)
        if not q["count"]: assistant.act(u, "native", "grant", "cart"); q = core.quote(u)
        self.assertTrue(q["lines"]); self.assertEqual(len(q["im_lines"]), 3); self.assertEqual(q["shipments"], 2); self.assertFalse(orders.active(u))
        self.assertIsNone(assistant._split("filling veg dinner with a beverage")); self.assertIsNone(assistant._split("milk and bread")); self.assertEqual(assistant._split("milk and a veg dinner"), ("a veg dinner", "milk"))
    def test_modify_needs_a_confirming_click(self):
        u = user(); core.add_item(u, "r2-1"); o = orders.place(u, True); t = o["total"]; m = assistant.chat(u, "native", "I forgot to add a sweet lassi. Can you add it to my existing order?"); self.assertEqual(o["total"], t); a = next(a for a in m["actions"] if a["id"] == "confirm_change")
        assistant.chat(u, "native", "yes"); self.assertEqual(o["total"], t); assistant.act(u, "native", "confirm_change", a["value"]); self.assertGreater(o["total"], t)


class Http(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.s = app.serve(port=0); c.port = c.s.server_address[1]; threading.Thread(target=c.s.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(c): c.s.shutdown(); c.s.server_close()
    def req(self, m, p, body=None, **h):
        k = http.client.HTTPConnection("127.0.0.1", self.port); h = {a.replace("_", "-"): b for a, b in h.items()}
        if body is not None: body = json.dumps(body); h.setdefault("Content-Type", "application/json")
        k.request(m, p, body, h); r = k.getresponse(); d = r.read(); k.close(); return r.status, d, r.headers
    def test_guards(self):
        self.assertEqual(self.req("GET", "/../server/app.py")[0], 404); self.assertEqual(self.req("GET", "/%2e%2e/run.py")[0], 404); self.assertEqual(self.req("GET", "/api/state", Host="evil.example")[0], 403)
        self.assertEqual(self.req("POST", "/api/cart/clear", {}, Origin="http://evil.example")[0], 403); self.assertEqual(self.req("POST", "/api/cart/clear", {}, Content_Type="text/plain")[0], 415); self.assertEqual(self.req("GET", "/api/nothing")[0], 404)
    def test_every_get_route(self):
        for p in ("state", "home", "budget?cap=100", "suggest?q=pan", "search?q=dosa", "restaurant/r1", "instamart", "nutrition?goal=lowcal", "complements", "slots", "orders", "pass", "groups", "connect", "chat/native", "ops", "impact"): self.assertEqual(self.req("GET", "/api/"+p)[0], 200, p)
        self.assertEqual(self.req("GET", "/api/ops?hour=abc")[0], 400); self.assertEqual(self.req("GET", "/api/restaurant/zz")[0], 404)
    def test_mcp_protocol_and_revocation(self):
        self.assertEqual(self.req("POST", "/mcp/food", dict(jsonrpc="2.0", id=1, method="initialize"))[0], 401); u = user(); u["perms"]["claude"] = {"cart": True}; t = mcp.issue_token(u, "claude")
        c = mcp.LiveClient(f"http://127.0.0.1:{self.port}/mcp/food", t); self.assertIn("SIMULATED", c.initialize()["serverInfo"]["name"]); self.assertIn("search_menu", [x["name"] for x in c.tools()])
        self.assertFalse(c.call("update_food_cart", dict(restaurantId="r2", cartItems=[dict(menu_item_id="r2-1", quantity=2)])).get("isError")); self.assertEqual(core.quote(u)["count"], 2); self.assertTrue(c.call("get_food_orders", {})["isError"])
        self.assertFalse(mcp.LiveClient(f"http://127.0.0.1:{self.port}/mcp/food", "bad").status()["signed_in"]); mcp.revoke(u, "claude"); self.assertFalse(c.status()["signed_in"])


if __name__ == "__main__": unittest.main()
