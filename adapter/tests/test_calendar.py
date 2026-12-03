"""The economic calendar for the chart's event marks (terminal-calendar-v1 over the platform's news-calendar-v1).

The contract kept here: the feed's forecast / previous / actual strings pass through verbatim, null stays null (UNKNOWN,
never zero), a calendar that is not FRESH never lets an empty list read as "no events", a 404 is "this build has no
calendar route", and the read is a GET."""
import copy
import inspect

from signalmesh_terminal import routes
from signalmesh_terminal.providers.base import ProviderError
from signalmesh_terminal.providers.signalmesh import SignalMeshProvider

FIELDS = {"id", "title", "currency", "impact", "event_time", "epoch", "minutes_to", "forecast", "previous", "actual", "released", "affected_symbols"}


def _get(client, q="symbol=GOLD"):
    r = client.get(f"/api/terminal/calendar?{q}")
    assert r.status_code == 200
    return r.json()


def test_route_shape_and_every_event_field(client):
    d = _get(client)
    assert d["state"] == "OK" and d["platform_rule"] == "news-calendar-v1" and d["rule"].startswith("terminal-calendar-v1")
    assert d["symbol"] == "GOLD" and d["is_fixture"] is True and d["count"] == len(d["events"]) > 0
    assert set(d["calendar"]) == {"state", "age_min", "max_age_min", "last_post_at", "source"}
    assert d["calendar"]["state"] == "FRESH" and d["calendar_fresh"] is True and d["empty_means"] == "NO_EVENTS_IN_WINDOW" and d["note"] == ""
    assert "FIXTURE" in d["calendar"]["source"]
    for e in d["events"]:
        assert FIELDS <= set(e) and isinstance(e["for_symbol"], bool)
    # the fixture carries every case the screen must show
    now = max(e["epoch"] for e in d["events"] if e["released"])
    assert any(e["released"] for e in d["events"]) and any(not e["released"] for e in d["events"])
    epochs = [e["epoch"] for e in d["events"]]
    assert any(epochs.count(t) >= 2 for t in epochs), "two events at one time"
    assert any(e["forecast"] is None and not e["released"] for e in d["events"])
    assert {e["impact"] for e in d["events"]} == {"low", "medium", "high"}
    assert len({e["currency"] for e in d["events"]}) >= 5 and now


def test_feed_strings_pass_through_verbatim_and_null_stays_null(client):
    raw = routes.provider().news_calendar(168, 168)
    d = _get(client)
    by_id = {e["id"]: e for e in raw["events"]}
    assert [e["id"] for e in d["events"]] == [e["id"] for e in raw["events"]], "no row dropped, added or re-ordered"
    for e in d["events"]:
        src = by_id[e["id"]]
        for k in FIELDS - {"minutes_to"}:
            assert e[k] == src[k], k
    strings = [e[k] for e in d["events"] for k in ("forecast", "previous", "actual") if e[k] is not None]
    assert "225K" in strings and "-0.4%" in strings and "2.47T" in strings and all(isinstance(s, str) for s in strings)
    future = [e for e in d["events"] if not e["released"]]
    assert future and all(e["actual"] is None for e in future), "a future event's actual is null — not 0, not ''"
    assert any(e["forecast"] is None for e in d["events"])


def test_for_symbol_is_the_platforms_affected_symbols_and_nothing_else(client):
    gold = {e["id"]: e for e in _get(client, "symbol=gold")["events"]}
    btc = {e["id"]: e for e in _get(client, "symbol=BTC")["events"]}
    none = _get(client, "")
    assert any(e["for_symbol"] for e in gold.values()) and not all(e["for_symbol"] for e in gold.values())
    for i, e in gold.items():
        assert e["for_symbol"] == ("GOLD" in e["affected_symbols"])
        assert btc[i]["for_symbol"] is False
    assert none["symbol"] is None and all(e["for_symbol"] is None for e in none["events"])


def _with(monkeypatch, client, fn, q="symbol=GOLD"):
    routes.cache().clear()
    monkeypatch.setattr(routes.provider(), "news_calendar", fn)
    return _get(client, q)


def test_stale_empty_unknown_calendar_never_reads_as_no_events(client, monkeypatch):
    real = routes.provider().news_calendar(168, 168)
    for state in ("STALE", "EMPTY", "UNKNOWN"):
        raw = copy.deepcopy(real)
        raw["calendar"]["state"] = state
        d = _with(monkeypatch, client, lambda b, a, raw=raw: raw)
        assert d["state"] == "OK" and d["calendar"]["state"] == state and d["calendar_fresh"] is False and d["empty_means"] == "UNKNOWN"
        assert d["note"] == f"calendar {state} — list may be incomplete" and d["count"] == len(real["events"])
        raw = {**copy.deepcopy(raw), "events": [], "count": 0}
        d = _with(monkeypatch, client, lambda b, a, raw=raw: raw)
        assert d["events"] == [] and d["empty_means"] == "UNKNOWN" and "an empty list is UNKNOWN" in d["note"]
    # a calendar block the platform did not send is UNKNOWN, never assumed fresh
    raw = {k: v for k, v in real.items() if k != "calendar"}
    d = _with(monkeypatch, client, lambda b, a: raw)
    assert d["calendar"]["state"] == "UNKNOWN" and d["calendar_fresh"] is False and d["empty_means"] == "UNKNOWN"
    # FRESH and empty is the one case that may read "no events in this window"
    raw = {**copy.deepcopy(real), "events": [], "count": 0}
    d = _with(monkeypatch, client, lambda b, a: raw)
    assert d["calendar_fresh"] is True and d["empty_means"] == "NO_EVENTS_IN_WINDOW" and d["note"] == ""


def test_404_is_a_platform_without_the_route_and_other_failures_are_not_read(client, monkeypatch):
    def gone(b, a):
        raise ProviderError("SignalMesh answered 404 for /api/v1/news/calendar: Not Found", state="ERROR", status=404)
    d = _with(monkeypatch, client, gone)
    assert d["state"] == "NOT_BUILT" and d["note"].startswith("this SignalMesh build has no calendar route")
    assert d["events"] == [] and d["empty_means"] == "UNKNOWN" and d["calendar"]["state"] == "UNKNOWN" and d["calendar_fresh"] is False

    def down(b, a):
        raise ProviderError("SignalMesh unreachable: ConnectError", state="DOWN")
    d = _with(monkeypatch, client, down)
    assert d["state"] == "NOT_READ" and d["note"].startswith("NOT READ") and d["events"] == [] and d["empty_means"] == "UNKNOWN"
    d = _with(monkeypatch, client, lambda b, a: ["not", "an", "object"])
    assert d["state"] == "NOT_READ" and d["empty_means"] == "UNKNOWN"


def test_window_is_clamped_to_the_platforms_cap_and_one_read_serves_every_symbol(client, monkeypatch):
    real = routes.provider().news_calendar
    seen = []

    def spy(b, a):
        seen.append((b, a))
        return real(b, a)
    d = _with(monkeypatch, client, spy, "symbol=GOLD&hours_back=9999&hours_ahead=9999")
    assert seen == [(336, 336)] and d["hours_back"] == 336 and d["hours_ahead"] == 336
    _get(client, "symbol=BTC&hours_back=9999&hours_ahead=9999")
    _get(client, "symbol=SILVER&hours_back=336&hours_ahead=336")
    assert seen == [(336, 336)], "the cache key has no symbol: for_symbol is worked out after the cache"
    assert routes.CALENDAR_TTL_S == 180.0


def test_a_full_page_from_the_platform_is_flagged_as_possibly_cut(client, monkeypatch):
    real = routes.provider().news_calendar(168, 168)
    raw = {**real, "events": [dict(real["events"][0], id=i) for i in range(routes.CALENDAR_ROW_CAP)]}
    assert _with(monkeypatch, client, lambda b, a: raw)["maybe_truncated"] is True
    assert _with(monkeypatch, client, lambda b, a: real)["maybe_truncated"] is False


def test_the_production_read_is_a_get_of_the_calendar_route():
    src = inspect.getsource(SignalMeshProvider.news_calendar)
    assert 'self._get("/api/v1/news/calendar"' in src and "impact" not in src.split('"""')[2]
    calls = []
    p = SignalMeshProvider("http://platform.invalid", "k")
    p._get = lambda path, params=None: calls.append((path, params)) or {}
    p.news_calendar(24, 72)
    assert calls == [("/api/v1/news/calendar", {"hours_back": 24, "hours_ahead": 72})]


# ------------------------------------------------------------------ does this feed send an actual at all? counted, never assumed
def _rows(real, n_released, n_with_actual, n_future=2):
    """`n_released` rows an hour or more in the past (the first `n_with_actual` carry an actual), `n_future` rows ahead."""
    import time
    now = int(time.time())
    row = real["events"][0]
    out = [dict(row, id=i, epoch=now - 3600 * (i + 1), released=True, actual=("1.%d%%" % i if i < n_with_actual else None)) for i in range(n_released)]
    return out + [dict(row, id=900 + i, epoch=now + 3600 * (i + 1), released=False, actual=None) for i in range(n_future)]


def test_actual_coverage_is_counted_some_none_unknown(client, monkeypatch):
    real = routes.provider().news_calendar(168, 168)
    # SOME: one released event with an actual is enough, however many have none
    d = _with(monkeypatch, client, lambda b, a: {**real, "events": _rows(real, 9, 1)})
    assert (d["actual_coverage"], d["actuals_seen"], d["released_count"]) == ("SOME", 1, 9)
    # NONE: five or more released events and not one actual
    d = _with(monkeypatch, client, lambda b, a: {**real, "events": _rows(real, 5, 0)})
    assert (d["actual_coverage"], d["actuals_seen"], d["released_count"]) == ("NONE", 0, 5)
    d = _with(monkeypatch, client, lambda b, a: {**real, "events": _rows(real, 40, 0)})
    assert (d["actual_coverage"], d["actuals_seen"], d["released_count"]) == ("NONE", 0, 40)
    # UNKNOWN: fewer than five released events is too few to say — never NONE, never assumed
    for n in (0, 1, 4):
        d = _with(monkeypatch, client, lambda b, a, n=n: {**real, "events": _rows(real, n, 0)})
        assert (d["actual_coverage"], d["actuals_seen"], d["released_count"]) == ("UNKNOWN", 0, n), n
    assert routes.CALENDAR_ACTUALS_MIN_RELEASED == 5 and "never assumed" in d["actual_coverage_rule"]


def test_actual_coverage_counts_only_released_events_and_only_real_values(client, monkeypatch):
    real = routes.provider().news_calendar(168, 168)
    rows = _rows(real, 6, 0, n_future=3)
    rows[0]["actual"] = ""            # an empty string is not a value
    rows[1]["actual"] = "   "
    rows[-1]["actual"] = "9.9%"       # a FUTURE row carrying a value is not a released actual
    d = _with(monkeypatch, client, lambda b, a: {**real, "events": rows})
    assert (d["actual_coverage"], d["actuals_seen"], d["released_count"]) == ("NONE", 0, 6)
    rows[2]["actual"] = "0"           # a real zero from the feed IS a value
    d = _with(monkeypatch, client, lambda b, a: {**real, "events": rows})
    assert (d["actual_coverage"], d["actuals_seen"]) == ("SOME", 1)
    # a row with no usable time counts as released only when the platform itself says so
    odd = [dict(r, epoch=None) for r in _rows(real, 5, 0, n_future=2)]
    d = _with(monkeypatch, client, lambda b, a: {**real, "events": odd})
    assert d["released_count"] == 5 and d["actual_coverage"] == "NONE"
    # nothing is filled in: every actual in the answer is the platform's own value
    assert [e["actual"] for e in d["events"]] == [e["actual"] for e in odd]


def test_actual_coverage_on_the_fixture_and_when_the_calendar_was_not_read(client, monkeypatch):
    d = _get(client)
    released = [e for e in d["events"] if e["released"]]
    assert d["released_count"] == len(released) and d["actuals_seen"] == sum(1 for e in released if e["actual"] not in (None, ""))
    assert d["actual_coverage"] == ("SOME" if d["actuals_seen"] else "NONE" if d["released_count"] >= 5 else "UNKNOWN")

    def down(b, a):
        raise ProviderError("SignalMesh unreachable: ConnectError", state="DOWN")
    d = _with(monkeypatch, client, down)
    assert (d["actual_coverage"], d["actuals_seen"], d["released_count"]) == ("UNKNOWN", 0, 0)


# ---- MT5 actuals (platform: mt5-calendar-v1, NEW keys only) ----------------------------------------------------------------

MT5_ROW = {"source": "mt5", "mt5_value_id": "9001", "title": "CPI m/m", "mt5_event_name": "CPI m/m", "currency": "USD", "impact": "high",
           "event_time": "2026-12-04T13:30:00+00:00", "epoch": 1796391000, "actual": "3.2", "forecast": "3.0", "previous": "2.9", "revised_previous": None,
           "actual_state": "RECEIVED", "unit": "PERCENT", "multiplier": "NONE", "clock_status": "AGREE", "received_at": "2026-12-04T13:31:00+00:00", "age_s": 60}
MT5_BLOCK = {"rule": "mt5-calendar-v1", "source": "mt5", "state": "FRESH", "last_push_at": "2026-12-04T13:35:00+00:00", "last_push_age_min": 2,
             "max_age_min": 30, "values_in_window": 2, "matched": 1, "unmatched": 1, "unverified_clock_in_last_push": 0, "note": "x", "fault": ""}


def test_mt5_keys_pass_through_untouched_and_the_feeds_actual_is_not_filled(client, monkeypatch):
    real = routes.provider().news_calendar(168, 168)
    rows = [dict(real["events"][0], actual=None, mt5_actual=MT5_ROW)] + real["events"][1:]
    raw = {**real, "events": rows, "mt5": MT5_BLOCK, "mt5_events": [dict(MT5_ROW, mt5_value_id="9002", title="Nonfarm Payrolls")]}
    d = _with(monkeypatch, client, lambda b, a: raw)
    assert d["events"][0]["mt5_actual"] == MT5_ROW and d["events"][0]["actual"] is None, "the feed's own actual is never filled in from MT5"
    assert d["mt5"] == MT5_BLOCK and d["mt5_events"][0]["title"] == "Nonfarm Payrolls"
    assert d["actual_coverage"] in ("SOME", "NONE", "UNKNOWN")                       # still counted from the FEED's own actuals only


def test_an_older_platform_without_the_mt5_keys_gives_none_and_an_empty_list(client, monkeypatch):
    real = routes.provider().news_calendar(168, 168)
    assert "mt5" not in real
    d = _with(monkeypatch, client, lambda b, a: real)
    assert d["mt5"] is None and d["mt5_events"] == []
    assert not any("mt5_actual" in e for e in d["events"])


def test_malformed_mt5_keys_are_dropped_not_passed_on(client, monkeypatch):
    real = routes.provider().news_calendar(168, 168)
    d = _with(monkeypatch, client, lambda b, a: {**real, "mt5": "nope", "mt5_events": {"a": 1}})
    assert d["mt5"] is None and d["mt5_events"] == []
