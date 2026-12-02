"""FIBONACCI EXTENSION PLAN (fib-plan-v1) — an entry, a stop and two targets for the A-B-C the Fibonacci study draws.

Asked for by Shyam (2026-12-02): "Fib indicators do not show entry, sl, tp". The Fibonacci extension study
(studies.fib_extension, pattern-studies-v1) found A-B-C on confirmed swing pivots, drew six extension levels and an
invalidation line at C, and stopped there. Every other plan-drawing study names an entry, a stop and two targets. This is
that plan, as a NEW versioned function beside the study: fib_extension's own output is not changed by a single key.

THE RULE (terminal's own; unproven; every number is a constant of the study or of zigzag-v2 — nothing is tuned here)
  * A plan is made at the close of the bar that CONFIRMS pivot C (FIB_L bars after C) when the three newest alternating
    pivots are an A-B-C the study accepts (C a pullback that holds inside A-B). Direction = the A->B leg.
    One plan per A-B-C. A later A-B-C makes its own plan; nothing earlier is touched.
  * ENTRY: a STOP order at B — the continuation is confirmed when price trades back through the end of the first leg.
  * STOP LOSS: C, the study's own invalidation level. Before the fill a CLOSE beyond C cancels the plan (INVALIDATED);
    after the fill a TOUCH of C is the stop.
  * TP1 = C + 1.0 x leg (the measured move). TP2 = C + 1.618 x leg. Both are levels the study already draws.
  * When a bar after C, up to and including the confirming bar, has ALREADY traded at or through B, the entry is behind
    price: the plan reads "ENTRY ALREADY PASSED — not recorded", is drawn faded and is never journalled.
  * EXPIRY: zigzag-v2's HORIZON (imported from zigzag.py, not a new number) bars after the confirming bar; an unfilled plan
    then reads EXPIRED, a filled one without a final result too (the journal's one horizon per forecast).
  * The outcome is score-v1's (journal.score), on the chart and in the journal alike: the entry is filled by the first
    later closed bar whose range holds B; the stop is taken first when one bar touches both; TP2 implies TP1.

NO REPAINT, AND NOT A FUNCTION OF WHERE THE LOADED WINDOW STARTS
  * A plan made at bar j reads bars 0..j only (pivots confirmed by j, the bars from C to j).
  * The alternating pivot list is built from the first loaded bar, so its OLDEST entry can differ between two windows:
    the whole series may have kept an earlier, more extreme pivot of the same kind where a later window starts with a
    lesser one (this is why studies.fib_extension's first sets in a window can differ from another window's — it is
    pattern-studies-v1 and is left as it is). From the SECOND entry the window made itself on, the list is the same in
    every window: both lists end in the same kind (the kind of the newest pivot), so the next pivot of the other kind is
    appended to both, and everything after an append depends only on that tail. A plan is therefore `settled` — and only
    then recordable — when A, B and C are all entries the window appended after its first one. audit.fib_plan_audit
    checks it on prefixes and on sliding 500-bar windows.
  * A plan needs C strictly between A and B. The study's test is a distance, so it can accept a set whose B lies on the
    wrong side of A or whose C lies beyond B (pivots across a gap); such a set has no level order and gets no plan.
  * Unlike fib_extension, the plan never falls back to "the three pivots before" when the newest pivot went beyond A: a
    plan belongs to the bar that confirms its own C, and that fallback set is confirmed by a different pivot.

Display-only, no order, an input to nothing. Every level is a HYPOTHETICAL ANALYSIS LEVEL.
"""
from __future__ import annotations

from .journal import TF_SECONDS, ForecastRefused, score, validate
from .studies import FIB_L, JOURNAL_TFS, LEVEL_LABEL, MIN_BARS, TF_SEC, _add, _by_confirmation
from .zigzag import HORIZON          # the zigzag pullback plan's horizon, reused on purpose: no new number

VERSION = "fib-plan-v1"
MODULE = "fib-plan"
TP1_RATIO, TP2_RATIO = 1.0, 1.618    # two of studies.FIB_RATIOS
PASSED = "ENTRY ALREADY PASSED — not recorded"
UNPROVEN = "unproven — judged only on its own recorded live rows; under 20 is luck, about 100 to judge"

METHODOLOGY = {
    "fibonacci_plan": f"terminal's own ({VERSION}), {UNPROVEN}. Made at the close of the bar that confirms pivot C ({FIB_L} bars after C) when the three newest "
                      "confirmed pivots are an A-B-C whose C is a pullback that holds inside A-B (C strictly between A and B). BUY when the A-B leg is up, SELL when it is down; one plan per A-B-C. "
                      "ENTRY = a STOP order at B (the end of the first leg): filled by the first later closed bar whose range holds B. STOP LOSS = C: before the fill a "
                      "CLOSE beyond C cancels the plan (INVALIDATED), after the fill a touch of C is the stop. "
                      f"TP1 = C + {TP1_RATIO:g} x leg (the measured move), TP2 = C + {TP2_RATIO:g} x leg. "
                      f"If price already traded at or through B between C and the close of the confirming bar, the plan reads '{PASSED}'. "
                      f"The entry must be reached within {HORIZON} bars (the zigzag pullback plan's horizon), else EXPIRED; that horizon also ends a filled plan with no result. "
                      "After the fill the result is score-v1's: the stop first when one bar touches both, TP2 implies TP1. "
                      "A bar that opens beyond B without trading at it does not fill (score-v1 fills only when a bar's range holds the entry)",
    "fibonacci_plan_no_repaint": "a plan uses only bars closed when it is made. It is recorded only when A, B and C are pivots the loaded window appended to its "
                                 "alternating list after the list's first entry: from there the list is the same wherever the window starts. Checked on prefixes and "
                                 "sliding 500-bar windows",
    "fibonacci_plan_journal": f"recorded in the Forecast Journal on {', '.join(JOURNAL_TFS)} (module {MODULE}, method {VERSION}) at the confirming bar, entry at B, "
                              "scored by score-v1 from later closed bars; LIVE and BACKFILL rows are kept apart. An already-passed or unsettled plan is never recorded. "
                              "Confidence UNKNOWN until 20 have finished",
}


def plans(b: list[dict], step: int) -> list[dict]:
    """Every plan in the loaded bars, in the order of the bar that made it. A plan at bar j reads bars 0..j only."""
    if len(b) < MIN_BARS:
        return []
    conf = _by_confirmation(b, FIB_L)
    piv: list[dict] = []
    appended = 0                                # entries ever appended to the alternating list (a replacement keeps its slot)
    out: list[dict] = []
    for j in range(len(b)):
        chg = 0
        for p in conf.get(j, []):
            r = _add(piv, p, 4)
            appended += r == 2
            chg = max(chg, r)
        if not chg or len(piv) < 3:
            continue
        A, B, C = piv[-3:]
        leg = B["price"] - A["price"]
        up = A["kind"] == "L"
        # C must lie strictly BETWEEN A and B, on the side the leg came from. The study's own test is a distance
        # (|B - C| < |B - A|), which also lets through a high pivot printed BELOW the low before it, or a C beyond B (a gap):
        # sets with no entry / stop / target order at all. Those get no plan.
        if C["ci"] != j or not ((A["price"] < C["price"] < B["price"]) if up else (A["price"] > C["price"] > B["price"])):
            continue
        entry, sl = B["price"], C["price"]
        tp1, tp2 = C["price"] + TP1_RATIO * leg, C["price"] + TP2_RATIO * leg
        since = b[C["i"] + 1:j + 1]
        passed = any((k["h"] >= entry) if up else (k["l"] <= entry) for k in since)
        risk = abs(entry - sl)
        settled = appended >= 4                 # A, B and C are the window's 2nd entry or later
        out.append({"side": "LONG" if up else "SHORT", "word": "BUY STOP" if up else "SELL STOP",
                    "name": f"FIB EXT {'BUY' if up else 'SELL'} STOP at B · targets {TP1_RATIO:g} / {TP2_RATIO:g}",
                    "entry": entry, "sl": sl, "tp1": tp1, "tp2": tp2,
                    "rr1": round(abs(tp1 - entry) / risk, 2) if risk else None, "rr2": round(abs(tp2 - entry) / risk, 2) if risk else None,
                    "a": {"price": A["price"], "time": b[A["i"]]["t"]}, "b": {"price": B["price"], "time": b[B["i"]]["t"]}, "c": {"price": C["price"], "time": b[C["i"]]["t"]},
                    "leg": abs(leg), "retrace_pct": round(abs(B["price"] - C["price"]) / abs(leg) * 100, 1),
                    "made_bar": b[j]["t"], "confirmed_at": b[j]["t"] + step, "lag_bars": j - C["i"], "close_at_made": b[j]["c"],
                    "horizon_bars": HORIZON, "expires_time": b[j]["t"] + HORIZON * step,
                    "passed": passed, "settled": settled, "recordable": settled and not passed, "level_label": LEVEL_LABEL})
    return out


def _forecast(x: dict) -> dict:
    return {"direction": x["side"], "pattern": x["name"], "status": "confirmed", "entry_mode": "zone",
            "entry_low": x["entry"], "entry_high": x["entry"], "sl": x["sl"], "invalidation": x["sl"], "tp1": x["tp1"], "tp2": x["tp2"],
            "horizon_bars": x["horizon_bars"], "made_bar": x["made_bar"], "made_price": x["close_at_made"],
            "detail": {"a": x["a"], "b": x["b"], "c": x["c"], "retrace_pct": x["retrace_pct"], "lag_bars": x["lag_bars"], "order": x["word"],
                       "rule": "entry stop at B, stop at C, targets C + 1.0 and 1.618 x (B - A)"}}


def _status(names: list[str]) -> str:
    s = set(names)
    if "INVALIDATED" in s:
        return "INVALIDATED before entry"
    if "ENTRY" not in s:
        return "EXPIRED — entry never reached" if "EXPIRED" in s else "WAITING FOR ENTRY"
    if "TP2" in s:
        return "TP2 HIT"
    if "SL" in s:
        return "TP1 HIT, THEN SL" if "TP1" in s else "SL HIT"
    if "EXPIRED" in s:
        return "TP1 HIT, THEN EXPIRED" if "TP1" in s else "EXPIRED after entry"
    return "TP1 HIT · open for TP2" if "TP1" in s else "ENTERED · open"


def block(symbol: str, tf: str, b: list[dict]) -> dict:
    """What is APPENDED to the `fib` block of GET /studies: every plan in the loaded bars with its score-v1 status on them."""
    step = TF_SEC.get(tf, 900)
    rows = []
    at = {k["t"]: n for n, k in enumerate(b)}
    for x in plans(b, step):
        events: list[dict] = []
        status = PASSED
        if not x["passed"]:
            status = "WAITING FOR ENTRY"
            if tf in TF_SECONDS:
                try:
                    f = validate({**_forecast(x), "symbol": symbol or "X", "timeframe": tf, "module": MODULE, "method_version": VERSION})
                    events = score(f, b[at[x["made_bar"]]:])
                    status = _status([e["event"] for e in events])
                except ForecastRefused as exc:
                    status = f"NOT VALID ({exc})"
        names = [e["event"] for e in events]
        rows.append({**x, "status": status, "done": x["passed"] or any(n in ("TP2", "SL", "EXPIRED", "INVALIDATED") for n in names),
                     "events": [{"event": e["event"], "bar": e["bar"], "price": e["price"]} for e in events]})
    return {"plans": rows, "method_version": VERSION, "plan_module": MODULE, "plan_recorded_on": list(JOURNAL_TFS), "plan_recorded_here": tf in JOURNAL_TFS,
            "plan_note": UNPROVEN, "plan_horizon_bars": HORIZON}


class FibPlanModule:
    """Journal module: every settled Fibonacci plan whose entry was still ahead, recorded on the bar that confirmed its C."""
    name = MODULE
    method_version = VERSION
    timeframes = JOURNAL_TFS

    def forecasts(self, symbol: str, timeframe: str, bars: list[dict], get=None) -> list[dict]:
        return [_forecast(x) for x in plans(bars, TF_SEC.get(timeframe, 900)) if x["recordable"]]
