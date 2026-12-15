"""WHY WAIT, BUY OR SELL (v18-explain-v1) — the v18 port's own values on the last closed bar, in words.

Shyam, 15 Dec 2026: "Add a clear explanation of why every signal is WAIT, BUY or SELL" and "why Silver SELL is marked
CHASING and identify the exact missing confirmation".

The Pine's table names only the FIRST gate that failed ("score 5 < 6"). This reads the SAME values the engine held when
it decided on that bar and lists every gate, each with its number: what the score is made of, what the location gate
measured, what the pullback level is waiting for.

Laws kept here:
  * it ADDS NO CONDITION and CHANGES NO FIRE: `build` receives the engine's snapshot after the run and only reads it.
    The engine's own decision (`fireBuyBot`, `fireSellBot`, `pbFireB`, `pbFireS`) is the word; the gates explain it;
  * a value the snapshot does not hold reads NOT AVAILABLE, never a guess;
  * it is the Terminal's recalculated Pine on SignalMesh's closed bars — not TradingView's alert, not a SignalMesh or
    council decision, and no order is sent.
"""
from __future__ import annotations

from .ta import na

VERSION = "v18-explain-v1"
RULE = ("v18-explain-v1: the engine's own values on the last closed bar, in words. Adds no condition and changes no fire; "
        "the engine's decision is the word, the gates explain it. Display only.")
NOT_AVAILABLE = "NOT AVAILABLE"


def _f(x, d: int = 2) -> str:
    if x is None or isinstance(x, bool) or not isinstance(x, (int, float)) or na(x):
        return NOT_AVAILABLE
    return f"{x:.{d}f}".rstrip("0").rstrip(".") if d else str(int(round(x)))


def _gate(name: str, ok, detail: str = "") -> dict:
    """ok: True / False, or None when the snapshot does not hold the value (NOT AVAILABLE — never read as a pass)."""
    return {"name": name, "ok": ok if isinstance(ok, bool) else None, "detail": detail}


def _score(S: dict, B: bool) -> dict:
    g = S.get
    htf = g("htfBullCount" if B else "htfBearCount")
    ob_type, ob_px = str(g("lastOBtype") or ""), g("bOBl" if B else "sOBh")
    rsi = g("rsiValue")
    side = "bull" if B else "bear"
    parts = [
        ("15m trend " + ("up" if B else "down"), int(bool(g("isUpTrend" if B else "isDownTrend"))), 1, ""),
        (f"1h / 4h / daily {side}ish", (2 if (htf or 0) >= 2 else 1 if htf == 1 else 0), 2, f"{htf if htf is not None else NOT_AVAILABLE} of 3 agree"),
        (f"inducement (trap) on the {side} side", 2 if g("bullInducement" if B else "bearInducement") else 0, 2, ""),
        (("bullish" if B else "bearish") + " order block", int(("BULL" if B else "BEAR") in ob_type and ob_px is not None and not na(ob_px)), 1, ""),
        ("fair value gap " + ("below" if B else "above") + " price", int(bool(g("fvgPresent")) and bool(g("bullFVGabove" if B else "bearFVGbelow"))), 1, ""),
        ("RSI " + ("above" if B else "below") + " 50", int(rsi is not None and not na(rsi) and ((rsi > 50 and bool(g("rsiBull"))) if B else (rsi < 50 and bool(g("rsiBear"))))), 1, f"RSI {_f(rsi, 0)}"),
        ("session counts", int(g("sessScorePt") or 0), 1, str(g("sessionTxt") or "")),
        ("price in " + ("discount" if B else "premium"), int(bool(g("inDiscount" if B else "inPremium"))), 1, ""),
        (("bullish" if B else "bearish") + " candle pattern", int(bool(g("candlePatternOk" if B else "candlePatternOkBear"))), 1, ""),
    ]
    return {"got": g("scoreBuy" if B else "scoreSell"), "parts": [{"name": n, "got": a, "of": b, "detail": d} for n, a, b, d in parts]}


def _scalp(cfg: dict, S: dict, st: dict, B: bool) -> dict:
    g = S.get
    side = "BUY" if B else "SELL"
    fired = bool(g("fireBuyBot" if B else "fireSellBot"))
    mine, other = g("scoreBuy" if B else "scoreSell"), g("scoreSell" if B else "scoreBuy")
    ss = g("ss") or {}
    rr, risk = ss.get("buyRR" if B else "sellRR"), ss.get("buyRisk" if B else "sellRisk")
    grade = g("bGrade" if B else "sGrade")
    adj, vet = g("adjScoreBuy" if B else "adjScoreSell"), g("bV" if B else "sV")
    need = cfg["fcThreshold"]
    gates = [
        _gate("alerts switched on", bool(cfg["ssEnable"])),
        _gate("session allowed", g("sessionTrade"), str(g("sessionTxt") or "")),
        _gate(f"score at least {need}", None if mine is None else mine >= need, f"score {mine if mine is not None else NOT_AVAILABLE} of 10"),
    ]
    if cfg["fcRequireDom"]:
        gates.append(_gate("this side scores higher than the other", None if mine is None or other is None else mine > other,
                           f"{side} {mine} against {'SELL' if B else 'BUY'} {other}"))
    gates += [
        _gate("a stop distance exists", None if risk is None else risk > 0.0),
        _gate(f"reward to risk at least {_f(cfg['fcMinRR'], 1)}", None if rr is None else rr >= cfg["fcMinRR"], f"R:R {_f(rr)}"),
        _gate("grade B or better", True if cfg["fcFireAllGrades"] else None if grade is None else grade in ("A+", "A", "B"),
              f"grade {grade if grade is not None else NOT_AVAILABLE} (score with macro {adj if adj is not None else NOT_AVAILABLE}, {vet if vet is not None else NOT_AVAILABLE} of 6 checks; B needs 7 and 5)"),
    ]
    if cfg["useLocationGate"]:
        age = g("buyTouchAge" if B else "sellTouchAge")
        zone = str(st.get("buyZoneMem" if B else "sellZoneMem") or "—")
        gates.append(_gate(f"price touched a {'buy' if B else 'sell'} zone in the last {cfg['lgFreshBars']} bars", g("buyZoneOK" if B else "sellZoneOK"),
                           "no zone touched yet" if age is None else f"last touch {age} bar{'s' if age != 1 else ''} ago, at {zone}"))
        c, atr, lo, hi = g("c"), g("atrValue"), g("lgPbLo"), g("lgPbHi")
        mul = g("aeChaseMul") if g("aeChaseMul") is not None else 1.0
        want = cfg["lgChaseAtr"] * mul
        if None in (c, atr, lo, hi) or not atr or na(atr):
            txt = NOT_AVAILABLE
        else:
            room = ((hi - c) if B else (c - lo)) / atr
            txt = (f"price is {_f(room)} ATR {'below the high' if B else 'above the low'} of the last {cfg['lgPbLookback']} bars; "
                   f"the rule wants at least {_f(want)} ATR — closer than that, a {'buy' if B else 'sell'} is chasing the move")
        gates.append(_gate("not chasing", g("buyChaseOK" if B else "sellChaseOK"), txt))
    # the trigger and the cooldown are asked by the alert itself, with the location gate on or off
    mode = cfg["lgEntryMode"]
    how = {"Zone touch only": "the zone touch is enough",
           "Rejection candle": f"needs a {'bullish' if B else 'bearish'} bar in the zone with a wick of {round(cfg['lgWickPct'] * 100)}% of its range",
           "Reject + Confirm": (f"needs a {'bullish' if B else 'bearish'} rejection bar in the zone (wick {round(cfg['lgWickPct'] * 100)}% of its range) and then, "
                                f"within two bars, a close {'above its high' if B else 'below its low'}")}.get(mode, mode)
    gates.append(_gate(f"entry trigger ({mode})", g("buyTrigOK" if B else "sellTrigOK"), how))
    gates.append(_gate(f"{cfg['lgCooldownBars']} bars since the last {side} fire", g("lgBuyCooldownOK" if B else "lgSellCooldownOK")))
    gates.append(_gate("instrument on the alert whitelist", g("allowed")))
    gates.append(_gate("no DXY shock in the last minutes", None if g("dxySquelched") is None else not g("dxySquelched"), str(g("dxySqTxt") or "")))
    gates.append(_gate("outside the news window", g("newsOK")))
    md, dist = g("md"), g("buyDistZ" if B else "sellDistZ")
    if isinstance(md, (int, float)) and md > 0.0:
        gates.append(_gate(f"entry within {_f(md)} ATR of the zone", None if dist is None else dist <= md, f"{_f(dist)} ATR away"))
    failed = [x for x in gates if x["ok"] is False]
    return {"side": side, "word": "FIRED" if fired else "WAIT", "score": {**_score(S, B), "need": need}, "gates": gates,
            "missing": [x["name"] for x in failed],
            "line": (f"SMART SCALP {side}: FIRED on this bar — every gate passed" if fired else
                     f"SMART SCALP {side}: WAIT — missing: " + "; ".join(f"{x['name']} ({x['detail']})" if x["detail"] else x["name"] for x in failed) if failed else
                     f"SMART SCALP {side}: WAIT — no gate reads failed in the values held; the engine's own word is no fire")}


def _pullback(cfg: dict, S: dict, st: dict, B: bool) -> dict:
    g = S.get
    side = "BUY" if B else "SELL"
    fired = bool(g("pbFireB" if B else "pbFireS"))
    e = g("pbBuyE" if B else "pbSellE")                      # the level as the engine held it when it decided on this bar
    armed = isinstance(e, (int, float)) and not isinstance(e, bool) and not na(e)
    death = str(st.get("pbBuyDeath" if B else "pbSellDeath") or "")
    trend_ok = bool(g("h1Bull" if B else "h1Bear")) and bool(g("isUpTrend" if B else "isDownTrend"))
    lvl = g("pbLvlB" if B else "pbLvlS")
    lo, hi, c = g("l"), g("h"), g("c")
    touched = None if not armed or None in (lo, hi, c) else ((lo <= e and c >= e) if B else (hi >= e and c <= e))
    hr, cap = st.get("pbFiresHr"), cfg["pbMaxHr"]
    gates = [
        _gate("pullback alerts switched on", bool(cfg["pbEnable"]) and bool(cfg["ssEnable"])),
        _gate("1h trend and 15m trend both " + ("up" if B else "down"), trend_ok),
        _gate("a level is armed", armed, _f(e, 4) if armed else (f"the last one ended: {death}" if death else "")),
        _gate("this bar traded " + ("down" if B else "up") + " to the level and closed " + ("at or above" if B else "at or below") + " it", touched if armed else False,
              "" if armed else "no level to trade to"),
        _gate(f"{cfg['pbCoolBars']} bars since the last pullback fire", g("pbCoolOK")),
        _gate(f"fewer than {cap} pullback fires this hour", None if not isinstance(hr, int) else (hr < cap) or fired, "" if not isinstance(hr, int) else f"{hr} so far"),
        _gate("instrument on the alert whitelist", g("allowed")),
        _gate("no DXY shock in the last minutes", None if g("dxySquelched") is None else not g("dxySquelched"), str(g("dxySqTxt") or "")),
    ]
    if cfg.get("newsBlockNew"):
        gates.append(_gate("outside the news window", None if g("inNewsWindow") is None else not g("inNewsWindow")))
    if fired:
        state, line = "FIRED", f"PULLBACK {side}: FIRED on this bar at {_f(e, 4)}"
    elif armed:
        state = "ARMED"
        other = [x["name"] for x in gates[4:] if x["ok"] is False]
        line = (f"PULLBACK {side}: WAIT — a level is armed at {_f(e, 4)}; it fires when a bar trades {'down' if B else 'up'} to it and closes "
                f"{'at or above' if B else 'at or below'} it" + (f" · also missing: {'; '.join(other)}" if other else ""))
    else:
        state = "NOT ARMED"
        why = ("the 1h trend and the 15m trend are not both " + ("up" if B else "down") if not trend_ok else
               "no pullback level is known" if lvl is None or na(lvl) else
               f"price is not far enough from the level {_f(lvl, 4)} (needs {_f(cfg['pbRoomAtr'])} ATR of room)")
        line = f"PULLBACK {side}: WAIT — no level is armed: {why}" + (f" · the last level ended: {death}" if death else "")
    return {"side": side, "word": "FIRED" if fired else "WAIT", "state": state, "level": e if armed else None, "gates": gates,
            "missing": [x["name"] for x in gates if x["ok"] is False], "line": line}


def build(cfg: dict, S: dict, st: dict, bar_time: int | None) -> dict:
    """cfg: the engine's settings · S: its scalar values on the last closed bar · st: its state after that bar."""
    scalp = {"BUY": _scalp(cfg, S, st, True), "SELL": _scalp(cfg, S, st, False)}
    pb = {"BUY": _pullback(cfg, S, st, True), "SELL": _pullback(cfg, S, st, False)}
    fired = [f"{k} {x['side']}" for k, d in (("SMART SCALP", scalp), ("PULLBACK", pb)) for x in d.values() if x["word"] == "FIRED"]
    return {"method_version": VERSION, "rule": RULE, "bar_time": bar_time,
            "word": ("FIRED: " + ", ".join(fired)) if fired else "WAIT",
            "smart_scalp": scalp, "pullback": pb,
            "lines": [scalp["BUY"]["line"], scalp["SELL"]["line"], pb["BUY"]["line"], pb["SELL"]["line"]]}
