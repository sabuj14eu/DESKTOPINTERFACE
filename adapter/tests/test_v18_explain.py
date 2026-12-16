"""WHY WAIT, BUY OR SELL (v18-explain-v1): the explanation must be the engine's own decision, never a second opinion.

Shyam, 15 Dec 2026: "Add a clear explanation of why every signal is WAIT, BUY or SELL." The test replays a market bar by bar
and holds the explanation against the fires the engine really made on each last bar.
"""
from __future__ import annotations

import pytest

from signalmesh_terminal.v18 import engine, explain
from test_v18 import T0, _ctx, _gen

BARS = _gen(T0, 900, 1000, 4000, 3, 4)          # the seed on which all four fire kinds occur
CTX = _ctx(4)


def run(n):
    return engine.run("GOLD", "15m", BARS[:n], CTX, mintick=0.01, explain=True)


@pytest.fixture(scope="module")
def replays():
    full = run(len(BARS))
    fire_bars = sorted({f["bar"] for f in full["fires"] if f["type"] in ("PULLBACK", "SMART_SCALP")})
    ends = sorted(set([b + 1 for b in fire_bars][:14] + list(range(420, 1000, 45)) + [1000]))
    return [(n, run(n)) for n in ends]


def test_the_word_is_the_engines_own_fire_on_that_bar(replays):
    seen = set()
    for n, r in replays:
        e, last = r["explain"], r["through_bar"]
        assert e["method_version"] == explain.VERSION and e["bar_time"] == last
        made = {(f["type"], f["direction"]) for f in r["fires"] if f["bar_time"] == last}
        for kind, key in (("SMART_SCALP", "smart_scalp"), ("PULLBACK", "pullback")):
            for side in ("BUY", "SELL"):
                x = e[key][side]
                assert (x["word"] == "FIRED") == ((kind, side) in made), (n, kind, side, x["line"])
                seen.add((kind, x["word"]))
                if x["word"] == "FIRED":
                    assert not [g for g in x["gates"] if g["ok"] is False], (n, kind, side, x["gates"])       # a fire has no failed gate
                else:
                    assert x["missing"], (n, kind, side, x["gates"])                                     # a wait always names what is missing
                assert all(g["ok"] is not None for g in x["gates"]), (n, kind, side)                      # every value was held
        assert e["word"] == ("WAIT" if not any(k[0] in ("SMART_SCALP", "PULLBACK") for k in made) else e["word"])
    assert {("SMART_SCALP", "FIRED"), ("SMART_SCALP", "WAIT"), ("PULLBACK", "FIRED"), ("PULLBACK", "WAIT")} <= seen   # the replay really met all four


def test_the_score_parts_add_up_to_the_engines_score(replays):
    for n, r in replays:
        for side in ("BUY", "SELL"):
            sc = r["explain"]["smart_scalp"][side]["score"]
            assert min(sum(p["got"] for p in sc["parts"]), 10) == sc["got"], (n, side, sc)
            assert all(0 <= p["got"] <= p["of"] for p in sc["parts"]) and sum(p["of"] for p in sc["parts"]) == 11 and sc["need"] == engine.DEFAULTS["fcThreshold"]


def test_the_run_is_the_same_bytes_with_and_without_the_explanation(replays):
    """The explanation is one extra key, added only when asked for. Without it the result is what it was; with it,
    everything else is the same bytes — so no fire, table or drawing depends on it."""
    import json
    n, r = replays[-1]
    bare = engine.run("GOLD", "15m", BARS[:n], CTX, mintick=0.01)
    assert "explain" not in bare and "explain" in r
    rest = {k: v for k, v in r.items() if k != "explain"}
    assert json.dumps(rest, sort_keys=True, default=str) == json.dumps(bare, sort_keys=True, default=str)


def test_chasing_is_explained_with_its_own_numbers():
    cfg = dict(engine.DEFAULTS)
    S = {"c": 100.3, "atrValue": 1.0, "lgPbLo": 100.0, "lgPbHi": 105.0, "aeChaseMul": 1.0, "sellChaseOK": False, "sellZoneOK": True, "sellTouchAge": 2, "sellTrigOK": False,
         "scoreSell": 5, "scoreBuy": 4, "ss": {"sellRR": 2.0, "sellRisk": 1.0}, "sGrade": "D", "adjScoreSell": 5, "sV": 5, "sessionTrade": True, "sessionTxt": "NEW YORK",
         "lgSellCooldownOK": True, "allowed": True, "dxySquelched": False, "newsOK": True, "md": 0.0}
    x = explain._scalp(cfg, S, {"sellZoneMem": "FVG"}, False)
    chase = next(g for g in x["gates"] if g["name"] == "not chasing")
    assert chase["ok"] is False and chase["detail"].startswith("price is 0.3 ATR above the low of the last 20 bars; the rule wants at least 0.8 ATR")
    assert "last touch 2 bars ago, at FVG" in next(g for g in x["gates"] if g["name"].startswith("price touched a sell zone"))["detail"]
    assert x["word"] == "WAIT" and x["missing"][:1] == ["score at least 6"] and "not chasing" in x["missing"]


def test_a_value_the_snapshot_does_not_hold_is_not_available_never_a_pass():
    x = explain._scalp(dict(engine.DEFAULTS), {}, {}, True)
    assert x["word"] == "WAIT"
    assert [g["name"] for g in x["gates"] if g["ok"] is None]                     # unknown stays unknown
    assert not [g for g in x["gates"] if g["ok"] is True and g["name"] not in ("alerts switched on",)]


def test_a_note_price_is_never_read_as_the_yield():
    """Platform 5.282: UST10Y is the 10-year NOTE's PRICE. It moves opposite to the yield. If the yield name is ever
    pointed at it, the loader refuses: no request is made for it and the yield term reads N/A."""
    from datetime import datetime, timezone
    from signalmesh_terminal.v18 import service
    asked = []

    def get(sym, tf, n):
        asked.append(sym)
        step = {"15m": 900, "1h": 3600, "4h": 14400, "1d": 86400, "1m": 60}[tf]
        t0 = 1797300000 - 50 * step
        return {"freshness": {"state": "LIVE"}, "candles": [{"ts": datetime.fromtimestamp(t0 + i * step, timezone.utc).isoformat(), "open": 107.0, "high": 107.5, "low": 106.5, "close": 107.2,
                                                             "tick_volume": 10, "source": "test"} for i in range(50)]}
    _, ctx, cov = service.load(get, "GOLD", "15m", {"dxy": "DXY", "yield": "UST10Y", "oil": "OIL"}, now=1797300000 + 86400 * 2)
    assert "UST10Y" not in asked and ctx["yld_d"] == [] and cov["yld_d"]["state"].startswith("REFUSED — a note price is not a yield")
    asked.clear()
    _, ctx, cov = service.load(get, "GOLD", "15m", {"dxy": "DXY", "yield": "US10Y", "oil": "OIL"}, now=1797300000 + 86400 * 2)
    assert "US10Y" in asked and cov["yld_d"]["state"] == "OK" and len(ctx["yld_d"]) > 0          # the yield's own name is read as before
