"""swing-setups-v1 — a candle pattern on a confirmed swing, with hypothetical entry / SL / TP, journalled.
Closed bars only, made on the CONFIRMING bar, never rewritten by later bars (prefix audit, with and without time gaps)."""
from signalmesh_terminal import audit, journal as fj, swingsetups as sw
from signalmesh_terminal.studies import JOURNAL_WARMUP

from test_studies import STEP, T0, gapped, walk


def _bar(i, o, h, l, c):
    return {"t": T0 + i * STEP, "o": o, "h": h, "l": l, "c": c, "v": 100.0}


def test_shapes_and_the_bearish_engulfing_is_the_real_mirror():
    b = [_bar(0, 10, 10.6, 9.9, 10.5), _bar(1, 10.6, 10.7, 9.8, 9.85)]      # green, then a red body covering it
    s = sw._shape(b, 1)
    assert s["bear_eng"] and not s["bull_eng"]
    b = [_bar(0, 10.5, 10.6, 9.9, 10.0), _bar(1, 9.95, 10.7, 9.9, 10.6)]     # red, then a green body covering it
    s = sw._shape(b, 1)
    assert s["bull_eng"] and not s["bear_eng"]
    hammer = [_bar(0, 10, 10, 10, 10), _bar(1, 10.0, 10.12, 9.5, 10.1)]
    assert sw._pattern(hammer, 1, "L") == "HAMMER" and sw._pattern(hammer, 1, "H") == "HANGING MAN"


def test_levels_are_in_order_and_made_on_the_confirming_bar():
    b = walk(700, seed=3, swing=25, drift=1.4)
    got = [s for s in sw.setups(b, STEP) if not s["skip"]]
    assert got, "the seeded walk must produce setups"
    for s in got:
        assert s["made_bar"] - s["swing_time"] == sw.SW_L * STEP          # confirmed SW_L bars after the swing, never on the pivot bar
        if s["side"] == "LONG":
            assert s["sl"] < s["entry"] < s["tp1"] <= s["tp2"]
        else:
            assert s["sl"] > s["entry"] > s["tp1"] >= s["tp2"]
        assert abs(abs(s["tp1"] - s["entry"]) - abs(s["entry"] - s["sl"])) < 1e-9     # TP1 = 1R
        assert s["name"].startswith("SWING BUY at H") or s["name"].startswith("SWING BUY at L") or s["name"].startswith("SWING SELL")
        assert s["with_structure"] == (s["swing"] in ("HL", "LH"))


def test_no_repaint_on_series_with_and_without_daily_breaks():
    for bars in (walk(700, seed=5, swing=25, drift=1.4), gapped(seed=2), gapped(seed=9)):
        a = audit.swing_setups_audit("X", bars, "15m", stride=20)
        assert a["state"] == "OK" and a["checks"] > 20
        assert a["disagreements"] == 0, a
        assert a["refused"] == 0 and a["setups"] > 0


def test_journal_module_records_only_trusted_setups_and_they_validate(tmp_path):
    bars = [{k: v for k, v in x.items() if k != "v"} for x in gapped(seed=4)]
    m = sw.SwingSetupModule()
    fs = m.forecasts("GOLD", "15m", bars)
    assert fs and all(f["made_bar"] >= bars[JOURNAL_WARMUP]["t"] for f in fs)
    j = fj.Journal(str(tmp_path / "j.sqlite"))
    for f in fs:
        _, new = j.record({**f, "symbol": "GOLD", "timeframe": "15m", "module": m.name, "method_version": m.method_version}, lag_bars=1)
        assert new
    g = [x for x in j.stats() if x["module"] == "swing-setup"]
    assert g and g[0]["method_version"] == "swing-setups-v1" and g[0]["origin"] == "BACKFILL"


def test_chart_payload_status_is_the_journal_scorer():
    b = gapped(seed=6)
    out = sw.analyse("GOLD", "15m", b)
    assert out["state"] == "OK" and out["recorded_here"]
    for s in out["setups"]:
        row = fj.validate({**sw._forecast(s), "symbol": "GOLD", "timeframe": "15m", "module": sw.MODULE, "method_version": sw.VERSION})
        names = [e["event"] for e in fj.score(row, b) if e["event"] != "ENTRY"]
        assert [e["event"] for e in s["events"]] == names
    assert sw.analyse("GOLD", "1m", b)["recorded_here"] is False
    assert sw.analyse("GOLD", "15m", b[:30])["state"] == "NOT_AVAILABLE"
