"""macro-box-v1 — the macro readings as SignalMesh sends them (10 Dec 2026).

Platform 5.271, `GET /api/v1/macro/readings` (macro-readings-v1), asked by Shyam through the platform window on 9 Dec
2026: "draw the macro readings". For DXY, US10Y and VIX the platform sends THREE separate things:

    bias       the trend the bot posted, with its state: LIVE | STALE | NEVER_POSTED | NO_ROW (trend is null unless LIVE)
    official   a dated DAILY close from FRED (US10Y: DGS10 percent, VIX: VIXCLS index points; DXY has none)
    own_bars   the platform's own 15m bars of that symbol: LIVE | STALE | NONE
    witness    AGREE | DISAGREE | NOT_COMPARED — does a fresh bias stamp have bars arriving behind it

The terminal computes NOTHING here. This module only checks the shape and says NO ANSWER when there is none; the five
drawing rules the platform wrote live where the drawing is (web MacroReadings.tsx). DISPLAY ONLY: nothing reads it for
a decision."""
from __future__ import annotations

RULE = "macro-box-v1"
ASK_EVERY_S = 120.0          # a bias stamp and a 15m bar move slowly; a failed read is kept as long
PARTS = ("bias", "own_bars", "witness")       # every row must carry these three as objects; `official` may be null (DXY)


def no_answer(asked_at: str, why: str) -> dict:
    return {"rule": RULE, "state": "NO_ANSWER", "why": why, "asked_at": asked_at, "ask_every_s": ASK_EVERY_S,
            "platform_rule": None, "platform_as_of": None, "authority": "", "bias_live": None, "bias_of": None, "rows": []}


def view(payload: dict | None, asked_at: str) -> dict:
    """SignalMesh's rows, untouched. A row that is not in the expected shape is left out and counted — never repaired."""
    if not isinstance(payload, dict) or not isinstance(payload.get("rows"), list):
        return no_answer(asked_at, "SignalMesh's answer carries no list of rows")
    rows, bad = [], 0
    for r in payload["rows"]:
        ok = (isinstance(r, dict) and isinstance(r.get("symbol"), str) and all(isinstance(r.get(p), dict) for p in PARTS)
              and (r.get("official") is None or isinstance(r.get("official"), dict)))
        if ok:
            rows.append(r)
        else:
            bad += 1
    if not rows:
        return no_answer(asked_at, "SignalMesh's answer holds no row in the shape this terminal knows")
    return {"rule": RULE, "state": "ANSWERED", "why": (f"{bad} row(s) were not in the known shape and are not shown" if bad else ""),
            "asked_at": asked_at, "ask_every_s": ASK_EVERY_S, "platform_rule": payload.get("rule"), "platform_as_of": payload.get("as_of"),
            "authority": str(payload.get("authority") or ""), "bias_live": payload.get("bias_live"), "bias_of": payload.get("bias_of"), "rows": rows}
