"""OVERNIGHT HIGH / LOW (overnight-v1) — ONH and ONL of one instrument, from stored CLOSED 15-minute bars.

Asked by Shyam, 17 Dec 2026 ("ONH/ONL: we have?" — the terminal had the previous day, the previous week and the Asian
session, and the Asian range is only a part of the night). This is its own study with its own name: the Asian levels are
NOT renamed and are not touched.

THE SESSION (fixed here, before any result was seen):
  * it STARTS at 16:00 New York (the US cash close) of a weekday and ENDS at 09:30 New York (the US cash open) of the next
    weekday — Friday's session runs to Monday's open;
  * New York's clock is followed through its summer / winter change (zoneinfo America/New_York); every time this study
    RETURNS is UTC and is labelled UTC;
  * US holidays are not known to the terminal: on a holiday "the open" is only a clock time.

ONH = the highest high, ONL = the lowest low of the closed 15m bars inside the session. While the session is running the
range is NOT COMPLETE: the levels are "so far" and nothing is called swept (a new high only moves the level). After 09:30
New York the levels are fixed, and each is judged against the closed 15m bars that came after it, with smc-v1's own words:
a WICK beyond the level sweeps it, a CLOSE beyond it breaks it. A level swept by a wick and LATER closed through reads broken:
the word says what is true now, not what was true first.

Display only. A level is not a signal, is recorded nowhere, is an input to no rule and no score. Nothing here reaches
SignalMesh, a ticket, a bridge or the brain.
"""
from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

VERSION = "overnight-v1"
NY = ZoneInfo("America/New_York")
START, END = time(16, 0), time(9, 30)       # New York clock: the cash close and the cash open
STEP = 900                                   # the bars this study reads: closed 15-minute bars
LATE_START_S = 2 * 3600                      # the stored bars begin later than this after the session start -> said, the range may be incomplete
RULE = ("overnight-v1: the session runs from 16:00 New York (the US cash close) of a weekday to 09:30 New York (the US cash open) of the next "
        "weekday, New York summer / winter time followed, every time shown in UTC; ONH = the highest high and ONL = the lowest low of the "
        "closed 15m bars inside it; while the session runs the range is NOT COMPLETE and nothing is called swept; afterwards a wick beyond "
        "a level sweeps it and a close beyond it breaks it (closed 15m bars only); US holidays are not known; display only, not a signal")


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def session_bounds(now: datetime) -> tuple[datetime, datetime]:
    """(start, end) in UTC of the overnight session that is running now, or of the last one that ended."""
    local = now.astimezone(NY)
    for back in range(0, 8):
        day = local.date() - timedelta(days=back)
        if day.weekday() >= 5:
            continue                                         # Saturday, Sunday: no cash close
        start = datetime.combine(day, START, NY)
        if start <= now:
            nxt = day + timedelta(days=1)
            while nxt.weekday() >= 5:
                nxt += timedelta(days=1)
            return start.astimezone(timezone.utc), datetime.combine(nxt, END, NY).astimezone(timezone.utc)
    raise ValueError("no weekday in the last eight days")   # cannot happen


def levels(m15: list[dict] | None, now: datetime | None = None) -> dict:
    """ONH / ONL of the running or last overnight session. `m15` = closed 15m bars ({t = open time in UTC seconds, h, l, c}),
    oldest first; None or [] = the bars could not be read, which is NOT AVAILABLE and never a level."""
    now = now or datetime.now(timezone.utc)
    start, end = session_bounds(now)
    s, e, n = int(start.timestamp()), int(end.timestamp()), now.timestamp()
    base = {"version": VERSION, "rule": RULE, "times_are": "UTC", "session_clock": "America/New_York (summer / winter time followed)",
            "start": s, "end": e, "start_utc": _iso(s), "end_utc": _iso(e), "as_of": _iso(n)}
    closed = [k for k in (m15 or []) if k["t"] + STEP <= n]
    rows = [k for k in closed if s <= k["t"] and k["t"] + STEP <= e]
    if not rows:
        why = "the closed 15m bars could not be read" if not m15 else "no closed 15m bar of this session is stored"
        return {**base, "state": "NOT AVAILABLE", "note": f"{why} — no level is shown, and none is guessed", "complete": n >= e, "bars": 0, "levels": []}
    complete = n >= e
    hi = max(rows, key=lambda k: k["h"])
    lo = min(rows, key=lambda k: k["l"])
    after = [k for k in closed if k["t"] >= e] if complete else []

    def fate(level: float, high: bool) -> tuple[str, int | None]:
        if not complete:
            return "forming", None                           # the range is not complete: a new extreme only moves the level
        swept = None
        for k in after:
            if (k["c"] > level) if high else (k["c"] < level):
                return "broken", k["t"] + STEP                # a close beyond it, at any time after the session: broken, whatever came before
            if swept is None and ((k["h"] > level) if high else (k["l"] < level)):
                swept = k["t"] + STEP                        # the first wick beyond it; a later close beyond still makes it broken
        return ("swept", swept) if swept else ("unswept", None)

    out = []
    for name, k, high in (("ONH", hi, True), ("ONL", lo, False)):
        st, at = fate(k["h"] if high else k["l"], high)
        out.append({"name": name, "level": k["h"] if high else k["l"], "time": k["t"], "time_utc": _iso(k["t"]), "status": st,
                    "status_at": at, "status_at_utc": _iso(at) if at else None})
    late = rows[0]["t"] - s
    return {**base, "state": "OK", "complete": complete, "bars": len(rows), "first_bar_utc": _iso(rows[0]["t"]), "last_bar_close_utc": _iso(rows[-1]["t"] + STEP),
            "note": ("the range is complete: the session ended at 09:30 New York" if complete else "the range is NOT COMPLETE: the session is still running, so both levels are 'so far'")
                    + (f"; the stored bars begin {late // 60} min after the session start, so an earlier extreme would not be seen" if late > LATE_START_S else ""),
            "levels": out}
