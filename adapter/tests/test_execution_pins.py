"""EXECUTION GATES — PINS. Nothing here tests new behaviour: these tests FREEZE what exists, so a later
change cannot flip a gate or loosen place() silently. To change any of it a person must edit this file,
which is the point: every gate stays NOT BUILT until it is implemented AND independently tested.

Pinned: the gate names; NOT BUILT for every one of them on every route and in every adapter's preflight;
the exact refusal of place() in every adapter, at the method and at the HTTP route; that no adapter
overrides place(); that place() has no path that returns; that no setting changes any of it.

The readiness summary of the System Health tab is pinned here too: its five rows, their words, and the
fact that moves each one."""
import ast
import inspect
import textwrap
from pathlib import Path

import pytest

from signalmesh_terminal import accounts as acct
from signalmesh_terminal import readiness as ready
from signalmesh_terminal.brokers import base as broker_base
from signalmesh_terminal.brokers.base import GATES, BrokerAdapter, ExecutionRefused, OrderIntent, PlanForTicket
from signalmesh_terminal.brokers.ctrader import CTraderBroker
from signalmesh_terminal.brokers.manual import ManualBroker
from signalmesh_terminal.brokers.mt5 import MT5Broker
from signalmesh_terminal.providers.fixture import FixtureProvider

SRC = Path(__file__).resolve().parent.parent / "signalmesh_terminal"
ADAPTERS = (ManualBroker, MT5Broker, CTraderBroker)
# the gate list as it stands, by name. docs/EXECUTION_ROADMAP.md lists the same gates in the same order.
PINNED_GATES = ("engine READY (fresh snapshot)", "explicit user approval of this exact ticket",
                "duplicate protection on signal_id per account", "position reconciliation against the broker",
                "SignalMesh risk limits and emergency stop", "audit journal entry")
REFUSAL = "{mode}: live order placement is DISABLED in this development phase (Phases 1-5 are display-only; see docs/EXECUTION_ROADMAP.md)"
PLAN = PlanForTicket("GOLD", "BUY", "BUY LIMIT", 1.0, 0.5, 2.0, None, 2.0, "SIG", "READY")


# ------------------------------------------------------------------ the gates
def test_the_gates_are_these_by_name():
    assert GATES == PINNED_GATES


def test_every_gate_reads_not_built_on_every_route(client):
    want = [{"gate": g, "state": "NOT BUILT"} for g in PINNED_GATES]
    assert client.get("/api/terminal/execution/modes").json()["gates"] == want
    assert client.get("/api/terminal/health").json()["execution"]["gates"] == want
    assert client.get("/api/terminal/system").json()["execution"]["gates"] == want


def test_every_adapter_preflight_lists_every_gate_not_built_and_allows_nothing():
    intent = OrderIntent(signal_id="SIG", symbol="GOLD", side="BUY", order_kind="LIMIT", entry=1.0, sl=0.5, tp=2.0)
    for cls in ADAPTERS:
        p = cls().preflight(intent)
        assert p["allowed"] is False and p["sent_to_broker"] is False
        assert p["gates"] == [{"gate": g, "state": "NOT BUILT"} for g in PINNED_GATES]


def test_no_source_line_gives_a_gate_another_state():
    """The only state ever written beside a gate in the adapter is the literal NOT BUILT."""
    for name in ("brokers/base.py", "routes.py"):
        tree = ast.parse((SRC / name).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                keys = [k.value for k in node.keys if isinstance(k, ast.Constant)]
                if "gate" in keys and "state" in keys:
                    state = node.values[keys.index("state")]
                    assert isinstance(state, ast.Constant) and state.value == "NOT BUILT", f"{name}:{node.lineno} gives a gate a state other than NOT BUILT"


def test_can_place_is_false_everywhere(client, monkeypatch):
    for text in ((SRC / "routes.py").read_text(), (SRC / "brokers" / "base.py").read_text()):
        assert '"can_place": True' not in text and "can_place=True" not in text
    m = client.get("/api/terminal/execution/modes").json()
    assert m["can_place"] is False and all(x["can_place"] is False for x in m["modes"])
    assert [(x["mode"], x["state"]) for x in m["modes"]] == [("MANUAL", "AVAILABLE"), ("MT5", "DISABLED"), ("CTRADER", "NOT_CONFIGURED")]
    assert client.get("/api/terminal/health").json()["execution"]["can_place"] is False


# ------------------------------------------------------------------ place()
def test_place_refuses_with_exactly_this_message_in_every_adapter():
    for cls in ADAPTERS:
        b = cls()
        for approval in ("", "yes", "APPROVED", "I approve this exact ticket"):
            with pytest.raises(ExecutionRefused) as exc:
                b.place(PLAN, approval)
            assert str(exc.value) == REFUSAL.format(mode=b.mode)


def test_no_adapter_overrides_place_and_place_cannot_return():
    for cls in ADAPTERS:
        assert "place" not in vars(cls), f"{cls.__name__} overrides place()"
        assert cls.place is BrokerAdapter.place
    fn = ast.parse(textwrap.dedent(inspect.getsource(BrokerAdapter.place))).body[0]
    body = [n for n in fn.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    assert len(body) == 1 and isinstance(body[0], ast.Raise), "place() must be one unconditional raise"
    assert not any(isinstance(n, (ast.Return, ast.If, ast.Try, ast.Call)) and not _is_the_refusal(n) for n in ast.walk(fn) if n is not fn)


def _is_the_refusal(node) -> bool:
    return isinstance(node, ast.Call) and getattr(node.func, "id", "") == "ExecutionRefused"


def test_the_broker_package_still_opens_no_connection():
    for p in (SRC / "brokers").glob("*.py"):
        text = p.read_text()
        for lib in ("import httpx", "import requests", "import socket", "import urllib", "MetaTrader5", "import websocket", "import aiohttp"):
            assert lib not in text, f"{p.name} imports {lib}"
    assert inspect.getsource(broker_base).count("def place(") == 1


def test_place_route_is_403_for_every_mode_whatever_is_sent(client):
    for mode in ("MANUAL", "MT5", "CTRADER", "mt5"):
        for approval in ("", "yes"):
            r = client.post("/api/terminal/execution/place", json={"symbol": "GOLD", "mode": mode, "approval": approval})
            assert r.status_code == 403 and r.json()["detail"] == REFUSAL.format(mode=mode.upper())
    assert client.post("/api/terminal/execution/place", json={"symbol": "GOLD", "mode": "NOPE"}).status_code == 400


def test_the_execution_setting_changes_nothing(monkeypatch):
    monkeypatch.setenv("SMT_PROVIDER", "fixture"); monkeypatch.setenv("SMT_ENV", "test"); monkeypatch.setenv("SMT_AUTH", "open")
    monkeypatch.setenv("SMT_WEB_DIST", "/nonexistent"); monkeypatch.setenv("SMT_EXECUTION_ENABLED", "true")
    from fastapi.testclient import TestClient

    from signalmesh_terminal import routes
    from signalmesh_terminal.main import create_app
    routes.reset_for_tests()
    try:
        c = TestClient(create_app())
        m = c.get("/api/terminal/execution/modes").json()
        assert m["enabled"] is True and m["can_place"] is False and all(g["state"] == "NOT BUILT" for g in m["gates"])
        assert m["readiness"]["state"] == "NOT READY"
        r = c.post("/api/terminal/execution/place", json={"symbol": "GOLD", "mode": "MT5", "approval": "yes"})
        assert r.status_code == 403 and r.json()["detail"] == REFUSAL.format(mode="MT5")
    finally:
        routes.reset_for_tests()


def test_manual_ticket_still_needs_a_ready_plan_and_sends_nothing(client):
    t = client.post("/api/terminal/execution/ticket", json={"symbol": "GOLD", "mode": "MANUAL"}).json()
    assert t["sent_to_broker"] is False
    for mode in ("MT5", "CTRADER"):
        assert client.post("/api/terminal/execution/ticket", json={"symbol": "GOLD", "mode": mode}).status_code == 403


# ------------------------------------------------------------------ the readiness summary
ROW = {"login": "52001234", "broker": "Fixture Markets Ltd", "server": "FixtureMarkets-Demo", "platform": "mt5", "currency": "USD", "status": "active",
       "online": True, "last_heartbeat": "2026-11-06T18:22:40+00:00", "balance": 10000.0, "equity": 10240.0, "free_margin": 9800.0,
       "floating_pnl": 240.0, "margin": None, "margin_level": None, "trade_mode": 0}
V7, V18 = "52001234", "70445566"


class _Rows:
    def __init__(self, rows):
        self.rows = rows

    def accounts(self, path):
        return self.rows


def _summary(rows, v18):
    d = acct.build(_Rows(rows), "/api/v1/accounts", {}, [])
    out = ready.summary(d, "", v18, ready.execution_state(False, False, [{"gate": g, "state": "NOT BUILT"} for g in GATES]))
    return {r["key"]: r for r in out["rows"]}, [r["line"] for r in out["rows"]]


def test_summary_rows_and_words_as_production_sends_them():
    """Two accounts as /api/v1/accounts sends them (no snapshot field, no positions): v7's reporting, v18's not."""
    rows, lines = _summary([dict(ROW, login=V7), dict(ROW, login=V18, online=False, last_heartbeat="2026-11-28T09:00:00+00:00")], {"logins": [V18], "error": ""})
    assert lines == ["Account heartbeat — PARTIAL", "Broker position reconciliation — NOT VERIFIED", "V18 account connectivity — WARNING",
                     "Execution safety gates — NOT READY", "Live trading readiness — NOT READY"]
    assert "heartbeat known for 1 of 2" in rows["account_heartbeat"]["detail"] and "broker snapshot time not confirmed" in rows["account_heartbeat"]["detail"]
    assert "OFFLINE" in rows["v18_connectivity"]["detail"] and "2026-11-28T09:00:00+00:00" in rows["v18_connectivity"]["detail"]
    assert "6 of 6 gates NOT BUILT" in rows["execution_gates"]["detail"]
    for r in rows.values():
        assert r["fact"] and r["detail"]
        assert V7 not in r["detail"] and V18 not in r["detail"]                 # only the masked form ever leaves


def test_v18_row_follows_the_v18_accounts_own_heartbeat():
    both = [dict(ROW, login=V7), dict(ROW, login=V18)]
    rows, _ = _summary(both, {"logins": [V18], "error": ""})
    assert rows["v18_connectivity"]["state"] == "HEARTBEAT ONLINE" and "not a test of the v18 executor" in rows["v18_connectivity"]["detail"]
    # v7's account going quiet does not touch the v18 row; v18's does
    rows, _ = _summary([dict(ROW, login=V7, online=False), dict(ROW, login=V18)], {"logins": [V18], "error": ""})
    assert rows["v18_connectivity"]["state"] == "HEARTBEAT ONLINE" and rows["account_heartbeat"]["state"] == "PARTIAL"
    rows, _ = _summary([dict(ROW, login=V7), dict(ROW, login=V18, online=False)], {"logins": [V18], "error": ""})
    assert rows["v18_connectivity"]["state"] == "WARNING"
    # not identifiable: never a guess — UNKNOWN, or WARNING when some account is outside the window
    rows, _ = _summary(both, {"logins": [], "error": ""})
    assert rows["v18_connectivity"]["state"] == "UNKNOWN" and "names no v18 account" in rows["v18_connectivity"]["detail"]
    rows, _ = _summary([dict(ROW, login=V7), dict(ROW, login=V18, online=False)], {"logins": [], "error": ""})
    assert rows["v18_connectivity"]["state"] == "WARNING"
    rows, _ = _summary(both, {"logins": None, "error": "SignalMesh unreachable"})
    assert rows["v18_connectivity"]["state"] == "UNKNOWN"
    rows, _ = _summary(both, {"logins": ["99990000"], "error": ""})
    assert rows["v18_connectivity"]["state"] == "WARNING" and "not among the accounts SignalMesh lists" in rows["v18_connectivity"]["detail"]


def test_account_heartbeat_row_improves_only_with_its_fact():
    rows, _ = _summary([], {"logins": [], "error": ""})
    assert rows["account_heartbeat"]["state"] == "NOT AVAILABLE"
    rows, _ = _summary([dict(ROW, online=False)], {"logins": [], "error": ""})
    assert rows["account_heartbeat"]["state"] == "WARNING"
    rows, _ = _summary([dict(ROW)], {"logins": [], "error": ""})
    assert rows["account_heartbeat"]["state"] == "PARTIAL"                      # heartbeat known; snapshot time only by the same-request rule
    rows, _ = _summary([dict(ROW, account_snapshot_at="2026-11-06T18:22:39+00:00")], {"logins": [], "error": ""})
    assert rows["account_heartbeat"]["state"] == "OK"                           # only a snapshot field of its own lifts it


def test_nothing_makes_reconciliation_gates_or_live_readiness_green():
    """Even the best input this terminal can receive: every account online with its own snapshot field, the broker's own
    position and order sets on the row, and v18's account identified and online."""
    best = [dict(ROW, login=V7, account_snapshot_at="2026-11-06T18:22:39+00:00", positions=[], orders=[]),
            dict(ROW, login=V18, account_snapshot_at="2026-11-06T18:22:39+00:00", positions=[], orders=[])]
    rows, lines = _summary(best, {"logins": [V18], "error": ""})
    assert lines == ["Account heartbeat — OK", "Broker position reconciliation — NOT VERIFIED", "V18 account connectivity — HEARTBEAT ONLINE",
                     "Execution safety gates — NOT READY", "Live trading readiness — NOT READY"]
    assert "that gate is NOT BUILT" in rows["position_reconciliation"]["detail"]
    assert "Execution safety gates — NOT READY" in rows["live_trading"]["detail"]
    assert not any(r["state"] in ("READY", "PASSED", "VERIFIED") for r in rows.values())


def test_system_route_computes_the_rows_from_what_signalmesh_sent(client, monkeypatch):
    accounts = [dict(ROW, login=V7), dict(ROW, login=V18, online=False, last_heartbeat="2026-11-28T09:00:00+00:00")]
    trade = {"id": 1, "symbol": "GOLD", "direction": "BUY", "lots": 0.1, "entry": 1.0, "status": "closed", "open_time": "2026-11-27T10:00:00",
             "ticket": "1", "account_login": V18, "signal_id": "SIG-V18-1"}
    monkeypatch.setattr(FixtureProvider, "accounts", lambda self, path: accounts)
    monkeypatch.setattr(FixtureProvider, "trades", lambda self, limit=200, status="": [t for t in [trade] if not status or t["status"] == status])
    monkeypatch.setattr(FixtureProvider, "signals", lambda self, limit=200, system="": [s for s in [
        {"signal_id": "SIG-V18-1", "system": "v18", "symbol": "GOLD", "status": "executed", "created_at": "2026-11-27T09:59:00"},
        {"signal_id": "SIG-EA-1", "system": "NQ-EA", "symbol": "US100", "status": "approved", "created_at": "2026-11-27T09:59:00"}] if not system or s["system"] == system])
    d = client.get("/api/terminal/system")
    assert V7 not in d.text and V18 not in d.text
    rows = {r["key"]: r for r in d.json()["readiness"]["rows"]}
    assert [rows[k]["state"] for k in ("account_heartbeat", "position_reconciliation", "v18_connectivity", "execution_gates", "live_trading")] == \
        ["PARTIAL", "NOT VERIFIED", "WARNING", "NOT READY", "NOT READY"]
    assert "••••5566 OFFLINE" in rows["v18_connectivity"]["detail"]
    # the v18 account comes back inside its window -> only that fact moves that row
    accounts[1] = dict(ROW, login=V18)
    from signalmesh_terminal import routes
    routes.cache().clear()
    rows = {r["key"]: r for r in client.get("/api/terminal/system").json()["readiness"]["rows"]}
    assert rows["v18_connectivity"]["state"] == "HEARTBEAT ONLINE"
    assert [rows[k]["state"] for k in ("position_reconciliation", "execution_gates", "live_trading")] == ["NOT VERIFIED", "NOT READY", "NOT READY"]


def test_signalmesh_invalidated_plan_is_shown_invalidated_not_unknown():
    """SignalMesh's planner can answer status INVALIDATED (a plan whose stop was touched): the terminal passes the word on."""
    from signalmesh_terminal.normalize import SUMMARY

    assert SUMMARY["INVALIDATED"] == "INVALIDATED" and SUMMARY["READY"] == "READY" and SUMMARY["NO TRADE"] == "INVALIDATED"
