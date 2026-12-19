"""sweep-ifvg-v1 — Strategy 7, the liquidity sweep and the inverted fair value gap (US100 / US30 / US500 only, 1m and 5m).
Every bar here is MADE UP for the test."""
from datetime import datetime, timezone

import pytest

from signalmesh_terminal import strategies as st, telegram as tg
from signalmesh_terminal.journal import score, validate

H = 3600
WINTER = datetime(2026, 12, 9, tzinfo=timezone.utc)        # a Wednesday; New York opens 14:30 UTC
SUMMER = datetime(2026, 7, 8, tzinfo=timezone.utc)         # a Wednesday; New York opens 13:30 UTC

# the leg up from the open, the sweep of the swing high at 103, and the close through the leg's gap (100.6 – 101.4)
LEG = [(100, 100.6, 99.8, 100.5), (100.5, 102.0, 100.4, 101.9), (101.9, 102.6, 101.4, 102.4)]
SWEEP = (102.4, 103.6, 102.2, 102.6)
DRIFT = (102.6, 102.7, 101.8, 102.0)
INVERT = (102.0, 102.1, 100.0, 100.2)
CALL = LEG + [SWEEP, DRIFT, INVERT]


def bar(t, o, h, l, c):
    return {"t": int(t), "o": float(o), "h": float(h), "l": float(l), "c": float(c)}


def series(shape=None, *, day=WINTER, open_utc=14.5, step=60, start=0, low=90.0, flip=False, before=400):
    """`before` flat bars at 100 (a swing low at `low` 80 bars and a swing high at 103 60 bars before the open), then `shape`
    from `start` bars after 09:30 New York. flip = the mirror image around 100 (a BUY day)."""
    t0 = int(day.timestamp() + open_utc * H)
    rows = [bar(t0 - step * (before - i), 100, 100.5, 99.5, 100) for i in range(before)]
    rows[before - 80] = bar(rows[before - 80]["t"], 100, 100.5, low, 100)
    rows[before - 60] = bar(rows[before - 60]["t"], 100, 103, 99.5, 100)
    rows += [bar(t0 + step * i, 100, 100.5, 99.5, 100) for i in range(start)]
    rows += [bar(t0 + step * (start + i), *x) for i, x in enumerate(CALL if shape is None else shape)]
    if flip:
        rows = [bar(r["t"], 200 - r["o"], 200 - r["l"], 200 - r["h"], 200 - r["c"]) for r in rows]
    return rows, t0


def context(t0, *, flip=False, up=None, m15_high=104.5, m15_low=89.0, pd_high=130.0, pd_low=70.0, peers=None):
    """Closed 15m bars from 20 hours before the open (so the overnight session and yesterday's close are covered), 140 closed 1h
    bars and three daily bars. The 15m bars are one wide flat range: ONH / ONL lie outside the pattern unless a test moves them."""
    m15 = [bar(t, 100, m15_high, m15_low, 100) for t in range(t0 - 80 * 900, t0, 900)]
    d0 = int(t0 // 86400 * 86400)
    daily = [bar(d0 - 86400 * i, 100, pd_high, pd_low, 100) for i in (3, 2, 1)]
    if flip:
        m15 = [bar(r["t"], 200 - r["o"], 200 - r["l"], 200 - r["h"], 200 - r["c"]) for r in m15]
        daily = [bar(r["t"], 200 - r["o"], 200 - r["l"], 200 - r["h"], 200 - r["c"]) for r in daily]
    up = flip if up is None else up                          # by default the 1h trend agrees with the call
    h1 = []
    for i in range(140):
        c = 60 + 0.25 * i + (2.0 if i % 10 < 7 else -2.0) * ((i % 10) / 7 if i % 10 < 7 else 1)
        c = c if up else 200 - c
        h1.append(bar(t0 - (140 - i) * H, c, c + 0.3, c - 0.3, c))
    return {"15m": m15, "1h": h1, "1d": daily, "peers": peers if peers is not None else {"US30": m15, "US500": m15}}


def run(shape=None, *, step=60, why=None, ctx_kw=None, **kw):
    b, t0 = series(shape, step=step, **kw)
    ctx = context(t0, flip=kw.get("flip", False), **(ctx_kw or {}))
    return st.sweep_ifvg(b, step, ctx, why), b, t0, ctx


def test_a_swept_high_and_a_close_through_the_bullish_gap_is_one_sell_with_the_levels_the_rule_says():
    why = {}
    out, b, t0, _ = run(why=why)
    assert len(out) == 1
    x, d = out[0], out[0]["detail"]
    i = next(n for n, k in enumerate(b) if k["t"] == t0 + 5 * 60)
    a = st.atr(b)
    assert (x["side"], x["entry_mode"], x["made_bar"], x["made_price"]) == ("SHORT", "at_close", t0 + 5 * 60, 100.2)
    assert x["zone_low"] == x["zone_high"] == 100.2                          # the entry is the close of the inversion bar
    assert x["sl"] == pytest.approx(101.4 + st.SWP_SL_ATR * a[i])              # beyond the iFVG, NOT beyond the sweep extreme (103.6)
    assert x["sl"] < 103.0
    assert x["tp1"] == pytest.approx((90 + 103.6) / 2) and d["tp1_is"] == "50% of the dealing range"     # nearer than the swing low at 90
    assert x["tp2"] == 90.0 and d["tp2_is"] == "swing low"                   # the resting level beyond TP1
    assert (d["level_type"], d["level_scope"], d["swept_level"], d["sweep_extreme"]) == ("swing", "external", 103.0, 103.6)
    assert d["sweep_depth_atr"] == pytest.approx(0.6 / a[i - 2], abs=1e-3) and d["bars_sweep_to_inversion"] == 2
    assert (d["ifvg_low"], d["ifvg_high"]) == (100.6, 101.4) and d["fvg_size_atr"] == pytest.approx(0.8 / a[i - 3], abs=1e-3)
    assert d["inversion_body"] == pytest.approx(1.8 / 2.1, abs=1e-3)
    assert d["rr1"] == pytest.approx((100.2 - 96.8) / (x["sl"] - 100.2), abs=0.01) and d["rr1"] >= st.SWP_MIN_RR1
    assert (d["trend_1h"], d["trend_vs_call"]) == ("DOWN", "AGREE")
    assert d["peers"] == {"US30": "UNKNOWN", "US500": "UNKNOWN"}             # before 10:00 New York no index has an opening range yet: unknown, not agreement
    assert x["horizon_bars"] == (t0 + 23400 - (x["made_bar"] + 60)) // 60    # it expires at 16:00 New York
    assert x["recordable"] and x["level_label"] == "HYPOTHETICAL ANALYSIS LEVEL"
    assert x["name"].startswith("SWEEP + iFVG SELL — swept the swing high 103")
    # "so far": the loaded bars end before 11:00 New York, so the session's sentence is not final
    assert why[WINTER.date().isoformat()].startswith("so far: CALL SELL at 14:36 UTC: swept the swing high 103 at 14:34 UTC")


def test_the_mirror_day_is_a_buy_call():
    out, b, t0, _ = run(flip=True)
    assert len(out) == 1
    x = out[0]
    a = st.atr(b)[-1]
    assert (x["side"], x["made_price"]) == ("LONG", pytest.approx(99.8))
    assert x["sl"] == pytest.approx(98.6 - st.SWP_SL_ATR * a) and x["sl"] > 97.0     # below the iFVG's low, not below the sweep extreme (96.4)
    assert x["tp1"] == pytest.approx((110 + 96.4) / 2) and x["tp2"] == 110.0
    assert (x["detail"]["level_type"], x["detail"]["swept_level"], x["detail"]["trend_vs_call"]) == ("swing", 97.0, "AGREE")


def test_a_close_beyond_the_level_is_a_break_and_makes_no_call():
    why = {}
    out, *_ = run(LEG + [(102.4, 103.6, 102.2, 103.3), DRIFT, INVERT], why=why)
    assert out == [] and "no bar swept a resting level" in why[WINTER.date().isoformat()]
    # … and a sweep followed by a CLOSE beyond the level before any inversion is a break too
    why = {}
    out, *_ = run(LEG + [SWEEP, (102.6, 103.4, 102.5, 103.2), INVERT], why=why)
    assert out == [] and "a break, no setup" in why[WINTER.date().isoformat()]


def test_a_wick_that_is_too_shallow_is_not_a_sweep():
    out, b, *_ = run(LEG + [(102.4, 103.05, 102.2, 102.6), DRIFT, INVERT])
    assert 0.05 < st.SWP_MIN_ATR * st.atr(b)[-3] and out == []


def test_an_inversion_after_the_sweep_has_expired_makes_no_call():
    wait = [(102.0, 102.3, 101.8, 102.0)] * st.SWP_VALID_BARS
    why = {}
    late, *_ = run(LEG + [SWEEP] + wait + [INVERT], why=why)                  # the inversion bar is bar 11 after the sweep
    assert late == [] and f"within {st.SWP_VALID_BARS} bars" in why[WINTER.date().isoformat()]
    in_time, *_ = run(LEG + [SWEEP] + wait[:-1] + [INVERT])                    # bar 10: still valid
    assert len(in_time) == 1 and in_time[0]["detail"]["bars_sweep_to_inversion"] == st.SWP_VALID_BARS


def test_no_call_when_tp1_is_under_the_minimum_reward():
    why = {}
    out, *_ = run(low=99.0, why=why)                                          # a resting swing low just under the entry: TP1 would be 1.2 away
    assert out == [] and f"under {st.SWP_MIN_RR1:g}R, no call" in why[WINTER.date().isoformat()]


def test_a_weak_body_or_a_mitigated_gap_makes_no_call():
    weak, *_ = run(LEG + [SWEEP, DRIFT, (102.0, 102.1, 98.0, 100.2)])         # closes through, but the body is 1.8 of a 4.1 bar: under half
    assert weak == []
    used, *_ = run(LEG + [SWEEP, (102.6, 102.7, 100.5, 102.0), INVERT])       # a wick already traded through the gap: it is mitigated
    assert used == []


def test_nothing_is_called_outside_the_new_york_window():
    for start in (st.SWP_WINDOW_S // 60 - 5, st.SWP_WINDOW_S // 60 - 4):       # the inversion bar closes at 11:01 New York · the sweep bar closes at 11:00, the inversion later
        assert run(start=start)[0] == []
    assert len(run(start=st.SWP_WINDOW_S // 60 - 6)[0]) == 1                   # the inversion bar closes at 11:00: the last bar that may call
    b, t0 = series()
    early = [bar(k["t"] - 600, k["o"], k["h"], k["l"], k["c"]) for k in b]     # the same bars ten minutes earlier: the sweep is before 09:30
    assert st.sweep_ifvg(early, 60, context(t0)) == []
    sat, t0 = series(day=datetime(2026, 12, 12, tzinfo=timezone.utc))          # a Saturday
    assert st.sweep_ifvg(sat, 60, context(t0)) == []


def test_only_the_three_indices_and_only_1m_and_5m():
    b, t0 = series()
    ctx = context(t0)
    assert st.sweep_ifvg(b, 900, ctx) == []                                    # the function reads 1m and 5m bars only
    assert st.STUDIES["sweep-ifvg"]["symbols"] == st.IDX_SYMBOLS == ("US100", "US30", "US500") and st.STUDIES["sweep-ifvg"]["tfs"] == ("1m", "5m")
    gold = st.analyse("sweep-ifvg", "GOLD", "1m", b, ctx)
    assert gold["state"] == "NOT_AVAILABLE" and gold["plans"] == [] and "US100, US30, US500 only" in gold["note"]
    assert st.analyse("sweep-ifvg", "US100", "15m", b, ctx)["state"] == "NOT_AVAILABLE"
    mod = st.StrategyModule("sweep-ifvg")
    get = lambda sym, tf: ctx[tf] if tf in ctx else ctx["peers"][sym]          # noqa: E731
    assert mod.forecasts("GOLD", "1m", b, get) == [] and len(mod.forecasts("US100", "1m", b, get)) == 1
    ok = st.analyse("sweep-ifvg", "US100", "1m", b, ctx)
    assert ok["state"] == "OK" and ok["method_version"] == "sweep-ifvg-v1" and ok["plans"][0]["word"] == "SELL at close" and ok["days"]


def test_the_same_rule_on_5m_bars():
    out, b, t0, _ = run(step=300)
    assert len(out) == 1 and out[0]["made_bar"] == t0 + 5 * 300 and out[0]["horizon_bars"] == (t0 + 23400 - (out[0]["made_bar"] + 300)) // 300


def test_summer_and_winter_time_give_the_same_new_york_window():
    w, _, tw, _ = run()
    s, _, ts, _ = run(day=SUMMER, open_utc=13.5)
    assert len(w) == len(s) == 1 and (tw % 86400, ts % 86400) == (14.5 * H, 13.5 * H)
    ny = lambda x: datetime.fromtimestamp(x["made_bar"], st.NY).strftime("%H:%M")     # noqa: E731
    assert ny(w[0]) == ny(s[0]) == "09:35"
    # in July 14:30 UTC is 10:30 New York: the same UTC bars one hour later are still inside the window, and 16:30 UTC is not
    assert len(run(day=SUMMER, open_utc=13.5, start=60)[0]) == 1 and run(day=SUMMER, open_utc=13.5, start=120)[0] == []
    # in December the bars that called in July at 13:30 UTC lie before the open
    assert run(day=WINTER, open_utc=13.5)[0] == []


def test_named_levels_are_read_from_closed_bars_before_the_open():
    onh, *_ = run(ctx_kw={"m15_high": 103.0})                                  # the overnight high is the level the sweep takes
    assert onh[0]["detail"]["level_type"] == "ONH-ONL" and onh[0]["detail"]["levels_swept"] == ["ONH-ONL", "swing"]
    assert onh[0]["name"].startswith("SWEEP + iFVG SELL — swept the overnight high (ONH) 103")
    pdl, *_ = run(ctx_kw={"pd_low": 95.0, "m15_low": 98.0})                   # the overnight low at 98 is the nearest resting level, yesterday's low the next
    assert (pdl[0]["tp1"], pdl[0]["detail"]["tp1_is"]) == (98.0, "overnight low (ONL)") and pdl[0]["detail"]["rr1"] >= st.SWP_MIN_RR1
    assert pdl[0]["tp2"] == 95.0 and pdl[0]["detail"]["tp2_is"] == "previous day low"
    gone, *_ = run(ctx_kw={"pd_low": 95.0, "m15_low": 94.0})                  # a 15m bar already traded under it overnight: not resting, not a target
    assert gone[0]["tp2"] == 94.0 and gone[0]["detail"]["tp2_is"] == "overnight low (ONL)"
    b, t0 = series()
    bare = st.sweep_ifvg(b, 60, {**context(t0), "15m": []})                    # no 15m bars: no named level is guessed; the swings still stand
    assert len(bare) == 1 and bare[0]["tp2"] == 90.0


def test_two_swing_highs_within_a_tenth_of_an_atr_are_equal_highs_and_one_level():
    for second, level in ((103.05, 103.05), (102.95, 103.0)):                 # the later high a little above, or a little below, the first
        b, t0 = series()
        b[400 - 45] = bar(b[400 - 45]["t"], 100, second, 99.5, 100)
        out = st.sweep_ifvg(b, 60, context(t0))
        assert len(out) == 1 and (out[0]["detail"]["level_type"], out[0]["detail"]["swept_level"]) == ("equal", level), second
        assert "swept the equal highs" in out[0]["name"]
    b, t0 = series()
    b[400 - 45] = bar(b[400 - 45]["t"], 100, 103.4, 99.5, 100)                # 0.4 above: not equal — the first high was taken, the second is the level
    out = st.sweep_ifvg(b, 60, context(t0))
    assert out == [] or out[0]["detail"]["level_type"] == "swing"


def test_the_trend_and_the_other_indices_are_recorded_and_never_a_condition():
    against, *_ = run(ctx_kw={"up": True})
    assert len(against) == 1 and (against[0]["detail"]["trend_1h"], against[0]["detail"]["trend_vs_call"]) == ("UP", "AGAINST")
    b, t0 = series()
    alone = st.sweep_ifvg(b, 60, {**context(t0), "peers": {}, "1h": []})
    assert len(alone) == 1 and alone[0]["detail"]["peers"] == {} and alone[0]["detail"]["trend_vs_call"] == "UNKNOWN"
    # after 10:00 New York the other indices are read against their own opening range, at the newest CLOSED 15m bar
    b, t0 = series(start=40)
    peer = [bar(t, 100, 104.5, 89, 100) for t in range(t0 - 80 * 900, t0, 900)] + [bar(t0, 100, 101, 99, 100), bar(t0 + 900, 100, 101, 99, 100), bar(t0 + 1800, 99, 99, 97, 98)]
    late = st.sweep_ifvg(b, 60, {**context(t0), "peers": {"US30": peer, "US500": peer[:-1] + [bar(t0 + 1800, 100, 101, 99, 100)], "X": peer[:-1]}})
    assert late[0]["detail"]["peers"] == {"US30": "AGREE", "US500": "INSIDE", "X": "UNKNOWN"}      # a bar that is not stored is UNKNOWN, never agreement
    # a peer bar that closes AFTER the call is not read: the 10:15 bar is still open at 10:16 New York
    assert st.sweep_ifvg(b, 60, {**context(t0), "peers": {"US30": peer + [bar(t0 + 2700, 98, 120, 98, 119)]}})[0]["detail"]["peers"] == {"US30": "AGREE"}


def test_at_most_two_calls_a_day_and_one_call_per_sweep():
    # the same leg, sweep and inversion three times, each sweep taking the high the one before it left; a deep swing low keeps TP1 far
    def once(top):
        return [(100.2, 100.6, 99.8, 100.5), (100.5, 102.0, 100.4, 101.9), (101.9, 102.6, 101.4, 102.4), (102.4, top, 102.2, 102.6), DRIFT, (102.0, 102.1, 100.2, 100.3)]
    flat = [(100.3, 100.5, 100.25, 100.3)] * 3
    why = {}
    out, b, t0, _ = run(once(103.6) + flat + once(104.2) + flat + once(104.4), why=why)
    assert [x["side"] for x in out] == ["SHORT", "SHORT"] and [(x["made_bar"] - t0) // 60 for x in out] == [5, 14]
    assert [x["detail"]["swept_level"] for x in out] == [103.0, 103.6]         # one call per sweep: each names its own level
    assert why[WINTER.date().isoformat()].count("CALL SELL") == 2             # the third sweep is not followed: two calls a day
    assert len(run(once(103.6) + [(100.3, 100.5, 100.25, 100.3)] * 12 + [(100.3, 100.4, 99.0, 99.1)])[0]) == 1     # one sweep never calls twice
    # after the day's two calls no later bar makes a third, whatever it does
    b, t0 = series(once(103.6) + flat + once(104.2) + flat)
    full = st.sweep_ifvg(b, 60, context(t0))
    more = b + [bar(b[-1]["t"] + 60 * (n + 1), *x) for n, x in enumerate([(100.3, 100.4, 99.0, 99.1)] * 30)]
    assert len(full) == 2 and st.sweep_ifvg(more, 60, context(t0)) == full


def test_no_lookahead_a_call_never_appears_before_its_bar_and_never_changes():
    b, t0 = series(CALL + [(100.2, 100.4, 99.0, 99.2), (99.2, 99.5, 98.0, 98.4)] * 6)
    ctx = context(t0)
    full = st.sweep_ifvg(b, 60, ctx)
    assert len(full) == 1
    made = next(n for n, k in enumerate(b) if k["t"] == full[0]["made_bar"])
    for n in range(st.MIN_BARS, len(b) + 1):
        part = st.sweep_ifvg(b[:n], 60, ctx)
        assert part == (full if n > made else []), n       # nothing before its own bar has closed; identical ever after
    # the recorder's window slides: dropping old bars never changes a call whose SWP_LOOK bars are still loaded
    cut = st.sweep_ifvg(b[60:], 60, ctx)
    assert [{k: v for k, v in x.items()} for x in cut] == full
    # … and other-timeframe bars that close AFTER the call are never read
    later = {**ctx, "15m": ctx["15m"] + [bar(t0, 100, 500, 1, 100)], "1h": ctx["1h"] + [bar(t0, 100, 500, 1, 100)],
             "1d": ctx["1d"] + [bar(int(t0 // 86400 * 86400), 100, 500, 1, 100)]}
    assert st.sweep_ifvg(b, 60, later) == full


def test_it_is_recorded_and_scored_by_the_journal_like_every_other_plan():
    out, b, t0, ctx = run(CALL + [(100.2, 100.4, 96.0, 96.5), (96.5, 96.8, 89.5, 90.5)])
    f = validate({**st._forecast(out[0]), "symbol": "US100", "timeframe": "1m", "module": "sweep-ifvg", "method_version": "sweep-ifvg-v1"})
    assert f["expires_bar"] == out[0]["made_bar"] + out[0]["horizon_bars"] * 60 and f["made_bar_close"] + out[0]["horizon_bars"] * 60 == t0 + 23400
    assert [e["event"] for e in score(f, b)] == ["ENTRY", "TP1", "TP2"]
    m = next(x for x in st.modules() if x.name == "sweep-ifvg")
    assert m.timeframes == ("1m", "5m") and m.method_version == "sweep-ifvg-v1"
    series_of = {("US100", "15m"): ctx["15m"], ("US100", "1h"): ctx["1h"], ("US100", "1d"): ctx["1d"], ("US30", "15m"): ctx["peers"]["US30"]}
    got = m.forecasts("US100", "1m", b, lambda s, tf: series_of[(s, tf)])       # US500's 15m bars are not stored: the call is still made
    assert len(got) == 1 and got[0]["detail"]["peers"] == {"US30": "UNKNOWN", "US500": "UNKNOWN"}
    del series_of[("US100", "15m")]
    assert m.forecasts("US100", "1m", b, lambda s, tf: series_of[(s, tf)]) == []   # its own 15m bars are needed: no forecast, never a guess


def test_the_telegram_line_names_the_sweep_and_has_its_own_switch():
    out, *_ = run()
    f = {**st._forecast(out[0]), "symbol": "US100", "timeframe": "1m", "module": "sweep-ifvg", "method_version": "sweep-ifvg-v1"}
    text = tg.journal_text(f, f["made_bar"] + 90)
    assert "<b>US100</b> 1m · Sweep + iFVG · SELL" in text
    assert "Swept the swing high 103.0 by 0.56 ATR · iFVG 100.6 – 101.4 · closed through it 2 bars after the sweep" in text
    assert "1h trend DOWN (AGREE) · other indices: US30 UNKNOWN, US500 UNKNOWN — recorded, not a condition; the indices are one risk" in text
    assert tg.sweep_ifvg_lines({**f, "module": "us-index-open"}) == [] and tg.index_open_lines(f) == []     # each study prints its own lines only

    class S:
        telegram_bot_token, telegram_chat_id, telegram_v18_population, telegram_v18_kinds = "t", "c", "v18.12", "PULLBACK"
        telegram_journal_modules, telegram_journal_timeframes, telegram_journal_symbol_timeframes = "zigzag-pullback", "", ""
        telegram_index_open, telegram_smc_confirm, telegram_sweep_ifvg = False, False, True
    assert "sweep-ifvg" in tg.from_settings(S).status()["journal_modules"]
    S.telegram_sweep_ifvg = False
    assert "sweep-ifvg" not in tg.from_settings(S).status()["journal_modules"]
