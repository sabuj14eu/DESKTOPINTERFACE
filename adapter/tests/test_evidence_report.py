"""EVIDENCE REPORT (evidence-report-v1) — the adviser's twenty questions, answered only from what the terminal already holds.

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
    assert [r for r in rows(rep, 14) if r["label"] == "current spread"][0]["state"] == "NO SOURCE"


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
    assert d["symbol"] == "GOLD" and d["method_version"] == "evidence-report-v1" and len(d["sections"]) == 20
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
