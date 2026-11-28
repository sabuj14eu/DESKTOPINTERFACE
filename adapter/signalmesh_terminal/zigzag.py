"""ZIGZAG (zigzag-v1) — confirmed swing line with HH / HL / LH / LL, and a PULLBACK plan with entry zone, SL and TP.

Asked for by Shyam (2026-11-28, backlog I-1): "Make ZigZag show HH, HL, LH, LL, every entry sl tp, also display best long
entry because market do not respect now long entry". The reference was TradingView's built-in ZigZag (deviation + depth);
the idea is kept, no code is ported. Two changes, both for the terminal's laws:
  * the reversal size is in ATR, not a fixed %, so one setting works on FX, metals, indices and crypto alike. The ATR is a
    plain 14-bar mean of true range: it depends only on the 15 bars before, never on where the loaded window starts;
  * NO REPAINT: a pivot exists only from the bar that CONFIRMED it (price reversed by the threshold); that bar and the lag
    are part of every pivot. The live last leg is returned separately as "unconfirmed — can move" and drawn dashed.

THE "BEST ENTRY" — a pullback plan, not a chase (terminal's own rule, on trial in the Forecast Journal).
Entering at the close of a reversal is entering after the move; Shyam reports long entries are not respected. The
system's own validated evidence is a PULLBACK trigger (CLAUDE.md: n=640, out-of-sample PF 1.30-1.45) and its #1 loss driver
is counter-trend entries. So a plan is made only WITH the zigzag structure, and waits for a pullback:
  * BUY LIMIT when a HH is confirmed and the low that started its leg was a HL (up structure): entry ZONE = 50%-61.8% of
    that leg below the HH; SL = that HL - 0.5 ATR; TP1 = the HH (retest); TP2 = 1.272 x the leg from the HL. Expires after
    HORIZON bars; a close below the SL before the zone is touched = INVALIDATED (never entered).
  * SELL LIMIT is the mirror after a confirmed LL whose leg started at a LH.
  * Not made when the confirming bar already closed beyond the zone's far edge (the best price has passed).
Every level is a HYPOTHETICAL ANALYSIS LEVEL. Display-only, no order, an input to nothing.
"""
from __future__ import annotations

from .journal import TF_SECONDS, ForecastRefused, score, validate
from .studies import JOURNAL_TFS, LEVEL_LABEL, MIN_BARS, TF_SEC

VERSION = "zigzag-v1"
MODULE = "zigzag-pullback"
ZZ_ATR = 2.0          # a reversal of this many ATR from the leg's extreme confirms the extreme as a pivot
DEPTH = 5             # at least this many bars between two pivots
ATR_N = 14
ZONE = (0.5, 0.618)   # pullback entry zone, fractions of the leg back from its end
SL_ATR = 0.5
TP2_EXT = 1.272
HORIZON = 60
WARMUP = 150          # plans made in the first bars of the loaded series are not recorded: the line has not settled there
MIN_PIVOTS_BEFORE = 4

METHODOLOGY = {
    "what_it_is": "terminal's own study, display-only: a zigzag through CONFIRMED swing pivots with HH / HL / LH / LL, and a pullback plan "
                  "(entry zone, SL, TP) with the structure. Not a SignalMesh signal, no order",
    "pivots": f"a leg's extreme becomes a pivot on the first closed bar that has reversed {ZZ_ATR:g} x ATR({ATR_N}) from it, at least {DEPTH} bars after "
              f"the previous pivot. ATR = plain {ATR_N}-bar mean of true range. The pivot is known from that confirming bar; the lag is printed. "
              "HH / LH against the previous confirmed high, HL / LL against the previous confirmed low",
    "live_leg": "from the newest confirmed pivot to the extreme since: UNCONFIRMED — can move; drawn dashed; never labelled",
    "plan": f"BUY LIMIT after a confirmed HH whose leg started at a HL: entry zone {ZONE[0]:.0%}-{ZONE[1]:.1%} of the leg back from the HH, "
            f"SL = HL - {SL_ATR} ATR, TP1 = the HH, TP2 = {TP2_EXT} x the leg from the HL; SELL LIMIT is the mirror after a LL whose leg "
            f"started at a LH. Horizon {HORIZON} bars. Not made when the confirming bar already closed beyond the zone",
    "why_pullback": "the system's validated trigger is a pullback (n=640, out-of-sample PF 1.30-1.45) and counter-trend entries are its #1 "
                    "documented loss driver, so the plan waits for a pullback with the structure instead of chasing the reversal",
    "journal": f"plans are recorded in the Forecast Journal on {', '.join(JOURNAL_TFS)} (module {MODULE}) at the confirming bar, entry mode ZONE, "
               "scored by score-v1 from later closed bars; not recorded in the first "
               f"{WARMUP} loaded bars or before {MIN_PIVOTS_BEFORE} pivots. Confidence UNKNOWN until 20 have finished",
}


def atr_sma(b: list[dict], n: int = ATR_N) -> list[float | None]:
    tr = [b[0]["h"] - b[0]["l"]] + [max(k["h"] - k["l"], abs(k["h"] - b[i]["c"]), abs(k["l"] - b[i]["c"])) for i, k in enumerate(b[1:])]
    return [None if i < n else sum(tr[i - n + 1:i + 1]) / n for i in range(len(b))]


def walk(b: list[dict]) -> tuple[list[dict], dict | None]:
    """Confirmed pivots [{kind, i, price, ci, label}] in order, and the live unconfirmed leg. Bar j uses bars 0..j only."""
    atr = atr_sma(b)
    piv: list[dict] = []
    d = 0
    ext = ext_i = None
    sh = sl_ = None
    shi = sli = 0
    last = {"H": None, "L": None}

    def confirm(kind, i, price, j):
        prev = last[kind]
        label = kind if prev is None else (("HH" if price > prev["price"] else "LH") if kind == "H" else ("HL" if price > prev["price"] else "LL"))
        p = {"kind": kind, "i": i, "price": price, "ci": j, "label": label, "atr": atr[j]}
        piv.append(p)
        last[kind] = p

    for j, k in enumerate(b):
        a = atr[j]
        if a is None:
            continue
        thr = ZZ_ATR * a
        if d == 0:
            if sh is None or k["h"] > sh:
                sh, shi = k["h"], j
            if sl_ is None or k["l"] < sl_:
                sl_, sli = k["l"], j
            if sh - k["l"] >= thr and shi < j:
                confirm("H", shi, sh, j)
                d, ext, ext_i = -1, k["l"], j
            elif k["h"] - sl_ >= thr and sli < j:
                confirm("L", sli, sl_, j)
                d, ext, ext_i = 1, k["h"], j
        elif d == 1:
            if k["h"] > ext:
                ext, ext_i = k["h"], j
            elif ext - k["l"] >= thr and ext_i - piv[-1]["i"] >= DEPTH:
                confirm("H", ext_i, ext, j)
                d, ext, ext_i = -1, k["l"], j
        else:
            if k["l"] < ext:
                ext, ext_i = k["l"], j
            elif k["h"] - ext >= thr and ext_i - piv[-1]["i"] >= DEPTH:
                confirm("L", ext_i, ext, j)
                d, ext, ext_i = 1, k["h"], j
    live = None
    if piv and d != 0:
        live = {"from_i": piv[-1]["i"], "from_price": piv[-1]["price"], "to_i": ext_i, "to_price": ext,
                "direction": "UP" if d == 1 else "DOWN", "status": "UNCONFIRMED — can move"}
    return piv, live


def plans(b: list[dict], piv: list[dict]) -> list[dict]:
    out = []
    for n, p in enumerate(piv):
        if n == 0 or p["label"] not in ("HH", "LL"):
            continue
        start = piv[n - 1]                          # the pivot that started this leg (alternation: the other kind)
        long = p["label"] == "HH"
        if start["label"] != ("HL" if long else "LH"):
            continue                                # leg did not start from a with-structure pivot: no plan
        j, a = p["ci"], p["atr"]
        leg = abs(p["price"] - start["price"])
        if not a or leg <= 0:
            continue
        if long:
            lo, hi = p["price"] - ZONE[1] * leg, p["price"] - ZONE[0] * leg
            sl, tp1, tp2 = start["price"] - SL_ATR * a, p["price"], start["price"] + TP2_EXT * leg
            passed = b[j]["c"] < lo
        else:
            lo, hi = p["price"] + ZONE[0] * leg, p["price"] + ZONE[1] * leg
            sl, tp1, tp2 = start["price"] + SL_ATR * a, p["price"], start["price"] - TP2_EXT * leg
            passed = b[j]["c"] > hi
        mid = (lo + hi) / 2
        risk = abs(mid - sl)
        out.append({"side": "LONG" if long else "SHORT", "word": "BUY LIMIT" if long else "SELL LIMIT",
                    "name": f"ZIGZAG {'BUY' if long else 'SELL'} LIMIT pullback after {p['label']} ({start['label']}-{p['label']} leg)",
                    "after": p["label"], "leg_from": start["price"], "leg_to": p["price"], "leg_from_time": b[start["i"]]["t"], "leg_to_time": b[p["i"]]["t"],
                    "made_bar": b[j]["t"], "lag_bars": j - p["i"], "zone_low": lo, "zone_high": hi, "sl": sl, "tp1": tp1, "tp2": tp2,
                    "rr1_mid": round(abs(tp1 - mid) / risk, 2) if risk else None, "rr2_mid": round(abs(tp2 - mid) / risk, 2) if risk else None,
                    "close_at_made": b[j]["c"], "skip": passed, "skip_reason": "the confirming bar already closed beyond the zone: the best price has passed" if passed else "",
                    "recordable": (not passed) and j >= WARMUP and n >= MIN_PIVOTS_BEFORE, "horizon_bars": HORIZON, "level_label": LEVEL_LABEL})
    return out


def _forecast(x: dict) -> dict:
    return {"direction": x["side"], "pattern": x["name"], "status": "confirmed", "entry_mode": "zone",
            "entry_low": x["zone_low"], "entry_high": x["zone_high"], "sl": x["sl"], "invalidation": x["sl"], "tp1": x["tp1"], "tp2": x["tp2"],
            "horizon_bars": x["horizon_bars"], "made_bar": x["made_bar"], "made_price": x["close_at_made"],
            "detail": {"after": x["after"], "leg_from": x["leg_from"], "leg_to": x["leg_to"], "lag_bars": x["lag_bars"], "zone": list(ZONE)}}


def _status(names: list[str]) -> str:
    s = set(names)
    if "INVALIDATED" in s:
        return "INVALIDATED before entry"
    if "ENTRY" not in s:
        return "NEVER ENTERED · EXPIRED" if "EXPIRED" in s else "WAITING FOR THE ZONE"
    if "TP2" in s:
        return "TP2 HIT"
    if "SL" in s:
        return "TP1 HIT, THEN SL" if "TP1" in s else "SL HIT"
    if "EXPIRED" in s:
        return "TP1 HIT, THEN EXPIRED" if "TP1" in s else "EXPIRED after entry"
    return "TP1 HIT · open for TP2" if "TP1" in s else "ENTERED · open"


def analyse(symbol: str, tf: str, b: list[dict], keep_pivots: int = 80, keep_plans: int = 20) -> dict:
    step = TF_SEC.get(tf, 900)
    base = {"symbol": symbol, "tf": tf, "method_version": VERSION, "module": MODULE, "methodology": METHODOLOGY, "level_label": LEVEL_LABEL,
            "recorded_on": list(JOURNAL_TFS), "recorded_here": tf in JOURNAL_TFS, "params": {"reversal_atr": ZZ_ATR, "depth": DEPTH, "zone": list(ZONE)},
            "kind": "TERMINAL STUDY — display only, not SignalMesh engine output"}
    if len(b) < MIN_BARS:
        return {**base, "state": "NOT_AVAILABLE", "note": f"{len(b)} closed {tf} bars; the study needs at least {MIN_BARS}", "pivots": [], "live_leg": None, "plans": []}
    piv, live = walk(b)
    pts = [{"kind": p["kind"], "label": p["label"], "price": p["price"], "time": b[p["i"]]["t"], "confirmed_bar": b[p["ci"]]["t"],
            "confirmed_at": b[p["ci"]]["t"] + step, "lag_bars": p["ci"] - p["i"]} for p in piv][-keep_pivots:]
    rows = []
    for x in [x for x in plans(b, piv) if not x["skip"]][-keep_plans:]:
        names: list[str] = []
        if tf in TF_SECONDS:
            try:
                names = [e["event"] for e in score(validate({**_forecast(x), "symbol": symbol or "X", "timeframe": tf, "module": MODULE, "method_version": VERSION}), b)]
            except ForecastRefused as exc:
                x = {**x, "skip_reason": f"not valid: {exc}"}
        rows.append({**x, "status": _status(names), "done": any(n in ("TP2", "SL", "EXPIRED", "INVALIDATED") for n in names),
                     "expires_time": x["made_bar"] + HORIZON * step})
    lv = None
    if live:
        lv = {"from_time": b[live["from_i"]]["t"], "from_price": live["from_price"], "to_time": b[live["to_i"]]["t"], "to_price": live["to_price"],
              "direction": live["direction"], "status": live["status"]}
    trend = None
    hs = [p for p in piv if p["kind"] == "H"]
    ls = [p for p in piv if p["kind"] == "L"]
    if hs and ls:
        trend = ("UP (HH + HL)" if hs[-1]["label"] == "HH" and ls[-1]["label"] == "HL" else "DOWN (LH + LL)" if hs[-1]["label"] == "LH" and ls[-1]["label"] == "LL"
                 else "MIXED")
    return {**base, "state": "OK" if piv else "NONE", "note": "" if piv else f"no reversal of {ZZ_ATR:g} ATR in the loaded bars",
            "pivots": pts, "live_leg": lv, "plans": rows, "structure": trend, "bars_used": len(b), "through_bar": b[-1]["t"]}


class ZigZagPullbackModule:
    """Journal module: every with-structure pullback plan, recorded on the bar that confirmed its HH / LL."""
    name = MODULE
    method_version = VERSION
    timeframes = JOURNAL_TFS

    def forecasts(self, symbol: str, timeframe: str, bars: list[dict], get=None) -> list[dict]:
        if len(bars) < MIN_BARS:
            return []
        piv, _ = walk(bars)
        return [_forecast(x) for x in plans(bars, piv) if x["recordable"]]
