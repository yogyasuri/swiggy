#!/usr/bin/env python3
"""Start the Swiggy Next prototype: python3 run.py [--port 8080] [--lan ADDRESS]"""
import argparse
from server import app

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--port", type=int, default=8080)
    a.add_argument("--lan", metavar="ADDRESS", help="also accept friends on your network, e.g. 192.168.1.20 (for group ordering)")
    o = a.parse_args(); s = app.serve(o.lan or "127.0.0.1", o.port)
    print(f"Swiggy Next prototype (simulated data): http://{o.lan or 'localhost'}:{o.port}", flush=True)
    try: s.serve_forever()
    except KeyboardInterrupt: pass
