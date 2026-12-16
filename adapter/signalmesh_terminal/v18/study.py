"""V18 FIRE STUDY (v18-fire-study-v1) — what the Terminal's recorded v18 fires did, cut by the conditions each fire carried.

Shyam, 15 Dec 2026: "Investigate why V18 Pullback and Smart Scalp have negative or weak live average R", "Compare V18.12
against V18.13 using identical symbols, timeframes and evaluation rules", "Identify which conditions produce losing
trades: trend, HTF alignment, RSI, volume, zone, session and DXY."

It reads the Forecast Journal only — the fires the recorder wrote and what closed bars later did to them (score-v1). The
conditions are the ones the Pine's own alert carried on that bar (`detail.alert`); nothing is recalculated.

Laws kept here (Evidence Law, Evidence Authority, Quant Lab Law):
  * A SPLIT SAMPLE IS A SMALLER SAMPLE. Every cell prints its n. Under 20 finished it reads LUCK, under 100 FEW. A
    condition whose cells cannot be compared reads CANNOT SEPARATE — a first-class result, not a failure;
  * it NAMES NO WINNER and proposes no rule. It prints tables; a person reads them;
  * LIVE and BACKFILL are never pooled, v18.12 and v18.13 are never pooled;
  * this population is the Terminal's recalculated Pine on SignalMesh's bars, scored by score-v1. It is NOT v18's real
    trades. A cell here may PROPOSE a question; only v18's own filled trades may justify a change;
  * a condition the alert does not carry reads NOT RECORDED (volume), never a guess.
"""
from __future__ import annotations

import json

from ..journal import JUDGE_FROM, LUCK_BELOW, TERMINAL

VERSION = "v18-fire-study-v1"
RULE = ("v18-fire-study-v1: the recorded v18 fires and their score-v1 outcomes, cut by the conditions each alert carried. Every cell "
        "prints its n; under 20 finished = LUCK, under 100 = FEW; LIVE and BACKFILL, v18.12 and v18.13 are never pooled. "
        "Names no winner, proposes no rule. The Terminal's recalculation — not v18's real trades.")
MODULES = {"v18.12": {"PULLBACK": "v18-pullback", "SMART_SCALP": "v18-smart-scalp"},
           "v18.13": {"PULLBACK": "v1813-pullback", "SMART_SCALP": "v1813-smart-scalp"}}
NOT_RECORDED = {"volume": "the Pine's alert carries no volume field: whether volume was above its average on the fire bar is not in the record"}


def _alert(row: dict) -> dict:
    try:
        a = json.loads((row.get("detail") or {}).get("alert") or "{}")
        return a if isinstance(a, dict) else {}
    except ValueError:
        return {}


def _bucket_rsi(v) -> str | None:
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return None
    return "below 40" if v < 40 else "40 to 60" if v <= 60 else "above 60"


def _bucket_score(v) -> str | None:
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return None
    return "6 or less" if v <= 6 else "7 or 8" if v <= 8 else "9 or 10"


def conditions(row: dict) -> dict[str, str | None]:
    """The conditions of one fire, as its own alert carried them. None = the alert has no such field (NOT RECORDED)."""
    a = _alert(row)
    side = "BUY" if row["direction"] == "LONG" else "SELL"
    trend = str(a.get("trend") or "").upper()
    with_trend = None if trend not in ("UP", "DOWN", "NONE") else "no 15m trend" if trend == "NONE" else \
        "with the 15m trend" if (trend == "UP") == (side == "BUY") else "against the 15m trend"
    dxy = str(a.get("dxy_dir") or "").upper()
    dxy_w = None if not dxy else "DXY not available" if "N/A" in dxy else "DXY rising" if "RISING" in dxy else "DXY falling" if "FALLING" in dxy else "DXY neutral"
    return {
        "side": side,
        "trend": with_trend,
        "HTF alignment": None if not isinstance(a.get("htf_align"), bool) else "aligned" if a["htf_align"] else "not aligned",
        "session": str(a["session"]).upper() if a.get("session") else None,
        "zone": str(a["zone"]).upper() if a.get("zone") else None,
        "RSI": _bucket_rsi(a.get("rsi")),
        "DXY": dxy_w,
        "grade": str(a["grade"]) if a.get("grade") else None,
        "score": _bucket_score(a.get("score")),
        "instrument": row["symbol"],
    }


def _blank() -> dict:
    return {"recorded": 0, "open": 0, "never_entered": 0, "finished": 0, "tp1": 0, "sl_before_tp1": 0, "r_n": 0, "r_total": 0.0}


def _add(cell: dict, row: dict) -> None:
    names = {o["event"] for o in row.get("outcomes") or []}
    cell["recorded"] += 1
    if not names & set(TERMINAL):
        cell["open"] += 1
    elif "ENTRY" not in names:
        cell["never_entered"] += 1
    else:
        cell["finished"] += 1
        cell["tp1"] += "TP1" in names
        cell["sl_before_tp1"] += "SL" in names and "TP1" not in names
        if row.get("r_multiple") is not None:
            cell["r_n"] += 1
            cell["r_total"] += row["r_multiple"]


def _close(cell: dict) -> dict:
    n = cell["finished"]
    return {**cell, "r_total": round(cell["r_total"], 2),
            "tp1_pct": round(100.0 * cell["tp1"] / n, 1) if n else None, "sl_pct": round(100.0 * cell["sl_before_tp1"] / n, 1) if n else None,
            "avg_r": round(cell["r_total"] / cell["r_n"], 2) if cell["r_n"] else None,
            "sample": "LUCK" if n < LUCK_BELOW else "FEW" if n < JUDGE_FROM else "OK"}


def _verdict(cells: dict[str, dict]) -> str:
    """Whether a condition's cells can be compared at all — a word about the SAMPLE, never about which cell is better."""
    real = [c for k, c in cells.items() if k != "NOT RECORDED"]
    enough = [c for c in real if c["finished"] >= LUCK_BELOW]
    if len(real) < 2:
        return "ONE VALUE ONLY — nothing to compare"
    if len(enough) < 2:
        return f"CANNOT SEPARATE — fewer than two cells have {LUCK_BELOW} finished"
    if all(c["finished"] < JUDGE_FROM for c in enough):
        return f"FEW — cells can be read, none has {JUDGE_FROM}; a note, not a finding"
    return "READABLE — compare the cells that have their n; smaller ones stay LUCK / FEW"


def _table(rows: list[dict]) -> dict:
    total = _blank()
    by: dict[str, dict[str, dict]] = {}
    for r in rows:
        _add(total, r)
        for cond, val in conditions(r).items():
            _add(by.setdefault(cond, {}).setdefault(val if val is not None else "NOT RECORDED", _blank()), r)
    out = {"total": _close(total), "by": {}}
    for cond, cells in by.items():
        closed = {k: _close(c) for k, c in sorted(cells.items())}
        if set(closed) == {"NOT RECORDED"}:
            out["by"][cond] = {"verdict": "NOT RECORDED — this kind of alert does not carry it", "cells": {}}
        else:
            out["by"][cond] = {"verdict": _verdict(closed), "cells": closed}
    return out


def _pair(a_rows: list[dict], b_rows: list[dict]) -> dict:
    """v18.12 against v18.13 on IDENTICAL fires: same instrument, timeframe, bar and side. The rest is listed apart."""
    key = lambda r: (r["symbol"], r["timeframe"], r["made_bar"], r["direction"])   # noqa: E731
    A, B = {key(r): r for r in a_rows}, {key(r): r for r in b_rows}
    both = sorted(set(A) & set(B))

    def tot(rows):
        c = _blank()
        for r in rows:
            _add(c, r)
        return _close(c)
    same_result = sum(1 for k in both if A[k].get("result") == B[k].get("result"))
    return {"both": len(both), "same_result_on_both": same_result,
            "v18.12_on_the_fires_both_made": tot([A[k] for k in both]), "v18.13_on_the_fires_both_made": tot([B[k] for k in both]),
            "only_v18.12": tot([A[k] for k in sorted(set(A) - set(B))]), "only_v18.13": tot([B[k] for k in sorted(set(B) - set(A))]),
            "note": "the fires both engines made are the same market moments; only the 'only' rows are a difference between the engines"}


def build(rows_by_module: dict[str, list[dict]], now_iso: str) -> dict:
    """rows_by_module: the journal's forecasts of each v18 module (dressed with outcomes). A module with no rows is said, not skipped."""
    tables, pairs = {}, {}
    for kind in ("PULLBACK", "SMART_SCALP"):
        for eng in ("v18.12", "v18.13"):
            rows = rows_by_module.get(MODULES[eng][kind]) or []
            for origin in ("LIVE", "BACKFILL"):
                tables[f"{kind} · {eng} · {origin}"] = _table([r for r in rows if r["origin"] == origin])
        for origin in ("LIVE", "BACKFILL"):
            a = [r for r in rows_by_module.get(MODULES["v18.12"][kind]) or [] if r["origin"] == origin]
            b = [r for r in rows_by_module.get(MODULES["v18.13"][kind]) or [] if r["origin"] == origin]
            pairs[f"{kind} · {origin}"] = _pair(a, b)
    out = {"method_version": VERSION, "rule": RULE, "as_of": now_iso, "sample_rule": {"luck_below": LUCK_BELOW, "judge_from": JUDGE_FROM},
           "tables": tables, "v18.12_against_v18.13": pairs, "not_recorded": NOT_RECORDED,
           "authority": ("the Terminal's recalculated Pine on SignalMesh's closed bars, scored by score-v1 — not v18's real trades. "
                         "A cell may propose a question; only v18's own filled trades may justify a rule change.")}
    out["text"] = as_text(out)
    return out


def _line(name: str, c: dict) -> str:
    pc = lambda v: f"{v:5.1f}" if v is not None else "    -"       # noqa: E731
    return "    %-34s %5d %5d %5d %5d %s %s %6s  %s" % (name[:34], c["recorded"], c["open"], c["never_entered"], c["finished"], pc(c["tp1_pct"]), pc(c["sl_pct"]),
                                                       ("%+.2f" % c["avg_r"]) if c["avg_r"] is not None else "-", "" if c["sample"] == "OK" else c["sample"])


def as_text(st: dict) -> str:
    head = "    %-34s %5s %5s %5s %5s %5s %5s %6s" % ("", "made", "open", "noent", "done", "TP1%", "SL%", "avg R")
    L = [f"V18 FIRE STUDY — read {st['as_of']} (UTC) · {st['method_version']}", st["authority"],
         f"under {st['sample_rule']['luck_below']} finished = LUCK · under {st['sample_rule']['judge_from']} = FEW. No cell is a finding by itself.", ""]
    for name, t in st["tables"].items():
        L.append(f"=== {name}")
        if not t["total"]["recorded"]:
            L.append("    no fire recorded")
            continue
        L.append(head)
        L.append(_line("ALL", t["total"]))
        for cond, d in t["by"].items():
            L.append(f"  by {cond}: {d['verdict']}")
            for k, c in d["cells"].items():
                L.append(_line(k, c))
    L.append("")
    L.append("=== v18.12 against v18.13 on identical fires (same instrument, timeframe, bar and side)")
    for name, p in st["v18.12_against_v18.13"].items():
        L.append(f"  {name}: {p['both']} fires made by both · the same result on {p['same_result_on_both']} of them")
        L.append(head)
        for k in ("v18.12_on_the_fires_both_made", "v18.13_on_the_fires_both_made", "only_v18.12", "only_v18.13"):
            L.append(_line(k.replace("_", " "), p[k]))
    L.append("")
    for k, v in st["not_recorded"].items():
        L.append(f"NOT RECORDED — {k}: {v}")
    return "\n".join(L)
