"""Series for v18.13 (the corrected engine): the synthetic markets of test_v18 plus one series BUILT to trigger each
correction. Shared by tests/test_v1813.py and scripts/v1813_measure.py, so the report and the tests read the same bars.

Everything here is made up. It proves a MECHANISM (this rule changes that output on these bars) — never a trading result."""
from __future__ import annotations

import random

T0 = 1760000000 // 86400 * 86400          # 2025-10-09 00:00 UTC — London on BST (UTC+1), New York on EDT (UTC-4)


def gen(t0, span, n, p0, vol, seed, drift=0.0):
    """The generator of test_v18 (same numbers for drift 0), with an optional per-bar drift."""
    rnd = random.Random(seed)
    out, p = [], p0
    for k in range(n):
        o = p
        c = o + rnd.gauss(0, vol) + drift
        out.append({"t": t0 + k * span, "o": o, "h": max(o, c) + abs(rnd.gauss(0, vol * .6)),
                    "l": min(o, c) - abs(rnd.gauss(0, vol * .6)), "c": c, "v": rnd.randint(100, 900)})
        p = c
    return out


def ctx(seed=1):
    """test_v18._ctx, number for number."""
    return {"h1": gen(T0 - 400 * 3600, 3600, 900, 4000, 6, seed), "h4": gen(T0 - 300 * 14400, 14400, 600, 4000, 12, seed + 1),
            "d": gen(T0 - 200 * 86400, 86400, 260, 4000, 30, seed + 2), "dxy_d": gen(T0 - 200 * 86400, 86400, 260, 100, .4, seed + 3),
            "yld_d": gen(T0 - 200 * 86400, 86400, 260, 4.2, .05, seed + 4), "oil_h1": gen(T0 - 400 * 3600, 3600, 900, 70, .4, seed + 5),
            "dxy_1m": gen(T0, 60, 15000, 100, .03, seed + 6)}


# name -> (ticker, p0, vol, seed, mintick): the plain synthetic markets every correction is measured on
PLAIN = {"GOLD": ("GOLD", 4000, 3, 4, 0.01), "BTC": ("BTC", 90000, 120, 11, 0.01), "USDJPY": ("USDJPY", 150, 0.08, 5, 0.001),
         "US30": ("US30", 44000, 30, 9, 0.1), "SILVER": ("SILVER", 50, 0.08, 3, 0.001)}


def plain(name: str, n: int = 1000):
    ticker, p0, vol, seed, mintick = PLAIN[name]
    return ticker, gen(T0, 900, n, p0, vol, seed), ctx(seed), mintick


# ------------------------------------------------------------------ built for `tickers` and `whitelist_exact`
def named(ticker: str, n: int = 1000):
    """One market under another NAME: the BTC series on a chart called e.g. BTCDOM, or the US30 series called US100 / OIL.
    The bars are identical whatever the name — only the name decides what the engine does with them."""
    if ticker == "OIL":                                   # priced like oil, so the Oil market's own thresholds fit
        return ticker, gen(T0, 900, n, 70, 0.12, 9), ctx(9), 0.01
    src = "BTC" if ticker.startswith(("BTC", "ETH")) else "US30"
    _, bars, c, mintick = plain(src, n)
    return ticker, bars, c, mintick


def trap_on_fire(n: int = 1000):
    """GOLD seed 147 — found by search: with `ny_trap` on, a SMART_SCALP fire lands on a bar the trap detector marks, so
    the correction is visible in a FIRE's payload (trap_bias), not only on the dashboard."""
    return "GOLD", gen(T0, 900, n, 4000, 3, 147), ctx(147), 0.01


# ------------------------------------------------------------------ built for `dxy_squelch`
CHAOS_BAR = 350                           # the chart bar that holds the one chaotic DXY minute


def dxy_chaos(n: int = 1000):
    """GOLD (seed 4: all four fire kinds) with a CALM 1m DXY and exactly one chaotic minute (range 0.2 % of price, the
    threshold is 0.15 %) inside chart bar CHAOS_BAR."""
    ticker, bars, c, mintick = plain("GOLD", n)
    m = [{"t": T0 + k * 60, "o": 100.0, "h": 100.01, "l": 99.99, "c": 100.0, "v": 10} for k in range(n * 15)]
    k = CHAOS_BAR * 15 + 2
    m[k] = {**m[k], "h": 100.1, "l": 99.9}
    return ticker, bars, {**c, "dxy_1m": m}, mintick


# ------------------------------------------------------------------ built for `trend_age`
def no_h1_flip(n: int = 1000, start: int = 0):
    """GOLD drifting up under an H1 series that only rises: H1 is bull on every bar, so there is NO H1 trend flip anywhere
    in the history. `start` drops the first chart bars — the same market loaded from a later bar."""
    bars = gen(T0, 900, 1000, 4000, 3, 21, drift=0.25)[start:start + n if start + n <= 1000 else None]
    c = ctx(21)
    c["h1"] = [{"t": T0 - 400 * 3600 + k * 3600, "o": 3000 + k, "h": 3001.5 + k, "l": 2999.5 + k, "c": 3001 + k, "v": 100} for k in range(900)]
    return "GOLD", bars, c, 0.01


# ------------------------------------------------------------------ built for `ny_trap`
def london_sweep(days: int = 7):
    """GOLD, 15m, flat at 4000 with 1-point bars. Each day London (07:00-12:00 UTC is what the Pine RECORDS before New York
    opens) makes a 40-point range, except the last day: 10 points — a tight London. On that last day, in the cash-open
    killzone (09:30 ET = 13:30 UTC), one 13-point candle trades above London's high and closes back: the sweep the trap
    detector exists for. The series ends on that candle, so the dashboard row shows it."""
    bars = []
    for d in range(days):
        tight = d == days - 1
        for k in range(96):
            t = T0 + d * 86400 + k * 900
            b = {"t": t, "o": 4000.0, "h": 4000.5, "l": 3999.5, "c": 4000.0, "v": 300}
            if k == 28:                                   # 07:00 UTC: London's high
                b["h"] = 4005.0 if tight else 4020.0
            if k == 29:                                   # 07:15 UTC: London's low
                b["l"] = 3995.0 if tight else 3980.0
            if tight and k == 54:                         # 13:30 UTC = 09:30 New York
                b.update(h=4012.0, l=3999.0, c=4001.0)
            bars.append(b)
            if tight and k == 54:
                break
    c = ctx(4)
    for key in ("dxy_1m", "dxy_d", "yld_d", "oil_h1"):
        c[key] = []
    return "GOLD", bars, c, 0.01
