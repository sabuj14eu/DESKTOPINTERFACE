"""DO ALL SIXTEEN CHART STUDIES WORK? (eleven until Strategy 5, smc-ob-v1, was added on 2026-12-07; fifteen with the US index open study, smc-ob-v2 and ONH / ONL; sixteen with Strategy 7, sweep-ifvg-v1) — one repeatable check (Shyam, 2026-12-01: "check all of them really work").

For every study: the adapter computes it without error on every series the fixture stores and on awkward series (time
gaps, no tick volume, a flat market, the minimum number of bars); on a series drawn to trigger it, it produces the
parts the chart draws; and every key the chart reads (web/src/patterns.ts buildPatternShapes) is in the payload under
that exact name — a renamed key is the classic way a study is computed and never drawn.

The same payloads are written to web/src/__tests__/fixtures/study_payloads.json, where the web test feeds them through
buildPatternShapes. This test fails when that file no longer matches what the adapter sends; rewrite it with
    SMT_WRITE_STUDY_FIXTURES=1 python -m pytest tests/test_studies_all_work.py
"""
import json
import math
import os
from pathlib import Path

import pytest

from signalmesh_terminal import strategies, studies as st, zigzag
from signalmesh_terminal.providers.fixture import FixtureProvider

import study_series as ss
from test_studies import gapped, walk

WEB_FIXTURE = Path(__file__).resolve().parents[2] / "web" / "src" / "__tests__" / "fixtures" / "study_payloads.json"
STRATEGY_OF = {"st-s-trend": "trend-pullback", "st-s-asia": "asia-sweep", "st-s-break": "break-retest", "st-s-range": "range-revert", "st-s-smc": "smc-ob",
               "st-s-index": "us-index-open", "st-s-smc2": "smc-ob-confirm", "st-s-sweep": "sweep-ifvg"}
ALL_STUDIES = ["st-fib", "st-avwap", "st-wolfe", "st-elliott", "st-vp", "st-swing", "st-zigzag", *STRATEGY_OF, "st-onh"]

# THE KEYS THE CHART READS, per object, exactly as buildPatternShapes spells them (web/src/patterns.ts).
PT = {"name", "kind", "price", "time"}
PLAN = {"side", "word", "made_bar", "zone_low", "zone_high", "sl", "tp1", "tp2", "status", "done", "expires_time"}
READS = {
    "fib": {"state", "status", "a", "b", "c", "levels", "invalidation"},
    "fib.level": {"ratio", "price", "reached"},
    "fib.plan": {"side", "word", "entry", "sl", "tp1", "tp2", "rr1", "rr2", "made_bar", "expires_time", "status", "done", "passed", "recordable"},
    "avwap": {"state", "anchors"},
    "avwap.anchor": {"id", "points", "value", "anchor_time", "anchor_price"},
    "wolfe": {"pattern", "developing", "last_finished"},
    "wolfe.pattern": {"done", "points", "direction", "apex_time", "line_13_at_apex", "line_24_at_apex", "epa", "entry", "sl", "tp1", "tp2", "made_bar",
                      "expires_time", "status", "entry_in_order", "lag_bars"},
    "wolfe.developing": {"points", "point_5_limit", "direction"},
    "elliott": {"state", "count", "alternative", "abc"},
    "elliott.count": {"points", "wave", "invalidation", "target_1", "target_2", "target_1_name", "target_2_name"},
    "vp": {"state", "rows", "from_time", "poc", "vah", "val"},
    "vp.row": {"low", "high", "volume", "pct_of_max", "poc", "in_value_area"},
    "swing": {"state", "setups"},
    "swing.setup": {"side", "made_bar", "swing_price", "signal_word", "swing", "done", "status", "entry", "sl", "tp1", "tp2", "expires_time"},
    "zigzag": {"state", "pivots", "live_leg", "plans"},
    "zigzag.pivot": {"time", "price", "label", "lag_bars", "kind"},
    "zigzag.live_leg": {"from_time", "from_price", "to_time", "to_price"},
    "zigzag.plan": PLAN,
    "strategy": {"state", "plans"},
    "strategy.plan": PLAN,
}


def _has(obj, name):
    missing = READS[name] - set(obj)
    assert not missing, f"the chart reads {sorted(missing)} of `{name}` and the adapter does not send it"


def _num(*v):
    assert all(isinstance(x, (int, float)) and math.isfinite(x) for x in v), v


def check_keys(d):
    """Every object the chart would read has every key it reads, and every level is a finite number."""
    fb, av, w, e, vp, sw, zz = d["fib"], d["avwap"], d["wolfe"], d["elliott"], d["vp"], d["swing"], d["zigzag"]
    if fb["state"] == "OK":
        _has(fb, "fib")
        for lv in fb["levels"]:
            _has(lv, "fib.level")
        for p in (fb["a"], fb["b"], fb["c"]):
            assert PT <= set(p)
        _num(fb["invalidation"], *[lv["price"] for lv in fb["levels"]])
    assert fb["method_version"] == "fib-plan-v1"            # the plan block is appended whether or not a set is on screen
    for x in fb["plans"]:
        _has(x, "fib.plan")
        _num(x["entry"], x["sl"], x["tp1"], x["tp2"], x["made_bar"], x["expires_time"])
        assert (x["sl"] < x["entry"] < x["tp1"] < x["tp2"]) if x["side"] == "LONG" else (x["sl"] > x["entry"] > x["tp1"] > x["tp2"])
    _has(av, "avwap")
    for a in av["anchors"]:
        _has(a, "avwap.anchor")
        assert a["points"] and {"t", "v"} <= set(a["points"][0])
    _has(w, "wolfe")
    for p in (w["pattern"], w["last_finished"]):
        if p:
            _has(p, "wolfe.pattern")
            assert len(p["points"]) == 5 and all(PT <= set(q) for q in p["points"])
            _num(p["entry"], p["sl"], p["tp1"], p["tp2"], p["epa"], p["apex_time"], p["expires_time"], p["line_13_at_apex"], p["line_24_at_apex"])
    if w["developing"]:
        _has(w["developing"], "wolfe.developing")
        assert len(w["developing"]["points"]) == 4 and not {"entry", "sl", "tp1"} & set(w["developing"])
    _has(e, "elliott")
    for c in (e["count"], e["alternative"]):
        if c:
            _has(c, "elliott.count")
            _num(c["invalidation"], c["target_1"], c["target_2"])
    if vp["state"] == "OK":
        _has(vp, "vp")
        for r in vp["rows"]:
            _has(r, "vp.row")
    _has(sw, "swing")
    for x in sw["setups"]:
        _has(x, "swing.setup")
        _num(x["entry"], x["sl"], x["tp1"], x["tp2"], x["expires_time"])
    _has(zz, "zigzag")
    for p in zz["pivots"]:
        _has(p, "zigzag.pivot")
    if zz["live_leg"]:
        _has(zz["live_leg"], "zigzag.live_leg")
    for x in zz["plans"]:
        _has(x, "zigzag.plan")
    assert set(d["strategies"]) == set(STRATEGY_OF.values())
    for s in d["strategies"].values():
        _has(s, "strategy")
        for x in s["plans"]:
            _has(x, "strategy.plan")
            _num(x["zone_low"], x["zone_high"], x["sl"], x["tp1"], x["tp2"], x["expires_time"])
    ov = d["overnight"]
    assert {"version", "state", "note", "rule", "start", "end", "start_utc", "end_utc", "complete", "bars", "levels", "times_are"} <= set(ov)
    for x in ov["levels"]:
        assert {"name", "level", "time", "time_utc", "status", "status_at", "status_at_utc"} <= set(x)
        _num(x["level"], x["time"])
    assert isinstance(d["decimals"], int)


def drawable(d):
    """study id -> does the payload hold something the chart draws for it (the conditions of buildPatternShapes)."""
    w, e = d["wolfe"], d["elliott"]
    out = {
        "st-fib": d["fib"]["state"] == "OK" and len(d["fib"]["levels"]) == len(st.FIB_RATIOS),
        "st-avwap": d["avwap"]["state"] == "OK" and bool(d["avwap"]["anchors"]),
        "st-wolfe": bool(w["pattern"] or w["developing"] or w["last_finished"]),
        "st-elliott": e["state"] == "OK" and bool(e["count"]),
        "st-vp": d["vp"]["state"] == "OK" and any(r["volume"] > 0 for r in d["vp"]["rows"]),
        "st-swing": d["swing"]["state"] == "OK" and bool(d["swing"]["setups"]),
        "st-zigzag": d["zigzag"]["state"] == "OK" and len(d["zigzag"]["pivots"]) >= 2,
    }
    for pid, sid in STRATEGY_OF.items():
        out[pid] = d["strategies"][sid]["state"] == "OK" and bool(d["strategies"][sid]["plans"])
    ov = d.get("overnight") or {}
    out["st-onh"] = ov.get("state") == "OK" and [x["name"] for x in ov["levels"]] == ["ONH", "ONL"]
    return out


# ------------------------------------------------------------------ 1. the fixture's series, through the real route
def test_every_study_computes_on_every_series_the_fixture_stores(client):
    seen = {k: 0 for k in ALL_STUDIES}
    n = 0
    for sym, tfs in FixtureProvider.STORED.items():
        for tf in tfs:
            r = client.get("/api/terminal/studies", params={"symbol": sym, "tf": tf})
            assert r.status_code == 200, (sym, tf, r.text[:200])
            d = r.json()
            assert d["state"] == "OK" and d["bars_used"] == 500, (sym, tf, d["state"], d.get("note"))
            assert d["fib"]["state"] in ("OK", "NONE") and d["avwap"]["state"] == "OK" and d["vp"]["state"] == "OK"
            assert d["wolfe"]["state"] in ("OK", "DEVELOPING", "NONE") and d["elliott"]["state"] in ("OK", "UNKNOWN")
            assert d["swing"]["state"] in ("OK", "NONE") and d["zigzag"]["state"] in ("OK", "NONE")
            for sid, s in d["strategies"].items():
                assert s["state"] in ("OK", "NONE", "NOT_AVAILABLE") and (s["state"] == "OK" or s["note"]), (sym, tf, sid)
            check_keys(d)
            n += 1
            for k, v in drawable(d).items():
                seen[k] += bool(v)
    assert n == 15
    # measured on the fixture (15 series): these always draw; Wolfe draws a finished wedge on most; S3 and S4 never fire on
    # its smooth sine path (S4 also needs stored 4h bars and a weekend gap) — their proof is the drawn series below
    # The fixture series is a function of the wall clock, so HOW MANY series draw a given study moves from minute to
    # minute (a Wolfe count of 10 one minute and 9 the next made this test fail at random). What must hold at every
    # minute: the two studies that need no pattern draw everywhere, and each of the others draws on at least one
    # stored series or is proven on the series built for it (the test below, which is deterministic).
    assert all(seen[k] == n for k in ("st-avwap", "st-vp")), seen
    assert all(seen[k] >= 1 for k in ("st-elliott", "st-zigzag")), seen


# ------------------------------------------------------------------ 2. series drawn to trigger each study
@pytest.fixture(scope="module")
def payloads():
    return {name: (ss.payload("TEST", tf, b, ctx), must) for name, (tf, b, ctx, must) in ss.scenarios().items()}


def test_every_one_of_the_studies_draws_on_a_series_made_for_it(payloads):
    proven = set()
    for name, (d, must) in payloads.items():
        assert d["state"] == "OK", name
        check_keys(d)
        dr = drawable(d)
        assert all(dr[k] for k in must), (name, {k: dr[k] for k in must})
        proven |= {k for k in must if dr[k]}
    assert proven == set(ALL_STUDIES), sorted(set(ALL_STUDIES) - proven)


def test_the_drawn_series_hold_an_open_plan_for_every_study_that_draws_levels(payloads):
    """Entry / SL / TP lines are drawn only for the newest plan that is not finished: each planner has one somewhere."""
    w = payloads["wolfe_bull_live"][0]["wolfe"]["pattern"]
    assert w and w["status"] == "LIVE" and w["sl"] < w["entry"] < w["tp1"] <= w["tp2"] and w["entry_in_order"]
    s = payloads["wolfe_bear_live"][0]["wolfe"]["pattern"]
    assert s and s["side"] == "SHORT" and s["sl"] > s["entry"] > s["tp1"] >= s["tp2"]
    assert any(not x["done"] for x in payloads["zigzag_leg"][0]["zigzag"]["plans"])
    fp_open = [x for x in payloads["fib_plan_open"][0]["fib"]["plans"] if not x["done"]]
    assert fp_open and fp_open[-1]["word"] == "BUY STOP" and fp_open[-1]["status"] == "WAITING FOR ENTRY" and fp_open[-1]["recordable"]
    assert payloads["fib_plan_passed"][0]["fib"]["plans"][-1]["status"] == "ENTRY ALREADY PASSED — not recorded"
    assert any(not x["done"] for x in payloads["market_1h"][0]["swing"]["setups"])
    assert any(not x["done"] for x in payloads["trend_pullback"][0]["strategies"]["trend-pullback"]["plans"])
    assert any(not x["done"] for x in payloads["asia_sweep"][0]["strategies"]["asia-sweep"]["plans"])
    for sid in ("break-retest", "range-revert"):
        assert any(not x["done"] for x in payloads["market_1h"][0]["strategies"][sid]["plans"]), sid
    smc = [x for x in payloads["wolfe_bull_live"][0]["strategies"]["smc-ob"]["plans"] if not x["done"]]
    assert smc and smc[-1]["word"] == "SELL LIMIT" and smc[-1]["status"] == "WAITING FOR THE ENTRY"
    # v2 is never "waiting for the entry": it has no plan until the confirmation candle closes, and the plan is that close
    v2 = [x for x in payloads["smc_confirm_open"][0]["strategies"]["smc-ob-confirm"]["plans"] if not x["done"]]
    assert v2 and v2[-1]["word"] == "BUY at close" and v2[-1]["status"] == "ENTERED · open" and v2[-1]["recordable"] and v2[-1]["entry_mode"] == "at_close"
    assert v2[-1]["sl"] < v2[-1]["made_price"] < v2[-1]["tp1"] < v2[-1]["tp2"]
    assert abs((v2[-1]["tp1"] - v2[-1]["made_price"]) / (v2[-1]["made_price"] - v2[-1]["sl"]) - 1.6) < 1e-6          # TP1 is 1.6 times the risk, exactly
    days = payloads["smc_confirm_open"][0]["strategies"]["smc-ob-confirm"]["days"]
    assert days and all(d["result"].split(": ", 1)[0].split(" block ")[0] in ("BUY", "SELL") for d in days)       # every block read is accounted for in words
    ov = payloads["us_index_open"][0]["overnight"]
    assert ov["complete"] and {x["name"]: x["status"] for x in ov["levels"]} == {"ONH": "broken", "ONL": "swept"}
    assert not payloads["asia_sweep"][0]["overnight"]["complete"] and all(x["status"] == "forming" for x in payloads["asia_sweep"][0]["overnight"]["levels"])
    assert payloads["market_1h"][0]["overnight"]["state"] == "NOT AVAILABLE"                                         # no 15m bars given: never a level from 1h bars


def test_the_asian_sweep_plan_is_the_one_drawn_by_hand():
    b, ctx = ss.asia_sweep()
    (x,) = strategies.asia_sweep(b, 900, ctx)
    assert x["side"] == "LONG" and x["made_bar"] == b[-4]["t"]                 # the 07:15 UTC bar that swept the low and closed back inside
    assert abs(x["zone_low"] - (100.0 + 99.45) / 2) < 1e-9 and x["sl"] < 99.45 < x["zone_low"] < x["tp1"] <= x["tp2"]
    assert abs(x["tp2"] - 100.7) < 1e-9                                        # the previous day's high


def test_the_zigzag_leg_is_labelled_and_planned():
    d = zigzag.analyse("TEST", "15m", ss.zigzag_leg())
    assert [p["label"] for p in d["pivots"]] == ["L", "H", "HL", "HH"] and d["structure"] == "UP (HH + HL)"
    (x,) = d["plans"]
    assert x["word"] == "BUY LIMIT" and x["status"] == "WAITING FOR THE ZONE" and abs(x["zone_high"] - 110.0) < 0.11 and x["tp1"] > 116


# ------------------------------------------------------------------ 3. Wolfe wave v1, measured (rules unchanged)
@pytest.mark.parametrize("bull", [True, False])
def test_wolfe_detects_a_textbook_wedge_exactly_ten_bars_after_point_five(bull):
    for per in (8, 10, 12, 14, 20, 30):
        b = ss.wolfe_wedge(bull, per)
        i5 = 6 * per - 1                                                      # the bar whose low / high is point 5
        for n in range(i5 + 1, i5 + 1 + st.WW_L):
            assert st.wolfe(b[:n], st.atr_rma(b[:n]), 900)["log"] == [], "nothing before point 5 is a confirmed pivot"
        w = st.wolfe(b[:i5 + 1 + st.WW_L], st.atr_rma(b[:i5 + 1 + st.WW_L]), 900)
        p = w["pattern"]
        assert w["state"] == "OK" and p["direction"] == ("BULLISH" if bull else "BEARISH") and p["lag_bars"] == st.WW_L == 10, per
        assert p["points"][4]["time"] == b[i5]["t"] and p["made_bar"] == b[i5 + st.WW_L]["t"]
        # THE MEASURED FAULT: the entry is the close ten bars later — on this wedge a third of the way to TP1 has already
        gone = (p["entry"] - p["points"][4]["price"]) / (p["tp1"] - p["points"][4]["price"])
        assert 0.1 < gone < 0.6, (per, gone)


def test_wolfe_does_not_see_a_wedge_whose_legs_are_shorter_than_its_pivot_strength():
    for per in (4, 6):
        b = ss.wolfe_wedge(True, per)
        assert st.wolfe(b, st.atr_rma(b), 900)["log"] == [], per


def test_a_wedge_price_has_already_left_is_drawn_but_flagged_and_never_recorded():
    b = ss.wolfe_fast_reversal()
    p = st.wolfe(b, st.atr_rma(b), 900)["pattern"]
    assert p and p["entry"] > p["tp2"] and p["entry_in_order"] is False
    full = [{k: v for k, v in x.items() if k != "v"} for x in ss.wolfe_wedge(True, 12, rise=12)]
    lead = [{**x, "t": ss.T0 - (200 - i) * 900} for i, x in enumerate(walk(200, seed=2))]     # past the journal warm-up: only the level order can refuse it
    lead = [{k: v + (100.0 - lead[-1]["c"]) if k in "ohlc" else v for k, v in x.items() if k != "v"} for x in lead]
    logged = [q for q in st.wolfe(lead + full, st.atr_rma(lead + full), 900)["log"] if q["made_bar"] == p["made_bar"]]
    assert logged and logged[0]["entry_in_order"] is False
    assert all(f["made_bar"] != p["made_bar"] for f in st.WolfeModule().forecasts("TEST", "15m", lead + full))


def test_wolfe_four_points_is_developing_with_no_levels():
    w = st.wolfe(ss.wolfe_four_points(), st.atr_rma(ss.wolfe_four_points()), 900)
    assert w["state"] == "DEVELOPING" and w["pattern"] is None and len(w["developing"]["points"]) == 4


# ------------------------------------------------------------------ 4. awkward series: nothing crashes, unknown is said
def _flat(n=120):
    return [{"t": ss.T0 + i * 900, "o": 100.0, "h": 100.0, "l": 100.0, "c": 100.0, "v": 10.0} for i in range(n)]


@pytest.mark.parametrize("name", ["gapped", "no_volume", "flat", "minimum", "random_walk"])
def test_awkward_series_compute_without_error(name):
    b = {"gapped": lambda: gapped(n=700, seed=3), "no_volume": lambda: [{**k, "v": 0.0} for k in walk(300, seed=4)], "flat": _flat,
         "minimum": lambda: walk(st.MIN_BARS, seed=5), "random_walk": lambda: walk(500, seed=11)}[name]()
    for tf in ("15m", "1h", "4h", "1d"):
        d = ss.payload("TEST", tf, b, {"1d": [], "4h": []})
        assert d["state"] == "OK"
        check_keys(d)
    if name == "no_volume":
        assert d["avwap"]["state"] == "NOT_AVAILABLE" and d["vp"]["state"] == "NOT_AVAILABLE" and d["avwap"]["note"] and d["vp"]["note"]
    if name == "flat":
        assert d["vp"]["state"] == "NOT_AVAILABLE" and d["zigzag"]["state"] == "NONE" and not any(drawable(d)[k] for k in ALL_STUDIES if k != "st-avwap")


def test_too_few_bars_reads_not_available_for_every_study():
    d = ss.payload("TEST", "15m", walk(st.MIN_BARS - 1, seed=5), {})
    assert d["state"] == "NOT_AVAILABLE" and d["wolfe"] is None and d["swing"]["state"] == d["zigzag"]["state"] == "NOT_AVAILABLE"
    assert all(s["state"] == "NOT_AVAILABLE" for s in d["strategies"].values())


def test_none_says_when_the_rule_cannot_fire_on_this_series_at_all():
    """Strategy 4 anchors its VWAP after a 24-hour gap: a market that trades every day (the fixture's BTC, any crypto) has none.
    Strategy 2 reads sessions from bars of an hour or less. Both said only 'no setup in the loaded bars' — as if nothing had happened."""
    b = walk(300, seed=4)                                                       # no gaps
    h4 = [{"t": ss.T0 + i * 14400, "o": 100.0, "h": 101.0, "l": 99.0, "c": 100.0, "v": 1.0} for i in range(80)]
    r = strategies.analyse("range-revert", "BTC", "1h", b, {"4h": h4})
    assert r["state"] == "NONE" and "24 hours" in r["note"] and "cannot fire" in r["note"]
    a = strategies.analyse("asia-sweep", "GOLD", "4h", b, {"1d": h4})
    assert a["state"] == "NONE" and "one hour or shorter" in a["note"]
    g = strategies.analyse("range-revert", "GOLD", "1h", gapped(n=300, seed=3, every=92, hole=2 * 86400), {"4h": h4})
    assert g["state"] in ("OK", "NONE") and "cannot fire" not in g["note"]


# ------------------------------------------------------------------ 5. the payloads the web test draws
def _round(x):
    if isinstance(x, float):
        return round(x, 6)
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    return [_round(v) for v in x] if isinstance(x, list) else x


def _same(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        assert set(a) == set(b), f"{path}: keys differ {sorted(set(a) ^ set(b))}"
        for k in a:
            _same(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b), f"{path}: {len(a)} items, the file has {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            _same(x, y, f"{path}[{i}]")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        assert abs(a - b) <= 1e-4 * max(1.0, abs(a)), f"{path}: {a} != {b}"
    else:
        assert a == b, f"{path}: {a!r} != {b!r}"


def test_the_web_test_draws_exactly_what_the_adapter_sends(payloads):
    doc = json.loads(json.dumps(_round({"note": "written by adapter/tests/test_studies_all_work.py — do not edit by hand",
                                        "scenarios": {name: {"must_draw": must, "payload": d} for name, (d, must) in payloads.items()}})))
    if os.environ.get("SMT_WRITE_STUDY_FIXTURES"):
        WEB_FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        WEB_FIXTURE.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    assert WEB_FIXTURE.exists(), "run once with SMT_WRITE_STUDY_FIXTURES=1"
    _same(doc, json.loads(WEB_FIXTURE.read_text()))
