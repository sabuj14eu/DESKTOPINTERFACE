"""Series that MUST trigger each of the eleven chart studies, and the chart payload built from them exactly as the
/studies route builds it. Hand-drawn shapes (a textbook Wolfe wedge, a HH from a HL, an Asian range swept in London,
a 61.8% pullback onto a broken level) and one seeded market window for the two rule sets too long to draw by hand.
Not a market: the point is that a study which cannot fire here cannot fire anywhere."""
import math
from datetime import datetime, timezone

from signalmesh_terminal import overnight, strategies, studies as st, swingsetups, zigzag

import market

STEP = 900
T0 = market.START + 14 * 86400          # a Monday 00:00 UTC


def legs(points, per=12, wick=0.05, t0=T0, step=STEP):
    """Bars travelling in straight legs through `points`: every turn is a clean swing."""
    out, i = [], 0
    for a, b in zip(points, points[1:]):
        for s in range(per):
            o, c = a + (b - a) * s / per, a + (b - a) * (s + 1) / per
            out.append({"t": t0 + i * step, "o": o, "h": max(o, c) + wick, "l": min(o, c) - wick, "c": c, "v": 100.0 + (i * 37) % 200})
            i += 1
    return out


# ---- Wolfe: a lead-in, then 1-2-3-4-5 of a converging wedge (line 2-4 steeper than line 1-3), then the move to the 1-4 line
WEDGE = [100, 114, 100, 110, 97, 103, 94.2, 112]


def wolfe_wedge(bull=True, per=12, after=None, rise=60):
    """`rise` = bars the move from point 5 to the 1-4 line takes; `after` = bars kept after point 5 (None: all)."""
    pts = WEDGE if bull else [200 - p for p in WEDGE]
    i5 = 6 * per                          # bars up to and including the bar that ends at point 5
    b = legs(pts[:7], per) + legs(pts[6:], rise, t0=T0 + i5 * STEP)
    return b if after is None else b[:i5 + after]


def wolfe_live(bull=True, per=12):
    """Cut two bars after point 5 is confirmed (strength 10): the pattern is LIVE."""
    return wolfe_wedge(bull, per, after=st.WW_L + 2)


def wolfe_fast_reversal(per=12):
    """The same wedge, but price leaves point 5 as fast as it came: when point 5 is confirmed the close is beyond the targets."""
    return wolfe_wedge(True, per, after=st.WW_L, rise=per)


def wolfe_four_points(per=12):
    """Points 1-4 confirmed, point 5 not printed yet: DEVELOPING."""
    return legs(WEDGE[:6], per) + legs([103, 99], per, t0=T0 + 5 * per * STEP)


# ---- ZigZag: L, H, HL, HH and a shallow pullback that confirms the HH without reaching the 50-61.8% zone
def zigzag_leg(per=14):
    return legs([104, 100, 110, 104, 116, 112.5], per)


# ---- Fibonacci plan (fib-plan-v1): lead-in pivots, then A low 100, B high 110, C low 104; `after` = the move away from C
def fib_abc(after):
    out = []
    for a, b, per in [(108, 104, 14), (104, 107, 14), (107, 100, 14), (100, 110, 14), (110, 104, 14), *after]:
        out += legs([a, b], per, t0=T0 + len(out) * STEP)
    return out


def fib_plan_open():
    """C confirmed, price still under B: the BUY STOP plan is waiting for its entry."""
    return fib_abc([(104, 109, 7)])


def fib_plan_passed():
    """Price leaves C so fast that it trades through B before C is confirmed: the entry is already behind price."""
    return fib_abc([(104, 116, 5), (116, 118, 10)])


# ---- Strategy 1: a HH from a HL whose 61.8% retracement sits on the high the leg broke; daily EMA50 above EMA200
def trend_pullback():
    b = legs([103, 95, 108, 100, 121, 116], 14, step=3600)
    daily = [{"t": T0 - (260 - n) * 86400, "o": 60 + n * 0.15, "h": 61 + n * 0.15, "l": 59.5 + n * 0.15, "c": 60.4 + n * 0.15, "v": 1000.0} for n in range(260)]
    return b, {"1d": daily, "4h": []}


# ---- Strategy 2: three quiet days; on the last one a London bar wicks under the Asian low and closes back inside
def asia_sweep(days=3):
    b = []
    n = days * 96
    for i in range(n):
        t = T0 + i * STEP
        o, c = 100 + 0.15 * math.sin((i - 1) / 3.0), 100 + 0.15 * math.sin(i / 3.0)
        b.append({"t": t, "o": o, "h": max(o, c) + 0.05, "l": min(o, c) - 0.05, "c": c, "v": 80.0 + (i * 13) % 90})
    sweep = (days - 1) * 96 + 29          # 07:15 UTC of the last day
    b[sweep] = {**b[sweep], "o": 99.95, "h": 100.0, "l": 99.45, "c": 99.97}
    b[sweep + 1]["o"] = 99.97
    b = b[:sweep + 4]
    daily = [{"t": T0 - (30 - d) * 86400, "o": 100.0, "h": 100.7, "l": 99.3, "c": 100.0, "v": 5000.0} for d in range(30 + days - 1)]
    return b, {"1d": daily, "4h": []}


# ---- Strategy 6 (us-index-open-v1): three flat days, then a New York open that breaks its first half hour, comes back and holds
def us_index_open(k=1.0):
    from datetime import datetime, timezone
    t0 = int(datetime(2026, 12, 9, 14, 30, tzinfo=timezone.utc).timestamp())          # a Wednesday, 09:30 New York (winter time)
    shape = [(100, 104, 98, 102), (102, 105, 99, 103), (103, 104.5, 102, 104), (104, 108.2, 103.8, 108), (108, 109, 107, 108.5), (106, 107.4, 105.2, 107.2)]
    rows = [(t, (100, 101, 99, 100)) for t in range(t0 - 3 * 86400, t0, 900)] + [(t0 + 900 * i, x) for i, x in enumerate(shape)]
    return [{"t": t, "o": o * k, "h": h * k, "l": l * k, "c": c * k, "v": 80.0 + (t // 900 * 13) % 90} for t, (o, h, l, c) in rows], t0


def us_index_open_ctx():
    b, t0 = us_index_open()
    saw = [60 + 0.25 * i + (2.0 * (i % 10) / 7 if i % 10 < 7 else -2.0) for i in range(140)]       # rising swing highs and lows
    h1 = [{"t": t0 + 1800 - (140 - i) * 3600, "o": c, "h": c + 0.3, "l": c - 0.3, "c": c, "v": 500.0} for i, c in enumerate(saw)]
    d0 = t0 // 86400 * 86400
    daily = [{"t": d0 - 86400 * i, "o": 100.0, "h": 130.0, "l": 70.0, "c": 100.0, "v": 5000.0} for i in (3, 2, 1)]
    return b, {"1h": h1, "1d": daily, "4h": [], "peers": {"US30": us_index_open(10)[0], "US500": us_index_open(2)[0]}, "_symbol": "US100"}


# ---- Strategy 7 (sweep-ifvg-v1): the swing high at 103 swept at the New York open, then a close through the gap of the leg into it
def sweep_ifvg_ctx():
    import test_sweep_ifvg as sw
    b, t0 = sw.series()
    v = lambda rows: [{**k, "v": 80.0 + (k["t"] // 60 * 13) % 90} for k in rows]          # noqa: E731
    ctx = sw.context(t0)
    return v(b), {"15m": v(ctx["15m"]), "1h": v(ctx["1h"]), "1d": v(ctx["1d"]), "4h": [], "peers": {k: v(x) for k, x in ctx["peers"].items()}, "_symbol": "US100"}


# ---- Strategies 3 and 4 (and an open swing setup): one window of the seeded market, 1h
def market_window(seed=2, end=1763, n=300):
    m = market.series(160, seed)
    b = m["1h"][end - n:end]
    return b, {k: [x for x in m[k] if x["t"] + (86400 if k == "1d" else 14400) <= b[-1]["t"] + 3600] for k in ("1d", "4h")}


def payload(symbol, tf, bars, ctx=None):
    """What GET /studies returns for these bars (routes.studies), without the journal and freshness blocks."""
    symbol = (ctx or {}).get("_symbol", symbol)          # the index study is for three instruments only: its series is drawn as one of them
    out = dict(st.analyse(symbol, tf, bars, "TEST SERIES — not a market"))
    out["calculated_at"] = "2027-01-01T00:00:00+00:00"
    out["swing"] = swingsetups.analyse(symbol, tf, bars)
    out["zigzag"] = zigzag.analyse(symbol, tf, bars)
    out["strategies"] = {sid: strategies.analyse(sid, symbol, tf, [dict(x) for x in bars], ctx or {}) for sid in strategies.STUDIES}
    # overnight-v1 reads closed 15m bars; "now" is the close of the series' last bar, so the same series always gives the same levels
    out["overnight"] = overnight.levels(bars if tf == "15m" else None, datetime.fromtimestamp(bars[-1]["t"] + st.TF_SEC.get(tf, 900), timezone.utc))
    out["decimals"] = 2
    return out


def scenarios():
    """name -> (tf, bars, ctx, the study ids that MUST draw here)."""
    tp, tp_ctx = trend_pullback()
    az, az_ctx = asia_sweep()
    mw, mw_ctx = market_window()
    ix, ix_ctx = us_index_open_ctx()
    sx, sx_ctx = sweep_ifvg_ctx()
    s2, s2_ctx = market_window(seed=1, end=571, n=500)         # 500 bars, as the chart loads: the confirmed entry two bars back is open and recordable
    return {
        "us_index_open": ("15m", ix, ix_ctx, ["st-s-index", "st-onh"]),
        "sweep_ifvg": ("1m", sx, sx_ctx, ["st-s-sweep"]),
        "wolfe_bull_live": ("15m", wolfe_live(True), None, ["st-wolfe", "st-fib", "st-avwap", "st-vp", "st-zigzag", "st-s-smc"]),
        "wolfe_bear_live": ("15m", wolfe_live(False), None, ["st-wolfe", "st-fib", "st-avwap", "st-vp", "st-zigzag"]),
        "wolfe_gone": ("15m", wolfe_fast_reversal(), None, ["st-wolfe"]),
        "wolfe_finished": ("15m", wolfe_wedge(True), None, ["st-wolfe", "st-avwap", "st-vp"]),
        "wolfe_developing": ("15m", wolfe_four_points(), None, ["st-wolfe", "st-avwap", "st-vp"]),
        "zigzag_leg": ("15m", zigzag_leg(), None, ["st-zigzag", "st-elliott", "st-fib", "st-avwap", "st-vp", "st-onh"]),
        "fib_plan_open": ("15m", fib_plan_open(), None, ["st-fib"]),
        "fib_plan_passed": ("15m", fib_plan_passed(), None, ["st-fib"]),
        "trend_pullback": ("1h", tp, tp_ctx, ["st-s-trend", "st-zigzag", "st-avwap", "st-vp"]),
        "asia_sweep": ("15m", az, az_ctx, ["st-s-asia", "st-avwap", "st-vp", "st-onh"]),
        "market_1h": ("1h", mw, mw_ctx, ["st-s-asia", "st-s-break", "st-s-range", "st-s-smc", "st-s-smc2", "st-swing", "st-zigzag", "st-avwap", "st-vp"]),
        "smc_confirm_open": ("1h", s2, s2_ctx, ["st-s-smc2"]),
    }
