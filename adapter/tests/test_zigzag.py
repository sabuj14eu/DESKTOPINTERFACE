"""zigzag-v2 — confirmed swing line with HH / HL / LH / LL and a with-structure pullback plan (entry zone, SL, TP), journalled.
No repaint: a pivot exists from its confirming bar; prefixes and sliding windows agree with the whole series."""
from signalmesh_terminal import audit, journal as fj, zigzag as zz

from test_studies import STEP, T0, gapped, walk


def legs(points, per=12, wick=0.05):
    out, i = [], 0
    for a, b in zip(points, points[1:]):
        for s in range(per):
            o, c = a + (b - a) * s / per, a + (b - a) * (s + 1) / per
            out.append({"t": T0 + i * STEP, "o": o, "h": max(o, c) + wick, "l": min(o, c) - wick, "c": c, "v": 100.0})
            i += 1
    return out


def test_labels_alternate_and_name_the_structure():
    b = legs([100, 110, 104, 116, 109, 122, 112, 105, 111, 98, 104, 92])
    piv, live = zz.walk(b)
    kinds = [p["kind"] for p in piv]
    assert all(x != y for x, y in zip(kinds, kinds[1:])), "pivots alternate"
    labels = [p["label"] for p in piv]
    assert {"HH", "HL", "LH", "LL"} <= set(labels)
    assert all(p["ci"] > p["i"] for p in piv), "a pivot is confirmed after its own bar, never on it"
    assert live and live["status"].startswith("UNCONFIRMED")


def test_pullback_plan_levels_on_an_up_structure():
    b = legs([100, 110, 104, 116, 109, 122, 113, 125])
    piv, _, log = zz.walk(b, with_log=True)
    pl = [x for x in zz.plans(b, log) if x["side"] == "LONG"]
    assert pl, "a HH whose leg started at a HL makes a BUY LIMIT plan"
    for x in pl:
        assert x["sl"] < x["leg_from"] < x["zone_low"] < x["zone_high"] < x["tp1"] == x["leg_to"] < x["tp2"]
        leg = x["leg_to"] - x["leg_from"]
        assert abs((x["leg_to"] - x["zone_high"]) - 0.5 * leg) < 1e-9 and abs((x["leg_to"] - x["zone_low"]) - 0.618 * leg) < 1e-9
        assert x["after"] == "HH" and "HL-HH" in x["name"]
    assert not [x for x in zz.plans(b, log) if x["side"] == "SHORT"], "no SELL plan without a LH-LL leg"


def test_no_repaint_prefixes_and_sliding_windows_with_and_without_gaps():
    for bars in (walk(900, seed=5, swing=25, drift=1.4), gapped(n=1100, seed=2), gapped(n=1100, seed=9)):
        a = audit.zigzag_audit("X", bars, "15m", stride=20)
        assert a["state"] == "OK" and a["checks"] > 30 and a["window_checks"] > 0
        assert a["disagreements"] == 0, a
        assert a["refused"] == 0 and a["plans"] > 0


def test_journal_records_zone_plans_and_the_scorer_reads_them(tmp_path):
    bars = [{k: v for k, v in x.items() if k != "v"} for x in gapped(n=900, seed=4)]
    m = zz.ZigZagPullbackModule()
    fs = m.forecasts("GOLD", "1h", bars)
    assert fs and all(f["entry_mode"] == "zone" for f in fs)
    j = fj.Journal(str(tmp_path / "j.sqlite"))
    for f in fs:
        assert j.record({**f, "symbol": "GOLD", "timeframe": "1h", "module": m.name, "method_version": m.method_version}, lag_bars=1)[1]
    assert [g for g in j.stats() if g["module"] == "zigzag-pullback" and g["method_version"] == "zigzag-v2"]


def test_chart_payload():
    b = gapped(n=700, seed=6)
    out = zz.analyse("GOLD", "15m", b)
    assert out["state"] == "OK" and out["pivots"] and out["live_leg"] and out["recorded_here"]
    assert all(p["confirmed_bar"] > p["time"] and p["lag_bars"] > 0 for p in out["pivots"])
    assert all(x["status"] for x in out["plans"])
    assert zz.analyse("GOLD", "15m", b[:30])["state"] == "NOT_AVAILABLE"


def test_the_line_never_depends_on_where_the_loaded_window_starts():
    """2.16.0's zigzag-v1 tracked legs from the first loaded bar: on a trending series different 500-bar windows drew different
    pivots and plans (found on the box's recorded-history check; 3 of 96 seeded series in a stress run). zigzag-v2 decides each
    pivot from the bars around it, and plans come from an append-only pivot log. 40 seeded series, prefixes AND sliding windows."""
    for seed in range(1, 21):
        for bars in (gapped(n=1100, seed=seed), walk(1100, seed=seed, swing=15 + seed, drift=0.5 + seed / 20)):
            a = audit.zigzag_audit("X", bars, "15m", stride=50)
            assert a["disagreements"] == 0 and a["refused"] == 0, (seed, a)
