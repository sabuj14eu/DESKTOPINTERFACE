"""macro-box-v1 — SignalMesh's macro readings pass through untouched; no answer is said, never drawn as a value."""
import json
from pathlib import Path

from signalmesh_terminal import macro_readings as mb

FIX = Path(__file__).parent / "fixtures"


def raw():
    return json.loads((FIX / "macro_readings.json").read_text())


def test_the_rows_are_the_platforms_untouched():
    p = raw(); v = mb.view(p, "t")
    assert v["state"] == "ANSWERED" and v["platform_rule"] == "macro-readings-v1" and v["rows"] == p["rows"]
    by = {r["symbol"]: r for r in v["rows"]}
    assert by["DXY"]["official"] is None and by["DXY"]["bias"]["trend"] == "neutral"
    assert by["US10Y"]["bias"]["state"] == "STALE" and by["US10Y"]["bias"]["trend"] is None            # a stale trend is not sent, and none is made up
    assert by["VIX"]["bias"]["state"] == "NO_ROW" and by["VIX"]["official"]["as_of"] == "2026-12-07"
    assert (v["bias_live"], v["bias_of"]) == (1, 3)


def test_a_row_out_of_shape_is_left_out_and_counted_never_repaired():
    p = raw(); p["rows"][2].pop("witness"); p["rows"].append("VIX")
    v = mb.view(p, "t")
    assert [r["symbol"] for r in v["rows"]] == ["DXY", "US10Y"] and v["why"].startswith("2 row(s)")
    assert mb.view({"rows": [{"symbol": "DXY"}]}, "t")["state"] == "NO_ANSWER"
    assert mb.view({}, "t")["state"] == "NO_ANSWER" and mb.view(None, "t")["state"] == "NO_ANSWER"


def test_the_route_answers_and_a_failed_read_is_no_answer_asked_once(client, monkeypatch):
    from signalmesh_terminal import routes
    from signalmesh_terminal.providers.base import ProviderError
    v = client.get("/api/terminal/macro-readings").json()
    assert v["state"] == "ANSWERED" and [r["symbol"] for r in v["rows"]] == ["DXY", "US10Y", "VIX"] and v["ask_every_s"] == 120
    routes.reset_for_tests()
    calls = []

    def down():
        calls.append(1); raise ProviderError("SignalMesh answered 404 for /api/v1/macro/readings", state="ERROR", status=404)
    monkeypatch.setattr(routes.provider(), "macro_readings", down)
    v = client.get("/api/terminal/macro-readings").json()
    assert v["state"] == "NO_ANSWER" and "404" in v["why"] and v["rows"] == []
    client.get("/api/terminal/macro-readings")
    assert len(calls) == 1


def test_the_stress_row_carries_the_platforms_own_count_for_the_short_form():
    from signalmesh_terminal import stress
    from signalmesh_terminal.providers.fixture import FixtureProvider
    rawa = FixtureProvider(FIX).market_stress(["GOLD", "ZZZ"])
    r = {x["symbol"]: x for x in stress.view(rawa, ["GOLD", "ZZZ"], "t")["assets"]}
    assert (r["GOLD"]["measured"], r["GOLD"]["of"]) == (1, 3)
    assert (r["ZZZ"]["measured"], r["ZZZ"]["of"]) == (None, None)                                       # no module: no count is invented
