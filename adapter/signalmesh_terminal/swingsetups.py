"""SWING SETUPS (swing-setups-v1) — a candle pattern ON a confirmed swing, with a hypothetical entry, stop and targets.

Asked for by Shyam (2026-11-28) after he showed a TradingView "Swing Highs/Lows & Candle Patterns" script: "add entry, sl,
tp", shown on the chart AND recorded in the terminal's own Forecast Journal and scored. The script was used for the IDEA
only (which candle shapes to look for at a swing); no code is ported. Its bearish engulfing was a copy of its bullish one;
here it is the real mirror. Its labels were drawn on the pivot bar 21 bars after the fact; here a setup exists only on the
bar that CONFIRMS the swing, and the lag is printed.

It is NOT a SignalMesh signal: display-only, no order, an input to nothing. Every level is a HYPOTHETICAL ANALYSIS LEVEL.
Chart read (chart-read-v1) is untouched; this is a separate, versioned study. A change of rule is a NEW version.

RULES (terminal's own; every value is a constant below)
  * Swing = a confirmed pivot of strength SW_L (smc.pivots), known SW_L bars after its bar. Labelled HH / LH against the
    previous confirmed high, HL / LL against the previous confirmed low.
  * BUY when the swing-LOW bar is a hammer, an inverted hammer or a bullish engulfing; SELL when the swing-HIGH bar is a
    hanging man, a shooting star or a bearish engulfing. Shapes (body d = |close - open|):
      hammer / hanging man   : lower wick > d and upper wick < d
      inverted hammer / star : upper wick > d and lower wick < d
      engulfing              : the previous bar's body is the other colour and this body covers it
  * Entry = close of the CONFIRMING bar (pivot bar + SW_L). SL = the swing extreme -/+ SL_ATR x ATR(14).
    TP1 = 1R. TP2 = the newest confirmed opposite swing when it lies beyond TP1, else 2R. Horizon HORIZON bars.
  * With / against the structure is in the pattern's name (BUY at HL = with, BUY at LL = against) so the journal can
    split them — counter-trend entries are the system's #1 documented loss driver. Nothing is filtered out.
  * Recorded only when the previous same-kind and opposite swings lie within NEAR bars of the confirming bar and the
    confirming bar is past the warm-up: then every loaded window that holds the setup names it identically.
"""
from __future__ import annotations

from .journal import TF_SECONDS, ForecastRefused, score, validate
from .smc import pivots
from .studies import JOURNAL_TFS, JOURNAL_WARMUP, LEVEL_LABEL, MIN_BARS, TF_SEC, atr_rma

VERSION = "swing-setups-v1"
MODULE = "swing-setup"
SW_L = 5
SL_ATR = 0.5
HORIZON = 50
NEAR = 100                       # bars: previous swings further back than this are not trusted (window may not hold them)

METHODOLOGY = {
    "what_it_is": "terminal's own study, display-only: a candle pattern on a CONFIRMED swing, with hypothetical entry / SL / TP. Not a SignalMesh signal, no order",
    "swing": f"confirmed pivot of strength {SW_L}: known {SW_L} bars after its bar; HH / LH vs the previous confirmed high, HL / LL vs the previous confirmed low",
    "patterns": "at a swing low: hammer (lower wick > body, upper wick < body), inverted hammer (upper wick > body, lower wick < body), bullish engulfing; "
                "at a swing high: hanging man (hammer shape), shooting star (inverted shape), bearish engulfing. Checked on the pivot bar itself",
    "levels": f"entry = close of the confirming bar ({SW_L} bars after the swing); SL = swing extreme -/+ {SL_ATR} ATR(14); TP1 = 1R; "
              f"TP2 = the newest confirmed opposite swing if beyond TP1, else 2R; horizon {HORIZON} bars",
    "trend_tag": "BUY at HL / SELL at LH = with the swing structure; BUY at LL / SELL at HH = against it. Both are recorded and kept apart by name",
    "journal": f"recorded in the Forecast Journal on {', '.join(JOURNAL_TFS)} at the confirming bar and scored by score-v1 from later closed bars; "
               f"not recorded in the first {JOURNAL_WARMUP} loaded bars, nor when the previous swings are more than {NEAR} bars back. "
               "Confidence is UNKNOWN until 20 have finished (Evidence Law); judge from about 100",
    "status_on_chart": "the status shown on the chart is score-v1 run on the loaded bars — the same rules as the journal",
}


def _shape(b: list[dict], i: int) -> dict:
    k = b[i]
    d = abs(k["c"] - k["o"])
    up_w, lo_w = k["h"] - max(k["o"], k["c"]), min(k["o"], k["c"]) - k["l"]
    p = b[i - 1] if i > 0 else None
    bull_eng = bool(p) and k["c"] > k["o"] and p["c"] < p["o"] and k["c"] >= p["o"] and k["o"] <= p["c"]
    bear_eng = bool(p) and k["c"] < k["o"] and p["c"] > p["o"] and k["c"] <= p["o"] and k["o"] >= p["c"]
    return {"hammer": lo_w > d and up_w < d, "inverted": up_w > d and lo_w < d, "bull_eng": bull_eng, "bear_eng": bear_eng}


def _pattern(b: list[dict], i: int, kind: str) -> str | None:
    s = _shape(b, i)
    if kind == "L":
        return "HAMMER" if s["hammer"] else "INVERTED HAMMER" if s["inverted"] else "BULLISH ENGULFING" if s["bull_eng"] else None
    return "SHOOTING STAR" if s["inverted"] else "HANGING MAN" if s["hammer"] else "BEARISH ENGULFING" if s["bear_eng"] else None


def setups(b: list[dict], step: int) -> list[dict]:
    """Every setup in the loaded bars, in the order of the bar that confirmed it. Uses bars 0..ci only for a setup at ci."""
    if len(b) < MIN_BARS:
        return []
    atr = atr_rma(b)
    out: list[dict] = []
    last = {"H": None, "L": None}
    for p in sorted(pivots(b, SW_L), key=lambda p: (p["ci"], 0 if p["kind"] == "L" else 1)):
        j, kind = p["ci"], p["kind"]
        prev, opp = last[kind], last["H" if kind == "L" else "L"]
        last[kind] = p
        if prev is None:
            continue
        label = ("HH" if p["price"] > prev["price"] else "LH") if kind == "H" else ("HL" if p["price"] > prev["price"] else "LL")
        pat = _pattern(b, p["i"], kind)
        a = atr[j]
        if not pat or not a:
            continue
        long = kind == "L"
        entry = b[j]["c"]
        sl = p["price"] - SL_ATR * a if long else p["price"] + SL_ATR * a
        risk = (entry - sl) if long else (sl - entry)
        if risk <= 0:
            out.append({"skip": True, "reason": "price closed beyond the stop before the swing was confirmed", "made_bar": b[j]["t"], "swing": label, "pattern": pat})
            continue
        tp1 = entry + risk if long else entry - risk
        o = opp["price"] if opp else None
        tp2 = o if o is not None and ((o > tp1) if long else (o < tp1)) else (entry + 2 * risk if long else entry - 2 * risk)
        with_trend = label in ("HL", "LH")
        side = "LONG" if long else "SHORT"
        name = f"SWING {'BUY' if long else 'SELL'} at {label} · {pat}"
        trusted = j >= JOURNAL_WARMUP and j - prev["i"] <= NEAR and (opp is not None and j - opp["i"] <= NEAR)
        out.append({"skip": False, "side": side, "signal_word": "BUY" if long else "SELL", "swing": label, "pattern": pat, "name": name,
                    "with_structure": with_trend, "swing_price": p["price"], "swing_time": b[p["i"]]["t"], "made_bar": b[j]["t"],
                    "confirmed_at": b[j]["t"] + step, "lag_bars": SW_L, "entry": entry, "sl": sl, "tp1": tp1, "tp2": tp2,
                    "tp2_rule": "opposite swing" if tp2 == o else "2R", "rr2": round(abs(tp2 - entry) / risk, 2), "atr": a,
                    "horizon_bars": HORIZON, "expires_time": b[j]["t"] + HORIZON * step, "recordable": trusted, "level_label": LEVEL_LABEL})
    return out


def _forecast(s: dict) -> dict:
    return {"direction": s["side"], "pattern": s["name"], "status": "confirmed", "entry_mode": "at_close",
            "entry_low": s["entry"], "entry_high": s["entry"], "sl": s["sl"], "invalidation": s["sl"], "tp1": s["tp1"], "tp2": s["tp2"],
            "horizon_bars": s["horizon_bars"], "made_bar": s["made_bar"], "made_price": s["entry"],
            "detail": {"swing": s["swing"], "swing_price": s["swing_price"], "swing_time": s["swing_time"], "candle": s["pattern"],
                       "with_structure": s["with_structure"], "tp2_rule": s["tp2_rule"], "lag_bars": s["lag_bars"]}}


_RESULT = {"TP2": "TP2 HIT", "SL": "SL HIT", "EXPIRED": "EXPIRED"}


def analyse(symbol: str, tf: str, b: list[dict], keep: int = 30) -> dict:
    """Chart payload: the newest `keep` setups with their score-v1 status on the loaded bars."""
    step = TF_SEC.get(tf, 900)
    base = {"symbol": symbol, "tf": tf, "method_version": VERSION, "module": MODULE, "methodology": METHODOLOGY, "level_label": LEVEL_LABEL,
            "recorded_on": list(JOURNAL_TFS), "recorded_here": tf in JOURNAL_TFS,
            "kind": "TERMINAL STUDY — display only, not SignalMesh engine output"}
    if len(b) < MIN_BARS:
        return {**base, "state": "NOT_AVAILABLE", "note": f"{len(b)} closed {tf} bars; the study needs at least {MIN_BARS}", "setups": [], "skipped": 0}
    all_ = setups(b, step)
    rows = []
    for s in [x for x in all_ if not x["skip"]][-keep:]:
        status, events = "OPEN", []
        if tf in TF_SECONDS:
            try:
                row = validate({**_forecast(s), "symbol": symbol or "X", "timeframe": tf, "module": MODULE, "method_version": VERSION})
                events = score(row, b)
            except ForecastRefused as exc:
                status = f"NOT VALID ({exc})"
        names = [e["event"] for e in events]
        if names:
            last = names[-1]
            status = ("TP1 HIT, THEN SL" if last == "SL" and "TP1" in names else "TP1 HIT, THEN EXPIRED" if last == "EXPIRED" and "TP1" in names
                      else _RESULT.get(last, "TP1 HIT · open for TP2" if last == "TP1" else "OPEN"))
        rows.append({**s, "status": status, "done": any(n in ("TP2", "SL", "EXPIRED") for n in names),
                     "events": [{"event": e["event"], "bar": e["bar"], "price": e["price"]} for e in events if e["event"] != "ENTRY"]})
    return {**base, "state": "OK" if rows else "NONE", "note": "" if rows else "no candle pattern on a confirmed swing in the loaded bars",
            "setups": rows, "skipped": sum(1 for x in all_ if x["skip"]), "bars_used": len(b), "through_bar": b[-1]["t"]}


class SwingSetupModule:
    """Journal module: every swing setup, recorded on the bar that confirmed its swing."""
    name = MODULE
    method_version = VERSION
    timeframes = JOURNAL_TFS

    def forecasts(self, symbol: str, timeframe: str, bars: list[dict], get=None) -> list[dict]:
        return [_forecast(s) for s in setups(bars, TF_SEC.get(timeframe, 900)) if not s["skip"] and s["recordable"]]
