"""GAP UP / GAP DOWN (gap-v1) — did the day open away from where the day before closed?

Asked for by Shyam (2026-12-06): "show somewhere gap up or gap down". A fact about what price HAS done, read from
SignalMesh's stored CLOSED bars; display only, an input to nothing, never a signal and never a direction to trade.

THE RULE
  * The day boundary is the broker's, read from the newest CLOSED daily bar (its start time within the day). It is never
    assumed to be UTC midnight: without a daily bar the answer is NOT AVAILABLE.
  * The current day = the day the newest closed 15m bar belongs to. open = the OPEN of that day's first closed 15m bar;
    prior close = the CLOSE of the last closed 15m bar before that day. gap = open - prior close. Both prices come from
    the same 15m series, so no two feeds are mixed.
  * GAP UP / GAP DOWN when the gap is at least FLAT_ATR of a normal 15m bar's range (mean true range of the 14 bars
    before the day began); smaller = FLAT (no gap). The number is printed either way.
  * FILLED = a later bar of the same day traded back to the prior close (gap up: a low at or below it; gap down: a
    high at or above it), with the bar it happened on. Otherwise OPEN, with how far price still is from the prior close.
  * `current` is true only while now is inside that same day. A gap of a day that is over (a weekend, a holiday) is
    history and is not shown as today's.
What it cannot know: whether the first bar of the day is the true open or the first bar the feed sent. So the answer
carries both bars' times and the length of the break between them, and says when the first bar came late.
Known limit: the boundary is taken from the newest closed daily bar and a day is counted as 24 hours, so on the two days a
year the broker's clock changes the boundary is an hour off for that day; the answer names the daily bar it read
(`boundary_from_utc`), and a daily bar more than STALE_DAYS days older than the 15m bars is refused, not used.
"""
from __future__ import annotations

from datetime import datetime, timezone

RULE = "gap-v1"
DAY = 86400
STEP = 900            # the 15m series
ATR_N = 14
FLAT_ATR = 0.25       # a gap smaller than a quarter of a normal 15m bar's range is not called a gap
HISTORY_DAYS = 10     # the chart indicator: at most this many of the newest days (the 15m bars the terminal reads hold about five)
STALE_DAYS = 5        # the newest closed daily bar may be this many days behind the 15m bars (a weekend and a holiday); older = refused
LATE_S = 2 * 3600     # the day's first bar more than this after the day began = said on screen ("first bar came late")


def _iso(t: float | None) -> str | None:
    return datetime.fromtimestamp(t, timezone.utc).isoformat() if t is not None else None


def _na(symbol: str, note: str, state: str = "NOT_AVAILABLE") -> dict:
    return {"symbol": symbol, "state": state, "word": state.replace("_", " "), "note": note, "current": False, "rule": RULE}


def _prep(symbol: str, daily: list[dict], m15: list[dict], now: float):
    """(daily, m15, anchor, day_of) with unfinished bars dropped, or a NOT AVAILABLE answer. One place decides the day boundary."""
    daily = [b for b in daily if b["t"] + DAY <= now]
    m15 = [b for b in m15 if b["t"] + STEP <= now]
    if not daily:
        return _na(symbol, "no closed daily bar is stored — the broker's day boundary is not known, and it is never assumed")
    if len(m15) < ATR_N + 2:
        return _na(symbol, "fewer than 16 closed 15m bars are stored")
    anchor = daily[-1]["t"] % DAY                     # where the broker's day begins, from the newest closed daily bar
    day_of = lambda t: (t - anchor) // DAY            # noqa: E731
    if day_of(m15[-1]["t"]) - day_of(daily[-1]["t"]) > STALE_DAYS:
        return _na(symbol, f"the newest closed daily bar ({_iso(daily[-1]['t'])}) is more than {STALE_DAYS} days older than the 15m bars — "
                           "the day boundary may have moved since, and it is not assumed")
    return daily, m15, anchor, day_of


def _day(symbol: str, k: int, daily: list[dict], m15: list[dict], anchor: int, day_of, now: float) -> dict:
    """The gap at the open of day k (a day that has at least one closed 15m bar)."""
    today = [b for b in m15 if day_of(b["t"]) == k]
    before = [b for b in m15 if day_of(b["t"]) < k]
    if len(before) < ATR_N + 1:
        return _na(symbol, "the stored 15m bars do not reach back before the current day")
    first, prev = today[0], before[-1]
    tail = before[-(ATR_N + 1):]
    atr = sum(max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"])) for a, b in zip(tail, tail[1:])) / ATR_N
    if atr <= 0 or not prev["c"]:
        return _na(symbol, "the bars before the day began have no range — a gap cannot be sized")
    gap = first["o"] - prev["c"]
    size = abs(gap) / atr
    word = "FLAT" if size < FLAT_ATR else ("GAP UP" if gap > 0 else "GAP DOWN")
    day_start = k * DAY + anchor
    out = {"symbol": symbol, "state": "OK", "word": word, "rule": RULE, "gap": gap, "gap_pct": gap / prev["c"] * 100, "gap_atr": round(size, 2),
           "atr_15m": atr, "flat_below_atr": FLAT_ATR, "open": first["o"], "open_bar_utc": _iso(first["t"]), "open_t": first["t"], "prior_close": prev["c"],
           "prior_close_bar_utc": _iso(prev["t"]), "prior_close_at_utc": _iso(prev["t"] + STEP), "prior_close_t": prev["t"],
           "break_min": round((first["t"] - (prev["t"] + STEP)) / 60),
           "day_start_utc": _iso(day_start), "boundary_from_utc": _iso(daily[-1]["t"]), "first_bar_late_min": round((first["t"] - day_start) / 60),
           "first_bar_late": first["t"] - day_start > LATE_S, "current": day_of(now) == k, "bars_today": len(today),
           "filled": None, "filled_at_utc": None, "filled_t": None, "to_fill": None, "note": ""}
    if word != "FLAT":
        up = gap > 0
        # FILLED is looked for on every closed bar since the open, not only that day's: a gap can be filled days later
        since = [b for b in m15 if b["t"] >= first["t"]]
        hit = next((b for b in since if (b["l"] <= prev["c"] if up else b["h"] >= prev["c"])), None)
        out["filled"] = hit is not None
        if hit is not None:
            out["filled_at_utc"], out["filled_t"] = _iso(hit["t"] + STEP), hit["t"]
        else:
            edge = min(b["l"] for b in since) if up else max(b["h"] for b in since)
            out["to_fill"] = abs(edge - prev["c"])
    if out["first_bar_late"]:
        out["note"] = (f"the day's first stored bar opened {out['first_bar_late_min']} min after the day began — "
                       "it may not be the true open (a closed session, or bars the feed has not sent)")
    return out


def read(symbol: str, daily: list[dict], m15: list[dict], now: float) -> dict:
    """The gap at the open of the newest day that has a closed 15m bar. daily, m15: bars ascending ({t, o, h, l, c});
    unfinished bars are dropped here, whatever the caller sent."""
    got = _prep(symbol, daily, m15, now)
    if isinstance(got, dict):
        return got
    daily, m15, anchor, day_of = got
    return _day(symbol, day_of(m15[-1]["t"]), daily, m15, anchor, day_of, now)


def history(symbol: str, daily: list[dict], m15: list[dict], now: float, days: int = HISTORY_DAYS) -> dict:
    """Every GAP UP / GAP DOWN of the newest `days` days the stored 15m bars hold, oldest first — what the chart indicator draws.
    A flat open is counted, not listed. The same rule and the same day boundary as read(); nothing is recorded."""
    got = _prep(symbol, daily, m15, now)
    base = {"symbol": symbol, "rule": RULE, "rows": [], "days_read": 0, "flat_days": 0, "from_utc": None,
            "kind": "TERMINAL READ — what price HAS done at each day's open; not a signal, not a direction"}
    if isinstance(got, dict):
        return {**base, "state": got["state"], "note": got["note"]}
    daily, m15, anchor, day_of = got
    ks = sorted({day_of(b["t"]) for b in m15})[-days:]
    rows, flat, read_n = [], 0, 0
    for k in ks:
        g = _day(symbol, k, daily, m15, anchor, day_of, now)
        if g["state"] != "OK":
            continue                                   # the oldest day: no bars before it to size a gap with
        read_n += 1
        if g["word"] == "FLAT":
            flat += 1
        else:
            rows.append(g)
    return {**base, "state": "OK", "rows": rows, "days_read": read_n, "flat_days": flat, "from_utc": _iso(m15[0]["t"]),
            "note": f"{read_n} day opens read from the stored 15m bars: {len(rows)} with a gap ({sum(1 for r in rows if not r['filled'])} still open), {flat} flat"}
