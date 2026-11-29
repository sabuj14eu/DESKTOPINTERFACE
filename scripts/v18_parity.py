#!/usr/bin/env python3
"""v18 PARITY — do the terminal's recalculated v18 fires match the fires the REAL Pine sent?

The terminal's fires: GET {TERM_URL}/api/terminal/v18/signals (the append-only record).
The Pine's fires:     GET {SM_URL}/api/v1/signals (SignalMesh's read-only mirror of what the brain
                      received from TradingView; newest 200 at most).

Matching: same symbol, same direction, and the SignalMesh row created within WINDOW_S seconds after
the terminal fire's bar CLOSE (a live alert fires at the close). An exact signal_id match is used
first when SignalMesh carries the Pine's id (OPEN_ITEMS: the brain may mint its own ids instead).
For every match, entry / sl / tp1 / tp2 / rr / grade are compared; any difference is printed with
both values.

Verdicts per row: MATCH · DIFFERS (same fire, a field differs) · ONLY_TERMINAL · ONLY_PINE.
Only the period both sides cover is judged (from the newest of the two oldest rows). Rows recorded
as BACKFILL are compared too but counted separately — LIVE and BACKFILL are never pooled.

What this cannot see: Pine fires that never reached SignalMesh, and SignalMesh rows that came from
something other than the v18 Pine (filtered by system when the mirror says so). Sample-size words
follow the Evidence Law: under 20 compared fires is LUCK, about 100 to judge.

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


def main() -> int:
    term = get(f"{TERM}/api/terminal/v18/signals?limit=5000", {"X-Terminal-Key": KEY})
    if term.get("state") != "OK":
        print(f"NOT RUNNABLE: terminal store {term.get('state')}: {term.get('note', '')}")
        return 1
    pine = get(f"{SM}/api/v1/signals?{urllib.parse.urlencode({'limit': 200})}", {"Authorization": f"Bearer {KEY}"})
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
    bad = 0
    for r in sorted(trows, key=lambda x: x["bar_close"]):
        p = r["payload"]
        k = next((i for i, s in enumerate(prows) if i not in used and s.get("signal_id") == p.get("signal_id")), None)
        if k is None:
            k = next((i for i, s in enumerate(prows) if i not in used and str(s.get("symbol", "")).upper() == r["symbol"]
                      and str(s.get("direction", "")).upper() == r["direction"]
                      and 0 <= ts(s["created_at"]) - r["bar_close"] <= WINDOW_S), None)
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
        tally[r["mode"]][verdict] = tally[r["mode"]].get(verdict, 0) + 1
        bad += verdict != "MATCH"
        print(f"{verdict:14} {r['mode']:8} {r['symbol']:7} {r['type']:11} {r['direction']:4} bar {r['bar_time_utc']}  {note}")
    for i, s in enumerate(prows):
        if i not in used:
            bad += 1
            print(f"{'ONLY_PINE':14} {'':8} {s.get('symbol', ''):7} {'':11} {s.get('direction', ''):4} at  {s['created_at']}  "
                  f"signal_id={s.get('signal_id')} system={s.get('system')}")
    for mode, t in tally.items():
        n = sum(t.values())
        if n:
            print(f"{mode}: {t} — {word(n)}")
    print("PASS" if bad == 0 else f"FAIL: {bad} rows differ or have no partner")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
