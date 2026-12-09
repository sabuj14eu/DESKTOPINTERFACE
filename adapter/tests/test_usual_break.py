"""usual-break-v1: the chart's NO NEW BAR banner is silent in an instrument's own nightly break (asked by Shyam, 8 Dec 2026)."""
from datetime import datetime, timezone

from signalmesh_terminal.breaks import usual_break


def ts(y, mo, d, h, mi=0):
    return int(datetime(y, mo, d, h, mi, tzinfo=timezone.utc).timestamp())


def metal_week(until, lost=()):
    """15m bars like a metal at this broker: Sun 23:00 → Fri 22:00 UTC, shut 22:00–23:00 every night. `lost` = bars removed."""
    out, t = [], ts(2026, 11, 29, 23)                       # a Sunday
    while t < until:
        d = datetime.fromtimestamp(t, timezone.utc)
        wd, h = d.weekday(), d.hour                         # Mon=0 … Sun=6
        shut = h == 22 or (wd == 4 and h >= 22) or wd == 5 or (wd == 6 and h < 23)
        if not shut and t not in lost:
            out.append(t)
        t += 900
    return out


def test_the_nightly_break_is_a_usual_break():
    now = ts(2026, 12, 8, 22, 10)                           # Tuesday 22:10 UTC — the picture Shyam sent
    r = usual_break(metal_week(ts(2026, 12, 8, 22)), now)
    assert r["state"] == "USUAL_BREAK" and r["slot_utc"] == "22:00" and r["days_read"] == 3 and r["days_without_bar"] == 3, r


def test_the_middle_of_the_session_is_not_a_break_even_when_the_feed_is_dead_now():
    now = ts(2026, 12, 8, 10, 40)                           # the outage shape of 8 Dec: no bar since 09:53
    r = usual_break(metal_week(ts(2026, 12, 8, 9, 45)), now)
    assert r["state"] == "NOT_A_BREAK" and r["days_without_bar"] == 0, r


def test_a_weekend_day_is_skipped_not_counted():
    now = ts(2026, 12, 7, 22, 20)                           # Monday night: Sunday and Saturday lie behind it
    r = usual_break(metal_week(ts(2026, 12, 7, 22)), now)
    assert r["state"] == "USUAL_BREAK" and r["days_read"] == 3, r


def test_one_lost_bar_yesterday_does_not_make_a_break():
    now = ts(2026, 12, 8, 14, 5)
    r = usual_break(metal_week(ts(2026, 12, 8, 14), lost={ts(2026, 12, 7, 14)}), now)
    assert r["state"] == "NOT_A_BREAK" and r["days_without_bar"] == 1, r


def test_too_little_history_is_unknown_never_a_break():
    now = ts(2026, 12, 8, 22, 10)
    short = [t for t in metal_week(ts(2026, 12, 8, 22)) if t >= ts(2026, 12, 7, 12)]
    r = usual_break(short, now)
    assert r["state"] == "UNKNOWN" and "needed" in r["why"], r
    assert usual_break([], now)["state"] == "UNKNOWN"


def test_a_market_that_never_shuts_has_no_break():
    now = ts(2026, 12, 8, 22, 10)
    crypto = list(range(ts(2026, 12, 1, 0), ts(2026, 12, 8, 22), 900))
    assert usual_break(crypto, now)["state"] == "NOT_A_BREAK"


def test_the_chart_series_carries_the_verdict_and_health_carries_the_request_count(client):
    c = client
    ub = c.get("/api/terminal/candles?symbol=GOLD&tf=15m&n=50").json()["usual_break"]
    assert ub["rule"] == "usual-break-v1" and ub["state"] in ("USUAL_BREAK", "NOT_A_BREAK", "UNKNOWN") and ub["days_needed"] == 3
    a = c.get("/api/terminal/health").json()["adapter"]
    assert a["upstream_requests"]["state"] == "NOT MEASURED"                  # the fixture provider asks nobody — said, not shown as 0
    assert {"shared", "in_flight", "wait_timeouts"} <= set(a["cache"])
