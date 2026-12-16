"""ACCOUNT FRESHNESS (account-snapshot-v1): the reporter's heartbeat and the balance / equity snapshot are
two times with two labels. Where SignalMesh's own code makes them one request the heartbeat time is shown
as the snapshot time AND named as its source; anywhere else the snapshot time is NOT SENT BY SIGNALMESH —
never a guessed time. ONLINE is never more than "a heartbeat inside SignalMesh's window"."""
from signalmesh_terminal import accounts as acct
from signalmesh_terminal.providers.base import ProviderError

# exactly the keys SignalMesh's GET /api/v1/accounts sends for one account (no snapshot field, no positions)
PLATFORM_ROW = {"login": "52001234", "broker": "Fixture Markets Ltd", "server": "FixtureMarkets-Demo", "platform": "mt5", "currency": "USD",
                "status": "active", "online": True, "last_heartbeat": "2026-11-06T18:22:40+00:00", "balance": 10000.0, "equity": 10240.0,
                "free_margin": 9800.0, "floating_pnl": 240.0, "margin": None, "margin_level": None, "trade_mode": 0}


def test_platform_row_snapshot_time_is_the_heartbeat_and_says_so():
    v, _ = acct.from_row(PLATFORM_ROW, "/api/v1/accounts")
    assert v.last_heartbeat == "2026-11-06T18:22:40+00:00"
    assert v.snapshot_basis == "SAME_HEARTBEAT" and v.snapshot_at == v.last_heartbeat
    # the source is named: which request writes both, and whose clock it is
    assert "POST /api/v1/heartbeat/account" in v.snapshot_note and "not the broker's" in v.snapshot_note
    assert "last_heartbeat" in v.field_sources["snapshot_at"] and "same heartbeat" in v.field_sources["snapshot_at"]
    assert v.last_update is None                      # the row names no update time; none is invented into the old field


def test_online_is_labelled_as_a_heartbeat_window_not_a_broker_test():
    v, _ = acct.from_row(PLATFORM_ROW, "/api/v1/accounts")
    assert v.connection == "ONLINE"
    assert "heartbeat is inside SignalMesh's own window" in v.connection_basis and "not a broker connection test" in v.connection_basis
    off, _ = acct.from_row({**PLATFORM_ROW, "online": False}, "/api/v1/accounts")
    assert off.connection == "OFFLINE" and off.snapshot_at == off.last_heartbeat      # the last stored figures keep their own time


def test_no_heartbeat_time_means_no_snapshot_time():
    v, _ = acct.from_row({**PLATFORM_ROW, "last_heartbeat": None}, "/api/v1/accounts")
    assert v.last_heartbeat is None and v.snapshot_at is None and v.snapshot_basis == "NOT_SENT"
    assert v.snapshot_note.startswith(acct.NOT_SENT)


def test_same_heartbeat_rule_is_not_assumed_for_another_route():
    v, _ = acct.from_row(PLATFORM_ROW, "/some/other/accounts")
    assert v.last_heartbeat and v.snapshot_at is None and v.snapshot_basis == "NOT_SENT"
    assert "established only for /api/v1/accounts" in v.snapshot_note


def test_heartbeat_without_any_figure_is_not_a_snapshot():
    row = {k: v for k, v in PLATFORM_ROW.items() if k not in ("balance", "equity")}
    v, _ = acct.from_row(row, "/api/v1/accounts")
    assert v.snapshot_at is None and v.snapshot_basis == "NOT_SENT"


def test_a_snapshot_field_of_its_own_wins_and_is_named():
    v, _ = acct.from_row({**PLATFORM_ROW, "account_snapshot_at": "2026-11-06T18:20:00+00:00"}, "/api/v1/accounts")
    assert v.snapshot_basis == "FIELD" and v.snapshot_at == "2026-11-06T18:20:00+00:00" and v.snapshot_at != v.last_heartbeat
    assert v.field_sources["snapshot_at"].endswith("account_snapshot_at")


class _NoRoute:
    def accounts(self, path):
        raise ProviderError("404", state="ERROR", status=404)


def test_portfolio_total_sends_neither_time():
    d = acct.build(_NoRoute(), "/api/v1/accounts", {"balance": 1.0, "equity": 1.0, "accounts": 1, "online": 1}, [])
    a = d["accounts"][0]
    assert a.last_heartbeat is None and a.snapshot_at is None and a.snapshot_basis == "NOT_SENT"
    assert a.snapshot_note.startswith(acct.NOT_SENT) and "not a broker connection test" in a.connection_basis


def test_accounts_route_carries_both_times_and_the_rule(client):
    d = client.get("/api/terminal/accounts").json()
    assert "two times, never one word for both" in d["snapshot_rule"] and acct.NOT_SENT in d["snapshot_rule"]
    for a in d["accounts"] + d["disconnected"]:
        assert {"last_heartbeat", "snapshot_at", "snapshot_basis", "snapshot_note", "connection_basis"} <= set(a)
    one = client.get(f"/api/terminal/account?id={d['accounts'][1]['id']}").json()["account"]      # the row with no snapshot field
    assert one["snapshot_basis"] == "SAME_HEARTBEAT" and one["snapshot_at"] == one["last_heartbeat"]


def test_the_status_word_of_a_row_is_never_read_as_a_heartbeat():
    """SignalMesh's `status` is active | inactive | error: whether the owner keeps the account in use (platform notes,
    16 Dec 2026). It is not a heartbeat. Only the row's own heartbeat field says ONLINE or OFFLINE; INACTIVE is its own word."""
    from signalmesh_terminal import accounts as acc
    base = {"login": "52000001", "broker": "X", "server": "X-Demo", "mode": "demo"}
    for st in ("active", "error"):
        v, _ = acc.from_row({**base, "status": st}, "/api/v1/accounts")
        assert v.connection == "UNKNOWN" and "does not say" in v.connection_basis, st      # no heartbeat field: not guessed from status
    off, _ = acc.from_row({**base, "status": "active", "online": False}, "/api/v1/accounts")
    assert off.connection == "OFFLINE" and not any("INACTIVE" in n for n in off.notes)     # an account in use without a heartbeat IS offline
    err, _ = acc.from_row({**base, "status": "error", "online": False}, "/api/v1/accounts")
    assert err.connection == "OFFLINE" and any("ERROR" in n for n in err.notes)
    # a heartbeat word in `status` (another shape of row) is still read as one
    assert acc.from_row({**base, "status": "connected"}, "/api/v1/accounts")[0].connection == "ONLINE"
    assert acc.from_row({**base, "status": "offline"}, "/api/v1/accounts")[0].connection == "OFFLINE"


def test_an_inactive_account_is_out_of_use_never_offline_and_a_heartbeat_that_arrives_wins():
    from signalmesh_terminal import accounts as acc
    base = {"login": "52000001", "broker": "X", "server": "X-Demo", "mode": "demo", "last_heartbeat": "2026-09-15T21:42:00+00:00", "balance": 1000.0, "equity": 1000.0}
    for row in ({**base, "status": "inactive", "online": False}, {**base, "status": "inactive"}, {**base, "status": " Inactive ", "online": False}):
        v, _ = acc.from_row(row, "/api/v1/accounts")
        assert v.connection == "INACTIVE" and v.connection_basis == acc.INACTIVE_BASIS, row
        assert "not OFFLINE" in v.connection_basis and "NOT AVAILABLE from this route" in v.connection_basis
        assert any("those of its last heartbeat (2026-09-15T21:42:00+00:00), not of today" in n for n in v.notes)     # an old balance is dated
    on, _ = acc.from_row({**base, "status": "inactive", "online": True}, "/api/v1/accounts")
    assert on.connection == "ONLINE" and any("the heartbeat is shown" in n for n in on.notes)


def _views(*specs):
    from signalmesh_terminal import accounts as acc
    out, logins = [], {}
    for i, (login, status, online) in enumerate(specs):
        v, lg = acc.from_row({"login": login, "broker": "X", "server": "X-Demo", "mode": "demo", "status": status, "online": online,
                              "last_heartbeat": "2026-12-16T00:56:00+00:00" if online else "2026-09-15T21:42:00+00:00"}, "/api/v1/accounts", i)
        out.append(v)
        logins[v.id] = login
    return {"accounts": [v for v in out if v.connection == "ONLINE"], "disconnected": [v for v in out if v.connection != "ONLINE"], "_logins": logins, "_embedded": {}}


EXEC = {"state": "LOCKED", "gates_not_built": 3, "gates_total": 9, "can_place": False}


def _ready(accs, v18):
    from signalmesh_terminal import readiness
    return {r["key"]: r for r in readiness.summary(accs, "", v18, EXEC)["rows"]}


def test_readiness_leaves_an_inactive_account_out_of_the_heartbeat_gate_and_never_calls_it_offline():
    rows = _ready(_views(("52000002", "active", True), ("52000001", "inactive", False)), {"logins": [], "error": "", "basis": ""})
    hb = rows["account_heartbeat"]
    assert "heartbeat known for 1 of 1 account(s)" in hb["detail"] or "1 of 1 account(s) in use" in hb["detail"]
    assert "OFFLINE" not in hb["detail"] and "outside the window" not in hb["detail"]
    assert "INACTIVE (taken out of use by its owner) — not counted" in hb["detail"] and "NOT AVAILABLE from this route" in hb["detail"]
    assert hb["state"] != "WARNING"
    # an account IN USE without a heartbeat is still OFFLINE and still counted
    live = _ready(_views(("52000002", "active", True), ("52000001", "active", False)), {"logins": [], "error": "", "basis": ""})["account_heartbeat"]
    assert "heartbeat known for 1 of 2 account(s)" in live["detail"] and "OFFLINE" in live["detail"] and live["state"] == "PARTIAL"
    # nothing in use at all: NOT AVAILABLE, never OK
    none = _ready(_views(("52000001", "inactive", False)), {"logins": [], "error": "", "basis": ""})["account_heartbeat"]
    assert none["state"] == "NOT AVAILABLE" and "no account in use" in none["detail"] and "INACTIVE" in none["detail"]


def test_readiness_says_not_available_for_a_v18_account_that_is_inactive_here_not_ok_and_not_offline():
    accs = _views(("52000002", "active", True), ("52000001", "inactive", False))
    linked = _ready(accs, {"logins": ["52000001"], "error": "", "basis": ""})["v18_connectivity"]
    assert linked["state"] == "NOT AVAILABLE" and "is INACTIVE here" in linked["detail"] and "not OK and not OFFLINE" in linked["detail"]
    assert "last heartbeat 2026-09-15T21:42:00+00:00" in linked["detail"]
    unnamed = _ready(accs, {"logins": [], "error": "", "basis": ""})["v18_connectivity"]
    assert unnamed["state"] == "NOT AVAILABLE" and "NOT AVAILABLE from this route" in unnamed["detail"]
    # the v18 account in use and online is still HEARTBEAT ONLINE; in use and silent is still a WARNING
    assert _ready(accs, {"logins": ["52000002"], "error": "", "basis": ""})["v18_connectivity"]["state"] == "HEARTBEAT ONLINE"
    silent = _ready(_views(("52000002", "active", True), ("52000001", "active", False)), {"logins": ["52000001"], "error": "", "basis": ""})["v18_connectivity"]
    assert silent["state"] == "WARNING" and "OFFLINE" in silent["detail"]
