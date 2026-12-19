"""/api/terminal/* — the read-only terminal contract.

Every GET here = one or more GETs to SignalMesh (cached) + a reshape.
Two POSTs exist and neither reaches a broker:
  /execution/ticket  — Mode A manual order text, built from a READY plan
  /execution/place   — ALWAYS 403 in this phase
"""
from __future__ import annotations

import logging
import sys
import time
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from . import __version__, accounts as acct
from . import breaks
from . import build as build_info
from . import forecast as fc
from . import journal as fj
from . import live as live_bar
from . import readiness as ready
from . import recorder as rec
from . import smc as smc_study
from . import studies as pattern_studies
from . import chartread
from . import evidence_report as evidence
from . import fibplan
from . import swingsetups
from . import zigzag
from . import strategies
from . import stress as stress_box
from . import radar as radar_strip
from . import limitplan
from . import macro_readings as macro_box
from . import yield_trend
from . import telegram as tg
from . import gaps as gap_read
from . import outlook as ov
from .brokers.base import GATES, ExecutionRefused, PlanForTicket
from .brokers.ctrader import CTraderBroker
from .brokers.manual import ManualBroker
from .brokers.mt5 import MT5Broker
from .cache import TTLCache
from .config import get_settings
from .contract import jsonable
from .discovery import FULL_TTL_S, RETRY_TTL_S, discover
from .normalize import (SIGNAL_SENDER_RULE, bar_ref, candle_series, decimals_for, decision_view, market_closed, market_status_of, market_watch_row, shown_state, signal_ref, source_kind, trade_row)
from .providers.base import ProviderError
from .providers.fixture import FixtureProvider
from .providers.signalmesh import SignalMeshProvider
from .transparency import signal_detail
from .v18 import engine as v18_engine
from .v18 import service as v18_svc

log = logging.getLogger("signalmesh_terminal.routes")

router = APIRouter(prefix="/api/terminal", tags=["terminal"])
TFS = ("1m", "5m", "15m", "30m", "1h", "4h", "1d")
BROKERS = {b.mode: b for b in (ManualBroker(), MT5Broker(), CTraderBroker())}

_provider = None
_cache: TTLCache | None = None
_journal: fj.Journal | None = None
_recorder: rec.Recorder | None = None
_v18_store: v18_svc.Store | None = None
_v18_recorder: v18_svc.Recorder | None = None
_notifier: tg.Notifier | None = None


def notifier() -> tg.Notifier:
    """The Telegram notices (telegram.py). NOT CONFIGURED — and silent — until the box's .env holds a token and a chat id."""
    global _notifier
    if _notifier is None:
        _notifier = tg.from_settings(get_settings())
        _notifier.day_context = lambda sym: _daily_forecast(str(sym).strip().upper())      # the DAY line of a message: daily-forecast-v1, read when the message is written
        _notifier.news_context = us_news_today      # the NEWS line of a US Index Open message: SignalMesh's calendar, read when the message is written
    return _notifier


def provider():
    global _provider, _cache
    if _provider is None:
        s = get_settings()
        if s.provider == "fixture":
            _provider = FixtureProvider()
        elif s.provider == "signalmesh":
            _provider = SignalMeshProvider(s.signalmesh_url, s.signalmesh_api_key, s.signalmesh_timeout_s)
        else:
            raise RuntimeError(f"unknown SMT_PROVIDER {s.provider!r} (signalmesh | fixture)")
        _cache = TTLCache(s.cache_ttl_s)
    return _provider


def cache() -> TTLCache:
    provider()
    assert _cache is not None
    return _cache


def reset_for_tests():
    global _provider, _cache, _journal, _recorder, _v18_store, _v18_recorder, _notifier
    if _notifier is not None:
        _notifier.stop()
    _notifier = None
    if _recorder is not None:
        _recorder.stop()
    if _v18_recorder is not None:
        _v18_recorder.stop()
    if _journal is not None:
        _journal.close()
    if _v18_store is not None:
        _v18_store.close()
    _provider, _cache, _journal, _recorder, _v18_store, _v18_recorder = None, None, None, None, None, None
    _v18_variant_runs.clear()
    get_settings.cache_clear()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _err(exc: ProviderError) -> HTTPException:
    return HTTPException(status_code=503 if exc.state in ("DOWN", "NOT_CONFIGURED") else 502,
                         detail={"state": exc.state, "error": str(exc)})


def _cached(key: str, fn, ttl=None):
    return cache().get_or_compute(key, fn, ttl)


def _memory() -> dict:
    """What this process holds in memory, read from the kernel (Linux). A number to watch over hours beside the
    cache's `entries`: flat entries and flat memory is healthy; rising memory with flat entries is another store.
    `python_blocks` is Python's own count of the memory blocks it has in use right now (sys.getallocatedblocks): when it
    rises with the memory, objects are being kept; when it stays flat while the memory rises, the memory is freed space the
    allocator has not handed back. It is a count, not a size, and it is read beside the memory — nothing is concluded here."""
    blocks = sys.getallocatedblocks()
    try:
        with open("/proc/self/status") as f:
            kb = {k: int(v.split()[0]) for k, v in (ln.split(":", 1) for ln in f) if k in ("VmRSS", "VmHWM")}
        return {"state": "OK", "rss_mib": round(kb["VmRSS"] / 1024, 1), "peak_rss_mib": round(kb["VmHWM"] / 1024, 1), "python_blocks": blocks,
                "source": "/proc/self/status (VmRSS, VmHWM) of the adapter process; python_blocks = sys.getallocatedblocks()"}
    except Exception as exc:                                 # not Linux, or the file is not readable: say so, never a number
        return {"state": "NOT AVAILABLE", "rss_mib": None, "peak_rss_mib": None, "python_blocks": blocks,
                "source": f"/proc/self/status could not be read ({type(exc).__name__})"}


def _signals_raw():
    return _cached("signals", lambda: provider().signals(200))


def _signals():
    s = get_settings()
    return [signal_ref(x, s.signal_ttl_h) for x in _signals_raw()]


def _trades_raw():
    return _cached("trades", lambda: provider().trades(200))


def _trades_status(status: str):
    """Every journal row in ONE status, asked for by status: the newest-200 list is ordered by
    open time, so an old position that is still open could fall off it."""
    return _cached(f"trades:{status}", lambda: provider().trades(200, status))


def _snapshot(symbol):
    return _cached(f"snapshot:{symbol}", lambda: provider().snapshot(symbol))


def _desk(symbol):
    return _cached(f"desk:{symbol}", lambda: provider().desk(symbol))


def _news_rows(symbols):
    def fn():
        try:
            d = provider().news_state(symbols)
        except ProviderError as exc:
            return {"error": str(exc), "rows": []}
        return d
    return _cached("news_state:" + ",".join(symbols), fn)


def _execution_gates() -> list[dict]:
    return [{"gate": g, "state": "NOT BUILT"} for g in GATES]


def _execution_readiness() -> dict:
    """readiness-v1: the one execution-readiness statement, counted from the gate list and can_place."""
    return ready.execution_state(get_settings().execution_enabled, False, _execution_gates())


def _upstream_requests() -> dict:
    """What the terminal asked of SignalMesh, counted in the provider (providers/meter.py). The fixture provider asks nobody."""
    m = getattr(provider(), "meter", None)
    return m.stats() if m is not None else {"state": "NOT MEASURED", "why": "this provider sends nothing to SignalMesh"}


# ------------------------------------------------------------------ health
@router.get("/health")
def health():
    s = get_settings()
    p = provider()
    up = p.readiness()
    return {"adapter": {"version": __version__, "as_of": _now(), "env": s.env, "poll_s": s.poll_s,
                        "cache": cache().stats(), "memory": _memory(), "upstream_requests": _upstream_requests(), "auth": s.auth if s.auth in ("signalmesh", "token", "open") else "open",
                        "login_url": s.login_path},
            "build": build_info.identity(s.env, p.is_fixture),
            "provider": {"name": p.name, "is_fixture": p.is_fixture, "configured": getattr(p, "configured", True),
                         "url": s.signalmesh_url if p.name == "signalmesh" else None},
            "upstream": up,
            "execution": {"enabled": s.execution_enabled, "phase": s.execution_phase,
                          "can_place": False, "modes": [b.describe() for b in BROKERS.values()],
                          "gates": _execution_gates(), "readiness": _execution_readiness()},
            "symbols": s.symbol_list, "default_symbol": s.default_symbol, "timeframes": list(TFS)}


@router.get("/version")
def version():
    """Which terminal is running — from the build itself — and its release history."""
    s = get_settings()
    return {"as_of": _now(), "build": build_info.identity(s.env, provider().is_fixture), "releases": build_info.releases(),
            "rule": "version = the VERSION file (tied to docs/RELEASES.md by a test); commit, build number and build time are computed "
                    "from the git checkout when the image is built; started_at is this process's start = the last deployment"}


def _discovered() -> dict:
    s = get_settings()
    # a list with a failed read in it is kept only briefly: a failed read is not "no candles"
    return cache().get_or_compute("discovery", lambda: discover(provider(), cache(), s.symbol_list, decimals_for),
                                  ttl_for=lambda d: FULL_TTL_S if d["complete"] else RETRY_TTL_S)


def watch_symbols() -> list[str]:
    """What the Market Watch lists: every AVAILABLE discovered instrument; SMT_SYMBOLS, when
    set, restricts the list to those (and only those with data)."""
    d = _discovered()
    s = get_settings()
    avail = d["available"]
    if s.symbol_list:
        return [x for x in s.symbol_list if x in avail]
    return avail


@router.get("/instruments")
def instruments():
    s = get_settings()
    d = _discovered()
    return {"as_of": _now(), "watch": watch_symbols(), "pinned": s.symbol_list, "source": d["source"],
            "complete": d["complete"], "failed_reads": d["failed_reads"], "instruments": d["instruments"]}


# ------------------------------------------------------------------ market
# A market-watch row whose newest closed bar is older than this is NO NEW BARS, never MARKET QUIET or MARKET CLOSED. The terminal's own
# display rule: the longest ordinary closure is a holiday weekend of about four days; seven leaves room and is far under a dead series.
NO_NEW_BARS_AFTER_DAYS = 7


@router.get("/market-watch")
def market_watch():
    s = get_settings()
    p = provider()

    def one(sym):
        err = ""
        c = sn = dk = None
        try:
            c = _cached(f"candles:{sym}:1m:2", lambda: p.candles(sym, "1m", 2))
        except ProviderError as exc:
            err = f"candles: {exc}"
        try:
            # the list refreshes the engine's verdict once a minute; the selected symbol's own
            # /decision carries the fresh one
            # OWN cache key. Under the key the decision panel reads ("snapshot:{sym}") this 60-second copy was served to
            # /decision too, so the panel could show the engine's verdict and bar up to a minute old (seen on the box, 2.8.0:
            # US100 one 15m bar behind after the 15 s re-read). The list may be a minute old; the selected symbol may not.
            sn = _cached(f"mw-snapshot:{sym}", lambda: p.snapshot(sym), ttl=60)
        except ProviderError as exc:
            err = (err + " · " if err else "") + f"snapshot: {exc}"
        return market_watch_row(sym, c, sn, dk, err)

    try:
        syms = watch_symbols()
    except ProviderError as exc:
        raise _err(exc)
    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(one, syms))
    try:
        portfolio = _cached("portfolio", lambda: p.portfolio())
    except ProviderError as exc:
        portfolio = {"error": str(exc)}
    cats = {i["symbol"]: i["category"] for i in _discovered()["instruments"]}
    out_rows = jsonable(rows)
    for r in out_rows:
        r["category"] = cats.get(r["symbol"], "other")
    # WHY a row is not LIVE — inferred from what the feed itself shows, never from a calendar the terminal does not have:
    # if the same feed is delivering other instruments right now, a quiet instrument is most likely closed or on its
    # daily break; if nothing at all is updating, the collector or its connection is the likely cause.
    live = [r["symbol"] for r in out_rows if (r.get("freshness") or {}).get("state") == "LIVE"]
    for r in out_rows:
        st = (r.get("freshness") or {}).get("state")
        if r.get("error"):
            r["feed_state"], r["feed_note"] = "DISCONNECTED", "this instrument could not be read from SignalMesh: " + str(r["error"])[:120]
        elif r.get("retired"):
            # platform 5.232: SignalMesh's own word and date. A retired instrument is not quiet, not closed until Sunday, and not live.
            rt = r["retired"]
            r["feed_state"] = "RETIRED"
            r["feed_note"] = (f"SignalMesh RETIRED this instrument{' on ' + rt['since'] if rt.get('since') else ''}"
                              + (f": {rt['reason']}" if rt.get("reason") else "") + " — SignalMesh's own record, printed as sent. Shown price is the LAST stored bar, not live")
        elif st != "LIVE" and isinstance(r.get("since_close_min"), (int, float)) and r["since_close_min"] > NO_NEW_BARS_AFTER_DAYS * 1440:
            # a series silent for longer than any market break is not "quiet" and not "closed until Sunday": it has
            # stopped arriving. Seen on production: US10Y read MARKET QUIET every day; SignalMesh retired it on 27 August.
            days = int(r["since_close_min"] // 1440)
            r["feed_state"] = "NO NEW BARS"
            r["feed_note"] = (f"no new bar for this instrument for {days} days (last closed bar {str(r.get('bar_close_ts') or '?')[:16].replace('T', ' ')} UTC): longer than any "
                              f"weekend or holiday, so this is not a market break — the series has stopped arriving. The terminal's own rule (more than {NO_NEW_BARS_AFTER_DAYS} days); "
                              "whether SignalMesh has RETIRED the instrument is written in its own records, which its read API does not send. Shown price is the LAST stored bar, not live")
        elif market_closed(r.get("market_status")):
            # platform 5.214: SignalMesh's own market clock says closed. Its word, not an inference — and never LIVE beside it.
            ms = r["market_status"]
            r["feed_state"] = "MARKET CLOSED"
            r["feed_note"] = (f"SignalMesh's market clock: {ms.get('why') or 'closed'}" + (f" · reopens in {ms['reopens_in']}" if ms.get("reopens_in") else "")
                              + ". Shown price is the LAST closed bar, not live")
        elif st == "LIVE":
            r["feed_state"], r["feed_note"] = "LIVE", "new closed bars are arriving"
        elif st == "STALE" and live:
            r["feed_state"] = "MARKET QUIET"
            r["feed_note"] = (f"no new bar for this instrument while the same feed is delivering {len(live)} others ({', '.join(live[:3])}…): most likely the market is closed "
                              "or on its daily break. INFERRED from the feed — SignalMesh gives the terminal no trading calendar. Shown price is the LAST closed bar, not live")
        elif st == "STALE":
            r["feed_state"] = "FEED STALE"
            r["feed_note"] = "no instrument at all is updating: the collector (MT5 reporter) or its connection is the likely cause — or every market is closed (weekend)"
        else:
            r["feed_state"], r["feed_note"] = "NO DATA", "SignalMesh returned no usable bar for this instrument"
    disc = _discovered()
    feed = "OK"
    feed_note = ""
    if not out_rows:
        # no instrument could be listed: say so, never an empty list that looks like "still loading"
        feed = "DISCONNECTED" if not disc.get("complete", True) else "NO DATA"
        feed_note = ("SignalMesh could not be read (" + "; ".join(disc.get("failed_reads") or [])[:200] + "): no instrument, no price and no decision can be shown until it answers again"
                     if feed == "DISCONNECTED" else "SignalMesh answered but stores candles for no instrument")
    elif all(r.get("feed_state") == "FEED STALE" for r in out_rows):
        feed, feed_note = "FEED STALE", "no instrument is updating: the collector (MT5 reporter) or its connection is the likely cause — or every market is closed"
    return {"as_of": _now(), "provider": p.name, "is_fixture": p.is_fixture, "rows": out_rows, "portfolio": portfolio, "feed": feed, "feed_note": feed_note,
            "feed_rule": ("feed_state is the terminal's reading of WHY a price is not live: LIVE · MARKET CLOSED (SignalMesh's own market clock says so) · MARKET QUIET (this one silent, the feed alive: a daily break or a holiday, inferred) · RETIRED (SignalMesh's own retirement record, with its date) · NO NEW BARS (no bar for more than 7 days: the series has stopped arriving — the terminal's own rule) · "
                          "FEED STALE (nothing updating: collector or connection) · DISCONNECTED (the read failed) · NO DATA. The engine's own freshness word is unchanged beside it"),
            "price_rule": "price-contract-v1: last CLOSED 1m bar close, with its bar span and age since close — SignalMesh stores no bid/ask/tick",
            "source_rule": "provenance = the per-candle `source` field (authority); SignalMesh's static price_source line is a label only",
            "instrument_rule": "Every instrument SignalMesh stores is drawable; the list and the venue are SignalMesh's, the terminal adds none of its own."}


@router.get("/candles")
def candles(symbol: str, tf: str = "15m", n: int = Query(300, ge=10, le=1000)):
    sym, tf = symbol.strip().upper(), tf.strip().lower()
    if tf not in TFS:
        raise HTTPException(400, f"tf must be one of {', '.join(TFS)}")
    try:
        raw = _cached(f"candles:{sym}:{tf}:{n}", lambda: provider().candles(sym, tf, n))
    except ProviderError as exc:
        raise _err(exc)
    out = jsonable(candle_series(provider().name, sym, tf, raw))
    out["usual_break"] = _usual_break(sym)      # usual-break-v1: the chart's NO NEW BAR banner is silent in the instrument's own nightly break
    return out


def _usual_break(sym: str) -> dict:
    """breaks.usual_break on the instrument's stored 15m bars — the recorder's own read (key fc:SYM:15m), so no extra request
    for an instrument on the watch list. A failed read is UNKNOWN, and UNKNOWN never silences the banner."""
    def fn():
        try:
            bars = _journal_bars(sym, "15m")
        except ProviderError as exc:
            return {"rule": breaks.RULE, "state": "UNKNOWN", "slot_utc": None, "days_read": 0, "days_without_bar": 0,
                    "days_needed": breaks.DAYS_NEEDED, "why": f"the 15m bars could not be read ({exc.state})"}
        return breaks.usual_break([b["t"] for b in bars], time.time())
    return _cached(f"break:{sym}", fn, ttl=60)


@router.get("/live")
def live(request: Request, symbol: str, tf: str = "15m"):
    """THE FORMING BAR (display only): the bar after the newest stored closed bar, from the
    SignalMesh live bridge when it is LIVE, else built from stored closed 1m bars. Polled every
    couple of seconds by the chart; one upstream read is shared for 1.5 s."""
    sym, tf = symbol.strip().upper(), tf.strip().lower()
    if tf not in TFS:
        raise HTTPException(400, f"tf must be one of {', '.join(TFS)}")
    p = provider()
    cookie = request.cookies.get("bb_session", "")

    def fn():
        try:
            closed = _cached(f"live:closed:{sym}:{tf}", lambda: p.candles(sym, tf, 2), ttl=5)
        except ProviderError as exc:
            return live_bar._empty(sym, tf, exc.state, "none", f"closed candles: {exc}")
        ms = market_status_of(closed)
        if market_closed(ms):       # platform 5.214: no forming bar is drawn, and nothing reads LIVE, on a market SignalMesh says is closed
            return live_bar._empty(sym, tf, "MARKET_CLOSED", "none", f"SignalMesh's market clock: {ms.get('why') or 'closed'}"
                                   + (f" · reopens in {ms['reopens_in']}" if ms.get("reopens_in") else "") + " — no forming bar on a closed market")
        last = (closed.get("candles") or [{}])[-1].get("ts")
        last_closed = live_bar._epoch(last)
        try:
            out = live_bar.from_bridge(sym, tf, p.live_candles(sym, live_bar.BRIDGE_TF[tf], 3, cookie), last_closed)
        except ProviderError as exc:
            out = live_bar._empty(sym, tf, exc.state, "bridge", str(exc))
        if out["state"] == "LIVE":
            return out
        why = f"live bridge {out['state']}" + (f" ({out['error']})" if out.get("error") else "")
        c1 = None
        if tf not in ("1m", "1d"):
            try:
                c1 = _cached(f"live:1m:{sym}", lambda: p.candles(sym, "1m", 250), ttl=10)
            except ProviderError:
                c1 = None
        alt = live_bar.from_1m(sym, tf, c1, last_closed, why)
        alt["bridge_state"] = out["state"]
        return alt
    out = dict(_cached(f"live:{sym}:{tf}:{'s' if cookie else 'n'}", fn, ttl=1.5))
    out["decimals"] = decimals_for(sym, (out["bars"][-1]["close"] if out["bars"] else None))
    return out


def _smc_bars(sym: str, tf: str) -> tuple[list[dict], str]:
    """Closed bars of one ANALYSIS timeframe. A week is the closed ISO weeks built from closed daily bars."""
    p = provider()
    if tf == "1w":
        raw = _cached(f"candles:{sym}:1d:1000", lambda: p.candles(sym, "1d", 1000), ttl=300)
        bars = smc_study.weekly_from_daily(smc_study.bars_from(raw))
        return bars, "closed ISO weeks aggregated from SignalMesh's closed 1d bars"
    raw = _cached(f"candles:{sym}:{tf}:500", lambda: p.candles(sym, tf, 500))
    last = (raw.get("candles") or [{}])[-1]
    return smc_study.bars_from(raw), f"SignalMesh closed {tf} bars · per-candle source {last.get('source') or 'unstated'}"


@router.get("/macro-readings")
def macro_readings():
    """macro-box-v1: SignalMesh's three-part reading of DXY, US10Y and VIX (platform 5.271), untouched. One upstream read in
    two minutes, a failed one included. Display only."""
    def fn():
        at = _now()
        try:
            return macro_box.view(provider().macro_readings(), at)
        except ProviderError as exc:
            return macro_box.no_answer(at, f"SignalMesh gave no macro readings: {exc}")
    return _cached("macro-readings", fn, ttl=macro_box.ASK_EVERY_S)


@router.get("/early-move")
def early_move():
    """radar-strip-v1: SignalMesh's Asset Radar (early-move-v1) for the toolbar row — ONE upstream call for every instrument,
    at most once a minute, a failure included. Off (SMT_RADAR) = nothing asked, nothing drawn. Display only."""
    if not get_settings().radar:
        return radar_strip.off()

    def fn():
        at = _now()
        try:
            return radar_strip.view(provider().market_early_move(), at)
        except ProviderError as exc:
            return radar_strip.no_answer(at, f"SignalMesh gave no radar answer: {exc}")
    return _cached("early-move", fn, ttl=radar_strip.ASK_EVERY_S)


@router.get("/stress")
def stress():
    """stress-box-v1: SignalMesh's stress word for every instrument on the watch list — ONE upstream call for all of them, at
    most once in 5 minutes (the platform's own request), a failure included. Off (SMT_STRESS) = nothing asked, nothing drawn."""
    if not get_settings().stress:
        return stress_box.off()

    def fn():
        syms = watch_symbols()[:stress_box.MAX_SYMBOLS]
        at = _now()
        try:
            return stress_box.view(provider().market_stress(syms), syms, at)
        except ProviderError as exc:
            return stress_box.no_answer(syms, at, f"SignalMesh gave no stress answer: {exc}")
    return _cached("stress", fn, ttl=stress_box.ASK_EVERY_S)


@router.get("/smc")
def smc(symbol: str, tf: str = "15m"):
    """SMART MONEY CONCEPTS — the terminal's own display-only studies of one timeframe's closed
    bars (smc-v1). Never an engine input; see smc.py for the method and its no-lookahead rules."""
    sym, tf = symbol.strip().upper(), tf.strip().lower()
    if tf not in smc_study.ANALYSIS_TFS:
        raise HTTPException(400, f"tf must be one of {', '.join(smc_study.ANALYSIS_TFS)}")
    try:
        bars, source = _smc_bars(sym, tf)
    except ProviderError as exc:
        raise _err(exc)
    key = f"smc:{sym}:{tf}:{bars[-1]['t'] if bars else 0}:{len(bars)}"
    out = dict(_cached(key, lambda: smc_study.analyse(sym, tf, bars, source), ttl=600))     # changes only when a bar closes
    out["decimals"] = decimals_for(sym, bars[-1]["c"] if bars else None)
    return out


def _studies_core(sym: str, tf: str) -> tuple[dict, list[dict], dict]:
    """The studies of one timeframe, each under its own cache key: (the raw candle answer, the closed bars, the studies).
    Shared by /studies and the evidence report, so a report asks for nothing a chart has not already made. Raises ProviderError."""
    p = provider()
    raw = _cached(f"candles:{sym}:{tf}:500", lambda: p.candles(sym, tf, 500))
    bars = pattern_studies.bars_from(raw)
    day_start = None
    if bars and tf != "1d" and "1d" in _stored_tfs(sym):
        daily = smc_study.bars_from(_cached(f"candles:{sym}:1d:60", lambda: p.candles(sym, "1d", 60), ttl=300))
        if daily:
            k = (bars[-1]["t"] - daily[-1]["t"]) // 86400
            day_start = daily[-1]["t"] + k * 86400 if 1 <= k <= 4 else None
    last = (raw.get("candles") or [{}])[-1]
    source = f"SignalMesh closed {tf} bars · per-candle source {last.get('source') or 'unstated'} · volume = MT5 tick volume"
    key = f"studies:{sym}:{tf}:{bars[-1]['t'] if bars else 0}:{len(bars)}:{day_start}"
    out = dict(_cached(key, lambda: pattern_studies.analyse(sym, tf, bars, source, day_start), ttl=600))     # changes only when a bar closes
    # swing-setups-v1: a separate versioned study, added as its own key; pattern-studies-v1 is unchanged
    out["swing"] = _cached(f"swing:{key}", lambda: swingsetups.analyse(sym, tf, bars), ttl=600)
    out["zigzag"] = _cached(f"zigzag:{key}", lambda: zigzag.analyse(sym, tf, bars), ttl=600)       # zigzag-v2, its own key
    out["strategies"] = _cached(f"strategies:{key}", lambda: _strategies(sym, tf, bars), ttl=600)   # the strategies, each its own version
    out["overnight"] = _overnight(sym, tf, bars)           # overnight-v1 (ONH / ONL): its own study and its own key
    return raw, bars, out


def _overnight(sym: str, tf: str, bars: list[dict]) -> dict:
    """ONH / ONL from closed 15m bars. Kept for one 15-minute slot: the levels can only change when a 15m bar closes, so the chart's
    own refresh never makes this ask SignalMesh more than once per instrument per quarter of an hour (and not at all on a 15m chart,
    whose bars are already here)."""
    import time as _t
    from . import overnight

    def make():
        try:
            m15 = bars if tf == "15m" else (pattern_studies.bars_from(_cached(f"candles:{sym}:15m:500", lambda: provider().candles(sym, "15m", 500)))
                                            if "15m" in _stored_tfs(sym) else None)
        except ProviderError:
            m15 = None
        return overnight.levels(m15)
    return _cached(f"overnight:{sym}:{int(_t.time()) // 900}:{bars[-1]['t'] if bars and tf == '15m' else 0}", make, ttl=900)


@router.get("/studies")
def studies(symbol: str, tf: str = "15m"):
    """PATTERN STUDIES (pattern-studies-v1) — Fibonacci extension, anchored VWAP, Wolfe wave, Elliott
    wave and volume profile on the closed bars of one timeframe. The terminal's own display-only
    studies: never an engine input, no signal, no order. This route writes nothing; confirmed Wolfe
    and valid Elliott setups are recorded by the server-side recorder in the terminal's own journal."""
    sym, tf = symbol.strip().upper(), tf.strip().lower()
    if tf not in pattern_studies.STUDY_TFS:
        raise HTTPException(400, f"tf must be one of {', '.join(pattern_studies.STUDY_TFS)}")
    try:
        raw, bars, out = _studies_core(sym, tf)
    except ProviderError as exc:
        raise _err(exc)
    out["decimals"] = decimals_for(sym, bars[-1]["c"] if bars else None)
    j = journal()
    current = {m.name: m.method_version for m in (pattern_studies.WolfeModule, pattern_studies.ElliottModule, swingsetups.SwingSetupModule, zigzag.ZigZagPullbackModule, fibplan.FibPlanModule)}
    current.update({m.name: m.method_version for m in strategies.modules()})
    out["journal"] = [g for g in (j.stats() if j else []) if current.get(g["module"]) == g["method_version"] and g["symbol"] == sym and g["timeframe"] == tf]
    fr = raw.get("freshness") or {}
    # the studies are made from the newest CLOSED bar; whether that bar is fresh is the engine's own word, copied
    out["freshness"] = {"state": shown_state(raw), "age_min": fr.get("age_min"), "limit_min": fr.get("limit_min"), "note": str(fr.get("note") or ""),
                        "newest_bar": str(fr.get("newest_bar") or "")}
    out["journal_timeframes"] = list(pattern_studies.JOURNAL_TFS)
    return out


def _strategies(sym: str, tf: str, bars: list[dict]) -> dict:
    """The strategies for the chart: the same functions and the same other-timeframe bars (closed only) the recorder uses."""
    import time as _t
    tfs = _stored_tfs(sym)
    ctx = {}
    for c in ("1d", "4h"):
        try:
            ctx[c] = rec.closed_only(_journal_bars(sym, c), c, _t.time()) if c in tfs else []
        except ProviderError:
            ctx[c] = []
    # us-index-open-v1 (15m) and sweep-ifvg-v1 (1m, 5m): the index's own 1h bars and the other two indices' 15m bars — series the recorder
    # reads anyway; sweep-ifvg-v1 also reads the index's own 15m bars (ONH / ONL, and whether yesterday's high / low was already taken)
    if sym in strategies.IDX_SYMBOLS and tf in ("1m", "5m", "15m"):
        for c in ("1h",) + (("15m",) if tf != "15m" else ()):
            try:
                ctx[c] = rec.closed_only(_journal_bars(sym, c), c, _t.time()) if c in tfs else []
            except ProviderError:
                ctx[c] = []
        ctx["peers"] = {}
        for other in strategies.IDX_SYMBOLS:
            if other != sym:
                try:
                    ctx["peers"][other] = rec.closed_only(_journal_bars(other, "15m"), "15m", _t.time())
                except ProviderError:
                    ctx["peers"][other] = []
    plain = [{k: v for k, v in x.items()} for x in bars]
    return {sid: strategies.analyse(sid, sym, tf, plain, ctx) for sid in strategies.STUDIES}


@router.get("/chart-read")
def chart_read(symbol: str, tf: str = "15m"):
    """CHART READ (chart-read-v1) — one table and one set of chart labels gathering what the terminal's existing studies
    and SignalMesh already say about this chart, plus swing labels, candle patterns and a condition count on closed bars.
    A read for the operator: not a signal, not recorded, never an engine input, no order."""
    sym, tf = symbol.strip().upper(), tf.strip().lower()
    if tf not in pattern_studies.STUDY_TFS:
        raise HTTPException(400, f"tf must be one of {', '.join(pattern_studies.STUDY_TFS)}")
    p = provider()
    try:
        raw = _cached(f"candles:{sym}:{tf}:500", lambda: p.candles(sym, tf, 500))
    except ProviderError as exc:
        raise _err(exc)
    bars = pattern_studies.bars_from(raw)
    stored = _stored_tfs(sym)
    smc_by_tf: dict = {}
    for t in dict.fromkeys(("1w", "1d", "4h", "1h", tf)):
        if (t == "1w" and "1d" not in stored) or (t != "1w" and t not in stored) or t not in smc_study.ANALYSIS_TFS:
            smc_by_tf[t] = None                                   # not stored (or 1m, which the structure study does not read): the row says so
            continue
        try:
            b2, src = _smc_bars(sym, t)
            smc_by_tf[t] = _cached(f"smc:{sym}:{t}:{b2[-1]['t'] if b2 else 0}:{len(b2)}", lambda b2=b2, src=src, t=t: smc_study.analyse(sym, t, b2, src), ttl=600)
        except ProviderError:
            smc_by_tf[t] = None
    try:
        daily = dict(_daily_forecast(sym))
    except ProviderError:
        daily = None
    engine = pine = None
    try:
        snap = _snapshot(sym).get("snapshot") or {}
        m = snap.get("market") or {}
        # the regime is the plan's own word (snapshot._plan.snap.regime), where the Decision panel reads it. Until
        # 15 Dec 2026 this read `market.regime`, a key SignalMesh does not send: the row always said "regime unknown".
        plan_snap = (snap.get("_plan") or {}).get("snap") if isinstance(snap.get("_plan"), dict) else None
        engine = {"bias": m.get("validated_bias"), "regime": (plan_snap or {}).get("regime") or m.get("regime"), "structure": m.get("structure")}
    except ProviderError:
        pass
    try:
        newest = next((x for x in _signals() if x.symbol == sym), None)
        if newest is not None:
            pine = {"signal_id": newest.signal_id, "system": newest.system, "direction": newest.direction, "grade": newest.grade, "status": newest.status,
                    "age_h": newest.age_h, "stale": newest.stale}
    except ProviderError:
        pass
    last = (raw.get("candles") or [{}])[-1]
    source = f"SignalMesh closed {tf} bars · per-candle source {last.get('source') or 'unstated'} · volume = MT5 tick volume"
    key = f"chartread:{sym}:{tf}:{bars[-1]['t'] if bars else 0}:{len(bars)}"
    out = dict(_cached(key, lambda: chartread.analyse(sym, tf, bars, smc_by_tf, daily, engine, pine, source), ttl=30))
    out["decimals"] = decimals_for(sym, bars[-1]["c"] if bars else None)
    fr = raw.get("freshness") or {}
    out["freshness"] = {"state": shown_state(raw), "age_min": fr.get("age_min"), "limit_min": fr.get("limit_min"), "note": str(fr.get("note") or "")}
    return out


def _open_plans(st: dict) -> list[dict]:
    """The plans the existing plan-making studies of one timeframe hold OPEN right now (zigzag-v2, fib-plan-v1, the five
    strategies), each under its own version. A finished, skipped or already-passed plan is left out; nothing is made here."""
    rows = []

    def add(x: dict, version) -> None:
        if not isinstance(x, dict) or x.get("skip") or x.get("passed") or x.get("done") is not False:
            return
        entry = x.get("entry") if x.get("entry") is not None else (x.get("made_price") if x.get("entry_mode") == "at_close" else None)
        zone = x.get("zone_low") is not None and x.get("zone_high") is not None
        if any(x.get(k) is None for k in ("sl", "tp1", "tp2")) or (entry is None and not zone):
            return
        rows.append({"version": str(version or "unnamed study"), "name": str(x.get("name") or ""), "word": str(x.get("word") or x.get("side") or ""),
                     "entry": entry, "zone_low": x.get("zone_low"), "zone_high": x.get("zone_high"), "sl": x["sl"], "tp1": x["tp1"], "tp2": x["tp2"],
                     "status": str(x.get("status") or ""), "made_bar": x.get("made_bar")})
    z, f = st.get("zigzag") or {}, st.get("fib") or {}
    for x in z.get("plans") or []:
        add(x, z.get("method_version"))
    for x in (f.get("plans") or []) if isinstance(f, dict) else []:
        add(x, f.get("method_version"))
    for s in (st.get("strategies") or {}).values():
        for x in (s.get("plans") or []) if isinstance(s, dict) else []:
            add(x, s.get("method_version"))
    return rows


def _yield_trend() -> dict:
    """yield-trend-v1 over the official daily yield history (platform 5.282). Asked only when a report is read: an answer is
    kept six hours (the series gains one value a business day), a failed read thirty minutes — it is kept too, so a platform
    that does not serve the route is not asked again with every report."""
    def fn():
        try:
            return yield_trend.build(provider().macro_yield_history(yield_trend.SYMBOL, yield_trend.DAYS))
        except ProviderError as exc:
            return yield_trend.build(None, "SignalMesh did not serve the official yield history" + (" (an older platform build)" if exc.status == 404 else f" ({exc.state})"))
    return cache().get_or_compute("yield_trend:US10Y", fn, ttl_for=lambda v: yield_trend.ASK_EVERY_S if v.get("state") in ("MEASURED", "STALE") else yield_trend.RETRY_S)


@router.get("/evidence-report")
def evidence_report_view(request: Request, symbol: str):
    """EVIDENCE REPORT (evidence-report-v2) — the adviser's twenty questions about one instrument, answered from what the
    terminal's existing studies and SignalMesh already say. An analytical read: not a signal, not recorded, never an engine
    input, no order. Reading this route writes nothing. A part that cannot be read is a NOT AVAILABLE row, never a guess."""
    sym = symbol.strip().upper()
    p = provider()
    stored = _stored_tfs(sym)
    first_error: ProviderError | None = None
    smc_by_tf: dict = {}
    for t in evidence.STRUCTURE_TFS:
        if (t == "1w" and "1d" not in stored) or (t != "1w" and t not in stored):
            smc_by_tf[t] = None
            continue
        try:
            b2, src = _smc_bars(sym, t)
            smc_by_tf[t] = _cached(f"smc:{sym}:{t}:{b2[-1]['t'] if b2 else 0}:{len(b2)}", lambda b2=b2, src=src, t=t: smc_study.analyse(sym, t, b2, src), ttl=600)
        except ProviderError as exc:
            smc_by_tf[t], first_error = None, first_error or exc
    bars_by_tf: dict = {}
    raw15 = None
    for t in ("15m", "1h", "4h"):
        bars_by_tf[t] = None
        if t not in stored:
            continue
        try:
            raw = _cached(f"candles:{sym}:{t}:500", lambda t=t: p.candles(sym, t, 500))
            bars_by_tf[t] = pattern_studies.bars_from(raw)
            raw15 = raw if t == "15m" else raw15
        except ProviderError as exc:
            first_error = first_error or exc
    if first_error is not None and all(v is None for v in smc_by_tf.values()) and all(v is None for v in bars_by_tf.values()):
        raise _err(first_error)                       # nothing at all could be read: an error, not a page of NOT AVAILABLE
    b15 = bars_by_tf.get("15m") or []
    last15 = ((raw15 or {}).get("candles") or [{}])[-1] if b15 else {}
    last_bar_15m = {"spread": last15.get("spread"), "t": b15[-1]["t"]} if b15 else None
    key_levels = None
    try:
        daily = smc_study.bars_from(_cached(f"candles:{sym}:1d:60", lambda: p.candles(sym, "1d", 60), ttl=300))
        hourly = smc_study.bars_from(_cached(f"candles:{sym}:1h:400", lambda: p.candles(sym, "1h", 400), ttl=60))
        key_levels = smc_study.key_levels(daily, hourly) if daily and hourly else None
    except ProviderError:
        pass
    yields = engine = None
    try:
        comps = _cached("macro_engine", lambda: p.macro_engine(), ttl=60).get("components")
        yields = comps.get("yields") if isinstance(comps, dict) and isinstance(comps.get("yields"), dict) else None
    except ProviderError:
        pass
    try:
        snap = _snapshot(sym).get("snapshot") or {}
        # the regime is the plan's own word (snapshot._plan.snap.regime), where the Decision panel reads it
        plan_snap = (snap.get("_plan") or {}).get("snap") if isinstance(snap.get("_plan"), dict) else None
        engine = {"bias": (snap.get("market") or {}).get("validated_bias"), "regime": (plan_snap or {}).get("regime")}
    except ProviderError:
        pass
    plans_by_tf: dict = {}
    for t in evidence.PLAN_TFS:
        plans_by_tf[t] = None
        if t not in stored or t not in pattern_studies.STUDY_TFS:
            continue
        try:
            plans_by_tf[t] = _open_plans(_studies_core(sym, t)[2])
        except ProviderError:
            pass
    # the live quote, when SignalMesh's bridge sends one to this page (it rides on the browser's own SignalMesh login)
    live_quote = None
    if "15m" in stored:
        try:
            live_quote = live(request, sym, "15m")
        except HTTPException:
            live_quote = None
    ytrend = _yield_trend()
    why = _v18_why(sym)
    fr = (raw15 or {}).get("freshness") or {}
    freshness = {"state": shown_state(raw15), "age_min": fr.get("age_min"), "note": str(fr.get("note") or "")} if raw15 else None
    dec = decimals_for(sym, b15[-1]["c"] if b15 else None)
    return evidence.build(sym, dec, _now(), smc_by_tf, key_levels, bars_by_tf, last_bar_15m,
                          calendar(symbol=sym, hours_back=evidence.NEWS_BACK_H, hours_ahead=evidence.NEWS_AHEAD_H), macro_readings(), yields, engine, plans_by_tf, freshness,
                          live_quote=live_quote, yield_trend=ytrend, v18_why={k: why.get(k) for k in ("state", "tf", "engine", "through_bar_utc", "chart_bars", "note", "word", "lines", "method_version")})


@router.get("/limit-checklist")
def limit_checklist(symbol: str):
    """LIMIT CHECKLIST (limit-checklist-v1) — Shyam's seven-step checklist for a pending limit order, read on closed daily
    and 4h bars. A terminal study: not a signal, not recorded, never an engine input, no order."""
    sym = symbol.strip().upper()
    p = provider()
    try:
        rd = _cached(f"candles:{sym}:1d:1000", lambda: p.candles(sym, "1d", 1000), ttl=300)       # the key and lifetime _smc_bars uses for the same read
        rh = _cached(f"candles:{sym}:4h:500", lambda: p.candles(sym, "4h", 500))
    except ProviderError as exc:
        raise _err(exc)
    d, h = smc_study.bars_from(rd), smc_study.bars_from(rh)
    last = (rh.get("candles") or [{}])[-1]
    source = f"SignalMesh closed 1d and 4h bars · per-candle source {last.get('source') or 'unstated'}"
    # THE PRICE NOW is the terminal's own price contract: the close of the newest closed 1m bar (the number in the header).
    # The structure stays on closed daily and 4h bars. Without a 1m bar the study says so and falls back to the last 4h close.
    now_price = now_t = None
    try:
        br = bar_ref(sym, "1m", _cached(f"candles:{sym}:1m:2", lambda: p.candles(sym, "1m", 2)))
        if br is not None and br.price is not None and br.bar_close_ts:
            now_price, now_t = float(br.price), int(datetime.fromisoformat(br.bar_close_ts).timestamp())
    except ProviderError:
        pass
    key = f"limitplan:{sym}:{d[-1]['t'] if d else 0}:{len(d)}:{h[-1]['t'] if h else 0}:{len(h)}:{now_t}:{now_price}"
    out = dict(_cached(key, lambda: limitplan.analyse(sym, d, h, source, now_price, now_t), ttl=30))
    out["decimals"] = decimals_for(sym, h[-1]["c"] if h else None)
    fr = rh.get("freshness") or {}
    out["freshness"] = {"state": shown_state(rh), "age_min": fr.get("age_min"), "limit_min": fr.get("limit_min"), "note": str(fr.get("note") or "")}
    out["market_status"] = market_status_of(rh)
    return out


@router.get("/smc/key-levels")
def smc_key_levels(symbol: str):
    """Previous day / week / session highs and lows with their swept state — closed 1d and 1h bars only."""
    sym = symbol.strip().upper()
    p = provider()
    try:
        daily = smc_study.bars_from(_cached(f"candles:{sym}:1d:60", lambda: p.candles(sym, "1d", 60), ttl=300))
        hourly = smc_study.bars_from(_cached(f"candles:{sym}:1h:400", lambda: p.candles(sym, "1h", 400), ttl=60))
    except ProviderError as exc:
        raise _err(exc)
    return {"symbol": sym, "as_of": _now(), "rule": smc_study.RULE, "levels": smc_study.key_levels(daily, hourly),
            "source": "SignalMesh closed 1d bars (day, week) and closed 1h bars (sessions, swept state)",
            "note": "" if daily and hourly else "closed 1d and 1h bars are both needed; a missing one means no level, not a guessed one"}


@router.get("/coverage")
def coverage(symbol: str):
    """Which timeframes SignalMesh actually stores for one symbol (newest closed bar per tf).
    The MT5 reporter pushes only the timeframes in its BB_CANDLE_TFS; the terminal can draw
    those and no others. Cached 120 s."""
    sym = symbol.strip().upper()
    p = provider()
    inst = next((i for i in _discovered()["instruments"] if i["symbol"] == sym), None)
    if inst is not None:
        rows = inst["coverage"]
    else:
        def one(tf):
            try:
                c = _cached(f"cov:{sym}:{tf}", lambda: p.candles(sym, tf, 2), ttl=120)
                last = (c.get("candles") or [{}])[-1]
                return {"tf": tf, "stored": bool(c.get("candles")), "last_ts": last.get("ts"),
                        "state": shown_state(c)}
            except ProviderError as exc:
                return {"tf": tf, "stored": False, "last_ts": None, "state": exc.state, "error": str(exc)}

        with ThreadPoolExecutor(max_workers=4) as ex:
            rows = list(ex.map(one, TFS))
    return {"as_of": _now(), "symbol": sym, "timeframes": rows,
            "note": "SignalMesh stores only the timeframes the MT5 reporter pushes (its BB_CANDLE_TFS setting, default 15m,1h,4h,1d). Nothing is interpolated."}


@router.get("/decision")
def decision(symbol: str):
    sym = symbol.strip().upper()
    try:
        snap = _snapshot(sym)
        sigs = _signals()
    except ProviderError as exc:
        raise _err(exc)
    desk_error = None
    t0 = time.monotonic()
    try:
        desk = _desk(sym)
    except ProviderError as exc:      # the desk was NOT READ: carried to the screen as that, never as "no setup"
        desk, desk_error = None, {"state": exc.state, "error": str(exc), "timeout_s": get_settings().signalmesh_timeout_s}
        # the only trace a failed desk read leaves on the box: before this line existed it left none, so nobody could count them
        log.warning("desk NOT READ for %s after %.1f s: %s — %s", sym, time.monotonic() - t0, exc.state, exc)
    rows = _news_rows([sym])
    row = next((r for r in rows.get("rows") or [] if r.get("symbol") == sym), None)
    try:
        c1 = _cached(f"candles:{sym}:1m:2", lambda: provider().candles(sym, "1m", 2))
    except ProviderError:
        c1 = None
    return jsonable(decision_view(provider().name, sym, snap, sigs, desk, row, c1, desk_error))


# ------------------------------------------------------------------ records
@router.get("/signals")
def signals(bucket: str = "all", symbol: str = ""):
    try:
        rows = _signals()
    except ProviderError as exc:
        raise _err(exc)
    if symbol.strip():
        rows = [r for r in rows if r.symbol == symbol.strip().upper()]
    b = bucket.upper()
    if b == "ACTIVE":
        rows = [r for r in rows if r.bucket == "ACTIVE"]
    elif b == "PENDING":
        rows = [r for r in rows if r.bucket == "PENDING"]
    elif b == "HISTORY":
        rows = [r for r in rows if r.bucket in ("EXPIRED", "REJECTED", "OTHER")]
    return {"as_of": _now(), "bucket": b, "ttl_h": get_settings().signal_ttl_h,
            "rule": "ACTIVE = approved/executed within 12h · PENDING = pending within 12h · EXPIRED past 12h (planner.SIGNAL_FRESH_H) · REJECTED = the row's status is rejected",
            "sender_rule": SIGNAL_SENDER_RULE,
            "kind": "SIGNALMESH RECOMMENDATIONS — not broker orders. A signal is an execution only when a broker journal row names its signal_id.",
            "rows": jsonable(rows)}


@router.get("/signals/{signal_id}")
def signal_one(signal_id: str):
    """Everything SignalMesh says about ONE signal: origin, validation, invalidation, and
    how far it really got (generated / approved / submitted / filled / closed)."""
    try:
        raws = _signals_raw()
    except ProviderError as exc:
        raise _err(exc)
    raw = next((x for x in raws if str(x.get("signal_id")) == signal_id), None)
    if raw is None:
        raise HTTPException(404, f"signal {signal_id} is not among the newest {len(raws)} signals SignalMesh returns")
    try:
        trades = _trades_raw()
        trades_note = ""
    except ProviderError as exc:
        trades, trades_note = [], f"trade journal unavailable: {exc}"
    ttl = get_settings().signal_ttl_h
    out = signal_detail(signal_ref(raw, ttl), raw, trades, ttl)
    out["as_of"] = _now()
    out["execution"]["adapters"] = [b.describe() for b in BROKERS.values()]
    if trades_note:
        out["execution"]["link_note"] = trades_note
    return jsonable(out)


@router.get("/trades")
def trades(status: str = "all"):
    try:
        raw = _trades_raw()
    except ProviderError as exc:
        raise _err(exc)
    rows = [trade_row(t) for t in raw]
    st = status.lower()
    if st == "open":
        rows = [r for r in rows if r.status in ("open", "pending")]
    elif st == "closed":
        rows = [r for r in rows if r.status in ("closed", "cancelled")]
    return {"as_of": _now(), "source": "SignalMesh trade journal (/api/v1/trades) — rows the MT5 reporter posted, kept by SignalMesh",
            "kind": "SIGNALMESH JOURNAL — trades the MT5 reporter posted to SignalMesh, as SignalMesh keeps them. Not SignalMesh recommendations, "
                    "and not a live broker statement: " + acct.JOURNAL_IS_NOT_BROKER + ".",
            "scope": "every reporting account together (the journal's own scope); per-account rows are under Account Information",
            "rows": jsonable(rows)}


# ------------------------------------------------------------------ broker accounts
def _reporter_logins() -> list[str]:
    """Account numbers the reporter stamps on candles (`mt5:<login>`), from what is already cached
    for the market watch. Used only to NAME a single account; never to split a total."""
    out = []
    try:
        for sym in watch_symbols()[:3]:
            c = _cached(f"candles:{sym}:1m:2", lambda sym=sym: provider().candles(sym, "1m", 2))
            for k in c.get("candles") or []:
                src = str(k.get("source") or "")
                if src.lower().startswith("mt5:") and src[4:].strip() and src[4:].strip() not in out:
                    out.append(src[4:].strip())
    except ProviderError:
        pass
    return out


def _accounts() -> dict:
    def fn():
        try:
            pf = _cached("portfolio", lambda: provider().portfolio())
        except ProviderError as exc:
            pf = {"error": str(exc)}
        d = acct.build(provider(), get_settings().accounts_path, pf, _reporter_logins())
        d["read_at"] = _now()
        if pf.get("error"):
            d["note"] += f" · portfolio: {pf['error']}"
        return d
    return _cached("accounts", fn)


def _public(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("_")}


@router.get("/accounts")
def accounts():
    """Broker accounts that are genuinely connected (reporting heartbeats). Selectable one at
    a time; the terminal never adds two accounts together."""
    d = _accounts()
    out = jsonable(_public(d))
    out["as_of"] = _now()
    out["default"] = d["accounts"][0].id if d["accounts"] else None
    return out


def _position_row(r: dict, kind: str) -> dict:
    """A reporter position / pending-order row, verbatim under the terminal's column names."""
    g = lambda *ks: next((r[k] for k in ks if r.get(k) not in (None, "")), None)  # noqa: E731
    return {"ticket": g("ticket", "position_id", "order_id", "id"), "symbol": g("symbol"),
            "direction": str(g("direction", "side", "type") or "").upper() or None, "order_type": g("order_type") if kind == "order" else None,
            "lots": g("lots", "volume"), "entry": g("entry", "price_open", "price"), "sl": g("sl"), "tp": g("tp"),
            "profit": g("profit") if kind == "position" else None, "time": g("open_time", "placed_time", "time_setup", "time"),
            "signal_id": g("signal_id", "comment") if g("signal_id") else None,
            "sender": r.get("sender") if isinstance(r.get("sender"), dict) else None}


def _journal_row(t: dict, kind: str) -> dict:
    return {"ticket": t.get("ticket") or t.get("id"), "symbol": t.get("symbol"), "direction": str(t.get("direction") or "").upper() or None,
            "order_type": None, "lots": t.get("lots"), "entry": t.get("entry"), "sl": t.get("sl"), "tp": t.get("tp"),
            "profit": t.get("profit") if kind == "position" else None, "time": t.get("open_time"), "signal_id": t.get("signal_id"),
            "sender": t.get("sender") if isinstance(t.get("sender"), dict) else None}


@router.get("/account")
def account(id: str = ""):
    """ONE account: the broker's own figures, its open positions, pending orders and closed
    trades. Rows of another account are never included."""
    d = _accounts()
    every = d["accounts"] + d["disconnected"]
    a = next((x for x in every if x.id == id), None) if id else (d["accounts"][0] if d["accounts"] else None)
    if a is None:
        if id:
            raise HTTPException(404, "no such account (it may have disconnected)")
        return {"as_of": _now(), "account": None, "mode": d["mode"], "note": d["note"], "rule": d["rule"], "position_rule": acct.POSITION_RULE,
                "positions": [], "orders": [], "closed": [], "disconnected": jsonable(d["disconnected"])}
    try:
        seen, trades = set(), []
        for t in _trades_status("open") + _trades_status("pending") + _trades_raw():
            if t.get("id") not in seen:
                seen.add(t.get("id"))
                trades.append(t)
        jerr = ""
    except ProviderError as exc:
        trades, jerr = [], str(exc)
    mine, attribution = acct.journal_for(a, d["_logins"].get(a.id, ""), d["_total"], trades)
    emb = d["_embedded"].get(a.id) or {}
    if isinstance(emb.get("positions"), list):
        positions, psrc = [_position_row(r, "position") for r in emb["positions"] if isinstance(r, dict)], "account row · positions (reporter heartbeat)"
    else:
        positions, psrc = [_journal_row(t, "position") for t in mine if str(t.get("status")) == "open"], "SignalMesh trade journal, status open · " + attribution
    if isinstance(emb.get("orders"), list):
        orders, osrc = [_position_row(r, "order") for r in emb["orders"] if isinstance(r, dict)], "account row · orders (reporter heartbeat)"
    else:
        orders, osrc = [_journal_row(t, "order") for t in mine if str(t.get("status")) == "pending"], "SignalMesh trade journal, status pending · " + attribution
    closed = [trade_row(t) for t in mine if str(t.get("status")) in ("closed", "cancelled")]
    # position-source-v1: the four kinds, each with its own state, count and source. `positions` / `orders` stay what
    # they were (the rows on screen); `positions_kind` / `orders_kind` say which of the two kinds those rows are.
    path = get_settings().accounts_path or "the per-account route"
    jpos = [_journal_row(t, "position") for t in mine if str(t.get("status")) == "open"]
    jord = [_journal_row(t, "order") for t in mine if str(t.get("status")) == "pending"]
    sets = {"broker_positions": {**acct.broker_set(emb.get("positions"), "position", path, emb.get("as_of")),
                                 "rows": positions if isinstance(emb.get("positions"), list) else []},
            "broker_orders": {**acct.broker_set(emb.get("orders"), "order", path, emb.get("as_of")),
                              "rows": orders if isinstance(emb.get("orders"), list) else []},
            "journal_positions": {**acct.journal_set(jpos, "open", attribution, jerr), "rows": jpos},
            "journal_orders": {**acct.journal_set(jord, "pending", attribution, jerr), "rows": jord}}
    return jsonable({"as_of": _now(), "read_at": d["read_at"], "mode": d["mode"], "note": d["note"], "rule": d["rule"], "account": a,
                     "position_rule": acct.POSITION_RULE, **sets,
                     "positions_kind": "BROKER_REPORTED" if isinstance(emb.get("positions"), list) else "SIGNALMESH_JOURNAL",
                     "orders_kind": "BROKER_REPORTED" if isinstance(emb.get("orders"), list) else "SIGNALMESH_JOURNAL",
                     "positions": positions, "positions_source": psrc, "orders": orders, "orders_source": osrc,
                     "closed": closed, "closed_source": "SignalMesh trade journal, status closed/cancelled · " + attribution,
                     "counts": {"positions": len(positions), "orders": len(orders), "closed": len(closed)},
                     "journal_error": jerr, "kind": "BROKER ACCOUNT — broker-reported values. Not SignalMesh calculations, not recommendations."})


SENDER_CARDS_RULE = ("sender-cards-v1: GET /api/v1/sources/senders handed over as it is — the cards, tables and lines are SignalMesh's own "
                     "(its rule signal-senders-v1); the terminal adds no rate, no total, no rank and no colour, and never adds two lines together. "
                     "A break-even is the PLANNED one. NOT_BUILT = this platform build has no such route · NOT_LOADED = still being counted · "
                     "FAULT = the platform could not read its cards · NOT_READ = the terminal's read failed. None of these means \"no sender has posted\"")


def _sender_cards() -> dict:
    """The platform's signal-sender cards for the Performance tab, reshaped by nothing: a state word, then its payload."""
    try:
        raw = _cached("sources_senders", lambda: provider().sources_senders(), ttl=120)
    except ProviderError as exc:
        if exc.status == 404:
            return {"state": "NOT_BUILT", "terminal_rule": SENDER_CARDS_RULE, "cards": [],
                    "note": "NOT AVAILABLE on this platform build — GET /api/v1/sources/senders arrived in platform 5.233"}
        return {"state": "NOT_READ", "terminal_rule": SENDER_CARDS_RULE, "cards": [], "note": f"NOT READ — the sender cards could not be read from SignalMesh: {exc}"}
    if not isinstance(raw, dict):
        return {"state": "NOT_READ", "terminal_rule": SENDER_CARDS_RULE, "cards": [], "note": "NOT READ — SignalMesh's answer was not an object"}
    if raw.get("fault"):
        state, note = "FAULT", f"SignalMesh could not read its sender cards and says why: {raw['fault']}"
    elif raw.get("loaded") is not True:
        state, note = "NOT_LOADED", "STILL BEING COUNTED — SignalMesh has not finished counting its sender cards; this is not \"no sender has posted\""
    else:
        state, note = "OK", ""
    return {**raw, "state": state, "note": note, "terminal_rule": SENDER_CARDS_RULE, "cards": raw.get("cards") if isinstance(raw.get("cards"), list) and state == "OK" else []}


@router.get("/performance")
def performance():
    try:
        stats = _cached("stats", lambda: provider().stats())
        portfolio = _cached("portfolio", lambda: provider().portfolio())
    except ProviderError as exc:
        raise _err(exc)
    ea = {}
    try:
        ea = _cached("ea_perf", lambda: provider().ea_performance())
    except ProviderError as exc:
        ea = {"error": str(exc)}
    return {"as_of": _now(), "stats": stats, "portfolio": portfolio, "ea_performance": ea, "senders": _sender_cards(),
            "evidence_law": "n<20 = luck, ~100 to judge (SignalMesh Evidence Law) — stats.low_sample says so"}


@router.get("/news")
def news(symbol: str = ""):
    s = get_settings()
    syms = watch_symbols()
    out = {"as_of": _now(), "state": _news_rows(syms)}
    sym = symbol.strip().upper() or s.default_symbol
    try:
        out["facts"] = _cached(f"news_facts:{sym}", lambda: provider().news_facts(sym))
    except ProviderError as exc:
        out["facts"] = {"error": str(exc)}
    try:
        sc = _cached("macro_scorecard", lambda: provider().macro_scorecard(), ttl=120)
        out["macro"] = {k: sc.get(k) for k in ("rule", "as_of", "calendar", "usd_rows", "coverage", "direction_rule", "authority") if k in sc}
    except ProviderError as exc:
        out["macro"] = {"error": str(exc)}
    try:
        out["events_next_12h"] = ((_snapshot(sym).get("snapshot") or {}).get("news") or {}).get("events_next_12h") or []
    except ProviderError:
        out["events_next_12h"] = []
    return out


# ---------------------------------------------------------------- economic calendar (platform 5.236) — reshape only, GET only
# The calendar is a slow feed: its rows change when the platform's fetch runs (its own limit is hours) and when a release
# prints its `actual`. Three minutes keeps a just-released figure from being hidden for long, and is one upstream read for
# every chart and every News tab in that time (the cache key has no symbol: "for this symbol" is worked out after the cache).
CALENDAR_TTL_S = 180.0
CALENDAR_NOT_BUILT_TTL_S = 60.0     # a platform that gains the route is seen within the minute
CALENDAR_MAX_H = 24 * 14            # the platform's own cap, each way
CALENDAR_ROW_CAP = 500              # the platform returns at most this many rows, oldest first
CALENDAR_RULE = ("terminal-calendar-v1: GET /api/v1/news/calendar handed over row for row (its rule news-calendar-v1). forecast / previous / actual are the "
                 "feed's own strings, verbatim; null is UNKNOWN — not zero, and for `actual` before the release: not yet. The terminal adds only "
                 "`for_symbol` (the event's affected_symbols contains the chart's symbol) and the words below; it converts, ranks and filters nothing. "
                 "calendar.state is the FETCH clock: when it is not FRESH the list may be incomplete and an empty list is UNKNOWN, never \"no news\". "
                 "Not a direction; gates nothing. NOT_BUILT = this SignalMesh build has no calendar route · NOT_READ = the terminal's read failed")


def _calendar_raw(back: int, ahead: int) -> dict:
    def fn():
        try:
            return {"ok": True, "raw": provider().news_calendar(back, ahead)}
        except ProviderError as exc:
            if exc.status == 404:
                return {"ok": False}
            raise
    return cache().get_or_compute(f"news_calendar:{back}:{ahead}", fn, ttl_for=lambda v: CALENDAR_TTL_S if v["ok"] else CALENDAR_NOT_BUILT_TTL_S)


def us_news_today(now: float | None = None) -> str:
    """One line for the US Index Open message: today's high-impact USD events (New York day, to the cash close), from the same
    calendar answer the News table reads. INFORMATION ONLY — it is not a condition of the study. A calendar that cannot be
    read or is not FRESH says NOT AVAILABLE: missing news is never "no news" (Freshness Law)."""
    import time as _t
    from zoneinfo import ZoneInfo
    now = _t.time() if now is None else now
    na = "US news today: NOT AVAILABLE ({}) — unknown is not 'no news'"
    try:
        got = _calendar_raw(168, 168)
    except ProviderError:
        return na.format("the calendar could not be read")
    raw = got.get("raw") if got.get("ok") else None
    if not isinstance(raw, dict) or not isinstance(raw.get("events"), list):
        return na.format("no calendar answer")
    state = str((raw.get("calendar") or {}).get("state") or "UNKNOWN").upper() if isinstance(raw.get("calendar"), dict) else "UNKNOWN"
    if state != "FRESH":
        return na.format(f"calendar {state}")
    ny = datetime.fromtimestamp(now, ZoneInfo("America/New_York"))
    start, end = ny.replace(hour=0, minute=0, second=0, microsecond=0).timestamp(), ny.replace(hour=16, minute=0, second=0, microsecond=0).timestamp()
    rows = sorted((int(e["epoch"]), str(e.get("title") or "event")) for e in raw["events"]
                  if isinstance(e, dict) and str(e.get("currency")).upper() == "USD" and str(e.get("impact")).lower() == "high"
                  and isinstance(e.get("epoch"), (int, float)) and start <= e["epoch"] <= end)
    if not rows:
        return "US high-impact news today: none listed"
    said = [f"{title[:34]} {datetime.fromtimestamp(ts, timezone.utc):%H:%M} UTC{' (out)' if ts <= now else ''}" for ts, title in rows[:3]]
    return "US high-impact news today: " + " · ".join(said) + (f" · +{len(rows) - 3} more" if len(rows) > 3 else "")


CALENDAR_ACTUALS_MIN_RELEASED = 5   # fewer released events than this in one answer is too few to say the feed sends no actuals
CALENDAR_ACTUALS_RULE = ("actual_coverage is COUNTED from this answer, never assumed: released = the event's time is not after this read; "
                         "SOME = at least one released event carries a non-empty actual; "
                         f"NONE = {CALENDAR_ACTUALS_MIN_RELEASED} or more released events and not one carries an actual (this feed has sent none in this window); "
                         f"UNKNOWN = fewer than {CALENDAR_ACTUALS_MIN_RELEASED} released events — too few to say. A missing actual is UNKNOWN, never zero; the feed's `actual` is never filled in. "
                         "A row's separate `official_actual` (platform 5.244) and `mt5_actual` (mt5-calendar-v1) are other sources' readings, counted nowhere here")


def actual_coverage(events: list[dict], now_epoch: float) -> dict:
    """How many RELEASED events of one calendar answer carry an actual at all. An event is released when its own time
    (epoch) is not after `now_epoch`; a row with no usable epoch counts only when the platform itself says released."""
    released = seen = 0
    for e in events:
        t = e.get("epoch")
        is_released = (t <= now_epoch) if isinstance(t, (int, float)) and not isinstance(t, bool) else e.get("released") is True
        if not is_released:
            continue
        released += 1
        a = e.get("actual")
        seen += a is not None and str(a).strip() != ""
    state = "SOME" if seen > 0 else "NONE" if released >= CALENDAR_ACTUALS_MIN_RELEASED else "UNKNOWN"
    return {"actuals_seen": seen, "released_count": released, "actual_coverage": state}


@router.get("/calendar")
def calendar(symbol: str = "", hours_back: int = 168, hours_ahead: int = 168):
    """The economic calendar for the chart's event marks and the News & Events table. The platform's rows, reshaped by nothing."""
    sym = symbol.strip().upper()
    back, ahead = max(0, min(int(hours_back), CALENDAR_MAX_H)), max(1, min(int(hours_ahead), CALENDAR_MAX_H))
    base = {"rule": CALENDAR_RULE, "symbol": sym or None, "hours_back": back, "hours_ahead": ahead, "read_at": _now(), "is_fixture": provider().is_fixture,
            "events": [], "count": 0, "calendar": {"state": "UNKNOWN", "age_min": None, "max_age_min": None, "last_post_at": None, "source": None},
            "calendar_fresh": False, "empty_means": "UNKNOWN", "maybe_truncated": False,
            "actuals_seen": 0, "released_count": 0, "actual_coverage": "UNKNOWN", "actual_coverage_rule": CALENDAR_ACTUALS_RULE,
            "mt5": None, "mt5_events": []}
    try:
        got = _calendar_raw(back, ahead)
    except ProviderError as exc:
        return {**base, "state": "NOT_READ", "note": f"NOT READ — the economic calendar could not be read from SignalMesh: {exc}"}
    if not got["ok"]:
        return {**base, "state": "NOT_BUILT", "note": "this SignalMesh build has no calendar route — GET /api/v1/news/calendar arrived in platform 5.236"}
    raw = got["raw"]
    if not isinstance(raw, dict) or not isinstance(raw.get("events"), list):
        return {**base, "state": "NOT_READ", "note": "NOT READ — SignalMesh's calendar answer was not in the news-calendar-v1 shape"}
    cal = raw.get("calendar") if isinstance(raw.get("calendar"), dict) else {}
    state = str(cal.get("state") or "UNKNOWN").upper()
    fresh = state == "FRESH"
    events = []
    for e in raw["events"]:
        if not isinstance(e, dict):
            continue
        affected = e.get("affected_symbols") if isinstance(e.get("affected_symbols"), list) else []
        # every field as sent (unknown keys pass through); only for_symbol is added
        events.append({**e, "affected_symbols": affected, "for_symbol": (sym in {str(a).upper() for a in affected}) if sym else None})
    note = "" if fresh else f"calendar {state} — list may be incomplete" + ("" if events else "; an empty list is UNKNOWN, not \"no events\"")
    return {**base, "state": "OK", "platform_rule": raw.get("rule"), "as_of": raw.get("as_of"), "from": raw.get("from"), "to": raw.get("to"),
            "events": events, "count": len(events), **actual_coverage(events, time.time()),
            "calendar": {**{k: cal.get(k) for k in ("age_min", "max_age_min", "last_post_at", "source")}, "state": state},
            "calendar_fresh": fresh, "empty_means": "NO_EVENTS_IN_WINDOW" if fresh else "UNKNOWN",
            "maybe_truncated": len(raw["events"]) >= CALENDAR_ROW_CAP,
            "official": raw.get("official") if isinstance(raw.get("official"), dict) else None,
            # platform mt5-calendar-v1, NEW keys: MT5's own calendar values (source "mt5"), beside the feed's and never in place of it.
            # Passed on as sent; a malformed key is dropped (None / []), an older platform has none. Not counted into actual_coverage.
            "mt5": raw.get("mt5") if isinstance(raw.get("mt5"), dict) else None,
            "mt5_events": [m for m in raw["mt5_events"] if isinstance(m, dict)] if isinstance(raw.get("mt5_events"), list) else [],
            "note": note, "platform_note": raw.get("note")}


# ---------------------------------------------------------------- outlook views (platform 5.210) — reshape only, GET only
OUTLOOK_TTL_S = 60.0          # closed DAILY candles and a ledger the sweeper writes at most every ten minutes
TURNING_POINTS_TTL_S = 300.0  # a stored test record: it changes only when a new skill test is run


def _outlook_view(key: str, which: str, read, reshape, ttl: float) -> dict:
    """One platform read, reshaped. A 404 from the platform is the named state NOT BUILT (kept as briefly as an answer,
    so a platform that gains the route is seen within the minute); any other failure is an error, said as one."""
    def fn():
        try:
            return reshape(read())
        except ProviderError as exc:
            if exc.status == 404:
                return ov.not_built(which)
            raise
    try:
        d = _cached(key, fn, ttl)
    except ProviderError as exc:
        raise _err(exc)
    return {**d, "read_at": _now(), "is_fixture": provider().is_fixture}


@router.get("/outlook")
def outlook(symbol: str = ""):
    """Market Outlook for one instrument: where price HAS been heading, the level where it gets interesting, the daily
    close that would prove the reading wrong, and the system's counted record. The platform's answers, word for word."""
    sym = symbol.strip().upper() or get_settings().default_symbol
    return _outlook_view(f"outlook:{sym}", "outlook", lambda: provider().market_outlook(sym),
                         lambda p: ov.market_outlook(p, sym, decimals_for), OUTLOOK_TTL_S)


@router.get("/call-ledger")
def call_ledger():
    """The system's own daily-trend calls and their scoreboard. Nobody types these; the platform's sweeper writes them."""
    return _outlook_view("call-ledger", "ledger", lambda: provider().ledger_system(),
                         lambda p: ov.system_ledger(p, decimals_for), OUTLOOK_TTL_S)


@router.get("/turning-points")
def turning_points():
    """The Turning Point test record: the score of an old exam, not a reading of today's market."""
    return _outlook_view("turning-points", "turning_points", lambda: provider().turning_points(),
                         lambda p: ov.turning_points(p, decimals_for), TURNING_POINTS_TTL_S)


@router.get("/sources")
def sources():
    s = get_settings()
    p = provider()
    out = {"as_of": _now(), "provider": {"name": p.name, "is_fixture": p.is_fixture}, "feeds": [], "evidence": {}}
    for sym in watch_symbols():
        for tf in TFS:
            try:
                c = _cached(f"src:{sym}:{tf}", lambda: p.candles(sym, tf, 2), ttl=60)
                last = (c.get("candles") or [{}])[-1]
                out["feeds"].append({"symbol": sym, "tf": tf, "state": shown_state(c),
                                     "age_min": (c.get("freshness") or {}).get("age_min"), "limit_min": (c.get("freshness") or {}).get("limit_min"),
                                     "newest_bar": (c.get("freshness") or {}).get("newest_bar"), "last_ts": last.get("ts"),
                                     "source": last.get("source") or "", "source_kind": source_kind(last.get("source"))[0],
                                     "source_warning": source_kind(last.get("source"))[1],
                                     "platform_label": c.get("price_source"), "count_known": c.get("count")})
            except ProviderError as exc:
                out["feeds"].append({"symbol": sym, "tf": tf, "state": exc.state, "error": str(exc)})
    try:
        out["evidence"] = _cached("sources_evidence", lambda: p.sources_evidence(), ttl=120)
    except ProviderError as exc:
        out["evidence"] = {"error": str(exc)}
    kinds = {f.get("source_kind") for f in out["feeds"] if f.get("source_kind")}
    out["source_rule"] = "provenance = the per-candle `source` field (authority); the platform_label is SignalMesh's static price_source line"
    out["verdict"] = ("ALL MT5 REPORTER" if kinds == {"mt5_reporter"} else
                      "NO FEEDS" if not kinds else f"NOT ALL BROKER DATA — kinds seen: {', '.join(sorted(kinds))}")
    return out


def _v18_accounts() -> dict:
    """Which account SignalMesh's OWN journal ties to v18: the account_login of /api/v1/trades rows whose signal_id is a
    v18 signal's (/api/v1/signals?system=v18). SignalMesh's account rows name no role, so nothing else can say; when no
    such row exists the answer is "not identified" — never a guess, and never an account number typed here."""
    try:
        sigs = _cached("signals:v18", lambda: provider().signals(200, "v18"), ttl=60)
        trades = _trades_raw()
    except ProviderError as exc:
        return {"logins": None, "error": str(exc)}
    ids = {str(s.get("signal_id")) for s in sigs if isinstance(s, dict) and str(s.get("system") or "") == "v18" and s.get("signal_id")}
    logins = sorted({str(t.get("account_login")) for t in trades if t.get("account_login") not in (None, "") and str(t.get("signal_id") or "") in ids})
    return {"logins": logins, "error": ""}


@router.get("/system")
def system():
    s = get_settings()
    p = provider()
    out = {"as_of": _now(), "adapter": {"version": __version__, "env": s.env, "provider": p.name, "is_fixture": p.is_fixture,
                                          "cache": cache().stats(), "memory": _memory(), "upstream_requests": _upstream_requests(), "poll_s": s.poll_s, "signalmesh_url": s.signalmesh_url if p.name == "signalmesh" else None},
           "upstream": p.readiness(), "execution": {"enabled": s.execution_enabled, "phase": s.execution_phase, "can_place": False,
                                                    "gates": _execution_gates(), "readiness": _execution_readiness()}}
    try:
        out["portfolio"] = _cached("portfolio", lambda: p.portfolio())
    except ProviderError as exc:
        out["portfolio"] = {"error": str(exc)}
    try:
        me = _cached("macro_engine", lambda: p.macro_engine(), ttl=60)
        # scalar summary only — the full engine context is tens of KB
        out["macro_engine"] = {k: v for k, v in me.items() if not isinstance(v, (dict, list))}
        out["macro_engine"]["sections"] = sorted(k for k, v in me.items() if isinstance(v, (dict, list)))
    except ProviderError as exc:
        out["macro_engine"] = {"error": str(exc)}
    # readiness-v1: SignalMesh's macro words with WHAT they are ready for; never an execution state
    out["macro_reading"] = ready.macro_state(out["macro_engine"])
    out["readiness_rule"] = ready.RULE
    # the readiness summary: five rows, each computed from what was just read (accounts, the journal join, the gate list)
    try:
        accts, aerr = _accounts(), ""
    except ProviderError as exc:
        accts, aerr = None, str(exc)
    out["readiness"] = ready.summary(accts, aerr, _v18_accounts(), out["execution"]["readiness"])
    out["telegram"] = notifier().status()        # telegram-notice-v2: state, counts and Telegram's own verdicts — never the token or the chat id
    return out


# ------------------------------------------------------------------ forecast journal (the terminal's own store)
def journal() -> fj.Journal | None:
    """The terminal's own SQLite file (SMT_JOURNAL_PATH). None when no path is configured."""
    global _journal
    if _journal is None and get_settings().journal_path:
        _journal = fj.Journal(get_settings().journal_path)
    return _journal


def _journal_bars(sym: str, tf: str) -> list[dict]:
    """Closed bars for the recorder and the forecasting studies. One upstream read a minute per series
    at most (a closed bar does not change), shared by the recorder, the ranking and the chart study."""
    if tf == "1w":
        return _smc_bars(sym, tf)[0]
    p = provider()
    if tf == "1d":
        return pattern_studies.bars_from(_cached(f"candles:{sym}:1d:1000", lambda: p.candles(sym, "1d", 1000), ttl=300))
    # an hour or four-hour bar closes rarely: the recorder (Wolfe, Elliott) re-reads those series every five minutes, not every minute
    # (pattern_studies.bars_from: the same bars plus MT5 tick volume, which range-revert-v1 weights its VWAP with — chart and journal see the same bars)
    return pattern_studies.bars_from(_cached(f"fc:{sym}:{tf}", lambda: p.candles(sym, tf, 500), ttl=55 if tf in ("1m", "5m", "15m", "30m") else 290))


def _stored_tfs(sym: str) -> list[str]:
    return next((i.get("timeframes") or [] for i in _discovered()["instruments"] if i["symbol"] == sym), [])


def _daily_forecast(sym: str) -> dict:
    """daily-forecast-v1 for one instrument, from closed 1d + closed 15m (else 1h) bars, 4h for the snap."""
    def fn():
        import time as _t
        tfs = _stored_tfs(sym)
        itf = next((t for t in ("15m", "1h") if t in tfs), None)
        if "1d" not in tfs or itf is None:
            return {"symbol": sym, "state": "NOT_AVAILABLE", "note": f"SignalMesh stores no {'daily' if '1d' not in tfs else '15m / 1h'} bars for {sym}",
                    "method_version": fc.DAILY_VERSION, "methodology": fc.METHODOLOGY, "scenarios": [], "history": [], "outlooks": {}, "confidence": "UNKNOWN"}
        now = _t.time()
        daily = rec.closed_only(_journal_bars(sym, "1d"), "1d", now)
        intra = rec.closed_only(_journal_bars(sym, itf), itf, now)
        h4 = rec.closed_only(_journal_bars(sym, "4h"), "4h", now) if "4h" in tfs else []
        return fc.daily_forecast(sym, daily, intra, itf, h4)
    return _cached(f"fcd:{sym}", fn, ttl=30)


@router.get("/forecast/daily")
def forecast_daily(symbol: str):
    """DAILY FORECAST TOP / BOTTOM (daily-forecast-v1) — the terminal's own display-only study, ported from
    Shyam's Pine script (ADR projection). Closed bars only. Never an engine input; places no order."""
    sym = symbol.strip().upper()
    try:
        out = dict(_daily_forecast(sym))
    except ProviderError as exc:
        raise _err(exc)
    out["as_of"] = _now()
    out["decimals"] = decimals_for(sym, out.get("last"))
    j = journal()
    out["journal"] = [g for g in (j.stats() if j else []) if g["module"] == "daily-forecast" and g["symbol"] == sym]
    return out


@router.get("/forecast/ranking")
def forecast_ranking(symbol: str = ""):
    """ASSET RANKING TABLE (rotation-v1) — every instrument SignalMesh stores, ranked by the room left in
    today's normal range, as in Shyam's rotation ladder. A ranking, not a signal; not journalled."""
    import time as _t

    def fn():
        syms = watch_symbols()

        def one(s):
            try:
                f = _daily_forecast(s)
            except ProviderError as exc:
                f = {"state": "NOT_AVAILABLE", "note": str(exc)}
            return {"symbol": s, "forecast": f, "through_close_utc": f.get("through_close_utc")}
        with ThreadPoolExecutor(max_workers=6) as ex:
            return list(ex.map(one, syms))
    try:
        rows = _cached("fc:ranking-rows", fn, ttl=30)
    except ProviderError as exc:
        raise _err(exc)
    out = fc.ranking(rows, int(_t.time()), symbol.strip().upper())
    out["as_of"] = _now()
    return out


def _journal_symbols(tf: str) -> list[str]:
    """Every instrument SignalMesh stores this timeframe for (a week is built from stored daily bars)."""
    need = "1d" if tf == "1w" else tf
    watch = set(watch_symbols())
    return [i["symbol"] for i in _discovered()["instruments"] if i["symbol"] in watch and need in (i.get("timeframes") or [])]


@router.get("/gaps")
def gaps():
    """GAP UP / GAP DOWN (gap-v2) for every Market Watch instrument with stored 15m bars: the open after a break in trading
    against the close before it, from the closed bars the recorder already reads (no extra upstream series). Display only."""
    import time as _t

    def one(sym: str) -> dict:
        try:
            return _cached(f"gap:{sym}", lambda: gap_read.read(sym, _journal_bars(sym, "15m"), _t.time()), ttl=60)
        except ProviderError as exc:
            return {"symbol": sym, "state": "NOT_AVAILABLE", "word": "NOT AVAILABLE", "note": f"{exc.state}: {exc}", "current": False, "rule": gap_read.RULE}
        except Exception as exc:  # noqa: BLE001 — one instrument's fault is its own row, never the list's
            return {"symbol": sym, "state": "NOT_AVAILABLE", "word": "NOT AVAILABLE", "note": f"{type(exc).__name__}: {exc}", "current": False, "rule": gap_read.RULE}

    try:
        syms = _journal_symbols("15m")
    except ProviderError as exc:
        raise _err(exc)
    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(one, syms))
    return {"as_of": _now(), "rule": gap_read.RULE, "kind": gap_read.KIND,
            "method": ("a gap needs a BREAK in trading of 45 minutes or more: gap = the OPEN of the first closed 15m bar after the break minus the CLOSE of the last bar "
                       f"before it; under {gap_read.FLAT_ATR} of a normal 15m bar's range = FLAT; NOT CONFIRMED until {gap_read.CONFIRM_BARS} bars have closed since the open "
                       "(the bars are bid prices: a wide opening spread alone can look like a gap); FILLED = price traded back to the prior close; "
                       "a market that trades without a break reads NO BREAK"),
            "rows": rows}


@router.get("/gaps/history")
def gaps_history(symbol: str):
    """The chart indicator "Gap up / gap down": every gap at the newest session opens the stored 15m bars hold, each with the
    time it was filled or how far price still is from the prior close. Same rule as /gaps (gap-v2). Display only; nothing is recorded."""
    import time as _t

    sym = symbol.strip().upper()
    try:
        out = dict(_cached(f"gaph:{sym}", lambda: gap_read.history(sym, _journal_bars(sym, "15m"), _t.time()), ttl=60))
    except ProviderError as exc:
        raise _err(exc)
    out["as_of"] = _now()
    out["decimals"] = decimals_for(sym, out["rows"][-1]["open"] if out["rows"] else None)
    return out


def recorder() -> rec.Recorder | None:
    global _recorder
    j = journal()
    if _recorder is None and j is not None:
        s = get_settings()
        # the demo module exists only beside the fixture provider, which production refuses
        modules = [fc.DailyForecastModule(), pattern_studies.WolfeModule(), pattern_studies.ElliottModule(), swingsetups.SwingSetupModule(), zigzag.ZigZagPullbackModule(), fibplan.FibPlanModule()] + strategies.modules() + [v18_svc.V18JournalModule(k, _v18_compute) for k in ("PULLBACK", "SMART_SCALP")] + _v18_variant_modules() + ([rec.FixtureDemoModule()] if provider().is_fixture else [])
        _recorder = rec.Recorder(j, _journal_bars, _journal_symbols, s.journal_interval_s, modules, on_new=notifier().journal_forecast)
    return _recorder


def start_recorder() -> None:
    """Called once when the server starts. No journal path, or SMT_JOURNAL_RECORDER=false: nothing runs."""
    try:
        notifier().start()          # a worker thread only when a token and a chat id are set; otherwise nothing
    except Exception:  # noqa: BLE001 — the notices can never stop a recorder
        logging.getLogger("signalmesh_terminal.telegram").exception("telegram notices not started (the recorders are unaffected)")
    r = recorder()
    if r is not None and get_settings().journal_recorder:
        r.start()
    # the v18 recorder is separate (SMT_V18_RECORDER, on by default); whatever happens to it can never
    # stop or delay the forecast journal's recorder above, which the box relies on
    if get_settings().v18_recorder:
        try:
            v = v18_recorder()
            if v is not None:
                v.start()
        except Exception:  # noqa: BLE001
            logging.getLogger("signalmesh_terminal.v18").exception("v18 recorder not started (the journal recorder is unaffected)")


_JOURNAL_WALL = ("TERMINAL STUDIES — forecast journal. Display-only analysis recorded by the terminal in its own store. "
                 "Not SignalMesh signals, not broker orders, an input to nothing. Every entry, stop and target is a HYPOTHETICAL ANALYSIS LEVEL.")


@router.get("/journal")
def journal_view(module: str = "", symbol: str = "", tf: str = "", limit: int = Query(200, ge=1, le=1000)):
    """FORECAST JOURNAL (journal-v1, score-v1): the append-only record of the terminal's own
    display-only forecasts, each with what closed candles later did to it, and hit rates per
    module / symbol / timeframe WITH the sample size. Reading this route writes nothing."""
    base = {"as_of": _now(), "kind": "TERMINAL STUDY — not SignalMesh engine output", "wall": _JOURNAL_WALL, "level_label": fj.LEVEL_LABEL,
            "rules": fj.RULES, "sample_rule": {"luck_below": fj.LUCK_BELOW, "judge_from": fj.JUDGE_FROM},
            "journal_version": fj.JOURNAL_VERSION, "score_version": fj.SCORE_VERSION}
    j = journal()
    if j is None:
        return {**base, "state": "NOT_CONFIGURED", "note": "no journal file is configured (SMT_JOURNAL_PATH) — nothing is recorded",
                "store": None, "recorder": None, "stats": [], "rows": []}
    r = recorder()
    info = j.info()
    return {**base, "state": info["state"], "store": info, "recorder": r.status() if r else None,
            "audit": j.audit(), "stats": j.stats(), "rows": j.forecasts(module, symbol, tf, limit),
            "filter": {"module": module, "symbol": symbol.upper(), "tf": tf, "limit": limit}}


# ------------------------------------------------------------------ execution (dark)
@router.get("/execution/modes")
def execution_modes():
    s = get_settings()
    return {"as_of": _now(), "enabled": s.execution_enabled, "phase": s.execution_phase, "can_place": False,
            "modes": [b.describe() for b in BROKERS.values()],
            "gates": [{"gate": g, "state": "NOT BUILT"} for g in GATES],
            "readiness": _execution_readiness(),
            "architecture": "one SignalMesh signal -> one broker-neutral OrderIntent -> MT5 or cTrader adapter translate(); place() refuses in every adapter",
            "rules": ["explicit user approval per order", "duplicate-order protection on signal_id",
                      "position reconciliation before placing", "SignalMesh risk checks", "no automatic trading"]}


class TicketRequest(BaseModel):
    symbol: str
    mode: str = "MANUAL"


@router.post("/execution/ticket")
def execution_ticket(req: TicketRequest):
    sym = req.symbol.strip().upper()
    broker = BROKERS.get(req.mode.upper())
    if broker is None:
        raise HTTPException(400, f"unknown mode {req.mode}")
    try:
        snap = _snapshot(sym)
        sigs = _signals()
    except ProviderError as exc:
        raise _err(exc)
    dv = decision_view(provider().name, sym, snap, sigs)
    plan = PlanForTicket(symbol=sym, direction=(dv.order_type or "").split()[0] if dv.order_type else "",
                         order_type=dv.order_type or "", entry=dv.entry or 0.0, sl=dv.sl or 0.0, tp1=dv.tp1, tp2=dv.tp2,
                         rr1=dv.rr1, signal_id=dv.signal.signal_id if dv.signal else "", engine_status=dv.engine_status)
    try:
        return broker.ticket(plan, dv.decimals)
    except ExecutionRefused as exc:
        raise HTTPException(403, str(exc))


class PlaceRequest(BaseModel):
    symbol: str
    mode: str
    approval: str = ""


@router.post("/execution/place")
def execution_place(req: PlaceRequest):
    broker = BROKERS.get(req.mode.upper())
    if broker is None:
        raise HTTPException(400, f"unknown mode {req.mode}")
    plan = PlanForTicket(symbol=req.symbol.upper(), direction="", order_type="", entry=0.0, sl=0.0, tp1=None, tp2=None,
                         rr1=None, signal_id="", engine_status="")
    try:
        broker.place(plan, req.approval)
    except ExecutionRefused as exc:
        raise HTTPException(403, str(exc))
    raise HTTPException(403, "execution is disabled in this phase")   # unreachable by design


# ------------------------------------------------------------------ BROTHER SNIPER v18 (the Pine, recalculated here)
class V18ConfigError(RuntimeError):
    """SMT_V18_INPUTS is not a valid set of the Pine's inputs. Reported as INVALID_CONFIG, never a 500."""


def _v18_inputs() -> dict:
    """SMT_V18_INPUTS: a JSON object of the Pine's own input names with values of the Pine's types."""
    raw = get_settings().v18_inputs.strip()
    if not raw:
        return {}
    try:
        d = json.loads(raw)
    except ValueError as exc:
        raise V18ConfigError(f"SMT_V18_INPUTS is not JSON: {exc}") from exc
    if not isinstance(d, dict):
        raise V18ConfigError("SMT_V18_INPUTS must be a JSON object of Pine input names")
    unknown = sorted(set(d) - set(v18_engine.DEFAULTS))
    if unknown:
        raise V18ConfigError(f"SMT_V18_INPUTS names inputs the Pine does not have: {', '.join(unknown)}")
    for k, v in d.items():
        want = type(v18_engine.DEFAULTS[k])
        ok = isinstance(v, want) and not (want is not bool and isinstance(v, bool)) or (want is float and isinstance(v, int) and not isinstance(v, bool))
        if not ok:
            raise V18ConfigError(f"SMT_V18_INPUTS {k}: expected {want.__name__}, got {type(v).__name__}")
    return d


_v18_fail: dict = {}          # failed upstream reads, remembered 5 minutes (a missing series is not re-asked every pass)


def _v18_ticker(sym: str) -> str:
    for pair in get_settings().v18_tickers.split(","):
        if "=" in pair:
            k, v = pair.split("=", 1)
            if k.strip().upper() == sym:
                return v.strip().upper()
    return sym


def _v18_populations() -> list[str]:
    """SMT_V18_VARIANTS: the corrected engines that run and record BESIDE the v18.12 port (never instead of it)."""
    out = []
    for x in get_settings().v18_variants.split(","):
        x = x.strip().lower()
        if not x:
            continue
        if x not in v18_svc.VARIANTS:
            raise V18ConfigError(f"SMT_V18_VARIANTS names an engine that does not exist: {x} — known: {', '.join(v18_svc.VARIANTS)}")
        if x not in out:
            out.append(x)
    return out


def _v18_variant_modules() -> list:
    """The Forecast Journal modules of the corrected engines: their own names, their own method version."""
    try:
        pops = _v18_populations()
    except V18ConfigError:
        logging.getLogger("signalmesh_terminal.v18").exception("SMT_V18_VARIANTS refused — only v18.12 records")
        return []
    return [v18_svc.V18JournalModule(k, (lambda sym, tf, _p=pop: _v18_compute_variant(sym, tf, _p)), population=pop)
            for pop in pops if v18_svc.VARIANTS[pop][2] for k in ("PULLBACK", "SMART_SCALP") if k in v18_svc.VARIANTS[pop][1]]


_v18_variant_runs: dict = {}      # (sym, tf) -> (period, {population: result}); written by the SAME computation as v18.12


def _v18_compute_variant(sym: str, tf: str, population: str) -> dict:
    """A corrected engine's result for one chart. It is computed together with the v18.12 result, on the very bars that
    run loaded (no second read of SignalMesh), so asking for it first simply asks for the v18.12 run."""
    if population not in v18_svc.VARIANTS:
        raise V18ConfigError(f"no such v18 engine: {population}")
    if population not in _v18_populations():
        raise V18ConfigError(f"{population} is not switched on (SMT_V18_VARIANTS)")
    base = _v18_compute(sym, tf)
    held = _v18_variant_runs.get((sym, tf))
    if held and held[0] == base["through_bar"] and population in held[1]:
        return held[1][population]
    raise ProviderError(f"{population} was not calculated for {sym} {tf} through this bar", state="NOT_AVAILABLE", status=404)


def _v18_compute(sym: str, tf: str) -> dict:
    s = get_settings()
    p = provider()
    names = {"dxy": s.v18_dxy_symbol.upper(), "yield": s.v18_yield_symbol.upper(), "oil": s.v18_oil_symbol.upper()}

    span = v18_engine.TF_SECONDS[tf]
    period = int((time.time() - 90) // span)          # changes once per chart bar close (+90 s reporter lag)

    def get(symbol, stf, n):
        # The chart's bars and the 1m DXY matter only when a chart bar closes: read once per close (+ a catch-up
        # 2 minutes later); 1h / 4h / 1d / macro every 5 minutes. A failed read is remembered for 5 minutes.
        key = f"v18c:{symbol}:{stf}:{n}" + (f":{period}" if stf in ("1m", tf) else "")
        until = _v18_fail.get(key)
        if until and until[0] > time.time():
            raise until[1]
        try:
            return _cached(key, lambda: p.candles(symbol, stf, n), ttl=120 if stf in ("1m", tf) else 300)
        except ProviderError as exc:
            _v18_fail[key] = (time.time() + 300, exc)
            raise

    def fn():
        bars, ctx, cov = v18_svc.load(get, sym, tf, names)
        if not bars:
            raise ProviderError(f"no closed {tf} bars stored for {sym}", state="NOT_AVAILABLE", status=404)
        dec = decimals_for(sym, bars[-1]["c"])
        out = v18_engine.run(sym, tf, bars, ctx, _v18_inputs(), ticker=_v18_ticker(sym), mintick=10 ** -dec, explain=True)
        out.update(coverage=cov, decimals=dec, parity=v18_svc.PARITY, mintick=10 ** -dec,
                   source=f"SignalMesh closed {tf} bars · per-candle source {bars[-1]['src'] or 'unstated'}",
                   through_bar_utc=v18_svc._iso(out["through_bar"]), calculated_at=_now())
        # the corrected engines run HERE, on the bars and series just loaded for the Pine port: one load, N engine runs
        runs = {}
        for pop in _v18_populations():
            t0 = time.process_time()
            v = v18_engine.run(sym, tf, bars, ctx, _v18_inputs(), ticker=_v18_ticker(sym), mintick=10 ** -dec, fixes=v18_svc.VARIANTS[pop][0])
            v.pop("drawing", None)            # the chart draws the Pine port only; a corrected engine is its fires and tables
            v.update(coverage=cov, decimals=dec, parity=v18_svc.PARITY_1813, mintick=10 ** -dec, source=out["source"],
                     through_bar_utc=out["through_bar_utc"], calculated_at=out["calculated_at"],
                     engine_cpu_ms=round((time.process_time() - t0) * 1000, 1),
                     vs_v1812=v18_svc.compare(out["fires"], v["fires"]))
            runs[pop] = v
        _v18_variant_runs[(sym, tf)] = (out["through_bar"], runs)
        return out
    # one engine run per instrument per chart bar (+ one catch-up), shared by the chart, the journal and the recorder
    return _cached(f"v18:{sym}:{tf}:{period}", fn, ttl=120)


def v18_store() -> v18_svc.Store | None:
    global _v18_store
    s = get_settings()
    if _v18_store is None:
        path = s.v18_path or (str(Path(s.journal_path).parent / "v18_signals.sqlite") if s.journal_path else "")
        if path:
            _v18_store = v18_svc.Store(path)
    return _v18_store


def v18_recorder() -> v18_svc.Recorder | None:
    global _v18_recorder
    st = v18_store()
    if _v18_recorder is None and st is not None:
        s = get_settings()
        tfs = [t.strip().lower() for t in s.v18_tfs.split(",") if t.strip().lower() in v18_engine.TF_SECONDS]
        pins = [x.strip().upper() for x in s.v18_symbols.split(",") if x.strip()]
        try:
            pops = _v18_populations()
        except V18ConfigError:
            logging.getLogger("signalmesh_terminal.v18").exception("SMT_V18_VARIANTS refused — only v18.12 records")
            pops = []
        variants = {pop: (lambda sym, tf, _p=pop: _v18_compute_variant(sym, tf, _p)) for pop in pops}
        _v18_recorder = v18_svc.Recorder(st, _v18_compute, lambda: pins or watch_symbols(), tfs, s.v18_interval_s, variants=variants, on_new=notifier().v18_fire)
    return _v18_recorder


_V18_WALL = ("BROTHER SNIPER v18.12 — the TradingView indicator recalculated by the terminal on SignalMesh's closed bars. "
             "A fire is a record of what the Pine's alert() would have sent; this terminal sends it to no broker, bridge or brain.")


_V1813_WALL = ("BROTHER SNIPER v18.13 — the v18.12 port with named corrections of logic faults found in the Pine. It has NO "
               "TradingView twin: no Pine file runs this logic, so it is judged only on its own live record, never pooled with "
               "v18.12. A fire is a record; this terminal sends it to no broker, bridge or brain.")


def _v18_engine_param(engine: str) -> str:
    e = engine.strip().lower().replace(" ", "+")          # a '+' typed in a query string arrives as a space
    if e in ("", v18_svc.BASE_POPULATION):
        return ""
    if e not in v18_svc.VARIANTS:
        raise HTTPException(400, f"engine must be one of {v18_svc.BASE_POPULATION}, {', '.join(v18_svc.VARIANTS)}")
    return e


@router.get("/v18")
def v18(symbol: str, tf: str = "15m", layers: str = "all", engine: str = ""):
    """The v18 indicator on one chart: fires, drawings and the five tables as of the last CLOSED bar,
    with the data coverage and the parity notes. Display only; reading this route writes nothing.
    engine=v18.13 (or v18.13+pb_fill): the corrected engine's fires and tables for the same bars — no drawing."""
    sym, tf = symbol.strip().upper(), tf.strip().lower()
    if tf not in v18_engine.TF_SECONDS:
        raise HTTPException(400, f"tf must be one of {', '.join(v18_engine.TF_SECONDS)}")
    pop = _v18_engine_param(engine)
    try:
        out = dict(_v18_compute_variant(sym, tf, pop) if pop else _v18_compute(sym, tf))
    except V18ConfigError as exc:
        raise HTTPException(503, {"state": "INVALID_CONFIG", "error": str(exc)})
    except ProviderError as exc:
        raise _err(exc) if exc.status != 404 else HTTPException(404, {"state": exc.state, "error": str(exc)})
    if pop:
        out["wall"] = _V1813_WALL
        return out
    out["wall"] = _V18_WALL
    if layers != "all":
        out.pop("drawing", None)
    return out


_V18_CARD_WALL = ("Terminal's recalculated Pine fire — not a TradingView alert, not a SignalMesh or council decision, no order is sent.")


@router.get("/v18/latest")
def v18_latest(symbol: str):
    """The Decision panel's v18 card: for the instrument on screen, the NEWEST recorded PULLBACK and SMART_SCALP fire of
    each engine (v18.12 — the Pine as it is; v18.13 — corrected, when it runs), read from the fire RECORD the server-side
    recorder writes — the chart's indicator does not have to be on. Each population is its own block; nothing is merged.
    Says plainly when there is nothing to show: no store, recorder off, market not live, or no fire recorded.
    Reading this route writes nothing and sends nothing."""
    sym = symbol.strip().upper()
    s, st = get_settings(), v18_store()
    out = {"as_of": _now(), "symbol": sym, "wall": _V18_CARD_WALL, "sends": "nothing", "populations": [],
           "live_rule": f"LIVE = first recorded within {v18_svc.LIVE_WINDOW_BARS} bars of its bar's close; BACKFILL = calculated later from stored bars. Never pooled."}
    if st is None:
        return {**out, "recorder": {"state": "NOT_CONFIGURED", "note": "no store file (SMT_V18_PATH or SMT_JOURNAL_PATH) — nothing is recorded"}, "why": _v18_why(sym)}
    r = v18_recorder()
    running = bool(r and r.status()["running"])
    last = (r.last if r else None) or {}
    try:
        listed = sym in (r.symbols_for() if r else [])
    except Exception:  # noqa: BLE001 — the list is SignalMesh's; not being able to read it is said, not guessed
        listed = None
    rec = {"state": "RUNNING" if running else "OFF", "last_pass_at": last.get("at"), "interval_s": r.interval_s if r else None, "tfs": r.tfs if r else [],
           "note": "" if running else ("the v18 recorder is switched off (SMT_V18_RECORDER=false)" if not s.v18_recorder else "the v18 recorder is not running in this process") + " — nothing new is recorded; what it held is shown"}
    try:
        pops = [v18_svc.BASE_POPULATION] + _v18_populations()
        cfg_err = ""
    except V18ConfigError as exc:
        pops, cfg_err = [v18_svc.BASE_POPULATION], str(exc)
    j = journal()
    now = time.time()
    for pop in pops:
        base = pop == v18_svc.BASE_POPULATION
        fixes, kinds, prefix = ((), ("PULLBACK", "SMART_SCALP"), "v18") if base else v18_svc.VARIANTS[pop]
        lp = last if base else ((r.last_variants.get(pop) if r else None) or {})
        errs = [e for e in (lp.get("errors") or []) if e.startswith(sym + " ")]
        # the market word comes from the recorder's own last pass over this instrument — never from "the route answered"
        market = ("UNKNOWN" if not lp else "NOT_IN_THE_RECORDERS_LIST" if listed is False else "ERROR" if errs else
                  "STALE" if sym in (lp.get("not_live") or []) else "LIVE")
        block = {"population": pop, "engine": v18_engine.engine_name(fixes), "fixes": sorted(fixes),
                 "label": "v18.12 — the Pine as it is" if base else f"{pop} — corrected (no TradingView twin)",
                 "tradingview_twin": base, "parity_proven": False, "market": market,
                 "market_note": {"UNKNOWN": "the recorder has not passed over this instrument yet", "LIVE": "",
                                 "NOT_IN_THE_RECORDERS_LIST": "this instrument is not in the recorder's list — nothing is recorded for it",
                                 "ERROR": "; ".join(errs), "STALE": "stale market — the newest closed bar is old or SignalMesh calls the feed STALE; a stale market makes no fire (Freshness Law)"}[market],
                 "counts": st.counts("" if base else pop), "fires": {}}
        for kind in ("PULLBACK", "SMART_SCALP"):
            if kind not in kinds or (not base and not prefix and kind != "PULLBACK"):
                continue
            row = st.newest(sym, kind, "" if base else pop)
            if row is None:
                block["fires"][kind] = None
                continue
            p = row["payload"]
            f = {k: row[k] for k in ("signal_id", "tf", "type", "direction", "bar_time", "bar_close", "bar_time_utc", "bar_close_utc", "mode", "engine", "recorded_at")}
            f.update({k: p.get(k) for k in ("entry", "sl", "tp1", "tp2", "rr", "grade")})
            f["rr2"] = p.get("rr2")
            f["score"] = p.get("score")
            # ADDED by the terminal's engine to its record of a PULLBACK fire; None on a row recorded before the key existed
            f["armed_and_fired_same_bar"] = p.get(v18_engine.SAME_BAR_KEY) if kind == "PULLBACK" else None
            f["age_min"] = round((now - row["bar_close"]) / 60, 1)
            f["journal"] = None                       # score-v1: what later closed bars did to it, if the journal holds this fire
            module = (f"{prefix}-pullback" if kind == "PULLBACK" else f"{prefix}-smart-scalp") if prefix else None
            if j is not None and module:
                want = "LONG" if row["direction"] == "BUY" else "SHORT"
                hit = next((x for x in j.forecasts(module, sym, row["tf"], 300) if x["made_bar"] == row["bar_time"] and x["direction"] == want), None)
                if hit:
                    f["journal"] = {"module": module, "method_version": hit["method_version"], "result": hit["result"], "finished": hit["finished"],
                                    "r_multiple": hit["r_multiple"], "origin": hit.get("origin"), "rule": "score-v1"}
            f["journal_note"] = ("" if f["journal"] else "this design has no journal module (score-v1 cannot honour a cancel)" if not module
                                 else "no journal configured" if j is None else "not in the Forecast Journal (it scores only bars it saw live or in its own window)")
            block["fires"][kind] = f
        out["populations"].append(block)
    return {**out, "recorder": rec, "why": _v18_why(sym), **({"config_error": cfg_err} if cfg_err else {})}


@router.get("/v18/study")
def v18_study():
    """V18 FIRE STUDY (v18-fire-study-v1): the recorded v18 fires and what closed bars did to them, cut by the conditions
    each alert carried, every cell with its n; and v18.12 against v18.13 on identical fires. It names no winner and
    proposes no rule. Read from the Forecast Journal; reading this route writes nothing."""
    from .v18 import study as v18_study_mod
    j = journal()
    if j is None:
        return {"method_version": v18_study_mod.VERSION, "rule": v18_study_mod.RULE, "as_of": _now(), "state": "NOT_CONFIGURED",
                "note": "no journal file is configured (SMT_JOURNAL_PATH) — nothing is recorded, so there is nothing to study", "text": ""}

    def fn():
        rows = {m: j.forecasts(m, limit=1_000_000) for mods in v18_study_mod.MODULES.values() for m in mods.values()}
        return {"state": "OK", **v18_study_mod.build(rows, _now())}
    return _cached("v18-study", fn, ttl=300)


def _v18_why(sym: str) -> dict:
    """WHY WAIT, BUY OR SELL on the last closed 15m bar (v18-explain-v1): the v18.12 port's own gate values in words.
    The same computation the recorder runs once per bar (shared through the cache); reading it writes nothing."""
    tf = "15m"
    try:
        v = _v18_compute(sym, tf)
    except V18ConfigError as exc:
        return {"state": "NOT_AVAILABLE", "tf": tf, "note": f"the v18 settings are invalid: {exc}"}
    except ProviderError as exc:
        return {"state": "NOT_AVAILABLE", "tf": tf, "note": f"the v18 calculation could not read its bars: {exc}"}
    e = v.get("explain")
    if not e:
        return {"state": "NOT_AVAILABLE", "tf": tf, "note": "no closed bar to explain"}
    chart = ((v.get("coverage") or {}).get("chart") or {}).get("state", "UNSTATED")
    return {"state": "OK", "tf": tf, "engine": v.get("engine"), "through_bar_utc": v.get("through_bar_utc"), "chart_bars": chart,
            "symbol_allowed": v.get("symbol_allowed"),
            "note": ("" if chart == "LIVE" else f"the 15m bars are {chart}: this explains the last STORED bar, not the market now. ")
                    + ("" if v.get("symbol_allowed") else "This instrument is not on the Pine's whitelist: it explains, but no alert fires for it."),
            **e}


@router.get("/v18/signals")
def v18_signals(symbol: str = "", tf: str = "", since: int = 0, limit: int = Query(500, ge=1, le=5000), engine: str = ""):
    """COLLECT: the stored v18 fires (append-only), newest first, each with the Pine's alert string verbatim.
    `since` = bar open epoch seconds. This is how SignalMesh or anyone else reads them — nothing is pushed.
    Without `engine` (or engine=v18.12) the answer is the v18.12 record, exactly as it always was. engine=v18.13 or
    engine=v18.13+pb_fill returns that corrected engine's OWN record instead — the two are never in one answer."""
    pop = _v18_engine_param(engine)
    if pop:
        st = v18_store()
        fixes, kinds, prefix = v18_svc.VARIANTS[pop]
        try:
            on = pop in _v18_populations()
        except V18ConfigError as exc:
            raise HTTPException(503, {"state": "INVALID_CONFIG", "error": str(exc)})
        base = {"as_of": _now(), "wall": _V1813_WALL, "population": pop, "engine": v18_engine.engine_name(fixes),
                "base_engine": v18_engine.ENGINE_VERSION, "pine_ver": v18_engine.PINE_VER, "logic_ver": v18_engine.LOGIC_VER_1813,
                "fixes": sorted(fixes), "records": list(kinds), "journal_modules": [f"{prefix}-pullback", f"{prefix}-smart-scalp"] if prefix else [],
                "tradingview_twin": False, "sends": "nothing",
                "live_rule": f"LIVE = first recorded within {v18_svc.LIVE_WINDOW_BARS} bars of its bar's close; BACKFILL = calculated later from stored bars. Never pooled."}
        if st is None:
            return {**base, "state": "NOT_CONFIGURED", "note": "no store file (SMT_V18_PATH or SMT_JOURNAL_PATH) — nothing is recorded", "rows": []}
        r = v18_recorder()
        return {**base, "state": "OK" if on else "SWITCHED_OFF", "note": "" if on else f"{pop} is not in SMT_V18_VARIANTS — nothing new is recorded; rows already held are still served",
                "counts": st.counts(pop), "recorder": {"running": bool(r and r.status()["running"]), "last": (r.last_variants.get(pop) if r else None)},
                "rows": st.rows(symbol.strip().upper(), tf.strip().lower(), since, limit, population=pop)}
    st = v18_store()
    base = {"as_of": _now(), "wall": _V18_WALL, "engine": v18_engine.ENGINE_VERSION, "pine_ver": v18_engine.PINE_VER,
            "live_rule": f"LIVE = first recorded within {v18_svc.LIVE_WINDOW_BARS} bars of its bar's close; BACKFILL = calculated later from stored bars. Never pooled."}
    if st is None:
        return {**base, "state": "NOT_CONFIGURED", "note": "no store file (SMT_V18_PATH or SMT_JOURNAL_PATH) — nothing is recorded", "rows": []}
    r = v18_recorder()
    return {**base, "state": "OK", "counts": st.counts(), "recorder": r.status() if r else None,
            "rows": st.rows(symbol.strip().upper(), tf.strip().lower(), since, limit)}
