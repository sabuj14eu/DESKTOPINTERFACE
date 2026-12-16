"""EVIDENCE REPORT (evidence-report-v2) — the adviser's twenty questions, answered only from what the terminal already holds.

The adviser's own rules are the tests: confirmed is kept apart from possible; a sweep is confirmed only after price took the
level; no entry is made because price touches an order block; conflicting timeframes are named; a level carries its timeframe
and its time. And the terminal's: a missing or stale value is never a direction and never "neutral"; nothing is invented.
"""
from signalmesh_terminal import evidence_report as er
from signalmesh_terminal import routes

T0 = 1797300000


def smc(trend="bull", last=100.0, **over):
    base = {"state": "OK", "last_close": last, "trend": {"external": trend, "internal": trend}, "swings": [], "structure": [], "pending": [],
            "fvg": [], "order_blocks": [], "liquidity": [], "inducement": []}
    return {**base, **over}


def report(**over):
    args = dict(symbol="GOLD", decimals=2, now_iso="2026-12-15T20:00:00+00:00", smc_by_tf={tf: None for tf in er.STRUCTURE_TFS}, key_levels=None,
                bars_by_tf={"15m": None, "1h": None, "4h": None}, last_bar_15m=None, calendar=None, macro=None, yields=None, engine=None,
                plans_by_tf={"15m": None, "1h": None})
    return er.build(**{**args, **over})


def rows(rep, n):
    return next(s for s in rep["sections"] if s["n"] == n)["rows"]


def test_twenty_sections_in_the_advisers_order_and_every_state_is_a_named_one():
    rep = report()
    assert [s["n"] for s in rep["sections"]] == list(range(1, 21))
    assert [s["title"] for s in rep["sections"]] == [er.TITLES[n] for n in range(1, 21)]
    assert all(r["state"] in er.STATES for s in rep["sections"] for r in s["rows"])
    assert all(s["rows"] for s in rep["sections"])                     # a question nothing can answer still gets its row


def test_nothing_readable_is_not_available_never_a_direction():
    rep = report()
    for n in (1, 2, 3, 6, 7, 8, 9, 10, 11, 19):
        assert {r["state"] for r in rows(rep, n)} == {"NOT AVAILABLE"}, n
    assert rows(rep, 17)[0]["value"] == "NOT AVAILABLE" and rows(rep, 18)[0]["value"] == "NOT AVAILABLE"
    text = rep["text"].upper()
    assert "NEUTRAL" not in text.replace("NOT NEUTRAL", "").replace("NEVER NEUTRAL", "").replace("NOT A DIRECTION AND NOT NEUTRAL", "")


def test_it_is_a_report_not_a_signal_and_carries_no_score_and_no_third_target():
    rep = report()
    assert "NOT a signal" in rep["kind"] and "NOT a trading signal" in rep["text"]
    assert "score" not in rep and not any("score" in k for s in rep["sections"] for r in s["rows"] for k in r)
    tp3 = [r for r in rows(rep, 20) if r["label"] == "TP3"]
    assert len(tp3) == 1 and tp3[0]["state"] == "NO SOURCE" and tp3[0]["value"] == "NO SOURCE"
    assert [r for r in rows(rep, 14) if r["label"] == "current spread"][0]["state"] == "NOT AVAILABLE"


def test_conflicting_timeframes_are_named_and_unknown_is_not_counted_as_agreeing():
    by = {"1w": smc("bull"), "1d": smc("bull"), "4h": smc("bear"), "1h": smc(None), "15m": None}
    agree = rows(report(smc_by_tf=by), 1)[-1]
    assert agree["value"] == "CONFLICT — 1w BULLISH · 1d BULLISH · 4h BEARISH"
    one_h = next(r for r in rows(report(smc_by_tf=by), 1) if r["label"] == "1h")
    assert one_h["state"] == "UNKNOWN" and one_h["value"] == "UNKNOWN"
    by["4h"] = smc("bull")
    agree = rows(report(smc_by_tf=by), 1)[-1]
    assert agree["value"] == "ALIGNED BULLISH on 1w, 1d, 4h" and "not counted as agreeing" in agree["note"]
    alone = rows(report(smc_by_tf={**{tf: None for tf in er.STRUCTURE_TFS}, "1h": smc("bear")}), 1)[-1]
    assert alone["state"] == "NOT AVAILABLE"                           # one timeframe cannot agree with itself


def test_a_break_carries_its_price_its_timeframe_and_the_close_of_the_bar_that_made_it():
    ev = [{"type": "BOS", "dir": "bear", "scope": "external", "level": 41.888, "confirmed_at": T0, "time": T0 - 900},
          {"type": "CHoCH", "dir": "bull", "scope": "internal", "level": 42.5, "confirmed_at": T0 + 900, "time": T0}]
    r = [x for x in rows(report(smc_by_tf={**{tf: None for tf in er.STRUCTURE_TFS}, "15m": smc("bear", structure=ev)}, decimals=3), 2) if x["tf"] == "15m"]
    bos, choch = r[0], r[1]
    assert bos["value"] == "BOS DOWN through 41.888" and bos["state"] == "CONFIRMED" and bos["at"] == er._iso(T0) == "2026-12-15T02:00:00+00:00"
    assert choch["value"] == "NONE" and choch["state"] == "UNKNOWN"   # an INTERNAL CHoCH is not the external structure's


def test_a_sweep_is_confirmed_only_after_price_took_the_level():
    liq = [{"side": "BSL", "kind": "swing high", "level": 105.0, "touches": 1, "status": "unswept", "status_at": None, "confirmed_at": T0},
           {"side": "SSL", "kind": "swing low", "level": 95.0, "touches": 2, "status": "swept", "status_at": T0 + 3600, "confirmed_at": T0}]
    rep = report(smc_by_tf={**{tf: None for tf in er.STRUCTURE_TFS}, "1h": smc(liquidity=liq)})
    sweeps = [r for r in rows(rep, 7) if r["tf"] == "1h"]
    resting = next(r for r in sweeps if "105.00" in r["value"])
    taken = next(r for r in sweeps if "95.00" in r["value"])
    assert resting["state"] == "POTENTIAL" and resting["value"] == "buy-side 105.00 NOT TAKEN"
    assert taken["state"] == "CONFIRMED" and taken["value"] == "sell-side 95.00 SWEPT" and taken["at"] == er._iso(T0 + 3600)
    assert not any(r["state"] == "CONFIRMED" and "105.00" in r["value"] for r in sweeps)
    # the resting level IS a confirmed level (it exists) in the liquidity section — and says nothing has taken it
    liq6 = next(r for r in rows(rep, 6) if "105.00" in r["value"])
    assert liq6["state"] == "CONFIRMED" and "UNSWEPT" in liq6["value"]


def test_an_order_block_is_a_level_never_an_entry():
    ob = [{"dir": "bull", "low": 96.0, "high": 97.0, "status": "fresh", "strength": "strong", "from": "external BOS", "time": T0, "confirmed_at": T0 + 900, "status_at": None},
          {"dir": "bull", "low": 90.0, "high": 91.0, "status": "invalidated", "strength": "normal", "from": "external BOS", "time": T0, "confirmed_at": T0, "status_at": T0},
          {"dir": "bear", "low": 103.0, "high": 104.0, "status": "tested", "strength": "normal", "from": "internal CHoCH", "time": T0, "confirmed_at": T0, "status_at": T0 + 1800}]
    rep = report(smc_by_tf={**{tf: None for tf in er.STRUCTURE_TFS}, "15m": smc(order_blocks=ob)})
    r9 = [r for r in rows(rep, 9) if r["tf"] == "15m"]
    assert [r["value"] for r in r9] == ["96.00–97.00 · FRESH · strong", "103.00–104.00 · MITIGATED (tested) · normal"]     # the invalidated block is gone
    assert all(r["state"] == "CONFIRMED" and "not an entry" in r["note"] for r in r9)
    # no plan was handed in, so section 20 holds no entry at all — a block does not become one
    assert not any(r["state"] == "HYPOTHETICAL" for r in rows(rep, 20))


def test_a_gap_carries_its_mitigation_percentage_and_a_filled_one_is_left_out():
    gaps = [{"dir": "bear", "low": 101.0, "high": 102.0, "status": "partial", "filled_pct": 40, "confirmed_at": T0, "status_at": T0 + 900},
            {"dir": "bear", "low": 106.0, "high": 107.0, "status": "mitigated", "filled_pct": 100, "confirmed_at": T0, "status_at": T0}]
    r = [x for x in rows(report(smc_by_tf={**{tf: None for tf in er.STRUCTURE_TFS}, "4h": smc(fvg=gaps)}), 10) if x["tf"] == "4h"]
    assert [x["value"] for x in r] == ["NONE", "101.00–102.00 · 40% mitigated"] and r[0]["state"] == "UNKNOWN"


def test_premium_discount_and_the_equilibrium_by_name():
    sw = [{"scope": "external", "kind": "high", "price": 110.0, "time": T0, "confirmed_at": T0 + 900},
          {"scope": "external", "kind": "low", "price": 90.0, "time": T0 + 1800, "confirmed_at": T0 + 2700}]
    r = next(x for x in rows(report(smc_by_tf={**{tf: None for tf in er.STRUCTURE_TFS}, "1h": smc(last=95.0, swings=sw)}), 11) if x["tf"] == "1h")
    assert r["value"] == "DISCOUNT · 25% of the range · equilibrium 100.00" and r["state"] == "MEASURED"


def test_a_scenario_is_a_possibility_with_the_close_that_would_end_it():
    pend = [{"type": "BOS", "dir": "bull", "scope": "external", "level": 110.0, "swing_time": T0}, {"type": "CHoCH", "dir": "bear", "scope": "external", "level": 90.0, "swing_time": T0 + 900}]
    r = [x for x in rows(report(smc_by_tf={**{tf: None for tf in er.STRUCTURE_TFS}, "4h": smc(pending=pend)}), 19) if x["tf"] == "4h"]
    assert r[0]["value"] == "a 4h CLOSE above 110.00 = bullish BOS · invalid on a 4h close below 90.00"
    assert r[1]["value"] == "a 4h CLOSE below 90.00 = bearish CHoCH · invalid on a 4h close above 110.00"
    assert all(x["state"] == "POTENTIAL" and "not a forecast" in x["note"] for x in r)


def test_the_real_yield_is_the_platforms_dated_daily_number_or_not_available():
    y = {"contributions": [{"label": "10y REAL yield, 4-week change", "value": 0.12, "as_of": "2026-12-11"}],
         "missing": [{"label": "10y REAL yield, level vs 1y", "value": 2.79, "as_of": "2026-12-11"}, {"label": "10y yield, 4-week change", "value": -0.3, "as_of": "2026-12-11"}]}
    r = rows(report(yields=y), 17)
    chg = next(x for x in r if x["label"] == "real 10y yield, 4-week change")
    assert chg["value"] == "RISING +0.12 pp" and chg["at"] == "2026-12-11" and chg["state"] == "AS SENT" and "never live" in chg["note"]
    assert next(x for x in r if x["label"] == "real 10y yield, level")["value"] == "2.79 %"
    none = next(x for x in rows(report(yields={"contributions": [], "missing": []}), 17) if x["label"] == "real 10y yield, 4-week change")
    assert none["state"] == "NOT AVAILABLE" and none["value"] == "NOT AVAILABLE"


def test_a_stale_dxy_bias_has_no_direction():
    macro = {"state": "ANSWERED", "rows": [{"symbol": "DXY", "bias": {"state": "STALE", "trend": "bullish", "age_h": 90.0, "stamp": "2026-12-11T21:00:00+00:00", "why": "older than its limit"},
                                             "own_bars": {"state": "STALE", "tf": "15m", "age_min": 5400, "newest_bar": "2026-12-11T21:45:00+00:00", "why": "no bar since Friday"},
                                             "witness": {"word": "DISAGREE", "why": "x"}}]}
    r = rows(report(macro=macro), 17)
    assert r[0]["value"] == "STALE — no direction" and r[0]["state"] == "STALE" and "BULLISH" not in r[0]["value"] and "not neutral" in r[0]["note"]
    assert r[1]["state"] == "STALE"
    live = {"state": "ANSWERED", "rows": [{"symbol": "DXY", "bias": {"state": "LIVE", "trend": "bullish", "age_h": 0.2, "stamp": "2026-12-15T17:30:00+00:00"},
                                            "own_bars": {"state": "LIVE", "tf": "15m", "age_min": 20, "newest_bar": "x"}, "witness": {"word": "AGREE", "why": ""}}]}
    assert rows(report(macro=live), 17)[0]["value"] == "BULLISH · 0.2 h old · witness AGREE"
    assert rows(report(macro={"state": "NO ANSWER", "why": "SignalMesh gave no macro readings", "rows": []}), 17)[0]["state"] == "NOT AVAILABLE"


def test_a_released_event_without_an_actual_says_not_sent_and_a_stale_calendar_says_stale():
    ev = [{"title": "CPI", "currency": "USD", "impact": "high", "minutes_to": -120, "event_time": "2026-12-15T13:30:00+00:00", "forecast": "0.3%", "previous": "0.2%", "actual": None, "for_symbol": True},
          {"title": "BoJ rate", "currency": "JPY", "impact": "high", "minutes_to": 600, "event_time": "2026-12-16T03:00:00+00:00", "forecast": None, "previous": "0.5%", "actual": None, "for_symbol": False},
          {"title": "Retail (EUR)", "currency": "EUR", "impact": "high", "minutes_to": 60, "event_time": "x", "for_symbol": False},
          {"title": "Claims", "currency": "USD", "impact": "medium", "minutes_to": 60, "event_time": "x", "for_symbol": True}]
    cal = {"state": "OK", "calendar": {"state": "FRESH", "last_post_at": "2026-12-15T19:00:00+00:00"}, "calendar_fresh": True, "actuals_seen": 0, "released_count": 1, "events": ev}
    r = rows(report(calendar=cal), 16)
    assert [x["label"] for x in r] == ["calendar", "USD released", "JPY ahead"]                      # EUR and the medium event are not asked for
    assert "actual NOT SENT" in r[1]["value"] and 'never "no surprise"' in r[1]["note"] and "actual not released yet" in r[2]["value"]
    stale = rows(report(calendar={**cal, "calendar": {"state": "STALE"}, "calendar_fresh": False, "events": []}), 16)
    assert stale[0]["state"] == "STALE" and stale[1]["value"] == "UNKNOWN" and 'not "no events"' in stale[1]["note"]


def test_the_bar_spread_is_in_points_and_a_missing_one_is_not_zero():
    r = rows(report(last_bar_15m={"spread": 25, "t": T0}), 14)[0]
    assert r["value"] == "25 points" and "not a live quote" in r["note"]
    assert rows(report(last_bar_15m={"spread": None, "t": T0}), 14)[0]["value"] == "NOT AVAILABLE"


def test_plans_are_the_studies_own_open_rows_under_their_versions():
    st = {"zigzag": {"method_version": "zigzag-v2", "plans": [
              {"word": "SELL LIMIT", "name": "z", "zone_low": 10.0, "zone_high": 11.0, "sl": 12.0, "tp1": 9.0, "tp2": 8.0, "status": "WAITING FOR THE ZONE", "done": False, "skip": False, "made_bar": T0},
              {"word": "SELL LIMIT", "name": "finished", "zone_low": 10.0, "zone_high": 11.0, "sl": 12.0, "tp1": 9.0, "tp2": 8.0, "status": "SL HIT", "done": True},
              {"word": "BUY LIMIT", "name": "skipped", "zone_low": 1.0, "zone_high": 2.0, "sl": 0.5, "tp1": 3.0, "tp2": 4.0, "status": "x", "done": False, "skip": True}]},
          "fib": {"method_version": "fib-plan-v1", "plans": [
              {"word": "SELL STOP", "name": "passed", "entry": 10.0, "sl": 12.0, "tp1": 9.0, "tp2": 8.0, "status": "ENTRY ALREADY PASSED", "done": False, "passed": True},
              {"word": "SELL STOP", "name": "no target", "entry": 10.0, "sl": 12.0, "tp1": 9.0, "tp2": None, "status": "x", "done": False}]},
          "strategies": {"range-revert": {"method_version": "range-revert-v1", "plans": [
              {"word": "BUY", "name": "r", "entry_mode": "at_close", "made_price": 5.0, "sl": 4.0, "tp1": 6.0, "tp2": 7.0, "status": "ENTERED · open", "done": False, "made_bar": T0}]}}}
    plans = routes._open_plans(st)
    assert [(p["version"], p["name"]) for p in plans] == [("zigzag-v2", "z"), ("range-revert-v1", "r")] and plans[1]["entry"] == 5.0
    r = rows(report(plans_by_tf={"15m": plans, "1h": []}), 20)
    assert r[0]["value"] == "SELL LIMIT · entry zone 10.00–11.00 · SL 12.00 · TP1 9.00 · TP2 8.00 · WAITING FOR THE ZONE" and r[0]["state"] == "HYPOTHETICAL" and r[0]["source"] == "zigzag-v2"
    assert r[1]["value"].startswith("BUY · entry 5.00 · SL 4.00") and r[2]["value"] == "NONE OPEN" and "no entry is made up" in r[2]["note"]


def test_the_route_answers_from_the_studies_that_already_exist(client):
    d = client.get("/api/terminal/evidence-report?symbol=gold").json()
    assert d["symbol"] == "GOLD" and d["method_version"] == "evidence-report-v2" and len(d["sections"]) == 20
    # the v18 explanation is the v18 card's own, passed on: the same word and the same lines
    why = client.get("/api/terminal/v18/latest?symbol=GOLD").json()["why"]
    assert d["v18_why"]["state"] == "OK" and d["v18_why"]["lines"] == why["lines"] and d["v18_why"]["word"] == why["word"]
    assert all(("   " + ln) in d["text"] for ln in why["lines"])
    # the test client carries no SignalMesh login, so the live bridge sends no quote: the row says so, it invents nothing
    sp = [r for r in next(s for s in d["sections"] if s["n"] == 14)["rows"] if r["label"] == "current spread"][0]
    assert sp["state"] in ("AS SENT", "NOT AVAILABLE") and (sp["state"] == "AS SENT") == ("bid" in sp["value"])
    assert d["freshness"]["state"] and d["text"].startswith("EVIDENCE REPORT — GOLD — read ")
    flat = [r for s in d["sections"] for r in s["rows"]]
    assert all(r["state"] in er.STATES for r in flat)
    # every structure-level row of a timeframe that could be read carries its timeframe and a time
    for n in (2, 4, 5, 6, 9, 10):
        for r in next(s for s in d["sections"] if s["n"] == n)["rows"]:
            if r["state"] == "CONFIRMED":
                assert r["tf"] and r["at"], (n, r)
    # the same structure the Smart Money study itself reports
    smc15 = client.get("/api/terminal/smc?symbol=GOLD&tf=15m").json()
    want = {"bull": "BULLISH", "bear": "BEARISH"}.get(smc15["trend"]["external"], "UNKNOWN")
    assert next(r for r in d["sections"][0]["rows"] if r["label"] == "15m")["value"].startswith(want)
    # the regime is the plan's own word, as the Decision panel reads it
    dec = client.get("/api/terminal/decision?symbol=GOLD").json()
    reg = d["sections"][17]["rows"][0]
    assert (reg["value"] == str(dec["regime"]).upper() and reg["state"] == "AS SENT") if dec.get("regime") else reg["state"] == "NOT AVAILABLE"
    # every plan row is one the studies route itself holds open
    st = client.get("/api/terminal/studies?symbol=GOLD&tf=15m").json()
    names = {p["name"] for p in routes._open_plans(st)}
    mine = [r for r in d["sections"][19]["rows"] if r["state"] == "HYPOTHETICAL" and r["tf"] == "15m"]
    assert len(mine) == len(routes._open_plans(st)) and all(any(n in r["note"] for n in names) for r in mine)


def test_reading_the_report_changes_no_study(client):
    before = client.get("/api/terminal/studies?symbol=GOLD&tf=15m").json()
    client.get("/api/terminal/evidence-report?symbol=GOLD")
    after = client.get("/api/terminal/studies?symbol=GOLD&tf=15m").json()
    for k in ("fib", "wolfe", "elliott", "swing", "zigzag", "strategies"):
        assert before[k] == after[k], k


def spread_row(**over):
    return [r for r in rows(report(**over), 14) if r["label"] == "current spread"][0]


def test_the_current_spread_is_the_live_bridges_own_quote_or_not_available_never_made_up():
    """v1 printed NO SOURCE without asking the bridge: false whenever the bridge is live (found 15 Dec 2026)."""
    live = spread_row(live_quote={"state": "LIVE", "bid": 4245.61, "ask": 4245.73, "spread": 12, "age_s": 1})
    assert live["state"] == "AS SENT" and live["value"] == "0.12 (bid 4245.61 · ask 4245.73)" and "live bridge" in live["source"]
    assert "display only" in live["note"] and "own spread field reads 12" in live["note"]
    assert not any("live spread" in x for x in report(live_quote={"state": "LIVE", "bid": 1.0, "ask": 1.1})["not_included"])
    for q in (None, {"state": "FROM_1M", "bridge_state": "DOWN", "bid": None, "ask": None, "error": "live bridge DOWN"},
              {"state": "LIVE", "bid": None, "ask": 4245.73}, {"state": "STALE", "bid": 4245.61, "ask": 4245.73},      # a stale quote is not a current spread
              {"state": "LIVE", "bid": 4245.73, "ask": 4245.61}, {"state": "LIVE", "bid": True, "ask": 2}):
        r = spread_row(live_quote=q)
        assert r["state"] == "NOT AVAILABLE" and r["value"] == "NOT AVAILABLE", q
    assert "DOWN" in spread_row(live_quote={"state": "FROM_1M", "bridge_state": "DOWN"})["note"]
    assert any("live spread" in x for x in report()["not_included"])


def test_the_nominal_ten_year_yield_is_the_official_daily_value_dated_and_never_called_live():
    macro = {"state": "ANSWERED", "rows": [{"symbol": "US10Y", "bias": {"state": "STALE"}, "official": {"state": "MEASURED", "value": 4.31, "unit": "percent", "as_of": "2026-12-14", "freshness": "FRESH"}}]}
    y = {"contributions": [{"label": "10y yield, 4-week change", "value": -0.3, "as_of": "2026-12-14"}], "missing": []}
    r = rows(report(macro=macro, yields=y), 17)
    lvl, chg = (next(x for x in r if x["label"] == k) for k in ("10y yield, level", "10y yield, 4-week change"))
    assert lvl["value"] == "4.31 percent · FRESH" and lvl["state"] == "AS SENT" and lvl["at"] == "2026-12-14" and "not a live quote" in lvl["note"]
    assert chg["value"] == "FALLING -0.30 pp" and chg["state"] == "AS SENT"
    old = {"state": "ANSWERED", "rows": [{"symbol": "US10Y", "official": {"state": "STALE", "value": 4.31, "unit": "percent", "as_of": "2026-11-01", "freshness": "STALE"}}]}
    assert next(x for x in rows(report(macro=old), 17) if x["label"] == "10y yield, level")["state"] == "STALE"
    for m in (None, {"state": "NO_ANSWER", "rows": []}, {"state": "ANSWERED", "rows": [{"symbol": "US10Y", "official": None}]}):
        x = next(x for x in rows(report(macro=m), 17) if x["label"] == "10y yield, level")
        assert x["state"] == "NOT AVAILABLE" and x["value"] == "NOT AVAILABLE"


def test_the_v18_explanation_rides_along_as_words_and_is_never_a_section_or_a_score():
    why = {"state": "OK", "tf": "15m", "through_bar_utc": "2026-12-15T21:00:00+00:00", "note": "", "lines": ["SMART SCALP BUY: WAIT — missing: score at least 6 (score 3 of 10)"]}
    rep = report(v18_why=why)
    assert len(rep["sections"]) == 20 and rep["v18_why"] == why
    assert "V18 — the Terminal's recalculated Pine, 15m bar 2026-12-15T21:00:00Z" in rep["text"] and "   SMART SCALP BUY: WAIT — missing: score at least 6 (score 3 of 10)" in rep["text"]
    assert "Not TradingView's alert" in rep["text"]
    none = report()
    assert none["v18_why"]["state"] == "NOT_AVAILABLE" and "recalculated Pine, NOT AVAILABLE" in none["text"]


def test_the_priced_levels_are_the_rows_own_numbers_by_name_and_never_a_direction_to_trade():
    """What Ask AI is handed as levels: name (at most 40 characters) + price, taken from the rows — nothing new."""
    ob = [{"dir": "bull", "low": 96.0, "high": 97.0, "status": "fresh", "strength": "strong", "from": "external BOS", "time": T0, "confirmed_at": T0 + 900, "status_at": None},
          {"dir": "bull", "low": 90.0, "high": 91.0, "status": "invalidated", "strength": "normal", "from": "external BOS", "time": T0, "confirmed_at": T0, "status_at": T0}]
    gaps = [{"dir": "bear", "low": 101.0, "high": 102.0, "status": "partial", "filled_pct": 40, "confirmed_at": T0, "status_at": T0 + 900}]
    sw = [{"scope": "external", "kind": "high", "price": 110.0, "time": T0, "confirmed_at": T0 + 900},
          {"scope": "external", "kind": "low", "price": 90.0, "time": T0 + 1800, "confirmed_at": T0 + 2700}]
    kl = [{"kind": "PDH", "level": 105.555, "status": "unswept", "tf": "1d", "confirmed_at": "2026-12-15T00:00:00+00:00", "status_at": None}]
    rep = report(smc_by_tf={**{tf: None for tf in er.STRUCTURE_TFS}, "15m": smc(order_blocks=ob, fvg=gaps, swings=sw)}, key_levels=kl)
    lv = {x["name"]: x["price"] for x in rep["levels"]}
    assert lv["PDH UNSWEPT"] == 105.56 and lv["15m bullish OB low FRESH"] == 96.0 and lv["15m bullish OB high FRESH"] == 97.0
    assert lv["15m bearish FVG low 40% filled"] == 101.0 and lv["15m equilibrium (range middle)"] == 100.0
    assert 90.0 not in lv.values() and 91.0 not in lv.values()                      # the invalidated block is not a level
    assert all(len(x["name"]) <= 32 and set(x) == {"name", "price"} and isinstance(x["price"], float) for x in rep["levels"])
    assert not any(w in n.upper().split() for n in lv for w in ("BUY", "SELL", "ENTRY", "TARGET"))
    text_numbers = rep["text"]
    assert all(f"{p:.2f}" in text_numbers for p in lv.values())                     # every level is a number the report itself prints
    assert report()["levels"] == []                                                 # nothing readable: no level is made up


def test_the_short_text_holds_every_row_with_its_state_value_and_time_and_no_source_or_note():
    """The short text goes with an Ask AI question, where SignalMesh keeps 12,000 characters. It is written to fit:
    short times, rows of one label on one line, the NOT AVAILABLE rows of a section on one line. No row is left out."""
    ob = [{"dir": "bull", "low": 96.0, "high": 97.0, "status": "fresh", "strength": "strong", "from": "external BOS", "time": T0, "confirmed_at": T0 + 900, "status_at": None},
          {"dir": "bull", "low": 92.0, "high": 93.0, "status": "tested", "strength": "normal", "from": "external BOS", "time": T0, "confirmed_at": T0, "status_at": T0 + 1800}]
    kl = [{"kind": "PDH", "level": 105.5, "status": "unswept", "tf": "1d", "confirmed_at": "2026-12-15T00:00:00+00:00", "status_at": None},
          {"kind": "PWH", "level": 110.0, "status": "swept", "tf": "1w", "confirmed_at": "2025-12-28T00:00:00+00:00", "status_at": "2025-12-29T14:00:00+00:00"}]
    why = {"state": "OK", "tf": "15m", "through_bar_utc": "2026-12-15T21:00:00+00:00", "note": "", "lines": ["PULLBACK SELL: WAIT — missing: level armed"]}
    rep = report(key_levels=kl, v18_why=why, smc_by_tf={**{tf: None for tf in er.STRUCTURE_TFS}, "15m": smc(order_blocks=ob)})
    short = rep["text_short"]
    assert short == er.as_text(rep, notes=False) and len(short) < 0.6 * len(rep["text"])
    L = short.split("\n")
    # the header says what the times are; a row carries state, value and its time, no source and no note
    assert L[0] == "EVIDENCE REPORT — GOLD — read 2026-12-15 20:00 UTC" and "Times are UTC, month-day hour:minute" in L[1]
    assert " [CONFIRMED] PDH: 105.50 · UNSWEPT (12-15 00:00)" in L
    assert " [CONFIRMED] PWH: 110.00 · SWEPT (2025-12-29 14:00)" in L                    # another year keeps its year
    assert "smc-v1" not in short and "not traded through" not in short
    # two rows of one label share a line, each value with its own time
    t0 = lambda sec: er._short_time(er._iso(T0 + sec), "2026")                        # noqa: E731
    assert f" [CONFIRMED] 15m bullish: 96.00–97.00 · FRESH · strong ({t0(900)}) | 92.00–93.00 · MITIGATED (tested) · normal ({t0(1800)})" in L
    # no row is lost: every row's value is in the text, and every NOT AVAILABLE row is named on its section's one line
    for s in rep["sections"]:
        at = L.index(f"{s['n']}. {s['title']}")
        block = L[at + 1: at + 1 + next(k for k, x in enumerate(L[at + 1:]) if x == "")]
        missing = [r["label"] for r in s["rows"] if r["state"] == "NOT AVAILABLE" and r["value"] == "NOT AVAILABLE"]
        assert ([" [NOT AVAILABLE] " + " · ".join(missing)] if missing else []) == [x for x in block if x.startswith(" [NOT AVAILABLE] ") and ": " not in x], s["n"]
        for r in s["rows"]:
            if r["label"] not in missing or r["value"] != "NOT AVAILABLE":
                assert any(x.startswith(f" [{r['state']}] {r['label']}: ") and str(r["value"]) in x for x in block), (s["n"], r["label"])
    assert " PULLBACK SELL: WAIT — missing: level armed" in L and L[-1] == rep["text"].split("\n")[-1]
    assert "V18 — the Terminal's recalculated Pine, 15m bar 12-15 21:00." in short
    # the adviser's full text is untouched by this: full times, source and note on every row
    assert "smc-v1 key levels" in next(x for x in rep["text"].split("\n") if "PDH" in x) and "2026-12-15T00:00:00Z" in rep["text"]


def test_short_times_drop_nothing_but_the_year_of_this_year_and_the_seconds():
    assert er._short_time("2026-12-16T14:05:00+00:00", "2026") == "12-16 14:05" and er._short_time("2026-12-14", "2026") == "12-14"
    assert er._short_time("2025-12-31T23:45:00+00:00", "2026") == "2025-12-31 23:45" and er._short_time(None, "2026") == "" and er._short_time("soon", "2026") == "soon"


# ------------------------------------------------------------------ yield-trend-v1 (16 Dec 2026, platform 5.282)
def yrows(vals, start="2026-09-01"):
    import datetime
    d0 = datetime.date.fromisoformat(start)
    return [{"date": (d0 + datetime.timedelta(days=i)).isoformat(), "value": v, "unit": "percent"} for i, v in enumerate(vals)]


def test_the_yield_direction_is_v18s_own_three_words_on_published_values_only():
    from signalmesh_terminal import yield_trend as yt
    from signalmesh_terminal.v18 import ta
    up = yt.build({"symbol": "US10Y", "state": "MEASURED", "rows": yrows([4.0 + 0.01 * i for i in range(50)])})
    assert up["state"] == "MEASURED" and up["word"] == "RISING" and up["n"] == 50 and up["as_of"] == "2026-10-20"
    vals = [4.0 + 0.01 * i for i in range(50)]
    assert up["ema10"] == ta.ema(vals, 10)[-1] and up["ema20"] == ta.ema(vals, 20)[-1] and up["value"] == vals[-1]      # the engine's own EMA
    assert yt.build({"state": "MEASURED", "rows": yrows([5.0 - 0.01 * i for i in range(50)])})["word"] == "FALLING"
    assert yt.build({"state": "MEASURED", "rows": yrows([4.5] * 50)})["word"] == "NEUTRAL"
    assert "does NOT read this" in up["note"] and "none is filled in" in up["note"]
    # a hole stays a hole: 50 published values with a missing day give the same answer as the same 50 values on any dates
    holed = yrows(vals)
    for r in holed[30:]:
        r["date"] = "2026-11-" + r["date"][-2:]
    assert yt.build({"state": "MEASURED", "rows": holed})["ema20"] == up["ema20"]


def test_the_yield_direction_refuses_rather_than_guesses():
    from signalmesh_terminal import yield_trend as yt
    few = yt.build({"state": "MEASURED", "rows": yrows([4.0] * 39)})
    assert few["state"] == "NOT AVAILABLE" and few["word"] is None and "39" in few["note"]
    for bad in (None, {}, {"rows": "x"}, {"state": "NO_DATA", "rows": []}, {"symbol": "UST10Y", "state": "MEASURED", "rows": yrows([107.0] * 50)},
                {"state": "MEASURED", "rows": yrows([4.0] * 50) + [{"date": "2026-09-01", "value": 4.1}]}):
        r = yt.build(bad)
        assert r["state"] == "NOT AVAILABLE" and r["word"] is None, bad
    junk = yt.build({"state": "MEASURED", "rows": yrows([4.0 + 0.01 * i for i in range(45)]) + [{"date": "2026-12-01", "value": None}, {"value": 4.4}, "x", {"date": "2026-12-02", "value": True}]})
    assert junk["state"] == "MEASURED" and junk["n"] == 45 and "4 row(s)" in junk["note"]
    stale = yt.build({"state": "STALE", "rows": yrows([4.0 + 0.01 * i for i in range(50)])})
    assert stale["state"] == "STALE"
    assert yt.build(None, "SignalMesh did not serve it")["note"] == "SignalMesh did not serve it"


def test_the_report_prints_the_yield_direction_and_a_stale_one_has_no_direction():
    from signalmesh_terminal import yield_trend as yt
    ok = yt.build({"state": "MEASURED", "rows": yrows([5.0 - 0.01 * i for i in range(50)])})
    r = next(x for x in rows(report(yield_trend=ok), 17) if x["label"] == "10y yield, direction (v18's rule)")
    assert r["state"] == "MEASURED" and r["value"].startswith("FALLING · 4.51 · EMA10 ") and r["at"] == "2026-10-20" and "v18 itself does NOT read this" in r["note"]
    st = next(x for x in rows(report(yield_trend=yt.build({"state": "STALE", "rows": yrows([5.0 - 0.01 * i for i in range(50)])})), 17) if x["label"].startswith("10y yield, direction"))
    assert st["state"] == "STALE" and st["value"] == "STALE — no direction" and "FALLING" not in st["value"]
    na = next(x for x in rows(report(), 17) if x["label"].startswith("10y yield, direction"))
    assert na["state"] == "NOT AVAILABLE" and na["value"] == "NOT AVAILABLE"


def test_the_yield_history_is_asked_once_and_a_failed_read_is_kept_too(client, monkeypatch):
    from signalmesh_terminal import routes
    from signalmesh_terminal.providers.base import ProviderError
    calls = []
    real = routes.provider().macro_yield_history

    def counted(symbol, days):
        calls.append((symbol, days))
        return real(symbol, days)
    routes.cache().clear()
    monkeypatch.setattr(routes.provider(), "macro_yield_history", counted)
    a = client.get("/api/terminal/evidence-report?symbol=GOLD").json()
    b = client.get("/api/terminal/evidence-report?symbol=SILVER").json()
    assert calls == [("US10Y", 90)]                                    # two reports, two symbols: ONE request to SignalMesh
    for d in (a, b):
        r = next(x for x in next(s for s in d["sections"] if s["n"] == 17)["rows"] if x["label"].startswith("10y yield, direction"))
        assert r["state"] == "MEASURED" and r["value"].split(" · ")[0] in ("RISING", "FALLING", "NEUTRAL")

    def gone(symbol, days):
        calls.append("failed")
        raise ProviderError("404", state="ERROR", status=404)
    routes.cache().clear()
    monkeypatch.setattr(routes.provider(), "macro_yield_history", gone)
    for _ in range(3):
        d = client.get("/api/terminal/evidence-report?symbol=GOLD").json()
    r = next(x for x in next(s for s in d["sections"] if s["n"] == 17)["rows"] if x["label"].startswith("10y yield, direction"))
    assert r["state"] == "NOT AVAILABLE" and "older platform build" in r["note"] and calls.count("failed") == 1
    routes.cache().clear()


def test_the_current_spreads_age_is_not_known_because_the_bridge_sends_no_tick_time():
    live = spread_row(live_quote={"state": "LIVE", "bid": 4245.61, "ask": 4245.73, "spread": 12, "age_s": 1})
    assert "AGE of this bid / ask is NOT KNOWN" in live["note"] and "not a tick time" in live["note"] and "s old" not in live["note"]
    assert "NOT KNOWN" in spread_row(live_quote={"state": "LIVE", "bid": 1.0, "ask": 1.1})["note"]


def test_the_zones_and_the_structure_go_as_numbers_too_with_top_above_bottom_and_their_times():
    """The platform checks an AI plan's stop and target by arithmetic (its plan math). A sentence cannot be checked; numbers can.
    Shyam's review, 16 Dec 2026: a stop was called clear of a 1h order block it sat inside, and a gap's bottom was called its top."""
    ob = {"dir": "bear", "low": 105.0, "high": 107.0, "time": T0, "confirmed_at": T0 + 3600, "from": "external BOS", "status": "fresh", "strength": "strong", "status_at": None}
    far = {**ob, "low": 150.0, "high": 152.0}
    dead = {**ob, "low": 120.0, "high": 121.0, "status": "invalidated"}
    gap = {"dir": "bull", "low": 96.0, "high": 97.5, "time": T0, "confirmed_at": T0 + 900, "status": "open", "filled_pct": 20, "status_at": None}
    full = {**gap, "low": 90.0, "high": 91.0, "status": "mitigated", "filled_pct": 100}
    ev = {"scope": "external", "type": "BOS", "dir": "bear", "level": 101.0, "time": T0, "confirmed_at": T0 + 1800, "status": "confirmed"}
    rep = report(smc_by_tf={"1w": None, "1d": smc(trend=None), "4h": None, "1h": smc("bear", order_blocks=[far, ob, dead], structure=[ev]), "15m": smc("bull", fvg=[gap, full])})
    n = rep["numbers"]
    assert n["version"] == "terminal-zones-v1" and n["symbol"] == "GOLD" and n["as_of"] == rep["as_of"]
    assert [(z["kind"], z["tf"], z["dir"], z["top"], z["bottom"]) for z in n["zones"]] == [
        ("FVG", "15m", "bullish", 97.5, 96.0), ("OB", "1h", "bearish", 107.0, 105.0), ("OB", "1h", "bearish", 152.0, 150.0)]     # nearest the last close first
    assert all(z["top"] > z["bottom"] and z["created_at"] and z["bar_at"] for z in n["zones"])
    assert n["zones"][0]["filled_pct"] == 20 and "filled_pct" not in n["zones"][1]
    assert n["not_read"] == ["4h"] and n["zones_left_out"] == 0          # a timeframe that could not be read is said, never an empty list by silence
    s = {x["tf"]: x for x in n["structure"]}
    assert s["1h"] == {"tf": "1h", "state": "CONFIRMED", "external": "bearish", "internal": "bearish",
                       "last_change": {"type": "BOS", "dir": "down", "level": 101.0, "at": er._iso(T0 + 1800)}}
    assert s["1d"]["state"] == "UNKNOWN" and s["1d"]["external"] is None          # no confirmed direction is UNKNOWN, not a direction
    assert s["1w"]["state"] == "NOT AVAILABLE" and s["15m"]["last_change"] is None
    # the numbers are a second form of the same rows: the text is not changed by them, and they carry no advice
    assert "terminal-zones" not in rep["text"] and not any(k in str(n).lower() for k in ("entry", "buy", "sell", "score"))


def test_many_zones_are_cut_to_the_nearest_and_the_cut_is_counted():
    obs = [{"dir": "bear", "low": 110.0 + i, "high": 110.5 + i, "time": T0, "confirmed_at": T0 + 60, "from": "external BOS", "status": "fresh", "strength": "strong", "status_at": None} for i in range(70)]
    n = report(smc_by_tf={"1w": None, "1d": None, "4h": None, "1h": smc(order_blocks=obs), "15m": None})["numbers"]
    assert len(n["zones"]) == er.MAX_ZONES and n["zones_left_out"] == 10 and n["zones"][0]["bottom"] == 110.0
