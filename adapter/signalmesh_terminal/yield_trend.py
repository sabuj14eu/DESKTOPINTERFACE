"""yield-trend-v1 — the direction of the official 10-year yield, by the rule v18 uses for its yield term (16 Dec 2026).

Shyam, 15 Dec: "US10Y problem did not solved Stale so if possible". The US10Y instrument is retired on SignalMesh, so the
Terminal's v18 has no yield bars and its yield term reads N/A. Platform 5.282 serves the official DAILY series instead
(`GET /api/v1/macro/yield-history`, FRED DGS10, one row per published day).

What this does: the Pine's own three words — RISING when the newest value is above its EMA 10 and that is above its EMA 20,
FALLING when both are the other way round, NEUTRAL otherwise — worked on the PUBLISHED values only. A weekend or a holiday
has no row and none is made up: no value is carried forward.

What this is NOT: an input of v18. The engine does not read it; its yield term stays N/A. An official value is a day
behind at best and is not TradingView's TVC:US10Y. Feeding it into the engine would be a NEW engine variant, by Shyam's word.
DISPLAY ONLY — nothing may derive a decision from it."""
from __future__ import annotations

import math

from .v18 import ta

VERSION = "yield-trend-v1"
SYMBOL, DAYS = "US10Y", 90
ASK_EVERY_S = 6 * 3600.0     # the series gains one value a business day: four reads a day at most, and only when a report is read
RETRY_S = 1800.0             # a failed or unusable read is kept this long: never asked again with every report
MIN_VALUES = 40              # an EMA 20 seeded on fewer published values has not settled: NOT AVAILABLE rather than a guess
NOT_A_YIELD = ("UST10Y",)    # the 10-year NOTE's PRICE: it moves opposite to the yield and is never put in a yield field


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def build(payload: dict | None, why_missing: str = "") -> dict:
    """SignalMesh's yield-history answer -> {state, word, value, ema10, ema20, as_of, n, note}. state is the report's word:
    MEASURED, STALE or NOT AVAILABLE. A row without a date or a number is left out and counted, never repaired."""
    out = {"method_version": VERSION, "state": "NOT AVAILABLE", "word": None, "value": None, "ema10": None, "ema20": None, "as_of": None, "n": 0, "unit": "percent",
           "note": why_missing or "the official yield history could not be read"}
    if not isinstance(payload, dict) or not isinstance(payload.get("rows"), list):
        return out
    if str(payload.get("symbol") or SYMBOL).upper() in NOT_A_YIELD:
        return {**out, "note": "the answer is for a note PRICE, not a yield — not used"}
    good = [r for r in payload["rows"] if isinstance(r, dict) and isinstance(r.get("date"), str) and len(r["date"]) >= 10 and _num(r.get("value"))]
    bad = len(payload["rows"]) - len(good)
    good.sort(key=lambda r: r["date"])
    if any(a["date"][:10] == b["date"][:10] for a, b in zip(good, good[1:])):
        return {**out, "note": "the answer holds two values for one day — not used"}
    out["n"] = len(good)
    if str(payload.get("state") or "") == "NO_DATA" or not good:
        return {**out, "note": "SignalMesh holds no official 10-year value"}
    if len(good) < MIN_VALUES:
        return {**out, "note": f"only {len(good)} published values; {MIN_VALUES} are needed before an EMA 20 means anything"}
    vals = [float(r["value"]) for r in good]
    e10, e20 = ta.ema(vals, 10)[-1], ta.ema(vals, 20)[-1]
    c = vals[-1]
    word = "RISING" if c > e10 > e20 else "FALLING" if c < e10 < e20 else "NEUTRAL"
    stale = str(payload.get("state") or "") == "STALE" or str((payload.get("newest") or {}).get("freshness") or "") == "STALE"
    return {**out, "state": "STALE" if stale else "MEASURED", "word": word, "value": c, "ema10": e10, "ema20": e20, "as_of": good[-1]["date"][:10],
            "note": (f"the rule v18 uses for its yield term (newest value against EMA 10 against EMA 20), worked on {len(good)} published DAILY official values"
                     + (f"; {bad} row(s) without a date or a number were left out" if bad else "")
                     + "; a day with no publication has no value and none is filled in. An official value is a business day behind at best. "
                       "v18 itself does NOT read this: its yield term still reads N/A"
                     + ("; the newest value is too old to use" if stale else ""))}
