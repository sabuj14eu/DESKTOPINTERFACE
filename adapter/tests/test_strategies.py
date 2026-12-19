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
            if tf not in m:
                continue                                    # the seeded market has no 1m / 5m series: sweep-ifvg-v1 has its own file (test_sweep_ifvg.py)
            for x in s["fn"](m[tf][-1500:], {"15m": 900, "1h": 3600, "4h": 14400}[tf], ctx):
                assert S._ok(x), (sid, x)
                if sid in ("range-revert", "smc-ob-confirm"):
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
            if tf not in m:
                continue                                    # no 1m / 5m series in the seeded market (sweep-ifvg-v1: test_sweep_ifvg.py)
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



# ---------------------------------------------------------------- smc-ob-v2 (the same block; a touch alone is never an entry) — Shyam, 17 Dec 2026
def _why(bars, step):
    why = {}
    return S.smc_order_block_v2(bars, step, {}, why), why


@pytest.mark.parametrize("tf,step", [("15m", 900), ("1h", 3600)])
def test_v2_enters_only_after_a_touch_a_rejection_candle_and_a_confirming_close(mk, tf, step):
    bars = mk[3][tf][-1500:]
    plans, why = _why(bars, step)
    assert len(plans) >= 3 and {x["side"] for x in plans} == {"LONG", "SHORT"}
    assert S.smc_order_block_v2(bars, step, {}) == plans, "the sentences are words only: asking for them changes no plan"
    at = {b["t"]: i for i, b in enumerate(bars)}
    for x in plans:
        d, long = x["detail"], x["side"] == "LONG"
        j, t, r, c = at[d["zone_made"]], at[d["touch_time"]], at[d["rejection_time"]], at[x["made_bar"]]
        lo, hi = d["block_low"], d["block_high"]
        assert j < t <= r < c <= j + S.SMC_HORIZON and 1 <= c - r <= S.SMC2_CONFIRM_BARS                    # break, touch, rejection, confirmation — in that order
        assert all(not ((b["l"] <= hi) if long else (b["h"] >= lo)) for b in bars[j + 1:t]), "the touch bar is the FIRST bar in the block"
        rj, cf = bars[r], bars[c]
        rng = rj["h"] - rj["l"]
        assert (rj["l"] <= hi) if long else (rj["h"] >= lo), "the rejection candle trades in the block"
        if long:
            assert rj["c"] > rj["o"] and min(rj["o"], rj["c"]) - rj["l"] >= S.SMC2_WICK * rng and cf["c"] > rj["h"]
        else:
            assert rj["c"] < rj["o"] and rj["h"] - max(rj["o"], rj["c"]) >= S.SMC2_WICK * rng and cf["c"] < rj["l"]
        assert all(not ((b["c"] < lo) if long else (b["c"] > hi)) for b in bars[j + 1:c + 1]), "no bar closed beyond the block before the entry"
        # the entry is the confirmation candle's close; the stop is beyond the invalidation level; TP1 is 1.6 times the risk
        assert x["entry_mode"] == "at_close" and x["word"] == ("BUY at close" if long else "SELL at close") and x["zone_low"] == x["zone_high"] == x["made_price"] == cf["c"]
        ext = min(b["l"] for b in bars[t:c + 1]) if long else max(b["h"] for b in bars[t:c + 1])
        inv = min(lo, ext) if long else max(hi, ext)
        s = 1 if long else -1
        assert d["invalidation"] == inv and x["sl"] == pytest.approx(inv - s * S.SMC_SL_ATR * d["atr"]) and (x["sl"] < inv if long else x["sl"] > inv)
        risk = (cf["c"] - x["sl"]) * s
        assert risk > 0 and d["risk"] == pytest.approx(risk) and x["tp1"] == pytest.approx(cf["c"] + s * S.SMC2_RR1 * risk)
        assert (x["tp2"] - x["tp1"]) * s > 0 and (d["tp2_is"] == "127.2% of the leg" or x["tp2"] == pytest.approx(cf["c"] + s * S.SMC2_RR2 * risk))
        assert x["recordable"] == (j >= S.SMC_LOOK) and x["horizon_bars"] == S.SMC_HORIZON and d["after"] == "rejection + confirmation"
        # the same bars, cut out of the series, give the same entry: nothing before the 300 bars of the break is read
        alone = [y for y in S.smc_order_block_v2(bars[max(0, j - S.SMC_LOOK):c + 1], step, {}) if y["made_bar"] == x["made_bar"]]
        assert len(alone) == 1 and S._forecast(alone[0]) == S._forecast(x)
    # every block is accounted for, and one that was only touched gave NO entry
    said = " | ".join(why.values())
    assert len(why) > len(plans) and sum("ENTRY" in v for v in why.values()) == len(plans)
    assert "a touch alone is never an entry" in said or "not confirmed within" in said, "the series must hold a touched block without an entry for this to mean anything"
    made = {x["detail"]["zone_made"] for x in plans}
    from datetime import datetime, timezone
    key = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")      # noqa: E731
    for k, v in why.items():
        assert v.startswith(("BUY block ", "SELL block ")) and (("ENTRY" in v) == (k in {key(t) for t in made}))


def test_v2_reads_the_same_blocks_as_v1_and_v1_is_untouched(mk):
    from datetime import datetime, timezone
    bars = mk[3]["1h"][-1500:]
    v1 = S.smc_order_block(bars, 3600, {})
    _, why = _why(bars, 3600)
    assert S.STUDIES["smc-ob"]["version"] == "smc-ob-v1" and S.STUDIES["smc-ob"]["fn"] is S.smc_order_block and "explains" not in S.STUDIES["smc-ob"]
    assert S.STUDIES["smc-ob-confirm"]["version"] == "smc-ob-v2" and S.STUDIES["smc-ob-confirm"]["tfs"] == S.STUDIES["smc-ob"]["tfs"]
    assert v1 and all(x["entry_mode"] == "zone" and x["word"].endswith("LIMIT") for x in v1)
    for x in v1:                                             # every block v1 made a plan at is a block v2 also judged
        k = datetime.fromtimestamp(x["made_bar"], timezone.utc).strftime("%Y-%m-%d %H:%M")
        assert k in why and f"block {x['zone_low']:.6g}–{x['zone_high']:.6g}:" in why[k]


def test_v2_payload_says_what_happened_at_each_block(mk):
    m = mk[3]
    out = S.analyse("smc-ob-confirm", "GOLD", "1h", m["1h"][-500:], {})
    assert out["method_version"] == "smc-ob-v2" and out["module"] == "smc-ob-confirm" and out["recorded_on"] == ["15m", "1h"] and out["recorded_here"] is True
    assert "rejection candle" in out["rule"] and "only then an entry" in out["rule"] and "NOT PROVEN" in out["deviations"] and "worse price" in out["deviations"].lower()
    assert out["days"] and len(out["days"]) <= 5 and "a touch alone is never an entry" in out["days_label"]
    assert all(set(d) == {"day", "result"} and d["result"].startswith(("BUY block", "SELL block")) for d in out["days"])
    assert all(p["word"] in ("BUY at close", "SELL at close") and p["status"] for p in out["plans"])
    if out["state"] == "NONE":
        assert out["note"].startswith("no confirmed entry in the loaded bars — ")
    assert "days_label" not in S.analyse("smc-ob", "GOLD", "1h", m["1h"][-500:], {})                     # v1's payload gains nothing
    assert S.smc_order_block_v2(m["1h"][:40], 3600, {}) == []
