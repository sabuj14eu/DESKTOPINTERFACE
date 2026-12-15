"""V18 FIRE STUDY (v18-fire-study-v1): tables with their n, never a verdict about which condition wins.

Evidence Authority: "A SPLIT SAMPLE IS A SMALLER SAMPLE … when the deciding cell is under the Evidence Law floor the honest
verdict is CANNOT SEPARATE."
"""
import json

from signalmesh_terminal.v18 import study


def fc(i, origin="LIVE", direction="LONG", events=("ENTRY", "TP1", "TP2"), r=1.5, symbol="GOLD", **alert):
    return {"symbol": symbol, "timeframe": "15m", "made_bar": 1_797_000_000 + i * 900, "direction": direction, "origin": origin,
            "outcomes": [{"event": e} for e in events], "r_multiple": r, "result": "x" + "".join(events),
            "detail": {"alert": json.dumps({"trend": "UP", "htf_align": True, "session": "LONDON", "grade": "A", **alert})}}


LOSS = dict(events=("ENTRY", "SL"), r=-1.0)


def test_every_cell_carries_its_n_and_a_small_cell_is_luck_never_a_finding():
    rows = [fc(i, session="LONDON") for i in range(25)] + [fc(100 + i, session="ASIA", **LOSS) for i in range(5)]
    t = study.build({"v18-smart-scalp": rows}, "2026-12-15T22:00:00+00:00")["tables"]["SMART_SCALP · v18.12 · LIVE"]
    assert t["total"]["finished"] == 30 and t["total"]["sample"] == "FEW" and t["total"]["avg_r"] == round((25 * 1.5 - 5) / 30, 2)
    ses = t["by"]["session"]
    assert ses["cells"]["LONDON"]["finished"] == 25 and ses["cells"]["LONDON"]["sample"] == "FEW" and ses["cells"]["LONDON"]["tp1_pct"] == 100.0
    assert ses["cells"]["ASIA"]["finished"] == 5 and ses["cells"]["ASIA"]["sample"] == "LUCK" and ses["cells"]["ASIA"]["sl_pct"] == 100.0
    # five losers in Asia are not "Asia loses": the cells cannot be separated
    assert ses["verdict"].startswith("CANNOT SEPARATE")
    assert t["by"]["HTF alignment"]["verdict"].startswith("ONE VALUE ONLY")


def test_two_cells_with_twenty_each_can_be_read_but_are_still_few_until_a_hundred():
    rows = [fc(i, htf_align=True) for i in range(20)] + [fc(100 + i, htf_align=False, **LOSS) for i in range(20)]
    v = study.build({"v18-pullback": rows}, "t")["tables"]["PULLBACK · v18.12 · LIVE"]["by"]["HTF alignment"]["verdict"]
    assert v.startswith("FEW") and "not a finding" in v
    big = [fc(i, htf_align=True) for i in range(100)] + [fc(1000 + i, htf_align=False, **LOSS) for i in range(100)]
    assert study.build({"v18-pullback": big}, "t")["tables"]["PULLBACK · v18.12 · LIVE"]["by"]["HTF alignment"]["verdict"].startswith("READABLE")


def test_live_and_backfill_and_the_two_engines_are_never_pooled():
    st = study.build({"v18-pullback": [fc(1), fc(2, origin="BACKFILL", **LOSS)], "v1813-pullback": [fc(3, **LOSS)]}, "t")
    T = st["tables"]
    assert T["PULLBACK · v18.12 · LIVE"]["total"]["recorded"] == 1 and T["PULLBACK · v18.12 · LIVE"]["total"]["tp1"] == 1
    assert T["PULLBACK · v18.12 · BACKFILL"]["total"]["recorded"] == 1 and T["PULLBACK · v18.12 · BACKFILL"]["total"]["sl_before_tp1"] == 1
    assert T["PULLBACK · v18.13 · LIVE"]["total"]["recorded"] == 1 and T["PULLBACK · v18.13 · BACKFILL"]["total"]["recorded"] == 0
    assert set(T) == {f"{k} · {e} · {o}" for k in ("PULLBACK", "SMART_SCALP") for e in ("v18.12", "v18.13") for o in ("LIVE", "BACKFILL")}


def test_counts_follow_the_journals_own_rules_open_and_never_entered_are_not_results():
    rows = [fc(1), fc(2, events=()), fc(3, events=("EXPIRED",), r=None), fc(4, events=("ENTRY", "EXPIRED"), r=None), fc(5, **LOSS)]
    c = study.build({"v18-smart-scalp": rows}, "t")["tables"]["SMART_SCALP · v18.12 · LIVE"]["total"]
    assert (c["recorded"], c["open"], c["never_entered"], c["finished"], c["tp1"], c["sl_before_tp1"], c["r_n"]) == (5, 1, 1, 3, 1, 1, 2)
    assert c["avg_r"] == 0.25 and c["tp1_pct"] == 33.3


def test_conditions_are_the_alerts_own_and_a_missing_one_is_not_recorded():
    scalp = fc(1, direction="SHORT", trend="UP", htf_align=False, session="NEW YORK", zone="PREMIUM", rsi=64, dxy_dir="RISING ↑", grade="B", score=7)
    c = study.conditions(scalp)
    assert c == {"side": "SELL", "trend": "against the 15m trend", "HTF alignment": "not aligned", "session": "NEW YORK", "zone": "PREMIUM", "RSI": "above 60",
                 "DXY": "DXY rising", "grade": "B", "score": "7 or 8", "instrument": "GOLD"}
    assert study.conditions(fc(2, dxy_dir="N/A"))["DXY"] == "DXY not available"            # not available is its own cell, never "neutral"
    assert study.conditions(fc(3, trend="NONE"))["trend"] == "no 15m trend"
    pb = study.conditions(fc(4))                                                           # a pullback alert carries no zone, RSI, DXY or score
    assert pb["zone"] is None and pb["RSI"] is None and pb["DXY"] is None and pb["score"] is None
    t = study.build({"v18-pullback": [fc(4)]}, "t")
    assert t["tables"]["PULLBACK · v18.12 · LIVE"]["by"]["RSI"]["verdict"].startswith("NOT RECORDED")
    assert "volume" in t["not_recorded"] and "NOT RECORDED — volume" in t["text"]
    broken = {**fc(5), "detail": {"alert": "{not json"}}
    assert study.conditions(broken)["session"] is None and study.conditions(broken)["side"] == "BUY"


def test_the_two_engines_are_compared_on_identical_fires_only():
    a = [fc(1), fc(2, **LOSS), fc(3)]                       # v18.12
    b = [fc(1), fc(2), fc(9, **LOSS)]                       # v18.13: same bars 1 and 2 (bar 2 with another result), its own bar 9
    p = study.build({"v18-pullback": a, "v1813-pullback": b}, "t")["v18.12_against_v18.13"]["PULLBACK · LIVE"]
    assert p["both"] == 2 and p["same_result_on_both"] == 1
    assert p["v18.12_on_the_fires_both_made"]["finished"] == 2 and p["v18.12_on_the_fires_both_made"]["avg_r"] == 0.25
    assert p["v18.13_on_the_fires_both_made"]["avg_r"] == 1.5
    assert p["only_v18.12"]["recorded"] == 1 and p["only_v18.13"]["recorded"] == 1 and p["only_v18.13"]["sl_before_tp1"] == 1


def test_it_names_no_winner_and_says_whose_population_it_is():
    st = study.build({"v18-smart-scalp": [fc(i, session="LONDON") for i in range(120)] + [fc(500 + i, session="ASIA", **LOSS) for i in range(120)]}, "t")
    text = st["text"].lower()
    for word in ("winner", "best", "worst", "should", "recommend", "block ", "remove"):
        assert word not in text, word
    assert "not v18's real trades" in st["authority"] and "only v18's own filled trades may justify" in st["authority"]
    assert "No cell is a finding by itself" in st["text"]


def test_the_route_reads_the_journal_and_says_so_when_there_is_none(client):
    d = client.get("/api/terminal/v18/study").json()
    assert d["method_version"] == "v18-fire-study-v1"
    assert d["state"] in ("OK", "NOT_CONFIGURED")
    if d["state"] == "NOT_CONFIGURED":
        assert "nothing to study" in d["note"]
    else:
        assert "V18 FIRE STUDY" in d["text"] and len(d["tables"]) == 8
