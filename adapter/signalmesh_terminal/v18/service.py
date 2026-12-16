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


NOT_A_YIELD = ("UST10Y",)     # platform 5.281/5.282: UST10Y is a price series; it is never folded into US10Y


def load(get, symbol: str, tf: str, names: dict, n: int = 1000, now: float | None = None) -> tuple[list[dict], dict, dict]:
    """get(symbol, tf, n) -> SignalMesh candle payload. Returns chart bars, ctx, coverage."""
    now = time.time() if now is None else now
    chart = get(symbol, tf, n)
    bars = closed(bars_of(chart), tf, now)
    ctx, cov = {}, {}
    for role, (who, stf, sn) in SERIES.items():
        sym = symbol if who == "self" else names[who]
        if who == "yield" and sym.upper() in NOT_A_YIELD:             # the 10-year NOTE's PRICE moves opposite to the yield: never read as one
            cov[role] = {"symbol": sym, "tf": stf, "bars": 0, "pine": PINE_SOURCE[role], "first": None, "last": None, "source": None,
                         "state": "REFUSED — a note price is not a yield (reads N/A)", "error": ""}
            ctx[role] = []
            continue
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


PARITY_1813 = [
    "v18.13 is the v18.12 port with NAMED corrections of logic faults found in the Pine (ny_trap, tickers, dxy_squelch, trend_age, whitelist_exact). Every other rule is the Pine's.",
    "It has NO TradingView twin: no Pine file runs this logic, so there is nothing on TradingView to compare its fires with. Its only judge is its own LIVE record (under 20 rows is LUCK, about 100 to judge).",
    "It runs BESIDE the v18.12 port on the same bars and records as its own population (its own journal modules, its own rows). The two are never pooled; LIVE and BACKFILL are never pooled.",
    "v18.12's parity with TradingView is itself NOT proven (scripts/v18_parity.py). A difference between v18.13 and v18.12 says what a correction does to THIS port, not to TradingView's fires.",
    "v18.13+pb_fill (PULLBACK alerts when the level arms, as a resting limit) is a design change, off unless named in SMT_V18_VARIANTS, and a third population of its own.",
    "No order and no webhook is sent anywhere. A fire is a row in the terminal's own file; a Telegram line to one chat is sent only when the box is configured for it, and it starts WATCH ONLY - NOT TRADED.",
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
# The corrected engines' fires (v18.13, v18.13+pb_fill) live in their OWN table: a v18.12 row and a corrected row can
# never be the same row or be read by the same query. Same rules: written once, UPDATE and DELETE refused.
_SCHEMA_VARIANT = """
CREATE TABLE IF NOT EXISTS fires_variant (
  id TEXT PRIMARY KEY, population TEXT NOT NULL CHECK (population <> 'v18.12'), signal_id TEXT NOT NULL, symbol TEXT NOT NULL, tf TEXT NOT NULL,
  type TEXT NOT NULL, direction TEXT NOT NULL, bar_time INTEGER NOT NULL, bar_close INTEGER NOT NULL, recorded_at TEXT NOT NULL,
  mode TEXT NOT NULL CHECK (mode IN ('LIVE','BACKFILL')), engine TEXT NOT NULL, fixes TEXT NOT NULL CHECK (fixes <> ''),
  alert TEXT NOT NULL, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS fires_variant_by_bar ON fires_variant(population, bar_time);
CREATE TRIGGER IF NOT EXISTS fires_variant_no_update BEFORE UPDATE ON fires_variant BEGIN SELECT RAISE(ABORT, 'v18 fires are append-only'); END;
CREATE TRIGGER IF NOT EXISTS fires_variant_no_delete BEFORE DELETE ON fires_variant BEGIN SELECT RAISE(ABORT, 'v18 fires are append-only'); END;
"""
BASE_POPULATION = "v18.12"
# population -> (the fix set, the fire kinds it records, the Forecast Journal module prefix or None).
# v18.13+pb_fill differs from v18.13 only in WHEN a PULLBACK alert is raised, so it records the PULLBACK alerts and the
# resting order's own FILL / CANCEL rows only (its SMART_SCALP fires are v18.13's). It has NO journal module: score-v1
# fixes a forecast at recording and cannot honour a cancel by TREND FLIP or GAPPED THRU, so it would count entries the
# Pine's own rules had cancelled. Its fate is in its own rows (alert -> PULLBACK_FILL or PULLBACK_CANCEL, by `ref`).
VARIANTS = {"v18.13": (engine.V1813_FIXES, ("PULLBACK", "SMART_SCALP", "MANUAL_GATE"), "v1813"),
            "v18.13+pb_fill": (engine.V1813_PB_FILL, ("PULLBACK", "PULLBACK_FILL", "PULLBACK_CANCEL"), None)}


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(self.path), check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(_SCHEMA)
        self._db.executescript(_SCHEMA_VARIANT)

    def close(self):
        self._db.close()

    def record(self, symbol: str, tf: str, fire: dict, mode: str, engine_version: str, population: str = "") -> bool:
        p = fire["payload"]
        fid = f"{symbol}|{tf}|{p.get('signal_id') or fire['type'] + '-' + str(fire['bar_time'])}"
        if population and population != BASE_POPULATION:
            # a corrected engine's fire: its own table, its engine and its active corrections on the row
            fixes = str(p.get("fixes") or "")
            if not fixes or engine_version == engine.ENGINE_VERSION:
                raise ValueError(f"a {population} row must come from a corrected engine and name its corrections")
            with self._lock, self._db:
                cur = self._db.execute(
                    "INSERT OR IGNORE INTO fires_variant VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (f"{population}|{fid}", population, p.get("signal_id") or "", symbol, tf, fire["type"], fire["direction"],
                     fire["bar_time"], fire["bar_time"] + engine.TF_SECONDS[tf], datetime.now(timezone.utc).isoformat(), mode,
                     engine_version, fixes, fire["alert"], json.dumps(p)))
                return cur.rowcount == 1
        if "fixes" in p or engine_version != engine.ENGINE_VERSION:
            raise ValueError("a corrected engine's fire can never be written among the v18.12 rows")
        with self._lock, self._db:
            cur = self._db.execute(
                "INSERT OR IGNORE INTO fires VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (fid, p.get("signal_id") or "", symbol, tf, fire["type"], fire["direction"], fire["bar_time"],
                 fire["bar_time"] + engine.TF_SECONDS[tf], datetime.now(timezone.utc).isoformat(), mode, engine_version,
                 fire["alert"], json.dumps(p)))
            return cur.rowcount == 1

    def rows(self, symbol: str = "", tf: str = "", since: int = 0, limit: int = 500, population: str = "") -> list[dict]:
        q, a = "SELECT * FROM fires WHERE bar_time >= ?", [since]
        if population and population != BASE_POPULATION:
            q, a = "SELECT * FROM fires_variant WHERE population = ? AND bar_time >= ?", [population, since]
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
            if "fixes" in r:
                r["fixes"] = r["fixes"].split(",")
        return out

    def newest(self, symbol: str, kind: str, population: str = "") -> dict | None:
        """The newest recorded fire of one kind for one instrument, in ONE population (never across two)."""
        q, a = "SELECT * FROM fires WHERE symbol = ? AND type = ?", [symbol, kind]
        if population and population != BASE_POPULATION:
            q, a = "SELECT * FROM fires_variant WHERE population = ? AND symbol = ? AND type = ?", [population, symbol, kind]
        with self._lock:
            row = self._db.execute(q + " ORDER BY bar_time DESC LIMIT 1", a).fetchone()
        if row is None:
            return None
        r = dict(row)
        r["payload"] = json.loads(r["payload"])
        r["bar_time_utc"], r["bar_close_utc"] = _iso(r["bar_time"]), _iso(r["bar_close"])
        if "fixes" in r:
            r["fixes"] = r["fixes"].split(",")
        return r

    def counts(self, population: str = "") -> dict:
        with self._lock:
            if population and population != BASE_POPULATION:
                rows = self._db.execute("SELECT mode, COUNT(*) n FROM fires_variant WHERE population = ? GROUP BY mode", [population]).fetchall()
            else:
                rows = self._db.execute("SELECT mode, COUNT(*) n FROM fires GROUP BY mode").fetchall()
        return {r["mode"]: r["n"] for r in rows}


def _tell(on_new, *args) -> None:
    """Tell the listener about a fire written for the FIRST time. Whatever it does or raises is its own business."""
    if on_new is None:
        return
    try:
        on_new(*args)
    except Exception:  # noqa: BLE001
        log.exception("on_new listener failed (the fire is recorded)")


def record_pass(store: Store, compute, symbols: list[str], tfs: list[str], now: float | None = None,
                variants: dict | None = None, variants_out: dict | None = None, on_new=None) -> dict:
    """One pass: run the engine on every (symbol, tf) and write every fire it reports (once).
    variants: {population: compute(sym, tf)} — the corrected engines, run on the SAME loaded bars right after the Pine
    port and written to their own table. What they did is reported in `variants_out`, never in the returned dict
    (which is the v18.12 pass exactly as before); a failure in one is reported there and stops nothing."""
    now = time.time() if now is None else now
    out = {"at": datetime.now(timezone.utc).isoformat(), "recorded": 0, "already_held": 0, "errors": [], "runs": 0}
    vout = variants_out if variants_out is not None else {}
    for pop in (variants or {}):
        vout[pop] = {"at": out["at"], "recorded": 0, "already_held": 0, "errors": [], "runs": 0, "warmup_skipped": 0, "not_live": []}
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
                    _tell(on_new, sym, tf, f, mode, r["engine"], BASE_POPULATION)
                else:
                    out["already_held"] += 1
    for pop, vcompute in (variants or {}).items():
        v, kinds = vout[pop], VARIANTS[pop][1]
        for tf in tfs:
            span = engine.TF_SECONDS[tf]
            for sym in symbols:
                try:
                    r = vcompute(sym, tf)
                    v["runs"] += 1
                    if r.get("population") != pop:
                        raise ValueError(f"asked for {pop}, the engine answered {r.get('population')}")
                    if not is_live(r, now):
                        v["not_live"].append(sym)
                        continue
                    for f in r["fires"]:
                        if f["type"] not in kinds:
                            continue
                        if f["bar"] < WARMUP_BARS:
                            v["warmup_skipped"] += 1
                            continue
                        lag = (now - (f["bar_time"] + span)) / span
                        vmode = "LIVE" if lag <= LIVE_WINDOW_BARS else "BACKFILL"
                        if store.record(sym, tf, f, vmode, r["engine"], population=pop):
                            v["recorded"] += 1
                            _tell(on_new, sym, tf, f, vmode, r["engine"], pop)
                        else:
                            v["already_held"] += 1
                except Exception as exc:  # noqa: BLE001 — reported, never fatal, never the v18.12 pass's business
                    v["errors"].append(f"{sym} {tf}: {type(exc).__name__}: {exc}")
    return out


def compare(base: list[dict], other: list[dict]) -> dict:
    """Two fire lists of the SAME series, by kind: how many fires are identical (same bar, side and levels), changed in
    level (same bar and side; entry / SL / TP1 / TP2 differ), changed only in another payload field, removed, added.
    The appended engine / fixes keys and pine_ver always differ between two engines and are not compared."""
    LEVELS, SKIP = ("entry", "sl", "tp1", "tp2"), ("engine", "fixes", "pine_ver", "order", "expires_bars")
    out = {}
    for kind in ("PULLBACK", "SMART_SCALP"):
        a = {(f["bar_time"], f["direction"]): f["payload"] for f in base if f["type"] == kind}
        b = {(f["bar_time"], f["direction"]): f["payload"] for f in other if f["type"] == kind}
        both = a.keys() & b.keys()
        lvl = sum(1 for k in both if any(a[k].get(x) != b[k].get(x) for x in LEVELS))
        fields: dict = {}
        for k in both:
            if any(a[k].get(x) != b[k].get(x) for x in LEVELS):
                continue
            for x in a[k].keys() | b[k].keys():
                if x not in SKIP and a[k].get(x) != b[k].get(x):
                    fields[x] = fields.get(x, 0) + 1
        other_n = sum(1 for k in both if not any(a[k].get(x) != b[k].get(x) for x in LEVELS)
                      and any(a[k].get(x) != b[k].get(x) for x in (a[k].keys() | b[k].keys()) - set(SKIP)))
        out[kind] = {"base": len(a), "other": len(b), "identical": len(both) - lvl - other_n, "changed_level": lvl,
                     "changed_field": other_n, "fields": dict(sorted(fields.items())), "removed": len(a.keys() - b.keys()),
                     "added": len(b.keys() - a.keys())}
    return out


class Recorder:
    def __init__(self, store: Store, compute, symbols_for, tfs: list[str], interval_s: float = 60.0, variants: dict | None = None, on_new=None):
        self.store, self.compute, self.symbols_for, self.tfs, self.interval_s = store, compute, symbols_for, tfs, interval_s
        self.on_new = on_new
        self.variants = variants or {}
        self.last: dict | None = None
        self.last_variants: dict = {}
        self.passes = 0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def pass_once(self) -> dict:
        vout: dict = {}
        self.last = record_pass(self.store, self.compute, self.symbols_for(), self.tfs, variants=self.variants, variants_out=vout, on_new=self.on_new)
        self.last_variants = vout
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

    def __init__(self, kind: str, compute, live_now=None, population: str = BASE_POPULATION):
        assert kind in ("PULLBACK", "SMART_SCALP")
        self.kind = kind
        self.population = population
        self.name = "v18-pullback" if kind == "PULLBACK" else "v18-smart-scalp"
        self.method_version = engine.ENGINE_VERSION
        if population != BASE_POPULATION:
            # a corrected engine: its OWN module names and method version — a population of its own in the journal
            fixes, kinds, prefix = VARIANTS[population]
            assert kind in kinds and prefix, f"{population} has no journal module for {kind}"
            self.name = f"{prefix}-pullback" if kind == "PULLBACK" else f"{prefix}-smart-scalp"
            self.method_version = engine.engine_name(fixes)
        self.label = "v18" if population == BASE_POPULATION else population
        self.compute = compute
        self.live_now = live_now

    def forecasts(self, symbol: str, timeframe: str, bars: list[dict], get=None) -> list[dict]:
        r = self.compute(symbol, timeframe)
        if r["engine"] != self.method_version:
            raise ValueError(f"{self.name} records {self.method_version} only; the engine answered {r['engine']}")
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
            horizon = HORIZON_BARS
            detail = {"alert": f["alert"], "engine": r["engine"], "ticker": r["ticker"], "market": r["market"]}
            if self.population != BASE_POPULATION:
                detail.update(population=self.population, fixes=r["fixes"])
            out.append({"direction": "LONG" if long else "SHORT", "pattern": f"{self.label} {self.kind} {f['direction']} grade {p.get('grade')}",
                        "status": "fired", "entry_mode": "at_close" if self.kind == "SMART_SCALP" else "zone",
                        "entry_low": e, "entry_high": e, "sl": p["sl"], "tp1": p["tp1"], "tp2": p["tp2"], "invalidation": p["sl"],
                        "horizon_bars": horizon, "made_bar": f["bar_time"],
                        "made_price": e if self.kind == "SMART_SCALP" else next(b["c"] for b in bars if b["t"] == f["bar_time"]),
                        "detail": detail})
        return out
