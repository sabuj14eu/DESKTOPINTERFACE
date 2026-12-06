"""v18.13 — the corrected engine BESIDE the v18.12 port.

What these tests pin:
  * with no correction the engine is the v18.12 port BYTE FOR BYTE (hashes taken from the engine before v18.13 existed);
  * each named correction, alone, changes exactly what docs/V18.md says on a series built for it, and nothing else;
  * the two populations never share a row, a query or a journal module;
  * the collect route's default answer is what it was; the corrected record is reached only by naming it;
  * the second engine run reads nothing more from SignalMesh.
All series are made up (tests/v1813_series.py): a MECHANISM is proven here, never a trading result."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path

import pytest

import v1813_series as S
from signalmesh_terminal.v18 import engine, service

FIVE = sorted(engine.V1813_FIXES)
# sha256 of json.dumps(engine.run(...), sort_keys=True, default=str) on commit 4575e15 — before `fixes` existed
GOLDEN = {"GOLD": "5f3466971af4c8cb9f7f6daced527e6cf9819b42714c0b9b2e8d328075c72e7b",
          "BTC": "4d054e71459b1aa82312ef0179862882c8f45a63012172fa145e3a3898c6dee2",
          "USDJPY": "e55cebcb63e730d2253311c79e70401a66520d2ea20c5383ad172d7b6791e112",
          "US30": "11a1db248e6e6e7c30826937d05c49676d02a9e814badedc758a1eb2e04e20e7",
          "SILVER": "f394f05d76fcdd379dce0c486a8b8a0072998ec41c58c4bb203187122e73128f"}


def run(s, fixes=None, cfg=None, **kw):
    ticker, bars, ctx, mintick = s
    d: dict = {}
    r = engine.run(ticker, "15m", bars, ctx, cfg, mintick=mintick, fixes=fixes, diag=d, **kw)
    return r, d


def same(cmp) -> bool:
    return all(c["identical"] == c["base"] == c["other"] for c in cmp.values())


# ------------------------------------------------------------------ no correction = the Pine port, byte for byte
@pytest.mark.parametrize("name", list(GOLDEN))
def test_without_a_correction_the_engine_is_the_v1812_port_byte_for_byte(name):
    ticker, bars, ctx, mintick = S.plain(name)
    for kw in ({}, {"fixes": None}, {"fixes": ()}, {"fixes": frozenset()}):
        r = engine.run(ticker, "15m", bars, ctx, mintick=mintick, **kw)
        # The known-answer release ADDED one key to the terminal's parsed record of a PULLBACK fire (armed_and_fired_same_bar). The hashes are
        # NOT re-made: with that one key taken out, the output is still the bytes of commit 4575e15 — nothing else moved.
        assert all(engine.SAME_BAR_KEY in f["payload"] for f in r["fires"] if f["type"] == "PULLBACK")
        for f in r["fires"]:
            f["payload"].pop(engine.SAME_BAR_KEY, None)
        assert hashlib.sha256(json.dumps(r, sort_keys=True, default=str).encode()).hexdigest() == GOLDEN[name], kw
    assert r["engine"] == "v18.12-terminal-1" and "fixes" not in r and "population" not in r


def test_the_names():
    assert engine.population(None) == "v18.12" and engine.engine_name(None) == engine.ENGINE_VERSION == "v18.12-terminal-1"
    assert engine.population(engine.V1813_FIXES) == "v18.13" and engine.engine_name(engine.V1813_FIXES) == "v18.13-terminal-1"
    assert engine.population(engine.V1813_PB_FILL) == "v18.13+pb_fill" and engine.engine_name(engine.V1813_PB_FILL) == "v18.13-terminal-1+pb_fill"
    assert engine.population({"tickers"}) == "v18.12+tickers" and engine.engine_name({"tickers"}) == "v18.12-terminal-1+tickers"
    assert "pb_fill" not in engine.V1813_FIXES, "pb_fill is a design change: never part of v18.13's default set"
    with pytest.raises(ValueError):
        engine.run("GOLD", "15m", [], {}, fixes={"make_money"})


@pytest.mark.parametrize("fix", FIVE)
def test_one_correction_alone_changes_no_level_on_a_plain_market(fix):
    """On the five plain synthetic markets no correction moves an entry, a stop or a target, adds or removes a fire.
    (trend_age may change the trend_age FIELD; ny_trap the trap_bias FIELD.)"""
    for name in S.PLAIN:
        s = S.plain(name)
        cmp = service.compare(run(s)[0]["fires"], run(s, {fix})[0]["fires"])
        for kind, c in cmp.items():
            assert c["added"] == c["removed"] == c["changed_level"] == 0, (name, kind, c)
            assert set(c["fields"]) <= {"trend_age", "trap_bias"}, (name, kind, c)


def test_a_corrected_fire_keeps_the_pines_keys_in_order_and_appends_its_engine_and_corrections():
    s = S.plain("GOLD")
    a, b = run(s)[0]["fires"], run(s, engine.V1813_FIXES)[0]["fires"]
    assert len(a) == len(b) > 0
    for fa, fb in zip(a, b):
        ka, kb = list(json.loads(fa["alert"])), list(json.loads(fb["alert"]))
        assert kb == ka + ["engine", "fixes"]                               # append-only: nothing renamed, removed or moved
        p = fb["payload"]
        assert p["engine"] == "v18.13-terminal-1" and p["fixes"] == ",".join(FIVE) and p["pine_ver"] == "18.13"
        assert fa["payload"]["pine_ver"] == "18.12" and "engine" not in fa["payload"]
        if fb["type"] == "SMART_SCALP":                                      # item 7: score and grade stay on every fire
            assert isinstance(p["score"], int) and isinstance(p["adj_score"], int) and p["grade"] in ("A+", "A", "B", "C", "D")


# ------------------------------------------------------------------ tickers (Pine 450 / 463)
def test_tickers_us100_is_the_pines_nasdaq_market_and_fires():
    s = S.named("US100")
    r12, _ = run(s)
    assert r12["market"] == "UNKNOWN" and not r12["symbol_allowed"] and r12["fires"] == []
    r, _ = run(s, {"tickers"})
    assert r["market"] == "NAS100" and r["symbol_allowed"] and len(r["fires"]) > 0
    twin, _ = run(S.named("NAS100"))                                          # the same bars on a chart the Pine DOES recognise
    assert same(service.compare([{**f, "payload": {**f["payload"], "symbol": "US100"}} for f in twin["fires"]], r["fires"]))


def test_tickers_oil_is_recognised_but_the_pines_whitelist_keeps_it_off_by_default():
    s = S.named("OIL")
    assert run(s)[0]["market"] == "UNKNOWN"
    r, _ = run(s, {"tickers"})
    assert r["market"] == "Oil WTI" and not r["symbol_allowed"] and r["fires"] == []      # wlOil is OFF in the Pine
    on, _ = run(s, {"tickers"}, {"wlOil": True})
    assert on["symbol_allowed"] and len(on["fires"]) > 0
    both, _ = run(s, engine.V1813_FIXES, {"wlOil": True})
    assert both["symbol_allowed"] and len(both["fires"]) == len(on["fires"])
    assert engine.auto_market("SOIL", True) == "UNKNOWN" and engine.auto_market("OIL") == "UNKNOWN"   # the NAME, exactly; off = the Pine


# ------------------------------------------------------------------ whitelist_exact (Pine 463)
def test_whitelist_exact_btcdom_is_not_btc():
    s = S.named("BTCDOM")
    r12, _ = run(s)
    assert r12["symbol_allowed"] and len(r12["fires"]) > 0                    # the Pine: "BTC" is inside "BTCDOM"
    r, _ = run(s, {"whitelist_exact"})
    assert not r["symbol_allowed"] and r["fires"] == []
    assert same(service.compare(run(S.plain("BTC"))[0]["fires"], run(S.plain("BTC"), {"whitelist_exact"})[0]["fires"]))


def test_whitelist_exact_names_instruments():
    cfg = dict(engine.DEFAULTS)
    ok = lambda t, **kw: engine.symbol_allowed({**cfg, **kw}, t, engine.auto_market(t), exact=True)   # noqa: E731
    for t in ("XAUUSD", "GOLD", "SILVER", "BTC", "BTCUSD", "BTCUSDT", "BTCUSDT.P", "ETH", "USDJPY", "US30", "DJI", "NAS100", "NDX"):
        assert ok(t), t
    for t in ("BTCDOM", "ETHFI", "ETHBTC", "XAUUSDX", "EURUSD", "USOIL", "XRP", "DXY"):      # the last four: their switch is off
        assert not ok(t), t
    assert ok("EURUSD", wlEURUSD=True) and ok("WTICO", wlOil=True) and ok("BTCDOM", ssWhitelistOnly=False)
    assert engine.instrument_of("btcusdt.p") == "BTCUSDT"
    # every exact name is one the Pine's own substring test accepts: the correction can only narrow
    for k, names in engine.WL_EXACT.items():
        for t in names:
            # (US100: the Pine's whitelist knows the name, its autoMarket does not — that is fault 2, not this one)
            assert engine.symbol_allowed({**cfg, k: True}, t, "a recognised market"), (k, t)


# ------------------------------------------------------------------ dxy_squelch (Pine 600-602)
def test_dxy_squelch_the_port_already_reads_each_bars_own_close():
    s = S.dxy_chaos()
    (a, da), (b, db) = run(s), run(s, {"dxy_squelch"})
    assert same(service.compare(a["fires"], b["fires"])) and da["squelched_bars"] == db["squelched_bars"] == 1


def test_dxy_squelch_one_chaotic_minute_does_not_silence_the_rest_of_a_loaded_history():
    s = S.dxy_chaos()
    load = s[1][-1]["t"] + 900 + 3600                                          # the chart "loaded" an hour after the last bar
    port, _ = run(s)
    tv, dtv = run(s, None, loaded_at=load)                                     # the Pine's timenow on historical bars
    assert dtv["squelched_bars"] == len(s[1]) - S.CHAOS_BAR
    assert tv["fires"] and all(f["bar"] < S.CHAOS_BAR for f in tv["fires"])    # nothing fires from the chaos bar on
    assert any(f["bar"] > S.CHAOS_BAR for f in port["fires"])
    fx, dfx = run(s, {"dxy_squelch"}, loaded_at=load)
    assert dfx["squelched_bars"] == 1
    # with the correction the load time no longer matters: the fires are the port's own (fired_at aside, which is timenow)
    at_close = [{**f, "payload": {**f["payload"], "fired_at": (f["bar_time"] + 900) * 1000}} for f in fx["fires"]]
    assert same(service.compare(port["fires"], at_close))
    other, _ = run(s, {"dxy_squelch"}, loaded_at=load + 86400)
    assert [f["payload"]["signal_id"] for f in other["fires"]] == [f["payload"]["signal_id"] for f in fx["fires"]]


# ------------------------------------------------------------------ trend_age (Pine 1517-1520)
def test_trend_age_is_unknown_until_a_flip_was_seen_whatever_the_load():
    full, late = S.no_h1_flip(), S.no_h1_flip(start=200)
    age = lambda r: {(f["bar_time"], f["type"], f["direction"]): f["payload"]["trend_age"] for f in r["fires"]}   # noqa: E731
    a, b = age(run(full)[0]), age(run(late)[0])
    common = a.keys() & b.keys()
    assert common and all(a[k] - b[k] == 200 for k in common)                 # the Pine: bars since the LOAD
    (ra, da), (rb, _) = run(full, {"trend_age"}), run(late, {"trend_age"})
    a, b = age(ra), age(rb)
    assert (a.keys() & b.keys()) == common and all(a[k] is None and b[k] is None for k in common)
    assert da["trend_age_unknown_bars"] == len(full[1])
    assert all('"trend_age":NaN' in f["alert"] for f in ra["fires"])           # the key stays (append-only); the value says unknown


def test_trend_age_counts_from_a_real_flip_and_agrees_with_the_pine_after_it():
    s = S.plain("GOLD")
    a, (b, d) = run(s)[0], run(s, {"trend_age"})
    assert 0 < d["trend_age_unknown_bars"] < 100
    for fa, fb in zip(a["fires"], b["fires"]):
        assert fb["payload"]["trend_age"] in (None, fa["payload"]["trend_age"])


def test_trend_age_feeds_the_payload_and_nothing_else():
    """Every consumer of trend_age, pinned: the engine computes it and puts it in the shared payload tail. No gate, no
    score, no grade and no table reads it — so UNKNOWN cannot open or close a fire."""
    src = Path(engine.__file__).read_text()
    uses = [ln.strip() for ln in src.splitlines() if "trendAge" in ln and not ln.strip().startswith("#")]
    assert len(uses) == 3 and sum(ln.startswith("trendAge = ") for ln in uses) == 2
    assert [ln for ln in uses if not ln.startswith("trendAge = ")][0].startswith('v88T = {"pine_ver": pineVer') and '"trend_age": trendAge' in src
    pine = (Path(__file__).parent / "fixtures" / "pine" / "BrotherSniperULTIMATE_v18_FINAL_v6.pine").read_text()
    assert len(re.findall(r"\btrendAge\b", pine)) == 2                          # line 1520 (defined) and line 1576 (v88T)


# ------------------------------------------------------------------ ny_trap (Pine 1881 / 1953-1956)
def test_ny_trap_is_dead_in_the_pine_and_alive_with_the_correction():
    s = S.london_sweep()
    (a, da), (b, db) = run(s), run(s, {"ny_trap"})
    row = lambda r: next(x for x in r["panels"]["main"]["rows"] if x[0][0] == "Trap Detector")   # noqa: E731
    assert da["trap_bars"] == 0 and row(a)[1][0] == "—"
    assert db["trap_bars"] == 1 and row(b)[1][0] == "BEARISH-REV" and "London H swept" in row(b)[2][0]
    assert same(service.compare(a["fires"], b["fires"]))                       # the detector is information: it gates nothing
    for name in S.PLAIN:                                                       # and in the Pine it never fires, on anything
        assert run(S.plain(name))[1]["trap_bars"] == 0


def test_ny_trap_reaches_a_fires_payload():
    s = S.trap_on_fire()
    a, b = run(s)[0], run(s, {"ny_trap"})[0]
    assert all(f["payload"].get("trap_bias", "—") == "—" for f in a["fires"])
    hit = [f for f in b["fires"] if f["payload"].get("trap_bias", "—") != "—"]
    assert len(hit) == 1 and hit[0]["type"] == "SMART_SCALP"
    cmp = service.compare(a["fires"], b["fires"])
    assert cmp["SMART_SCALP"]["fields"] == {"trap_bias": 1} and cmp["SMART_SCALP"]["changed_level"] == 0 and cmp["PULLBACK"]["fields"] == {}


def test_ny_trap_the_literal_reading_would_still_be_dead():
    """'Test prvLon, THEN update it' is not enough: since v18.10 prvLon follows recLon (London and not New York), which
    ends when New York opens — hours before `not inLondon`. On no 15m bar of a whole year is the Pine's test
    `not inLondon and prvLon[1]` true. So the correction tests the end of the RECORDING instead."""
    lon = lambda t: engine.in_session(t, "0800", "1700", engine.LONDON)        # noqa: E731
    ny = lambda t: engine.in_session(t, "0800", "1700", engine.NY)             # noqa: E731
    hits = ended = 0
    for k in range(366 * 96):
        t = S.T0 + k * 900
        rec_prev = lon(t - 900) and not ny(t - 900)
        hits += int(not lon(t) and rec_prev)
        ended += int(rec_prev and not (lon(t) and not ny(t)))
    assert hits == 0 and ended == 366


# ------------------------------------------------------------------ pb_fill (design change; its own population)
def test_pb_fill_alerts_when_the_level_arms_and_tells_the_resting_orders_fate():
    s = S.plain("GOLD")
    r13, _ = run(s, engine.V1813_FIXES)
    r, d = run(s, engine.V1813_PB_FILL)
    assert r["population"] == "v18.13+pb_fill" and r["engine"] == "v18.13-terminal-1+pb_fill"
    alerts = [f for f in r["fires"] if f["type"] == "PULLBACK"]
    ends = [f for f in r["fires"] if f["type"] in ("PULLBACK_FILL", "PULLBACK_CANCEL")]
    assert len(alerts) > sum(1 for f in r13["fires"] if f["type"] == "PULLBACK") > 0
    bars = s[1]
    for f in alerts:
        p = f["payload"]
        assert p["order"] == "RESTING_LIMIT" and 0 < p["expires_bars"] <= engine.DEFAULTS["pbExpiry"]
        c = bars[f["bar"]]["c"]
        assert (p["entry"] < c) if f["direction"] == "BUY" else (p["entry"] > c)          # a limit on the right side of the market
        assert (p["sl"] < p["entry"] < p["tp1"] <= p["tp2"]) if f["direction"] == "BUY" else (p["sl"] > p["entry"] > p["tp1"] >= p["tp2"])
        assert list(json.loads(f["alert"]))[-4:] == ["engine", "fixes", "order", "expires_bars"]
    ids = {f["payload"]["signal_id"]: f for f in alerts}
    refs = [f["payload"]["ref"] for f in ends]
    assert len(refs) == len(set(refs)) and set(refs) <= set(ids)               # one fate per alert, never an orphan
    assert d["pb_resting_filled"] == sum(f["type"] == "PULLBACK_FILL" for f in ends) > 0
    assert d["pb_resting_cancelled"] == sum(f["type"] == "PULLBACK_CANCEL" for f in ends) > 0
    for f in ends:
        a = ids[f["payload"]["ref"]]
        assert f["bar"] > a["bar"] and f["payload"]["entry"] == a["payload"]["entry"]
        b = bars[f["bar"]]
        if f["type"] == "PULLBACK_FILL":
            assert (b["l"] <= a["payload"]["entry"]) if a["direction"] == "BUY" else (b["h"] >= a["payload"]["entry"])
            between = bars[a["bar"] + 1:f["bar"]]                             # and no earlier bar had traded it
            assert all((x["l"] > a["payload"]["entry"]) if a["direction"] == "BUY" else (x["h"] < a["payload"]["entry"]) for x in between)
        else:
            assert f["payload"]["reason"].split(" ")[0] in ("TREND", "EXPIRED", "GAPPED")
    # SMART_SCALP is untouched by the design change (trades_today counts alerts, so that one field may differ)
    c = service.compare(r13["fires"], r["fires"])["SMART_SCALP"]
    assert c["added"] == c["removed"] == c["changed_level"] == 0 and set(c["fields"]) <= {"trades_today"}


# ------------------------------------------------------------------ the store: two populations, never one row
@pytest.fixture(scope="module")
def pair():
    s = S.plain("GOLD")
    a, b, c = run(s)[0], run(s, engine.V1813_FIXES)[0], run(s, engine.V1813_PB_FILL)[0]
    cov = {"coverage": {"chart": {"state": "OK"}}}
    return {**a, **cov}, {**b, **cov}, {**c, **cov}


def test_the_two_populations_never_share_a_row(tmp_path, pair):
    r12, r13, _ = pair
    st = service.Store(tmp_path / "v18.sqlite")
    for f in r12["fires"]:
        assert st.record("GOLD", "15m", f, "BACKFILL", r12["engine"])
    for f in r13["fires"]:
        assert st.record("GOLD", "15m", f, "BACKFILL", r13["engine"], population="v18.13")
        assert st.record("GOLD", "15m", f, "LIVE", r13["engine"], population="v18.13") is False        # written once
    base, fixed = st.rows(), st.rows(population="v18.13")
    assert len(base) == len(r12["fires"]) and len(fixed) == len(r13["fires"])
    assert all(r["engine"] == "v18.12-terminal-1" and "fixes" not in r and "engine" not in r["payload"] for r in base)
    assert all(r["engine"] == "v18.13-terminal-1" and r["population"] == "v18.13" and r["fixes"] == FIVE and r["mode"] == "BACKFILL" for r in fixed)
    assert not {r["id"] for r in base} & {r["id"] for r in fixed}
    assert st.rows(population="v18.12") == base and st.rows(population="v18.13+pb_fill") == []
    assert st.counts() == {"BACKFILL": len(base)} and st.counts("v18.13") == {"BACKFILL": len(fixed)}
    # neither kind of fire can be written among the other's rows
    with pytest.raises(ValueError):
        st.record("GOLD", "15m", r13["fires"][0], "LIVE", r13["engine"])
    with pytest.raises(ValueError):
        st.record("GOLD", "15m", r12["fires"][0], "LIVE", r12["engine"], population="v18.13")
    db = sqlite3.connect(str(tmp_path / "v18.sqlite"))
    for sql in ("UPDATE fires_variant SET mode='LIVE'", "DELETE FROM fires_variant", "UPDATE fires SET mode='LIVE'", "DELETE FROM fires",
                "INSERT INTO fires_variant SELECT 'x', 'v18.12', signal_id, symbol, tf, type, direction, bar_time, bar_close, recorded_at, mode, engine, 'a', alert, payload FROM fires LIMIT 1"):
        with pytest.raises(sqlite3.DatabaseError):
            db.execute(sql)


def test_record_pass_reports_the_v1812_pass_as_before_and_the_variants_apart(tmp_path, pair):
    r12, r13, rpf = pair
    now = r12["through_bar"] + 900 + 60
    plain_store, st = service.Store(tmp_path / "a.sqlite"), service.Store(tmp_path / "b.sqlite")
    before = service.record_pass(plain_store, lambda s, tf: r12, ["GOLD"], ["15m"], now=now)
    vout: dict = {}
    out = service.record_pass(st, lambda s, tf: r12, ["GOLD"], ["15m"], now=now, variants_out=vout,
                              variants={"v18.13": lambda s, tf: r13, "v18.13+pb_fill": lambda s, tf: rpf})
    assert {k: v for k, v in out.items() if k != "at"} == {k: v for k, v in before.items() if k != "at"}
    strip = lambda rows: [{k: v for k, v in r.items() if k != "recorded_at"} for r in rows]   # noqa: E731
    assert strip(st.rows()) == strip(plain_store.rows())                       # the v18.12 rows are what they would have been alone
    kept = [f for f in r13["fires"] if f["bar"] >= service.WARMUP_BARS]
    assert vout["v18.13"]["recorded"] == len(kept) == len(st.rows(population="v18.13")) and not vout["v18.13"]["errors"]
    pf = st.rows(population="v18.13+pb_fill")
    assert pf and {r["type"] for r in pf} <= {"PULLBACK", "PULLBACK_FILL", "PULLBACK_CANCEL"} and {r["mode"] for r in pf} <= {"LIVE", "BACKFILL"}
    # a variant that breaks is reported in ITS summary and changes nothing in the v18.12 pass
    def boom(s, tf):
        raise OSError("disk full")
    v2: dict = {}
    again = service.record_pass(st, lambda s, tf: r12, ["GOLD"], ["15m"], now=now, variants={"v18.13": boom}, variants_out=v2)
    assert again["errors"] == [] and again["already_held"] == before["recorded"] and "OSError" in v2["v18.13"]["errors"][0]
    # and a result of the wrong engine is refused, not filed
    v3: dict = {}
    service.record_pass(st, lambda s, tf: r12, ["GOLD"], ["15m"], now=now, variants={"v18.13": lambda s, tf: r12}, variants_out=v3)
    assert v3["v18.13"]["recorded"] == 0 and "the engine answered" in v3["v18.13"]["errors"][0]


def test_the_corrected_engine_has_its_own_journal_modules(pair):
    from signalmesh_terminal.journal import validate
    r12, r13, _ = pair
    last = r13["through_bar"] + 960
    bars = [{"t": f["bar_time"], "c": f["payload"]["entry"]} for f in r13["fires"]]
    seen = set()
    for kind, name in (("PULLBACK", "v1813-pullback"), ("SMART_SCALP", "v1813-smart-scalp")):
        m = service.V18JournalModule(kind, lambda s, tf: r13, live_now=last, population="v18.13")
        assert m.name == name and m.method_version == "v18.13-terminal-1"
        rows = m.forecasts("GOLD", "15m", bars)
        assert len(rows) == sum(1 for f in r13["fires"] if f["type"] == kind) > 0
        for r in rows:
            v = validate({**r, "symbol": "GOLD", "timeframe": "15m", "module": m.name, "method_version": m.method_version})
            assert v["horizon_bars"] == 48 and r["pattern"].startswith("v18.13 ") and r["detail"]["fixes"] == FIVE and r["detail"]["population"] == "v18.13"
            seen.add(m.name)
        with pytest.raises(ValueError):                                         # it will not file the Pine port's fires as its own
            service.V18JournalModule(kind, lambda s, tf: r12, live_now=last, population="v18.13").forecasts("GOLD", "15m", bars)
        old = service.V18JournalModule(kind, lambda s, tf: r12, live_now=last)
        assert old.name in ("v18-pullback", "v18-smart-scalp") and old.method_version == "v18.12-terminal-1"
        assert all(r["pattern"].startswith("v18 ") and "fixes" not in r["detail"] for r in old.forecasts("GOLD", "15m", bars))
        with pytest.raises(ValueError):
            service.V18JournalModule(kind, lambda s, tf: r13, live_now=last).forecasts("GOLD", "15m", bars)
    assert seen == {"v1813-pullback", "v1813-smart-scalp"}
    with pytest.raises(AssertionError):                                         # pb_fill has no journal module (score-v1 cannot honour a cancel)
        service.V18JournalModule("PULLBACK", lambda s, tf: r13, population="v18.13+pb_fill")


# ------------------------------------------------------------------ the routes
@pytest.fixture
def box(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from signalmesh_terminal import routes
    from signalmesh_terminal.main import create_app
    monkeypatch.setenv("SMT_PROVIDER", "fixture")
    monkeypatch.setenv("SMT_ENV", "test")
    monkeypatch.setenv("SMT_AUTH", "open")
    monkeypatch.setenv("SMT_ACCESS_TOKEN", "")
    monkeypatch.setenv("SMT_WEB_DIST", "/nonexistent")
    monkeypatch.setenv("SMT_JOURNAL_PATH", str(tmp_path / "j.sqlite"))
    monkeypatch.setenv("SMT_V18_RECORDER", "false")
    monkeypatch.setenv("SMT_JOURNAL_RECORDER", "false")
    monkeypatch.setenv("SMT_V18_SYMBOLS", "GOLD,BTC")

    def make(variants: str | None = None):
        if variants is not None:
            monkeypatch.setenv("SMT_V18_VARIANTS", variants)
        routes.reset_for_tests()
        return TestClient(create_app()), routes
    yield make
    routes.reset_for_tests()


def test_the_collect_routes_default_answer_is_what_it_was(box, monkeypatch):
    c, routes = box()
    routes.v18_recorder().pass_once()
    monkeypatch.setattr(routes, "_now", lambda: "2026-12-01T00:00:00+00:00")
    st, rec = routes.v18_store(), routes.v18_recorder()
    assert len(st.rows()) > 0 and len(st.rows(population="v18.13")) > 0, "both engines must have recorded, or this proves nothing"
    # the answer exactly as the route built it before v18.13 existed
    was = {"as_of": "2026-12-01T00:00:00+00:00",
           "wall": ("BROTHER SNIPER v18.12 — the TradingView indicator recalculated by the terminal on SignalMesh's closed bars. "
                    # 2.28.0: the last clause was "sends it nowhere" — no longer the whole truth once a Telegram notice can go out
                    "A fire is a record of what the Pine's alert() would have sent; this terminal sends it to no broker, bridge or brain."),
           "engine": "v18.12-terminal-1", "pine_ver": "18.12",
           "live_rule": "LIVE = first recorded within 2 bars of its bar's close; BACKFILL = calculated later from stored bars. Never pooled.",
           "state": "OK", "counts": st.counts(),
           "recorder": {"running": False, "passes": 1, "interval_s": 60.0, "tfs": ["15m"], "last": rec.last},
           "rows": st.rows("", "", 0, 500)}
    for url in ("/api/terminal/v18/signals", "/api/terminal/v18/signals?engine=v18.12"):
        got = c.get(url)
        assert got.status_code == 200 and got.content == json.dumps(was, separators=(",", ":"), ensure_ascii=False).encode(), url
    # `warmup_skipped` is written only when a pass skipped a warm-up fire, and the fixture's bars move with the
    # wall clock: some hours there is one, some hours none. The other keys and their order are the contract.
    keys = ["at", "recorded", "already_held", "errors", "runs"]
    assert list(rec.last) in (keys, keys + ["warmup_skipped"])
    row = was["rows"][0]
    assert list(row) == ["id", "signal_id", "symbol", "tf", "type", "direction", "bar_time", "bar_close", "recorded_at", "mode", "engine", "alert",
                         "payload", "bar_time_utc", "bar_close_utc"]
    assert all(r["engine"] == "v18.12-terminal-1" and r["payload"]["pine_ver"] == "18.12" and "fixes" not in r["payload"] for r in was["rows"])
    assert c.get("/api/terminal/v18/signals?symbol=GOLD&tf=15m&limit=3").json()["rows"] == st.rows("GOLD", "15m", 0, 3)


def test_the_corrected_record_is_reached_only_by_naming_it(box):
    c, routes = box()
    routes.v18_recorder().pass_once()
    d = c.get("/api/terminal/v18/signals?engine=v18.13").json()
    assert d["state"] == "OK" and d["population"] == "v18.13" and d["engine"] == "v18.13-terminal-1" and d["base_engine"] == "v18.12-terminal-1"
    assert d["fixes"] == FIVE and d["tradingview_twin"] is False and d["sends"] == "nothing" and d["journal_modules"] == ["v1813-pullback", "v1813-smart-scalp"]
    assert d["rows"] and all(r["population"] == "v18.13" and r["engine"] == "v18.13-terminal-1" and r["fixes"] == FIVE and r["mode"] in ("LIVE", "BACKFILL")
                             and r["payload"]["engine"] == "v18.13-terminal-1" for r in d["rows"])
    assert d["recorder"]["last"]["recorded"] == sum(d["counts"].values()) and not d["recorder"]["last"]["errors"]
    base = c.get("/api/terminal/v18/signals").json()
    assert not {r["id"] for r in base["rows"]} & {r["id"] for r in d["rows"]}
    off = c.get("/api/terminal/v18/signals", params={"engine": "v18.13+pb_fill"}).json()
    assert off["state"] == "SWITCHED_OFF" and off["rows"] == [] and off["journal_modules"] == []
    assert c.get("/api/terminal/v18/signals?engine=v19").status_code == 400
    # the chart route: the corrected engine's fires and tables for the same bars, labelled, no drawing
    v = c.get("/api/terminal/v18?symbol=GOLD&tf=15m&engine=v18.13").json()
    p = c.get("/api/terminal/v18?symbol=GOLD&tf=15m").json()
    assert v["population"] == "v18.13" and v["engine"] == "v18.13-terminal-1" and "drawing" not in v and "NO TradingView twin" in v["wall"]
    assert v["through_bar"] == p["through_bar"] and p["engine"] == "v18.12-terminal-1" and "population" not in p and "drawing" in p
    assert set(v["vs_v1812"]) == {"PULLBACK", "SMART_SCALP"} and v["engine_cpu_ms"] > 0 and any("NO TradingView twin" in x for x in v["parity"])
    assert c.get("/api/terminal/v18", params={"symbol": "GOLD", "tf": "15m", "engine": "v18.13+pb_fill"}).status_code == 503      # not switched on
    for path in ("/api/terminal/v18", "/api/terminal/v18/signals"):
        assert c.post(path, json={}).status_code == 405


def test_the_second_engine_reads_nothing_more_from_signalmesh(box, monkeypatch):
    def reads(variants):
        c, routes = box(variants)
        calls = []
        real = routes.provider().candles
        monkeypatch.setattr(routes.provider(), "candles", lambda s, tf, n: (calls.append((s, tf, n)), real(s, tf, n))[1])
        routes.v18_recorder().pass_once()
        for pop in [x for x in variants.split(",") if x]:
            routes._v18_compute_variant("GOLD", "15m", pop)
        routes._v18_compute("GOLD", "15m")
        return sorted(calls), routes.v18_store().counts(), {p: routes.v18_store().counts(p) for p in ("v18.13", "v18.13+pb_fill")}
    alone, n_alone, v_alone = reads("")
    both, n_both, v_both = reads("v18.13,v18.13+pb_fill")
    assert alone == both and len(alone) > 0                                    # the same upstream reads, to the call
    assert n_alone == n_both and v_alone == {"v18.13": {}, "v18.13+pb_fill": {}}
    assert sum(v_both["v18.13"].values()) > 0 and sum(v_both["v18.13+pb_fill"].values()) > 0


def test_the_recorders_know_the_corrected_modules_and_a_bad_setting_is_refused(box):
    _, routes = box()
    names = [m.name for m in routes.recorder().modules]
    assert names.count("v18-pullback") == names.count("v18-smart-scalp") == names.count("v1813-pullback") == names.count("v1813-smart-scalp") == 1
    assert list(routes.v18_recorder().variants) == ["v18.13"]
    _, routes = box("v18.13,v18.13+pb_fill")
    assert list(routes.v18_recorder().variants) == ["v18.13", "v18.13+pb_fill"]
    assert not [m.name for m in routes.recorder().modules if m.name.startswith("v1813pf")]
    _, routes = box("")
    assert routes.v18_recorder().variants == {} and not [m.name for m in routes.recorder().modules if m.name.startswith("v1813")]
    c, routes = box("v18.14")
    with pytest.raises(routes.V18ConfigError):
        routes._v18_populations()
    assert routes.v18_recorder().variants == {}                                 # refused loudly in the log; the Pine port still records
    assert c.get("/api/terminal/v18/signals").status_code == 200


def test_nothing_in_v18_can_send_and_the_brokers_are_untouched():
    root = Path(engine.__file__).parent
    for p in root.glob("*.py"):
        t = p.read_text()
        for word in ("requests.", "httpx", "urllib", "socket", "smtplib", "webhook(", ".post("):
            assert word not in t, f"{p.name} must not be able to send anything ({word})"
    routes_src = (root.parent / "routes.py").read_text()
    assert not re.search(r'@router\.(post|put|patch|delete)\("/v18', routes_src)


# ------------------------------------------------------------------ the Decision panel's card (GET /api/terminal/v18/latest)
def test_the_decision_card_reads_the_record_per_population_and_says_what_it_is(box):
    c, routes = box()
    cold = c.get("/api/terminal/v18/latest?symbol=GOLD").json()
    assert cold["recorder"]["state"] == "OFF" and "nothing new is recorded" in cold["recorder"]["note"]
    assert [b["population"] for b in cold["populations"]] == ["v18.12", "v18.13"]
    assert all(b["market"] == "UNKNOWN" and b["fires"] == {"PULLBACK": None, "SMART_SCALP": None} for b in cold["populations"])   # no fire recorded: said, not blank
    routes.v18_recorder().pass_once()
    routes.recorder().pass_once()                                             # the journal scores what it saw
    d = c.get("/api/terminal/v18/latest?symbol=gold").json()
    assert d["symbol"] == "GOLD" and d["sends"] == "nothing"
    assert d["wall"] == "Terminal's recalculated Pine fire — not a TradingView alert, not a SignalMesh or council decision, no order is sent."
    a, b = d["populations"]
    assert a["label"] == "v18.12 — the Pine as it is" and a["engine"] == "v18.12-terminal-1" and a["fixes"] == [] and a["tradingview_twin"] is True
    assert b["label"] == "v18.13 — corrected (no TradingView twin)" and b["engine"] == "v18.13-terminal-1" and b["fixes"] == FIVE and b["tradingview_twin"] is False
    assert a["parity_proven"] is False and a["market"] == b["market"] == "LIVE"
    st = routes.v18_store()
    for blk, pop in ((a, ""), (b, "v18.13")):
        f, row = blk["fires"]["PULLBACK"], st.newest("GOLD", "PULLBACK", pop)
        assert f and f["engine"] == blk["engine"] == row["engine"] and f["signal_id"] == row["signal_id"] and f["mode"] in ("LIVE", "BACKFILL")
        assert (f["entry"], f["sl"], f["tp1"], f["tp2"], f["rr"], f["grade"]) == tuple(row["payload"][k] for k in ("entry", "sl", "tp1", "tp2", "rr", "grade"))
        assert f["age_min"] >= 0 and f["bar_close"] == f["bar_time"] + 900
        # the same-bar flag is the record's own, a plain true / false on every newly recorded PULLBACK fire
        assert f["armed_and_fired_same_bar"] is row["payload"]["armed_and_fired_same_bar"] and isinstance(f["armed_and_fired_same_bar"], bool)
        assert "armed_and_fired_same_bar" not in json.loads(row["alert"])          # the Pine's string is untouched
        assert f["journal"] is None or (f["journal"]["rule"] == "score-v1" and f["journal"]["module"] == ("v18-pullback" if not pop else "v1813-pullback"))
        assert f["journal"] or f["journal_note"]
        assert blk["fires"]["SMART_SCALP"] is None or blk["fires"]["SMART_SCALP"]["type"] == "SMART_SCALP"
    assert any(blk["fires"]["PULLBACK"]["journal"] for blk in (a, b)), "the fixture journal should hold at least one of the newest fires"
    # an instrument the recorder does not list, and a write, are both answered honestly
    other = c.get("/api/terminal/v18/latest?symbol=SILVER").json()
    assert all(x["market"] == "NOT_IN_THE_RECORDERS_LIST" and x["fires"]["PULLBACK"] is None for x in other["populations"])
    assert c.post("/api/terminal/v18/latest?symbol=GOLD").status_code == 405


def test_the_decision_card_says_stale_market_and_no_store(box, monkeypatch):
    c, routes = box()
    rec = routes.v18_recorder()
    rec.last = {"at": "x", "errors": [], "not_live": ["GOLD"]}
    rec.last_variants = {"v18.13": {"at": "x", "errors": ["GOLD 15m: OSError: boom"], "not_live": []}}
    a, b = c.get("/api/terminal/v18/latest?symbol=GOLD").json()["populations"]
    assert a["market"] == "STALE" and "stale market" in a["market_note"] and b["market"] == "ERROR" and "boom" in b["market_note"]
    monkeypatch.setenv("SMT_JOURNAL_PATH", "")
    monkeypatch.setenv("SMT_V18_PATH", "")
    routes.reset_for_tests()
    d = c.get("/api/terminal/v18/latest?symbol=GOLD").json()
    assert d["recorder"]["state"] == "NOT_CONFIGURED" and d["populations"] == []


def test_the_collect_key_does_not_open_the_card_route(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from signalmesh_terminal import routes
    from signalmesh_terminal.main import create_app
    for k, v in (("SMT_PROVIDER", "fixture"), ("SMT_AUTH", "token"), ("SMT_ACCESS_TOKEN", "human-token"), ("SMT_V18_COLLECT_KEY", "collect-123"),
                 ("SMT_JOURNAL_PATH", str(tmp_path / "j.sqlite")), ("SMT_V18_RECORDER", "false"), ("SMT_JOURNAL_RECORDER", "false")):
        monkeypatch.setenv(k, v)
    routes.reset_for_tests()
    c = TestClient(create_app())
    h = {"X-Terminal-Collect-Key": "collect-123"}
    assert c.get("/api/terminal/v18/signals", headers=h).status_code == 200
    assert c.get("/api/terminal/v18/signals?engine=v18.13", headers=h).status_code == 200      # the same door, the other record
    assert c.get("/api/terminal/v18/latest?symbol=GOLD", headers=h).status_code == 401
    assert c.get("/api/terminal/v18?symbol=GOLD&engine=v18.13", headers=h).status_code == 401
    routes.reset_for_tests()
