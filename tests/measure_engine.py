"""Average the fulfilment simulation over many random draws: python3 tests/measure_engine.py [runs]
Everything here is simulated. The baseline is a plain rule (nearest free rider, one order per trip), not Swiggy's dispatch."""
import os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from server import ops
CASES = {"Lunch, 1 pm": dict(hour=13), "Quiet afternoon, 4 pm": dict(hour=16, riders=36), "Dinner, 8 pm": dict(hour=20), "Dinner, heavy traffic": dict(hour=20, traffic=1.5), "Dinner, sharing off": dict(hour=20, batching=False)}
KEYS = ["orders", "avg_min", "p90", "on_time", "km_per_order", "cost", "eta_err", "batched"]
def one(a):
    r = ops.run(seed=a[1], **CASES[a[0]]); return a[0], r["baseline"], r["optimised"]
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    with ProcessPoolExecutor(max(1, min(4, (os.cpu_count() or 2)-1))) as p: out = list(p.map(one, [(c, s) for c in CASES for s in range(1, n+1)], chunksize=5))
    print(f"{n} runs each, baseline -> engine"); print("case".ljust(24), *(k.rjust(15) for k in KEYS))
    for c in CASES:
        rs = [(b, o) for k, b, o in out if k == c]; m = lambda i, k: sum(r[i][k] for r in rs)/n
        print(c.ljust(24), *(f"{m(0, k):.1f} -> {m(1, k):.1f}".rjust(15) for k in KEYS))
