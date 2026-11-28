"""A synthetic MARKET for strategy tests: 15m bars on the UTC grid, weekdays only (a 48-hour weekend gap), trend regimes that
switch, a quiet Asian session and a busier London / New York, plus the 1h, 4h and 1d series aggregated from the same bars.
Not a market — only shapes realistic enough that session, weekly-anchor and multi-timeframe rules can fire and be tested."""
import math
import random

START = 1_798_675_200          # a Monday 00:00 UTC (2026-12-28)


def m15(days=60, seed=1, base=100.0):
    r = random.Random(seed)
    out, px, drift, t = [], base, 0.0, START
    end = START + days * 86400
    while t < end:
        wd = ((t - START) // 86400) % 7
        if wd >= 5:
            t += 86400
            continue
        h = (t % 86400) // 3600
        if t % 86400 == 0 and r.random() < 0.25:
            drift = r.choice((-1, 1)) * r.uniform(0.0, 0.06)
        vol = 0.06 if h < 6 else 0.22 if 7 <= h < 17 else 0.12
        o = px
        c = o * (1 + (drift * vol + r.gauss(0, vol)) / 100)
        w = abs(r.gauss(0, vol)) / 100 * o
        out.append({"t": t, "o": o, "h": max(o, c) + w * r.random(), "l": min(o, c) - w * r.random(), "c": c, "v": float(50 + r.randrange(500))})
        px = c
        t += 900
    return out


def agg(b, step):
    out, cur = [], None
    for k in b:
        key = k["t"] - (k["t"] % step) if step < 86400 else k["t"] - (k["t"] % 86400)
        if cur is None or cur["t"] != key:
            cur = {"t": key, "o": k["o"], "h": k["h"], "l": k["l"], "c": k["c"], "v": k["v"]}
            out.append(cur)
        else:
            cur["h"], cur["l"], cur["c"], cur["v"] = max(cur["h"], k["h"]), min(cur["l"], k["l"]), k["c"], cur["v"] + k["v"]
    return out


def series(days=300, seed=1):
    b = m15(days, seed)
    return {"15m": b, "1h": agg(b, 3600), "4h": agg(b, 14400), "1d": agg(b, 86400)}
