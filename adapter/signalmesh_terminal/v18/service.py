"""v18 in the terminal: data loading, the append-only signal store, the closed-bar recorder.

DATA: every series is read from SignalMesh through the adapter's GET-only provider:
  chart bars (the chosen tf), the same instrument's 1h / 4h / 1d (the Pine's H1/H4/D/W requests,
  W built from 1d), DXY 1d + 1m, US10Y 1d, OIL 1h (the Pine's TVC:DXY / TVC:US10Y / TVC:USOIL).
  Only CLOSED bars are used. A missing series is reported in `coverage` and its readings stay
  N/A exactly as the Pine's do when a security returns na — nothing is guessed in its place.

STORE: one SQLite file of the terminal's own (never SignalMesh's database). A fire is written ONCE,
keyed by its signal_id + symbol + tf; triggers refuse every UPDATE and DELETE. Each row says whether
it was recorded at its bar's close (LIVE) or calculated later from stored bars (BACKFILL).

COLLECT: GET /api/terminal/v18/signals returns the stored fires with the Pine's alert string verbatim.
Nothing is pushed: whoever wants the fires (SignalMesh included) reads them.
"""
from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from ..providers.base import ProviderError
from . import engine

log = logging.getLogger("signalmesh_terminal.v18")
LIVE_WINDOW_BARS = 2          # a fire first seen within 2 bars of its bar's close is LIVE, else BACKFILL
# The engine starts cold at the oldest of the 1000 bars it reads; its swing / trend / armed-level state needs about
# 150 bars to settle (measured by the audit: every fire that differs from a longer-history run sits at index < 150).
# Fires before WARMUP_BARS are never stored — they are artefacts of where the window starts, not of the Pine.
WARMUP_BARS = 300

SERIES = {   # role -> (symbol key, tf, n)
    "h1": ("self", "1h", 1000), "h4": ("self", "4h", 1000), "d": ("self", "1d", 1000),
    "dxy_d": ("dxy", "1d", 300), "dxy_1m": ("dxy", "1m", 1000), "yld_d": ("yield", "1d", 300), "oil_h1": ("oil", "1h", 300),
}
PINE_SOURCE = {"h1": "request.security(tickerid, '60')", "h4": "request.security(tickerid, '240')",
               "d": "request.security(tickerid, 'D') and 'W' (weeks built from these daily bars)",
               "dxy_d": "request.security('DXY', 'D')", "dxy_1m": "request.security_lower_tf('TVC:DXY', '1')",
               "yld_d": "request.security('TVC:US10Y', 'D')", "oil_h1": "request.security('TVC:USOIL', '60')"}


def bars_of(payload: dict | None) -> list[dict]:
    from datetime import datetime as _dt
    out = []
    for k in (payload or {}).get("candles") or []:
        try:
            t = int(_dt.fromisoformat(str(k["ts"]).replace("Z", "+00:00")).timestamp())
            out.append({"t": t, "o": float(k["open"]), "h": float(k["high"]), "l": float(k["low"]), "c": float(k["close"]),
                        "v": float(k.get("tick_volume") or 0.0), "src": k.get("source") or ""})
        except (KeyError, TypeError, ValueError):
            continue
    out.sort(key=lambda b: b["t"])
    return out


def closed(bars: list[dict], tf: str, now: float) -> list[dict]:
    step = engine.TF_SECONDS[tf]
    return [b for b in bars if b["t"] + step <= now]


def load(get, symbol: str, tf: str, names: dict, n: int = 1000, now: float | None = None) -> tuple[list[dict], dict, dict]:
    """get(symbol, tf, n) -> SignalMesh candle payload. Returns chart bars, ctx, coverage."""
    now = time.time() if now is None else now
    chart = get(symbol, tf, n)
    bars = closed(bars_of(chart), tf, now)
    ctx, cov = {}, {}
    for role, (who, stf, sn) in SERIES.items():
        sym = symbol if who == "self" else names[who]
        word = ""
        try:
            payload = get(sym, stf, sn)
            word = str(((payload or {}).get("freshness") or {}).get("state") or "")
            b = closed(bars_of(payload), stf, now)
            err = ""
        except ProviderError as exc:
            b, err = [], f"{exc.state}: {exc}"
        stale = word in ("STALE", "INVALID") and role != "dxy_1m"     # SignalMesh's own word: a stale series is not used
        cov[role] = {"symbol": sym, "tf": stf, "bars": len(b), "pine": PINE_SOURCE[role],
                     "first": _iso(b[0]["t"]) if b else None, "last": _iso(b[-1]["t"]) if b else None,
                     "source": b[-1]["src"] if b else None,
                     "state": f"{word} — not used (reads N/A)" if stale else ("OK" if b else "NOT AVAILABLE"), "error": err}
        ctx[role] = [] if stale else b
    cov["chart"] = {"symbol": symbol, "tf": tf, "bars": len(bars), "pine": "the chart's own bars",
                    "first": _iso(bars[0]["t"]) if bars else None, "last": _iso(bars[-1]["t"]) if bars else None,
                    "source": bars[-1]["src"] if bars else None,
                    "state": str(((chart or {}).get("freshness") or {}).get("state") or "UNSTATED"), "error": ""}
    if bars and ctx["dxy_1m"]:
        cov["dxy_1m"]["note"] = (f"the DXY squelch is evaluated only on chart bars from {cov['dxy_1m']['first']} on "
                                 "(older bars have no stored 1m DXY: there, as in the Pine when its 1m request returns nothing, the squelch reads N/A and does not block — so the payload's dxy_squelch is false; no 1m DXY = no squelch evidence)")
    return bars, ctx, cov


def _iso(t: int | None) -> str | None:
    return datetime.fromtimestamp(t, timezone.utc).isoformat() if t is not None else None


PARITY = [
    "Every rule, threshold, default and evaluation order is the Pine's (pine/BrotherSniperULTIMATE_v18_FINAL_v6.pine, v18.12).",
    "Candles are SignalMesh's stored MT5 bars, not TradingView's feed; prices can differ by the broker spread/feed, so a level or a fire can differ at the edge.",
    "DXY, US10Y and OIL are SignalMesh's stored series of those names, not TVC:DXY / TVC:US10Y / TVC:USOIL.",
    "Higher timeframes are read as the Pine reads them ([1] + lookahead_on): the last bar CLOSED at or before the chart bar's open. Weekly bars are built from SignalMesh's daily bars.",
    "The last bar here is the last CLOSED bar (Pine's dashboard shows the forming bar). Fires are closed-bar fires, as the Pine's freq_once_per_bar_close alerts are.",
    "timenow (DXY squelch expiry, fired_at) = the bar's close time, the moment a live alert fires.",
    "syminfo.tickerid in the payload is the SignalMesh name (or the SMT_V18_TICKERS mapping); the market and whitelist are decided from it by the Pine's own rules.",
    "History depth: the Pine starts at the first bar TradingView loads; here at the first of the last 1000 stored bars. State that depends on long history (cooldowns, armed levels) converges after a few dozen bars.",
    "Lot sizes are not shown (Shyam, 2026-11-28: lot size is SignalMesh's). No payload field is affected — the Pine never sent lots.",
    "PARITY IS NOT PROVEN until the fires recorded here are compared, signal_id by signal_id, with the fires the real Pine sent to SignalMesh (scripts/v18_parity.py).",
]


_SCHEMA = """
CREATE TABLE IF NOT EXISTS fires (
  id TEXT PRIMARY KEY, signal_id TEXT NOT NULL, symbol TEXT NOT NULL, tf TEXT NOT NULL, type TEXT NOT NULL, direction TEXT NOT NULL,
  bar_time INTEGER NOT NULL, bar_close INTEGER NOT NULL, recorded_at TEXT NOT NULL, mode TEXT NOT NULL CHECK (mode IN ('LIVE','BACKFILL')),
  engine TEXT NOT NULL, alert TEXT NOT NULL, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS fires_by_bar ON fires(bar_time);
CREATE TRIGGER IF NOT EXISTS fires_no_update BEFORE UPDATE ON fires BEGIN SELECT RAISE(ABORT, 'v18 fires are append-only'); END;
CREATE TRIGGER IF NOT EXISTS fires_no_delete BEFORE DELETE ON fires BEGIN SELECT RAISE(ABORT, 'v18 fires are append-only'); END;
"""


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(self.path), check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(_SCHEMA)

    def close(self):
        self._db.close()

    def record(self, symbol: str, tf: str, fire: dict, mode: str, engine_version: str) -> bool:
        p = fire["payload"]
        fid = f"{symbol}|{tf}|{p.get('signal_id') or fire['type'] + '-' + str(fire['bar_time'])}"
        with self._lock, self._db:
            cur = self._db.execute(
                "INSERT OR IGNORE INTO fires VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (fid, p.get("signal_id") or "", symbol, tf, fire["type"], fire["direction"], fire["bar_time"],
                 fire["bar_time"] + engine.TF_SECONDS[tf], datetime.now(timezone.utc).isoformat(), mode, engine_version,
                 fire["alert"], json.dumps(p)))
            return cur.rowcount == 1

    def rows(self, symbol: str = "", tf: str = "", since: int = 0, limit: int = 500) -> list[dict]:
        q, a = "SELECT * FROM fires WHERE bar_time >= ?", [since]
        if symbol:
            q += " AND symbol = ?"; a.append(symbol)
        if tf:
            q += " AND tf = ?"; a.append(tf)
        q += " ORDER BY bar_time DESC LIMIT ?"; a.append(limit)
        with self._lock:
            out = [dict(r) for r in self._db.execute(q, a)]
        for r in out:
            r["payload"] = json.loads(r["payload"])
            r["bar_time_utc"] = _iso(r["bar_time"])
            r["bar_close_utc"] = _iso(r["bar_close"])
        return out

    def counts(self) -> dict:
        with self._lock:
            rows = self._db.execute("SELECT mode, COUNT(*) n FROM fires GROUP BY mode").fetchall()
        return {r["mode"]: r["n"] for r in rows}


def record_pass(store: Store, compute, symbols: list[str], tfs: list[str], now: float | None = None) -> dict:
    """One pass: run the engine on every (symbol, tf) and write every fire it reports (once)."""
    now = time.time() if now is None else now
    out = {"at": datetime.now(timezone.utc).isoformat(), "recorded": 0, "already_held": 0, "errors": [], "runs": 0}
    for tf in tfs:
        span = engine.TF_SECONDS[tf]
        for sym in symbols:
            try:
                r = compute(sym, tf)
            except Exception as exc:  # noqa: BLE001 — reported, never fatal
                out["errors"].append(f"{sym} {tf}: {type(exc).__name__}: {exc}")
                continue
            out["runs"] += 1
            if not is_live(r, now):
                out.setdefault("not_live", []).append(sym)
                continue
            for f in r["fires"]:
                if f["bar"] < WARMUP_BARS:
                    out["warmup_skipped"] = out.get("warmup_skipped", 0) + 1
                    continue
                lag = (now - (f["bar_time"] + span)) / span
                mode = "LIVE" if lag <= LIVE_WINDOW_BARS else "BACKFILL"
                if store.record(sym, tf, f, mode, r["engine"]):
                    out["recorded"] += 1
                else:
                    out["already_held"] += 1
    return out


class Recorder:
    def __init__(self, store: Store, compute, symbols_for, tfs: list[str], interval_s: float = 60.0):
        self.store, self.compute, self.symbols_for, self.tfs, self.interval_s = store, compute, symbols_for, tfs, interval_s
        self.last: dict | None = None
        self.passes = 0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def pass_once(self) -> dict:
        self.last = record_pass(self.store, self.compute, self.symbols_for(), self.tfs)
        self.passes += 1
        return self.last

    def start(self):
        if self._thread and self._thread.is_alive():
            return

        def loop():
            while not self._stop.is_set():
                try:
                    self.pass_once()
                except Exception as exc:  # noqa: BLE001
                    log.exception("v18 recorder pass failed")
                    self.last = {"at": datetime.now(timezone.utc).isoformat(), "errors": [f"{type(exc).__name__}: {exc}"]}
                self._stop.wait(self.interval_s)
        self._thread = threading.Thread(target=loop, name="v18-recorder", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def status(self) -> dict:
        return {"running": bool(self._thread and self._thread.is_alive()), "passes": self.passes, "interval_s": self.interval_s,
                "tfs": self.tfs, "last": self.last}


# ------------------------------------------------------------------ the Forecast Journal (performance)
HORIZON_BARS = 48          # 12 h on 15m: SignalMesh's own signal lifetime (planner.SIGNAL_FRESH_H = 12 h)
LIVE_MAX_AGE_BARS = 2      # an instrument whose newest closed bar is older than this is not live: it is skipped


def is_live(result: dict, now: float | None = None) -> bool:
    """Freshness Law: stale data never becomes a signal. Live = the newest closed bar closed within
    LIVE_MAX_AGE_BARS bars (plus 5 minutes of reporter lag) of now. A closed market is simply not live."""
    now = time.time() if now is None else now
    span = engine.TF_SECONDS[result["tf"]]
    tb = result.get("through_bar")
    word = ((result.get("coverage") or {}).get("chart") or {}).get("state", "UNSTATED")
    if word in ("STALE", "INVALID"):          # SignalMesh's own word for this feed outranks any clock arithmetic
        return False
    return tb is not None and now - (tb + span) <= LIVE_MAX_AGE_BARS * span + 300


class V18JournalModule:
    """Every v18 fire of ONE kind, written to the Forecast Journal so score-v1 marks what closed bars did to it
    (TP1 / TP2 / SL / invalidated / expired) and the Journal tab shows hit rates with their sample size.
    PULLBACK and SMART_SCALP are separate modules: two engines, never pooled.

    How a fire becomes a journal row (fixed at recording, never edited):
      SMART_SCALP — entry at the fire bar's close (the Pine's entry IS the close): entry_mode at_close.
      PULLBACK    — the Pine sends a LIMIT at `entry`; the order exists from the alert, i.e. the bar AFTER the
                    fire bar, so it is a one-price zone entered when a later bar trades it.
      stop = sl, targets = tp1 / tp2, invalidation = sl (a close beyond the stop before the limit fills ends it),
      horizon = 48 bars (12 h on 15m, SignalMesh's signal lifetime). The Pine's own payload is kept in `detail`."""
    timeframes = ("15m",)

    def __init__(self, kind: str, compute, live_now=None):
        assert kind in ("PULLBACK", "SMART_SCALP")
        self.kind = kind
        self.name = "v18-pullback" if kind == "PULLBACK" else "v18-smart-scalp"
        self.method_version = engine.ENGINE_VERSION
        self.compute = compute
        self.live_now = live_now

    def forecasts(self, symbol: str, timeframe: str, bars: list[dict], get=None) -> list[dict]:
        r = self.compute(symbol, timeframe)
        if not is_live(r, self.live_now):
            return []
        out = []
        window = {b["t"] for b in bars}
        for f in r["fires"]:
            if f["type"] != self.kind or f["bar_time"] not in window:   # only bars the journal itself can see and score
                continue
            p = f["payload"]
            long = f["direction"] == "BUY"
            e = p["entry"]
            out.append({"direction": "LONG" if long else "SHORT", "pattern": f"v18 {self.kind} {f['direction']} grade {p.get('grade')}",
                        "status": "fired", "entry_mode": "at_close" if self.kind == "SMART_SCALP" else "zone",
                        "entry_low": e, "entry_high": e, "sl": p["sl"], "tp1": p["tp1"], "tp2": p["tp2"], "invalidation": p["sl"],
                        "horizon_bars": HORIZON_BARS, "made_bar": f["bar_time"],
                        "made_price": e if self.kind == "SMART_SCALP" else next(b["c"] for b in bars if b["t"] == f["bar_time"]),
                        "detail": {"alert": f["alert"], "engine": r["engine"], "ticker": r["ticker"], "market": r["market"]}})
        return out
