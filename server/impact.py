"""Three separate kinds of number, never mixed: simulated, counted, and hypothetical."""
from . import ops

_cache = None
def simulated():
    global _cache
    if _cache: return _cache
    out = []
    for label, h, r in (("Lunch peak", 13, 48), ("Quiet afternoon", 16, 36), ("Dinner peak", 20, 48)):
        rs = [ops.run(hour=h, riders=r, seed=s) for s in range(1, 9)]
        avg = lambda side, k: round(sum(x[side][k] for x in rs)/len(rs), 2)
        rng = lambda side, k: [min(x[side][k] for x in rs), max(x[side][k] for x in rs)]
        out.append(dict(label=label, riders=r, runs=len(rs), orders=round(avg("baseline", "orders")), metrics={k: dict(before=avg("baseline", k), after=avg("optimised", k), before_range=rng("baseline", k), after_range=rng("optimised", k))
                   for k in ("cost","per_hour","on_time","avg_min","wait","km_per_order","util","eta_err","batched")}))
    _cache = out
    return out


HYPOTHESES = [  # metric, today, target, unit, better, feature, how to test it
 ("Taps to reorder a usual meal", 9, 3, "", "down", "One-tap reorder", "Count taps from app open to order confirmation"),
 ("Search-to-cart conversion", 22, 28, "%", "up", "Plain-language search, delivered price", "A/B test on search sessions"),
 ("Cart abandonment", 60, 52, "%", "down", "Every charge shown before checkout", "A/B test on carts above ₹99"),
 ("Repeat order within 14 days", 38, 44, "%", "up", "Usuals and Meal Pass", "Cohort comparison, new and returning students"),
 ("Orders that add Instamart", 4, 7, "%", "up", "Complements with a stated reason", "Holdout without cross-category suggestions"),
 ("Group orders among students", 2, 6, "%", "up", "Shared basket link", "Share of orders with three or more participants"),
 ("Meal Pass adoption", 0, 5, "%", "up", "Break-even shown before purchase", "Active passes over monthly student customers"),
 ("Nutrition discovery use", 0, 10, "%", "up", "Protein-per-rupee ranking", "Monthly customers who open and add from nutrition"),
]


def report(u):
    e = u["events"]; g = lambda k: e.get(k, 0); runs = u.get("runs", [])
    return dict(simulated=simulated(), backtest=ops.backtest(),
                session=dict(searches=g("searches"), budget=g("searches_budget"), adds=g("add_to_cart"), orders=g("orders"), reorders=g("reorders"), instamart=g("add_instamart"), cross=g("orders_cross_category"), groups=g("groups"), group_orders=g("orders_group"),
                             passes=g("mealpass"), ai_messages=g("ai_messages"), ai_baskets=g("ai_baskets"), nutrition=g("nutrition_views"), modified=g("orders_modified"), runs=runs[-6:]),
                hypotheses=[dict(metric=a, today=b, target=c, unit=d, better=x, feature=f, test=t) for a, b, c, d, x, f, t in HYPOTHESES])
