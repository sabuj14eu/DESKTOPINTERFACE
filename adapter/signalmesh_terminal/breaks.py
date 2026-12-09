"""usual-break-v1 — is THIS quarter-hour a time when this instrument usually has no bar? (9 Dec 2026)

Asked by Shyam on 8 Dec 2026, with a picture of the chart's "NO NEW BAR for 11m — SILVER" banner at 22:10 UTC:
"please remove this because market close or weekend". Silver was in its nightly break (22:00–23:00 UTC at this
broker). SignalMesh's market clock knows only the WEEK (Fri 22:00 to Sun 22:00 UTC), so it said "open" and the
banner spoke about a market that was simply shut for its hour.

The terminal holds no session calendar and invents none. It looks at the instrument's OWN stored 15-minute bars:

    USUAL_BREAK   on each of the last 3 trading days this same quarter-hour (UTC) has no bar
    NOT_A_BREAK   on at least one of those 3 days it has one
    UNKNOWN       fewer than 3 trading days can be read

A "trading day" for one quarter-hour is a day with a stored 15m bar within the 12 hours BEFORE it and another within
the 12 hours AFTER it (so the weekend is skipped, not counted as a break). Read from at most the last 7 days. It is a DISPLAY rule for one banner: nothing is traded,
scored or hidden from the journal by it. Known limit, stated on purpose: a feed that fails at the same quarter-hour
three trading days running looks like a break here; and for three days after a clock change the hour moves late."""
from __future__ import annotations

RULE = "usual-break-v1"
SLOT_S = 900
DAY_S = 86400
DAYS_NEEDED = 3          # this many trading days must agree
DAYS_BACK = 7            # looked for in at most this many days
NEAR_S = 12 * 3600       # a day counts as a trading day for the slot when it has a bar this near on BOTH sides


def usual_break(bar_times: list[int], now: float) -> dict:
    """`bar_times`: OPEN times (epoch seconds, UTC) of stored closed 15m bars. `now`: epoch seconds."""
    slot = int(now // SLOT_S) * SLOT_S
    out = {"rule": RULE, "state": "UNKNOWN", "slot_utc": _hm(slot), "days_read": 0, "days_without_bar": 0, "days_needed": DAYS_NEEDED,
           "why": ""}
    times = sorted(int(t) for t in bar_times if t is not None)
    if not times:
        out["why"] = "no stored 15m bars to read"
        return out
    have = set(times)
    read = without = 0
    for k in range(1, DAYS_BACK + 1):
        t = slot - k * DAY_S
        if t - NEAR_S < times[0]:
            break                                            # the stored series does not reach this day's morning
        if not (any(t - NEAR_S <= x < t for x in times) and any(t < x <= t + NEAR_S for x in times)):
            continue                                         # no bar on BOTH sides of it: the weekend, not a break inside a trading day
        read += 1
        if t not in have:
            without += 1
        if read == DAYS_NEEDED:
            break
    out["days_read"], out["days_without_bar"] = read, without
    if read < DAYS_NEEDED:
        out["why"] = f"only {read} trading day(s) of 15m bars reach back to this quarter-hour — {DAYS_NEEDED} are needed"
    elif without == DAYS_NEEDED:
        out["state"] = "USUAL_BREAK"
        out["why"] = f"no 15m bar opens at {out['slot_utc']} UTC on any of the last {DAYS_NEEDED} trading days — this instrument's usual break"
    else:
        out["state"] = "NOT_A_BREAK"
        out["why"] = f"a 15m bar opens at {out['slot_utc']} UTC on {DAYS_NEEDED - without} of the last {DAYS_NEEDED} trading days"
    return out


def _hm(t: int) -> str:
    return f"{(t % DAY_S) // 3600:02d}:{(t % 3600) // 60:02d}"
