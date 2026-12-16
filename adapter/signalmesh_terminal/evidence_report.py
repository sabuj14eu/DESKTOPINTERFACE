"""EVIDENCE REPORT (evidence-report-v2) — twenty questions about one instrument, answered from what the terminal ALREADY holds.

Asked for by Shyam (2026-12-15), carrying an adviser's list word for word: "Generate an ADVANCED MULTI-TIMEFRAME TRADING
EVIDENCE REPORT … This is an analytical report, NOT an executable trading signal." The adviser's own rules are this file's:

  * confirmed evidence is kept apart from unconfirmed possibilities — every row carries a STATE;
  * a liquidity sweep is confirmed only after price actually took the level (smc-v1: a wick beyond, a close back inside);
  * an entry is never made because price touches an order block — the report draws no entry of its own at all;
  * conflicting timeframes are named;
  * every level carries its timeframe and its time.

WHAT THIS FILE DOES NOT DO. It calculates no structure, no level and no plan. Every structure row is smc-v1's, every key
level is smc.key_levels', every plan is a row an existing versioned study already made (and already records in the Forecast
Journal), every macro row is SignalMesh's. The only arithmetic here is the plain reading of closed bars the Chart Read table
already does (RSI, MACD line against its signal, ATR, tick volume against its 20-bar mean, the middle of a swing range) and
labelling a swing against the one before it. A question the data cannot answer reads NO SOURCE or NOT AVAILABLE with the
reason — never a guessed value, never "neutral".

NOT IN THE REPORT, ON PURPOSE
  * a score. The adviser weighs the report itself ("proposed analytical weights, not a statistically validated trading
    model"). A number from an unvalidated table would look like a probability or a rank; neither exists here.
  * TP3. No study of the terminal makes a third target; a third target is a NEW versioned rule, never a line added here.
  * an invented spread. The bars carry the spread of each CLOSED bar in MT5 points. A current bid / ask is shown ONLY when
    SignalMesh's live bridge sent one for this page (v2, 15 Dec 2026: v1 said NO SOURCE without asking the bridge — wrong
    whenever the bridge is live); when it sent none the row reads NOT AVAILABLE with the bridge's own state.

Display only. Nothing here is recorded, nothing reaches the Decision panel, a ticket, an alert, a bridge or the brain.
"""
from __future__ import annotations

import re

from datetime import datetime, timezone

from .chartread import macd, rsi
from .smc import atr_series

VERSION = "evidence-report-v2"
RULE = (f"{VERSION}: a gathering of what the terminal's existing studies and SignalMesh already say, in the order of the adviser's "
        "twenty questions. Nothing is calculated that Chart Read does not already calculate; no entry, score or third target is made here")
KIND = "TERMINAL READ — an analytical report from closed bars. NOT a signal, NOT recorded, no order, an input to nothing"
STRUCTURE_TFS = ("1w", "1d", "4h", "1h", "15m")
DETAIL_TFS = ("4h", "1h", "15m")
VOL_N = 20
STATES = ("CONFIRMED", "POTENTIAL", "MEASURED", "AS SENT", "HYPOTHETICAL", "STALE", "UNKNOWN", "NOT AVAILABLE", "NO SOURCE")
PLAN_TFS = ("15m", "1h")
ZONES_VERSION = "terminal-zones-v1"
MAX_ZONES = 60            # numbers for a reader that checks by arithmetic (SignalMesh's plan math): the standing zones nearest the last close
MAX_PER_TF = 2            # how many levels of one kind are listed per timeframe: the nearest ones; the full lists stay in the studies
NEWS_BACK_H, NEWS_AHEAD_H = 24, 72
NEWS_CURRENCIES = ("USD", "JPY")
TITLES = {
    1: "Market structure — weekly, daily, 4h, 1h, 15m", 2: "Last confirmed BOS and CHoCH", 3: "Swing structure — HH, HL, LH, LL",
    4: "Previous day and previous week high / low", 5: "Asian session high / low", 6: "Buy-side and sell-side liquidity",
    7: "Liquidity sweeps — confirmed and potential", 8: "Inducement levels", 9: "Order blocks — fresh / mitigated",
    10: "Fair value gaps — mitigation percentage", 11: "Premium, discount and equilibrium", 12: "RSI and MACD direction",
    13: "ATR on 15m, 1h and 4h", 14: "Spread", 15: "Volume against its 20-bar average", 16: "Economic news — USD, JPY and this instrument",
    17: "DXY direction and the US 10-year real yield", 18: "Market regime", 19: "Bullish and bearish scenario with invalidation",
    20: "Entry, SL, TP1, TP2 and TP3",
}


def _iso(t) -> str | None:
    if t is None:
        return None
    if isinstance(t, str):
        return t
    try:
        return datetime.fromtimestamp(int(t), timezone.utc).isoformat()
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def _row(label: str, value: str, state: str, source: str, tf: str | None = None, at=None, note: str = "") -> dict:
    assert state in STATES, state
    return {"label": label, "value": value, "state": state, "tf": tf, "at": _iso(at), "source": source, "note": note}


def _word(trend) -> str:
    return {"bull": "BULLISH", "bear": "BEARISH"}.get(trend, "UNKNOWN")


def _missing(tf: str, smc: dict | None) -> dict | None:
    """The one row that stands for a timeframe the structure study could not read; None when it could."""
    if smc is None:
        return _row(tf, "NOT AVAILABLE", "NOT AVAILABLE", "smc-v1", tf, None, f"closed {tf} bars are not stored for this instrument, or could not be read")
    if smc.get("state") != "OK":
        return _row(tf, "NOT AVAILABLE", "NOT AVAILABLE", "smc-v1", tf, None, str(smc.get("note") or smc.get("state") or "too few closed bars"))
    return None


def _ext(rows: list[dict]) -> list[dict]:
    return [r for r in rows if r.get("scope") == "external"]


def _nearest(rows: list[dict], last: float, above: bool, level=lambda r: r["level"], n: int = MAX_PER_TF) -> list[dict]:
    side = [r for r in rows if (level(r) > last if above else level(r) < last)]
    return sorted(side, key=lambda r: abs(level(r) - last))[:n]


def build(symbol: str, decimals: int, now_iso: str, smc_by_tf: dict[str, dict | None], key_levels: list[dict] | None,
          bars_by_tf: dict[str, list[dict] | None], last_bar_15m: dict | None, calendar: dict | None, macro: dict | None,
          yields: dict | None, engine: dict | None, plans_by_tf: dict[str, list[dict] | None], freshness: dict | None = None,
          live_quote: dict | None = None, v18_why: dict | None = None, yield_trend: dict | None = None) -> dict:
    """The report. Every argument is something a route of the terminal already serves; None means it could not be read."""
    P = lambda v: f"{float(v):.{decimals}f}"                                   # noqa: E731
    sections = []
    # the report's PRICED levels as name + price (v2): what Ask AI can already be handed today as "levels on the screen".
    # A name is at most 32 characters: the browser puts "report: " in front and SignalMesh keeps 40.
    # The same numbers as the rows below — nothing is added, and a name never carries a direction to trade.
    levels: list[dict] = []
    lvl = lambda name, price: levels.append({"name": str(name)[:32], "price": round(float(price), decimals)})   # noqa: E731

    def section(n: int, rows: list[dict]):
        sections.append({"n": n, "title": TITLES[n], "rows": rows})

    # ---- 1 structure, and the conflict between timeframes
    rows, seen = [], {}
    for tf in STRUCTURE_TFS:
        s = smc_by_tf.get(tf)
        miss = _missing(tf, s)
        if miss:
            rows.append(miss)
            continue
        ext, internal = (s.get("trend") or {}).get("external"), (s.get("trend") or {}).get("internal")
        ev = max(_ext(s.get("structure") or []), key=lambda e: e["confirmed_at"], default=None)
        if ext is None:
            rows.append(_row(tf, "UNKNOWN", "UNKNOWN", "smc-v1", tf, None, "no confirmed break of structure yet on this timeframe — UNKNOWN is not a direction"))
            continue
        seen[tf] = ext
        rows.append(_row(tf, f"{_word(ext)} (internal {_word(internal)})", "CONFIRMED", "smc-v1", tf, ev["confirmed_at"] if ev else None,
                         f"set by the {ev['type']} at {P(ev['level'])}" if ev else ""))
    kinds = set(seen.values())
    if len(seen) < 2:
        rows.append(_row("timeframe agreement", "NOT AVAILABLE", "NOT AVAILABLE", VERSION, None, None, "fewer than two timeframes have a confirmed direction"))
    elif len(kinds) == 1:
        rows.append(_row("timeframe agreement", f"ALIGNED {_word(next(iter(kinds)))} on {', '.join(seen)}", "CONFIRMED", VERSION, None, None,
                         "the timeframes that have a confirmed direction agree; a timeframe reading UNKNOWN or NOT AVAILABLE is not counted as agreeing"))
    else:
        rows.append(_row("timeframe agreement", "CONFLICT — " + " · ".join(f"{tf} {_word(t)}" for tf, t in seen.items()), "CONFIRMED", VERSION, None, None,
                         "the timeframes disagree; nothing here decides which one is right"))
    section(1, rows)

    # ---- 2 last confirmed BOS and CHoCH (external structure)
    rows = []
    for tf in STRUCTURE_TFS:
        s = smc_by_tf.get(tf)
        miss = _missing(tf, s)
        if miss:
            rows.append(miss)
            continue
        for typ in ("BOS", "CHoCH"):
            ev = max((e for e in _ext(s.get("structure") or []) if e["type"] == typ), key=lambda e: e["confirmed_at"], default=None)
            if ev:
                rows.append(_row(f"{tf} {typ}", f"{typ} {'UP' if ev['dir'] == 'bull' else 'DOWN'} through {P(ev['level'])}", "CONFIRMED", "smc-v1", tf, ev["confirmed_at"],
                                 "a bar CLOSED beyond the swing; the time is that bar's close"))
            else:
                rows.append(_row(f"{tf} {typ}", "NONE", "UNKNOWN", "smc-v1", tf, None, f"no confirmed external {typ} in the stored {tf} bars"))
    section(2, rows)

    # ---- 3 swing structure
    rows = []
    for tf in STRUCTURE_TFS:
        s = smc_by_tf.get(tf)
        miss = _missing(tf, s)
        if miss:
            rows.append(miss)
            continue
        for kind, up, down in (("high", "HH", "LH"), ("low", "HL", "LL")):
            sw = sorted((x for x in _ext(s.get("swings") or []) if x["kind"] == kind), key=lambda x: x["time"])
            if len(sw) < 2:
                rows.append(_row(f"{tf} swing {kind}", "NOT AVAILABLE", "NOT AVAILABLE", "smc-v1", tf, None, f"fewer than two confirmed swing {kind}s"))
                continue
            a, b = sw[-2], sw[-1]
            lab = up if b["price"] > a["price"] else down if b["price"] < a["price"] else "EQUAL"
            rows.append(_row(f"{tf} swing {kind}", f"{lab} {P(b['price'])} (before it {P(a['price'])})", "CONFIRMED", "smc-v1 swings, labelled here", tf, b["time"],
                             f"the newest confirmed swing {kind} against the one before it; confirmed {_iso(b['confirmed_at'])}; the time shown is the swing's own bar"))
    section(3, rows)

    # ---- 4, 5 key levels
    def level_rows(kinds: tuple[str, ...]) -> list[dict]:
        if key_levels is None:
            return [_row("levels", "NOT AVAILABLE", "NOT AVAILABLE", "smc-v1 key levels", None, None, "closed 1d and 1h bars are both needed and could not be read")]
        out = []
        for k in kinds:
            lv = next((x for x in key_levels if x["kind"] == k), None)
            if lv is None:
                out.append(_row(k, "NOT AVAILABLE", "NOT AVAILABLE", "smc-v1 key levels", None, None, "the period's closed bars are not stored (a session with most of its bars missing is not summarised)"))
                continue
            st = str(lv["status"])
            lvl(f"{k} {st.upper()}", lv["level"])
            out.append(_row(k, f"{P(lv['level'])} · {st.upper()}", "CONFIRMED", "smc-v1 key levels", lv.get("tf"), lv.get("status_at") or lv.get("confirmed_at"),
                            {"unswept": "not traded through since the period closed; the time is the period's close",
                             "swept": "a 1h bar traded beyond it and closed back inside; the time is that bar's close",
                             "broken": "a 1h bar closed beyond it; the time is that bar's close"}.get(st, "")))
        return out
    section(4, level_rows(("PDH", "PDL", "PWH", "PWL")))
    section(5, level_rows(("ASIA high", "ASIA low")))

    # ---- 6, 7 liquidity and sweeps
    liq_rows, sweep_rows = [], []
    for tf in DETAIL_TFS:
        s = smc_by_tf.get(tf)
        miss = _missing(tf, s)
        if miss:
            liq_rows.append(miss)
            sweep_rows.append(miss)
            continue
        last = s["last_close"]
        resting = [x for x in s.get("liquidity") or [] if x["status"] == "unswept"]
        for side, above, name in (("BSL", True, "buy-side"), ("SSL", False, "sell-side")):
            near = _nearest([x for x in resting if x["side"] == side], last, above)
            if not near:
                liq_rows.append(_row(f"{tf} {name}", "NONE", "UNKNOWN", "smc-v1", tf, None, f"no unswept {name} level {'above' if above else 'below'} the last close in the stored bars"))
            for x in near:
                liq_rows.append(_row(f"{tf} {name}", f"{P(x['level'])} · {x['kind']} · UNSWEPT", "CONFIRMED", "smc-v1", tf, x["confirmed_at"],
                                     f"{x['touches']} touch(es); resting — the level exists, nothing has taken it"))
                sweep_rows.append(_row(f"{tf} potential", f"{name} {P(x['level'])} NOT TAKEN", "POTENTIAL", "smc-v1", tf, x["confirmed_at"],
                                       "a possibility only: it becomes a sweep when a bar trades beyond it and closes back inside"))
        swept = sorted((x for x in s.get("liquidity") or [] if x["status"] == "swept" and x.get("status_at")), key=lambda x: x["status_at"])[-MAX_PER_TF:]
        if not swept:
            sweep_rows.append(_row(f"{tf} confirmed", "NONE", "UNKNOWN", "smc-v1", tf, None, "no confirmed sweep in the stored bars"))
        for x in swept:
            sweep_rows.append(_row(f"{tf} confirmed", f"{'buy-side' if x['side'] == 'BSL' else 'sell-side'} {P(x['level'])} SWEPT", "CONFIRMED", "smc-v1", tf, x["status_at"],
                                   "a bar traded beyond the level and closed back inside; the time is that bar's close"))
    section(6, liq_rows)
    section(7, sweep_rows)

    # ---- 8 inducement
    rows = []
    for tf in DETAIL_TFS:
        s = smc_by_tf.get(tf)
        miss = _missing(tf, s)
        if miss:
            rows.append(miss)
            continue
        idm = sorted(s.get("inducement") or [], key=lambda x: x["confirmed_at"])[-MAX_PER_TF:]
        if not idm:
            rows.append(_row(tf, "NONE", "UNKNOWN", "smc-v1", tf, None, "no inducement level in the stored bars"))
        for x in idm:
            st = x["status"]
            rows.append(_row(tf, f"{'low' if x['dir'] == 'bull' else 'high'} {P(x['level'])} · {st.upper()}", "POTENTIAL" if st == "potential" else "CONFIRMED", "smc-v1", tf,
                             x.get("status_at") or x["confirmed_at"], x.get("note") or ""))
    section(8, rows)

    # ---- 9 order blocks
    rows = []
    for tf in DETAIL_TFS:
        s = smc_by_tf.get(tf)
        miss = _missing(tf, s)
        if miss:
            rows.append(miss)
            continue
        last = s["last_close"]
        live = [x for x in s.get("order_blocks") or [] if x["status"] != "invalidated"]
        for d, above, name in (("bull", False, "bullish"), ("bear", True, "bearish")):
            near = _nearest([x for x in live if x["dir"] == d], last, above, level=lambda x: (x["low"] + x["high"]) / 2)
            if not near:
                rows.append(_row(f"{tf} {name}", "NONE", "UNKNOWN", "smc-v1", tf, None, f"no {name} order block {'above' if above else 'below'} the last close that still stands"))
            for x in near:
                for edge in ("low", "high") if x is near[0] else ():          # the nearest block only: the list is short on purpose
                    lvl(f"{tf} {name} OB {edge} {'FRESH' if x['status'] == 'fresh' else 'TESTED'}", x[edge])
                rows.append(_row(f"{tf} {name}", f"{P(x['low'])}–{P(x['high'])} · {'FRESH' if x['status'] == 'fresh' else 'MITIGATED (tested)'} · {x['strength']}", "CONFIRMED", "smc-v1", tf,
                                 x.get("status_at") or x["confirmed_at"],
                                 f"from the {x['from']}; block bar {_iso(x['time'])}; a touch of a block is not an entry"))
    section(9, rows)

    # ---- 10 fair value gaps
    rows = []
    for tf in DETAIL_TFS:
        s = smc_by_tf.get(tf)
        miss = _missing(tf, s)
        if miss:
            rows.append(miss)
            continue
        last = s["last_close"]
        open_gaps = [x for x in s.get("fvg") or [] if x["status"] != "mitigated"]
        for d, above, name in (("bull", False, "bullish"), ("bear", True, "bearish")):
            near = _nearest([x for x in open_gaps if x["dir"] == d], last, above, level=lambda x: (x["low"] + x["high"]) / 2)
            if not near:
                rows.append(_row(f"{tf} {name}", "NONE", "UNKNOWN", "smc-v1", tf, None, f"no {name} gap {'above' if above else 'below'} the last close that is not fully mitigated"))
            for x in near:
                for edge in ("low", "high") if x is near[0] else ():
                    lvl(f"{tf} {name} FVG {edge} {x['filled_pct']}% filled", x[edge])
                rows.append(_row(f"{tf} {name}", f"{P(x['low'])}–{P(x['high'])} · {x['filled_pct']}% mitigated", "CONFIRMED", "smc-v1", tf, x.get("status_at") or x["confirmed_at"],
                                 "fully mitigated gaps are left out; the percentage is how deep price has traded into the gap"))
    section(10, rows)

    # ---- 11 premium / discount / equilibrium
    rows = []
    for tf in DETAIL_TFS:
        s = smc_by_tf.get(tf)
        miss = _missing(tf, s)
        if miss:
            rows.append(miss)
            continue
        ext = _ext(s.get("swings") or [])
        hi = max((x for x in ext if x["kind"] == "high"), key=lambda x: x["time"], default=None)
        lo = max((x for x in ext if x["kind"] == "low"), key=lambda x: x["time"], default=None)
        if not hi or not lo or hi["price"] <= lo["price"]:
            rows.append(_row(tf, "NOT AVAILABLE", "NOT AVAILABLE", VERSION, tf, None, "no confirmed swing high above a confirmed swing low to measure between"))
            continue
        last, eq = s["last_close"], (hi["price"] + lo["price"]) / 2
        lvl(f"{tf} equilibrium (range middle)", eq)
        pos = (last - lo["price"]) / (hi["price"] - lo["price"])
        rows.append(_row(tf, f"{'PREMIUM' if pos > 0.5 else 'DISCOUNT'} · {pos * 100:.0f}% of the range · equilibrium {P(eq)}", "MEASURED", "smc-v1 swings, measured as Chart Read does", tf,
                         max(hi["time"], lo["time"]),
                         f"range {P(lo['price'])} to {P(hi['price'])} (the newest confirmed swing low and high); last close {P(last)}" + (" — outside that range" if not 0 <= pos <= 1 else "")))
    section(11, rows)

    # ---- 12, 13, 15 momentum, ATR, volume — plain readings of closed bars
    mom, atr_rows, vol_rows = [], [], []
    for tf in ("15m", "1h", "4h"):
        b = bars_by_tf.get(tf)
        if not b:
            na = _row(tf, "NOT AVAILABLE", "NOT AVAILABLE", VERSION, tf, None, f"closed {tf} bars are not stored for this instrument, or could not be read")
            mom.append(na)
            atr_rows.append(na)
            if tf != "4h":
                vol_rows.append(na)
            continue
        closes, at = [k["c"] for k in b], b[-1]["t"]
        r, (ml, ms) = rsi(closes), macd(closes)
        if r[-1] is None or ml[-1] is None or ms[-1] is None:
            mom.append(_row(tf, "NOT AVAILABLE", "NOT AVAILABLE", "chart-read-v1 formulas", tf, None, "too few closed bars for RSI / MACD"))
        else:
            mom.append(_row(tf, f"RSI {r[-1]:.1f} · MACD {'UP' if ml[-1] > ms[-1] else 'DOWN'}", "MEASURED", "chart-read-v1 formulas", tf, at,
                            "RSI(14) on closes; MACD(12,26,9) line against its signal line; the time is the newest closed bar's open"))
        a = atr_series(b)
        if not a or a[-1] is None:
            atr_rows.append(_row(tf, "NOT AVAILABLE", "NOT AVAILABLE", "smc-v1 ATR", tf, None, "too few closed bars for ATR(14)"))
        else:
            atr_rows.append(_row(tf, P(a[-1]), "MEASURED", "smc-v1 ATR", tf, at, "ATR(14) in price units, on closed bars"))
        if tf != "4h":
            vols = [k.get("v") or 0.0 for k in b]
            if len(vols) > VOL_N and sum(vols[-VOL_N - 1:-1]) > 0:
                vol_rows.append(_row(tf, f"{vols[-1] / (sum(vols[-VOL_N - 1:-1]) / VOL_N):.1f}x average", "MEASURED", "chart-read-v1 formula", tf, at,
                                     f"the newest closed bar's TICK volume against the mean of the {VOL_N} bars before it — MT5 tick volume (a count of price changes), not traded size"))
            else:
                vol_rows.append(_row(tf, "NOT AVAILABLE", "NOT AVAILABLE", "chart-read-v1 formula", tf, None, "no tick volume stored for these bars"))
    section(12, mom)
    section(13, atr_rows)

    # ---- 14 spread
    rows = []
    sp = (last_bar_15m or {}).get("spread")
    if isinstance(sp, (int, float)) and not isinstance(sp, bool):
        rows.append(_row("last closed 15m bar", f"{sp:g} points", "MEASURED", "SignalMesh candle field `spread`", "15m", (last_bar_15m or {}).get("t"),
                         "the MT5 bar's own spread in POINTS, as the reporter sent it — not a price difference and not a live quote"))
    else:
        rows.append(_row("last closed 15m bar", "NOT AVAILABLE", "NOT AVAILABLE", "SignalMesh candle field `spread`", "15m", None, "the newest closed 15m bar carries no spread"))
    lq = live_quote or {}
    bid, ask = lq.get("bid"), lq.get("ask")
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)        # noqa: E731
    has_quote = lq.get("state") == "LIVE" and num(bid) and num(ask) and ask >= bid
    if has_quote:
        own = lq.get("spread")
        rows.append(_row("current spread", f"{P(ask - bid)} (bid {P(bid)} · ask {P(ask)})", "AS SENT", "SignalMesh live bridge (the bot box's quote)", None, None,
                         "ask minus bid of the live quote, a price difference — display only, never a decision input"
                         + "; the bridge sends no tick time, so the AGE of this bid / ask is NOT KNOWN"
                         + (f" (SignalMesh's own age field reads {lq['age_s']:g} s — not a tick time)" if num(lq.get("age_s")) else "")
                         + (f"; the bridge's own spread field reads {own:g}" if num(own) else "")))
    else:
        why = (f"the live bridge is {lq.get('bridge_state') or lq.get('state')}" + (f" ({lq['error']})" if lq.get("error") else "")) if lq else "the live bridge was not read"
        rows.append(_row("current spread", "NOT AVAILABLE", "NOT AVAILABLE", "SignalMesh live bridge", None, None,
                         f"no live bid / ask reached this page: {why}. SignalMesh's stored data holds no quote; only closed bars carry a spread"))
    section(14, rows)
    section(15, vol_rows)

    # ---- 16 news
    rows = []
    if not calendar or calendar.get("state") != "OK":
        rows.append(_row("calendar", "NOT AVAILABLE", "NOT AVAILABLE", "SignalMesh economic calendar", None, None, str((calendar or {}).get("note") or "the calendar could not be read")))
    else:
        cal = calendar.get("calendar") or {}
        fresh = bool(calendar.get("calendar_fresh"))
        rows.append(_row("calendar", f"{cal.get('state')} · {calendar.get('actuals_seen')} of {calendar.get('released_count')} released events carry an actual",
                         "AS SENT" if fresh else "STALE", "SignalMesh economic calendar", None, cal.get("last_post_at"),
                         "" if fresh else "the calendar is not fresh: the list may be incomplete, and an empty list is UNKNOWN, not \"no events\""))
        picked = [e for e in calendar.get("events") or []
                  if str(e.get("impact") or "").lower() == "high" and (e.get("for_symbol") or str(e.get("currency") or "").upper() in NEWS_CURRENCIES)
                  and isinstance(e.get("minutes_to"), (int, float)) and -NEWS_BACK_H * 60 <= e["minutes_to"] <= NEWS_AHEAD_H * 60]
        if not picked:
            rows.append(_row("high-impact events", "NONE LISTED" if fresh else "UNKNOWN", "AS SENT" if fresh else "UNKNOWN", "SignalMesh economic calendar", None, None,
                             f"no high-impact event for this instrument, USD or JPY from {NEWS_BACK_H} h back to {NEWS_AHEAD_H} h ahead"
                             + ("" if fresh else " — but the calendar is not fresh, so this is not \"no events\"")))
        for e in sorted(picked, key=lambda e: e["minutes_to"]):
            past = e["minutes_to"] < 0
            act = e.get("actual")
            act_s = str(act) if act not in (None, "") else ("NOT SENT" if past else "not released yet")
            rows.append(_row(f"{e.get('currency') or '?'} {'released' if past else 'ahead'}",
                             f"{e.get('title')} · forecast {e.get('forecast') or '—'} · previous {e.get('previous') or '—'} · actual {act_s}",
                             "AS SENT" if fresh else "STALE", "SignalMesh economic calendar", None, e.get("event_time"),
                             ("this instrument is on the event's own list" if e.get("for_symbol") else "listed for its currency")
                             + ("; an actual that was not sent is missing, never \"no surprise\"" if past and act in (None, "") else "")))
    section(16, rows)

    # ---- 17 DXY and the real 10-year yield
    rows = []
    dxy = next((r for r in (macro or {}).get("rows") or [] if r.get("symbol") == "DXY"), None) if (macro or {}).get("state") == "ANSWERED" else None
    if dxy is None:
        rows.append(_row("DXY", "NOT AVAILABLE", "NOT AVAILABLE", "SignalMesh macro readings", None, None, str((macro or {}).get("why") or "the macro readings could not be read, or hold no DXY row")))
    else:
        bias, wit, own = dxy.get("bias") or {}, dxy.get("witness") or {}, dxy.get("own_bars") or {}
        st = str(bias.get("state") or "UNKNOWN")
        if st == "LIVE":
            rows.append(_row("DXY bias", f"{str(bias.get('trend') or 'UNKNOWN').upper()} · {bias.get('age_h')} h old · witness {wit.get('word')}", "AS SENT", "SignalMesh macro readings (the bot's bias row)",
                             None, bias.get("stamp"), str(wit.get("why") or "")))
        else:
            rows.append(_row("DXY bias", f"{st.replace('_', ' ')} — no direction", "STALE" if st == "STALE" else "UNKNOWN", "SignalMesh macro readings (the bot's bias row)", None, bias.get("stamp"),
                             str(bias.get("why") or "") + " — a stale or missing bias is not neutral"))
        rows.append(_row("DXY own bars", f"{own.get('state')} · {own.get('tf')} · {own.get('age_min')} min old", "AS SENT" if own.get("state") == "LIVE" else "STALE" if own.get("state") == "STALE" else "UNKNOWN",
                         "SignalMesh macro readings (its own stored bars)", own.get("tf"), own.get("newest_bar"), str(own.get("why") or "")))
    found = {}
    for i in ((yields or {}).get("contributions") or []) + ((yields or {}).get("missing") or []):
        if isinstance(i, dict) and "yield" in str(i.get("label")):
            found[str(i["label"])] = i
    # the NOMINAL 10-year yield (v2): the official daily figure SignalMesh stores. Its level is the macro readings' US10Y row,
    # its 4-week change the macro engine's own input. A daily official value is never live and is never called so.
    us10 = next((r for r in (macro or {}).get("rows") or [] if r.get("symbol") == "US10Y"), None) if (macro or {}).get("state") == "ANSWERED" else None
    off = (us10 or {}).get("official") or {}
    if isinstance(off.get("value"), (int, float)) and not isinstance(off.get("value"), bool):
        stale = str(off.get("freshness") or off.get("state") or "").upper() == "STALE"
        rows.append(_row("10y yield, level", f"{off['value']:.2f} {off.get('unit') or ''}".strip() + (f" · {off['freshness']}" if off.get("freshness") else ""),
                         "STALE" if stale else "AS SENT", "SignalMesh macro readings (official daily series)", "1d", off.get("as_of"),
                         "the official DAILY 10-year Treasury yield, a business day behind at best — not a live quote" + ("; too old to use" if stale else "")))
    else:
        rows.append(_row("10y yield, level", "NOT AVAILABLE", "NOT AVAILABLE", "SignalMesh macro readings", None, None,
                         "the macro readings carry no official 10-year value" if us10 is not None else "the macro readings could not be read, or hold no US10Y row"))
    nom = found.get("10y yield, 4-week change")
    if nom and isinstance(nom.get("value"), (int, float)):
        v = nom["value"]
        rows.append(_row("10y yield, 4-week change", f"{'RISING' if v > 0 else 'FALLING' if v < 0 else 'UNCHANGED'} {v:+.2f} pp", "AS SENT", "SignalMesh macro engine (official daily series)", "1d", nom.get("as_of"),
                         "the sign of the platform's own number over about four weeks of daily values"))
    else:
        rows.append(_row("10y yield, 4-week change", "NOT AVAILABLE", "NOT AVAILABLE", "SignalMesh macro engine", None, None,
                         str((nom or {}).get("note") or "the macro engine's answer carries no 10-year change")))
    # the DIRECTION of the nominal yield by v18's own rule, on the official daily values (yield-trend-v1). STALE has no direction.
    yt = yield_trend or {}
    if yt.get("state") == "MEASURED" and yt.get("word"):
        rows.append(_row("10y yield, direction (v18's rule)", f"{yt['word']} · {yt['value']:.2f} · EMA10 {yt['ema10']:.2f} · EMA20 {yt['ema20']:.2f}", "MEASURED",
                         "SignalMesh official daily yield history · " + str(yt.get("method_version")), "1d", yt.get("as_of"), str(yt.get("note") or "")))
    elif yt.get("state") == "STALE":
        rows.append(_row("10y yield, direction (v18's rule)", "STALE — no direction", "STALE", "SignalMesh official daily yield history", "1d", yt.get("as_of"), str(yt.get("note") or "")))
    else:
        rows.append(_row("10y yield, direction (v18's rule)", "NOT AVAILABLE", "NOT AVAILABLE", "SignalMesh official daily yield history", None, None,
                         str(yt.get("note") or "the official yield history was not read")))
    chg, lvl = found.get("10y REAL yield, 4-week change"), found.get("10y REAL yield, level vs 1y")
    if chg and isinstance(chg.get("value"), (int, float)):
        v = chg["value"]
        rows.append(_row("real 10y yield, 4-week change", f"{'RISING' if v > 0 else 'FALLING' if v < 0 else 'UNCHANGED'} {v:+.2f} pp", "AS SENT", "SignalMesh macro engine (official daily series)", "1d", chg.get("as_of"),
                         "a DAILY official figure, a business day behind at best — never live; the word is the sign of the platform's own number"))
    else:
        rows.append(_row("real 10y yield, 4-week change", "NOT AVAILABLE", "NOT AVAILABLE", "SignalMesh macro engine", None, None,
                         str((chg or {}).get("note") or "the macro engine's answer carries no real-yield change (not computed yet, or the series is missing)")))
    if lvl and isinstance(lvl.get("value"), (int, float)):
        rows.append(_row("real 10y yield, level", f"{lvl['value']:.2f} %", "AS SENT", "SignalMesh macro engine (official daily series)", "1d", lvl.get("as_of"), "the stored official value on its own date"))
    section(17, rows)

    # ---- 18 regime
    reg = (engine or {}).get("regime")
    section(18, [_row("regime", str(reg).upper(), "AS SENT", "SignalMesh engine snapshot (verbatim)", None, None,
                      f"SignalMesh's own word, not re-derived here; engine bias {str((engine or {}).get('bias') or 'unknown').upper()}") if reg else
                 _row("regime", "NOT AVAILABLE", "NOT AVAILABLE", "SignalMesh engine snapshot", None, None, "the snapshot names no regime, or could not be read")])

    # ---- 19 scenarios: the two closes that would change the structure
    rows = []
    for tf in DETAIL_TFS:
        s = smc_by_tf.get(tf)
        miss = _missing(tf, s)
        if miss:
            rows.append(miss)
            continue
        pend = _ext(s.get("pending") or [])
        up, dn = next((p for p in pend if p["dir"] == "bull"), None), next((p for p in pend if p["dir"] == "bear"), None)
        for name, need, inval in (("bullish", up, dn), ("bearish", dn, up)):
            if not need:
                rows.append(_row(f"{tf} {name}", "NOT AVAILABLE", "NOT AVAILABLE", "smc-v1", tf, None, f"no unbroken swing whose break would be {name}"))
                continue
            side, other = ("above", "below") if name == "bullish" else ("below", "above")
            rows.append(_row(f"{tf} {name}", f"a {tf} CLOSE {side} {P(need['level'])} = {name} {need['type']}"
                             + (f" · invalid on a {tf} close {other} {P(inval['level'])}" if inval else " · invalidation NOT AVAILABLE"), "POTENTIAL", "smc-v1 (unconfirmed breaks)", tf,
                             need["swing_time"], "a possibility, not a forecast: nothing has closed there; the time is the swing's own bar"))
    section(19, rows)

    # ---- 20 plans the existing studies already made
    rows, any_read = [], False
    for tf in PLAN_TFS:
        plans = plans_by_tf.get(tf)
        if plans is None:
            rows.append(_row(tf, "NOT AVAILABLE", "NOT AVAILABLE", "the terminal's plan studies", tf, None, f"the {tf} studies could not be read"))
            continue
        any_read = True
        if not plans:
            rows.append(_row(tf, "NONE OPEN", "UNKNOWN", "the terminal's plan studies", tf, None, "no study has an open plan on this timeframe — no entry is made up here"))
        for p in plans:
            entry = f"entry {P(p['entry'])}" if p.get("entry") is not None else f"entry zone {P(p['zone_low'])}–{P(p['zone_high'])}"
            rows.append(_row(f"{tf} {p['version']}", f"{p['word']} · {entry} · SL {P(p['sl'])} · TP1 {P(p['tp1'])} · TP2 {P(p['tp2'])} · {p['status']}", "HYPOTHETICAL", p["version"], tf, p.get("made_bar"),
                             f"{p['name']} — a HYPOTHETICAL ANALYSIS LEVEL from a study whose record is in the Forecast Journal; unproven until its sample says otherwise"))
    rows.append(_row("TP3", "NO SOURCE", "NO SOURCE", "—", None, None, "no study of the terminal makes a third target; none is invented"))
    if any_read:
        rows.append(_row("note", "no plan is made by this report", "MEASURED", VERSION, None, None, "a price touching an order block or a gap is not an entry; the rows above are plans existing studies made under their own rules"))
    section(20, rows)

    out = {"symbol": symbol, "rule": RULE, "method_version": VERSION, "kind": KIND, "as_of": now_iso, "decimals": decimals, "sections": sections,
           # whether the newest closed 15m bar is fresh is SignalMesh's own word, copied; a report on stale bars says so at its top
           "freshness": freshness or {"state": "UNKNOWN", "age_min": None, "note": "the 15m bars could not be read"},
           "states": {"CONFIRMED": "closed bars already did it", "POTENTIAL": "an unconfirmed possibility — nothing has happened yet", "MEASURED": "a plain reading of closed bars",
                      "AS SENT": "SignalMesh's own value, passed on", "HYPOTHETICAL": "a plan an existing study made; not a signal", "STALE": "too old to use",
                      "UNKNOWN": "the data does not say — not a direction and not neutral", "NOT AVAILABLE": "could not be read or measured", "NO SOURCE": "nothing in the system provides it"},
           "not_included": ["a score: the adviser weighs the report; its weights are, in its own words, not a validated model",
                            "TP3: no study makes a third target"] + ([] if has_quote else ["a live spread: no live bid / ask reached this page"]),
           # WHY the Terminal's recalculated v18 says WAIT, BUY or SELL on its last closed 15m bar (v18-explain-v1), passed on
           "levels": levels,
           "v18_why": v18_why or {"state": "NOT_AVAILABLE", "tf": "15m", "note": "the v18 explanation was not read"}}
    # ---- the same zones and structure AS NUMBERS (terminal-zones-v1): so that a reader can check a stop or a target against
    # them by arithmetic instead of trusting a sentence. Top is always the higher price. Nothing here is new: every number is one
    # the smc-v1 study already holds. Unlike sections 9 and 10 (the two nearest per side), ALL standing zones are listed, because a
    # stop can sit inside a zone that is not the nearest one. A timeframe that could not be read is in `not_read`, never empty by silence.
    zones, zstruct, not_read = [], [], []
    for tf in STRUCTURE_TFS:
        s = smc_by_tf.get(tf)
        if _missing(tf, s):
            zstruct.append({"tf": tf, "state": "NOT AVAILABLE", "external": None, "internal": None, "last_change": None})
            continue
        ext, internal = (s.get("trend") or {}).get("external"), (s.get("trend") or {}).get("internal")
        ev = max(_ext(s.get("structure") or []), key=lambda e: e["confirmed_at"], default=None)
        zstruct.append({"tf": tf, "state": "CONFIRMED" if ext is not None else "UNKNOWN", "external": _word(ext).lower() if ext is not None else None,
                        "internal": _word(internal).lower() if internal is not None else None,
                        "last_change": {"type": ev["type"], "dir": "up" if ev["dir"] == "bull" else "down", "level": round(float(ev["level"]), decimals),
                                        "at": _iso(ev["confirmed_at"])} if ev else None})
    for tf in DETAIL_TFS:
        s = smc_by_tf.get(tf)
        if _missing(tf, s):
            not_read.append(tf)
            continue
        last = s["last_close"]
        for kind, key, gone in (("OB", "order_blocks", "invalidated"), ("FVG", "fvg", "mitigated")):
            for x in s.get(key) or []:
                if x["status"] == gone:
                    continue
                lo, hi = sorted((float(x["low"]), float(x["high"])))
                z = {"kind": kind, "tf": tf, "dir": "bullish" if x["dir"] == "bull" else "bearish", "top": round(hi, decimals), "bottom": round(lo, decimals),
                     "status": x["status"], "created_at": _iso(x.get("confirmed_at")), "bar_at": _iso(x.get("time")),
                     "last_close": round(float(last), decimals), "_d": 0.0 if lo <= last <= hi else min(abs(last - lo), abs(last - hi))}
                if kind == "FVG":
                    z["filled_pct"] = x.get("filled_pct")
                zones.append(z)
    left_out = max(0, len(zones) - MAX_ZONES)
    zones = sorted(zones, key=lambda z: z["_d"])[:MAX_ZONES]
    for z in zones:
        del z["_d"]
    out["numbers"] = {"version": ZONES_VERSION, "as_of": now_iso, "symbol": symbol, "decimals": decimals,
                      "rule": "top is the higher price of a zone and bottom the lower; an order block is listed until it is invalidated, a gap until it is fully mitigated; "
                              "created_at is the close of the bar that confirmed it; a timeframe in not_read could not be read and is not empty",
                      "structure": zstruct, "zones": zones, "zones_left_out": left_out, "not_read": not_read}
    out["text"] = as_text(out)
    out["text_short"] = as_text(out, notes=False)        # the same rows without source and note: what goes with an Ask AI question
    return out


def _short_time(at, year: str) -> str:
    """2026-12-16T14:00:00+00:00 -> "12-16 14:00"; a date alone -> "12-14"; another year keeps its year. UTC, nothing rounded."""
    m = re.match(r"^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d))?", str(at or ""))
    if not m:
        return str(at or "")
    day = f"{m[2]}-{m[3]}" if m[1] == year else f"{m[1]}-{m[2]}-{m[3]}"
    return day + (f" {m[4]}:{m[5]}" if m[4] else "")


def _compact(rep: dict) -> str:
    """The SHORT text (what goes with an Ask AI question, where SignalMesh keeps 12,000 characters): every row of the report
    with its state, its value and its time — no source and no note. To fit, and for no other reason:
      * times are written short (month-day hour:minute, UTC, the year only when it is not the report's);
      * rows that follow each other with the same state and the same label share one line, each value with its own time;
      * the rows of a section that read NOT AVAILABLE share one line that names each of them.
    No row is left out and no number is changed. Found on the real feed on 16 Dec 2026: the first short text was 12,800 to
    13,200 characters for gold and silver, so its last lines were cut."""
    fr = rep.get("freshness") or {}
    year = str(rep.get("as_of") or "")[:4]
    T = lambda at: _short_time(at, year)                                        # noqa: E731
    lines = [f"EVIDENCE REPORT — {rep['symbol']} — read {str(rep['as_of'])[:16].replace('T', ' ')} UTC",
             "From closed bars. NOT a trading signal. Row: [STATE] what: value (when). Times are UTC, month-day hour:minute.",
             "CONFIRMED = closed bars already did it. POTENTIAL = unconfirmed possibility. UNKNOWN is not a direction and not neutral.",
             f"15m bars: {fr.get('state')}" + (f" · newest closed bar {fr['age_min']} min old" if fr.get("age_min") is not None else "") + (f" · {fr['note']}" if fr.get("note") else ""), ""]
    for s in rep["sections"]:
        lines.append(f"{s['n']}. {s['title']}")
        missing = [r["label"] for r in s["rows"] if r["state"] == "NOT AVAILABLE" and r["value"] == "NOT AVAILABLE"]
        told, prev = False, None
        for r in s["rows"]:
            if r["state"] == "NOT AVAILABLE" and r["value"] == "NOT AVAILABLE":
                if not told:
                    lines.append(" [NOT AVAILABLE] " + " · ".join(missing))
                    told, prev = True, None
                continue
            piece = str(r["value"]) + (f" ({T(r['at'])})" if r["at"] else "")
            if prev == (r["state"], r["label"]):
                lines[-1] += " | " + piece
            else:
                lines.append(f" [{r['state']}] {r['label']}: {piece}")
                prev = (r["state"], r["label"])
        lines.append("")
    w = rep.get("v18_why") or {}
    lines.append("V18 — the Terminal's recalculated Pine, " + (f"{w.get('tf')} bar {T(w.get('through_bar_utc')) or 'time not stated'}" if w.get("state") == "OK" else "NOT AVAILABLE")
                 + ". Not TradingView's alert, not a SignalMesh decision.")
    for ln in (w.get("lines") or []) if w.get("state") == "OK" else []:
        lines.append(" " + ln)
    if w.get("note"):
        lines.append(" note: " + str(w["note"]).strip())
    lines.append("")
    lines.append("Not in this report: " + "; ".join(rep["not_included"]) + ".")
    return "\n".join(lines)


def as_text(rep: dict, notes: bool = True) -> str:
    """The report as plain text. notes=True: for pasting to the adviser — every row with its time, source and note.
    notes=False: the short text for Ask AI (see _compact) — the same rows, written to fit."""
    if not notes:
        return _compact(rep)
    fr = rep.get("freshness") or {}
    lines = [f"EVIDENCE REPORT — {rep['symbol']} — read {rep['as_of']} (UTC)",
             "An analytical report from closed bars. NOT a trading signal. Every row: [STATE] what · when · where it comes from.",
             "CONFIRMED = closed bars already did it. POTENTIAL = unconfirmed possibility. UNKNOWN is not a direction and not neutral.",
             f"15m bars: {fr.get('state')}" + (f" · newest closed bar {fr['age_min']} min old" if fr.get("age_min") is not None else "") + (f" · {fr['note']}" if fr.get("note") else ""), ""]
    for s in rep["sections"]:
        lines.append(f"{s['n']}. {s['title']}")
        for r in s["rows"]:
            tail = " · ".join(x for x in ((r["at"] or "").replace("+00:00", "Z"), (r["source"] if r["source"] != "—" else "") if notes else "", r["note"] if notes else "") if x)
            lines.append(f"   [{r['state']}] {r['label']}: {r['value']}" + (f" — {tail}" if tail else ""))
        lines.append("")
    w = rep.get("v18_why") or {}
    lines.append("V18 — the Terminal's recalculated Pine, " + (f"{w.get('tf')} bar {str(w.get('through_bar_utc') or 'time not stated').replace('+00:00', 'Z')}" if w.get("state") == "OK" else "NOT AVAILABLE")
                 + ". Not TradingView's alert, not a SignalMesh decision.")
    for ln in (w.get("lines") or []) if w.get("state") == "OK" else []:
        lines.append("   " + ln)
    if w.get("note"):
        lines.append("   note: " + str(w["note"]).strip())
    lines.append("")
    lines.append("Not in this report: " + "; ".join(rep["not_included"]) + ".")
    return "\n".join(lines)
