"""radar-strip-v1 — the Asset Radar row in the toolbar (17 Dec 2026).

Shyam, 17 Dec 2026: "show on toolbar area because maybe i only see silver chart but dot asset move 10%". The PLATFORM
makes the engine (early-move-v1, platform 5.289, GET /api/v1/market/early-move); the terminal draws the row. The terminal
computes NOTHING here: every state, direction, sentence, percentage and time below is SignalMesh's, untouched.

  a. ONLY WHAT SIGNALMESH LISTS AS ATTENTION IS SHOWN. A QUIET asset is not on the row; an asset SignalMesh could not
     measure is counted as "not measured", never shown as quiet.
  b. A RADAR THAT IS NOT LIVE LISTS NOTHING. SignalMesh says LIVE / STALE / COLD …; anything but LIVE reads as that word
     with no asset beside it — an old radar is never drawn as today's.
  c. NO ANSWER IS NOT "NOTHING TO WATCH": a failed call or a 404 (a platform older than 5.289) reads NO ANSWER.
  d. A WORD THIS TERMINAL DOES NOT KNOW IS NOT GUESSED: that row is left out and counted.
  e. A CLOSED MARKET IS SAID TO BE CLOSED (platform 5.292): SignalMesh's own count of markets it did not read because they are closed
     for the weekend is shown as "N market closed", apart from "not measured". The terminal decides for no market whether it is open.

ONE call for all instruments, at most once in ASK_EVERY_S, a failure included. DISPLAY ONLY — attention, not a signal,
not a gate; nothing in the terminal reads it for a decision. Switched by SMT_RADAR; false = no row and SignalMesh is not asked."""
from __future__ import annotations

RULE = "radar-strip-v1"
ASK_EVERY_S = 60.0           # SignalMesh recomputes its radar about every 2 minutes; one read a minute for every browser together
STATES = ("EARLY WATCH", "PREPARING", "BREAKOUT WATCH", "MOVING")
NO_ANSWER = "NO_ANSWER"
FEED_KEPT = 8
AUTHORITY = ("DISPLAY ONLY — SignalMesh's attention list (early-move-v1; its thresholds are hand-set and not validated). "
             "Not a signal, not an order, not a gate; nothing in the terminal reads it for a decision.")
_EV_KEYS = ("key", "label", "on", "text")
_FEED_KEYS = ("ts", "symbol", "from", "to", "price", "n_on", "direction", "summary", "telegram", "capped")


def _base(state: str, why: str, asked_at: str | None) -> dict:
    return {"rule": RULE, "state": state, "why": why, "asked_at": asked_at, "ask_every_s": ASK_EVERY_S, "authority": AUTHORITY,
            "platform_rule": None, "radar_state": None, "platform_as_of": None, "platform_age_s": None,
            "rows": [], "feed": [], "measured": None, "not_measured": None, "closed": None, "left_out": 0}


def no_answer(asked_at: str, why: str) -> dict:
    return _base(NO_ANSWER, why, asked_at)


def off() -> dict:
    return _base("OFF", "SMT_RADAR is not on — the row is not drawn and SignalMesh is not asked", None)


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def view(payload: dict | None, asked_at: str) -> dict:
    """SignalMesh's radar, the attention rows in SignalMesh's own order. Values untouched."""
    if not isinstance(payload, dict) or not isinstance(payload.get("assets"), list) or not isinstance(payload.get("radar_state"), str):
        return no_answer(asked_at, "SignalMesh's answer carries no radar (no asset list or no radar_state)")
    out = _base("ANSWERED", "", asked_at)
    out.update(platform_rule=payload.get("rule"), radar_state=payload["radar_state"], platform_as_of=payload.get("as_of"),
               platform_age_s=_num(payload.get("snap_age_s")), measured=_num(payload.get("measured")),
               not_measured=len(payload["unknown"]) if isinstance(payload.get("unknown"), list) else None)
    # platform 5.292: a market closed for the weekend is not read, and SignalMesh counts it apart ("closed"). SignalMesh's own count; an older
    # platform sends none (None: nothing is said). Those rows are taken OUT of "not measured" here so the two numbers never overlap.
    closed = _num(payload.get("closed"))
    if closed is not None and out["not_measured"] is not None and 0 <= closed <= out["not_measured"]:
        out["closed"], out["not_measured"] = int(closed), out["not_measured"] - int(closed)
    if payload["radar_state"] != "LIVE":                                       # rule b
        out["why"] = f"SignalMesh's radar reads {payload['radar_state']} — nothing is listed"
        return out
    attention = payload.get("attention")
    attention = {str(s) for s in attention} if isinstance(attention, list) else set()
    for a in payload["assets"]:
        if not isinstance(a, dict) or a.get("symbol") not in attention:
            continue                                                           # rule a
        if a.get("state") not in STATES or not isinstance(a.get("symbol"), str):
            out["left_out"] += 1                                               # rule d
            continue
        d = a.get("direction")
        out["rows"].append({"symbol": a["symbol"].upper(), "state": a["state"], "direction": d if d in ("UP", "DOWN") else None,
                            "direction_note": str(a.get("direction_note") or ""), "n_on": _num(a.get("n_on")),
                            "summary": str(a.get("summary") or ""), "change_pct": _num(a.get("change_pct")), "price": _num(a.get("price")),
                            "group": a.get("group"), "bar_ts": a.get("bar_ts"), "since": a.get("since"),
                            "evidence": [{k: e.get(k) for k in _EV_KEYS} for e in (a.get("evidence") or []) if isinstance(e, dict)]})
    feed = payload.get("feed") if isinstance(payload.get("feed"), list) else []
    out["feed"] = [{k: f.get(k) for k in _FEED_KEYS} for f in feed[:FEED_KEPT] if isinstance(f, dict) and f.get("symbol")]
    return out
