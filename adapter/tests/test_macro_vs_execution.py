"""MACRO READINESS (readiness-v1). The macro engine being READY is analysis data and says so in the same
sentence; execution readiness is its own statement, counted from the execution gates, and is NOT READY
while they are NOT BUILT — whatever the macro engine or a plan says."""
import itertools

from signalmesh_terminal import readiness as ready
from signalmesh_terminal.providers.base import ProviderError
from signalmesh_terminal.providers.fixture import FixtureProvider

NOT_EXEC = "(analysis data only — not an execution state)"


def test_macro_ready_always_says_what_it_is_ready_for():
    assert ready.macro_state({"snap_ready": True, "snap_state": "FRESH"})["line"] == f"Macro engine: READY {NOT_EXEC} · snapshot FRESH"
    for engine in ({"snap_ready": True, "snap_state": "STALE"}, {"snap_ready": False, "snap_state": "COMPUTING"}, {"snap_state": "FRESH"}, {}, None,
                   {"error": "SignalMesh unreachable"}):
        line = ready.macro_state(engine)["line"]
        assert line.startswith("Macro engine: ") and "not an execution state" in line, line
    assert ready.macro_state({"snap_ready": False, "snap_state": "COMPUTING"})["state"] == "NOT READY"
    assert ready.macro_state({})["state"] == "UNKNOWN" and ready.macro_state({"error": "x"})["state"] == "NOT AVAILABLE"


def test_execution_is_not_ready_while_any_gate_is_not_built():
    gates = [{"gate": "a", "state": "NOT BUILT"}, {"gate": "b", "state": "NOT BUILT"}]
    e = ready.execution_state(False, False, gates)
    assert e["state"] == "NOT READY" and e["line"] == "Execution: NOT READY — gates NOT BUILT (2 of 2)"
    assert ready.execution_state(True, True, gates)["state"] == "NOT READY"          # a setting cannot outvote the gates
    assert ready.execution_state(True, True, gates[:1] + [{"gate": "b", "state": "BUILT"}])["state"] == "NOT READY"
    assert ready.execution_state(True, True, [])["state"] == "NOT READY"             # no list is not a pass


def test_no_input_can_make_execution_read_ready():
    words = ("NOT BUILT", "BUILT", "PASSED", "OK", "READY", "TESTED")
    for enabled, can_place, n in itertools.product((False, True), (False, True), (1, 3)):
        for states in itertools.product(words, repeat=n):
            e = ready.execution_state(enabled, can_place, [{"gate": f"g{i}", "state": s} for i, s in enumerate(states)])
            assert e["state"] in ("NOT READY", "NOT VERIFIED") and "Execution: READY" not in e["line"]
            if "NOT BUILT" in states or not can_place:
                assert e["state"] == "NOT READY"


def test_system_puts_execution_beside_the_macro_engine(client, monkeypatch):
    monkeypatch.setattr(FixtureProvider, "macro_engine", lambda self: {"snap_state": "FRESH", "snap_ready": True, "components": {"usd": 1}})
    d = client.get("/api/terminal/system").json()
    assert d["macro_reading"]["line"] == f"Macro engine: READY {NOT_EXEC} · snapshot FRESH"
    # the macro engine is READY and execution is still NOT READY, in the same payload
    assert d["execution"]["readiness"]["state"] == "NOT READY"
    assert d["execution"]["readiness"]["line"].startswith("Execution: NOT READY — gates NOT BUILT")
    assert d["execution"]["can_place"] is False and all(g["state"] == "NOT BUILT" for g in d["execution"]["gates"])
    assert "Macro engine READY" in d["readiness_rule"] and "not an execution state" in d["readiness_rule"]
    # SignalMesh's own macro fields are still handed over untouched
    assert d["macro_engine"]["snap_ready"] is True and d["macro_engine"]["snap_state"] == "FRESH"


def test_macro_engine_unreachable_is_said_and_execution_line_stays(client, monkeypatch):
    def boom(self):
        raise ProviderError("SignalMesh unreachable", state="DOWN")
    monkeypatch.setattr(FixtureProvider, "macro_engine", boom)
    d = client.get("/api/terminal/system").json()
    assert d["macro_reading"]["state"] == "NOT AVAILABLE" and "not an execution state" in d["macro_reading"]["line"]
    assert d["execution"]["readiness"]["state"] == "NOT READY"


def test_health_and_modes_carry_the_same_execution_statement(client):
    h = client.get("/api/terminal/health").json()["execution"]
    m = client.get("/api/terminal/execution/modes").json()
    s = client.get("/api/terminal/system").json()["execution"]
    assert h["readiness"] == m["readiness"] == s["readiness"]
    assert h["readiness"]["gates_not_built"] == h["readiness"]["gates_total"] == len(m["gates"])
