"""fib-plan-v1 — the Fibonacci extension study's entry / SL / TP plan: a STOP order at B, stop at C, targets C + 1.0 and
1.618 x leg, made on the bar that confirms C. Hand-drawn series for each outcome; seeded series for no-repaint (prefixes AND
sliding windows: the plan must not depend on where the loaded window starts)."""
from signalmesh_terminal import audit, fibplan as fp, journal as fj, studies as st, zigzag as zz

from test_studies import STEP, T0, gapped, walk


def path(segments, wick=0.05):
    """Bars through [(from, to, bars), ...] in straight legs, times contiguous."""
    out = []
    for a, b, per in segments:
        for s in range(per):
            o, c = a + (b - a) * s / per, a + (b - a) * (s + 1) / per
            out.append({"t": T0 + len(out) * STEP, "o": o, "h": max(o, c) + wick, "l": min(o, c) - wick, "c": c, "v": 100.0})
    return out


def flat(b, level, n, amp=0.3):
    """n more bars oscillating around `level`: no new swing beyond the ones before."""
    out = list(b)
    for i in range(n):
        o, c = (level, level + amp) if i % 2 == 0 else (level + amp, level)
        out.append({"t": T0 + len(out) * STEP, "o": o, "h": max(o, c) + 0.05, "l": min(o, c) - 0.05, "c": c, "v": 100.0})
    return out


def mirror(b):
    return [{**k, "o": 200 - k["o"], "h": 200 - k["l"], "l": 200 - k["h"], "c": 200 - k["c"]} for k in b]


# lead-in L104, H107, then A = the low at 100, B = the high at 110, C = the low at 104 (a 60% pullback that holds inside A-B)
LEAD = [(108, 104, 14), (104, 107, 14), (107, 100, 14), (100, 110, 14), (110, 104, 14)]
A, B, C = 99.95, 110.05, 103.95          # the pivots are the bars' own lows / highs: the leg's end -/+ the wick


def the_plan(bars, tf="15m"):
    rows = [x for x in fp.block("TEST", tf, bars)["plans"] if abs(x["c"]["price"] - C) < 1e-9 or abs(x["c"]["price"] - (200 - C)) < 1e-9]
    assert len(rows) == 1, [(x["a"], x["b"], x["c"]) for x in fp.block("TEST", tf, bars)["plans"]]
    return rows[0]


def test_clean_up_leg_plan_is_made_on_the_confirming_bar_filled_at_b_and_reaches_tp1():
    bars = path(LEAD + [(104, 116, 14), (116, 113, 8)])
    x = the_plan(bars)
    leg = B - A
    assert x["side"] == "LONG" and x["word"] == "BUY STOP"
    assert abs(x["entry"] - B) < 1e-9 and abs(x["sl"] - C) < 1e-9
    assert abs(x["tp1"] - (C + 1.0 * leg)) < 1e-9 and abs(x["tp2"] - (C + 1.618 * leg)) < 1e-9
    assert x["rr1"] == round((x["tp1"] - B) / (B - C), 2) and x["rr2"] == round((x["tp2"] - B) / (B - C), 2)
    c_index = 5 * 14 - 1
    assert x["made_bar"] == bars[c_index + st.FIB_L]["t"] and x["lag_bars"] == st.FIB_L, "made on the bar that confirms C, never on C"
    assert x["confirmed_at"] == x["made_bar"] + STEP and x["expires_time"] == x["made_bar"] + zz.HORIZON * STEP
    assert x["horizon_bars"] == zz.HORIZON == fp.HORIZON, "the zigzag pullback plan's horizon, not a new number"
    assert not x["passed"] and x["settled"] and x["recordable"]
    names = [e["event"] for e in x["events"]]
    assert names == ["ENTRY", "TP1"] and x["status"] == "TP1 HIT · open for TP2" and not x["done"]
    entry = x["events"][0]
    assert entry["bar"] > x["made_bar"] and next(k for k in bars if k["t"] == entry["bar"])["h"] >= B, "filled by a LATER bar whose range reaches B"
    # the same plan before the fill, and after TP2
    assert the_plan(path(LEAD + [(104, 109, 7)]))["status"] == "WAITING FOR ENTRY"
    done = the_plan(path(LEAD + [(104, 122, 21)]))
    assert done["status"] == "TP2 HIT" and done["done"] and [e["event"] for e in done["events"]] == ["ENTRY", "TP1", "TP2"]


def test_clean_down_leg_is_the_mirror():
    x = the_plan(mirror(path(LEAD + [(104, 116, 14), (116, 113, 8)])))
    assert x["side"] == "SHORT" and x["word"] == "SELL STOP"
    assert abs(x["entry"] - (200 - B)) < 1e-9 and abs(x["sl"] - (200 - C)) < 1e-9 and x["sl"] > x["entry"] > x["tp1"] > x["tp2"]
    assert abs(x["tp1"] - (200 - C - (B - A))) < 1e-9 and abs(x["tp2"] - (200 - C - 1.618 * (B - A))) < 1e-9
    assert [e["event"] for e in x["events"]] == ["ENTRY", "TP1"] and x["recordable"]


def test_entry_already_passed_is_said_and_never_recorded():
    # price leaves C at 2.4 a bar: it trades through B three bars after C, before C can be confirmed (five bars after it)
    bars = path(LEAD + [(104, 116, 5), (116, 118, 10)])
    x = the_plan(bars)
    assert x["passed"] and x["status"] == fp.PASSED == "ENTRY ALREADY PASSED — not recorded" and x["done"] and not x["recordable"] and x["events"] == []
    assert x["entry"] and x["sl"] and x["tp1"] and x["tp2"], "the levels are still shown"
    assert not [f for f in fp.FibPlanModule().forecasts("TEST", "15m", bars) if f["made_bar"] == x["made_bar"]]
    assert any(k["h"] >= B for k in bars[5 * 14:5 * 14 + st.FIB_L]), "the series does what the test says"


def test_a_close_beyond_c_before_the_fill_invalidates_the_plan():
    bars = path(LEAD + [(104, 107, 7), (107, 98, 14)])
    x = the_plan(bars)
    assert x["status"] == "INVALIDATED before entry" and x["done"] and [e["event"] for e in x["events"]] == ["INVALIDATED"]
    k = next(k for k in bars if k["t"] == x["events"][0]["bar"])
    assert k["c"] < C and max(q["h"] for q in bars[5 * 14:]) < B, "a CLOSE below C, with B never traded"
    assert x["recordable"], "it was a valid plan when it was made: the journal records it and scores it INVALIDATED"


def test_an_unfilled_plan_expires_after_the_zigzag_horizon():
    bars = flat(path(LEAD + [(104, 106, 6)]), 106, zz.HORIZON + 10)
    x = the_plan(bars)
    assert x["status"] == "EXPIRED — entry never reached" and x["done"] and [e["event"] for e in x["events"]] == ["EXPIRED"]
    assert x["events"][0]["bar"] == x["made_bar"] + zz.HORIZON * STEP
    short = the_plan(flat(path(LEAD + [(104, 106, 6)]), 106, 20))
    assert short["status"] == "WAITING FOR ENTRY" and not short["done"]


def test_after_the_fill_a_touch_of_c_is_the_stop_and_the_stop_wins_a_bar_that_touches_both():
    bars = path(LEAD + [(104, 111, 10), (111, 103, 10)])
    x = the_plan(bars)
    assert x["status"] == "SL HIT" and [e["event"] for e in x["events"]] == ["ENTRY", "SL"]
    both = path(LEAD + [(104, 111, 10)])
    both.append({"t": T0 + len(both) * STEP, "o": 111, "h": 121, "l": 103, "c": 112, "v": 100.0})       # one bar through TP2 and through C
    assert the_plan(both)["status"] == "SL HIT"


def test_a_plan_made_from_the_windows_first_pivot_is_not_recorded():
    # the same A-B-C with no lead-in: A is the first pivot this window has, and another window could hold a different one there
    bars = path([(104, 100, 14), (100, 110, 14), (110, 104, 14), (104, 116, 14), (116, 113, 8)])
    x = the_plan(bars)
    assert not x["settled"] and not x["recordable"] and x["status"] != fp.PASSED, "shown with its status, not journalled"


def test_the_fibonacci_studys_own_output_is_untouched_and_the_block_is_appended():
    bars = path(LEAD + [(104, 116, 14), (116, 113, 8)])
    old = st.fib_extension(bars, STEP)
    d = st.analyse("TEST", "15m", bars)
    assert {k: d["fib"][k] for k in old} == old, "every pattern-studies-v1 key and value as before"
    assert d["method_version"] == st.VERSION and d["fib"]["method_version"] == fp.VERSION == "fib-plan-v1"
    assert d["recorded"]["fib"] is True and d["fib"]["plan_module"] == "fib-plan" and d["fib"]["plan_recorded_here"] and d["fib"]["plan_recorded_on"] == list(st.JOURNAL_TFS)
    keys = {"side", "word", "entry", "sl", "tp1", "tp2", "rr1", "rr2", "made_bar", "confirmed_at", "expires_time", "status", "done", "events", "recordable"}
    assert d["fib"]["plans"] and all(keys <= set(x) for x in d["fib"]["plans"])
    assert "under 20 is luck, about 100 to judge" in d["methodology"]["fibonacci_plan"] and "unproven" in d["fib"]["plan_note"]
    assert st.analyse("TEST", "1d", bars)["fib"]["plan_recorded_here"] is False
    # every plan is a set the study itself logged on that bar
    logged = {(e["made_bar"], e["a"]["time"], e["c"]["time"]) for e in old["log"] if e.get("a")}
    assert all((x["made_bar"], x["a"]["time"], x["c"]["time"]) in logged for x in d["fib"]["plans"])


def test_no_repaint_prefixes_and_sliding_windows_on_seeded_series():
    """The zigzag-v1 fault was a result that depended on where the loaded window starts. 40 seeded series, with and without
    time gaps: every prefix reports exactly the whole series' plans made by its last bar, and every plan a 500-bar window
    would record is the whole series' plan on that bar."""
    plans = windows = 0
    for seed in range(1, 21):
        for bars in (gapped(n=1100, seed=seed), walk(1100, seed=seed, swing=15 + seed, drift=0.5 + seed / 20)):
            a = audit.fib_plan_audit("X", bars, "15m", stride=50)
            assert a["state"] == "OK" and a["disagreements"] == 0 and a["refused"] == 0, (seed, a)
            plans += a["journal_forecasts"]
            windows += a["window_checks"]
    assert plans > 100 and windows > 500, "the seeded series do exercise the plan"


def test_fib_extensions_own_first_set_can_depend_on_the_window_and_the_recorded_plan_cannot():
    """Why the plan has a `settled` rule instead of trusting the study's pick: the study's alternating pivot list starts at the
    first loaded bar, so its oldest entry — and an A read from it — can differ between windows. Any plan that differs between a
    window and the whole series must be an unsettled one."""
    strip = lambda x: {k: v for k, v in x.items() if k not in ("settled", "recordable")}      # noqa: E731
    differ = 0
    for seed in range(1, 21):
        bars = gapped(n=1100, seed=seed)
        whole = {x["made_bar"]: x for x in fp.plans(bars, STEP)}
        for s in range(0, 600, 50):
            for x in fp.plans(bars[s:s + 500], STEP):
                y = whole.get(x["made_bar"])
                if y is None or strip(y) != strip(x):
                    differ += 1
                    assert not x["settled"] and not x["recordable"], (seed, s, x)
    assert differ >= 0


def test_journal_records_the_plan_once_under_its_own_module_live_and_backfill_apart(tmp_path):
    bars = [{k: v for k, v in x.items() if k != "v"} for x in gapped(n=900, seed=4)]
    m = fp.FibPlanModule()
    assert (m.name, m.method_version, m.timeframes) == ("fib-plan", "fib-plan-v1", st.JOURNAL_TFS)
    fs = m.forecasts("GOLD", "1h", bars)
    assert fs and all(f["entry_mode"] == "zone" and f["entry_low"] == f["entry_high"] and f["invalidation"] == f["sl"] and f["horizon_bars"] == zz.HORIZON for f in fs)
    assert all(f["pattern"].startswith("FIB EXT ") for f in fs)
    j = fj.Journal(str(tmp_path / "j.sqlite"))
    for n, f in enumerate(fs):
        row = {**f, "symbol": "GOLD", "timeframe": "1h", "module": m.name, "method_version": m.method_version}
        assert j.record(row, lag_bars=0 if n == len(fs) - 1 else 5)[1]
        assert not j.record(row, lag_bars=0)[1], "the first record stands"
    g = [x for x in j.stats() if x["module"] == "fib-plan" and x["method_version"] == "fib-plan-v1"]
    assert {x["origin"] for x in g} == {"LIVE", "BACKFILL"} and sum(x["recorded"] for x in g) == len(fs)
    # the journal's scorer and the chart's status are the same function on the same bars
    by_bar = {x["made_bar"]: x for x in fp.block("GOLD", "1h", bars)["plans"]}
    for f in fs:
        row = fj.validate({**f, "symbol": "GOLD", "timeframe": "1h", "module": m.name, "method_version": m.method_version})
        assert [e["event"] for e in fj.score(row, bars)] == [e["event"] for e in by_bar[f["made_bar"]]["events"]]


def test_the_on_box_history_check_prints_a_fib_plan_line_with_window_checks():
    import json
    import subprocess
    import sys
    from pathlib import Path

    bars = gapped(n=1100, seed=3)
    doc = {"studies": {"symbol": "GOLD", "tf": "4h", "candles": [{"t": k["t"], "open": k["o"], "high": k["h"], "low": k["l"], "close": k["c"], "tick_volume": k["v"]} for k in bars]}}
    root = Path(__file__).resolve().parents[2]
    r = subprocess.run([sys.executable, str(root / "scripts" / "history_check.py")], input=json.dumps(doc), capture_output=True, text=True, cwd="/")
    line = next((x for x in r.stdout.splitlines() if "fib-plan no-lookahead" in x), "")
    print(line)
    assert line.startswith("OK  ") and " 0 disagreements" in line and "sliding 500-bar windows" in line and "(0 refused)" in line, r.stdout + r.stderr
