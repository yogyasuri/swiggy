"""Figures for the introduction film. Everything runs through the same pricing, assistant and slot code as the app,
on a throwaway student, so the film can't show a number the prototype wouldn't."""
from . import assistant, core, fulfil, social
from .catalog import ITEMS

ASK = "I need dinner under ₹200 and some groceries for tonight."
FRIENDS = (("You", "r2-2"), ("Asha", "r2-3"), ("Kabir", "r2-1"), ("Meera", "r2-4"))


def _cart(*ids, im=(), **more):
    u = core.new_user(); u["stamps"] = 0
    for i in ids: core.add_item(u, i)
    u["cart"].update(im=[dict(id=i, qty=1) for i in im], **more); return u


def script():
    u = core.new_user(); chat = assistant.chat(u, "native", ASK); assistant.act(u, "native", "approve")
    out = dict(ask=ASK, chat=chat, chat_cart=core.quote(u), dish=core.item_view(u, ITEMS["r2-2"]))
    out["cart"] = core.quote(_cart("r2-2", im=("im1", "im9")))
    p = _cart("r2-2"); social.activate(p, "month15", True); p["mealpass"]["credits"] = 9; out["without_pass"] = core.quote(p); p["cart"]["use_pass"] = True
    out["with_pass"] = core.quote(p); out["mealpass"] = p["mealpass"]
    g = _cart(*[i for _, i in FRIENDS])
    for l in g["cart"]["items"]: l["by"] = next(n for n, i in FRIENDS if i == l["item_id"])
    out["group"] = dict(together=core.quote(g), apart=sum(core.quote(_cart(i))["total"] for _, i in FRIENDS))
    s = _cart("r2-2"); xs = fulfil.slots(s, "r2"); best = next((x for x in xs if x.get("recommended")), None) or xs[0]
    k = xs.index(best); out["slots"] = xs[max(0, min(k, len(xs)-3)):][:3]; out["slot"] = best
    return out
