"""us-index-open-v1 — the US index study (US100 / US30 / US500 only). Every bar here is MADE UP for the test."""
from datetime import datetime, timezone

import pytest

from signalmesh_terminal import routes, strategies as st, telegram as tg
from signalmesh_terminal.journal import score, validate

H = 3600
WINTER = datetime(2026, 12, 9, tzinfo=timezone.utc)        # a Wednesday; New York opens 14:30 UTC
SUMMER = datetime(2026, 7, 8, tzinfo=timezone.utc)         # a Wednesday; New York opens 13:30 UTC


def bar(t, o, h, l, c):
    return {"t": int(t), "o": float(o), "h": float(h), "l": float(l), "c": float(c)}


def day15(day=WINTER, open_utc=14.5, after=None, k=1.0, flip=False):
    """Three days of flat 15m bars at 100, then the opening range 98-105 and what `after` says (a list of o, h, l, c)."""
    t0 = int(day.timestamp() + open_utc * H)
    rows = [bar(t, 100, 101, 99, 100) for t in range(t0 - 3 * 86400, t0, 900)]
    shape = [(100, 104, 98, 102), (102, 105, 99, 103)] + list(after if after is not None else CALL)
    rows += [bar(t0 + 900 * i, *x) for i, x in enumerate(shape)]
    if flip:                                                # the mirror image around 100: a SELL day
        rows = [bar(r["t"], 200 - r["o"], 200 - r["l"], 200 - r["h"], 200 - r["c"]) for r in rows]
    return [bar(r["t"], r["o"] * k, r["h"] * k, r["l"] * k, r["c"] * k) for r in rows], t0


INSIDE = (103, 104.5, 102, 104)
BREAK = (104, 108.2, 103.8, 108)
HOLD = (108, 109, 107, 108.5)
RETEST = (106, 107.4, 105.2, 107.2)
CALL = [INSIDE, BREAK, HOLD, RETEST]


def hours(t_end, up=True, n=140):
    """Closed 1h bars ending at t_end: a rising (falling) saw, so swing highs and lows both rise (fall)."""
    out = []
    for i in range(n):
        c = 60 + 0.25 * i + (2.0 if i % 10 < 7 else -2.0) * ((i % 10) / 7 if i % 10 < 7 else 1)
        c = c if up else 200 - c
        out.append(bar(t_end - (n - i) * H, c, c + 0.3, c - 0.3, c))
    return out


def days(t0, high=130.0, low=70.0):
    d0 = int(t0 // 86400 * 86400)
    return [bar(d0 - 86400 * i, 100, high, low, 100) for i in (3, 2, 1)]


def run(after=None, *, peers=None, flip=False, up=True, high=130.0, low=70.0, day=WINTER, open_utc=14.5):
    b, t0 = day15(day, open_utc, after, flip=flip)
    if peers is None:
        peers = {"US30": day15(day, open_utc, after, k=10, flip=flip)[0], "US500": day15(day, open_utc, after, k=2, flip=flip)[0]}
    ctx = {"1h": hours(t0 + 1800, up), "1d": days(t0, high, low), "peers": peers}
    return st.us_index_open(b, 900, ctx), b, t0, ctx


def test_a_buy_call_is_made_on_the_retest_bar_with_the_levels_the_rule_says():
    out, b, t0, _ = run()
    assert len(out) == 1
    x = out[0]
    i = next(n for n, k in enumerate(b) if k["t"] == t0 + 5 * 900)
    a = st.atr(b)[i]
    assert (x["side"], x["entry_mode"], x["made_bar"], x["made_price"]) == ("LONG", "at_close", t0 + 5 * 900, 107.2)
    assert x["zone_low"] == x["zone_high"] == 107.2
    assert x["sl"] == pytest.approx(98 - 0.1 * a)
    risk = 107.2 - x["sl"]
    assert x["tp1"] == pytest.approx(107.2 + risk)                    # TP1 is 1R, never less
    assert x["tp2"] == 130.0 and x["detail"]["tp2_is"] == "previous day"   # yesterday's high lies between 1.5R and 3R
    assert x["detail"]["agree"] == 3 and x["detail"]["trend_1h"] == "UP" and (x["detail"]["range_low"], x["detail"]["range_high"]) == (98.0, 105.0)
    assert x["horizon_bars"] == (t0 + 23400 - (x["made_bar"] + 900)) // 900     # it expires at 16:00 New York
    assert "3 of 3 indices agree" in x["name"]


def test_the_mirror_day_is_a_sell_call():
    out, *_ = run(flip=True, up=False)
    assert len(out) == 1 and out[0]["side"] == "SHORT" and out[0]["made_price"] == pytest.approx(92.8)
    assert out[0]["sl"] > 102 and out[0]["tp1"] < 92.8 and out[0]["tp2"] == 70.0


def test_no_call_against_the_1h_trend_or_without_one():
    assert run(up=False)[0] == []                                      # the break is up, the 1h trend is down
    b, t0 = day15()
    flat = [bar(t0 + 1800 - (140 - i) * H, 100, 100.3, 99.7, 100) for i in range(140)]
    assert st.us_index_open(b, 900, {"1h": flat, "1d": days(t0), "peers": run()[3]["peers"]}) == []
    assert st._idx_trend(hours(0)[-120:]) == "UP" and st._idx_trend(hours(0, up=False)[-120:]) == "DOWN" and st._idx_trend(flat[-120:]) is None


@pytest.mark.parametrize("after, why", [
    ([INSIDE, (104, 108.2, 103.8, 104.9), HOLD, RETEST], "a wick above the range is not a breakout: the bar closed inside"),
    ([INSIDE, (107.9, 109.5, 103.8, 108), HOLD, RETEST], "the breakout bar's body is under half of the bar"),
    ([INSIDE, BREAK, HOLD, (108.5, 110, 108, 109.5), (109.5, 111, 109, 110.5)], "price ran away and never came back to the range"),
    ([INSIDE, BREAK, (108, 108.5, 104, 104.5), RETEST], "a close back inside the range ends the day"),
    ([INSIDE, BREAK, HOLD, (107.4, 107.6, 105.2, 107.2)], "the bar that came back did not close up"),
    ([(103, 103.5, 97, 97.5), BREAK, HOLD, RETEST], "the first close outside was below the range: no direction today"),
])
def test_no_call_when_a_condition_is_missing(after, why):
    assert run(after)[0] == [], why


def test_the_other_indices_decide_whether_the_call_is_made():
    quiet = [INSIDE, INSIDE, INSIDE, INSIDE]
    against = [INSIDE, (103, 103.5, 96, 97), (97, 98, 96, 97), (97, 98, 96, 97)]
    p = lambda after, k: day15(after=after, k=k)[0]                                      # noqa: E731
    assert run(peers={"US30": p(quiet, 10), "US500": p(quiet, 2)})[0] == []               # nobody agrees: 1 of 3
    two = run(peers={"US30": p(None, 10), "US500": p(quiet, 2)})[0]
    assert len(two) == 1 and two[0]["detail"]["agree"] == 2 and two[0]["detail"]["peers"] == {"US30": "AGREE", "US500": "INSIDE"}
    assert run(peers={"US30": p(None, 10), "US500": p(against, 2)})[0] == []              # one broke the other way: no call
    late = p(None, 2)[:-1]                                                                # US500's bar of that quarter-hour has not arrived
    assert run(peers={"US30": p(None, 10), "US500": late})[0] == []                       # unknown is not agreement
    assert run(peers={"US30": p(None, 10)})[0] == []                                      # one of the two series is not there at all


def test_the_previous_day_decides_tp2_and_can_refuse_the_call():
    assert run(high=110.0)[0] == []                                    # yesterday's high lies before 1R: not enough room
    far = run(high=200.0)[0][0]
    assert far["detail"]["tp2_is"] == "2R" and far["tp2"] == pytest.approx(107.2 + 2 * (107.2 - far["sl"]))
    behind = run(high=104.0)[0][0]                                     # already above yesterday's high: nothing in the way
    assert behind["detail"]["tp2_is"] == "2R"


def test_new_york_summer_time_moves_the_range_an_hour_earlier_in_utc():
    out, _, t0, _ = run(day=SUMMER, open_utc=13.5)
    assert len(out) == 1 and datetime.fromtimestamp(out[0]["made_bar"], timezone.utc).strftime("%H:%M") == "14:45"
    assert run(day=SUMMER, open_utc=14.5)[0] == []                     # the same shape an hour late is not the New York open in July
    assert run(day=WINTER, open_utc=13.5)[0] == []


def test_it_does_not_look_ahead_and_does_not_depend_on_where_the_loaded_bars_start():
    out, b, t0, ctx = run()
    made = out[0]["made_bar"]
    cut = lambda rows, t: [k for k in rows if k["t"] <= t]                               # noqa: E731
    at = lambda t: st.us_index_open(cut(b, t), 900, {**ctx, "peers": {s: cut(r, t) for s, r in ctx["peers"].items()}})     # noqa: E731
    assert at(made) == out and at(made - 900) == []                    # the call exists from its own bar, not before
    later = b + [bar(made + 900 * i, 107, 108, 106.5, 107.5) for i in (1, 2, 3)]
    assert st.us_index_open(later, 900, ctx) == out                    # later bars change nothing, and there is one call a day
    assert st.us_index_open(b[100:], 900, ctx) == out                  # a later start of the window: the same call, to the last digit
    assert st.us_index_open(b, 3600, ctx) == []                        # 15m bars only


def test_the_journal_module_records_it_for_the_three_indices_only():
    out, b, t0, ctx = run()
    series = {("US100", "15m"): b, ("US100", "1h"): ctx["1h"], ("US100", "1d"): ctx["1d"], ("US30", "15m"): ctx["peers"]["US30"], ("US500", "15m"): ctx["peers"]["US500"]}
    get = lambda s, tf: series[(s, tf)]                                                   # noqa: E731
    m = next(x for x in st.modules() if x.name == "us-index-open")
    assert m.timeframes == ("15m",) and m.method_version == "us-index-open-v1"
    got = m.forecasts("US100", "15m", b, get)
    assert len(got) == 1 and m.forecasts("GOLD", "15m", b, get) == []
    f = validate({**got[0], "symbol": "US100", "timeframe": "15m", "module": m.name, "method_version": m.method_version})
    assert [e["event"] for e in score(f, b)][:1] == ["ENTRY"]          # entered at its own bar's close
    del series[("US500", "15m")]
    assert m.forecasts("US100", "15m", b, get) == []                   # an index that is not stored: no call, never a guess
    shown = st.analyse("us-index-open", "US100", "15m", b, ctx)
    assert shown["state"] == "OK" and shown["plans"][0]["word"] == "BUY at close"
    assert st.analyse("us-index-open", "GOLD", "15m", b, ctx)["note"] == "this study is for US100, US30, US500 only"
    assert st.analyse("us-index-open", "US100", "1h", b, ctx)["state"] == "NOT_AVAILABLE"
    assert st.analyse("us-index-open", "US100", "15m", b, {**ctx, "peers": {}})["state"] == "NOT_AVAILABLE"
    quiet = st.analyse("us-index-open", "US100", "15m", run([INSIDE] * 4)[1], ctx)
    assert quiet["state"] == "NONE" and quiet["note"].startswith("no call in the loaded bars — ")
    assert quiet["note"].endswith("12-09: so far: no 15m bar closed outside the 09:30-10:00 range")      # the loaded bars end before 12:30 New York
    assert quiet["days"][-1] == {"day": "2026-12-09", "result": "so far: no 15m bar closed outside the 09:30-10:00 range"}
    assert shown["days"][-1]["result"] == "CALL BUY at 16:00 UTC, 3 of 3 indices agree" and "days" not in st.analyse("smc-ob", "US100", "15m", b, ctx)
    assert "smc" not in st.STUDIES["us-index-open"]["rule"].lower()    # it is not a Smart Money study and reads none


def said(after=None, **kw):
    """What the study says about the test day, and that asking for the words changes no call."""
    out, b, t0, ctx = run(after, **kw)
    why: dict = {}
    assert st.us_index_open(b, 900, ctx, why) == out
    return why["2026-12-09"]


def test_it_says_for_each_session_what_happened_and_what_was_missing():
    quiet = [INSIDE, INSIDE, INSIDE, INSIDE]
    p = lambda after, k: day15(after=after, k=k)[0]                                      # noqa: E731
    assert said() == "CALL BUY at 16:00 UTC, 3 of 3 indices agree"
    assert said(up=False) == "broke up at 15:30 UTC, but the 1h trend was DOWN"
    assert said([INSIDE, (107.9, 109.5, 103.8, 108)]).startswith("so far: closed above the range at 15:30 UTC, but no bar closed out strongly")
    assert said([INSIDE, BREAK, (108, 108.5, 104, 104.5), RETEST]) == "broke up at 15:30 UTC, then closed back inside the range at 15:45 UTC: the breakout failed"
    assert said([INSIDE, BREAK, HOLD, (108.5, 110, 108, 109.5)]) == "so far: broke up at 15:30 UTC with the 1h trend; no bar came back to the range edge and held"
    assert said([(103, 103.5, 97, 97.5), BREAK]) == "broke down at 15:15 UTC, but the 1h trend was UP"
    assert said([(99, 103.5, 97, 97.9), BREAK]) == "closed outside BOTH sides of the range: no direction"       # a weak close below, then a close above
    assert said(peers={"US30": p(quiet, 10), "US500": p(quiet, 2)}) == "so far: broke up and the retest held at 16:00 UTC, but no other index had closed beyond its own range (US30 INSIDE, US500 INSIDE)"
    assert "unknown is not agreement" in said(peers={"US30": p(None, 10), "US500": p(None, 2)[:-1]})
    assert said(high=110.0) == "so far: broke up and the retest held at 16:00 UTC with 3 of 3 agreeing, but yesterday's high lay before 1R: not enough room"
    late = quiet + [INSIDE] * 12                                                          # past 12:30 New York with nothing outside the range
    assert said(late) == "no 15m bar closed outside the 09:30-10:00 range by 12:30 New York"
    out, b, t0, ctx = run()
    gone = [k for k in b if k["t"] != t0 + 900]                                            # the 09:45 bar is not stored
    why: dict = {}
    assert st.us_index_open(gone, 900, ctx, why) == [] and "not both stored" in why["2026-12-09"]


class S:
    telegram_bot_token, telegram_chat_id, telegram_v18_population, telegram_v18_kinds = "t", "c", "v18.12", "PULLBACK"
    telegram_journal_modules, telegram_journal_timeframes, telegram_journal_symbol_timeframes = "zigzag-pullback,smc-ob", "smc-ob:1h", ""
    telegram_index_open = True


def test_the_telegram_message_names_the_range_the_agreement_and_the_news():
    out, b, t0, ctx = run()
    f = {**st._forecast(out[0]), "symbol": "US100", "timeframe": "15m", "module": "us-index-open"}
    text = tg.journal_text(f, out[0]["made_bar"] + 900 + 60, None, ["US high-impact news today: none listed"])
    lines = text.split("\n")
    assert lines[0] == "<b>US100</b> 15m · US Index Open · BUY"
    assert "Entry 107.2" in lines[1] and "SL " in lines[2] and "TP1 " in lines[2] and "TP2 130.0" in lines[2]
    assert lines[3] == "New York range 98.0 – 105.0 · 3 of 3 indices agree · 1h trend UP"
    assert lines[4] == "US high-impact news today: none listed"
    assert "New York range" not in tg.journal_text({**f, "module": "smc-ob"}, out[0]["made_bar"] + 960)      # no other module gets these lines
    n = tg.from_settings(S)
    assert n.journal_modules == ("zigzag-pullback", "smc-ob", "us-index-open")
    assert n._news(f) == [] and n._news({"module": "smc-ob"}) == []    # no calendar connected: no line, and never for another module
    n.news_context = lambda: (_ for _ in ()).throw(RuntimeError("down"))
    assert "NOT AVAILABLE" in n._news(f)[0]                             # a failed read never costs the message and never reads as "no news"
    S2 = type("S2", (S,), {"telegram_index_open": False})
    assert "us-index-open" not in tg.from_settings(S2).journal_modules


def test_the_news_line_is_the_calendars_high_impact_usd_events_of_the_new_york_day(monkeypatch):
    now = datetime(2026, 12, 9, 15, 50, tzinfo=timezone.utc).timestamp()
    ev = lambda h, m, title, ccy="USD", impact="high": {"epoch": int(datetime(2026, 12, 9, h, m, tzinfo=timezone.utc).timestamp()), "title": title, "currency": ccy, "impact": impact}     # noqa: E731
    cal = {"calendar": {"state": "FRESH"}, "events": [ev(13, 30, "CPI m/m"), ev(19, 0, "FOMC Statement"), ev(15, 0, "Crude Oil Inventories", impact="medium"),
                                                     ev(12, 45, "ECB Rate", ccy="EUR"), ev(23, 0, "Late speech")]}
    monkeypatch.setattr(routes, "_calendar_raw", lambda back, ahead: {"ok": True, "raw": cal})
    assert routes.us_news_today(now) == "US high-impact news today: CPI m/m 13:30 UTC (out) · FOMC Statement 19:00 UTC"
    cal["events"] = [e for e in cal["events"] if e["currency"] != "USD" or e["impact"] != "high"]
    assert routes.us_news_today(now) == "US high-impact news today: none listed"
    cal["calendar"]["state"] = "STALE"
    assert routes.us_news_today(now).startswith("US news today: NOT AVAILABLE (calendar STALE)")
    monkeypatch.setattr(routes, "_calendar_raw", lambda back, ahead: {"ok": False})
    assert "NOT AVAILABLE" in routes.us_news_today(now)


def test_every_check_that_lists_the_recorded_studies_by_name_knows_every_one_of_them():
    """2.37.0 added a recorded study and the box's own acceptance (scripts/verify_parity.py, which no test here runs) still held
    the old list: one FAIL on the box, found only after the update. Each such list must name every strategy module the recorder runs."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    names = {m.name for m in st.modules()}
    assert "us-index-open" in names and len(names) == len(st.STUDIES)
    lists = [ln for f in ("scripts/verify_parity.py", "web/e2e/workspace.mjs") for ln in (root / f).read_text().splitlines() if "zigzag-pullback" in ln and "v1813-smart-scalp" in ln and "smc-ob" in ln]
    assert len(lists) == 4
    for ln in lists:
        assert not [n for n in sorted(names) if n not in ln], ln[:90]
