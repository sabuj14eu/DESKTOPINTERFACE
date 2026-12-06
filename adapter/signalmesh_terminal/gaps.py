"""GAP UP / GAP DOWN (gap-v2) — did a session open away from where the one before it closed?

Asked for by Shyam (2026-12-06): "show somewhere gap up or gap down". A fact about what price HAS done, read from
SignalMesh's stored CLOSED 15m bars; display only, an input to nothing, never a signal and never a direction to trade.

WHY v2 (found on the first read of real bars, 6 Dec 2026, an hour after gap-v1 went out). v1 compared the open of the
broker day's first bar with the close before it. On real bars that printed a "gap down" on every FX pair and most crypto at
one open — pairs with opposite legs all pointing the same way. The bars are BID prices: when the spread is wide (the daily
rollover, the week's first minutes) the bid alone sits lower, and v1 called that a gap. A day boundary is not an open either:
crypto trades through it, and for a share it can fall in the middle of the session.

THE RULE
  * A gap needs a BREAK IN TRADING: at least BREAK_S with no bar. The open is the first closed 15m bar after the break; the
    prior close is the CLOSE of the last bar before it. gap = that bar's OPEN - the prior close. A market that trades without
    a break (crypto; FX from Sunday night to Friday night) has no open to gap at and reads NO BREAK. No day boundary and no
    daily bar is used, so no broker clock is assumed.
  * GAP UP / GAP DOWN when the gap is at least FLAT_ATR of a normal 15m bar's range (the mean high-low of the ATR_N bars
    before the break); smaller = FLAT. The number is given either way.
  * NOT CONFIRMED until CONFIRM_BARS bars have closed since the open (one hour). In those first bars a wide opening spread
    alone can hold the bid away from the prior close; a gap that is only spread fills as the spread closes. An unconfirmed gap
    is shown as a question, uncoloured. CONFIRM_BARS is a chosen waiting time, not a measured one.
  * FILLED = a closed bar since the open traded back to the prior close (gap up: a low at or below it; gap down: a high at
    or above it) — a gap can be filled days later. Otherwise OPEN, with how far price still is. A gap filled inside those
    first CONFIRM_BARS bars is marked `filled_early`: it was never confirmed, and the screen gives it no tag.
  * `current` = this is the newest open in the bars read and it is less than a day old. An older session's gap is history.
What it still cannot know: the spread. The bars carry none, so a confirmed gap of a few points can still be part spread;
the answer gives both bars' times, the length of the break and the size, so that can be judged. Exact needs the bar's
spread from SignalMesh (asked of the platform window).
"""
from __future__ import annotations

from datetime import datetime, timezone

RULE = "gap-v2"
DAY = 86400
STEP = 900            # the 15m series
ATR_N = 14
FLAT_ATR = 0.25       # a gap smaller than a quarter of a normal 15m bar's range is not called a gap
BREAK_S = 45 * 60     # no bar for at least this long = a break in trading (one or two missing bars are not)
CONFIRM_BARS = 4      # closed bars since the open before a gap is called confirmed (one hour) — chosen, not measured
MAX_OPENS = 12        # the chart indicator: at most this many of the newest opens

KIND = "TERMINAL READ — what price HAS done at a session's open; not a signal, not a direction"
NO_BREAK = ("no break in trading of 45 minutes or more in the 15m bars read — a market that trades without a break has no "
            "session open to gap at")


def _iso(t: float | None) -> str | None:
    return datetime.fromtimestamp(t, timezone.utc).isoformat() if t is not None else None


def _na(symbol: str, note: str, state: str = "NOT_AVAILABLE", word: str | None = None) -> dict:
    return {"symbol": symbol, "state": state, "word": word or state.replace("_", " "), "note": note, "current": False, "rule": RULE}


def _closed(m15: list[dict], now: float) -> list[dict]:
    return [b for b in m15 if b["t"] + STEP <= now]


def _opens(m15: list[dict]) -> list[int]:
    """Index of every bar that is the first after a break in trading."""
    return [i for i in range(1, len(m15)) if m15[i]["t"] - (m15[i - 1]["t"] + STEP) >= BREAK_S]


def _open(symbol: str, i: int, m15: list[dict], now: float, newest: bool) -> dict:
    """The gap at the open m15[i] (the first bar after a break)."""
    first, prev, before = m15[i], m15[i - 1], m15[:i]
    if len(before) < ATR_N:
        return _na(symbol, f"fewer than {ATR_N} closed 15m bars are stored before this open — a gap cannot be sized")
    atr = sum(b["h"] - b["l"] for b in before[-ATR_N:]) / ATR_N
    if atr <= 0 or not prev["c"]:
        return _na(symbol, "the bars before the break have no range — a gap cannot be sized")
    gap = first["o"] - prev["c"]
    size = abs(gap) / atr
    word = "FLAT" if size < FLAT_ATR else ("GAP UP" if gap > 0 else "GAP DOWN")
    since = m15[i:]
    out = {"symbol": symbol, "state": "OK", "word": word, "rule": RULE, "gap": gap, "gap_pct": gap / prev["c"] * 100, "gap_atr": round(size, 2),
           "atr_15m": atr, "flat_below_atr": FLAT_ATR, "open": first["o"], "open_bar_utc": _iso(first["t"]), "open_t": first["t"], "prior_close": prev["c"],
           "prior_close_bar_utc": _iso(prev["t"]), "prior_close_at_utc": _iso(prev["t"] + STEP), "prior_close_t": prev["t"],
           "break_min": round((first["t"] - (prev["t"] + STEP)) / 60), "bars_since_open": len(since), "confirm_bars": CONFIRM_BARS,
           "confirmed": None, "current": newest and now - first["t"] < DAY,
           "filled": None, "filled_at_utc": None, "filled_t": None, "filled_early": None, "to_fill": None, "note": ""}
    if word != "FLAT":
        up = gap > 0
        at = next((n for n, b in enumerate(since) if (b["l"] <= prev["c"] if up else b["h"] >= prev["c"])), None)
        out["filled"] = at is not None
        if at is not None:
            out["filled_at_utc"], out["filled_t"], out["filled_early"] = _iso(since[at]["t"] + STEP), since[at]["t"], at < CONFIRM_BARS
            out["confirmed"] = at >= CONFIRM_BARS          # filled before it could be confirmed = never confirmed
            if out["filled_early"]:
                out["note"] = (f"filled on bar {at + 1} after the open, inside the first {CONFIRM_BARS} — never confirmed: on bid bars that is what a wide "
                               "opening spread alone looks like")
        else:
            out["confirmed"] = len(since) >= CONFIRM_BARS
            edge = min(b["l"] for b in since) if up else max(b["h"] for b in since)
            out["to_fill"] = abs(edge - prev["c"])
        if not out["filled"] and not out["confirmed"]:
            out["note"] = (f"NOT CONFIRMED — {len(since)} of {CONFIRM_BARS} bars have closed since the open. The bars are bid prices: just after an open "
                           "a wide spread alone can hold the bid away from the prior close, and that fills as the spread closes")
    return out


def read(symbol: str, m15: list[dict], now: float) -> dict:
    """The gap at the newest session open in the bars. m15: bars ascending ({t, o, h, l, c}); unfinished bars are dropped
    here, whatever the caller sent."""
    m15 = _closed(m15, now)
    if len(m15) < ATR_N + 2:
        return _na(symbol, "fewer than 16 closed 15m bars are stored")
    opens = _opens(m15)
    if not opens:
        return _na(symbol, NO_BREAK, state="OK", word="NO BREAK")
    return _open(symbol, opens[-1], m15, now, True)


def history(symbol: str, m15: list[dict], now: float, opens: int = MAX_OPENS) -> dict:
    """Every GAP UP / GAP DOWN at the newest `opens` session opens the stored 15m bars hold, oldest first — what the chart
    indicator draws. A flat open is counted, not listed. The same rule as read(); nothing is recorded."""
    m15 = _closed(m15, now)
    base = {"symbol": symbol, "rule": RULE, "rows": [], "opens_read": 0, "flat_opens": 0, "from_utc": _iso(m15[0]["t"]) if m15 else None, "kind": KIND}
    if len(m15) < ATR_N + 2:
        return {**base, "state": "NOT_AVAILABLE", "note": "fewer than 16 closed 15m bars are stored"}
    idx = _opens(m15)
    if not idx:
        return {**base, "state": "OK", "note": NO_BREAK}
    rows, flat, read_n = [], 0, 0
    for i in idx[-opens:]:
        g = _open(symbol, i, m15, now, i == idx[-1])
        if g["state"] != "OK":
            continue                                   # the oldest open: too few bars before it to size a gap with
        read_n += 1
        if g["word"] == "FLAT":
            flat += 1
        else:
            rows.append(g)
    return {**base, "state": "OK", "rows": rows, "opens_read": read_n, "flat_opens": flat,
            "note": (f"{read_n} session opens read (each after a break of 45 minutes or more): {len(rows)} with a gap — "
                     f"{sum(1 for r in rows if not r['filled'])} still open, {sum(1 for r in rows if r['filled_early'])} filled inside the first hour (never confirmed) — and {flat} flat")}
