"""radar-strip-v1 — the four rules of the Asset Radar row (radar.py), and the switch. The terminal computes nothing here."""
import copy
from pathlib import Path

from signalmesh_terminal import radar
from signalmesh_terminal.providers.fixture import FixtureProvider

FIX = Path(__file__).parent / "fixtures"


def answer():
    return FixtureProvider(FIX).market_early_move()


def test_only_what_signalmesh_lists_as_attention_is_shown_untouched_and_in_its_order():
    raw = answer(); v = radar.view(raw, "2026-12-17T14:46:00+00:00")
    assert v["state"] == "ANSWERED" and v["radar_state"] == "LIVE" and v["platform_rule"] == "early-move-v1"
    assert [r["symbol"] for r in v["rows"]] == raw["attention"] == ["SILVER", "ETH", "GOLD", "DOT"]         # rule a, SignalMesh's order
    by = {a["symbol"]: a for a in raw["assets"]}
    for r in v["rows"]:
        a = by[r["symbol"]]
        assert (r["state"], r["direction"], r["n_on"], r["summary"], r["change_pct"], r["price"], r["since"]) == \
               (a["state"], a["direction"], a["n_on"], a["summary"], a["change_pct"], a["price"], a["since"])
        assert [e["text"] for e in r["evidence"]] == [e["text"] for e in a["evidence"]]
    assert "BTC" not in {r["symbol"] for r in v["rows"]}                                                     # QUIET is not on the row
    assert v["measured"] == 7 and v["not_measured"] == 1                                                     # USDJPY: not measured, never quiet
    assert [f["symbol"] for f in v["feed"]] == ["DOT", "SILVER", "GOLD", "ETH"] and v["feed"][0]["to"] == "MOVING"
    assert "DISPLAY ONLY" in v["authority"] and "not validated" in v["authority"]


def test_a_radar_that_is_not_live_lists_nothing():
    for word in ("STALE", "COLD", "COMPUTING", "FAILED"):
        raw = answer(); raw["radar_state"] = word
        v = radar.view(raw, "t")
        assert v["state"] == "ANSWERED" and v["radar_state"] == word and v["rows"] == [] and v["feed"] == [] and word in v["why"]


def test_no_answer_is_not_nothing_to_watch():
    v = radar.no_answer("t", "SignalMesh gave no radar answer: 404")
    assert v["state"] == "NO_ANSWER" and v["rows"] == [] and v["radar_state"] is None and v["measured"] is None
    for bad in (None, {}, {"assets": []}, {"radar_state": "LIVE"}, {"assets": "x", "radar_state": "LIVE"}):
        assert radar.view(bad, "t")["state"] == "NO_ANSWER"


def test_a_word_this_terminal_does_not_know_is_left_out_and_counted():
    raw = answer(); raw = copy.deepcopy(raw)
    next(a for a in raw["assets"] if a["symbol"] == "SILVER")["state"] = "ABOUT TO EXPLODE"
    next(a for a in raw["assets"] if a["symbol"] == "ETH")["direction"] = "SIDEWAYS"
    v = radar.view(raw, "t")
    assert [r["symbol"] for r in v["rows"]] == ["ETH", "GOLD", "DOT"] and v["left_out"] == 1
    assert next(r for r in v["rows"] if r["symbol"] == "ETH")["direction"] is None                           # an unknown direction is no direction


def test_the_row_is_on_and_asks_once_a_minute_for_everything(client):
    from signalmesh_terminal import routes
    v = client.get("/api/terminal/early-move").json()
    assert v["state"] == "ANSWERED" and v["ask_every_s"] == 60 and [r["symbol"] for r in v["rows"]][:2] == ["SILVER", "ETH"]
    for _ in range(5):
        client.get("/api/terminal/early-move")
    assert routes.provider().radar_calls == 1


def test_switched_off_there_is_no_row_and_signalmesh_is_not_asked(monkeypatch):
    from signalmesh_terminal import routes
    monkeypatch.setenv("SMT_PROVIDER", "fixture"); monkeypatch.setenv("SMT_ENV", "test"); monkeypatch.setenv("SMT_AUTH", "open")
    monkeypatch.setenv("SMT_ACCESS_TOKEN", ""); monkeypatch.setenv("SMT_WEB_DIST", "/nonexistent"); monkeypatch.setenv("SMT_RADAR", "false")
    routes.reset_for_tests()
    from fastapi.testclient import TestClient
    from signalmesh_terminal.main import create_app
    off = TestClient(create_app()).get("/api/terminal/early-move").json()
    assert off["state"] == "OFF" and off["rows"] == [] and getattr(routes.provider(), "radar_calls", 0) == 0
    routes.reset_for_tests()


def test_an_older_platform_reads_no_answer_and_is_not_asked_again_at_once(client, monkeypatch):
    from signalmesh_terminal import routes
    from signalmesh_terminal.providers.base import ProviderError
    calls = []

    def down():
        calls.append(1); raise ProviderError("SignalMesh answered 404 for /api/v1/market/early-move", state="ERROR", status=404)
    monkeypatch.setattr(routes.provider(), "market_early_move", down)
    v = client.get("/api/terminal/early-move").json()
    assert v["state"] == "NO_ANSWER" and "404" in v["why"] and v["rows"] == []
    client.get("/api/terminal/early-move")
    assert len(calls) == 1


def test_a_market_signalmesh_says_is_closed_is_counted_as_closed_not_as_not_measured():
    """Platform 5.292: a market closed for the weekend is not read, and SignalMesh counts it apart. Its own number, shown as it is."""
    raw = answer()
    assert radar.view(raw, "t")["closed"] is None                                                            # an older platform sends no count: nothing is said
    raw["unknown"] = [{"symbol": "GOLD", "reason": "market closed — weekend", "closed": True}, {"symbol": "SILVER", "reason": "market closed — weekend", "closed": True},
                      {"symbol": "USDJPY", "reason": "bars are stale on the market clock", "closed": False}]
    raw["closed"] = 2
    v = radar.view(raw, "t")
    assert v["closed"] == 2 and v["not_measured"] == 1                                                       # the two counts never overlap
    for bad in (5, -1, "2", True):                                                                           # a count that cannot be SignalMesh's is not used
        raw["closed"] = bad
        w = radar.view(raw, "t")
        assert w["closed"] is None and w["not_measured"] == 3
    assert radar.no_answer("t", "x")["closed"] is None and radar.off()["closed"] is None

