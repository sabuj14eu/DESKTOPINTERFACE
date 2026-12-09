"""stress-box-v1 — the four rules the platform wrote for the box (its note of 8 Dec 2026), and the switch."""
import json
from pathlib import Path

from signalmesh_terminal import stress
from signalmesh_terminal.providers.fixture import FixtureProvider

FIX = Path(__file__).parent / "fixtures"
ASKED = ["GOLD", "SILVER", "EURUSD", "BTC", "US100", "US10Y", "OIL", "ZZZ"]


def answer(names=ASKED):
    return FixtureProvider(FIX).market_stress(names)


def rows(v):
    return {r["symbol"]: r for r in v["assets"]}


def test_every_value_is_the_platforms_untouched_and_display_carries_the_coverage():
    raw = answer(); v = stress.view(raw, ASKED, "2026-12-09T11:30:00+00:00"); r = rows(v)
    assert [x["symbol"] for x in v["assets"]] == ASKED                                   # the asked order
    for a in raw["assets"]:
        mine = r[a["asked"]]
        assert (mine["word"], mine["display"], mine["text"], mine["coverage"], mine["driver"], mine["as_of"]) == \
               (a["word"], a["display"], a["text"], a["coverage"], a["driver"], a["as_of"])
    assert r["GOLD"]["display"] == "ELEVATED (1 of 3 indicators measured)" and r["GOLD"]["driver"] == "GOLD_VOL"     # rule b
    assert r["GOLD"]["as_of"] == "2026-12-08"                                            # rule c: the date is carried
    assert v["platform_rule"] == "stress-monitor-v1" and "DISPLAY ONLY" in v["authority"]


def test_a_named_asset_lists_only_the_indicators_behind_its_own_word():
    """Platform 5.270: GOLD and SILVER each read their own word. SILVER's box must not list gold's volatility, and the other way."""
    r = rows(stress.view(answer(ASKED + ["PLATINUM"]), ASKED + ["PLATINUM"], "t"))
    assert [i["key"] for i in r["GOLD"]["indicators"]] == ["GOLD_VOL", "COMEX_STOCKS", "LEASE_RATES"] and r["GOLD"]["basis"] == "own"
    assert [i["key"] for i in r["SILVER"]["indicators"]] == ["SILVER_VOL", "COMEX_STOCKS", "LEASE_RATES"]
    assert r["SILVER"]["display"] == "NORMAL (1 of 3 indicators measured)" and r["SILVER"]["driver"] == "SILVER_VOL"
    assert r["PLATINUM"]["display"] == "UNKNOWN (0 of 2 indicators measured)" and r["PLATINUM"]["basis"] == "shared"
    assert [i["key"] for i in r["PLATINUM"]["indicators"]] == ["COMEX_STOCKS", "LEASE_RATES"]                      # no other asset's reading under it
    assert [b["key"] for b in r["GOLD"]["blind"]] == ["COMEX_STOCKS", "LEASE_RATES"]
    # a descriptive reading gives no word and stands behind none: listed apart, never among the indicators
    assert [i["key"] for i in r["GOLD"]["descriptive"]] == ["GOLD_SILVER_RATIO"] and r["GOLD"]["descriptive"][0]["word"] is None
    assert r["GOLD"]["indicators"][0]["added"] is True and r["GOLD"]["indicators"][0]["freshness"] == "FRESH"
    assert [i["freshness"] for i in r["OIL"]["indicators"]][:2] == ["FRESH", "AGING"]                               # aging is still a word


def test_an_older_answer_without_key_lists_reads_the_modules_indicators():
    raw = answer(["EURUSD"])
    for k in ("measured_keys", "missing_keys", "basis", "completeness"):
        raw["assets"][0].pop(k)
    r = rows(stress.view(raw, ["EURUSD"], "t"))["EURUSD"]
    assert [i["key"] for i in r["indicators"]] == ["EURUSD_VOL", "FX_FUNDING"] and r["basis"] is None


def test_unknown_is_its_own_word_never_normal_and_never_blank():
    r = rows(stress.view(answer(), ASKED, "t"))
    assert r["US10Y"]["word"] == "UNKNOWN" and r["US10Y"]["display"] == "UNKNOWN (0 of 3 indicators measured)" and r["US10Y"]["state"] == "ANSWERED"
    assert r["ZZZ"]["word"] == "UNKNOWN" and r["ZZZ"]["module"] is None and "never Normal" in r["ZZZ"]["why"]      # a name with no module: shown, as UNKNOWN
    assert "Not measured" in r["US10Y"]["text"]


def test_no_answer_is_not_a_word():
    v = stress.no_answer(ASKED, "t", "SignalMesh gave no stress answer: 404")
    assert v["state"] == "NO_ANSWER" and all(a["state"] == "NO_ANSWER" and a["word"] is None and a["display"] == "STRESS: NO ANSWER" for a in v["assets"])
    # a name missing from the answer, a word this terminal does not know, an answer without assets: each NO ANSWER, nothing guessed
    raw = answer(["GOLD"]); r = rows(stress.view(raw, ["GOLD", "EURUSD"], "t"))
    assert r["GOLD"]["word"] == "ELEVATED" and r["EURUSD"]["state"] == "NO_ANSWER" and r["EURUSD"]["word"] is None
    raw = answer(["GOLD"]); raw["assets"][0]["word"] = "CALM"
    assert rows(stress.view(raw, ["GOLD"], "t"))["GOLD"]["state"] == "NO_ANSWER"
    raw = answer(["GOLD"]); raw["assets"][0]["display"] = ""
    assert rows(stress.view(raw, ["GOLD"], "t"))["GOLD"]["state"] == "NO_ANSWER"
    assert stress.view({"modules": []}, ["GOLD"], "t")["state"] == "NO_ANSWER" and stress.view(None, ["GOLD"], "t")["state"] == "NO_ANSWER"


def test_the_box_is_on_and_asks_once_for_all_names(client):
    from signalmesh_terminal import routes
    v = client.get("/api/terminal/stress").json()
    assert v["state"] == "ANSWERED" and v["ask_every_s"] == 300
    r = rows(v); watch = client.get("/api/terminal/instruments").json()["watch"]
    assert list(r) == watch and r["GOLD"]["display"] == "ELEVATED (1 of 3 indicators measured)"
    for _ in range(5):
        client.get("/api/terminal/stress")
    assert routes.provider().stress_calls == 1                                             # one call for all names, kept 5 minutes


def test_switched_off_there_is_no_box_and_signalmesh_is_not_asked(monkeypatch):
    from signalmesh_terminal import routes
    monkeypatch.setenv("SMT_PROVIDER", "fixture"); monkeypatch.setenv("SMT_ENV", "test"); monkeypatch.setenv("SMT_AUTH", "open")
    monkeypatch.setenv("SMT_ACCESS_TOKEN", ""); monkeypatch.setenv("SMT_WEB_DIST", "/nonexistent"); monkeypatch.setenv("SMT_STRESS", "false")
    routes.reset_for_tests()
    from fastapi.testclient import TestClient
    from signalmesh_terminal.main import create_app
    off = TestClient(create_app()).get("/api/terminal/stress").json()
    assert off["state"] == "OFF" and off["assets"] == [] and getattr(routes.provider(), "stress_calls", 0) == 0
    routes.reset_for_tests()


def test_a_failed_call_reads_no_answer_and_is_not_asked_again_at_once(client, monkeypatch):
    from signalmesh_terminal import routes
    from signalmesh_terminal.providers.base import ProviderError
    c = client
    calls = []

    def down(symbols):
        calls.append(1); raise ProviderError("SignalMesh answered 404 for /api/v1/market/stress", state="ERROR", status=404)
    monkeypatch.setattr(routes.provider(), "market_stress", down)
    v = c.get("/api/terminal/stress").json()
    assert v["state"] == "NO_ANSWER" and "404" in v["why"] and all(a["display"] == "STRESS: NO ANSWER" for a in v["assets"]) and v["assets"]
    c.get("/api/terminal/stress")
    assert len(calls) == 1


def test_the_fixture_has_the_platforms_field_names():
    m = json.loads((FIX / "stress.json").read_text())["modules"][0]
    assert {"module", "label", "word", "text", "display", "driver", "measured", "indicators_total", "coverage", "as_of", "blind", "indicators",
            "measured_keys", "missing_keys", "completeness", "descriptive", "by_asset", "shared"} == set(m)          # platform 5.270, read on 9 Dec 2026
