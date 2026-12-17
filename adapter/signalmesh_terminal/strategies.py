"""SEVEN STRATEGIES — trend-pullback-v1, asia-sweep-v1, break-retest-v1, range-revert-v1, smc-ob-v1 (Smart Money, added 2026-12-07),
us-index-open-v1 (US100 / US30 / US500 only, added 2026-12-16) and smc-ob-v2 (the same order block, entered only after a rejection
and a confirmation, added 2026-12-17 BESIDE smc-ob-v1, which is unchanged).

Shyam pasted four rule sets on 2026-11-28 ("some one tell this 4 system better so would make name and try to make this")
and approved building them. They are written here from his text; where the terminal could not follow the text exactly,
the difference is printed in each study's `deviations` and in docs/RELEASES.md. The claims that came with them ("high
precision", "high win rate") carry no numbers: each study is DISPLAY-ONLY and RECORDED in the Forecast Journal, and its
confidence is UNKNOWN until 20 have finished, judged from about 100 LIVE (Evidence Law).

Every study: closed bars only, made on the bar where its last condition is met (never earlier), no order, an input to
nothing. Every level is a HYPOTHETICAL ANALYSIS LEVEL.

WINDOW INDEPENDENCE (lesson of zigzag-v1): the recorder reads a sliding window of bars, so every indicator here
uses a SIMPLE mean (ATR, RSI, ADX) that depends only on the bars just before it, never on where the window starts. The
daily EMA 50 / 200 of trend-pullback is read from 1,000 stored daily bars, where an EMA has long settled.

WHAT SCORE-V1 CANNOT DO (said once, applies to all four): it has no pending-order expiry and no "cancel if TP1 trades
first", and it scores the whole position (no 50% close, no stop to breakeven). The journal therefore records what the
LEVELS did; the text's order management needs a new score version (score-v2-partial), never an edit of score-v1.
"""
from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import zigzag as zz
from .journal import TF_SECONDS, ForecastRefused, score, validate
from .smc import L_EXTERNAL, pivots, structure
from .studies import LEVEL_LABEL, MIN_BARS, TF_SEC

WARMUP = 150
N = 14
LOOK = 100        # bars of history a setup may use; < WARMUP, so a recorded setup's history is always inside the recorder's window


# ------------------------------------------------------------------ window-independent indicators (simple means)
def _tr(b: list[dict], i: int) -> float:
    k = b[i]
    return k["h"] - k["l"] if i == 0 else max(k["h"] - k["l"], abs(k["h"] - b[i - 1]["c"]), abs(k["l"] - b[i - 1]["c"]))


def atr(b: list[dict], n: int = N) -> list[float | None]:
    return zz.atr_sma(b, n)


def rsi(b: list[dict], n: int = N) -> list[float | None]:
    """RSI, simple-mean form (Cutler): mean gain / mean loss of the last n closes."""
    out: list[float | None] = [None] * len(b)
    for i in range(n, len(b)):
        g = l_ = 0.0
        for j in range(i - n + 1, i + 1):
            d = b[j]["c"] - b[j - 1]["c"]
            g, l_ = g + max(d, 0.0), l_ + max(-d, 0.0)
        out[i] = 100.0 if l_ == 0 else 100 - 100 / (1 + g / l_)
    return out


def adx(b: list[dict], n: int = N) -> list[float | None]:
    """ADX, simple-mean form: DI from n-bar sums of +DM / -DM / TR, ADX = mean of the last n DX."""
    dx: list[float | None] = [None] * len(b)
    for i in range(n, len(b)):
        pdm = mdm = tr = 0.0
        for j in range(i - n + 1, i + 1):
            up, dn = b[j]["h"] - b[j - 1]["h"], b[j - 1]["l"] - b[j]["l"]
            pdm += up if up > dn and up > 0 else 0.0
            mdm += dn if dn > up and dn > 0 else 0.0
            tr += _tr(b, j)
        if tr > 0:
            pdi, mdi = 100 * pdm / tr, 100 * mdm / tr
            dx[i] = 0.0 if pdi + mdi == 0 else 100 * abs(pdi - mdi) / (pdi + mdi)
    out: list[float | None] = [None] * len(b)
    for i in range(2 * n, len(b)):
        w = dx[i - n + 1:i + 1]
        if all(v is not None for v in w):
            out[i] = sum(w) / n
    return out


def ema(vals: list[float], n: int) -> list[float | None]:
    out: list[float | None] = []
    k, e = 2 / (n + 1), None
    for i, v in enumerate(vals):
        e = v if e is None else v * k + e * (1 - k)
        out.append(e if i >= n - 1 else None)
    return out


def _closed_before(series: list[dict], t: int, step: int) -> list[dict]:
    """Bars of another timeframe whose CLOSE is at or before time t (no lookahead across timeframes)."""
    return [k for k in series if k["t"] + step <= t]


def _plan(side: str, name: str, made: dict, lo: float, hi: float, sl: float, tp1: float, tp2: float, horizon: int, detail: dict,
          recordable: bool, mode: str = "zone") -> dict:
    return {"side": side, "word": ("BUY" if side == "LONG" else "SELL") + (" LIMIT" if mode == "zone" else " at close"), "name": name,
            "made_bar": made["t"], "made_price": made["c"], "entry_mode": mode, "zone_low": lo, "zone_high": hi, "sl": sl, "tp1": tp1, "tp2": tp2,
            "horizon_bars": horizon, "detail": detail, "recordable": recordable, "level_label": LEVEL_LABEL}


def _ok(p: dict) -> bool:
    lo, hi, sl, t1, t2 = p["zone_low"], p["zone_high"], p["sl"], p["tp1"], p["tp2"]
    return (sl < lo <= hi < t1 <= t2) if p["side"] == "LONG" else (sl > hi >= lo > t1 >= t2)


# ------------------------------------------------------------------ 1. trend-pullback-v1
def trend_pullback(b: list[dict], step: int, ctx: dict) -> list[dict]:
    """zigzag-v2's with-structure leg + daily EMA50 vs EMA200 + a broken level inside the 61.8% area."""
    daily = ctx.get("1d") or []
    if len(b) < MIN_BARS or len(daily) < 200:
        return []
    _, _, log = zz.walk(b, with_log=True)
    a = atr(b)
    out = []
    for p in log:
        start = p["start"]
        if start is None or p["label"] not in ("HH", "LL") or start["label"] != ("HL" if p["label"] == "HH" else "LH"):
            continue
        j, long = p["ci"], p["label"] == "HH"
        d = _closed_before(daily, b[j]["t"], 86400)
        if len(d) < 200:
            continue
        e50, e200 = ema([k["c"] for k in d], 50)[-1], ema([k["c"] for k in d], 200)[-1]
        if e50 is None or e200 is None or (long and not e50 > e200) or (not long and not e50 < e200):
            continue
        leg = abs(p["price"] - start["price"])
        f618 = p["price"] - 0.618 * leg if long else p["price"] + 0.618 * leg
        aj = a[j]
        if not aj or leg <= 0:
            continue
        # confluence: a pivot of the leg's END kind, made BEFORE the leg started, that the leg broke, lying within 0.5 ATR of the 61.8% level
        broken = [q for q in log if q["kind"] == p["kind"] and q["i"] < start["i"] and q["ci"] <= j and j - q["i"] <= LOOK
                  and ((start["price"] < q["price"] < p["price"]) if long else (p["price"] < q["price"] < start["price"])) and abs(q["price"] - f618) <= 0.5 * aj]
        if not broken:
            continue
        buf = 0.1 * aj
        lo, hi = (f618, f618 + buf) if long else (f618 - buf, f618)
        sl = start["price"] - 0.5 * aj if long else start["price"] + 0.5 * aj
        tp1, tp2 = p["price"], (start["price"] + 1.272 * leg if long else start["price"] - 1.272 * leg)
        x = _plan("LONG" if long else "SHORT", f"TREND PULLBACK {'BUY' if long else 'SELL'} 61.8% after {p['label']} (daily EMA50 {'>' if long else '<'} 200, broken level {broken[-1]['price']:.6g})",
                  b[j], lo, hi, sl, tp1, tp2, 60, {"leg_from": start["price"], "leg_to": p["price"], "broken_level": broken[-1]["price"], "ema50": e50, "ema200": e200},
                  j >= WARMUP and p["n_before"] >= 4)
        if (b[j]["c"] < lo) if long else (b[j]["c"] > hi):
            continue                                        # already through the zone on the bar that made it
        if _ok(x):
            out.append(x)
    return out


# ------------------------------------------------------------------ 2. asia-sweep-v1
def _utc(t: int) -> datetime:
    return datetime.fromtimestamp(t, timezone.utc)


def asia_sweep(b: list[dict], step: int, ctx: dict) -> list[dict]:
    daily = ctx.get("1d") or []
    if len(b) < MIN_BARS or step > 3600 or len(daily) < N + 1:
        return []
    a = atr(b)
    out = []
    days: dict = {}
    for i, k in enumerate(b):
        days.setdefault(_utc(k["t"]).date(), []).append(i)
    for day, idx in days.items():
        asia = [i for i in idx if _utc(b[i]["t"]).hour < 6 and b[i]["t"] + step <= _utc(b[i]["t"]).replace(hour=6, minute=0, second=0).timestamp()]
        if len(asia) < max(2, int(6 * 3600 / step * 0.8)):
            continue                                        # not enough of the Asian session stored
        hi, lo = max(b[i]["h"] for i in asia), min(b[i]["l"] for i in asia)
        d = _closed_before(daily, int(b[asia[0]]["t"]), 86400)
        if len(d) < N + 1:
            continue
        datr = sum(_tr(d, m) for m in range(len(d) - N, len(d))) / N
        if hi - lo > 1.2 * datr:
            continue                                        # Asian range already extended
        pdh, pdl = d[-1]["h"], d[-1]["l"]
        for i in idx:
            h = _utc(b[i]["t"]).hour
            if not 7 <= h < 10 or not a[i]:
                continue
            k = b[i]
            for long in (True, False):
                swept = (k["l"] <= lo - 0.2 * a[i] and lo < k["c"] < hi) if long else (k["h"] >= hi + 0.2 * a[i] and lo < k["c"] < hi)
                if not swept:
                    continue
                mid = (k["h"] + k["l"]) / 2
                buf = 0.05 * a[i]
                zlo, zhi = (mid, mid + buf) if long else (mid - buf, mid)
                sl = k["l"] - 0.3 * a[i] if long else k["h"] + 0.3 * a[i]
                risk = abs((zlo + zhi) / 2 - sl)
                tp1 = hi if long else lo
                tp2 = pdh if long else pdl
                if (long and tp2 <= tp1) or (not long and tp2 >= tp1):
                    tp2 = (zhi + 2 * risk) if long else (zlo - 2 * risk)
                x = _plan("LONG" if long else "SHORT", f"ASIA SWEEP {'BUY' if long else 'SELL'} — London swept the Asian {'low' if long else 'high'}, closed back inside",
                          k, zlo, zhi, sl, tp1, tp2, max(8, int(12 * 3600 / step)), {"asia_high": hi, "asia_low": lo, "daily_atr": datr, "prev_day_high": pdh, "prev_day_low": pdl},
                          i >= WARMUP)
                if _ok(x):
                    out.append(x)
            break_out = [x for x in out if x["made_bar"] == k["t"]]
            if break_out:
                break                                       # one sweep setup per day: the first one
    out.sort(key=lambda x: x["made_bar"])
    return out


# ------------------------------------------------------------------ 3. break-retest-v1
def break_retest(b: list[dict], step: int, ctx: dict) -> list[dict]:
    if len(b) < MIN_BARS:
        return []
    a, r = atr(b), rsi(b)
    piv = pivots(b, 5)
    out = []
    used: dict = {}
    for j in range(1, len(b)):
        k, aj, rj = b[j], a[j], r[j]
        if not aj or rj is None:
            continue
        rng = k["h"] - k["l"]
        if rng <= 0 or abs(k["c"] - k["o"]) / rng <= 0.6:
            continue
        known = [p for p in piv if p["ci"] < j and j - p["i"] <= LOOK]
        for long in (True, False):
            if long and not (k["c"] > k["o"] and 55 < rj <= 72):
                continue
            if not long and not (k["c"] < k["o"] and 28 <= rj < 45):
                continue
            kind = "H" if long else "L"
            cands = [p for p in known if p["kind"] == kind and ((b[j - 1]["c"] <= p["price"] < k["c"]) if long else (k["c"] < p["price"] <= b[j - 1]["c"]))]
            for p in sorted(cands, key=lambda p: -p["i"]):
                touches = [q for q in known if q["kind"] == kind and abs(q["price"] - p["price"]) <= 0.25 * aj]
                if len(touches) < 2 or j - used.get((kind, round(p["price"], 10)), -10**9) <= 50:
                    continue
                used[(kind, round(p["price"], 10))] = j
                lvl = p["price"]
                buf = 0.1 * aj
                zlo, zhi = (lvl, lvl + buf) if long else (lvl - buf, lvl)
                sl = lvl - aj if long else lvl + aj
                mid = (zlo + zhi) / 2
                risk = abs(mid - sl)
                tp1 = mid + 1.5 * risk if long else mid - 1.5 * risk
                beyond = [q["price"] for q in known if q["kind"] == kind and ((q["price"] > tp1) if long else (q["price"] < tp1))]
                tp2 = (min(beyond) if long else max(beyond)) if beyond else (mid + 2.5 * risk if long else mid - 2.5 * risk)
                x = _plan("LONG" if long else "SHORT", f"BREAK + RETEST {'BUY' if long else 'SELL'} — level {lvl:.6g} touched {len(touches)}x, broken with a {abs(k['c'] - k['o']) / rng:.0%} body",
                          k, zlo, zhi, sl, tp1, tp2, 30, {"level": lvl, "touches": len(touches), "rsi": rj, "tp2_rule": "next swing" if beyond else "2.5R"}, j >= WARMUP)
                if _ok(x):
                    out.append(x)
                break
    return out


# ------------------------------------------------------------------ 4. range-revert-v1
def _anchor(b: list[dict], j: int, step: int) -> int | None:
    """Start of the current trading week: the first bar after the newest gap of at least 24 hours at or before j."""
    for i in range(j, 0, -1):
        if b[i]["t"] - b[i - 1]["t"] >= 86400:
            return i
    return None


def range_revert(b: list[dict], step: int, ctx: dict) -> list[dict]:
    if len(b) < MIN_BARS:
        return []
    h4 = ctx.get("4h") or []
    a, r = atr(b), rsi(b)
    h4adx = adx(h4) if h4 else []
    out = []
    for j in range(2, len(b)):
        s = _anchor(b, j, step)
        if s is None or j - s < 10 or not a[j] or r[j - 1] is None:
            continue
        pv = vv = pv2 = 0.0
        for k in b[s:j + 1]:
            w = k.get("v") or 1.0
            tp = (k["h"] + k["l"] + k["c"]) / 3
            pv, vv, pv2 = pv + tp * w, vv + w, pv2 + tp * tp * w
        vw = pv / vv
        sd = max(pv2 / vv - vw * vw, 0.0) ** 0.5
        if sd <= 0:
            continue
        m = sum(1 for k in h4 if k["t"] + 14400 <= b[j]["t"] + step)        # 4h bars closed by the close of bar j
        ad = h4adx[m - 1] if m else None
        if ad is None or ad >= 22:
            continue
        p, k = b[j - 1], b[j]
        for long in (True, False):
            if long and not (p["l"] <= vw - 2 * sd and r[j - 1] < 30 and k["c"] > vw - 2 * sd):
                continue
            if not long and not (p["h"] >= vw + 2 * sd and r[j - 1] > 70 and k["c"] < vw + 2 * sd):
                continue
            entry = k["c"]
            sl = min(p["l"], k["l"]) - 0.75 * a[j] if long else max(p["h"], k["h"]) + 0.75 * a[j]
            tp1, tp2 = vw, (vw + sd if long else vw - sd)
            x = _plan("LONG" if long else "SHORT", f"RANGE REVERT {'BUY' if long else 'SELL'} — rejected the {'-' if long else '+'}2 SD band of the weekly anchored VWAP, 4h ADX {ad:.0f}",
                      k, entry, entry, sl, tp1, tp2, 24, {"vwap": vw, "sd": sd, "adx_4h": ad, "rsi": r[j - 1], "anchor": b[s]["t"]}, j >= WARMUP, mode="at_close")
            if _ok(x):
                out.append(x)
    return out


# ------------------------------------------------------------------ 5. smc-ob-v1 (Smart Money: order block after a BOS)
SMC_LOOK = 300        # bars before the break that decide a setup. Every setup is read from exactly these bars and no others, so the
                      # recorder's sliding window can never change it (the lesson of zigzag-v1); recordable only when they are all loaded
SMC_OB_BACK = 10      # smc-v1: the order block is the last opposite candle within this many bars before the leg's origin
SMC_SL_ATR = 0.5      # stop = the far edge of the order block -/+ this many ATR (the buffer zigzag-v2 uses)
SMC_MIN_RR1 = 1.0     # no plan when the broken level (TP1) is nearer to the middle of the block than the stop is
SMC_TP2_EXT = 1.272   # TP2 = this extension of the leg (origin -> its extreme at the break), as zigzag-v2
SMC_HORIZON = 60


def _smc_block(b: list[dict], e: dict) -> tuple[int, int | None]:
    """smc-v1's order block of one break: (origin of the leg, the block's bar or None). Bars up to the break only."""
    s, j = e["swing_i"], e["break_i"]
    if e["dir"] == "bull":
        origin = min(range(s, j + 1), key=lambda k: b[k]["l"])
        k = next((k for k in range(origin, max(origin - SMC_OB_BACK, -1), -1) if b[k]["c"] < b[k]["o"]), None)
    else:
        origin = max(range(s, j + 1), key=lambda k: b[k]["h"])
        k = next((k for k in range(origin, max(origin - SMC_OB_BACK, -1), -1) if b[k]["c"] > b[k]["o"]), None)
    return origin, k


def smc_order_block(b: list[dict], step: int, ctx: dict) -> list[dict]:
    """A LIMIT at the order block of a BREAK OF STRUCTURE that goes WITH the structure (smc-v1's external swings and breaks).

    Made on the bar whose CLOSE breaks the swing. For that bar j only the SMC_LOOK bars before it are read:
      * the break is the newest external break in them, and the break before it went the same way (a BOS, not a CHoCH —
        the system's #1 documented loss driver is the counter-trend entry);
      * its order block exists and was not already the block of an earlier break in those bars;
      * BUY: zone = the block's low..high; SL = its low - 0.5 ATR; TP1 = the broken swing level; TP2 = 127.2% of the leg
        from its origin. SELL is the mirror. No plan when TP1 is under 1R from the middle of the zone."""
    if len(b) < MIN_BARS:
        return []
    a = atr(b)
    out = []
    for cand in structure(b, pivots(b, L_EXTERNAL), "external")[0]:
        j = cand["break_i"]
        st = max(0, j - SMC_LOOK)
        w = b[st:j + 1]
        ev = structure(w, pivots(w, L_EXTERNAL), "external")[0]
        if len(ev) < 2 or ev[-1]["break_i"] != len(w) - 1 or ev[-1]["dir"] != cand["dir"] or ev[-2]["dir"] != ev[-1]["dir"]:
            continue                                        # not a break in these bars, or the break before it went the other way
        e = ev[-1]
        origin, k = _smc_block(w, e)
        if k is None or not a[j] or any(_smc_block(w, x)[1] == k and x["dir"] == e["dir"] for x in ev[:-1]):
            continue                                        # no block, or the block of an earlier break
        long = e["dir"] == "bull"
        lo, hi, lvl, aj = w[k]["l"], w[k]["h"], e["level"], a[j]
        if long:
            top = max(x["h"] for x in w[origin:])
            sl, tp1, tp2 = lo - SMC_SL_ATR * aj, lvl, w[origin]["l"] + SMC_TP2_EXT * (top - w[origin]["l"])
        else:
            bot = min(x["l"] for x in w[origin:])
            sl, tp1, tp2 = hi + SMC_SL_ATR * aj, lvl, w[origin]["h"] - SMC_TP2_EXT * (w[origin]["h"] - bot)
        mid = (lo + hi) / 2
        risk = abs(mid - sl)
        if risk <= 0 or abs(tp1 - mid) < SMC_MIN_RR1 * risk:
            continue
        x = _plan("LONG" if long else "SHORT", f"SMART MONEY {'BUY' if long else 'SELL'} LIMIT — order block of the BOS {'above' if long else 'below'} {lvl:.6g}",
                  b[j], lo, hi, sl, tp1, tp2, SMC_HORIZON,
                  {"break": "BOS", "level": lvl, "swing_time": w[e["swing_i"]]["t"], "block_time": w[k]["t"], "origin_time": w[origin]["t"],
                   "origin": w[origin]["l"] if long else w[origin]["h"], "atr": aj, "rr1_mid": round(abs(tp1 - mid) / risk, 2), "rr2_mid": round(abs(tp2 - mid) / risk, 2)},
                  j >= SMC_LOOK)
        if _ok(x):
            out.append(x)
    return out


# ------------------------------------------------------------------ 6. us-index-open-v1 (asked by Shyam, 16 Dec 2026)
# "Separate best indicator only USA100, 30 and 500 similar smc but special for this and send sms in telegram" — and, with a
# pasted idea list: 1h trend by structure, a breakout that CLOSES outside, a retest, two of three indices, 1R at least.
# ONE rule set, written down before any result was seen. Nothing here was tuned on data; whether it is worth anything is
# what the journal will say (Evidence Law). The Smart Money studies are not touched and are not read here.
NY = ZoneInfo("America/New_York")
IDX_SYMBOLS = ("US100", "US30", "US500")
IDX_RANGE_S = 1800          # the opening range: 09:30-10:00 New York (two closed 15m bars)
IDX_CALL_S = 9000           # a call is made on a bar that closes by 12:30 New York
IDX_SESSION_S = 23400       # the plan expires at the cash close, 16:00 New York
IDX_BREAK_ATR = 0.1         # the breakout bar closes at least this many ATR(14) outside the range
IDX_BODY = 0.5              # … with a body of at least half its own high-low
IDX_RETEST_ATR = 0.25       # the retest bar comes back to within this many ATR of the broken edge
IDX_CHASE_ATR = 1.0         # … and does not close further than this from it (no chasing)
IDX_SL_ATR = 0.1            # stop = the far side of the range, this many ATR beyond
IDX_H1_BARS = 120           # the 1h trend is read from exactly these many closed 1h bars (window-independent)
IDX_H1_PIVOT = 3
IDX_H1_MEAN = 50
IDX_TP2_R = (1.5, 2.0, 3.0)  # TP2 = the previous day's high / low when it lies 1.5R-3R away, else 2R


def _ny_open(day) -> int:
    return int(datetime(day.year, day.month, day.day, 9, 30, tzinfo=NY).timestamp())


def _idx_trend(h: list[dict]) -> str | None:
    """UP = the last two confirmed 1h swing highs AND lows both rise and the last close is above the mean of the last 50 closes;
    DOWN = the mirror; anything else (structure and mean disagree, or too few swings) is None — no call."""
    pv = pivots(h, IDX_H1_PIVOT)
    hi, lo = [p["price"] for p in pv if p["kind"] == "H"], [p["price"] for p in pv if p["kind"] == "L"]
    if len(hi) < 2 or len(lo) < 2:
        return None
    mean, c = sum(k["c"] for k in h[-IDX_H1_MEAN:]) / IDX_H1_MEAN, h[-1]["c"]
    if hi[-1] > hi[-2] and lo[-1] > lo[-2] and c > mean:
        return "UP"
    if hi[-1] < hi[-2] and lo[-1] < lo[-2] and c < mean:
        return "DOWN"
    return None


def _idx_peer(pb: list[dict], t0: int, t: int, s: int) -> str:
    """Another index at the SAME bar: AGREE (closed beyond its own opening range on the same side), AGAINST (beyond the other
    side), INSIDE, or UNKNOWN when its opening range or that bar is not stored — UNKNOWN is never agreement."""
    by = {k["t"]: k for k in pb}
    if t0 not in by or t0 + 900 not in by or t not in by:
        return "UNKNOWN"
    hi, lo, c = max(by[t0]["h"], by[t0 + 900]["h"]), min(by[t0]["l"], by[t0 + 900]["l"]), by[t]["c"]
    return "AGREE" if (c > hi if s > 0 else c < lo) else "AGAINST" if (c < lo if s > 0 else c > hi) else "INSIDE"


def us_index_open(b: list[dict], step: int, ctx: dict, why: dict | None = None) -> list[dict]:
    """`why`, when given, is filled with one sentence per New York session (ISO date -> what happened and what was missing).
    It is a reading of the same pass and changes no call."""
    h1, daily, peers = ctx.get("1h") or [], ctx.get("1d") or [], ctx.get("peers") or {}
    if step != 900 or len(b) < MIN_BARS or len(peers) < 2:
        return []
    a = atr(b)
    at = {k["t"]: i for i, k in enumerate(b)}
    hm = lambda t: datetime.fromtimestamp(t + 900, timezone.utc).strftime("%H:%M UTC")      # noqa: E731 — a bar is named by its close
    out = []
    for day in sorted({datetime.fromtimestamp(k["t"], NY).date() for k in b}):
        t0 = _ny_open(day)
        i0 = at.get(t0)
        if day.weekday() > 4:
            continue

        def say(text: str, day=day) -> None:
            if why is not None:
                why[day.isoformat()] = text
        if i0 is None or at.get(t0 + 900) != i0 + 1:
            if b[0]["t"] <= t0 <= b[-1]["t"] - 900:
                say("the two opening bars (09:30 and 09:45 New York) are not both stored — nothing is guessed")
            continue                                        # the two opening bars are not both stored: nothing is guessed
        hi, lo = max(b[i0]["h"], b[i0 + 1]["h"]), min(b[i0]["l"], b[i0 + 1]["l"])
        h = _closed_before(h1, t0 + IDX_RANGE_S, 3600)[-IDX_H1_BARS:]
        d = _closed_before(daily, t0, 86400)
        if len(h) < IDX_H1_BARS or not d or hi <= lo:
            say(f"not readable: {len(h)} closed 1h bars before 10:00 New York (needs {IDX_H1_BARS}) and {len(d)} closed daily bars (needs 1)")
            continue
        trend, pdh, pdl = _idx_trend(h), d[-1]["h"], d[-1]["l"]
        first = brk = None                                  # the side of the first close outside the range · the breakout bar
        s = 0
        reason = "no 15m bar closed outside the 09:30-10:00 range"
        for i in range(i0 + 2, len(b)):
            k = b[i]
            if k["t"] != b[i - 1]["t"] + 900 or k["t"] + 900 > t0 + IDX_RANGE_S + IDX_CALL_S or not a[i]:
                reason += " — a 15m bar is missing after that" if k["t"] != b[i - 1]["t"] + 900 else " by 12:30 New York"
                break                                       # a missing bar, or past 12:30 New York
            side = 1 if k["c"] > hi else -1 if k["c"] < lo else 0
            if brk is None:
                if side == 0:
                    continue
                if first is None:
                    first = side
                    reason = f"closed {'above' if side > 0 else 'below'} the range at {hm(k['t'])}, but no bar closed out strongly ({IDX_BREAK_ATR:g} ATR beyond it, body half the bar)"
                if side != first:
                    reason = "closed outside BOTH sides of the range: no direction"
                    break                                   # closed outside both sides: no direction today
                edge = hi if side > 0 else lo
                body = abs(k["c"] - k["o"]) / (k["h"] - k["l"]) if k["h"] > k["l"] else 0.0
                if (k["c"] - edge) * side >= IDX_BREAK_ATR * a[i] and body >= IDX_BODY and (k["c"] - k["o"]) * side > 0:
                    if trend != ("UP" if side > 0 else "DOWN"):
                        reason = f"broke {'up' if side > 0 else 'down'} at {hm(k['t'])}, but the 1h trend was {trend or 'not clear (swings and the 50-bar mean disagree)'}"
                        break                               # against (or without) the 1h trend
                    brk, s = i, side
                    brk_detail = {"breakout_bar": k["t"], "break_atr": round((k["c"] - edge) * side / a[i], 3), "break_body": round(body, 3)}
                    reason = f"broke {'up' if s > 0 else 'down'} at {hm(k['t'])} with the 1h trend; no bar came back to the range edge and held"
                continue
            edge, far = (hi, lo) if s > 0 else (lo, hi)
            if side != s:
                reason = f"broke {'up' if s > 0 else 'down'} at {hm(b[brk]['t'])}, then closed back inside the range at {hm(k['t'])}: the breakout failed"
                break                                       # closed back inside (or through) the range: the breakout failed
            came_back = ((k["l"] if s > 0 else k["h"]) - edge) * s <= IDX_RETEST_ATR * a[i]
            if not came_back or (k["c"] - k["o"]) * s <= 0 or (k["c"] - edge) * s > IDX_CHASE_ATR * a[i]:
                continue
            seen = {p: _idx_peer(pb, t0, k["t"], s) for p, pb in peers.items()}
            told = ", ".join(f"{p} {v}" for p, v in seen.items())
            held = f"broke {'up' if s > 0 else 'down'} and the retest held at {hm(k['t'])}"
            if "AGAINST" in seen.values():
                reason = f"{held}, but another index had closed beyond the other side of its own range ({told})"
                break                                       # another index broke the other way: no call on this one
            if "UNKNOWN" in seen.values():
                reason = f"{held}, but another index's bar was not stored ({told}) — unknown is not agreement"
                continue                                    # that index's bar is not stored (yet): unknown is not agreement
            agree = 1 + sum(1 for v in seen.values() if v == "AGREE")
            if agree < 2:
                reason = f"{held}, but no other index had closed beyond its own range ({told})"
                continue
            c = k["c"]
            sl = far - s * IDX_SL_ATR * a[i]
            risk = (c - sl) * s
            pd_level = pdh if s > 0 else pdl
            ahead = (pd_level - c) * s
            if 0 < ahead < risk:
                reason = f"{held} with {agree} of 3 agreeing, but yesterday's {'high' if s > 0 else 'low'} lay before 1R: not enough room"
                continue                                    # yesterday's high / low lies before 1R: not enough room
            tp1 = c + s * risk
            tp2 = pd_level if IDX_TP2_R[0] * risk <= ahead <= IDX_TP2_R[2] * risk else c + s * IDX_TP2_R[1] * risk
            word = "BUY" if s > 0 else "SELL"
            x = _plan("LONG" if s > 0 else "SHORT", f"US INDEX OPEN {word} — closed {'above' if s > 0 else 'below'} the 09:30-10:00 New York range, retest held, {agree} of 3 indices agree",
                      k, c, c, sl, tp1, tp2, max(4, int((t0 + IDX_SESSION_S - (k["t"] + 900)) // 900)),
                      {"range_high": hi, "range_low": lo, **brk_detail, "retest_bars_after_break": i - brk, "agree": agree, "peers": seen, "trend_1h": trend,
                       "prev_day_high": pdh, "prev_day_low": pdl, "risk": risk, "range_atr": round((hi - lo) / a[i], 3), "tp2_is": "previous day" if tp2 == pd_level else "2R"},
                      True, mode="at_close")
            reason = f"CALL {word} at {hm(k['t'])}, {agree} of 3 indices agree" if _ok(x) else f"{held}, but the levels were not in order"
            if _ok(x):
                out.append(x)
            break                                           # at most one call per index per day
        else:
            if b[-1]["t"] + 900 < t0 + IDX_RANGE_S + IDX_CALL_S:
                reason = "so far: " + reason                 # the loaded bars end before 12:30 New York: the session is still open
        say(reason)
    return out

# ------------------------------------------------------------------ 5b. smc-ob-v2 (the same order block; a touch alone is never an entry)
# Asked by Shyam, 17 Dec 2026, after a review: "touching an order block is NOT a SELL signal. We need rejection and confirmation."
# smc-ob-v1 is NOT edited: it stays in the journal for comparison. v2 reads the SAME blocks (the same code path up to the block) and then
# waits. The two candle shapes are the v18 indicator's own "Reject + Confirm", so this study invents no new candle definition:
SMC2_WICK = 0.35          # rejection candle: closes away from the block and its wick on the block's side is at least this part of its range
SMC2_CONFIRM_BARS = 2     # confirmation: within this many bars after the rejection candle, a bar CLOSES beyond that candle's far end
SMC2_RR1 = 1.6            # TP1 = this many times the risk ("minimum R:R of 1:1.6")
SMC2_RR2 = 2.5            # TP2 when the leg's 127.2% extension does not lie beyond TP1 (break-retest-v1's number)


def smc_order_block_v2(b: list[dict], step: int, ctx: dict, why: dict | None = None) -> list[dict]:
    """An entry AT THE CLOSE of the confirmation candle, at the order block of a BOS that goes with the structure.

    The block is smc-ob-v1's (same swings, same break, same block; v1's own 1R filter is not applied — v2 has its own target).
    From the bar after the break, for at most SMC_HORIZON bars:
      1. price trades into the block (SELL: a high at or above the block's low; BUY: a low at or below its high);
      2. a REJECTION candle forms in the block: SELL — it closes below its open and its upper wick is at least SMC2_WICK of its
         range; BUY is the mirror;
      3. within SMC2_CONFIRM_BARS bars a bar CLOSES beyond the rejection candle's far end (SELL: below its low) — the confirmation;
      4. only then is there an entry, at that close. A bar that closes beyond the block's far edge first ends the setup.
    SL = the invalidation level (the block's far edge, or the extreme price since the touch when that is farther) -/+ SMC_SL_ATR ATR.
    TP1 = SMC2_RR1 x the risk. TP2 = v1's 127.2% extension when it lies beyond TP1, else SMC2_RR2 x the risk.
    `why`, when given, receives one sentence per block — entered, or why not (never touched, touched without a rejection candle,
    a rejection that was not confirmed, the block broken): every setup is accounted for, not only the entries."""
    if len(b) < MIN_BARS:
        return []
    a = atr(b)
    out = []
    day = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")       # noqa: E731
    for cand in structure(b, pivots(b, L_EXTERNAL), "external")[0]:
        j = cand["break_i"]
        d0 = day(b[j]["t"])[:10]                            # a block can be touched days after its break: a time on another day carries its date
        hm = lambda t, d0=d0: day(t)[11:] if day(t)[:10] == d0 else day(t)[5:]               # noqa: E731
        st = max(0, j - SMC_LOOK)
        w = b[st:j + 1]
        ev = structure(w, pivots(w, L_EXTERNAL), "external")[0]
        if len(ev) < 2 or ev[-1]["break_i"] != len(w) - 1 or ev[-1]["dir"] != cand["dir"] or ev[-2]["dir"] != ev[-1]["dir"]:
            continue                                        # not a break in these bars, or the break before it went the other way
        e = ev[-1]
        origin, k = _smc_block(w, e)
        if k is None or not a[j] or any(_smc_block(w, x)[1] == k and x["dir"] == e["dir"] for x in ev[:-1]):
            continue                                        # no block, or the block of an earlier break
        long = e["dir"] == "bull"
        s = 1 if long else -1
        lo, hi, lvl = w[k]["l"], w[k]["h"], e["level"]
        word = "BUY" if long else "SELL"
        last = min(j + SMC_HORIZON, len(b) - 1)
        touched = rej = None
        seen_rej = target_first = False
        result = None
        for i in range(j + 1, last + 1):
            x = b[i]
            if (x["c"] < lo) if long else (x["c"] > hi):
                result = f"no entry — a bar closed beyond the block at {hm(x['t'])}" + (" (it had been touched)" if touched is not None else "")
                break
            in_block = (x["l"] <= hi) if long else (x["h"] >= lo)
            if touched is None:
                if not in_block:
                    continue
                touched = i
            if (x["h"] >= lvl) if long else (x["l"] <= lvl):
                target_first = True                         # price reached the broken level (v1's TP1) with no confirmed entry yet
            if rej is not None and i - rej <= SMC2_CONFIRM_BARS and ((x["c"] > b[rej]["h"]) if long else (x["c"] < b[rej]["l"])):
                ai = a[i]
                ext = min(q["l"] for q in b[touched:i + 1]) if long else max(q["h"] for q in b[touched:i + 1])
                inv = min(lo, ext) if long else max(hi, ext)
                c = x["c"]
                if not ai:
                    result = f"confirmed at {hm(x['t'])}, but the ATR of that bar could not be read — no entry"
                    break
                sl = inv - s * SMC_SL_ATR * ai
                risk = (c - sl) * s
                if long:
                    top = max(q["h"] for q in w[origin:])
                    ext2 = w[origin]["l"] + SMC_TP2_EXT * (top - w[origin]["l"])
                else:
                    bot = min(q["l"] for q in w[origin:])
                    ext2 = w[origin]["h"] - SMC_TP2_EXT * (w[origin]["h"] - bot)
                tp1 = c + s * SMC2_RR1 * risk
                far = (ext2 - tp1) * s > 0
                tp2 = ext2 if far else c + s * SMC2_RR2 * risk
                p = _plan("LONG" if long else "SHORT", f"SMART MONEY v2 {word} — order block of the BOS {'above' if long else 'below'} {lvl:.6g}: rejection candle, then confirmation",
                          x, c, c, sl, tp1, tp2, SMC_HORIZON,
                          {"break": "BOS", "level": lvl, "block_low": lo, "block_high": hi, "block_time": w[k]["t"], "zone_made": b[j]["t"], "touch_time": b[touched]["t"],
                           "rejection_time": b[rej]["t"], "rejection_low": b[rej]["l"], "rejection_high": b[rej]["h"], "invalidation": inv, "atr": ai, "risk": risk,
                           "tp2_is": "127.2% of the leg" if far else f"{SMC2_RR2:g}R", "room_to_level_r": round((lvl - c) * s / risk, 2) if risk > 0 else None,
                           "after": "rejection + confirmation"},
                          j >= SMC_LOOK, mode="at_close")
                if risk > 0 and _ok(p):
                    out.append(p)
                    result = f"ENTRY {word} at the close of {hm(x['t'])}: touched {hm(b[touched]['t'])}, rejection candle {hm(b[rej]['t'])}, confirmed"
                else:
                    result = f"confirmed at {hm(x['t'])}, but the levels were not in order — no entry"
                break
            rng = x["h"] - x["l"]
            if in_block and rng > 0 and ((x["c"] > x["o"] and min(x["o"], x["c"]) - x["l"] >= SMC2_WICK * rng) if long
                                         else (x["c"] < x["o"] and x["h"] - max(x["o"], x["c"]) >= SMC2_WICK * rng)):
                rej, seen_rej = i, True
        if result is None:
            if touched is None:
                result = "price has not come back to the block"
            elif not seen_rej:
                result = f"touched at {hm(b[touched]['t'])}, no rejection candle — a touch alone is never an entry"
            elif last - rej < SMC2_CONFIRM_BARS and last == len(b) - 1:
                result = f"rejection candle at {hm(b[rej]['t'])}, waiting for the confirmation"
            else:
                result = f"rejection candle at {hm(b[rej]['t'])}, not confirmed within {SMC2_CONFIRM_BARS} bars"
            if target_first:
                result += "; price reached the broken level without a confirmed entry (missed)"
            result = ("so far: " if last < j + SMC_HORIZON else f"no entry in {SMC_HORIZON} bars — ") + result
        if why is not None:
            why[day(b[j]["t"])] = f"{word} block {lo:.6g}–{hi:.6g}: {result}"
    out.sort(key=lambda p: p["made_bar"])                   # blocks are read in the order of their breaks; a later block can confirm first
    return out


# ------------------------------------------------------------------ registry, chart payload, journal modules
STUDIES = {
    "trend-pullback": {"version": "trend-pullback-v1", "fn": trend_pullback, "tfs": ("1h", "4h"), "ctx": ("1d",), "title": "Trend pullback 61.8%",
                       "rule": "zigzag-v2 with-structure leg (HH from HL / LL from LH) + daily EMA50 above (below) EMA200 + a level the leg broke within 0.5 ATR of the 61.8% "
                               "retracement; BUY LIMIT just above 61.8% (+0.1 ATR buffer); SL = the leg's start -/+ 0.5 ATR; TP1 = the leg's end; TP2 = 127.2%",
                       "deviations": "the 'impulse with strong body close' is the zigzag-v2 leg (2 ATR reversals); 'demand zone' is not modelled — only a broken swing level; spread buffer = 0.1 ATR (no spread data); score-v1 does not cancel on TP1 first"},
    "asia-sweep": {"version": "asia-sweep-v1", "fn": asia_sweep, "tfs": ("15m", "1h"), "ctx": ("1d",), "title": "Asian range sweep",
                   "rule": "Asian range = 00:00-06:00 UTC; skipped if wider than 1.2 x daily ATR(14); a 07:00-10:00 UTC bar wicks beyond it by 0.2 ATR and closes back "
                           "inside; LIMIT at the sweep candle's 50%; SL 0.3 ATR beyond its wick; TP1 = the opposite side of the range; TP2 = previous day high / low (else 2R)",
                   "deviations": "runs on the chart's own 15m / 1h bars; the 3-bar order expiry is not scored (score-v1 keeps the zone open for the horizon); one setup per day"},
    "break-retest": {"version": "break-retest-v1", "fn": break_retest, "tfs": ("1h", "4h"), "ctx": (), "title": "Break and retest",
                     "rule": "a swing level (pivot strength 5) touched at least twice (within 0.25 ATR); a bar closes through it with a body over 60% of its range and "
                             "RSI(14) 55-72 (28-45 for shorts); LIMIT at the level (+0.1 ATR); SL 1 ATR beyond the level; TP1 1.5R; TP2 the next swing beyond (else 2.5R)",
                     "deviations": "levels and breakout on the chart's own timeframe (the text: 4h structure, 1h entry); the 6-bar order validity is not scored"},
    "range-revert": {"version": "range-revert-v1", "fn": range_revert, "tfs": ("1h",), "ctx": ("4h",), "title": "Range mean reversion",
                     "rule": "4h ADX(14) under 22; a bar pierces the -2 SD (+2 SD) band of the weekly anchored VWAP with RSI(14) under 30 (over 70); the next bar closes back "
                             "inside; entry at that close; SL 0.75 ATR beyond the wick; TP1 = the VWAP; TP2 = the opposite 1 SD band",
                     "deviations": "the week starts at the first bar after a 24-hour gap; the 4h support / resistance overlap is not checked; tick volume weights the VWAP when stored, else equal weights"},
    # Asked by Shyam, 6-7 Dec 2026: "One Smart Money switch also send telegram message" · "15m and 1h: display sl, tp, entry and message 1H only".
    # The Smart Money studies (smc-v1) only draw; this is the ONE plan made from them, the terminal's own rule, on trial in the journal.
    "smc-ob": {"version": "smc-ob-v1", "fn": smc_order_block, "tfs": ("15m", "1h"), "ctx": (), "title": "Smart Money order block (BOS pullback)",
               "rule": f"smc-v1 external swings (strength {L_EXTERNAL}): a bar CLOSES beyond the newest unbroken swing and the break before it went the same way (a BOS, with the structure; "
                       f"a CHoCH makes no plan); LIMIT zone = the order block (the last opposite candle within {SMC_OB_BACK} bars before the leg's origin), low to high; "
                       f"SL = the block's far edge -/+ {SMC_SL_ATR} ATR; TP1 = the broken swing level; TP2 = {SMC_TP2_EXT:.1%} of the leg from its origin; "
                       f"no plan when TP1 is under {SMC_MIN_RR1:g}R from the middle of the zone; horizon {SMC_HORIZON} bars; read from the {SMC_LOOK} bars before the break only",
               "deviations": "the terminal's own rule, not a published one and not the v18 indicator's BOS; FVG, liquidity and inducement are drawn by the Smart Money studies but are NOT conditions here; "
                             "the block is not required to be untouched between its candle and the break; score-v1 keeps the zone open for the whole horizon"},
    # Asked by Shyam, 16 Dec 2026: a separate study for the three US indices only, with a Telegram message. Not Smart Money and not a part of it.
    "us-index-open": {"version": "us-index-open-v1", "fn": us_index_open, "tfs": ("15m",), "ctx": ("1h", "1d"), "title": "US index open (range break, retest)",
                      "symbols": IDX_SYMBOLS, "peers": "15m", "explains": True,
                      "rule": "US100, US30 and US500 only, closed 15m bars. Opening range = 09:30-10:00 New York (US summer / winter time followed). 1h trend, read at 10:00 from "
                              f"{IDX_H1_BARS} closed 1h bars: the last two swing highs AND lows both rise and the close is above the mean of {IDX_H1_MEAN} closes (BUY side; mirror for SELL) — "
                              f"otherwise no call. Breakout = a bar CLOSES outside the range by {IDX_BREAK_ATR:g} ATR(14) with a body of {IDX_BODY:.0%} of the bar, on the side of the "
                              f"first close outside. Retest = a later bar comes back to within {IDX_RETEST_ATR:g} ATR of the broken edge, closes beyond it in the breakout's direction and "
                              f"not more than {IDX_CHASE_ATR:g} ATR away; a close back inside the range ends the day. At that bar at least one other index has closed beyond ITS OWN range "
                              "on the same side and none on the other side. Entry at that close; SL = the far side of the range "
                              f"-/+ {IDX_SL_ATR:g} ATR; TP1 = 1R; TP2 = the previous day's high / low when it lies {IDX_TP2_R[0]:g}R-{IDX_TP2_R[2]:g}R away, else {IDX_TP2_R[1]:g}R; no call when that "
                              "level lies before 1R. Made by 12:30 New York, expires at 16:00 New York, at most one call per index per day",
                      "deviations": "the terminal's own rule set from Shyam's request and a pasted idea list, fixed before any result was seen and NOT PROVEN; the mean of 50 closes stands for "
                                    "the list's EMA50 (a simple mean does not depend on where the loaded bars start); NEWS IS NOT A CONDITION (the stored bars carry no calendar history, so a "
                                    "news rule could not be tested on them) — the Telegram message names the day's high-impact US events instead; there is NO score out of 100 (this system's "
                                    "hand-weighted scores have measured anti-predictive) — the parts are recorded with each call so the journal can show which matter; the three indices move "
                                    "together, so their agreement is NOT independent evidence and three calls are one risk, not three; position size is not the terminal's to set"},
    # Asked by Shyam, 17 Dec 2026: "A touch alone must never trigger a SELL signal in v2." A NEW versioned study beside smc-ob-v1 (which is not edited).
    "smc-ob-confirm": {"version": "smc-ob-v2", "fn": smc_order_block_v2, "tfs": ("15m", "1h"), "ctx": (), "title": "Smart Money order block v2 (rejection + confirmation)",
                       "explains": True, "days_label": "each order block of a BOS in the loaded bars, and what happened at it (a touch alone is never an entry)",
                       "none_word": "no confirmed entry in the loaded bars",
                       "rule": f"the order block is smc-ob-v1's (same swings, same BOS, same block). From the bar after the break, for at most {SMC_HORIZON} bars: (1) price trades into the block; "
                               f"(2) a rejection candle forms in it — for a SELL it closes below its open with an upper wick of at least {SMC2_WICK:.0%} of its range (BUY is the mirror); "
                               f"(3) within {SMC2_CONFIRM_BARS} bars a bar CLOSES beyond the rejection candle's far end (SELL: below its low); (4) only then an entry, at that close. A bar that closes "
                               f"beyond the block's far edge first ends the setup. SL = the invalidation level (the block's far edge, or the extreme since the touch when that is farther) "
                               f"-/+ {SMC_SL_ATR} ATR; TP1 = {SMC2_RR1:g} x the risk; TP2 = {SMC_TP2_EXT:.1%} of the leg when that lies beyond TP1, else {SMC2_RR2:g} x the risk; horizon {SMC_HORIZON} bars from the entry",
                       "deviations": "the terminal's own rule, fixed before any result was seen and NOT PROVEN; the rejection and confirmation candles are the v18 indicator's own 'Reject + Confirm' shapes "
                                     f"(wick {SMC2_WICK:.0%}, {SMC2_CONFIRM_BARS} bars); smc-ob-v1's own 1R filter is not applied; an entry after a confirmation is at a WORSE price than v1's limit, so the same "
                                     "block costs more risk — only the journal can say whether that buys a better result; TP1 is a calculated level and may lie beyond the broken swing "
                                     "(recorded as room_to_level_r); blocks that gave no entry are listed with their reason from the stored bars, and only an entry is written to the Forecast Journal; "
                                     "spread and commission are not in the result (the terminal stores no past spread); position size is not the terminal's to set"},
}
for _sid, _s in STUDIES.items():
    _s["module"] = _sid
INDICATOR_NOTE = "ATR, RSI and ADX are simple-mean forms (window-independent); Wilder smoothing would depend on where the loaded bars start"


def _status(names: list[str]) -> str:
    s = set(names)
    if "INVALIDATED" in s:
        return "INVALIDATED before entry"
    if "ENTRY" not in s:
        return "NEVER ENTERED · EXPIRED" if "EXPIRED" in s else "WAITING FOR THE ENTRY"
    if "TP2" in s:
        return "TP2 HIT"
    if "SL" in s:
        return "TP1 HIT, THEN SL" if "TP1" in s else "SL HIT"
    if "EXPIRED" in s:
        return "TP1 HIT, THEN EXPIRED" if "TP1" in s else "EXPIRED after entry"
    return "TP1 HIT · open for TP2" if "TP1" in s else "ENTERED · open"


def _forecast(x: dict) -> dict:
    return {"direction": x["side"], "pattern": x["name"], "status": "confirmed", "entry_mode": x["entry_mode"], "entry_low": x["zone_low"], "entry_high": x["zone_high"],
            "sl": x["sl"], "invalidation": x["sl"], "tp1": x["tp1"], "tp2": x["tp2"], "horizon_bars": x["horizon_bars"], "made_bar": x["made_bar"],
            "made_price": x["made_price"], "detail": x["detail"]}


def _why_none(sid: str, b: list[dict], step: int) -> str:
    """NONE says why when the reason is the series, not the market: a rule that cannot fire on these bars at all must not
    read like 'nothing happened'. The rules themselves are untouched — this only words what they already do."""
    if sid == "us-index-open":
        return "no call in the loaded bars: the rule needs a closing breakout of the 09:30-10:00 New York range with the 1h trend, a held retest and a second index agreeing — most days have none"
    if sid == "asia-sweep" and step > 3600:
        return "no setup: this study reads the Asian session and the London sweep from bars of one hour or shorter — it cannot fire on this timeframe"
    if sid == "range-revert" and not any(b[i]["t"] - b[i - 1]["t"] >= 86400 for i in range(1, len(b))):
        return ("no setup: the rule anchors its VWAP at the start of the week, which it finds from a gap of 24 hours or more — the loaded bars have none "
                "(a market that trades every day never has one), so it cannot fire on this series")
    return "no setup in the loaded bars"


def analyse(sid: str, symbol: str, tf: str, b: list[dict], ctx: dict, keep: int = 20) -> dict:
    s = STUDIES[sid]
    step = TF_SEC.get(tf, 900)
    base = {"id": sid, "title": s["title"], "method_version": s["version"], "module": s["module"], "rule": s["rule"], "deviations": s["deviations"],
            "indicators": INDICATOR_NOTE, "recorded_on": list(s["tfs"]), "recorded_here": tf in s["tfs"], "level_label": LEVEL_LABEL}
    only = s.get("symbols")
    if only and str(symbol).upper() not in only:
        return {**base, "recorded_here": False, "state": "NOT_AVAILABLE", "note": f"this study is for {', '.join(only)} only", "plans": []}
    if only and tf not in s["tfs"]:
        return {**base, "state": "NOT_AVAILABLE", "note": f"this study reads {', '.join(s['tfs'])} bars only", "plans": []}
    if len(b) < MIN_BARS:
        return {**base, "state": "NOT_AVAILABLE", "note": f"{len(b)} closed {tf} bars; at least {MIN_BARS} needed", "plans": []}
    if s.get("peers") and len([p for p in (ctx.get("peers") or {}).values() if p]) < len(only) - 1:
        return {**base, "state": "NOT_AVAILABLE", "note": f"needs the stored {s['peers']} bars of the other indices ({', '.join(x for x in only if x != str(symbol).upper())})", "plans": []}
    missing = [c for c in s["ctx"] if not ctx.get(c)]
    if missing:
        return {**base, "state": "NOT_AVAILABLE", "note": f"needs the stored {', '.join(missing)} bars of {symbol}", "plans": []}
    rows = []
    why: dict | None = {} if s.get("explains") else None       # a study that can say, session by session, what was missing
    found = s["fn"](b, step, ctx, why) if why is not None else s["fn"](b, step, ctx)
    if why is not None:
        base["days"] = [{"day": d, "result": r} for d, r in sorted(why.items())[-5:]]
        if s.get("days_label"):
            base["days_label"] = s["days_label"]
    for x in found[-keep:]:
        names: list[str] = []
        if tf in TF_SECONDS:
            try:
                names = [e["event"] for e in score(validate({**_forecast(x), "symbol": symbol or "X", "timeframe": tf, "module": s["module"], "method_version": s["version"]}), b)]
            except ForecastRefused:
                continue
        rows.append({k: v for k, v in x.items() if k != "detail"} | {"status": _status(names), "done": any(n in ("TP2", "SL", "EXPIRED", "INVALIDATED") for n in names),
                                                                    "expires_time": x["made_bar"] + x["horizon_bars"] * step})
    none = _why_none(sid, b, step)
    if why:                                                  # the last sessions in words: what happened and what was missing
        none = s.get("none_word", "no call in the loaded bars") + " — " + " · ".join(f"{d[5:]}: {r}" for d, r in sorted(why.items())[-3:])
    return {**base, "state": "OK" if rows else "NONE", "note": "" if rows else none, "plans": rows}


class StrategyModule:
    """Journal module for one of the strategies; `get(symbol, tf)` supplies the other timeframe it needs."""
    def __init__(self, sid: str):
        s = STUDIES[sid]
        self.sid, self.name, self.method_version, self.timeframes = sid, s["module"], s["version"], s["tfs"]

    def forecasts(self, symbol: str, timeframe: str, bars: list[dict], get=None) -> list[dict]:
        s = STUDIES[self.sid]
        only = s.get("symbols")
        if len(bars) < MIN_BARS or (only and str(symbol).upper() not in only):
            return []
        ctx = {}
        if s.get("peers"):
            ctx["peers"] = {}
            for p in only:
                if p != str(symbol).upper():
                    try:
                        ctx["peers"][p] = get(p, s["peers"]) if get else []
                    except Exception:  # noqa: BLE001 — another index is not stored: no call, never a guess
                        ctx["peers"][p] = []
                    if not ctx["peers"][p]:
                        return []
        for c in s["ctx"]:
            try:
                ctx[c] = get(symbol, c) if get else []
            except Exception:  # noqa: BLE001 — the other timeframe is not stored: no forecast, never a guess
                ctx[c] = []
            if not ctx[c]:
                return []
        return [_forecast(x) for x in s["fn"](bars, TF_SEC.get(timeframe, 900), ctx) if x["recordable"]]


def modules() -> list[StrategyModule]:
    return [StrategyModule(sid) for sid in STUDIES]
