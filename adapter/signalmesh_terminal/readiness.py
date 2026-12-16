"""READINESS — what is ready, and FOR WHAT (readiness-v1).

The word READY appears in this system for three different things, and a reader must never take one
for another:

  * MACRO ENGINE ready   SignalMesh's macro snapshot has been computed (`/api/v1/macro/engine`
                         `snap_ready`). Analysis data only. It says nothing about trading.
  * PLAN state READY     SignalMesh's planner has a plan for one symbol (`engine_status`). A
                         recommendation to read. It says nothing about this terminal placing anything.
  * EXECUTION ready      this terminal could place an order. It cannot: every gate in
                         `brokers/base.GATES` is NOT BUILT and every `place()` refuses.

Nothing in this file can produce an execution READY. The best word it has is NOT VERIFIED, because
"built and independently tested" is a verdict a test outside this process gives — never one a
running program gives about itself. Every row is computed from state read just now and names the
fact behind it; a row improves only when that fact does.
"""
from __future__ import annotations

RULE = ("readiness-v1: READY is always said OF something. Macro engine READY = SignalMesh's macro snapshot is computed (analysis data "
        "only — not an execution state). A plan's READY = SignalMesh's planner has a plan to read (a recommendation — not execution "
        "readiness). Execution readiness is its own line and is NOT READY while any execution gate is NOT BUILT; this terminal has no "
        "word better than NOT VERIFIED for it, because independent testing is not something it can assert about itself.")
NOT_EXECUTION = "analysis data only — not an execution state"
NOT_BUILT = "NOT BUILT"


def execution_state(enabled: bool, can_place: bool, gates: list[dict]) -> dict:
    """The ONE execution-readiness statement every screen prints. Counted from the gate list handed in."""
    total = len(gates)
    not_built = [str(g.get("gate")) for g in gates if g.get("state") == NOT_BUILT]
    if not total:
        state, why = "NOT READY", "no execution gate is listed"
    elif not_built:
        state, why = "NOT READY", f"gates {NOT_BUILT} ({len(not_built)} of {total})"
    elif not can_place or not enabled:
        state, why = "NOT READY", "the adapter cannot place an order (can_place false)"
    else:
        state, why = "NOT VERIFIED", "no gate reads NOT BUILT, but nothing here can show a gate was independently tested"
    return {"state": state, "line": f"Execution: {state} — {why}", "gates_total": total, "gates_not_built": len(not_built),
            "not_built": not_built, "enabled": bool(enabled), "can_place": bool(can_place),
            "rule": "execution readiness is counted from the gate list (brokers/base.GATES) and the adapter's can_place — never from the "
                    "macro engine, never from a plan's READY"}


def macro_state(engine: dict | None) -> dict:
    """SignalMesh's macro-engine snapshot words, with WHAT they are ready for attached. Nothing is recomputed:
    `snap_ready` and `snap_state` are SignalMesh's (/api/v1/macro/engine)."""
    src = "SignalMesh /api/v1/macro/engine · snap_ready, snap_state"
    e = engine or {}
    if e.get("error"):
        return {"state": "NOT AVAILABLE", "snapshot": None, "source": src,
                "line": f"Macro engine: NOT AVAILABLE — {e['error']} ({NOT_EXECUTION})"}
    snap = e.get("snap_state")
    tail = f" · snapshot {snap}" if snap else ""
    if e.get("snap_ready") is True:
        state, line = "READY", f"Macro engine: READY ({NOT_EXECUTION}){tail}"
    elif e.get("snap_ready") is False:
        state, line = "NOT READY", f"Macro engine: NOT READY — no computed snapshot yet ({NOT_EXECUTION}){tail}"
    else:
        state, line = "UNKNOWN", f"Macro engine: UNKNOWN — SignalMesh sent no snap_ready ({NOT_EXECUTION}){tail}"
    return {"state": state, "snapshot": snap, "source": src, "line": line}


def _row(key: str, label: str, state: str, detail: str, fact: str) -> dict:
    return {"key": key, "label": label, "state": state, "line": f"{label} — {state}", "detail": detail, "fact": fact}


def _name(v) -> str:
    return v.login_masked or ("all accounts" if v.combined else "account")


def summary(accounts: dict | None, accounts_error: str, v18: dict, execution: dict) -> dict:
    """The five readiness rows of the System Health tab. `accounts` is accounts.build()'s answer (with its
    server-side `_logins` / `_embedded`), `v18` is {logins, error, basis} from the journal join, `execution`
    is execution_state()."""
    listed = (accounts or {}).get("accounts", []) + (accounts or {}).get("disconnected", []) if accounts else []
    # an INACTIVE account (taken out of use by its owner — SignalMesh's own status) is not an expected heartbeat: it is left
    # out of every count below and named on its own, never as OFFLINE and never as OK (platform note, 16 Dec 2026)
    unused = [v for v in listed if v.connection == "INACTIVE"]
    views = [v for v in listed if v.connection != "INACTIVE"]
    online = [v for v in views if v.connection == "ONLINE"]
    away = [v for v in views if v.connection != "ONLINE"]
    out_of_use = ("; " + ", ".join(_name(v) for v in unused) + " INACTIVE (taken out of use by its owner) — not counted; if it reports under another "
                  "SignalMesh user its heartbeat is NOT AVAILABLE from this route") if unused else ""
    route = "SignalMesh /api/v1/accounts"

    # 1 — account heartbeat (and whether the broker snapshot time is confirmed by a field of its own)
    fact1 = f"{route} · online, last_heartbeat, and whether the row names a balance/equity snapshot time of its own"
    if accounts_error or not views:
        r1 = _row("account_heartbeat", "Account heartbeat", "NOT AVAILABLE",
                  accounts_error or ("SignalMesh lists no account in use" + out_of_use if unused else "SignalMesh lists no account"), fact1)
    elif not online:
        r1 = _row("account_heartbeat", "Account heartbeat", "WARNING",
                  f"0 of {len(views)} account(s) has a reporter heartbeat inside SignalMesh's window: " + ", ".join(f"{_name(v)} {v.connection}" for v in away) + out_of_use, fact1)
    else:
        by_field = [v for v in views if v.snapshot_basis == "FIELD"]
        same = [v for v in views if v.snapshot_basis == "SAME_HEARTBEAT"]
        none = [v for v in views if v.snapshot_basis == "NOT_SENT"]
        if not away and len(by_field) == len(views):
            r1 = _row("account_heartbeat", "Account heartbeat", "OK",
                      f"{len(online)} of {len(views)} account(s) in use inside the heartbeat window; each row names its own balance/equity snapshot time" + out_of_use, fact1)
        else:
            parts = [f"heartbeat known for {len(online)} of {len(views)} account(s)"]
            if away:
                parts.append("outside the window: " + ", ".join(f"{_name(v)} {v.connection}" for v in away))
            if same:
                parts.append(f"broker snapshot time not confirmed by a field of its own for {len(same)} — it is the heartbeat time by SignalMesh's same-request rule")
            if none:
                parts.append(f"broker snapshot time NOT SENT for {len(none)}")
            r1 = _row("account_heartbeat", "Account heartbeat", "PARTIAL", "; ".join(parts) + out_of_use, fact1)

    # 2 — broker position reconciliation: needs the broker's own set AND a reconciliation that exists
    emb = (accounts or {}).get("_embedded", {}) if accounts else {}
    sent = [v for v in views if isinstance((emb.get(v.id) or {}).get("positions"), list) and isinstance((emb.get(v.id) or {}).get("orders"), list)]
    fact2 = f"{route} · a positions / orders list on the account row (the broker's own set), and the gate `position reconciliation against the broker`"
    if views and len(sent) == len(views):
        r2 = _row("position_reconciliation", "Broker position reconciliation", "NOT VERIFIED",
                  "the broker's own position / order set is reported for every account, but the terminal has no reconciliation: that gate is NOT BUILT", fact2)
    else:
        r2 = _row("position_reconciliation", "Broker position reconciliation", "NOT VERIFIED",
                  f"SignalMesh sends no broker-confirmed positions for {len(views) - len(sent)} of {len(views)} account(s): the only positions on screen are "
                  "SignalMesh journal rows, and nothing compares them with the broker", fact2)

    # 3 — the v18 account: the account SignalMesh's own journal ties to v18 signals
    fact3 = ("the account whose /api/v1/trades rows are linked to a v18 signal (signal_id -> /api/v1/signals?system=v18 · system; account_login), "
             f"then that account's {route} · online, last_heartbeat. SignalMesh's account rows name no role")
    logins = v18.get("logins")
    by_login = {login: next((v for v in listed if v.id == vid), None) for vid, login in ((accounts or {}).get("_logins", {}) if accounts else {}).items() if login}
    if v18.get("error"):
        r3 = _row("v18_connectivity", "V18 account connectivity", "UNKNOWN", f"the v18 account could not be identified: {v18['error']}", fact3)
    elif not logins:
        why = "SignalMesh names no v18 account: its account rows carry no role, and no journal row among the newest is linked to a v18 signal"
        if away:
            r3 = _row("v18_connectivity", "V18 account connectivity", "WARNING",
                      why + "; " + ", ".join(f"{_name(v)} {v.connection}" for v in away) + " — an account without a heartbeat in the window may be v18's", fact3)
        elif unused:
            r3 = _row("v18_connectivity", "V18 account connectivity", "NOT AVAILABLE",
                      why + "; " + ", ".join(_name(v) for v in unused) + " is INACTIVE here (taken out of use by its owner): if v18's account reports under another "
                      "SignalMesh user, its heartbeat is NOT AVAILABLE from this route — not OK and not OFFLINE", fact3)
        else:
            r3 = _row("v18_connectivity", "V18 account connectivity", "UNKNOWN", why, fact3)
    else:
        mine = [by_login.get(x) for x in logins]
        missing = sum(1 for v in mine if v is None)
        bad = [v for v in mine if v is not None and v.connection not in ("ONLINE", "INACTIVE")]
        idle = [v for v in mine if v is not None and v.connection == "INACTIVE"]
        if idle and not (missing or bad):
            r3 = _row("v18_connectivity", "V18 account connectivity", "NOT AVAILABLE",
                      ", ".join(f"{_name(v)} is INACTIVE here (taken out of use by its owner; last heartbeat {v.last_heartbeat or 'NOT SENT BY SIGNALMESH'})" for v in idle)
                      + ": if this account reports under another SignalMesh user, its heartbeat is NOT AVAILABLE from this route — not OK and not OFFLINE", fact3)
        elif missing or bad:
            det = [f"{_name(v)} {v.connection}, last heartbeat {v.last_heartbeat or 'NOT SENT BY SIGNALMESH'}" for v in bad]
            if missing:
                det.append(f"{missing} v18-linked account(s) not among the accounts SignalMesh lists")
            r3 = _row("v18_connectivity", "V18 account connectivity", "WARNING", "; ".join(det), fact3)
        else:
            r3 = _row("v18_connectivity", "V18 account connectivity", "HEARTBEAT ONLINE",
                      ", ".join(f"{_name(v)} reporter heartbeat inside SignalMesh's window, last {v.last_heartbeat or 'NOT SENT BY SIGNALMESH'}" for v in mine if v is not None)
                      + " — a heartbeat, not a test of the v18 executor", fact3)

    # 4 — execution safety gates
    r4 = _row("execution_gates", "Execution safety gates", execution["state"],
              f"{execution['gates_not_built']} of {execution['gates_total']} gates NOT BUILT; can_place {str(execution['can_place']).lower()}",
              "brokers/base.GATES (each gate's state) and the adapter's can_place")

    # 5 — live trading readiness: never better than its worst input, and never READY from here
    best = {"account_heartbeat": ("OK",), "position_reconciliation": (), "v18_connectivity": ("HEARTBEAT ONLINE",), "execution_gates": ()}
    blocking = [r["line"] for r in (r1, r2, r3, r4) if r["state"] not in best[r["key"]]]
    r5 = _row("live_trading", "Live trading readiness", "NOT READY" if blocking else "NOT VERIFIED",
              ("blocked by: " + " · ".join(blocking)) if blocking else "no row above blocks, but live readiness is an independent test's verdict, not this terminal's",
              "the four rows above — it can only improve when every one of them does")
    return {"rule": RULE, "rows": [r1, r2, r3, r4, r5]}
