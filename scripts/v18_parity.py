#!/usr/bin/env python3
"""v18 PARITY — do the terminal's recalculated v18 fires match the fires the REAL Pine sent?

The terminal's fires: GET {TERM_URL}/api/terminal/v18/signals (the append-only record).
The Pine's fires:     GET {SM_URL}/api/v1/signals?door=brain&system=v18 (SignalMesh's read-only mirror of
                      what the brain received; newest 200 at most). Only rows whose sender is the TradingView
                      Pine are kept: the session caller (ids SC-), the MT5 EA and v7 are other calculators and
                      are never a Pine fire. Which rule kept them is printed (`pine rows:` line).

ONE FIRE = ARM + ID + SYMBOL. A Pine id holds no symbol: GOLD and SILVER firing on one bar carry the same
`PB-SELL-<bar time>`. A terminal fire is therefore paired only with a row of the SAME SYMBOL — by the id the
sender wrote (`sent_signal_id`; SignalMesh's own row key `signal_id` differs when an id is shared) and, when
no id pairs, by direction and the row being created within WINDOW_S seconds after the fire's bar CLOSE. An id
is never paired across symbols. (Before 2.29.0 the id alone decided, over every symbol and every sender: those
counts were not usable.)
For every match, entry / sl / tp1 / tp2 / rr / grade are compared; any difference is printed with
both values.

Verdicts per row: MATCH · DIFFERS (same fire, a field differs) · ONLY_TERMINAL · ONLY_PINE.
Only the period both sides cover is judged (from the newest of the two oldest rows). Rows recorded
as BACKFILL are compared too but counted separately — LIVE and BACKFILL are never pooled.

What this cannot see: Pine fires that never reached SignalMesh; and whether an old SignalMesh row still
shows the symbol it was born with — rows stored before SignalMesh kept one row per arm + id + symbol could be
overwritten by another symbol's post of the same id (its identity-v1 note), so a judged period that reaches
back before that release is said on screen and its ONLY_* rows are not evidence. Sample-size words follow the
Evidence Law: under 20 compared fires is LUCK, about 100 to judge.

Read-only: GET only, on both sides. Exit 1 when any DIFFERS / ONLY_* row exists.

Usage (on the box):
  SM_URL=http://app:8000 SM_KEY=bb_... TERM_URL=http://127.0.0.1:8090 python3 scripts/v18_parity.py [SYMBOL ...]
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

SM = os.environ.get("SM_URL", "http://127.0.0.1:8000").rstrip("/")
KEY = os.environ.get("SM_KEY", "")
TERM = os.environ.get("TERM_URL", "http://127.0.0.1:8090").rstrip("/")
WINDOW_S = int(os.environ.get("WINDOW_S", "180"))
TOL = float(os.environ.get("PRICE_TOL", "0"))        # 0 = exact (as the Pine prints, 4 decimals)
SYMBOLS = {s.upper() for s in sys.argv[1:]}
FIELDS = ("entry", "sl", "tp1", "tp2", "rr", "grade")


def get(url: str, headers: dict):
    req = urllib.request.Request(url, headers={"Accept": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=30) as r:   # noqa: S310 — operator-given URLs
        return json.loads(r.read().decode())


def ts(s: str) -> float:
    d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def word(n: int) -> str:
    return "LUCK (n<20)" if n < 20 else "SMALL SAMPLE (20-99)" if n < 100 else "JUDGEABLE (n>=100)"


PINE_SENDER = "TradingView Pine v18"


def pine_only(rows: list[dict]) -> tuple[list[dict], str]:
    """The rows of the TradingView Pine, and the rule that kept them (printed, never silent).
    SignalMesh names the sender on each row since its brain-door release; an older one does not, and then the
    only thing that can be said is `system == v18` minus the session caller's `SC-` ids."""
    v18 = [r for r in rows if str(r.get("system", "")).lower() == "v18"]
    if rows and all("sender" in r and "door" in r for r in rows):
        kept = [r for r in v18 if r.get("door") == "BRAIN" and str(r.get("sender", "")).startswith(PINE_SENDER)]
        return kept, f"door BRAIN and sender '{PINE_SENDER}' as SignalMesh names them ({len(kept)} of {len(rows)} rows)"
    kept = [r for r in v18 if not str(r.get("sent_signal_id") or r.get("signal_id") or "").startswith("SC-")]
    return kept, f"SignalMesh names no sender on these rows: kept system v18 without SC- ids ({len(kept)} of {len(rows)} rows) — weaker"


def sent_id(row: dict) -> str:
    """The id the SENDER wrote. `signal_id` is SignalMesh's row key and carries `~arm~SYMBOL` when an id is shared."""
    return str(row.get("sent_signal_id") or row.get("signal_id") or "")


def partner(fire: dict, prows: list[dict], used: set[int], window_s: int) -> tuple[int | None, str]:
    """Index of the SignalMesh row that is this terminal fire, and how it was found (ID / TIME). Same symbol always."""
    sym, fid = fire["symbol"].upper(), str(fire["payload"].get("signal_id") or "")
    same = [(i, s) for i, s in enumerate(prows) if i not in used and str(s.get("symbol", "")).upper() == sym]
    k = next((i for i, s in same if fid and sent_id(s) == fid), None)
    if k is not None:
        return k, "ID"
    k = next((i for i, s in same if str(s.get("direction", "")).upper() == fire["direction"]
              and 0 <= ts(s["created_at"]) - fire["bar_close"] <= window_s), None)
    return k, "TIME" if k is not None else ""


def main() -> int:
    term = get(f"{TERM}/api/terminal/v18/signals?limit=5000", {"X-Terminal-Key": KEY})
    if term.get("state") != "OK":
        print(f"NOT RUNNABLE: terminal store {term.get('state')}: {term.get('note', '')}")
        return 1
    pine = get(f"{SM}/api/v1/signals?{urllib.parse.urlencode({'door': 'brain', 'system': 'v18', 'limit': 200})}", {"Authorization": f"Bearer {KEY}"})
    pine, kept_by = pine_only(pine)
    print(f"pine rows: {kept_by}")
    if pine and not any("sent_signal_id" in r for r in pine):
        print("NOTE: SignalMesh does not say `sent_signal_id` — it still keeps one row per id, so a row can show another symbol's post")
    trows = [r for r in term["rows"] if r["type"] in ("PULLBACK", "SMART_SCALP") and (not SYMBOLS or r["symbol"] in SYMBOLS)]
    prows = [r for r in pine if (not SYMBOLS or str(r.get("symbol", "")).upper() in SYMBOLS)
             and str(r.get("direction", "")).upper() in ("BUY", "SELL")]
    if not trows or not prows:
        print(f"NOT RUNNABLE: terminal fires {len(trows)}, SignalMesh signals {len(prows)}")
        return 1
    start = max(min(r["bar_close"] for r in trows), min(ts(r["created_at"]) for r in prows))
    trows = [r for r in trows if r["bar_close"] >= start]
    prows = [r for r in prows if ts(r["created_at"]) >= start]
    print(f"period judged: from {datetime.fromtimestamp(start, timezone.utc):%Y-%m-%d %H:%M} UTC · "
          f"terminal {len(trows)} fires · SignalMesh {len(prows)} signals · window {WINDOW_S}s")
    used: set[int] = set()
    tally = {"LIVE": {}, "BACKFILL": {}}
    bad = by_time = 0
    shared = sum(1 for s in prows if s.get("shared_id"))
    if shared:
        print(f"{shared} SignalMesh rows carry an id shared with another symbol or arm — each is paired by its own symbol")
    for r in sorted(trows, key=lambda x: x["bar_close"]):
        p = r["payload"]
        k, how = partner(r, prows, used, WINDOW_S)
        by_time += how == "TIME"
        if k is None:
            verdict, note = "ONLY_TERMINAL", ""
        else:
            used.add(k)
            s = prows[k]
            diffs = []
            for f in FIELDS:
                a, b = p.get(f), s.get(f)
                same = (a == b) if f == "grade" or a is None or b is None else abs(float(a) - float(b)) <= TOL
                if not same:
                    diffs.append(f"{f} terminal={a} pine={b}")
            verdict, note = ("MATCH", "") if not diffs else ("DIFFERS", "; ".join(diffs))
            if how == "TIME":
                note = (note + "; " if note else "") + f"paired by time, ids differ: terminal={p.get('signal_id')} pine={sent_id(s)}"
        tally[r["mode"]][verdict] = tally[r["mode"]].get(verdict, 0) + 1
        bad += verdict != "MATCH"
        print(f"{verdict:14} {r['mode']:8} {r['symbol']:7} {r['type']:11} {r['direction']:4} bar {r['bar_time_utc']}  {note}")
    for i, s in enumerate(prows):
        if i not in used:
            bad += 1
            print(f"{'ONLY_PINE':14} {'':8} {s.get('symbol', ''):7} {'':11} {s.get('direction', ''):4} at  {s['created_at']}  "
                  f"signal_id={sent_id(s)} system={s.get('system')}")
    if by_time:
        print(f"{by_time} pairs were found by symbol + direction + time, not by id — the two ids differ and each line above says both")
    for mode, t in tally.items():
        n = sum(t.values())
        if n:
            print(f"{mode}: {t} — {word(n)}")
    print("PASS" if bad == 0 else f"FAIL: {bad} rows differ or have no partner")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
