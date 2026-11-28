"""The adapter must be unable to write to SignalMesh. Asserted by inspection
of the production provider's source: the only HTTP verb is GET."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "signalmesh_terminal"


def test_signalmesh_provider_only_gets():
    for name in ("providers/signalmesh.py", "auth.py"):
        src = (SRC / name).read_text()
        for verb in ("post", "put", "patch", "delete"):
            assert not re.search(rf"\.{verb}\(", src), f"{name} uses .{verb}( — forbidden"
        assert ".get(" in src


def test_no_signalmesh_imports_or_db():
    for p in SRC.rglob("*.py"):
        text = p.read_text()
        assert "from app." not in text and "import app." not in text, f"{p} imports SignalMesh code"
        assert "sqlalchemy" not in text.lower(), f"{p} touches a database"
        for driver in ("psycopg", "asyncpg", "pymysql", "postgresql://", "postgres://", "mysql://"):
            assert driver not in text.lower(), f"{p} can reach a database server ({driver})"
        assert "/webhooks/" not in text, f"{p} references a webhook (write surface)"


def test_the_only_stores_are_the_terminals_own_files():
    """The terminal writes exactly two things, both local SQLite FILES of its own: the forecast
    journal (journal.py) and the v18 fire record (v18/service.py, added at Shyam's request for the v18 port).
    No other module opens a database, and both paths come from the terminal's own SMT_* settings —
    never from anything of SignalMesh's. Both are append-only (UPDATE/DELETE triggers)."""
    allowed = {SRC / "journal.py", SRC / "v18" / "service.py"}
    for p in SRC.rglob("*.py"):
        if p not in allowed:
            assert "sqlite3" not in p.read_text(), f"{p} opens a database; only journal.py and v18/service.py may"
    for p in allowed:
        t = p.read_text()
        assert "sqlite3.connect(str(" in t
        assert "BEFORE UPDATE" in t and "BEFORE DELETE" in t, f"{p} must refuse UPDATE and DELETE"
    routes = (SRC / "routes.py").read_text()
    assert "fj.Journal(get_settings().journal_path)" in routes and routes.count("fj.Journal(") == 1
    assert routes.count("v18_svc.Store(") == 1 and "s.v18_path or" in routes
    assert '@router.post("/journal' not in routes and '@router.post("/v18' not in routes
    assert '@router.put(' not in routes and '@router.delete(' not in routes


def test_broker_place_always_refuses():
    from signalmesh_terminal.brokers.base import ExecutionRefused, PlanForTicket
    from signalmesh_terminal.brokers.ctrader import CTraderBroker
    from signalmesh_terminal.brokers.manual import ManualBroker
    from signalmesh_terminal.brokers.mt5 import MT5Broker
    plan = PlanForTicket("GOLD", "BUY", "BUY LIMIT", 1.0, 0.5, 2.0, None, 2.0, "SIG", "READY")
    for b in (ManualBroker(), MT5Broker(), CTraderBroker()):
        try:
            b.place(plan, approval="yes")
        except ExecutionRefused:
            continue
        raise AssertionError(f"{b.mode}.place did not refuse")
