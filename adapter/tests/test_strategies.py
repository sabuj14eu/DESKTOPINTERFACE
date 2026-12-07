"""The five strategies (trend-pullback-v1, asia-sweep-v1, break-retest-v1, range-revert-v1, smc-ob-v1): display + journal.
Each fires on a realistic synthetic market (weekends, sessions, multi-timeframe), its levels are in order, and it never
repaints: prefixes and SLIDING 500-bar windows (the recorder's own view) report exactly the whole series' setups."""
import pytest

from signalmesh_terminal import audit, journal as fj, strategies as S

import market


@pytest.fixture(scope="module")
def mk():
    return {seed: market.series(420 if seed == 3 else 160, seed) for seed in (1, 2, 3)}


def test_simple_mean_indicators_never_depend_on_where_the_bars_start(mk):
    b = mk[1]["1h"]
    for fn in (S.atr, S.rsi, S.adx):
        full, part = fn(b), fn(b[200:])
        assert [v for v in full[260:]] == [v for v in part[60:]], fn.__name__


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_each_strategy_fires_and_never_repaints(mk, seed):
    m = mk[seed]
    ctx = {"1d": m["1d"], "4h": m["4h"]}
    seen = set()
    for tf in ("15m", "1h", "4h"):
        a = audit.strategies_audit("X", m[tf][-1200:], ctx, tf, stride=60)
        assert a["state"] == "OK" and a["disagreements"] == 0 and a["refused"] == 0, (tf, a)
        seen |= {k for k, v in a["studies"].items() if v["setups"]}
    expect = {"asia-sweep", "break-retest", "range-revert", "smc-ob"} | ({"trend-pullback"} if seed == 3 else set())
    assert expect <= seen, seen


def test_levels_and_rules(mk):
    m = mk[3]
    ctx = {"1d": m["1d"], "4h": m["4h"]}
    for sid, s in S.STUDIES.items():
        for tf in s["tfs"]:
            for x in s["fn"](m[tf][-1500:], {"15m": 900, "1h": 3600, "4h": 14400}[tf], ctx):
                assert S._ok(x), (sid, x)
                if sid == "range-revert":
                    assert x["entry_mode"] == "at_close" and x["zone_low"] == x["made_price"]
                else:
                    assert x["entry_mode"] == "zone"
                if sid == "asia-sweep":
                    from datetime import datetime, timezone
                    assert 7 <= datetime.fromtimestamp(x["made_bar"], timezone.utc).hour < 10
                if sid == "trend-pullback":
                    d = x["detail"]
                    assert (d["ema50"] > d["ema200"]) == (x["side"] == "LONG")
                if sid == "smc-ob":
                    d = x["detail"]
                    assert x["tp1"] == d["level"] and d["rr1_mid"] >= S.SMC_MIN_RR1 and d["break"] == "BOS" and x["horizon_bars"] == 60
                    assert d["block_time"] <= d["origin_time"] <= x["made_bar"] and d["swing_time"] < x["made_bar"]      # the leg can be the break bar alone
                    assert x["sl"] == pytest.approx((x["zone_low"] - 0.5 * d["atr"]) if x["side"] == "LONG" else (x["zone_high"] + 0.5 * d["atr"]))


def test_journal_modules_record_with_their_context(mk, tmp_path):
    m = mk[3]
    get = lambda sym, tf: m[tf]          # noqa: E731
    j = fj.Journal(str(tmp_path / "j.sqlite"))
    names = set()
    for mod in S.modules():
        for tf in mod.timeframes:
            for f in mod.forecasts("GOLD", tf, m[tf][-500:], get):
                assert j.record({**f, "symbol": "GOLD", "timeframe": tf, "module": mod.name, "method_version": mod.method_version}, lag_bars=1)[0]
                names.add(mod.name)
    assert {"asia-sweep", "break-retest", "smc-ob"} <= names
    assert S.StrategyModule("trend-pullback").forecasts("GOLD", "1h", m["1h"][-500:], lambda s, t: []) == [], "no daily bars: nothing, never a guess"


def test_chart_payload(mk):
    m = mk[1]
    out = S.analyse("asia-sweep", "GOLD", "1h", m["1h"][-500:], {"1d": m["1d"]})
    assert out["state"] in ("OK", "NONE") and out["method_version"] == "asia-sweep-v1" and out["deviations"]
    assert all(p["status"] for p in out["plans"])
    assert S.analyse("trend-pullback", "GOLD", "1h", m["1h"][-500:], {})["state"] == "NOT_AVAILABLE"


# ---------------------------------------------------------------- smc-ob-v1 (Smart Money order block after a BOS) — Shyam, 6-7 Dec 2026
def _smc_events(bars):
    from signalmesh_terminal import smc
    return smc.structure(bars, smc.pivots(bars, smc.L_EXTERNAL), "external")[0]


@pytest.mark.parametrize("tf", ["15m", "1h"])
def test_smart_money_plan_is_made_only_on_a_break_with_the_structure_and_from_the_bars_before_it(mk, tf):
    from signalmesh_terminal import smc
    bars = mk[3][tf][-1500:]
    plans = S.smc_order_block(bars, 900, {})
    assert len(plans) >= 5 and {x["side"] for x in plans} == {"LONG", "SHORT"}
    at = {b["t"]: i for i, b in enumerate(bars)}
    made = {(x["made_bar"], x["side"]) for x in plans}
    assert len(made) == len(plans), "one plan a bar and side"
    choch = 0
    for x in plans:
        j = at[x["made_bar"]]
        w = bars[max(0, j - S.SMC_LOOK):j + 1]
        ev = _smc_events(w)
        want = "bull" if x["side"] == "LONG" else "bear"
        assert ev[-1]["break_i"] == len(w) - 1 and ev[-1]["dir"] == want and ev[-2]["dir"] == want          # a BOS: the break before it went the same way
        assert (w[-1]["c"] > x["tp1"]) if want == "bull" else (w[-1]["c"] < x["tp1"])                          # the bar CLOSED beyond the level
        blk = next(b for b in w if b["t"] == x["detail"]["block_time"])
        assert (blk["l"], blk["h"]) == (x["zone_low"], x["zone_high"]) and ((blk["c"] < blk["o"]) if want == "bull" else (blk["c"] > blk["o"]))   # the last opposite candle
        assert x["recordable"] == (j >= S.SMC_LOOK)
        # the same bars, cut out of the series, give the same plan: nothing outside the 300 bars before the break is read
        alone = [y for y in S.smc_order_block(w, 900, {}) if y["made_bar"] == x["made_bar"]]
        assert len(alone) == 1 and S._forecast(alone[0]) == S._forecast(x)
    for n, e in enumerate(_smc_events(bars)):                     # a change of character never makes a plan
        j = e["break_i"]
        ev = _smc_events(bars[max(0, j - S.SMC_LOOK):j + 1])
        if len(ev) >= 2 and ev[-1]["break_i"] == min(j, S.SMC_LOOK) and ev[-2]["dir"] != ev[-1]["dir"]:
            choch += 1
            assert (bars[j]["t"], "LONG" if e["dir"] == "bull" else "SHORT") not in made
    assert choch >= 3, "the series must hold changes of character for this to mean anything"


def test_smart_money_plan_payload_and_too_few_bars(mk):
    m = mk[2]
    out = S.analyse("smc-ob", "GOLD", "1h", m["1h"][-500:], {})
    assert out["state"] == "OK" and out["method_version"] == "smc-ob-v1" and out["module"] == "smc-ob" and out["recorded_on"] == ["15m", "1h"] and out["recorded_here"] is True
    assert "BOS" in out["rule"] and "CHoCH makes no plan" in out["rule"] and "terminal's own rule" in out["deviations"]
    assert out["plans"] and all(p["status"] and p["word"] in ("BUY LIMIT", "SELL LIMIT") and p["expires_time"] == p["made_bar"] + 60 * 3600 for p in out["plans"])
    assert S.analyse("smc-ob", "GOLD", "4h", m["4h"][-500:], {})["recorded_here"] is False
    assert S.smc_order_block(m["1h"][:40], 3600, {}) == []
    assert S.analyse("smc-ob", "GOLD", "1h", m["1h"][:40], {})["state"] == "NOT_AVAILABLE"

