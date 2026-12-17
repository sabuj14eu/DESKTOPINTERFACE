"""OVERNIGHT HIGH / LOW (overnight-v1): the session clock, the two levels, "not complete", swept and broken, and the missing-data words."""
from datetime import datetime, timezone

from signalmesh_terminal import overnight as on

UTC = timezone.utc
ts = lambda *a: int(datetime(*a, tzinfo=UTC).timestamp())      # noqa: E731


def bar(t, h, l, c=None, o=None):
    c = (h + l) / 2 if c is None else c
    return {"t": t, "o": c if o is None else o, "h": h, "l": l, "c": c}


def flat(t0, t1, h=101.0, l=99.0):
    return [bar(t, h, l) for t in range(t0, t1, 900)]


def test_the_session_is_new_yorks_cash_close_to_its_cash_open_in_winter_and_in_summer():
    # winter (EST = UTC-5): 16:00 New York = 21:00 UTC, 09:30 = 14:30 UTC
    s, e = on.session_bounds(datetime(2026, 12, 17, 3, 0, tzinfo=UTC))
    assert (s, e) == (datetime(2026, 12, 16, 21, 0, tzinfo=UTC), datetime(2026, 12, 17, 14, 30, tzinfo=UTC))
    # summer (EDT = UTC-4): 16:00 New York = 20:00 UTC, 09:30 = 13:30 UTC
    s, e = on.session_bounds(datetime(2026, 7, 15, 3, 0, tzinfo=UTC))
    assert (s, e) == (datetime(2026, 7, 14, 20, 0, tzinfo=UTC), datetime(2026, 7, 15, 13, 30, tzinfo=UTC))
    # during the New York day the LAST session stays (it ended at the open); at 16:00 the next one starts
    assert on.session_bounds(datetime(2026, 12, 17, 18, 0, tzinfo=UTC)) == (datetime(2026, 12, 16, 21, 0, tzinfo=UTC), datetime(2026, 12, 17, 14, 30, tzinfo=UTC))
    assert on.session_bounds(datetime(2026, 12, 17, 21, 0, tzinfo=UTC))[0] == datetime(2026, 12, 17, 21, 0, tzinfo=UTC)
    # Friday's session runs to Monday's open; on Saturday and Sunday it is still that one
    fri = (datetime(2026, 12, 18, 21, 0, tzinfo=UTC), datetime(2026, 12, 21, 14, 30, tzinfo=UTC))
    for now in (datetime(2026, 12, 19, 12, 0, tzinfo=UTC), datetime(2026, 12, 20, 23, 0, tzinfo=UTC), datetime(2026, 12, 21, 9, 0, tzinfo=UTC)):
        assert on.session_bounds(now) == fri


def test_while_the_session_runs_the_levels_are_so_far_and_nothing_is_swept():
    s = ts(2026, 12, 16, 21, 0)
    bars = flat(s - 4 * 3600, s) + flat(s, s + 6 * 3600)
    bars[-10] = bar(bars[-10]["t"], 104.5, 99.5)             # the night's high
    bars[-5] = bar(bars[-5]["t"], 100.5, 97.25)              # the night's low
    bars[3] = bar(bars[3]["t"], 200.0, 50.0)                 # before the session: must not count
    now = datetime.fromtimestamp(s + 6 * 3600 + 60, UTC)
    out = on.levels(bars, now)
    assert out["state"] == "OK" and out["version"] == "overnight-v1" and out["complete"] is False and out["bars"] == 24
    assert out["times_are"] == "UTC" and out["start_utc"] == "2026-12-16T21:00:00Z" and out["end_utc"] == "2026-12-17T14:30:00Z"
    h, l = out["levels"]
    assert (h["name"], h["level"], h["time"], h["status"], h["status_at"]) == ("ONH", 104.5, bars[-10]["t"], "forming", None)
    assert (l["name"], l["level"], l["time"], l["status"], l["status_at"]) == ("ONL", 97.25, bars[-5]["t"], "forming", None)
    assert "NOT COMPLETE" in out["note"] and "so far" in out["note"]
    # a bar that has not closed yet is not read
    open_bar = bar(s + 6 * 3600, 999.0, 1.0)
    assert on.levels(bars + [open_bar], now)["levels"][0]["level"] == 104.5


def test_after_the_open_the_range_is_complete_a_wick_sweeps_and_a_close_breaks():
    s, e = ts(2026, 12, 16, 21, 0), ts(2026, 12, 17, 14, 30)
    night = flat(s, e)
    night[20] = bar(night[20]["t"], 105.0, 100.0)
    night[40] = bar(night[40]["t"], 100.0, 96.0)
    day = flat(e, e + 2 * 3600)
    now = datetime.fromtimestamp(e + 2 * 3600 + 30, UTC)
    out = on.levels(night + day, now)
    assert out["complete"] is True and [x["status"] for x in out["levels"]] == ["unswept", "unswept"] and out["bars"] == 70
    assert out["first_bar_utc"] == "2026-12-16T21:00:00Z" and out["last_bar_close_utc"] == "2026-12-17T14:30:00Z" and "complete" in out["note"]
    day[2] = bar(day[2]["t"], 105.4, 100.0, c=104.0)         # a wick above ONH, a close back under it
    day[5] = bar(day[5]["t"], 100.0, 95.0, c=95.5)           # a close under ONL
    h, l = on.levels(night + day, now)["levels"]
    assert (h["level"], h["status"], h["status_at"]) == (105.0, "swept", day[2]["t"] + 900) and h["status_at_utc"] == on._iso(day[2]["t"] + 900)
    assert (l["level"], l["status"], l["status_at"]) == (96.0, "broken", day[5]["t"] + 900)
    # a level first taken by a wick and LATER closed through reads broken, with the closing bar's time: the word is what is true now
    day[4] = bar(day[4]["t"], 106.0, 100.0, c=105.5)
    h2 = on.levels(night + day, now)["levels"][0]
    assert (h2["status"], h2["status_at"]) == ("broken", day[4]["t"] + 900)
    day[4] = bar(day[4]["t"], 101.0, 99.0)
    assert on.levels(night + day, now)["levels"][0]["status"] == "swept"
    # the day's own bars never move the levels
    day[6] = bar(day[6]["t"], 300.0, 10.0)
    assert [x["level"] for x in on.levels(night + day, now)["levels"]] == [105.0, 96.0]


def test_missing_bars_are_said_and_no_level_is_guessed():
    now = datetime(2026, 12, 17, 3, 0, tzinfo=UTC)
    for m15 in (None, []):
        out = on.levels(m15, now)
        assert out["state"] == "NOT AVAILABLE" and out["levels"] == [] and "could not be read" in out["note"] and "none is guessed" in out["note"]
    old = flat(ts(2026, 12, 15, 0, 0), ts(2026, 12, 15, 6, 0))
    out = on.levels(old, now)
    assert out["state"] == "NOT AVAILABLE" and out["levels"] == [] and "no closed 15m bar of this session is stored" in out["note"]
    # bars that begin long after the session start: the levels are shown and the gap is said
    s = ts(2026, 12, 16, 21, 0)
    late = flat(s + 4 * 3600, s + 6 * 3600)
    out = on.levels(late, now)
    assert out["state"] == "OK" and "begin 240 min after the session start" in out["note"]


def test_the_studies_answer_carries_it_and_the_asian_levels_keep_their_own_name(client):
    d = client.get("/api/terminal/studies?symbol=GOLD&tf=15m").json()
    o = d["overnight"]
    assert o["version"] == "overnight-v1" and o["state"] in ("OK", "NOT AVAILABLE") and o["times_are"] == "UTC" and "16:00 New York" in o["rule"]
    assert {x["name"] for x in o["levels"]} <= {"ONH", "ONL"}
    k = client.get("/api/terminal/smc/key-levels?symbol=GOLD").json()["levels"]
    assert not any("ON" == str(x.get("kind"))[:2] and x.get("kind") in ("ONH", "ONL") for x in k), "the day / week / session levels are not renamed"
    assert any(str(x.get("kind")).startswith("ASIA") for x in k) or k == []
