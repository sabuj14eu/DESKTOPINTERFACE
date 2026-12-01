"""BROKER POSITIONS VERSUS JOURNAL (position-source-v1). Four kinds, never merged: broker-confirmed open
positions, broker-confirmed pending orders, SignalMesh journal positions, SignalMesh journal orders.
A broker figure exists only when the account row ITSELF carries the list; otherwise the broker side is
NOT AVAILABLE with no count at all — never 0, because zero is a claim. A journal count is the journal's."""
from signalmesh_terminal import accounts as acct
from signalmesh_terminal.providers.fixture import FixtureProvider

# what SignalMesh's GET /api/v1/accounts really sends: no `positions`, no `orders`
ROW = {"login": "52001234", "broker": "Fixture Markets Ltd", "server": "FixtureMarkets-Demo", "platform": "mt5", "currency": "USD", "status": "active",
       "online": True, "last_heartbeat": "2026-11-06T18:22:40+00:00", "balance": 10000.0, "equity": 10240.0, "free_margin": 9800.0,
       "floating_pnl": 240.0, "margin": None, "margin_level": None, "trade_mode": 0}


def _trade(i, status, login="52001234"):
    return {"id": i, "symbol": "GOLD", "direction": "BUY", "lots": 0.1, "entry": 4200.0, "exit": None, "sl": 4190.0, "tp": 4230.0, "status": status,
            "profit": 1.0, "session": "london", "open_time": "2026-11-06T10:00:00", "close_time": None, "ticket": str(9000 + i),
            "account_login": login, "signal_id": None, "comment": None, "sender": None, "sender_state": "NOT_JOINED"}


def _platform(monkeypatch, trades):
    monkeypatch.setattr(FixtureProvider, "accounts", lambda self, path: [dict(ROW)])
    monkeypatch.setattr(FixtureProvider, "trades", lambda self, limit=200, status="": [t for t in trades if not status or t["status"] == status])


def _detail(client):
    a = client.get("/api/terminal/accounts").json()["accounts"][0]
    return client.get(f"/api/terminal/account?id={a['id']}").json()


def test_journal_rows_are_never_a_broker_figure(client, monkeypatch):
    _platform(monkeypatch, [_trade(1, "open"), _trade(2, "open"), _trade(3, "pending"), _trade(4, "closed")])
    d = _detail(client)
    # the broker side: not sent -> a state and a sentence, and NO count
    for key, note in (("broker_positions", acct.NO_BROKER_POSITIONS), ("broker_orders", acct.NO_BROKER_ORDERS)):
        assert d[key]["state"] == "NOT_AVAILABLE" and d[key]["count"] is None and d[key]["rows"] == [] and d[key]["note"] == note
    assert d["broker_positions"]["note"] == "NOT AVAILABLE — SignalMesh sends no broker-confirmed positions"
    # the journal side: counted, and named as the journal's
    assert (d["journal_positions"]["state"], d["journal_positions"]["count"]) == ("OK", 2)
    assert (d["journal_orders"]["state"], d["journal_orders"]["count"]) == ("OK", 1)
    for key in ("journal_positions", "journal_orders"):
        assert d[key]["source"].startswith("SignalMesh trade journal (/api/v1/trades)") and "not broker-confirmed" in d[key]["source"]
    assert d["positions_kind"] == d["orders_kind"] == "SIGNALMESH_JOURNAL"
    assert [r["ticket"] for r in d["positions"]] == [r["ticket"] for r in d["journal_positions"]["rows"]]      # the rows on screen are the journal's
    assert "four kinds, never merged" in d["position_rule"] and "never 0" in d["position_rule"]


def test_an_empty_journal_is_zero_journal_rows_and_still_no_broker_figure(client, monkeypatch):
    _platform(monkeypatch, [_trade(4, "closed")])
    d = _detail(client)
    assert d["journal_positions"]["count"] == 0 and d["journal_orders"]["count"] == 0
    assert d["broker_positions"]["count"] is None and d["broker_orders"]["count"] is None        # zero is a claim the broker did not make
    assert d["broker_positions"]["state"] == d["broker_orders"]["state"] == "NOT_AVAILABLE"


def test_broker_figure_only_from_a_list_on_the_account_row(client):
    # the fixture's account rows carry `positions` / `orders` lists: that list, and nothing else, is the proof
    acc = client.get("/api/terminal/accounts").json()["accounts"]
    demo, live = (client.get(f"/api/terminal/account?id={a['id']}").json() for a in acc)
    assert (demo["broker_positions"]["state"], demo["broker_positions"]["count"]) == ("REPORTED", 1)
    assert (demo["broker_orders"]["state"], demo["broker_orders"]["count"]) == ("REPORTED", 1)
    assert "carries a `positions` list" in demo["broker_positions"]["proof"] and demo["positions_kind"] == "BROKER_REPORTED"
    # a reported EMPTY list is a broker-confirmed zero; that is the only way a broker 0 appears
    assert (live["broker_positions"]["state"], live["broker_positions"]["count"]) == ("REPORTED", 0)
    # the journal is still its own kind beside it; here its rows name no account and there are 3 accounts -> unknown, not 0
    assert live["journal_positions"]["state"] == "NOT_ATTRIBUTABLE" and live["journal_positions"]["count"] is None


def test_unreadable_journal_is_unknown_not_zero():
    j = acct.journal_set([], "open", "journal rows matched on their own account field", error="SignalMesh unreachable")
    assert j["state"] == "ERROR" and j["count"] is None
    b = acct.broker_set(None, "order", "/api/v1/accounts")
    assert b["count"] is None and b["note"] == acct.NO_BROKER_ORDERS


def test_trade_history_is_named_as_the_journal(client):
    d = client.get("/api/terminal/trades").json()
    assert d["kind"].startswith("SIGNALMESH JOURNAL") and "not a live broker statement" in d["kind"]
    assert "BROKER TRADES" not in d["kind"] and "MT5 truth" not in d["source"]
