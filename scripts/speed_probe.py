#!/usr/bin/env python3
"""HOW LONG DOES EACH READ TAKE? — read-only timings of the routes the screen polls, so "slow" becomes a number with a name.

Each route is read three times: the FIRST read (may be a cache miss: the adapter asks SignalMesh), then two more (the adapter's
own cache). Printed per route: seconds for each read, the size of the answer, and the size compressed. GET only; nothing is
written; no value of any answer is printed. Run by scripts/speed.sh inside the container.
"""
from __future__ import annotations

import gzip
import os
import sys
import time
import urllib.request

TERM = os.environ.get("TERM_URL", "http://127.0.0.1:8090").rstrip("/")
KEY = os.environ.get("SM_KEY", "")
SYM = (sys.argv[1] if len(sys.argv) > 1 else "GOLD").upper()
ROUTES = ["/api/terminal/health", "/api/terminal/market-watch", "/api/terminal/gaps", f"/api/terminal/candles?symbol={SYM}&tf=15m&n=1000",
          f"/api/terminal/decision?symbol={SYM}", "/api/terminal/signals?bucket=all", f"/api/terminal/coverage?symbol={SYM}", "/api/terminal/accounts",
          f"/api/terminal/calendar?symbol={SYM}", f"/api/terminal/news?symbol={SYM}", "/api/terminal/system", "/api/terminal/instruments",
          f"/api/terminal/v18/signals?limit=200", "/api/terminal/trades?status=closed", "/api/terminal/performance"]


def read(path: str) -> tuple[float, int, int, str]:
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(urllib.request.Request(TERM + path, headers={"X-Terminal-Key": KEY, "Accept-Encoding": "identity"}), timeout=60) as r:  # noqa: S310
            body = r.read()
            return time.perf_counter() - t0, len(body), len(gzip.compress(body, 5)), str(r.status)
    except Exception as exc:  # noqa: BLE001 — a failing route is a row of the table, not the end of it
        return time.perf_counter() - t0, 0, 0, type(exc).__name__ + (f" {exc.code}" if hasattr(exc, "code") else "")


def main() -> int:
    print(f"{'route':58} {'first':>7} {'2nd':>7} {'3rd':>7} {'bytes':>9} {'gzip':>8}  status")
    slow = []
    for p in ROUTES:
        a, b, c = read(p), read(p), read(p)
        print(f"{p:58} {a[0]:7.2f} {b[0]:7.2f} {c[0]:7.2f} {a[1]:9d} {a[2]:8d}  {a[3]}")
        if a[0] >= 1.0 or min(b[0], c[0]) >= 0.3:
            slow.append(p)
    print("seconds per read · first = may ask SignalMesh; 2nd / 3rd = the adapter's cache · bytes = the answer; gzip = what a browser downloads")
    print(("slow here (first read 1 s or more, or a cached read 0.3 s or more): " + ", ".join(slow)) if slow else "no route was slow by this probe's two limits (1 s first read, 0.3 s cached)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
