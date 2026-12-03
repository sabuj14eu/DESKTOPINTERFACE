"""RESHAPE, never recompute.

Each function takes SignalMesh's own JSON (the /api/v1 mirror) and returns
a contract model. Rules of this file:

  * a value the engine did not send stays None / UNKNOWN — never defaulted;
  * freshness states pass through verbatim — never upgraded;
  * the only "logic" is display selection, and each such rule is named in
    the output (`rule`) and mirrors the platform's own page code:
      - levels: chart._levels — newest signal with status in
        (pending, approved, executed); EXPIRED after SIGNAL_TTL_H (12h);
      - summary word: READY -> READY, WAIT -> WAIT, NO TRADE -> INVALIDATED;
      - lane confirmation wording: chart._WAIT_CONF, copied verbatim.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .contract import (VerdictBoard, VerdictBoardRow, BarRef, BrainPlan, Candle, LaneCard, CandleSeries, DecisionView, DeskRead, ExpiredPlan, Freshness, LaneState, Level,
                       MarketWatchRow, PriceContract, Provenance, SideState, SignalRef, TradeRow)

# app/services/precision.py — the platform's one decimals table (copied; display only).
SYMBOL_DECIMALS = {
    "GOLD": 2, "SILVER": 3,
    "EURUSD": 5, "GBPUSD": 5, "AUDUSD": 5, "NZDUSD": 5, "USDCAD": 5, "USDCHF": 5, "EURGBP": 5,
    "USDJPY": 3, "EURJPY": 3, "GBPJPY": 3,
    "US100": 1, "US30": 1, "US500": 1, "GER40": 1,
    "BTC": 1, "ETH": 2, "SOL": 3, "ADA": 5, "LINK": 3, "XRP": 5, "LTC": 2, "DOGE": 6, "DOT": 3, "BNB": 2,
    "OIL": 2, "DXY": 2,
    "AAPL": 2, "ANT": 2,      # platform 5.211: the broker's own tick, set before the first bar (NVDA has no entry there either)
}

# app/routers/chart.py _WAIT_CONF — the platform's fixed vocabulary, verbatim.
WAIT_CONF = {
    "STRUCTURE_MIXED": ("STRUCTURE_CONFIRMATION", "NOT CONFIRMED",
                        "wait for structure confirmation — 15m must print HH/HL (for a BUY) or LH/LL (for a SELL); mixed structure builds nothing."),
    "STRUCTURE_UNKNOWN": ("STRUCTURE_CONFIRMATION", "NOT CONFIRMED",
                          "wait for structure to be MEASURED — not enough confirmed 15m swing points yet; this is UNKNOWN, not mixed: nothing was measured."),
    "NEWS_HIGH": ("NEWS_WINDOW", "NOT CONFIRMED", "wait for the high-impact news window to pass."),
    "DATA_STALE": ("DATA_FRESHNESS", "NOT CONFIRMED", "wait for fresh closed candles — stale data builds nothing."),
    "NO_LEVELS": ("DATA_FRESHNESS", "NOT CONFIRMED", "no stored structural levels yet — nothing to anchor an entry to."),
}

# "INVALIDATED" is SignalMesh's own word since its planner checks a READY plan against its stop (a plan whose stop
# was touched by a closed bar): passed through as it is, never shown as UNKNOWN.
# platform plan_state_* (append-only keys of the decision block). The word the UI prints beside a verdict: the engine's NO TRADE is
# "no plan" for almost every cause — only a touched stop is INVALIDATED. Without the platform's code the old word stays (never guessed).
_PLAN_STATE_KEYS = ("plan_state_code", "plan_state_reason", "plan_state_since", "plan_state_since_basis", "next_plan_at", "next_plan_note")


def plan_state_of(dec: dict, status: str, shown: str) -> dict:
    code = dec.get("plan_state_code") if isinstance(dec.get("plan_state_code"), str) else None
    reason = str(dec.get("plan_state_reason") or "") or str(dec.get("reason") or "")
    label = shown
    if code and status == "NO TRADE" and shown == "INVALIDATED":
        label = "REJECTED" if code == "BRAIN_REJECTED" else "NO PLAN"
    return {"summary_label": label, "plan_code": code, "plan_reason": reason, "plan_since": dec.get("plan_state_since"),
            "plan_since_basis": dec.get("plan_state_since_basis"), "next_plan_at": dec.get("next_plan_at"),
            "next_plan_note": str(dec.get("next_plan_note") or "")}


SUMMARY = {"READY": "READY", "WAIT": "WAIT", "NO TRADE": "INVALIDATED", "INVALIDATED": "INVALIDATED"}
LEVELS_RULE = ("current levels only: the READY plan's levels, else the newest signal with status in (pending, approved, executed) "
               "that is INSIDE the engine's 12h lifecycle (planner.SIGNAL_FRESH_H). An expired signal is history (expired_plan), never a level")
SIDE_RULE = ("per side, from the engine plan only: READY = plan READY and its order type is this side; "
             "INVALID = plan NO TRADE (both sides), or plan WAIT because this side's own plan expired or conflicts with bias; "
             "WAIT = otherwise. The reason is the engine's reason verbatim")
TF_MIN = {"1m": 1, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "4h": 240, "1d": 1440}


def source_kind(src: str | None) -> tuple[str, str]:
    """Classify a per-candle source string. The per-candle `source` is the
    authority on provenance; SignalMesh's static price_source line is a label."""
    s = (src or "").strip().lower()
    if not s:
        return "unstated", "candle carries no source — provenance unknown"
    if s.startswith("mt5"):
        return "mt5_reporter", ""
    if "fixture" in s or "synthetic" in s or "demo" in s or "seed" in s:
        return "fixture", f"candle source is '{src}' — FIXTURE/SYNTHETIC, not broker data"
    if "bridge" in s:
        return "bridge", f"candle source is '{src}' — the display-only live bridge, not the stored reporter feed"
    return "other", f"candle source is '{src}' — not an MT5 reporter feed"


def bar_ref(symbol: str, tf: str, candles_payload: dict | None, now: datetime | None = None) -> BarRef | None:
    """The newest closed bar of one series, named completely."""
    if not candles_payload or not candles_payload.get("candles"):
        return None
    now = now or _now()
    last = candles_payload["candles"][-1]
    o = _aware(last.get("ts"))
    if o is None:
        return None
    c = o + timedelta(minutes=TF_MIN.get(tf, 15))
    kind, warn = source_kind(last.get("source"))
    since_open = round((now - o).total_seconds() / 60, 1)
    return BarRef(price=last.get("close"), tf=tf, bar_open_ts=o.isoformat(), bar_close_ts=c.isoformat(),
                  since_open_min=since_open, since_close_min=round(since_open - TF_MIN.get(tf, 15), 1),
                  freshness=_fresh(candles_payload.get("freshness"), market_status_of(candles_payload)), source=str(last.get("source") or ""),
                  source_kind=kind, source_warning=warn)


def decimals_for(symbol: str, value=None) -> int:
    d = SYMBOL_DECIMALS.get((symbol or "").upper())
    if d is not None:
        return d
    try:
        a = abs(float(value))
    except (TypeError, ValueError):
        return 2
    return 5 if a < 20 else 3 if a < 1000 else 2


def _aware(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _now() -> datetime:
    return datetime.now(timezone.utc)


MARKET_STATUS_RULE = ("market-status-v1: `market_status` is SignalMesh's own market clock (platform 5.214), copied verbatim. When it says "
                      "open=false the terminal never prints LIVE for that instrument's bars: the engine's freshness word LIVE is shown as "
                      "CLOSED with the platform's reason. Never the other way: an open market makes nothing live, the bar's own age decides. "
                      "It is the approximate global week, not the broker's session table: it knows no daily break and no holiday")
_MARKET_STATUS_KEYS = ("open", "kind", "why", "next_open_utc", "reopens_in_min", "reopens_in")


def market_status_of(payload: dict | None) -> dict | None:
    """The platform's market clock on a /api/v1/market/* answer, values untouched; None when it sent none (before 5.214)."""
    ms = (payload or {}).get("market_status") if isinstance(payload, dict) else None
    return {k: ms[k] for k in _MARKET_STATUS_KEYS if k in ms} if isinstance(ms, dict) else None


def retired_of(payload: dict | None) -> dict | None:
    """SignalMesh's own retirement record on a /api/v1/market/* answer (platform 5.232): {since, reason}, values untouched.
    None when the key is null (not retired) or absent (an older platform) — the terminal never infers a retirement."""
    r = (payload or {}).get("retired") if isinstance(payload, dict) else None
    return {"since": str(r.get("since") or ""), "reason": str(r.get("reason") or "")} if isinstance(r, dict) and (r.get("since") or r.get("reason")) else None


def market_closed(market_status: dict | None) -> bool:
    """True only when the platform SAID closed. A missing clock, or one without the word, closes nothing."""
    return isinstance(market_status, dict) and market_status.get("open") is False


def shown_state(payload: dict | None) -> str:
    """The freshness word the terminal prints for one /api/v1/market/* answer: the engine's own, except that LIVE on a
    market the platform says is closed reads CLOSED. A downgrade only — nothing is ever made live here."""
    return _fresh((payload or {}).get("freshness"), market_status_of(payload)).state


def _fresh(d: dict | None, market_status: dict | None = None) -> Freshness:
    d = d or {}
    state = str(d.get("state") or "UNKNOWN").upper()
    if state not in ("LIVE", "STALE", "UNKNOWN", "INVALID"):
        state = "UNKNOWN"
    detail = str(d.get("detail") or d.get("note") or "")
    if state == "LIVE" and market_closed(market_status):
        state = "CLOSED"
        detail = (f"MARKET CLOSED — {market_status.get('why') or 'SignalMesh says this market is closed'}"
                  + (f" · reopens in {market_status['reopens_in']}" if market_status.get("reopens_in") else "")
                  + " · the engine's own freshness word for this bar was LIVE: it is the newest bar there can be, not a live price"
                  + (f" · {detail}" if detail else ""))
    return Freshness(state=state, age_min=d.get("age_min"), limit_min=d.get("limit_min"), detail=detail)


def _prov(provider_name: str, payload: dict, source: str | None = None) -> Provenance:
    return Provenance(provider=provider_name, source=source or str(payload.get("price_source") or "unstated"),
                      engine_as_of=payload.get("as_of"), adapter_as_of=_now().isoformat())


# ---------------------------------------------------------------- candles
def candle_series(provider_name: str, symbol: str, tf: str, payload: dict) -> CandleSeries:
    rows = []
    for c in payload.get("candles") or []:
        ts = _aware(c.get("ts"))
        if ts is None:
            continue
        rows.append(Candle(time=int(ts.timestamp()), open=float(c["open"]), high=float(c["high"]),
                           low=float(c["low"]), close=float(c["close"]),
                           volume=c.get("tick_volume"), spread=c.get("spread"), source=str(c.get("source") or "")))
    rows.sort(key=lambda r: r.time)
    fr = payload.get("freshness") or {}
    last = bar_ref(symbol, tf, payload)
    kind, warn = (last.source_kind, last.source_warning) if last else ("unstated", "")
    return CandleSeries(symbol=symbol, tf=tf, count=len(rows), closed_only=True, candles=rows,
                        freshness=_fresh(fr, market_status_of(payload)), market_status=market_status_of(payload), freshness_basis=str(fr.get("basis") or ""), newest_bar=str(fr.get("newest_bar") or ""),
                        last_bar=last, provenance=_prov(provider_name, payload, source=(last.source if last else None) or payload.get("price_source")),
                        platform_label=str(payload.get("price_source") or ""), source_kind=kind, source_warning=warn,
                        decimals=decimals_for(symbol, rows[-1].close if rows else None))


# ---------------------------------------------------------------- signals
# Pine alert fields the chart shows verbatim (BrotherSniper v18 alert payload; see pine/ in Sniper-System).
PINE_KEYS = ("trend", "choch", "inducement", "sweep", "trap_bias", "loc_zone", "killzone", "level_src", "htf_align",
             "htf_full", "ny_regime", "session", "method", "mode", "score", "adj_score", "macro_score", "rsi", "adx",
             "atr_expand", "news_window", "trend_day", "dxy_dir", "oil_spike", "mkt_entry", "pending_entry",
             "entry_dist_atr", "dist_ideal", "sensor_system", "route", "engine", "gate", "stance", "kind", "plan_kind")


def pine_words(raw) -> dict:
    """Only keys the sensor actually sent, values verbatim (scalars kept, others stringified)."""
    out = {}
    if not isinstance(raw, dict):
        return out
    for k in PINE_KEYS:
        v = raw.get(k)
        if v not in (None, ""):
            out[k] = v if isinstance(v, (int, float, bool)) else str(v)
    return out


SIGNAL_SENDER_RULE = ("signal-sender-v1: a signal's sender is its own `system` field as SignalMesh stores it, and nothing else — "
                      "v18 = Pine v18, judged by the council (the brain; an id beginning SC- is the session caller's call, mirrored under v18) · "
                      "NQ-EA = the NRTR EAs · mt5 = the MT5 EA sensor · any other word is printed as sent · empty = not stated. "
                      "Only a v18 row is the brain's; an EA posts its own plans, the council does not judge them, and no council word is printed beside them")
_SENDERS = {"NQ-EA": ("NRTR EA", "the NRTR EAs post their own plans; the council does not judge them"),
            "mt5": ("MT5 EA sensor", "the MT5 EA sensor posts its own events; the council does not judge them")}


def signal_sender(system, signal_id="") -> dict:
    """Who sent a signal row (signal-sender-v1). Exact match on `system`, as the platform's own rule does."""
    word = str(system or "").strip()
    if word == "v18":
        if str(signal_id or "").startswith("SC-"):
            return {"system": word, "name": "session caller · v18", "brain": True, "note": "the session caller's call, mirrored by the brain under v18"}
        return {"system": word, "name": "Pine v18 · council", "brain": True, "note": "Pine v18's signal, judged by the brain council"}
    if word in _SENDERS:
        return {"system": word, "name": _SENDERS[word][0], "brain": False, "note": _SENDERS[word][1]}
    if word:
        return {"system": word, "name": word, "brain": False, "note": "the sender's own `system` word, printed as sent; not the brain's row"}
    return {"system": "", "name": "sender not stated", "brain": False, "note": "the row carries no `system`"}


def _rr_tp1(direction: str, entry, sl, tp1) -> float | None:
    """Reward ÷ risk to the first target, from the row's own three prices. None when it cannot be measured."""
    try:
        e, s_, t = float(entry), float(sl), float(tp1)
    except (TypeError, ValueError):
        return None
    sign = 1 if direction == "BUY" else -1 if direction == "SELL" else 0
    risk, reward = sign * (e - s_), sign * (t - e)
    return round(reward / risk, 2) if sign and risk > 0 and reward > 0 else None


def signal_ref(s: dict, ttl_h: float, now: datetime | None = None) -> SignalRef:
    now = now or _now()
    created = _aware(s.get("created_at"))
    age_h = round((now - created).total_seconds() / 3600, 1) if created else None
    stale = age_h is not None and age_h > ttl_h
    status = str(s.get("status") or "")
    if status in ("approved", "executed"):
        bucket = "EXPIRED" if stale else "ACTIVE"
    elif status == "pending":
        bucket = "EXPIRED" if stale else "PENDING"
    elif status == "rejected":
        bucket = "REJECTED"
    else:
        bucket = "OTHER"
    council = s.get("council") or s.get("council_votes") or {}
    sender = signal_sender(s.get("system"), s.get("signal_id"))
    return SignalRef(sender=sender, rr_tp1=_rr_tp1(str(s.get("direction") or "").upper(), s.get("entry"), s.get("sl"), s.get("tp1")),
                     signal_id=str(s.get("signal_id") or "?"), system=str(s.get("system") or ""),
                     symbol=str(s.get("symbol") or ""), tf=str(s.get("tf") or ""),
                     direction=str(s.get("direction") or "").upper(), entry=s.get("entry"), sl=s.get("sl"),
                     tp1=s.get("tp1"), tp2=s.get("tp2"), rr=s.get("rr"), grade=str(s.get("grade") or ""),
                     status=status, confidence=s.get("confidence"),
                     council_approve=council.get("approve"), council_total=council.get("total"),
                     created_at=created.isoformat() if created else None, age_h=age_h, stale=stale,
                     bucket=bucket, reason=str(s.get("reason") or ""),
                     market_structure=str(s.get("market_structure") or ""), pine=pine_words(s.get("raw_payload")))


def _signal_levels(sig: SignalRef, stale: bool) -> list[Level]:
    out = []
    for key, label, kind in (("entry", "Entry", "entry"), ("sl", "SL", "sl"), ("tp1", "TP1", "tp"), ("tp2", "TP2", "tp")):
        v = getattr(sig, key)
        if v is not None:
            out.append(Level(key=key, label=("EXPIRED " if stale else "") + label, kind=kind, value=float(v),
                             stale=stale, origin=f"signal {sig.signal_id}", sender=str(sig.sender.get("name") or "sender not stated")))
    return out


def levels_for(symbol: str, decision: dict, signals: list[SignalRef]) -> tuple[list[Level], SignalRef | None, ExpiredPlan | None]:
    """CURRENT levels (READY plan, else a live signal) and, separately, the
    expired plan as history. An expired plan never returns in `levels`."""
    out: list[Level] = []
    if decision.get("status") == "READY" and decision.get("entry") is not None:
        for key, label, kind in (("entry", "Entry", "entry"), ("sl", "SL", "sl"), ("tp1", "TP1", "tp"), ("tp2", "TP2", "tp")):
            v = decision.get(key)
            if v is not None:
                out.append(Level(key=key, label=label, kind=kind, value=float(v), stale=False, origin="plan"))
    sig = next((s for s in signals if s.symbol == symbol and s.status in ("pending", "approved", "executed")), None)
    if sig is None:
        return out, None, None
    if sig.stale:
        exp = ExpiredPlan(signal=sig, levels=_signal_levels(sig, True),
                          note=f"plan {sig.signal_id} is {sig.age_h}h old — past the engine's 12h lifecycle; HISTORY, not a level. See Trade History.")
        return out, (sig if out else None), exp
    if not out:
        out = _signal_levels(sig, False)
    return out, sig, None


# ---------------------------------------------------------------- lane
DESK_NOT_READ_TEXT = "the desk could not be read from SignalMesh — nothing is said about the market"


def lane_state(desk_payload: dict | None) -> LaneState:
    # a desk that was NOT READ (timeout, refusal, error) is not a desk that found nothing: before this it printed
    # "no actionable structure → NO SETUP", a sentence about the market made from silence.
    if desk_payload is None:
        return LaneState(decision="UNKNOWN", confirmation_text=DESK_NOT_READ_TEXT, confirmation_status="UNKNOWN", stage="NOT AVAILABLE")
    desk = (desk_payload or {}).get("desk") or {}
    lane = next((l for l in desk.get("lanes") or [] if "Intraday" in str(l.get("label") or "")), None) or {}
    c = lane.get("c") or {}
    reasons = [str(r) for r in (c.get("reasons") or [])]
    decision = str(c.get("decision") or "UNKNOWN").upper()
    confirmed = decision in ("BUY", "SELL") and c.get("entry") is not None
    if confirmed:
        ctype, cstatus, text, stage = ("PULLBACK_TO_LEVEL", "WAITING",
                                       f"{decision} only if price returns to entry and no 15m candle closes beyond SL before the fill — a close beyond SL kills the setup, it does not wait.",
                                       "DEVELOPING")
    else:
        stage = "NO SETUP"
        first = reasons[0] if reasons else ""
        if first in WAIT_CONF:
            ctype, cstatus, text = WAIT_CONF[first]
        else:
            ctype, cstatus = "NONE", "NOT CONFIRMED"
            text = ("no actionable structure — " + first.lower()) if first else "no actionable structure."
    validity = (lane.get("validity") or {}).get("verdict") or ""
    return LaneState(engine=str(c.get("engine") or ""), decision=decision, reasons=reasons,
                     structure=c.get("structure"), confirmation_text=text, confirmation_status=cstatus,
                     stage=stage, entry=c.get("entry"), sl=c.get("sl"), tp1=c.get("tp1"), tp2=c.get("tp2"),
                     rr1=c.get("rr1"), validity=str(validity))


DESK_EVIDENCE_RULE = ("desk-evidence-v1: reshape of GET /api/v1/market/desk only — the lane-history rule (named in each payload), "
                      "evidence-verdict-v1 / v2, stale-context-v1 and verdict-board-v1 are the platform's rules and every number and word is "
                      "the platform's; the terminal computes no interval, verdict, expectancy, break word, cell state or cell age; an absent "
                      "key is NOT AVAILABLE, never a default and never a value from another key; PAPER research evidence, never a signal")
_STALE_KEYS = ("rule", "word", "note", "of", "tf", "limit_min", "open_age_min", "clock", "in_break_now", "gate")
_PLANS_KEYS = ("rule", "cells_rule", "unit", "key", "engine", "symbol", "days_floor", "population", "authority", "state", "cells_age_s", "level",
               "backed_off", "symbol_n", "n", "bars_n", "days", "expectancy_r", "sd", "wins", "losses", "lo_r", "hi_r", "verdict")      # platform 5.214
_BOARD_PLANS_KEYS = ("rule", "cells_rule", "days_floor", "positive", "negative", "cannot_separate", "unknown", "note")
_HISTORY_KEYS = ("rule", "engine", "symbol", "key", "level", "backed_off", "symbol_n", "n", "expectancy", "expectancy_r", "sd",
                 "wins", "losses", "verdict", "population", "authority",
                 "state", "cells_age_s")      # platform 5.206: FRESH | STALE | RECOMPUTING | COMPUTING | COLD | FAILED, and the cells' age
_ENTRY_STATE_KEYS = ("rule", "state", "price", "entry", "beyond_stop", "r_if_filled", "note")      # platform desk.price_vs_entry
_VERDICT_KEYS = ("rule", "verdict", "icon", "tone", "why", "ok", "n", "floor", "expectancy_r", "sd_r", "lo_r", "hi_r", "level_pct")
_BOARD_ROW_KEYS = ("engine", "label", "tf", "key", "structure", "direction", "current", "n", "symbol_n", "backed_off", "level",
                   "expectancy_r", "sd", "wins", "losses", "lo_r", "hi_r", "change", "change_why",
                   "cells_state", "cells_age_s")      # platform 5.206


def _only(d, keys) -> dict | None:
    """The named keys of a platform dict, values untouched; None when the platform sent no dict."""
    return {k: d[k] for k in keys if k in d} if isinstance(d, dict) else None


def lane_cards(desk_payload: dict | None) -> list[LaneCard]:
    """Every desk lane — the plan fields the platform's /desk page prints in each box, and (5.202) the lane's own
    measured history, both evidence verdicts and the word beside DATA_STALE. Since 5.206 a history cell also says
    whether it is loaded (`state`, `cells_age_s`): COMPUTING is not n=0. Reshape only: see DESK_EVIDENCE_RULE."""
    out = []
    for lane in ((desk_payload or {}).get("desk") or {}).get("lanes") or []:
        c = lane.get("c") or {}
        measured = next((k for k in ((lane.get("validity") or {}).get("checks") or []) if isinstance(k, dict) and k.get("label") == "Measured history"), None) or {}
        hist = lane.get("history") if isinstance(lane.get("history"), dict) else {}
        out.append(LaneCard(label=str(lane.get("label") or ""), engine=str(c.get("engine") or ""), tf=str(c.get("tf") or ""),
                            decision=str(c.get("decision") or "UNKNOWN").upper(), order_type=c.get("order_type"),
                            entry=c.get("entry"), sl=c.get("sl"), tp1=c.get("tp1"), tp2=c.get("tp2"), rr1=c.get("rr1"),
                            reasons=[str(r) for r in (c.get("reasons") or [])],
                            verdict=str((lane.get("validity") or {}).get("verdict") or ""),
                            structure=c.get("structure"),
                            entry_state=_only(c.get("entry_state"), _ENTRY_STATE_KEYS),
                            stale_context=_only(c.get("stale_context"), _STALE_KEYS),
                            own_history=_only(lane.get("own_history"), _HISTORY_KEYS),
                            lab_history_applies=hist.get("applies_to_lane") if isinstance(hist.get("applies_to_lane"), bool) else None,
                            verdict_v1=_only(measured.get("verdict"), _VERDICT_KEYS),
                            verdict_v2=_only(measured.get("verdict_v2"), _VERDICT_KEYS),
                            measured_detail=str(measured.get("detail") or ""), measured_population=str(measured.get("population") or ""),
                            own_history_plans=_only(lane.get("own_history_plans"), _PLANS_KEYS),
                            own_history_plans_line=str(lane.get("own_history_plans_line") or ""),
                            verdict_plans=measured.get("verdict_plans") if isinstance(measured.get("verdict_plans"), dict) else None,
                            plans_line=str(measured.get("plans_line") or "")))
    return out


def verdict_board(desk_payload: dict | None, symbol: str = "") -> VerdictBoard:
    """verdict-board-v1, reshaped. Absent key (a platform before 5.203, or the desk could not be read) = NOT_AVAILABLE;
    a board the platform could not build = FAULT with the platform's own fault. The platform's CSS class names
    (v1_class / v2_class / change_class) are presentation of ITS page and are dropped."""
    vb = (desk_payload or {}).get("verdict_board") if isinstance(desk_payload, dict) else None
    if desk_payload is None:
        return VerdictBoard(state="NOT_AVAILABLE", symbol=symbol, terminal_rule=DESK_EVIDENCE_RULE,
                            note="NOT AVAILABLE — the desk could not be read from SignalMesh")
    if not isinstance(vb, dict):
        return VerdictBoard(state="NOT_AVAILABLE", symbol=symbol, terminal_rule=DESK_EVIDENCE_RULE,
                            note="NOT AVAILABLE on this platform build — GET /api/v1/market/desk carries no verdict_board key (it arrived in platform 5.203)")
    base = dict(rule=str(vb.get("rule") or ""), terminal_rule=DESK_EVIDENCE_RULE, symbol=str(vb.get("symbol") or symbol))
    if vb.get("fault"):
        return VerdictBoard(state="FAULT", fault=str(vb["fault"]), note="the platform could not build its verdict board and says why", **base)
    rows = []
    for r in vb.get("rows") or []:
        if not isinstance(r, dict):
            continue
        rows.append(VerdictBoardRow(**{k: r[k] for k in _BOARD_ROW_KEYS if r.get(k) is not None},
                                    v1=_only(r.get("v1"), _VERDICT_KEYS), v2=_only(r.get("v2"), _VERDICT_KEYS),
                                    plans=_only(r.get("plans"), _PLANS_KEYS), plans_line=str(r.get("plans_line") or "")))
    return VerdictBoard(state="OK", rows=rows, summary=vb.get("summary") if isinstance(vb.get("summary"), dict) else None,
                        rules=vb.get("rules") if isinstance(vb.get("rules"), dict) else None,
                        cells_ready=vb.get("cells_ready") if isinstance(vb.get("cells_ready"), bool) else None,
                        cells_note=str(vb.get("cells_note") or ""),
                        plans=_only(vb.get("plans"), _BOARD_PLANS_KEYS),
                        is_not=str(vb.get("not") or ""), authority=str(vb.get("authority") or ""), **base)


BRAIN_PLAN_RULE = ("latest plan: the newest signal for the symbol with status pending / approved / executed, of ANY sender, named by its sender "
                   "(signal-sender-v1) — it is called the BRAIN's only when its `system` is v18; LIVE inside the 12h lifecycle, STALE after it")


def brain_plan(sig: SignalRef | None, expired: ExpiredPlan | None) -> BrainPlan:
    """The newest plan of every sender, as lively as it always was — and now under its sender's own name (Shyam, 2026-11-25:
    "do not delete live brain trading"; the platform's note of the same day: the plan shown as the brain's was the EA's most of the time)."""
    if sig is not None:
        return BrainPlan(state="LIVE", signal=sig, rule=BRAIN_PLAN_RULE, sender=sig.sender, brain=bool(sig.sender.get("brain")))
    if expired is not None:
        return BrainPlan(state="STALE", signal=expired.signal, rule=BRAIN_PLAN_RULE, sender=expired.signal.sender, brain=bool(expired.signal.sender.get("brain")),
                         note=f"EXPIRED — {expired.signal.age_h}h old against a 12h lifecycle; shown as history, never as a current plan")
    return BrainPlan(state="NEVER_POSTED", note="no plan of any sender is among the signals SignalMesh returns for this symbol", rule=BRAIN_PLAN_RULE)


# ---------------------------------------------------------------- decision
def side_states(status: str, order_type: str | None, reason: str, conflicts: list[str], sig: SignalRef | None,
                lane: LaneState) -> dict[str, SideState]:
    plan_dir = (order_type or "").split()[0].upper() if order_type else ""
    out = {}
    for side in ("BUY", "SELL"):
        lane_note = f"desk lane {side} · {lane.stage}" if lane.decision == side else ""
        if status == "READY":
            if side == plan_dir:
                out[side] = SideState(side=side, state="READY", reason=reason, lane=lane_note)
            else:
                out[side] = SideState(side=side, state="WAIT", reason=f"engine plan is {order_type}; no {side} plan", lane=lane_note)
        elif status == "NO TRADE":
            out[side] = SideState(side=side, state="INVALID", reason=reason, lane=lane_note)
        elif status == "WAIT":
            own = sig is not None and sig.direction == side and (sig.stale or bool(conflicts) or "EXPIRED" in reason.upper() or "conflict" in reason.lower())
            out[side] = SideState(side=side, state="INVALID" if own else "WAIT",
                                  reason=reason if own else (reason if not sig or sig.direction == side else f"no {side} plan — {reason}"), lane=lane_note)
        else:
            out[side] = SideState(side=side, state="WAIT", reason=f"engine status {status or 'UNKNOWN'}", lane=lane_note)
    return out


def price_contract(symbol: str, snap_payload: dict, candles_1m: dict | None, desk_payload: dict | None) -> PriceContract:
    snap = snap_payload.get("snapshot") or {}
    market = snap.get("market") or {}
    ref = None
    if market.get("last_close") is not None and market.get("last_bar_ts"):
        o = _aware(market["last_bar_ts"])
        c = o + timedelta(minutes=15) if o else None
        now = _now()
        ref = BarRef(price=market["last_close"], tf="15m", bar_open_ts=o.isoformat() if o else None,
                     bar_close_ts=c.isoformat() if c else None,
                     since_open_min=round((now - o).total_seconds() / 60, 1) if o else None,
                     since_close_min=round((now - c).total_seconds() / 60, 1) if c else None,
                     freshness=_fresh((snap.get("freshness") or {}).get("candles"), market_status_of(snap_payload)),
                     source="engine snapshot (scanner.build_snapshot, 15m closed bars)", source_kind="other", source_warning="")
    return PriceContract(last_closed_1m=bar_ref(symbol, "1m", candles_1m), engine_reference=ref,
                         drift=((desk_payload or {}).get("desk") or {}).get("drift") or {})


def desk_read(desk_payload: dict | None, desk_error: dict | None = None) -> DeskRead:
    """OK when the desk answered; NOT_READ with the read's own failure words when it did not."""
    if desk_payload is not None:
        return DeskRead()
    e = desk_error or {}
    return DeskRead(state="NOT_READ", provider_state=str(e.get("state") or ""), error=str(e.get("error") or ""), timeout_s=e.get("timeout_s"),
                    note="NOT READ — " + DESK_NOT_READ_TEXT + "; the lanes, the drift and the verdict board are NOT AVAILABLE until it answers")


def decision_view(provider_name: str, symbol: str, snap_payload: dict, signals: list[SignalRef],
                  desk_payload: dict | None = None, news_row: dict | None = None,
                  candles_1m: dict | None = None, desk_error: dict | None = None) -> DecisionView:
    snap = snap_payload.get("snapshot") or {}
    dec = snap.get("decision") or {}
    market = snap.get("market") or {}
    levels_blk = market.get("levels") or {}
    meta = snap.get("meta") or {}
    plan = snap.get("_plan") or {}
    plan_snap = plan.get("snap") or {}
    # the market clock applies to the BAR freshness only: a fresh news calendar or bias on a weekend is still fresh
    freshness = {k: _fresh(v, market_status_of(snap_payload) if k == "candles" else None) for k, v in (snap.get("freshness") or {}).items()}
    lv, sig, expired = levels_for(symbol, dec, signals)
    # the snapshot's own plan signal carries raw_payload (Pine's words); adopt it when it is the same signal
    if isinstance(plan.get("signal"), dict):
        ps_full = signal_ref(plan["signal"], ttl_h=12.0)
        if sig is not None and sig.signal_id == ps_full.signal_id:
            sig = ps_full
        if expired is not None and expired.signal.signal_id == ps_full.signal_id:
            expired = ExpiredPlan(signal=ps_full, levels=expired.levels, note=expired.note)
    if sig is None and expired is None and isinstance(plan.get("signal"), dict):
        ps = signal_ref(plan["signal"], ttl_h=12.0)
        if ps.stale and ps.status in ("pending", "approved", "executed"):
            expired = ExpiredPlan(signal=ps, levels=_signal_levels(ps, True),
                                  note=f"plan {ps.signal_id} is {ps.age_h}h old — past the engine's 12h lifecycle; HISTORY, not a level.")
        elif not ps.stale:
            sig = ps
    newest = sig or next((x for x in signals if x.symbol == symbol and x.status in ("pending", "approved", "executed") and not x.stale), None)
    status = str(dec.get("status") or "UNKNOWN")
    lane = lane_state(desk_payload)
    plan_sig = sig or (expired.signal if expired else None)
    sides = side_states(status, dec.get("order_type"), str(dec.get("reason") or ""), [str(c) for c in dec.get("conflicts") or []], plan_sig, lane)
    inval = []
    if status == "NO TRADE":
        inval.append(str(dec.get("reason") or "engine: NO TRADE"))
    for c in dec.get("conflicts") or []:
        inval.append(str(c))
    if freshness.get("plan") and freshness["plan"].state == "STALE":
        inval.append("plan STALE — " + freshness["plan"].detail)
    if freshness.get("candles") and freshness["candles"].state != "LIVE":
        inval.append("candles " + freshness["candles"].state + " — " + freshness["candles"].detail)
    for s in lv:
        if s.kind == "sl" and sig is not None and sig.direction in ("BUY", "SELL"):
            beyond = "below" if sig.direction == "BUY" else "above"
            inval.append(f"a 15m close {beyond} SL {s.value} kills the setup (engine life rule)")
    if expired is not None:
        inval.append(expired.note)
    # STALE-DATA GUARD (terminal, display): the verdict is the engine's own word and is never upgraded. It is DOWNGRADED in one
    # case only — the engine says READY while its candles are not LIVE. A READY on old candles is not shown as ready.
    shown = SUMMARY.get(status, "UNKNOWN")
    ps = plan_state_of(dec, status, shown)
    cfr = freshness.get("candles")
    if status == "READY" and cfr is not None and cfr.state != "LIVE":
        shown = "INVALIDATED"
        guard = f"TERMINAL GUARD — the engine says READY but its candles are {cfr.state}: a plan on data that is not live is not shown as ready"
        inval.insert(0, guard)
        ps = {**ps, "summary_label": "INVALIDATED", "plan_code": "TERMINAL_GUARD", "plan_reason": guard}
        sides = {k: SideState(side=k, state="INVALID", reason=guard, lane=v.lane) for k, v in sides.items()}
    ladder = ((snap_payload.get("levels") or {}).get("ladder")) or []
    return DecisionView(
        symbol=symbol, decimals=decimals_for(symbol, market.get("last_close")),
        provenance=_prov(provider_name, snap_payload), session=str(meta.get("session") or ""),
        exchanges=meta.get("exchanges") or [],
        engine_status=status, summary=shown, **ps, color=str(dec.get("color") or ""),
        order_type=dec.get("order_type"), entry=dec.get("entry"), sl=dec.get("sl"), tp1=dec.get("tp1"),
        tp2=dec.get("tp2"), rr1=dec.get("rr1"), rr2=dec.get("rr2"), grade=dec.get("grade"), score=dec.get("score"),
        reason=str(dec.get("reason") or ""), why=[str(w) for w in dec.get("why") or []],
        conflicts=[str(c) for c in dec.get("conflicts") or []], lifecycle=dec.get("lifecycle"),
        distance_atr=dec.get("distance_atr"), gates=plan.get("gates") or [],
        bias=market.get("validated_bias"), structure=market.get("structure"), regime=plan_snap.get("regime"),
        atr=market.get("atr"), last_close=market.get("last_close"), last_bar_ts=market.get("last_bar_ts"),
        tradeability=market.get("tradeability"), session_change_pct=market.get("session_change_pct"),
        levels_ladder=ladder, recent_high=levels_blk.get("recent_high"), recent_low=levels_blk.get("recent_low"),
        session_high=market.get("session_high"), session_low=market.get("session_low"),
        news_risk=str((snap.get("news") or {}).get("risk") or "UNKNOWN"),
        news_events=(snap.get("news") or {}).get("events_next_12h") or [], news_state=news_row or {},
        macro=snap.get("macro") or {}, freshness=freshness, exposure=snap.get("exposure") or {},
        drift=((desk_payload or {}).get("desk") or {}).get("drift") or {},
        signal=sig, levels=lv, levels_rule=LEVELS_RULE, expired_plan=expired, lane=lane, desk_read=desk_read(desk_payload, desk_error), lanes=lane_cards(desk_payload), verdict_board=verdict_board(desk_payload, symbol),
        brain_plan=brain_plan(newest, expired), invalidation=inval,
        price=price_contract(symbol, snap_payload, candles_1m, desk_payload), sides=sides, side_rule=SIDE_RULE,
    )


# ---------------------------------------------------------------- market watch
def market_watch_row(symbol: str, candles_1m: dict | None, snap_payload: dict | None,
                     desk_payload: dict | None, error: str = "") -> MarketWatchRow:
    price = ts = close_ts = since_close = None
    fresh = Freshness()
    source, kind, warn = "", "unstated", ""
    br = bar_ref(symbol, "1m", candles_1m)
    if br is not None:
        price, ts, close_ts, since_close = br.price, br.bar_open_ts, br.bar_close_ts, br.since_close_min
        source, kind, warn, fresh = br.source, br.source_kind, br.source_warning, br.freshness
    snap = (snap_payload or {}).get("snapshot") or {}
    dec = snap.get("decision") or {}
    market = snap.get("market") or {}
    status = str(dec.get("status") or "UNKNOWN")
    direction = None
    if status == "READY" and dec.get("order_type"):
        direction = str(dec["order_type"]).split()[0]
    lane = lane_state(desk_payload) if desk_payload else LaneState()
    shown = SUMMARY.get(status, "UNKNOWN")
    ps = plan_state_of(dec, status, shown)
    if status == "READY" and (error or fresh.state != "LIVE"):       # the same guard as the decision panel: READY needs a live price
        shown, direction = "INVALIDATED", None
        ps = {**ps, "summary_label": "INVALIDATED", "plan_code": "TERMINAL_GUARD",
              "plan_reason": f"the engine says READY but the price is not live ({error or fresh.state}) — not shown as ready"}
    return MarketWatchRow(symbol=symbol, decimals=decimals_for(symbol, price), price=price, price_ts=ts, bar_close_ts=close_ts,
                          market_status=market_status_of(candles_1m) or market_status_of(snap_payload),
                          retired=retired_of(candles_1m) or retired_of(snap_payload),
                          price_tf="1m", age_min=fresh.age_min, since_close_min=since_close, freshness=fresh, source=source,
                          source_kind=kind, source_warning=warn,
                          change_pct=market.get("session_change_pct"), bias=market.get("validated_bias"),
                          engine_status=status, summary=shown, summary_label=ps["summary_label"], plan_code=ps["plan_code"],
                          plan_reason=ps["plan_reason"], plan_since=ps["plan_since"], direction=direction,
                          lane_decision=lane.decision, error=error)


# ---------------------------------------------------------------- trades
def trade_row(t: dict) -> TradeRow:
    return TradeRow(id=int(t.get("id") or 0), symbol=str(t.get("symbol") or ""), direction=str(t.get("direction") or ""),
                    lots=float(t.get("lots") or 0), entry=t.get("entry"), exit=t.get("exit"), sl=t.get("sl"), tp=t.get("tp"),
                    status=str(t.get("status") or ""), profit=t.get("profit"), session=str(t.get("session") or ""),
                    open_time=t.get("open_time"), close_time=t.get("close_time"),
                    signal_id=_opt(t, ("signal_id", "signal", "signal_ref")), ticket=_opt(t, ("ticket", "position_id", "order_id")),
                    account_masked=_mask(_opt(t, ("account", "account_id", "login", "account_login"))),
                    sender=_only(t.get("sender"), _SENDER_KEYS))


_SENDER_KEYS = ("sensor_system", "route", "engine", "rule")      # the platform's own words for who sent a trade; values untouched


def _opt(t: dict, keys) -> str | None:
    """A journal field that exists only on some platform versions: verbatim, or None."""
    for k in keys:
        if t.get(k) not in (None, ""):
            return str(t[k])
    return None


def _mask(v: str | None) -> str | None:
    if not v:
        return None
    return ("•" * max(len(v) - 4, 2) + v[-4:]) if len(v) > 4 else "••" + v[-2:]
