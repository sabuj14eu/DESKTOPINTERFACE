"""v18 — the Pine recalculated in the terminal. These tests pin what can be pinned WITHOUT TradingView:
the built-ins' own semantics, the payload contract read straight out of the Pine source, the
evaluation-order details the Pine depends on, and the store's append-only rule. They do NOT prove
parity with TradingView's output — scripts/v18_parity.py does that against the fires the real Pine
sent to SignalMesh."""
from __future__ import annotations

import hashlib
import json
import random
import re
import sqlite3
from pathlib import Path

import pytest

from signalmesh_terminal.v18 import engine, service, ta

PINE = Path(__file__).parent / "fixtures" / "pine" / "BrotherSniperULTIMATE_v18_FINAL_v6.pine"
PINE_SHA256 = "1e9e68d6173c20b7f77f47746915dbafc9bcc4ab8ecaa28b20ac7547653991c3"   # Sniper-System be5f747, pine_ver 18.12


def test_the_ported_pine_is_the_pinned_one():
    assert hashlib.sha256(PINE.read_bytes()).hexdigest() == PINE_SHA256
    assert '"pine_ver":"18.12"' in PINE.read_text()
    assert engine.PINE_VER == "18.12"


# ------------------------------------------------------------------ built-ins
def test_sma_is_na_until_full_and_on_any_na():
    out = ta.sma([1, 2, 3, ta.NA, 5, 6, 7], 3)
    assert ta.na(out[0]) and ta.na(out[1]) and out[2] == 2
    assert all(ta.na(x) for x in out[3:6]) and out[6] == 6


def test_ema_and_rma_are_seeded_with_the_sma():
    src = [1.0, 2, 3, 4, 5]
    e = ta.ema(src, 3)
    assert ta.na(e[1]) and e[2] == 2.0 and e[3] == pytest.approx(0.5 * 4 + 0.5 * 2) and e[4] == pytest.approx(0.5 * 5 + 0.5 * 3)
    r = ta.rma(src, 3)
    assert r[2] == 2.0 and r[3] == pytest.approx(4 / 3 + 2 * 2 / 3)


def test_rsi_extremes_and_seed():
    up = [float(i) for i in range(20)]
    r = ta.rsi(up, 14)
    assert ta.na(r[13]) and r[14] == 100.0
    assert ta.rsi(list(reversed(up)), 14)[14] == 0.0


def test_atr_first_tr_is_high_minus_low():
    h, l, c = [10.0, 12, 11], [8.0, 9, 9], [9.0, 11, 10]
    assert ta.tr(h, l, c, True)[0] == 2.0 and ta.na(ta.tr(h, l, c, False)[0])
    assert ta.atr(h, l, c, 2)[1] == pytest.approx((2 + 3) / 2)


def test_pivot_tie_resolves_to_the_left_bar():
    # equal highs at index 2 and 3: the LEFT one is the pivot (right ties allowed, left ties not)
    h = [1, 2, 5, 5, 2, 1, 0]
    ph = ta.pivothigh(h, 2)
    assert ph[4] == 5 and ta.na(ph[5])


def test_pine_round_is_half_away_from_zero():
    assert ta.pround(2.5) == 3 and ta.pround(-2.5) == -3 and ta.pround(0.125, 2) == 0.13
    assert ta.tostr(2.0, "#.##") == "2" and ta.tostr(1.23456, "#.####") == "1.2346" and ta.tostr(True) == "true"
    assert ta.tostr(-1) == "-1" and ta.tostr(0.5) == "0.5"


# ------------------------------------------------------------------ synthetic market
def _gen(t0, span, n, p0, vol, seed):
    rnd = random.Random(seed)
    out, p = [], p0
    for k in range(n):
        o = p
        c = o + rnd.gauss(0, vol)
        out.append({"t": t0 + k * span, "o": o, "h": max(o, c) + abs(rnd.gauss(0, vol * .6)),
                    "l": min(o, c) - abs(rnd.gauss(0, vol * .6)), "c": c, "v": rnd.randint(100, 900)})
        p = c
    return out


T0 = 1760000000 // 86400 * 86400


def _ctx(seed=1):
    return {"h1": _gen(T0 - 400 * 3600, 3600, 900, 4000, 6, seed), "h4": _gen(T0 - 300 * 14400, 14400, 600, 4000, 12, seed + 1),
            "d": _gen(T0 - 200 * 86400, 86400, 260, 4000, 30, seed + 2), "dxy_d": _gen(T0 - 200 * 86400, 86400, 260, 100, .4, seed + 3),
            "yld_d": _gen(T0 - 200 * 86400, 86400, 260, 4.2, .05, seed + 4), "oil_h1": _gen(T0 - 400 * 3600, 3600, 900, 70, .4, seed + 5),
            "dxy_1m": _gen(T0, 60, 15000, 100, .03, seed + 6)}


@pytest.fixture(scope="module")
def result():
    return engine.run("GOLD", "15m", _gen(T0, 900, 1000, 4000, 3, 4), _ctx(4), mintick=0.01)   # seed 4: all four fire kinds occur


def _pine_alert_keys(marker: str) -> list[str]:
    """The key sequence of one alert() call, read from the Pine source itself."""
    line = next(ln for ln in PINE.read_text().splitlines() if "alert(" in ln and marker in ln)
    if "pbHd +" in line:
        line = '{"system":"BSv18","type":"PULLBACK","signal":"' + line.split("pbHd +", 1)[1]
    keys = re.findall(r'"([a-z0-9_]+)":', line)
    if "v88T" in line:
        tail = re.search(r"v88T = (.*)", PINE.read_text()).group(1)
        at = keys.index("level_src") + 1 if "level_src" in keys else keys.index("vwap_side") + 1
        keys[at:at] = re.findall(r'"([a-z0-9_]+)":', tail)
    return keys


@pytest.mark.parametrize("kind,side,marker", [("SMART_SCALP", "BUY", '"signal":"BUY"'), ("SMART_SCALP", "SELL", '"signal":"SELL"'),
                                              ("PULLBACK", "BUY", "pbIdB"), ("PULLBACK", "SELL", "pbIdS")])
def test_payload_keys_are_the_pines_in_the_pines_order(result, kind, side, marker):
    fire = next((f for f in result["fires"] if f["type"] == kind and f["direction"] == side), None)
    if fire is None:
        pytest.skip(f"no {kind} {side} in the synthetic series")
    assert list(json.loads(fire["alert"]).keys()) == _pine_alert_keys(marker)


def test_every_alert_is_valid_json_with_the_contract_fields(result):
    assert result["fires"], "the synthetic market produced no fire — the test proves nothing"
    for f in result["fires"]:
        p = json.loads(f["alert"])
        for k in ("system", "signal", "direction", "signal_id", "symbol", "tf", "entry", "sl", "tp", "tp1", "tp2", "rr", "grade"):
            assert k in p
        assert p["system"] == "BSv18" and p["pine_ver"] == "18.12" and p["payload_schema"] == 2
        assert p["signal_id"].startswith(("SS-BUY-", "SS-SELL-", "PB-BUY-", "PB-SELL-"))
        assert p["fired_at"] == (f["bar_time"] + 900) * 1000     # timenow = the bar's close
        if p["direction"] == "BUY":
            assert p["sl"] < p["entry"] < p["tp1"] <= p["tp2"]
        else:
            assert p["sl"] > p["entry"] > p["tp1"] >= p["tp2"]


def test_no_fire_ever_on_an_unrecognised_ticker():
    # v18.12 F1: an UNKNOWN chart never fires, whitelist or not
    r = engine.run("US100", "15m", _gen(T0, 900, 1000, 20000, 15, 7), _ctx(), {"ssWhitelistOnly": False}, mintick=0.1)
    assert r["market"] == "UNKNOWN" and r["fires"] == []


def test_ticker_mapping_decides_the_market():
    r = engine.run("US100", "15m", _gen(T0, 900, 300, 20000, 15, 7), _ctx(), ticker="NAS100", mintick=0.1)
    assert r["market"] == "NAS100" and r["symbol_allowed"]


def test_the_tables_have_the_pines_rows(result):
    p = result["panels"]
    assert len(p["main"]["rows"]) == 54 and len(p["pivot"]["rows"]) == 10 and len(p["manual"]["rows"]) == 9
    assert len(p["brain"]["rows"]) == 37          # 38 in the Pine minus "Lots (est)" (Shyam 2026-11-28)
    assert len(p["scalp"]["rows"]) == 12
    flat = json.dumps(p)
    assert "Lots" not in flat and " lots" not in flat


def test_htf_read_is_the_last_bar_closed_before_the_chart_bar_opened():
    h = engine.Htf([{"t": 0, "c": 1.0}, {"t": 3600, "c": 2.0}, {"t": 7200, "c": 3.0}], 3600)
    assert h.idx(7200 + 900) == 1       # chart bar 02:15 sits in the 02:00 H1 bar -> read the 01:00 bar
    assert h.idx(7200) == 1             # chart bar opening exactly at 02:00: the 01:00 bar has just closed
    assert h.idx(3599) == -1


def test_drawing_respects_pines_object_limits(result):
    d = result["drawing"]
    assert len(d["labels"]) <= 500 and len(d["lines"]) <= 500 and len(d["boxes"]) <= 300


def test_missing_macro_series_reads_na_not_neutral():
    ctx = _ctx()
    ctx.update(dxy_d=[], yld_d=[], oil_h1=[], dxy_1m=[])
    r = engine.run("GOLD", "15m", _gen(T0, 900, 400, 4000, 3, 7), ctx, mintick=0.01)
    texts = json.dumps(r["panels"])
    assert '"N/A"' in texts and "no data" in texts
    for f in r["fires"]:
        assert f["payload"].get("dxy_dir", "N/A") == "N/A"


# ------------------------------------------------------------------ store
def test_store_is_append_only_and_records_once(tmp_path, result):
    st = service.Store(tmp_path / "v18.sqlite")
    f = result["fires"][0]
    assert st.record("GOLD", "15m", f, "BACKFILL", engine.ENGINE_VERSION) is True
    assert st.record("GOLD", "15m", f, "LIVE", engine.ENGINE_VERSION) is False      # first record stands
    rows = st.rows()
    assert len(rows) == 1 and rows[0]["mode"] == "BACKFILL" and rows[0]["alert"] == f["alert"]
    db = sqlite3.connect(str(tmp_path / "v18.sqlite"))
    for sql in ("UPDATE fires SET mode='LIVE'", "DELETE FROM fires"):
        with pytest.raises(sqlite3.DatabaseError):
            db.execute(sql)


def test_record_pass_marks_live_and_backfill(tmp_path, result):
    st = service.Store(tmp_path / "v18.sqlite")
    last = result["fires"][-1]
    now = last["bar_time"] + 900 + 60
    out = service.record_pass(st, lambda s, tf: result, ["GOLD"], ["15m"], now=now)
    kept = [f for f in result["fires"] if f["bar"] >= service.WARMUP_BARS]
    assert out["recorded"] == len(kept) and not out["errors"]
    modes = {r["payload"]["signal_id"]: r["mode"] for r in st.rows()}
    assert modes[last["payload"]["signal_id"]] == "LIVE"
    if len(kept) > 1:
        assert "BACKFILL" in modes.values()
    assert service.record_pass(st, lambda s, tf: result, ["GOLD"], ["15m"], now=now)["recorded"] == 0


def test_v18_routes_are_get_only():
    src = (Path(engine.__file__).parent.parent / "routes.py").read_text()
    assert '@router.get("/v18")' in src and '@router.get("/v18/signals")' in src
    assert not re.search(r'@router\.(post|put|patch|delete)\("/v18', src)
    for p in Path(engine.__file__).parent.glob("*.py"):
        t = p.read_text()
        assert "requests." not in t and "httpx" not in t and "urllib" not in t, f"{p} must not reach the network"


def test_v18_recorder_is_on_by_default_and_cannot_break_the_journal_recorder(monkeypatch, tmp_path):
    from signalmesh_terminal import routes
    from signalmesh_terminal.config import Settings
    assert Settings().v18_recorder is True
    monkeypatch.setenv("SMT_PROVIDER", "fixture")
    monkeypatch.setenv("SMT_JOURNAL_PATH", str(tmp_path / "journal.sqlite"))
    monkeypatch.setenv("SMT_JOURNAL_RECORDER", "false")
    monkeypatch.setenv("SMT_V18_RECORDER", "true")
    routes.reset_for_tests()

    def boom():
        raise OSError("disk full")
    monkeypatch.setattr(routes, "v18_recorder", boom)
    routes.start_recorder()          # must not raise
    routes.reset_for_tests()


def test_journal_module_records_live_fires_with_valid_levels(result):
    from signalmesh_terminal.journal import validate
    last = result["through_bar"] + 900
    for kind in ("PULLBACK", "SMART_SCALP"):
        m = service.V18JournalModule(kind, lambda s, tf: result, live_now=last + 60)
        rows = m.forecasts("GOLD", "15m", [{"t": f["bar_time"], "c": f["payload"]["entry"]} for f in result["fires"]])
        assert len(rows) == sum(1 for f in result["fires"] if f["type"] == kind) > 0
        for r in rows:
            v = validate({**r, "symbol": "GOLD", "timeframe": "15m", "module": m.name, "method_version": m.method_version})
            assert v["horizon_bars"] == 48
            assert v["entry_mode"] == ("at_close" if kind == "SMART_SCALP" else "zone")


def test_stale_instrument_records_nothing(result, tmp_path):
    stale_now = result["through_bar"] + 900 + 3 * 3600          # newest bar closed 3 h ago: market closed / feed stopped
    m = service.V18JournalModule("PULLBACK", lambda s, tf: result, live_now=stale_now)
    assert m.forecasts("GOLD", "15m", []) == []
    st = service.Store(tmp_path / "v18.sqlite")
    out = service.record_pass(st, lambda s, tf: result, ["GOLD"], ["15m"], now=stale_now)
    assert out["recorded"] == 0 and out["not_live"] == ["GOLD"]


def test_a_series_that_stopped_arriving_reads_na_not_old_value():
    # US10Y stopped arriving on SignalMesh on 2026-08-27: in November it must read N/A, never August's yield
    old = [{"t": T0 - 120 * 86400 + k * 86400, "c": 4.0 + k * 0.01} for k in range(40)]
    h = engine.Htf(old, 86400)
    assert h.idx(T0) == -1
    assert h.idx(old[-1]["t"] + 86400 + 2 * 86400) == 39        # a weekend gap is fine


def test_signalmesh_stale_word_stops_recording(result):
    r = {**result, "coverage": {"chart": {"state": "STALE"}}}
    assert service.is_live(r, result["through_bar"] + 960) is False


def test_collect_key_opens_only_the_signals_route(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from signalmesh_terminal import routes
    from signalmesh_terminal.main import create_app
    monkeypatch.setenv("SMT_PROVIDER", "fixture")
    monkeypatch.setenv("SMT_AUTH", "token")
    monkeypatch.setenv("SMT_ACCESS_TOKEN", "human-token")
    monkeypatch.setenv("SMT_V18_COLLECT_KEY", "collect-123")
    monkeypatch.setenv("SMT_JOURNAL_PATH", str(tmp_path / "j.sqlite"))
    monkeypatch.setenv("SMT_V18_RECORDER", "false")
    monkeypatch.setenv("SMT_JOURNAL_RECORDER", "false")
    routes.reset_for_tests()
    c = TestClient(create_app())
    h = {"X-Terminal-Collect-Key": "collect-123"}
    assert c.get("/api/terminal/v18/signals", headers=h).status_code == 200
    assert c.get("/api/terminal/v18/signals", headers={"X-Terminal-Collect-Key": "wrong"}).status_code == 401
    for path in ("/api/terminal/v18?symbol=GOLD", "/api/terminal/journal", "/api/terminal/accounts", "/api/terminal/execution/modes"):
        assert c.get(path, headers=h).status_code == 401, path
    assert c.post("/api/terminal/execution/place", headers=h, json={}).status_code == 401
    routes.reset_for_tests()


def test_bad_inputs_are_refused_with_a_reason(monkeypatch):
    from signalmesh_terminal import routes
    for raw in ("{bad", "[1]", "5", '{"pbCoolBars": "20"}', '{"nope": 1}', '{"pbEnable": 1}'):
        monkeypatch.setenv("SMT_V18_INPUTS", raw)
        routes.reset_for_tests()
        with pytest.raises(routes.V18ConfigError):
            routes._v18_inputs()
    monkeypatch.setenv("SMT_V18_INPUTS", '{"pbEnable": false, "pbFront": 1, "lgEntryMode": "Zone touch only"}')
    routes.reset_for_tests()
    assert routes._v18_inputs()["pbFront"] == 1
    routes.reset_for_tests()


def test_warmup_fires_are_never_stored(tmp_path, result):
    st = service.Store(tmp_path / "v18.sqlite")
    now = result["through_bar"] + 900 + 60
    out = service.record_pass(st, lambda s, tf: result, ["GOLD"], ["15m"], now=now)
    early = [f for f in result["fires"] if f["bar"] < service.WARMUP_BARS]
    assert out["warmup_skipped"] == len(early) and out["recorded"] == len(result["fires"]) - len(early)


def test_a_stopped_higher_timeframe_feed_reads_na_while_the_chart_trades():
    h1 = engine.Htf([{"t": T0 + k * 3600, "c": 1.0} for k in range(10)], 3600)      # stops after 10 hours
    chart = [T0 + k * 900 for k in range(100)]                                      # the chart keeps trading 25 hours
    assert h1.idx_witnessed(T0 + 10 * 3600 + 900, chart) == 9                       # the next H1 has not closed yet
    assert h1.idx_witnessed(T0 + 12 * 3600, chart) == -1                            # it should have: frozen feed -> na
    quiet = [t for t in chart if t < T0 + 10 * 3600]                                # the chart did not trade either: a break
    assert h1.idx_witnessed(T0 + 12 * 3600, quiet + [T0 + 12 * 3600]) == 9


def test_nan_never_reaches_json():
    raw, payload = engine._render([("adx", float("nan")), ("rsi", 50)])
    assert raw == '{"adx":NaN,"rsi":50}' and payload["adx"] is None
