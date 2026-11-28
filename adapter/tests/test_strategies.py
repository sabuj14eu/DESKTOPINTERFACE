"""The four strategies (trend-pullback-v1, asia-sweep-v1, break-retest-v1, range-revert-v1): display + journal.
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
    expect = {"asia-sweep", "break-retest", "range-revert"} | ({"trend-pullback"} if seed == 3 else set())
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
    assert {"asia-sweep", "break-retest"} <= names
    assert S.StrategyModule("trend-pullback").forecasts("GOLD", "1h", m["1h"][-500:], lambda s, t: []) == [], "no daily bars: nothing, never a guess"


def test_chart_payload(mk):
    m = mk[1]
    out = S.analyse("asia-sweep", "GOLD", "1h", m["1h"][-500:], {"1d": m["1d"]})
    assert out["state"] in ("OK", "NONE") and out["method_version"] == "asia-sweep-v1" and out["deviations"]
    assert all(p["status"] for p in out["plans"])
    assert S.analyse("trend-pullback", "GOLD", "1h", m["1h"][-500:], {})["state"] == "NOT_AVAILABLE"
