"""BROTHER SNIPER ULTIMATE v18.12 — the Pine indicator, recalculated in the terminal.

Source of truth: `pine/BrotherSniperULTIMATE_v18_FINAL_v6.pine` in sabuj14eu/Sniper-System
(2,898 lines, `pine_ver` 18.12). Every rule, threshold, default and evaluation ORDER below is
the Pine's; comments carry the Pine's section names so the two files read side by side. The
MT5 twin (`BrotherSniperULTIMATE_v18_MT5.mq5`) was used as a cross-check, not as the source:
where the twin approximates a built-in (EMA/RSI seeding, VWAP anchor) the Pine's own built-in
semantics are used here instead (see ta.py).

WHAT IT IS: a closed-bar engine. It walks the stored CLOSED bars of one SignalMesh instrument,
bar by bar, exactly as Pine walks history, and reports
  * fires   — every bar on which the Pine's `alert()` calls would have fired (PULLBACK,
              SMART_SCALP, and MANUAL_GATE when that input is on), with the payload built
              field-for-field in the Pine's order (append-only contract);
  * drawing — the labels, lines, boxes, plots, bar colours and backgrounds the Pine draws;
  * panels  — the main dashboard, Structural Brain, Manual Monitor, Pivot table and the
              Smart Scalp panel, as of the last CLOSED bar.

WHAT IT IS NOT: an executor or a dispatcher. It sends nothing anywhere. A fire is a record.

WHERE IT CANNOT BE THE PINE (stated, never hidden — the `parity` block of every result says so):
  * Data: SignalMesh's MT5 candles, not TradingView's feed; DXY / US10Y / OIL are SignalMesh's
    stored series of those names, not TVC:DXY / TVC:US10Y / TVC:USOIL.
  * "Live" in Pine is the forming bar; here the last bar is the last CLOSED bar. `timenow` (used
    by the DXY squelch and `fired_at`) is the bar's close time — the moment a live alert fires.
  * syminfo.mintick is 10^-decimals of the instrument as the terminal displays it.
"""
from __future__ import annotations

import bisect
import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import ta
from .ta import NA, na, nz, pmax, pmin, pround, tostr

ENGINE_VERSION = "v18.12-terminal-1"
PINE_VER = "18.12"

# ----------------------------------------------------------------- v18.13 — the corrected engine (docs/V18.md)
# The v18.12 port above stays EXACTLY the Pine: it exists to be compared with TradingView's real fires. Each
# correction of a logic fault found in the Pine is a NAMED switch; `run(..., fixes=...)` with no fix is the Pine,
# byte for byte (tests/test_v1813.py pins the hashes). v18.13 = the v18.12 engine + V1813_FIXES, run BESIDE the
# port on the same bars and recorded as its OWN population. It has no TradingView twin and it sends nothing.
#   ny_trap          Pine 1881 / 1953-1956  the NY trap detector can never fire (three reasons, see docs)
#   tickers          Pine 450 / 463         SignalMesh's US100 and OIL are the Pine's NAS100 and Oil WTI markets
#   dxy_squelch      Pine 600-602           the squelch clock is the BAR's own close, never the clock of the computation
#   trend_age        Pine 1517-1520         UNKNOWN (na) until an H1 trend flip has really been seen
#   whitelist_exact  Pine 463               the whitelist names instruments, not substrings ("BTC" in "BTCDOM")
#   pb_fill          Pine 1585-1604         DESIGN CHANGE, not in v18.13: PULLBACK alerts when the level ARMS (resting limit)
FIXES = ("ny_trap", "tickers", "dxy_squelch", "trend_age", "whitelist_exact", "pb_fill")
V1813_FIXES = frozenset(("ny_trap", "tickers", "dxy_squelch", "trend_age", "whitelist_exact"))
V1813_PB_FILL = V1813_FIXES | {"pb_fill"}
ENGINE_VERSION_1813 = "v18.13-terminal-1"
LOGIC_VER_1813 = "18.13"          # what a corrected fire carries in `pine_ver`: the logic version; no Pine file has it


def fixset(fixes) -> frozenset:
    fx = frozenset(fixes or ())
    unknown = sorted(fx - set(FIXES))
    if unknown:
        raise ValueError(f"unknown v18 correction(s): {', '.join(unknown)} — known: {', '.join(FIXES)}")
    return fx


def population(fixes) -> str:
    """The name of the population a fix set records as. Populations are never pooled."""
    fx = fixset(fixes)
    if not fx:
        return "v18.12"
    if fx == V1813_FIXES:
        return "v18.13"
    if fx == V1813_PB_FILL:
        return "v18.13+pb_fill"
    return "v18.12+" + "+".join(sorted(fx))          # one organ at a time: a measurement set, never recorded by the box


def engine_name(fixes) -> str:
    fx = fixset(fixes)
    if not fx:
        return ENGINE_VERSION
    if fx >= V1813_FIXES:
        return ENGINE_VERSION_1813 + "".join("+" + f for f in sorted(fx - V1813_FIXES))
    return ENGINE_VERSION + "+" + "+".join(sorted(fx))

NY = ZoneInfo("America/New_York")
TOKYO = ZoneInfo("Asia/Tokyo")
LONDON = ZoneInfo("Europe/London")
UTC = timezone.utc

TF_SECONDS = {"1m": 60, "5m": 300, "15m": 900, "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400}
TF_PERIOD = {"1m": "1", "5m": "5", "15m": "15", "30m": "30", "1h": "60", "4h": "240", "1d": "D"}   # Pine timeframe.period

# SECTION 1 — INPUTS: every input the logic reads, Pine name, Pine default.
DEFAULTS: dict = {
    "length": 5, "rr": 2.0, "marketType": "Auto", "swingTarget": 2.50, "swingStop": 1.00,
    "ssEnable": True, "fcThreshold": 6, "fcMinRR": 1.6, "fcRequireDom": True, "fcMacroCap": 1,
    "fcFireAllGrades": False, "fcAsiaScore": True,
    "useFillBuffer": True, "tpBufAtr": 0.10, "slBufAtr": 0.05,
    "ssMode": "Balanced", "ssAtrCap": 2.5, "ssWhitelistOnly": True, "saExpireBars": 16,
    "wlGold": True, "wlSilver": True, "wlBTC": True, "wlETH": True, "wlUSDJPY": True, "wlEURUSD": False,
    "wlUS30": True, "wlUS100": True, "wlOil": False, "wlXRP": False, "wlDXY": False,
    "useNYProtocol": True, "nyKzPreOpen": True, "nyKzCashOpen": True, "nyKzAfternoon": False,
    "atrPadMultNY": 0.4, "atrPadCapPips": 15.0, "trapVolMult": 2.0,
    "useDXYSquelch": True, "dxySquelchPct": 0.15, "dxySquelchSecs": 180,
    "useLocationGate": True, "lgZoneAtr": 0.5, "lgChaseAtr": 0.8, "lgPbLookback": 20,
    "lgEntryMode": "Reject + Confirm", "lgMarketMode": "AUTO", "lgFreshBars": 8, "lgCooldownBars": 6,
    "lgApplyChart": False, "lgWickPct": 0.35, "lgMaxEntryDist": 0.0,
    "useAdaptive": True, "aeZoneHi": 0.7, "aeChaseHi": 1.5, "aeSLFloorHi": 1.0, "aeSLFloorLo": 0.7,
    "useNewsAware": True, "newsBlockNew": False,
    "pendSrcMode": "Gate zone, session backup",
    "useYieldMacro": True,
    "useTightFilter": True, "tightAutoPerSym": True, "tightManualPts": 5.0, "tightAction": "Warn + draw",
    "accountSize": 1000.0, "riskPct": 1.0, "maxSpread": 3.0,
    "maxTradesPerDay": 12, "maxDailyLossPct": 2.0, "showSessionBG": True, "showPDHL": True, "showWeeklyHL": True,
    "useDXYFilter": False,
    "rsiLength": 14, "rsiOB": 70, "rsiOS": 30, "atrLength": 14, "atrMult": 1.5,
    "adxLength": 14, "adxStrong": 25, "adxWeak": 15,
    "useVolume": True, "volMult": 1.0,
    "showFVG": True, "showLiqZone": True, "showOB": True, "showBOS": True, "showScalp": True, "showPivot": True,
    "showInducement": True, "showAllLabels": True, "showTrendBox": False, "showRealMove": False, "showStopHunt": True,
    "showFakeBO": False, "showCHoCH": True, "showCandlePat": False, "liqBuffer": 0.5,
    "useSessionFilter": False, "sessTzAware": True,
    "asiaOpen": 0, "asiaClose": 9, "lonOpen": 8, "lonClose": 17, "nyOpen": 13, "nyClose": 22,
    "showNWOG": True, "showORG": True,
    "pbEnable": True, "pbFront": 0.15, "pbSlAtr": 1.5, "pbRoomAtr": 0.4, "pbCoolBars": 20, "pbMaxHr": 2,
    "pbExpiry": 90, "pbTapMax": 1.0,
    "showManual": True, "manAlertOn": False, "manRiskAtr": 1.5, "manMinSlAtr": 1.0, "manMaxTpAtr": 8.0,
    "ssShowPanel": True, "ssShowLines": True,
    "dashPos": "top_right", "pendPos": "middle_right", "sigPos": "bottom_right", "pvtPos": "bottom_left",
    "manPos": "middle_left", "ssPanelPos": "top_center", "dashSizeMode": "Standard",
}
# v18.8 FEATURE FLAGS (compile-time constants in the Pine)
FEATURE_RANGE_BROKEN, FEATURE_PULLBACK = True, True

# Pine colour palette (v5/v6 named colours) -> hex; color.new(c, t) -> rgba alpha (100-t)/100.
PAL = {"green": "#4CAF50", "red": "#FF5252", "lime": "#00E676", "blue": "#2962FF", "orange": "#FF9800",
       "purple": "#9C27B0", "teal": "#00897B", "aqua": "#00BCD4", "yellow": "#FFEB3B", "gray": "#787B86",
       "white": "#FFFFFF", "black": "#363A45", "maroon": "#880E4F", "fuchsia": "#E040FB", "silver": "#B2B5BE"}


def col(name: str, transp: int = 0) -> str:
    h = PAL.get(name, name).lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{round((100 - transp) / 100, 2)})"


# ----------------------------------------------------------------- symbol (SECTION 3)
def auto_market(ticker: str, signalmesh_names: bool = False) -> str:
    t = ticker.upper()
    c = lambda s: s in t
    if signalmesh_names and t in SIGNALMESH_NAMES:        # fix `tickers` (off = the Pine, which knows neither name)
        return SIGNALMESH_NAMES[t]
    return ("Gold" if c("XAUUSD") or c("GOLD") else "Silver" if c("XAGUSD") or c("SILVER") else
            "Forex EURUSD" if c("EURUSD") else "Forex USDJPY" if c("USDJPY") else "DXY" if c("DXY") else
            "Oil WTI" if c("USOIL") or c("WTICO") or c("WTI") else "US30 Dow" if c("US30") or c("DJI") else
            "NAS100" if c("NAS100") or c("NDX") or c("NASDAQ") else "BTC" if c("BTC") else "ETH" if c("ETH") else
            "XRP" if c("XRP") else "UNKNOWN")


PIPZONE = {"Gold": 1.00, "Silver": 0.10, "Forex EURUSD": 0.0010, "Forex USDJPY": 0.10, "DXY": 0.10, "Oil WTI": 0.10,
           "US30 Dow": 10.0, "NAS100": 10.0, "BTC": 50.0, "ETH": 2.00, "XRP": 0.005}
TIGHT_THR = {"Gold": 5.0, "Silver": 0.20, "Forex EURUSD": 0.0030, "Forex USDJPY": 0.30, "DXY": 0.30, "Oil WTI": 0.50,
             "US30 Dow": 30.0, "NAS100": 30.0, "BTC": 200.0, "ETH": 8.0, "XRP": 0.015}


# fix `tickers`: SignalMesh's own names for two markets the Pine's autoMarket (line 450) does not recognise.
# Matched EXACTLY (they are names, not fragments). The Pine's whitelist switches still decide: wlUS100 is ON by
# default, wlOil is OFF by default — so US100 fires and OIL is recognised but does not fire until wlOil is set.
SIGNALMESH_NAMES = {"US100": "NAS100", "OIL": "Oil WTI"}
# fix `whitelist_exact`: the instruments each whitelist switch of the Pine (line 463) names. Every token is one the
# Pine's own substring test already accepts (WTICO through "WTI"; the crypto pairs through "BTC" / "ETH" / "XRP").
WL_EXACT = {"wlGold": {"XAUUSD", "GOLD"}, "wlSilver": {"XAGUSD", "SILVER"}, "wlBTC": {"BTC", "BTCUSD", "BTCUSDT"},
            "wlETH": {"ETH", "ETHUSD", "ETHUSDT"}, "wlUSDJPY": {"USDJPY"}, "wlEURUSD": {"EURUSD"}, "wlUS30": {"US30", "DJI"},
            "wlUS100": {"US100", "NAS100", "NDX", "NASDAQ"}, "wlOil": {"USOIL", "WTI", "WTICO"},
            "wlXRP": {"XRP", "XRPUSD", "XRPUSDT"}, "wlDXY": {"DXY"}}


def instrument_of(ticker: str) -> str:
    """The instrument a ticker names: upper case, cut at the first character that is not a letter or a digit
    (a venue or contract suffix such as ".P"). "BTCDOM" stays "BTCDOM": it is another instrument."""
    t = ticker.upper()
    for k, ch in enumerate(t):
        if not ch.isalnum():
            return t[:k]
    return t


def symbol_allowed(cfg: dict, ticker: str, market: str, signalmesh_names: bool = False, exact: bool = False) -> bool:
    t = ticker.upper()
    c = lambda s: s in t
    if market == "UNKNOWN":
        return False
    if exact:                                              # fix `whitelist_exact`
        inst = instrument_of(t)
        return not cfg["ssWhitelistOnly"] or any(
            cfg[k] and (inst in names or (signalmesh_names and k == "wlOil" and inst == "OIL")) for k, names in WL_EXACT.items())
    if signalmesh_names and cfg["ssWhitelistOnly"] and cfg["wlOil"] and t == "OIL":      # fix `tickers` (US100 is already in wlUS100)
        return True
    return (not cfg["ssWhitelistOnly"] or (cfg["wlGold"] and (c("XAUUSD") or c("GOLD"))) or
            (cfg["wlSilver"] and (c("XAGUSD") or c("SILVER"))) or (cfg["wlBTC"] and c("BTC")) or
            (cfg["wlETH"] and c("ETH")) or (cfg["wlUSDJPY"] and c("USDJPY")) or (cfg["wlEURUSD"] and c("EURUSD")) or
            (cfg["wlUS30"] and (c("US30") or c("DJI"))) or
            (cfg["wlUS100"] and (c("US100") or c("NAS100") or c("NDX") or c("NASDAQ"))) or
            (cfg["wlOil"] and (c("USOIL") or c("WTI"))) or (cfg["wlXRP"] and c("XRP")) or (cfg["wlDXY"] and c("DXY")))


# ----------------------------------------------------------------- request.security mapping
class Htf:
    """One other series, read the way the Pine reads it: `expr[1]` with lookahead_on = the last bar
    of that series that had CLOSED at or before the chart bar's OPEN (the bar in progress is never
    used, live or in history — the v18.10 'confirmed HTF engine')."""

    # FRESHNESS LAW: a series that stopped arriving is not "yesterday's value" — past this gap between the
    # chart bar and the series' last closed bar it reads na (N/A), as a security with no data does in Pine.
    # Weekends and holidays fit inside: 1h/4h -> 3 days, 1d -> 5 days, weeks -> 10 days.
    MAX_GAP = {3600: 3 * 86400, 14400: 3 * 86400, 86400: 5 * 86400, None: 10 * 86400}

    def __init__(self, bars: list[dict] | None, span: int | None, closes: list[int] | None = None):
        self.bars = bars or []
        self.span = span
        self.ends = closes if closes is not None else [b["t"] + (span or 0) for b in self.bars]
        self.c = [b["c"] for b in self.bars]
        self.max_gap = self.MAX_GAP.get(span, 3 * 86400)

    def idx(self, t_open: int) -> int:
        """Index of the last bar closed at or before t_open; -1 if none, or if that bar is older than max_gap."""
        k = bisect.bisect_right(self.ends, t_open) - 1
        return k if k >= 0 and t_open - self.ends[k] <= self.max_gap else -1

    def __bool__(self):
        return bool(self.bars)

    def idx_witnessed(self, t_open: int, chart_t: list[int]) -> int:
        """idx(), with the CHART as the second witness (a clock needs two): when the chart traded inside the next
        higher-timeframe period and that period has closed by t_open, its bar must exist. If it is not stored, the
        higher-timeframe feed stopped — the last bar is a frozen reading, so it reads na. Used for the chart
        instrument's own 1h / 4h / 1d only (another market's sessions cannot witness this one's)."""
        k = self.idx(t_open)
        if k < 0 or not self.span:
            return k
        nxt_end = self.ends[k] + self.span
        if nxt_end <= t_open:
            a = bisect.bisect_left(chart_t, self.ends[k])
            if a < len(chart_t) and chart_t[a] < nxt_end:
                return -1
        return k


def weekly_from_daily(daily: list[dict]) -> tuple[list[dict], list[int]]:
    """Broker weeks from broker daily bars. A daily bar stamped e.g. 21:00/22:00 UTC is the NEXT
    calendar day on the broker clock, so the bar's date is taken at t+12h. A week closes at the next
    Monday 00:00 UTC minus 3h (Sunday 21:00 UTC — the FX week open)."""
    weeks: dict = {}
    for b in daily:
        d = datetime.fromtimestamp(b["t"] + 43200, UTC).date()
        mon = d - timedelta(days=d.weekday())
        w = weeks.get(mon)
        if w is None:
            weeks[mon] = dict(b)
        else:
            w["h"], w["l"], w["c"] = max(w["h"], b["h"]), min(w["l"], b["l"]), b["c"]
    keys = sorted(weeks)
    ends = [int(datetime(m.year, m.month, m.day, tzinfo=UTC).timestamp()) + 7 * 86400 - 3 * 3600 for m in keys]
    return [weeks[k] for k in keys], ends


# ----------------------------------------------------------------- time helpers
def _local(t: int, tz) -> datetime:
    return datetime.fromtimestamp(t, tz)


def in_session(t: int, start: str, end: str, tz) -> bool:
    """not na(time(timeframe.period, "HHMM-HHMM", tz)): the bar's OPEN time inside [start, end)."""
    d = _local(t, tz)
    m = d.hour * 60 + d.minute
    a, b = int(start[:2]) * 60 + int(start[2:]), int(end[:2]) * 60 + int(end[2:])
    return a <= m < b if a <= b else (m >= a or m < b)


class Drawing:
    """Pine's drawing objects with Pine's garbage collection: past max_*_count the OLDEST object is
    removed (labels 500, lines 500, boxes 300 — the indicator() limits)."""
    LIMITS = {"label": 500, "line": 500, "box": 300}

    def __init__(self):
        self.objs: dict = {"label": {}, "line": {}, "box": {}}
        self.seq = 0

    def new(self, kind: str, **kw) -> int:
        self.seq += 1
        store = self.objs[kind]
        store[self.seq] = kw
        if len(store) > self.LIMITS[kind]:
            del store[next(iter(store))]
        return self.seq

    def delete(self, kind: str, oid) -> None:
        if oid is not None:
            self.objs[kind].pop(oid, None)

    def set(self, kind: str, oid, **kw) -> None:
        if oid is not None and oid in self.objs[kind]:
            self.objs[kind][oid].update(kw)


# ================================================================= the engine
def run(symbol: str, tf: str, bars: list[dict], ctx: dict, cfg: dict | None = None, ticker: str | None = None,
        mintick: float = 0.01, fixes=None, loaded_at: int | None = None, diag: dict | None = None, explain: bool = False) -> dict:
    """bars: the chart's CLOSED bars [{t (open, epoch s), o, h, l, c, v}], ascending, contiguous.
    ctx: other CLOSED series, same shape: h1, h4, d (this symbol), dxy_d, dxy_1m, yld_d, oil_h1.
    fixes: the named corrections to apply (FIXES). None / empty = the Pine v18.12 exactly.
    loaded_at: MEASUREMENT ONLY — emulate TradingView's `timenow` on HISTORICAL bars: every bar closed at or before
      this epoch second reads timenow = loaded_at (the moment the chart loaded), as the Pine does on history. None
      (always, on the box) = timenow is each bar's own close, the moment its live alert fires.
    diag: MEASUREMENT ONLY — a dict that receives per-run counters (never part of the result).
    explain: WORDS ONLY — True adds the key "explain" (v18-explain-v1): why the last bar is WAIT or a fire, from the values this
      run already holds. Off by default, so the result without it is the same bytes as before; no fire depends on it."""
    cfg = {**DEFAULTS, **(cfg or {})}
    fx = fixset(fixes)
    fxTrap, fxTick, fxSq, fxAge, fxWl, fxPb = (f in fx for f in FIXES)
    pineVer = LOGIC_VER_1813 if fx else PINE_VER
    extra = [("engine", engine_name(fx)), ("fixes", ",".join(sorted(fx)))] if fx else []     # APPENDED after the Pine's keys
    dg = dict(trap_bars=0, squelched_bars=0, trend_age_unknown_bars=0, pb_arms=0, pb_resting_filled=0,
              pb_resting_cancelled=0, pb_tapped_unsent=0)
    span = TF_SECONDS[tf]
    ticker = (ticker or symbol).upper()
    n = len(bars)
    T = [b["t"] for b in bars]
    O = [b["o"] for b in bars]
    H = [b["h"] for b in bars]
    L = [b["l"] for b in bars]
    C = [b["c"] for b in bars]
    V = [float(b.get("v") or 0.0) for b in bars]
    intraday = tf != "1d"
    tperiod = TF_PERIOD[tf]
    draw = Drawing()
    fires: list[dict] = []
    length = cfg["length"]

    # SECTION 3 — AUTO PIPZONE
    market = auto_market(ticker, fxTick) if cfg["marketType"] == "Auto" else cfg["marketType"]
    allowed = symbol_allowed(cfg, ticker, market, fxTick, fxWl)
    pipZone = PIPZONE.get(market, 0.10)
    isMetals = market in ("Silver", "Gold")
    isMetalsOrFX = market in ("Gold", "Silver", "Forex EURUSD", "Forex USDJPY", "DXY")
    isIndex = market in ("US30 Dow", "NAS100")
    isCrypto = market in ("BTC", "ETH", "XRP")
    isBTC, isJPY = "BTC" in ticker, "USDJPY" in ticker

    # SECTION 4 — BASE INDICATORS (whole-series built-ins)
    rsiS = ta.rsi(C, cfg["rsiLength"])
    atrS = ta.atr(H, L, C, cfg["atrLength"])
    atr14 = ta.atr(H, L, C, 14)
    volAvgS = ta.sma(V, 20)
    _, _, adxS = ta.dmi(H, L, C, cfg["adxLength"], cfg["adxLength"])
    spreadS = [NA if na(x) else x * 0.1 for x in ta.sma([h - l for h, l in zip(H, L)], 3)]
    atrAvgS = ta.sma(atrS, 50)
    ema20S, ema50S = ta.ema(C, 20), ta.ema(C, 50)
    rngAvg20S = ta.sma([h - l for h, l in zip(H, L)], 20)
    highSwingS, lowSwingS = ta.pivothigh(H, length), ta.pivotlow(L, length)
    lo10, hi10 = ta.lowest(L, 10), ta.highest(H, 10)
    lo24, hi24 = ta.lowest(L, 24), ta.highest(H, 24)
    loPb, hiPb = ta.lowest(L, cfg["lgPbLookback"]), ta.highest(H, cfg["lgPbLookback"])

    # request.security sources
    d = Htf(ctx.get("d"), 86400)
    wk_bars, wk_ends = weekly_from_daily(ctx.get("d") or [])
    w = Htf(wk_bars, None, wk_ends)
    h1, h4 = Htf(ctx.get("h1"), 3600), Htf(ctx.get("h4"), 14400)
    dxy, yld, oil = Htf(ctx.get("dxy_d"), 86400), Htf(ctx.get("yld_d"), 86400), Htf(ctx.get("oil_h1"), 3600)
    e = {k: (ta.ema(s.c, 20), ta.ema(s.c, 50)) for k, s in (("h1", h1), ("h4", h4), ("d", d))}
    dxyE = (ta.ema(dxy.c, 10), ta.ema(dxy.c, 20))
    yldE = (ta.ema(yld.c, 10), ta.ema(yld.c, 20))
    dxy1m = ctx.get("dxy_1m") or []
    dxy1mT = [b["t"] for b in dxy1m]

    # ta.vwap(hlc3): default anchor timeframe.change("1D") = the first chart bar of each daily bar
    vwapS, pv, vv, dkey_prev = [], 0.0, 0.0, None
    for i in range(n):
        k = d.idx(T[i])
        dk = (d.ends[k] if k >= 0 else None, (T[i] - (d.ends[k] if k >= 0 else 0)) // 86400)
        if dk != dkey_prev:
            pv, vv, dkey_prev = 0.0, 0.0, dk
        src = (H[i] + L[i] + C[i]) / 3
        pv += src * V[i]
        vv += V[i]
        vwapS.append(pv / vv if vv > 0 else NA)

    def htf_trio(s: Htf, key: str, t_open: int):
        k = s.idx_witnessed(t_open, T)
        if k < 0:
            return NA, NA, NA
        return s.c[k], e[key][0][k], e[key][1][k]

    # ---------------------------------------------------------- var state
    st = dict(squelchUntil=0, nwogOpen=NA, orgHigh=NA, orgLow=NA, midnightOpen=NA, tradesToday=0, dailyPnL=0.0,
              lastHigh=NA, lastLow=NA, prevHigh=NA, prevLow=NA, trend="NONE", smHH=False, smHL=False, smLH=False,
              smLL=False, rangeHigh=NA, rangeLow=NA, lastChoch="NONE", lastChochBar=None,
              lastBullFVGtop=NA, lastBullFVGbot=NA, lastBearFVGtop=NA, lastBearFVGbot=NA,
              lastOBtype="NONE", lastOBfresh=False, lastOBbar=None, ssBullOBhigh=NA, ssBullOBlow=NA,
              ssBearOBhigh=NA, ssBearOBlow=NA, lastSHbullBar=None, lastSHbearBar=None, lastSweepType="NONE",
              lastSweepBar=None, lastFBdownBar=None, lastFBupBar=None, lastRMupBar=None, lastRMdownBar=None,
              lastBearIndBar=None, lastBullIndBar=None, sellZoneMem="—", buyZoneMem="—", buyZonePx=NA,
              sellZonePx=NA, lgLastBuyFireBar=-100000, lgLastSellFireBar=-100000,
              pbBuyE=NA, pbBuySL=NA, pbBuyT1=NA, pbBuyT2=NA, pbSellE=NA, pbSellSL=NA, pbSellT1=NA, pbSellT2=NA,
              pbLastFire=None, pbBuyArmBar=None, pbSellArmBar=None, pbBuyDeath="", pbSellDeath="", pbBuySrc="",
              pbSellSrc="", pbFiresHr=0, pbHrKey=None, h1FlipBar=None, h1Known=False, pbBuySent="", pbSellSent="",
              lonRanges=[],
              sigEntry=NA, sigMicroSL=NA, sigDir="NONE", sigBar=None,
              asiaH=NA, asiaL=NA, lonH=NA, lonL=NA, nyH=NA, nyL=NA, prvAsia=False, prvLon=False, prvNY=False,
              lonRngLast=NA, saEntry=NA, saSL=NA, saTP1=NA, saTP2=NA, saScore=0, saRR=NA, saGrade="──",
              saDir="NONE", saBar=None, saActive=False, saEndWhy="")
    obj: dict = dict(resLines=[], supLines=[], resLabels=[], supLabels=[], nwogLine=None, nwogLbl=None,
                     orgHLine=None, orgLLine=None, orgLbl=None, midLine=None, midLbl=None,
                     ssLnE=None, ssLnSL=None, ssLnT1=None, ssLnT2=None, ssLbE=None, ssLbSL=None, ssLbT1=None, ssLbT2=None)
    hist = dict(lastHigh=[], lastLow=[], sellRejectC=[], buyRejectC=[], lonRngLast=[], h1Bull=[], h1Bear=[], nyDom=[])
    lastTrue = {"sell": None, "buy": None}
    plots = {"ema20": [], "ema50": [], "mid": []}
    barcolors, bg = [], []
    shapes: list[dict] = []
    S: dict = {}   # the last bar's full state (panels)

    def bt(i: int) -> int:   # time of bar_index i (future indices projected at the chart span)
        if 0 <= i < n:
            return T[i]
        return T[0] + i * span if i < 0 else T[-1] + (i - n + 1) * span

    def label(i, price, text, style, color, textcolor="#FFFFFF", size="small"):
        if na(price):
            return None
        return draw.new("label", t=bt(i), p=price, text=text, style=style, color=color, textcolor=textcolor, size=size)

    def line(i1, p1, i2, p2, color, width=1, style="solid", extend="none"):
        if na(p1) or na(p2):
            return None
        return draw.new("line", t1=bt(i1), p1=p1, t2=bt(i2), p2=p2, color=color, width=width, style=style, extend=extend)

    def box(i1, top, i2, bottom, bgcolor, border, width=1):
        if na(top) or na(bottom):
            return None
        return draw.new("box", t1=bt(i1), top=top, t2=bt(i2), bottom=bottom, bgcolor=bgcolor, border=border, width=width)

    for i in range(n):
        t, o, h, l, c = T[i], O[i], H[i], L[i], C[i]
        islast = i == n - 1
        barClose = (t + span) * 1000
        timenow = barClose                   # the live alert fires at the bar's close
        if loaded_at is not None and t + span <= loaded_at:
            timenow = loaded_at * 1000       # measurement only: TradingView's timenow on a historical bar
        c1 = C[i - 1] if i >= 1 else NA
        c2 = C[i - 2] if i >= 2 else NA
        o1 = O[i - 1] if i >= 1 else NA
        o2 = O[i - 2] if i >= 2 else NA
        h1_ = H[i - 1] if i >= 1 else NA
        h2_ = H[i - 2] if i >= 2 else NA
        l1_ = L[i - 1] if i >= 1 else NA
        l2_ = L[i - 2] if i >= 2 else NA

        # SECTION 4
        rsiValue, atrValue, adxVal = rsiS[i], atrS[i], adxS[i]
        rsiBull, rsiBear = rsiValue < cfg["rsiOB"], rsiValue > cfg["rsiOS"]
        dVwap = vwapS[i]
        vwapSide = "ABOVE" if c > dVwap else "BELOW"
        atrSL = atrValue * cfg["atrMult"]
        volOk = not cfg["useVolume"] or V[i] >= volAvgS[i] * cfg["volMult"]
        adxTrendStrong = adxVal >= cfg["adxStrong"]
        adxTrendModerate = adxVal >= cfg["adxWeak"] and adxVal < cfg["adxStrong"]
        adxTrendWeak = adxVal < cfg["adxWeak"]
        trendStrengthTxt = "STRONG" if adxTrendStrong else "MODERATE" if adxTrendModerate else "WEAK"
        spreadVal = spreadS[i]
        spreadOk = spreadVal <= pipZone * cfg["maxSpread"]

        # SECTION 5 — SESSION
        currentHour = _local(t, UTC).hour
        inAsiaTz = in_session(t, "0900", "1800", TOKYO)
        inLonTz = in_session(t, "0800", "1700", LONDON)
        inNYTz = in_session(t, "0800", "1700", NY)
        if cfg["sessTzAware"]:
            inAsia, inLondon, inNewYork = inAsiaTz, inLonTz, inNYTz
        else:
            inAsia = cfg["asiaOpen"] <= currentHour < cfg["asiaClose"]
            inLondon = cfg["lonOpen"] <= currentHour < cfg["lonClose"]
            inNewYork = cfg["nyOpen"] <= currentHour < cfg["nyClose"]
        sessionTxt = "NEW YORK" if inNewYork else "LONDON" if inLondon else "ASIA" if inAsia else "OFF-HRS"
        sessionTrade = not cfg["useSessionFilter"] or inLondon or inNewYork
        atrAvg = atrAvgS[i]
        volLevel = "HIGH" if atrValue > atrAvg * 1.3 else "MEDIUM" if atrValue > atrAvg * 0.7 else "LOW"
        sessionBG = col("green", 93) if (inLondon or inNewYork) else col("red", 95) if inAsia else None

        # SECTION 5c — NY KILLZONES + news windows
        inKzPre = cfg["nyKzPreOpen"] and in_session(t, "0830", "0900", NY)
        inKzOpen = cfg["nyKzCashOpen"] and in_session(t, "0930", "1030", NY)
        inKzAfter = cfg["nyKzAfternoon"] and in_session(t, "1300", "1400", NY)
        inAnyNYKz = cfg["useNYProtocol"] and (inKzPre or inKzOpen or inKzAfter)
        kzLabel = ("Pre-Open (08:30-09:00 ET)" if inKzPre else "Cash Open (09:30-10:30 ET)" if inKzOpen else
                   "Afternoon (13:00-14:00 ET)" if inKzAfter else "—")
        inNewsWindow = cfg["useNewsAware"] and (in_session(t, "0825", "0905", NY) or in_session(t, "1355", "1435", NY))
        volHigh = volLevel == "HIGH"
        aeZoneMul = cfg["aeZoneHi"] if cfg["useAdaptive"] and volHigh else 1.0
        aeChaseMul = cfg["aeChaseHi"] if cfg["useAdaptive"] and volHigh else 1.0
        aeSLFloor = cfg["aeSLFloorHi"] if cfg["useAdaptive"] and (volHigh or inNewsWindow) else cfg["aeSLFloorLo"]

        # SECTION 5d — DXY VOLATILITY SQUELCH (every 1m DXY bar inside this chart bar)
        a, b = bisect.bisect_left(dxy1mT, t), bisect.bisect_left(dxy1mT, t + span)
        dxyM1Pct = NA
        if b > a:
            mx = 0.0
            for k in range(a, b):
                _c, _r = dxy1m[k]["c"], dxy1m[k]["h"] - dxy1m[k]["l"]
                if _c > 0 and _r / _c * 100 > mx:
                    mx = _r / _c * 100
            dxyM1Pct = mx
        dxyChaos = cfg["useDXYSquelch"] and not na(dxyM1Pct) and dxyM1Pct >= cfg["dxySquelchPct"]
        # fix `dxy_squelch`: the squelch clock is this bar's own close, whatever clock the computation runs on — the
        # same bar gives the same answer whenever it is computed. Off: the Pine's `timenow` (lines 600-602).
        sqNow = barClose if fxSq else timenow
        if dxyChaos:
            st["squelchUntil"] = sqNow + cfg["dxySquelchSecs"] * 1000
        dxySquelched = sqNow < st["squelchUntil"]
        dg["squelched_bars"] += int(dxySquelched)
        dxySqRemain = max(0, pround((st["squelchUntil"] - sqNow) / 1000)) if dxySquelched else 0
        dxySqTxt = f"ACTIVE — {dxySqRemain}s left" if dxySquelched else "armed" if cfg["useDXYSquelch"] else "OFF"

        # SECTION 5b — PDH/PDL, weekly H/L
        kd = d.idx_witnessed(t, T)
        pdHigh = d.bars[kd]["h"] if kd >= 0 else NA
        pdLow = d.bars[kd]["l"] if kd >= 0 else NA
        kw = w.idx(t)
        wHigh = w.bars[kw]["h"] if kw >= 0 else NA
        wLow = w.bars[kw]["l"] if kw >= 0 else NA
        if islast and cfg["showPDHL"]:
            line(i - 100, pdHigh, i + 30, pdHigh, col("red", 10), 2, "dashed", "right")
            line(i - 100, pdLow, i + 30, pdLow, col("green", 10), 2, "dashed", "right")
            label(i + 2, pdHigh, "PDH " + tostr(pdHigh, "#.##"), "label_left", col("red", 20))
            label(i + 2, pdLow, "PDL " + tostr(pdLow, "#.##"), "label_left", col("green", 20))
        if islast and cfg["showWeeklyHL"]:
            line(i - 200, wHigh, i + 30, wHigh, col("red", 30), 1, "dotted", "right")
            line(i - 200, wLow, i + 30, wLow, col("green", 30), 1, "dotted", "right")
            label(i + 2, wHigh, "WKH " + tostr(wHigh, "#.##"), "label_left", col("red", 40), size="tiny")
            label(i + 2, wLow, "WKL " + tostr(wLow, "#.##"), "label_left", col("green", 40), size="tiny")

        # NWOG + ORG + Midnight (the chart's own NY bars)
        ny = _local(t, NY)
        if intraday and ny.weekday() == 0 and ny.hour == 0 and ny.minute == 0:
            st["nwogOpen"] = o
            if cfg["showNWOG"]:
                draw.delete("line", obj["nwogLine"]); draw.delete("label", obj["nwogLbl"])
                obj["nwogLine"] = line(i, o, i + 200, o, col("purple", 20), 2, "dashed", "right")
                obj["nwogLbl"] = label(i, o, "NWOG " + tostr(o, "#.##"), "label_right", col("purple", 30))
        if ny.hour == 9 and ny.minute == 30 and intraday:
            st["orgHigh"], st["orgLow"] = h, l
            if cfg["showORG"]:
                for k in ("orgHLine", "orgLLine"):
                    draw.delete("line", obj[k])
                draw.delete("label", obj["orgLbl"])
                obj["orgHLine"] = line(i, h, i + 100, h, col("orange", 20), 1, "dashed", "right")
                obj["orgLLine"] = line(i, l, i + 100, l, col("orange", 20), 1, "dashed", "right")
                obj["orgLbl"] = label(i, h, "ORG H: " + tostr(h, "#.##") + "\nORG L: " + tostr(l, "#.##"), "label_left", col("orange", 30))
        if intraday and ny.hour == 0 and ny.minute == 0:
            st["midnightOpen"] = o
            draw.delete("line", obj["midLine"]); draw.delete("label", obj["midLbl"])
            obj["midLine"] = line(i, o, i + 300, o, col("aqua", 30), 1, "dotted", "right")
            obj["midLbl"] = label(i, o, "Midnight Open " + tostr(o, "#.##"), "label_right", col("aqua", 40), size="tiny")
        orgHigh, orgLow = st["orgHigh"], st["orgLow"]

        # DXY (daily, confirmed) + US10Y yield
        k = dxy.idx(t)
        dxyClose, dxyEma10, dxyEma20 = (dxy.c[k], dxyE[0][k], dxyE[1][k]) if k >= 0 else (NA, NA, NA)
        dxyRising = not na(dxyClose) and dxyClose > dxyEma10 and dxyEma10 > dxyEma20
        dxyFalling = not na(dxyClose) and dxyClose < dxyEma10 and dxyEma10 < dxyEma20
        dxyTxt = "N/A" if na(dxyClose) else "RISING ↑" if dxyRising else "FALLING ↓" if dxyFalling else "NEUTRAL"
        dxyBullConfirm = not cfg["useDXYFilter"] or not isMetals or dxyFalling or na(dxyClose)
        dxySellConfirm = not cfg["useDXYFilter"] or not isMetals or dxyRising or na(dxyClose)
        k = yld.idx(t)
        yldClose, yldEma10, yldEma20 = (yld.c[k], yldE[0][k], yldE[1][k]) if k >= 0 else (NA, NA, NA)
        useY = cfg["useYieldMacro"]
        yieldRising = useY and not na(yldClose) and yldClose > yldEma10 and yldEma10 > yldEma20
        yieldFalling = useY and not na(yldClose) and yldClose < yldEma10 and yldEma10 < yldEma20
        yieldTxt = "OFF" if not useY else "N/A" if na(yldClose) else "RISING ↑" if yieldRising else "FALLING ↓" if yieldFalling else "NEUTRAL"

        # daily trade counter (NY calendar day)
        nyDom = ny.day
        if hist["nyDom"] and nyDom != hist["nyDom"][-1]:
            st["tradesToday"], st["dailyPnL"] = 0, 0.0
        hist["nyDom"].append(nyDom)
        tradeAllowed = True

        # SECTION 6 — HTF TREND
        h1Close, h1Ema20, h1Ema50 = htf_trio(h1, "h1", t)
        h1Bull = h1Ema20 > h1Ema50 and h1Close > h1Ema20
        h1Bear = h1Ema20 < h1Ema50 and h1Close < h1Ema20
        h4Close, h4Ema20, h4Ema50 = htf_trio(h4, "h4", t)
        h4Bull = h4Ema20 > h4Ema50 and h4Close > h4Ema20
        h4Bear = h4Ema20 < h4Ema50 and h4Close < h4Ema20
        dClose, dEma20, dEma50 = htf_trio(d, "d", t)
        dailyBull = dEma20 > dEma50 and dClose > dEma20
        dailyBear = dEma20 < dEma50 and dClose < dEma20
        htfBullAgree, htfBearAgree = h4Bull, h4Bear
        htfFullAgree = (dailyBull and h4Bull) or (dailyBear and h4Bear)
        htfBullCount = int(h1Bull) + int(h4Bull) + int(dailyBull)
        htfBearCount = int(h1Bear) + int(h4Bear) + int(dailyBear)

        # SECTION 7 — SWINGS, TREND & STRUCTURE
        highSwing, lowSwing = highSwingS[i], lowSwingS[i]
        if not na(highSwing):
            st["prevHigh"], st["lastHigh"] = st["lastHigh"], highSwing
        if not na(lowSwing):
            st["prevLow"], st["lastLow"] = st["lastLow"], lowSwing
        lastHigh, lastLow, prevHigh, prevLow = st["lastHigh"], st["lastLow"], st["prevHigh"], st["prevLow"]
        if not na(highSwing) and not na(prevHigh):
            st["trend"] = "UP" if highSwing > prevHigh else "DOWN"
        if not na(lowSwing) and not na(prevLow):
            st["trend"] = "UP" if lowSwing > prevLow else "DOWN"
        trend = st["trend"]
        isUpTrend, isDownTrend = trend == "UP", trend == "DOWN"
        if not na(highSwing) and not na(prevHigh):
            st["smHH"], st["smLH"] = highSwing > prevHigh, highSwing < prevHigh
        if not na(lowSwing) and not na(prevLow):
            st["smHL"], st["smLL"] = lowSwing > prevLow, lowSwing < prevLow
        structState = "UP" if st["smHH"] and st["smHL"] else "DOWN" if st["smLH"] and st["smLL"] else "TRANSITION"
        if not na(highSwing):
            st["rangeHigh"] = highSwing
        if not na(lowSwing):
            st["rangeLow"] = lowSwing
        rangeHigh, rangeLow = st["rangeHigh"], st["rangeLow"]
        equilLevel = (rangeHigh + rangeLow) / 2 if not na(rangeHigh) and not na(rangeLow) else NA
        inPremium = not na(equilLevel) and c > equilLevel
        inDiscount = not na(equilLevel) and c < equilLevel
        fibZoneTxt = "PREMIUM" if inPremium else "DISCOUNT" if inDiscount else "EQ"

        # SECTION 8 — PIVOT POINTS (previous daily bar)
        dHigh, dLow = pdHigh, pdLow
        dClose2 = d.bars[kd]["c"] if kd >= 0 else NA
        pivotP = (dHigh + dLow + dClose2) / 3
        pivotR1 = 2 * pivotP - dLow
        pivotR2 = pivotP + (dHigh - dLow)
        pivotR3 = dHigh + 2 * (pivotP - dLow)
        pivotS1 = 2 * pivotP - dHigh
        pivotS2 = pivotP - (dHigh - dLow)
        pivotS3 = dLow - 2 * (dHigh - pivotP)
        dPP, dR1, dR2, dS1, dS2 = (abs(c - x) for x in (pivotP, pivotR1, pivotR2, pivotS1, pivotS2))
        nearestPivotName = ("PP" if dPP <= dR1 and dPP <= dR2 and dPP <= dS1 and dPP <= dS2 else
                            "R1" if dR1 <= dR2 and dR1 <= dS1 and dR1 <= dS2 else "S1" if dS1 <= dR2 and dS1 <= dS2 else
                            "R2" if dR2 <= dS2 else "S2")
        nearestPivotVal = {"PP": pivotP, "R1": pivotR1, "R2": pivotR2, "S1": pivotS1}.get(nearestPivotName, pivotS2)
        atPivot = abs(c - nearestPivotVal) < atrValue * 0.3
        abovePP = c > pivotP

        # SECTION 9 — SWING BOX + CHoCH + BOS + S/R + MIDLINE
        if not na(lastHigh) and not na(lastLow) and islast:
            box(i - length * 3, lastHigh, i + 5, lastLow, col("green", 88) if isUpTrend else col("red", 88),
                col("green", 40) if isUpTrend else col("red", 40))
        lh1 = hist["lastHigh"][-1] if hist["lastHigh"] else NA
        ll1 = hist["lastLow"][-1] if hist["lastLow"] else NA
        chochUp = not na(lastHigh) and (c > lastHigh and c1 <= lh1) and isDownTrend
        chochDown = not na(lastLow) and (c < lastLow and c1 >= ll1) and isUpTrend
        if chochUp:
            st["lastChoch"], st["lastChochBar"] = "UP", i
            if cfg["showAllLabels"] and cfg["showCHoCH"]:
                label(i - 1, l1_, "CHoCH ↑", "label_up", col("green"))
        if chochDown:
            st["lastChoch"], st["lastChochBar"] = "DOWN", i
            if cfg["showAllLabels"] and cfg["showCHoCH"]:
                label(i - 1, h1_, "CHoCH ↓", "label_down", col("red"))
        chochRecent = st["lastChochBar"] is not None and (i - st["lastChochBar"]) <= 10
        chochTxt = ("UP ↑" if st["lastChoch"] == "UP" else "DOWN ↓") if chochRecent else "NONE"
        if not na(highSwing):
            obj["resLines"].append(line(i - length, highSwing, i - length + 300, highSwing, col("red", 20), 1, "dashed", "right"))
            obj["resLabels"].append(label(i - length, highSwing, "R " + tostr(highSwing, "#.##"), "label_right", col("red", 20)))
            if len(obj["resLines"]) > 5:
                draw.delete("line", obj["resLines"].pop(0)); draw.delete("label", obj["resLabels"].pop(0))
        if not na(lowSwing):
            obj["supLines"].append(line(i - length, lowSwing, i - length + 300, lowSwing, col("green", 20), 1, "dashed", "right"))
            obj["supLabels"].append(label(i - length, lowSwing, "S " + tostr(lowSwing, "#.##"), "label_right", col("green", 20)))
            if len(obj["supLines"]) > 5:
                draw.delete("line", obj["supLines"].pop(0)); draw.delete("label", obj["supLabels"].pop(0))
        mid = equilLevel
        plots["mid"].append(mid)
        midBG = (col("red", 93) if c > mid else col("green", 93)) if not na(mid) else None
        if islast and cfg["showAllLabels"] and cfg["showTrendBox"]:
            label(i, h, "▲ UPTREND\nHH / HL" if isUpTrend else "▼ DOWNTREND\nLH / LL" if isDownTrend else "── NO TREND",
                  "label_down", col("green") if isUpTrend else col("red") if isDownTrend else col("gray"), size="normal")
        bosOn = cfg["showBOS"] and cfg["showAllLabels"]
        if bosOn and not na(prevHigh) and c > prevHigh and c1 <= prevHigh:
            label(i, h, "BOS ↑", "label_down", col("green", 20))
            line(i - 3, prevHigh, i + 5, prevHigh, col("green", 30), 1, "dashed")
        if bosOn and not na(prevLow) and c < prevLow and c1 >= prevLow:
            label(i, l, "BOS ↓", "label_up", col("red", 20))
            line(i - 3, prevLow, i + 5, prevLow, col("red", 30), 1, "dashed")

        # SECTION 10 — FVG
        if l > h2_:
            st["lastBullFVGtop"], st["lastBullFVGbot"] = l, h2_
            if cfg["showFVG"]:
                box(i - 2, l, i, h2_, col("teal", 80), col("teal", 50))
        if h < l2_:
            st["lastBearFVGtop"], st["lastBearFVGbot"] = l2_, h
            if cfg["showFVG"]:
                box(i - 2, l2_, i, h, col("orange", 80), col("orange", 50))
        if not na(st["lastBullFVGbot"]) and c < st["lastBullFVGbot"]:
            st["lastBullFVGtop"], st["lastBullFVGbot"] = NA, NA
        if not na(st["lastBearFVGtop"]) and c > st["lastBearFVGtop"]:
            st["lastBearFVGtop"], st["lastBearFVGbot"] = NA, NA
        bFt, bFb, sFt, sFb = st["lastBullFVGtop"], st["lastBullFVGbot"], st["lastBearFVGtop"], st["lastBearFVGbot"]
        bullFVGabove = not na(bFt) and c > bFt
        bullFVGinside = not na(bFt) and c >= bFb and c <= bFt
        bearFVGbelow = not na(sFb) and c < sFb
        bearFVGinside = not na(sFt) and c >= sFb and c <= sFt
        fvgPresent = bullFVGabove or bullFVGinside or bearFVGbelow or bearFVGinside
        fvgStatusTxt = ("ABOVE FVG" if bullFVGabove else "IN BULL FVG" if bullFVGinside else "BELOW FVG" if bearFVGbelow else
                        "IN BEAR FVG" if bearFVGinside else "NO FVG")

        # SECTION 11 — ORDER BLOCK
        candleBodySMC = abs(c - o)
        candleTotSMC = h - l + 0.000001
        impulseUp = c > c1 and c1 > c2 and (c - c2) > atrValue * 1.2
        impulseDown = c < c1 and c1 < c2 and (c2 - c) > atrValue * 1.2
        strongImpUp = c > c1 and c1 > c2 and (c - c2) > atrValue * 1.8
        strongImpDown = c < c1 and c1 < c2 and (c2 - c) > atrValue * 1.8
        bullOB, bearOB = impulseUp and o2 > c2, impulseDown and o2 < c2
        bullOBstrong, bearOBstrong = strongImpUp and o2 > c2, strongImpDown and o2 < c2
        if bullOB:
            st["lastOBtype"], st["lastOBfresh"], st["lastOBbar"] = ("STRONG BULL" if bullOBstrong else "BULL"), True, i
            st["ssBullOBhigh"], st["ssBullOBlow"] = max(o2, c2), min(o2, c2)
            if cfg["showOB"]:
                box(i - 3, max(o2, c2), i + 15, min(o2, c2), col("blue", 60) if bullOBstrong else col("blue", 78), col("blue", 30))
                label(i - 2, min(o2, c2), "OB★" if bullOBstrong else "OB", "label_up", col("blue", 20), size="tiny")
        if bearOB:
            st["lastOBtype"], st["lastOBfresh"], st["lastOBbar"] = ("STRONG BEAR" if bearOBstrong else "BEAR"), True, i
            st["ssBearOBhigh"], st["ssBearOBlow"] = max(o2, c2), min(o2, c2)
            if cfg["showOB"]:
                box(i - 3, max(o2, c2), i + 15, min(o2, c2), col("purple", 60) if bearOBstrong else col("purple", 78), col("purple", 30))
                label(i - 2, max(o2, c2), "OB★" if bearOBstrong else "OB", "label_down", col("purple", 20), size="tiny")
        if not na(st["ssBullOBlow"]) and c < st["ssBullOBlow"]:
            st["ssBullOBhigh"], st["ssBullOBlow"] = NA, NA
        if not na(st["ssBearOBhigh"]) and c > st["ssBearOBhigh"]:
            st["ssBearOBhigh"], st["ssBearOBlow"] = NA, NA
        bOBh, bOBl, sOBh, sOBl = st["ssBullOBhigh"], st["ssBullOBlow"], st["ssBearOBhigh"], st["ssBearOBlow"]
        lastOBtype = st["lastOBtype"]
        obMitigated = st["lastOBbar"] is not None and (i - st["lastOBbar"]) > 5
        obStatusTxt = "NONE" if lastOBtype == "NONE" else "MITIGATED" if obMitigated else "FRESH"

        # SECTION 12 — LIQUIDITY ZONES + SWEEP
        liqBuf = atrValue * cfg["liqBuffer"]
        if cfg["showLiqZone"] and not na(lastHigh) and not na(lastLow) and islast:
            box(i - length * 3, lastHigh + liqBuf, i + 8, lastHigh, col("red", 78), col("red", 40))
            box(i - length * 3, lastLow, i + 8, lastLow - liqBuf, col("green", 78), col("green", 40))
        stopHuntBull = (not na(lastLow) and l < lastLow - pipZone and c > lastLow and (c - l) > (h - l) * 0.6 and
                        (st["lastSHbullBar"] is None or i - st["lastSHbullBar"] > 3))
        stopHuntBear = (not na(lastHigh) and h > lastHigh + pipZone and c < lastHigh and (h - c) > (h - l) * 0.6 and
                        (st["lastSHbearBar"] is None or i - st["lastSHbearBar"] > 3))
        if stopHuntBull:
            st["lastSHbullBar"], st["lastSweepType"], st["lastSweepBar"] = i, "BUY-SIDE SWEPT", i
            if cfg["showAllLabels"] and cfg["showStopHunt"]:
                label(i, l, "SH ↑\nLiq Sweep\nBuy-Side!", "label_up", col("lime", 10))
        if stopHuntBear:
            st["lastSHbearBar"], st["lastSweepType"], st["lastSweepBar"] = i, "SELL-SIDE SWEPT", i
            if cfg["showAllLabels"] and cfg["showStopHunt"]:
                label(i, h, "SH ↓\nLiq Sweep\nSell-Side!", "label_down", col("red", 10))
        equalHighs = not na(prevHigh) and not na(lastHigh) and abs(lastHigh - prevHigh) <= pipZone * 2
        equalLows = not na(prevLow) and not na(lastLow) and abs(lastLow - prevLow) <= pipZone * 2
        sweepRecent = st["lastSweepBar"] is not None and (i - st["lastSweepBar"]) <= 5
        lastSweepType = st["lastSweepType"]
        sweepTxt = lastSweepType if sweepRecent else "POOL ABOVE" if equalHighs else "POOL BELOW" if equalLows else "NONE"
        fakeBOdown = (not na(rangeHigh) and h > rangeHigh and c < rangeHigh and o < rangeHigh and (h - c) > atrValue * 0.4 and
                      (st["lastFBdownBar"] is None or i - st["lastFBdownBar"] > 3))
        fakeBOup = (not na(rangeLow) and l < rangeLow and c > rangeLow and o > rangeLow and (c - l) > atrValue * 0.4 and
                    (st["lastFBupBar"] is None or i - st["lastFBupBar"] > 3))
        if fakeBOdown:
            st["lastFBdownBar"] = i
            if cfg["showAllLabels"] and cfg["showFakeBO"]:
                label(i, h, "FB ↓\nFake BO\nBear trap!", "label_down", col("orange", 10))
        if fakeBOup:
            st["lastFBupBar"] = i
            if cfg["showAllLabels"] and cfg["showFakeBO"]:
                label(i, l, "FB ↑\nFake BO\nBull trap!", "label_up", col("orange", 10))
        realMoveUp = (not na(rangeHigh) and c > rangeHigh + pipZone and c > o and candleBodySMC > candleTotSMC * 0.55 and volOk and
                      (st["lastRMupBar"] is None or i - st["lastRMupBar"] > 3))
        realMoveDown = (not na(rangeLow) and c < rangeLow - pipZone and c < o and candleBodySMC > candleTotSMC * 0.55 and volOk and
                        (st["lastRMdownBar"] is None or i - st["lastRMdownBar"] > 3))
        if realMoveUp:
            st["lastRMupBar"] = i
            if cfg["showAllLabels"] and cfg["showRealMove"]:
                label(i, l, "RM ↑\nReal Move\nRide it!", "label_up", col("teal", 5))
        if realMoveDown:
            st["lastRMdownBar"] = i
            if cfg["showAllLabels"] and cfg["showRealMove"]:
                label(i, h, "RM ↓\nReal Move\nRide it!", "label_down", col("teal", 5))

        # SECTION 13 — CANDLESTICK PATTERNS
        bodySize = abs(c - o)
        candleRange = h - l + 0.000001
        lowerWick = min(c, o) - l
        upperWick = h - max(c, o)
        bullEngulf = c1 < o1 and c > o and c > o1 and o < c1 and (c - o) > (o1 - c1) * 0.8
        bearEngulf = c1 > o1 and c < o and c < o1 and o > c1 and (o - c) > (c1 - o1) * 0.8
        pinBarBull = lowerWick > bodySize * 2 and lowerWick > upperWick * 2 and candleRange > 0
        pinBarBear = upperWick > bodySize * 2 and upperWick > lowerWick * 2 and candleRange > 0
        isDoji = abs(c - o) <= candleRange * 0.1 and candleRange > 0
        isHammer, isShootStar = pinBarBull and c > o, pinBarBear and c < o
        insideBar = h < h1_ and l > l1_
        maruBozu = bodySize > candleRange * 0.9
        bullMaru, bearMaru = maruBozu and c > o, maruBozu and c < o
        currentPatternTxt = ("BULL ENGULF" if bullEngulf else "BEAR ENGULF" if bearEngulf else "HAMMER" if isHammer else
                             "SHOOT STAR" if isShootStar else "DOJI" if isDoji else "BULL MARUBZ" if bullMaru else
                             "BEAR MARUBZ" if bearMaru else "INSIDE BAR" if insideBar else "NO PATTERN")
        candlePatternOk = bullEngulf or pinBarBull or isHammer or bullMaru
        candlePatternOkBear = bearEngulf or pinBarBear or isShootStar or bearMaru
        if cfg["showAllLabels"] and cfg["showCandlePat"]:
            nearLo = isUpTrend or (not na(rangeLow) and c <= rangeLow + pipZone * 5)
            nearHi = isDownTrend or (not na(rangeHigh) and c >= rangeHigh - pipZone * 5)
            if bullEngulf and nearLo:
                label(i, l, "E↑", "label_up", col("teal", 10))
            if bearEngulf and nearHi:
                label(i, h, "E↓", "label_down", col("maroon", 10))
            if pinBarBull and nearLo:
                label(i, l, "P↑", "label_up", col("blue", 20))
            if pinBarBear and nearHi:
                label(i, h, "P↓", "label_down", col("purple", 20))
            if isDoji:
                label(i, h, "D", "label_down", col("gray", 20), size="tiny")

        # SECTION 14 — INDUCEMENT v2
        bearRejection = bearEngulf or (upperWick > bodySize * 1.8 and upperWick > lowerWick * 2.0)
        bullRejection = bullEngulf or (lowerWick > bodySize * 1.8 and lowerWick > upperWick * 2.0)
        liqSweepBear = not na(prevHigh) and h > prevHigh + pipZone and c < prevHigh
        liqSweepBull = not na(prevLow) and l < prevLow - pipZone and c > prevLow
        bearInducement = (inPremium and (liqSweepBear or equalHighs) and bearRejection and
                          (st["lastBearIndBar"] is None or i - st["lastBearIndBar"] > length))
        bullInducement = (inDiscount and (liqSweepBull or equalLows) and bullRejection and
                          (st["lastBullIndBar"] is None or i - st["lastBullIndBar"] > length))
        if bearInducement:
            st["lastBearIndBar"] = i
            if cfg["showInducement"] and cfg["showAllLabels"]:
                label(i, h, "⚠ BEAR INDUCEMENT\nTrap → DROP\nPremium | Equal Highs Swept\nWatch for BOS ↓", "label_down", col("red", 5))
        if bullInducement:
            st["lastBullIndBar"] = i
            if cfg["showInducement"] and cfg["showAllLabels"]:
                label(i, l, "⚠ BULL INDUCEMENT\nTrap → RALLY\nDiscount | Equal Lows Swept\nWatch for BOS ↑", "label_up", col("green", 5))
        inducementTxt = "BEARISH" if bearInducement else "BULLISH" if bullInducement else "NONE"

        # SECTION 15 — SCALP SIGNALS (chart labels)
        nearSupport = not na(rangeLow) and c <= rangeLow + atrValue * 0.3
        nearResistance = not na(rangeHigh) and c >= rangeHigh - atrValue * 0.3
        scalpTickBull = (c > o and c1 < o1 and c > o1 and candleBodySMC < atrValue * 0.6 and 35 <= rsiValue <= 65 and
                         (h4Bull or isUpTrend) and (nearSupport or bullFVGinside) and not adxTrendWeak and volOk)
        scalpTickBear = (c < o and c1 > o1 and c < o1 and candleBodySMC < atrValue * 0.6 and 35 <= rsiValue <= 65 and
                         (h4Bear or isDownTrend) and (nearResistance or bearFVGinside) and not adxTrendWeak and volOk)
        if cfg["showScalp"] and cfg["showAllLabels"] and scalpTickBull and tradeAllowed:
            label(i, l, "SC ↑ SCALP BUY\nE:   " + tostr(c, "#.##") + "\nSL:  " + tostr(c - atrValue, "#.##") +
                  "\nTP1: " + tostr(c + atrValue, "#.##") + "\nTP2: " + tostr(c + atrValue * 2, "#.##") +
                  "\nTP3: " + tostr(c + atrValue * 3, "#.##"), "label_up", col("green", 20), size="tiny")
        if cfg["showScalp"] and cfg["showAllLabels"] and scalpTickBear and tradeAllowed:
            label(i, h, "SC ↓ SCALP SELL\nE:   " + tostr(c, "#.##") + "\nSL:  " + tostr(c + atrValue, "#.##") +
                  "\nTP1: " + tostr(c - atrValue, "#.##") + "\nTP2: " + tostr(c - atrValue * 2, "#.##") +
                  "\nTP3: " + tostr(c - atrValue * 3, "#.##"), "label_down", col("maroon", 20), size="tiny")

        # SECTION 16 — CONFLUENCE SCORE 0-10
        sessScorePt = 1 if (inLondon or inNewYork or (cfg["fcAsiaScore"] and inAsia)) else 0
        scoreBuy = min(int(isUpTrend) + (2 if htfBullCount >= 2 else 1 if htfBullCount == 1 else 0) + (2 if bullInducement else 0) +
                       int("BULL" in lastOBtype and not na(bOBl)) + int(fvgPresent and bullFVGabove) +
                       int(rsiValue > 50 and rsiBull) + sessScorePt + int(inDiscount) + int(candlePatternOk), 10)
        scoreSell = min(int(isDownTrend) + (2 if htfBearCount >= 2 else 1 if htfBearCount == 1 else 0) + (2 if bearInducement else 0) +
                        int("BEAR" in lastOBtype and not na(sOBh)) + int(fvgPresent and bearFVGbelow) +
                        int(rsiValue < 50 and rsiBear) + sessScorePt + int(inPremium) + int(candlePatternOkBear), 10)
        minFactorsBuy = int(isUpTrend) + int(htfBullAgree) + int(rsiBull) + int(volOk) + int(inDiscount)
        minFactorsSell = int(isDownTrend) + int(htfBearAgree) + int(rsiBear) + int(volOk) + int(inPremium)

        # SECTION 16B — LOCATION GATE
        lgZoneTol = atrValue * cfg["lgZoneAtr"] * aeZoneMul
        znUp = lambda lvl: not na(lvl) and h >= lvl - lgZoneTol and c <= lvl + lgZoneTol
        znDn = lambda lvl: not na(lvl) and l <= lvl + lgZoneTol and c >= lvl - lgZoneTol
        lgEma20 = ema20S[i]
        mm = cfg["lgMarketMode"]
        trendDayOK = adxTrendStrong and ((isUpTrend and h1Bull and h4Bull) or (isDownTrend and h1Bear and h4Bear))
        sellZnTrend = mm != "RANGE" and isDownTrend and (mm == "TREND" or (adxTrendStrong and h1Bear and h4Bear)) and znUp(lgEma20)
        buyZnTrend = mm != "RANGE" and isUpTrend and (mm == "TREND" or (adxTrendStrong and h1Bull and h4Bull)) and znDn(lgEma20)
        sellZnFVG = not na(sFb) and h >= sFb - lgZoneTol and c <= sFt + lgZoneTol
        sellZnOB = not na(sOBl) and h >= sOBl - lgZoneTol and c <= sOBh + lgZoneTol
        sellZnSwing = znUp(lastHigh) or znUp(prevHigh)
        sellZnPivot = znUp(pivotP) or znUp(pivotR1) or znUp(pivotR2)
        sellZnOther = znUp(pdHigh) or znUp(rangeHigh) or (znUp(equilLevel) and isDownTrend)
        sellSweepLG = sweepRecent and lastSweepType == "BUY-SIDE SWEPT"
        sellZoneNear = sellZnFVG or sellZnOB or sellZnSwing or sellZnPivot or sellZnOther or sellSweepLG or sellZnTrend
        sellZoneTxt = ("FVG" if sellZnFVG else "OB" if sellZnOB else "SWING-H" if sellZnSwing else "PIVOT" if sellZnPivot else
                       "SWEEP" if sellSweepLG else "TREND-PB" if sellZnTrend else "LEVEL" if sellZnOther else "—")
        buyZnFVG = not na(bFb) and l <= bFt + lgZoneTol and c >= bFb - lgZoneTol
        buyZnOB = not na(bOBl) and l <= bOBh + lgZoneTol and c >= bOBl - lgZoneTol
        buyZnSwing = znDn(lastLow) or znDn(prevLow)
        buyZnPivot = znDn(pivotP) or znDn(pivotS1) or znDn(pivotS2)
        buyZnOther = znDn(pdLow) or znDn(rangeLow) or (znDn(equilLevel) and isUpTrend)
        buySweepLG = sweepRecent and lastSweepType == "SELL-SIDE SWEPT"
        buyZoneNear = buyZnFVG or buyZnOB or buyZnSwing or buyZnPivot or buyZnOther or buySweepLG or buyZnTrend
        buyZoneTxt = ("FVG" if buyZnFVG else "OB" if buyZnOB else "SWING-L" if buyZnSwing else "PIVOT" if buyZnPivot else
                      "SWEEP" if buySweepLG else "TREND-PB" if buyZnTrend else "LEVEL" if buyZnOther else "—")
        if sellZoneNear:
            lastTrue["sell"] = i
        if buyZoneNear:
            lastTrue["buy"] = i
        sellTouchAge = None if lastTrue["sell"] is None else i - lastTrue["sell"]
        buyTouchAge = None if lastTrue["buy"] is None else i - lastTrue["buy"]
        sellZoneOK = sellTouchAge is not None and sellTouchAge <= cfg["lgFreshBars"]
        buyZoneOK = buyTouchAge is not None and buyTouchAge <= cfg["lgFreshBars"]
        if sellZoneNear:
            st["sellZoneMem"] = sellZoneTxt
        if buyZoneNear:
            st["buyZoneMem"] = buyZoneTxt
        if buyZoneNear:
            st["buyZonePx"] = c
        if sellZoneNear:
            st["sellZonePx"] = c
        buyDistZ = abs(c - st["buyZonePx"]) / atrValue if not na(st["buyZonePx"]) and atrValue > 0 else 0.0
        sellDistZ = abs(c - st["sellZonePx"]) / atrValue if not na(st["sellZonePx"]) and atrValue > 0 else 0.0
        lgPbLo, lgPbHi = loPb[i], hiPb[i]
        sellChaseOK = sellZnTrend or cfg["lgChaseAtr"] <= 0.0 or (c - lgPbLo) >= atrValue * cfg["lgChaseAtr"] * aeChaseMul
        buyChaseOK = buyZnTrend or cfg["lgChaseAtr"] <= 0.0 or (lgPbHi - c) >= atrValue * cfg["lgChaseAtr"] * aeChaseMul
        lgBarRange = max(h - l, mintick)
        sellRejectC = c < o and (h - max(o, c)) >= lgBarRange * cfg["lgWickPct"] and sellZoneNear
        buyRejectC = c > o and (min(o, c) - l) >= lgBarRange * cfg["lgWickPct"] and buyZoneNear
        sR, bR = hist["sellRejectC"], hist["buyRejectC"]
        sellConfirmC = (len(sR) >= 1 and sR[-1] and c < l1_) or (len(sR) >= 2 and sR[-2] and c < l2_)
        buyConfirmC = (len(bR) >= 1 and bR[-1] and c > h1_) or (len(bR) >= 2 and bR[-2] and c > h2_)
        em = cfg["lgEntryMode"]
        sellTrigOK = True if em == "Zone touch only" else sellRejectC if em == "Rejection candle" else sellConfirmC
        buyTrigOK = True if em == "Zone touch only" else buyRejectC if em == "Rejection candle" else buyConfirmC
        lgBuyCooldownOK = cfg["lgCooldownBars"] <= 0 or (i - st["lgLastBuyFireBar"]) >= cfg["lgCooldownBars"]
        lgSellCooldownOK = cfg["lgCooldownBars"] <= 0 or (i - st["lgLastSellFireBar"]) >= cfg["lgCooldownBars"]
        useLG = cfg["useLocationGate"]
        locBuyOK = not useLG or (buyZoneOK and buyChaseOK and buyTrigOK)
        locSellOK = not useLG or (sellZoneOK and sellChaseOK and sellTrigOK)
        locBuyTxt = ("OFF" if not useLG else "PASS @ " + st["buyZoneMem"] if locBuyOK else "WAIT RETEST" if not buyZoneOK else
                     "CHASING" if not buyChaseOK else "WAIT CONFIRM")
        locSellTxt = ("OFF" if not useLG else "PASS @ " + st["sellZoneMem"] if locSellOK else "WAIT RETEST" if not sellZoneOK else
                      "CHASING" if not sellChaseOK else "WAIT CONFIRM")

        # v18.7 B1 — PULLBACK TRIGGER
        pbSwLo, pbSwHi = lo24[i], hi24[i]
        below = lambda lvl: lvl if not na(lvl) and lvl < c else -1.0e12
        above = lambda lvl: lvl if not na(lvl) and lvl > c else 1.0e12
        pbLvlBr = max(max(below(pbSwLo), below(pdLow)), max(below(pivotS1), below(orgLow)))
        pbLvlSr = min(min(above(pbSwHi), above(pdHigh)), min(above(pivotR1), above(orgHigh)))
        pbLvlB = NA if pbLvlBr < -1.0e11 else pbLvlBr
        pbLvlS = NA if pbLvlSr > 1.0e11 else pbLvlSr
        pbTpM = 1.0 if inAsia else 1.8
        h1Bp = hist["h1Bull"][-1] if hist["h1Bull"] else False
        h1Rp = hist["h1Bear"][-1] if hist["h1Bear"] else False
        if fxAge:
            # fix `trend_age`: a flip is a CHANGE between two bars on which the H1 trend was known. The first loaded bar,
            # and H1 data arriving or returning, are not flips. Until one is seen the age is UNKNOWN (na), not 0 and not
            # "bars since the load". H1 turning unknown forgets the flip: the age is unknown again.
            h1Known = not na(h1Close) and not na(h1Ema20) and not na(h1Ema50)
            if not h1Known:
                st["h1FlipBar"] = None
            elif st["h1Known"] and (h1Bull != h1Bp or h1Bear != h1Rp):
                st["h1FlipBar"] = i
            st["h1Known"] = h1Known
            trendAge = NA if st["h1FlipBar"] is None else i - st["h1FlipBar"]
            dg["trend_age_unknown_bars"] += int(st["h1FlipBar"] is None)
        else:
            if h1Bull != h1Bp or h1Bear != h1Rp:
                st["h1FlipBar"] = i
            trendAge = 0 if st["h1FlipBar"] is None else i - st["h1FlipBar"]
        hrK = (t * 1000) // 3600000
        if st["pbHrKey"] is None or hrK != st["pbHrKey"]:
            st["pbHrKey"], st["pbFiresHr"] = hrK, 0
        pbFront, pbSlAtr, pbRoomAtr, pbExpiry, pbTapMax = (cfg[k] for k in ("pbFront", "pbSlAtr", "pbRoomAtr", "pbExpiry", "pbTapMax"))
        # fix `pb_fill` (design change, NOT in v18.13): a level whose alert is already out is a RESTING limit. This bar
        # trading it is the FILL — decided before the death paths, which for a resting order are its cancel conditions.
        pbFilledB = fxPb and st["pbBuySent"] and not na(st["pbBuyE"]) and l <= st["pbBuyE"]
        pbFilledS = fxPb and st["pbSellSent"] and not na(st["pbSellE"]) and h >= st["pbSellE"]
        pbArmedB0, pbArmedS0 = not na(st["pbBuyE"]), not na(st["pbSellE"])
        pbE0 = {"pbBuyE": st["pbBuyE"], "pbSellE": st["pbSellE"]}
        sigTs = datetime.fromtimestamp(t, UTC).strftime("%Y%m%d%H%M%S")
        if na(st["pbBuyE"]) and h1Bull and isUpTrend and not na(pbLvlB) and (c - (pbLvlB + pbFront * atrValue)) >= pbRoomAtr * atrValue:
            st["pbBuyE"] = pbLvlB + pbFront * atrValue
            st["pbBuySL"] = pbLvlB - pbSlAtr * atrValue
            st["pbBuyT1"] = st["pbBuyE"] + pbTpM * atrValue
            st["pbBuyT2"] = st["pbBuyE"] + pbTpM * 1.8 * atrValue
            st["pbBuyArmBar"], st["pbBuyDeath"] = i, ""
            st["pbBuySrc"] = "SWING24" if pbLvlB == pbSwLo else "PDL" if pbLvlB == pdLow else "S1" if pbLvlB == pivotS1 else "ORG"
        if not (h1Bull and isUpTrend) and not na(st["pbBuyE"]):
            st["pbBuyE"], st["pbBuyDeath"] = NA, "TREND FLIP"
        if not na(st["pbBuyE"]) and st["pbBuyArmBar"] is not None and i - st["pbBuyArmBar"] > pbExpiry:
            st["pbBuyE"], st["pbBuyDeath"] = NA, f"EXPIRED {pbExpiry}b"
        if not na(st["pbBuyE"]) and c < st["pbBuyE"] - pbTapMax * atrValue:
            st["pbBuyE"], st["pbBuyDeath"] = NA, "GAPPED THRU"
        if na(st["pbSellE"]) and h1Bear and isDownTrend and not na(pbLvlS) and ((pbLvlS - pbFront * atrValue) - c) >= pbRoomAtr * atrValue:
            st["pbSellE"] = pbLvlS - pbFront * atrValue
            st["pbSellSL"] = pbLvlS + pbSlAtr * atrValue
            st["pbSellT1"] = st["pbSellE"] - pbTpM * atrValue
            st["pbSellT2"] = st["pbSellE"] - pbTpM * 1.8 * atrValue
            st["pbSellArmBar"], st["pbSellDeath"] = i, ""
            st["pbSellSrc"] = "SWING24" if pbLvlS == pbSwHi else "PDH" if pbLvlS == pdHigh else "R1" if pbLvlS == pivotR1 else "ORG"
        if not (h1Bear and isDownTrend) and not na(st["pbSellE"]):
            st["pbSellE"], st["pbSellDeath"] = NA, "TREND FLIP"
        if not na(st["pbSellE"]) and st["pbSellArmBar"] is not None and i - st["pbSellArmBar"] > pbExpiry:
            st["pbSellE"], st["pbSellDeath"] = NA, f"EXPIRED {pbExpiry}b"
        if not na(st["pbSellE"]) and c > st["pbSellE"] + pbTapMax * atrValue:
            st["pbSellE"], st["pbSellDeath"] = NA, "GAPPED THRU"
        dg["pb_arms"] += int(not pbArmedB0 and not na(st["pbBuyE"])) + int(not pbArmedS0 and not na(st["pbSellE"]))
        if fxPb:
            # The resting order's own life is written to the record (it is what a judge of this design needs, and what a
            # bot would need to be told): PULLBACK_FILL when a bar trades the level, PULLBACK_CANCEL with the Pine's
            # death reason when a death path takes it first. Each names the alert it belongs to in `ref`.
            for side, filled, eK, dK, sK, armed0 in (("BUY", pbFilledB, "pbBuyE", "pbBuyDeath", "pbBuySent", pbArmedB0),
                                                     ("SELL", pbFilledS, "pbSellE", "pbSellDeath", "pbSellSent", pbArmedS0)):
                ev = ""
                if not armed0:
                    st[sK] = ""                          # a fresh arm (or none): nothing is out yet
                elif filled:
                    ev, why = "PULLBACK_FILL", "FILLED"
                    dg["pb_resting_filled"] += 1
                elif st[sK] and na(st[eK]):              # a death path took a level whose alert was out: a CANCEL
                    ev, why = "PULLBACK_CANCEL", st[dK]
                    dg["pb_resting_cancelled"] += 1
                if ev:
                    fires.append(_fire(i, t, ev, side, [
                        ("system", "BSv18"), ("type", ev), ("signal", side), ("direction", side),
                        ("signal_id", ("PBF-" if ev == "PULLBACK_FILL" else "PBX-") + side + "-" + sigTs), ("ref", st[sK]),
                        ("symbol", ticker), ("tf", tperiod), ("entry", ("n4", pbE0[eK])), ("reason", why)] + extra))
                    st[eK], st[dK], st[sK] = NA, why, ""

        # the shared payload tail (v88T) is FIXED here, before either engine fires — as in the Pine
        v88T = {"pine_ver": pineVer, "payload_schema": 2, "fired_at": timenow, "trend_age": trendAge,
                "trades_today": st["tradesToday"], "struct": structState}
        pbBuyE, pbSellE = st["pbBuyE"], st["pbSellE"]
        distIdeal = (pround(abs(c - (pbBuyE if not na(pbBuyE) else pbSellE)) / atrValue * 100) / 100
                     if (not na(pbBuyE) or not na(pbSellE)) and atrValue > 0 else -1)
        pbCoolOK = st["pbLastFire"] is None or (i - st["pbLastFire"]) >= cfg["pbCoolBars"]
        pbHtfAln = (isUpTrend and h1Bull and h4Bull) or (isDownTrend and h1Bear and h4Bear)
        common = (FEATURE_PULLBACK and cfg["pbEnable"] and cfg["ssEnable"] and tradeAllowed and pbCoolOK and
                  st["pbFiresHr"] < cfg["pbMaxHr"] and allowed and not dxySquelched and
                  (not cfg["newsBlockNew"] or not inNewsWindow))
        pbFireB = common and not na(pbBuyE) and l <= pbBuyE and c >= pbBuyE
        pbFireS = common and not na(pbSellE) and h >= pbSellE and c <= pbSellE
        pbRest: list = []
        if fxPb:
            # THE ALTERNATIVE, exactly: the alert goes out on the first bar on which the level is armed, has not been
            # traded by that bar, and the Pine's own gates pass (cooldown, hourly cap, whitelist, squelch, news) — on the
            # ARM bar itself when they do. It is a resting limit at the Pine's frozen entry / SL / TP1 / TP2, alive
            # until the Pine's own death paths (TREND FLIP, EXPIRED pbExpiry bars after the arm, GAPPED THRU). A level
            # traded before its alert could go out is spent (TAPPED UNSENT): a limit that was not resting missed it.
            # (the ARM bar's own range is history when the level becomes known at its close: it cannot spend the level)
            untouchedB = not na(pbBuyE) and not st["pbBuySent"] and (not pbArmedB0 or l > pbBuyE)
            untouchedS = not na(pbSellE) and not st["pbSellSent"] and (not pbArmedS0 or h < pbSellE)
            if not na(pbBuyE) and not st["pbBuySent"] and not untouchedB:
                st["pbBuyE"], st["pbBuyDeath"] = NA, "TAPPED UNSENT"
                dg["pb_tapped_unsent"] += 1
            if not na(pbSellE) and not st["pbSellSent"] and not untouchedS:
                st["pbSellE"], st["pbSellDeath"] = NA, "TAPPED UNSENT"
                dg["pb_tapped_unsent"] += 1
            pbFireB, pbFireS = common and untouchedB, common and untouchedS
            pbRest = [("order", "RESTING_LIMIT")]
        if pbFireB:
            E, SL, T1, T2 = st["pbBuyE"], st["pbBuySL"], st["pbBuyT1"], st["pbBuyT2"]
            rrv = (T1 - E) / (E - SL) if abs(E - SL) > 0 else 0.0
            fires.append(_fire(i, t, "PULLBACK", "BUY", [
                ("system", "BSv18"), ("type", "PULLBACK"), ("signal", "BUY"), ("direction", "BUY"),
                ("signal_id", "PB-BUY-" + sigTs), ("symbol", ticker), ("tf", tperiod), ("entry", ("n4", E)), ("sl", ("n4", SL)),
                ("tp", ("n4", T1)), ("tp1", ("n4", T1)), ("tp2", ("n4", T2)), ("rr", ("n2", rrv)),
                ("grade", "A" if pbHtfAln else "B"), ("trend", "UP"), ("htf_align", pbHtfAln), ("session", sessionTxt),
                ("news_window", inNewsWindow), ("vwap_side", vwapSide), ("rr2", ("n2", (T2 - E) / (E - SL))),
                ("level_src", st["pbBuySrc"])] + _tail(v88T) + extra
                + (pbRest + [("expires_bars", pbExpiry - (i - st["pbBuyArmBar"]))] if fxPb else [])))
            if not fxPb:
                fires[-1]["payload"][SAME_BAR_KEY] = st["pbBuyArmBar"] == i
            st["tradesToday"] += 1
            st["pbLastFire"] = i
            st["pbFiresHr"] += 1
            if fxPb:
                st["pbBuySent"] = "PB-BUY-" + sigTs  # the level stays: it is the resting order
            else:
                st["pbBuyE"] = NA
        if pbFireS:
            E, SL, T1, T2 = st["pbSellE"], st["pbSellSL"], st["pbSellT1"], st["pbSellT2"]
            rrv = (E - T1) / (SL - E) if abs(E - SL) > 0 else 0.0
            fires.append(_fire(i, t, "PULLBACK", "SELL", [
                ("system", "BSv18"), ("type", "PULLBACK"), ("signal", "SELL"), ("direction", "SELL"),
                ("signal_id", "PB-SELL-" + sigTs), ("symbol", ticker), ("tf", tperiod), ("entry", ("n4", E)), ("sl", ("n4", SL)),
                ("tp", ("n4", T1)), ("tp1", ("n4", T1)), ("tp2", ("n4", T2)), ("rr", ("n2", rrv)),
                ("grade", "A" if pbHtfAln else "B"), ("trend", "DOWN"), ("htf_align", pbHtfAln), ("session", sessionTxt),
                ("news_window", inNewsWindow), ("vwap_side", vwapSide), ("rr2", ("n2", (E - T2) / (SL - E))),
                ("level_src", st["pbSellSrc"])] + _tail(v88T) + extra
                + (pbRest + [("expires_bars", pbExpiry - (i - st["pbSellArmBar"]))] if fxPb else [])))
            if not fxPb:
                fires[-1]["payload"][SAME_BAR_KEY] = st["pbSellArmBar"] == i
            st["tradesToday"] += 1
            st["pbLastFire"] = i
            st["pbFiresHr"] += 1
            if fxPb:
                st["pbSellSent"] = "PB-SELL-" + sigTs
            else:
                st["pbSellE"] = NA

        # v18.4g — MANUAL TRADE MONITOR
        manTrendUp = h1Bull or (not h1Bear and isUpTrend)
        manTrendDn = h1Bear or (not h1Bull and isDownTrend)
        manDir = (("BUY" if manTrendUp else "SELL") if locSellOK and locBuyOK else "SELL" if locSellOK else "BUY" if locBuyOK else
                  ("BUY" if manTrendUp else "SELL") if sellZoneNear and buyZoneNear else "SELL" if sellZoneNear else
                  "BUY" if buyZoneNear else "NONE")
        manCtr = (manDir == "SELL" and manTrendUp) or (manDir == "BUY" and manTrendDn)
        manIsBuy = manDir == "BUY"
        manFB = atrValue * cfg["tpBufAtr"] if cfg["useFillBuffer"] else 0.0
        manSB = atrValue * cfg["slBufAtr"] if cfg["useFillBuffer"] else 0.0
        if manIsBuy:
            manZoneEdge = bOBh if buyZnOB and not na(bOBh) else bFt if buyZnFVG and not na(bFt) else lastLow if not na(lastLow) else NA
        else:
            manZoneEdge = sOBl if sellZnOB and not na(sOBl) else sFb if sellZnFVG and not na(sFb) else lastHigh if not na(lastHigh) else NA
        manMktE = c
        manPendE = manZoneEdge if not na(manZoneEdge) else c
        R = cfg["manRiskAtr"]
        manAtrSL = manMktE - atrValue * R - manSB if manIsBuy else manMktE + atrValue * R + manSB
        manAtrTP1 = manMktE + atrValue * R * 1.5 - manFB if manIsBuy else manMktE - atrValue * R * 1.5 + manFB
        manAtrTP2 = manMktE + atrValue * R * 3.0 - manFB if manIsBuy else manMktE - atrValue * R * 3.0 + manFB
        manStrSL = ((manZoneEdge - atrValue * 0.3 - manSB if manIsBuy else manZoneEdge + atrValue * 0.3 + manSB)
                    if not na(manZoneEdge) else manAtrSL)
        manStrSL = pmin(manStrSL, manMktE - atrValue * cfg["manMinSlAtr"]) if manIsBuy else pmax(manStrSL, manMktE + atrValue * cfg["manMinSlAtr"])
        mx = atrValue * cfg["manMaxTpAtr"]
        if manIsBuy:
            manStrTP1 = pivotR1 - manFB if not na(pivotR1) and pivotR1 > manMktE and pivotR1 - manMktE <= mx else manAtrTP1
            manStrTP2 = pivotR2 - manFB if not na(pivotR2) and pivotR2 > manMktE and pivotR2 - manMktE <= mx else manAtrTP2
        else:
            manStrTP1 = pivotS1 + manFB if not na(pivotS1) and pivotS1 < manMktE and manMktE - pivotS1 <= mx else manAtrTP1
            manStrTP2 = pivotS2 + manFB if not na(pivotS2) and pivotS2 < manMktE and manMktE - pivotS2 <= mx else manAtrTP2
        manAtrRR = abs(manAtrTP2 - manMktE) / abs(manMktE - manAtrSL) if abs(manMktE - manAtrSL) > 0 else 0.0
        manStrRR = abs(manStrTP2 - manMktE) / abs(manMktE - manStrSL) if abs(manMktE - manStrSL) > 0 else 0.0
        manUseStr = manStrRR >= manAtrRR
        manSL, manTP1, manTP2 = (manStrSL, manStrTP1, manStrTP2) if manUseStr else (manAtrSL, manAtrTP1, manAtrTP2)
        manRR = pround((manStrRR if manUseStr else manAtrRR) * 10) / 10
        manMethod = "structure" if manUseStr else "ATR"
        manStatus = ("no zone" if manDir == "NONE" else ("CONFIRMED" if buyTrigOK else "REJECTION" if buyRejectC else "ZONE TOUCH")
                     if manIsBuy else ("CONFIRMED" if sellTrigOK else "REJECTION" if sellRejectC else "ZONE TOUCH"))
        manGatePass = locBuyOK or locSellOK
        if cfg["manAlertOn"] and manGatePass:
            fires.append(_fire(i, t, "MANUAL_GATE", manDir, [
                ("system", "BSv18"), ("type", "MANUAL_GATE"), ("dir", manDir), ("status", manStatus),
                ("mkt_entry", ("n4", manMktE)), ("pending_entry", ("n4", manPendE)), ("sl", ("n4", manSL)),
                ("tp1", ("n4", manTP1)), ("tp2", ("n4", manTP2)), ("rr", ("n1", manRR)), ("method", manMethod)] + extra))

        # SECTION 17 — legacy chart signal state (labels only)
        buyCondition = (isUpTrend and htfBullAgree and nearSupport and rsiBull and volOk and sessionTrade and spreadOk and
                        not adxTrendWeak and tradeAllowed and dxyBullConfirm)
        sellCondition = (isDownTrend and htfBearAgree and nearResistance and rsiBear and volOk and sessionTrade and spreadOk and
                         not adxTrendWeak and tradeAllowed and dxySellConfirm)
        barsElapsed = i - st["sigBar"] if st["sigBar"] is not None else 9999
        slHit = (not na(st["sigMicroSL"]) and not na(st["sigEntry"]) and
                 ((st["sigDir"] == "BUY" and c < st["sigMicroSL"]) or (st["sigDir"] == "SELL" and c > st["sigMicroSL"])))
        if ((st["sigDir"] == "BUY" and isDownTrend) or (st["sigDir"] == "SELL" and isUpTrend)) or barsElapsed > 20 or slHit:
            st["sigEntry"], st["sigMicroSL"], st["sigDir"], st["sigBar"] = NA, NA, "NONE", None
        acct = cfg["accountSize"] * cfg["riskPct"] / 100
        if buyCondition:
            sl_ = pmax(lastLow - pipZone, c - atrSL)
            risk = abs(c - sl_)
            tp1_, tp2_ = c + risk, c + risk * cfg["rr"]
            sTP, sSL = c + cfg["swingTarget"], c - cfg["swingStop"]
            swR = pround(cfg["swingTarget"] / cfg["swingStop"] * 10) / 10
            # (the label's "Lots:" line is not drawn — Shyam 2026-11-28: lot size is SignalMesh's)
            if tp2_ > c and sl_ < c and sTP > c and sSL < c:
                st["sigEntry"], st["sigMicroSL"], st["sigDir"], st["sigBar"] = c, sl_, "BUY", i
                label(i, l, "MICRO BUY\nE:    " + tostr(c, "#.##") + "\nSL:   " + tostr(sl_, "#.##") + "\nTP1:  " + tostr(tp1_, "#.##") +
                      "\nTP2:  " + tostr(tp2_, "#.##") + "\nScore:" + str(scoreBuy) + "/10",
                      "label_up", col("green", 5))
                label(i, l - atrValue * 1.5, "SWING BUY\nE:   " + tostr(c, "#.##") + "\nSL:  " + tostr(sSL, "#.##") +
                      "\nTP:  " + tostr(sTP, "#.##") + "\nR:R  1:" + tostr(swR, "#.#"), "label_up", col("blue", 5))
        if sellCondition:
            sl_ = pmin(lastHigh + pipZone, c + atrSL)
            risk = abs(sl_ - c)
            tp1_, tp2_ = c - risk, c - risk * cfg["rr"]
            sTP, sSL = c - cfg["swingTarget"], c + cfg["swingStop"]
            swR = pround(cfg["swingTarget"] / cfg["swingStop"] * 10) / 10
            if tp2_ < c and sl_ > c and sTP < c and sSL > c:
                st["sigEntry"], st["sigMicroSL"], st["sigDir"], st["sigBar"] = c, sl_, "SELL", i
                label(i, h, "MICRO SELL\nE:    " + tostr(c, "#.##") + "\nSL:   " + tostr(sl_, "#.##") + "\nTP1:  " + tostr(tp1_, "#.##") +
                      "\nTP2:  " + tostr(tp2_, "#.##") + "\nScore:" + str(scoreSell) + "/10",
                      "label_down", col("red", 5))
                label(i, h + atrValue * 1.5, "SWING SELL\nE:   " + tostr(c, "#.##") + "\nSL:  " + tostr(sSL, "#.##") +
                      "\nTP:  " + tostr(sTP, "#.##") + "\nR:R  1:" + tostr(swR, "#.#"), "label_down", col("orange", 5))

        # SECTION 18 — CHART ELEMENTS
        ma20, ma50 = ema20S[i], ema50S[i]
        plots["ema20"].append((ma20, col("green") if isUpTrend else col("red")))
        plots["ema50"].append((ma50, col("lime") if isUpTrend else col("maroon")))
        barcolors.append(col("green") if isUpTrend else col("red") if isDownTrend else col("gray"))
        bg.append([x for x in (sessionBG if cfg["showSessionBG"] else None, midBG) if x])
        if not na(highSwing):
            shapes.append({"t": t, "shape": "triangledown", "location": "abovebar", "color": col("red", 20), "title": "Swing High"})
        if not na(lowSwing):
            shapes.append({"t": t, "shape": "triangleup", "location": "belowbar", "color": col("green", 20), "title": "Swing Low"})
        if cfg["showPivot"] and islast:
            for nm, lv, cl, wd, sty in (("PP", pivotP, col("white", 20), 2, "dashed"), ("R1", pivotR1, col("red", 20), 1, "dotted"),
                                        ("R2", pivotR2, col("red", 30), 1, "dotted"), ("R3", pivotR3, col("red", 40), 1, "dotted"),
                                        ("S1", pivotS1, col("green", 20), 1, "dotted"), ("S2", pivotS2, col("green", 30), 1, "dotted"),
                                        ("S3", pivotS3, col("green", 40), 1, "dotted")):
                line(i - 50, lv, i + 30, lv, cl, wd, sty, "right")
            for nm, lv, cl in (("PP", pivotP, col("white", 30)), ("R1", pivotR1, col("red", 30)), ("R2", pivotR2, col("red", 40)),
                               ("R3", pivotR3, col("red", 50)), ("S1", pivotS1, col("green", 30)), ("S2", pivotS2, col("green", 40)),
                               ("S3", pivotS3, col("green", 50))):
                label(i + 2, lv, nm + " " + tostr(lv, "#.##"), "label_left", cl, size="tiny")

        # SECTION 19 — PENDING ORDER LEVELS (STRUCTURAL SESSION BRAIN)
        recAsia, recLon = inAsia and not inLondon, inLondon and not inNewYork
        for rec, prv, hk, lk in ((recAsia, "prvAsia", "asiaH", "asiaL"), (recLon, "prvLon", "lonH", "lonL"),
                                 (inNewYork, "prvNY", "nyH", "nyL")):
            if rec and not st[prv]:
                st[hk], st[lk] = h, l
            elif rec:
                st[hk], st[lk] = max(nz(st[hk], h), h), min(nz(st[lk], l), l)
        lonRecEnded = st["prvLon"] and not recLon      # read BEFORE the update below (used by fix `ny_trap` only)
        st["prvAsia"], st["prvLon"], st["prvNY"] = recAsia, recLon, inNewYork
        asiaH, asiaL, lonH, lonL, nyH, nyL = (st[k] for k in ("asiaH", "asiaL", "lonH", "lonL", "nyH", "nyL"))
        nyCloseY = dClose2
        k = oil.idx(t)
        oilClose, oilClose1 = (oil.c[k], oil.c[k - 1]) if k >= 1 else (NA, NA)
        oilSpike = not na(oilClose) and not na(oilClose1) and oilClose1 > 0 and ((oilClose - oilClose1) / oilClose1) * 100 > 2.0
        oilTxt = "SPIKE ↑ risk-off" if oilSpike else "calm"
        atrExpand = not na(atrAvg) and atrValue > atrAvg * 1.2
        sessHi = lonH if inLondon else nyH if inNewYork else asiaH
        sessLo = lonL if inLondon else nyL if inNewYork else asiaL
        sessRng = sessHi - sessLo if not na(sessHi) and not na(sessLo) else NA
        sessPct = pround(((c - sessLo) / sessRng) * 100) if not na(sessRng) and sessRng > 0 else NA
        pendHiGate = ((sOBh if not na(sOBh) and sellZnOB else sFt if not na(sFt) and sellZnFVG else lastHigh if not na(lastHigh) else NA)
                      if sellZoneNear else NA)
        pendLoGate = ((bOBl if not na(bOBl) and buyZnOB else bFb if not na(bFb) and buyZnFVG else lastLow if not na(lastLow) else NA)
                      if buyZoneNear else NA)
        pendHiSess = asiaH if inLondon else lonH if inNewYork else nyH if not na(nyH) else pdHigh
        pendLoSess = asiaL if inLondon else lonL if inNewYork else nyL if not na(nyL) else pdLow
        psm = cfg["pendSrcMode"]
        pendHiSrc = pendHiSess if psm == "Session range" else pendHiGate if psm == "Gate zone (FVG/OB/swing)" else (pendHiGate if not na(pendHiGate) else pendHiSess)
        pendLoSrc = pendLoSess if psm == "Session range" else pendLoGate if psm == "Gate zone (FVG/OB/swing)" else (pendLoGate if not na(pendLoGate) else pendLoSess)
        pendHiRaw, pendLoRaw = pendHiSrc, pendLoSrc
        pendRngA = (pendHiSrc - pendLoSrc) / atrValue if not na(pendHiSrc) and not na(pendLoSrc) and atrValue > 0 else NA
        pendInvalid = not na(pendRngA) and pendRngA < 1.0
        if pendInvalid:
            pendHiSrc, pendLoSrc = NA, NA
        pendBrokeUp = FEATURE_RANGE_BROKEN and not na(pendHiSrc) and c > pendHiSrc
        pendBrokeDn = FEATURE_RANGE_BROKEN and not na(pendLoSrc) and c < pendLoSrc

        # SECTION 7c — NY TRAP PROTOCOL
        nyRegime = ("TRAP" if inAnyNYKz and isMetalsOrFX else "TREND" if inAnyNYKz and isIndex else
                    "TRAP" if inAnyNYKz and isCrypto else "NEUTRAL")
        barRange = h - l
        isBigCandle = not na(rngAvg20S[i]) and rngAvg20S[i] > 0 and barRange >= rngAvg20S[i] * cfg["trapVolMult"]
        # FIDELITY: the Pine updates prvLon (line 1881) BEFORE this test (line 1953), so `not inLondon and prvLon`
        # can only be true when recLon is true while inLondon is false — never. lonRngLast stays na and the trap
        # detector never fires in the Pine. Copied as written (a port that is "more alive" than the Pine is not a copy).
        if fxTrap:
            # fix `ny_trap` — the rule the Pine's names and texts describe ("lonRngLast", "lonRngAvg5", "London not tight",
            # "London H swept on big candle"): when London's range stops being recorded, remember its size; London WAS
            # TIGHT when that size is under 80 % of the average of the last five London ranges. Three things stop it in
            # the Pine: prvLon is updated (1881) before it is tested (1953); since v18.10 prvLon follows recLon, which
            # ends when NY opens, hours before `not inLondon` — so even "test, then update" never sees the edge; and
            # ta.sma(lonRngLast, 5) averages five chart BARS of a value that changes once a day, i.e. the value itself.
            # Here: the edge is "was recording London on the previous bar, is not now" (the previous value, tested
            # before the update), and the average is over the last five recorded London SESSIONS, this one included.
            if lonRecEnded:
                st["lonRngLast"] = nz(lonH, h) - nz(lonL, l)
                st["lonRanges"].append(st["lonRngLast"])
            hist["lonRngLast"].append(st["lonRngLast"])
            lr = st["lonRanges"][-5:]
        else:
            if not inLondon and st["prvLon"]:
                st["lonRngLast"] = nz(lonH, h) - nz(lonL, l)
            hist["lonRngLast"].append(st["lonRngLast"])
            lr = hist["lonRngLast"][-5:]
        lonRngAvg5 = sum(lr) / 5 if len(lr) == 5 and not any(na(x) for x in lr) else NA
        lonWasTight = not na(st["lonRngLast"]) and not na(lonRngAvg5) and lonRngAvg5 > 0 and st["lonRngLast"] < lonRngAvg5 * 0.8
        brokeAbove, brokeBelow = not na(lonH) and h > lonH, not na(lonL) and l < lonL
        trapFiredUp = inAnyNYKz and nyRegime == "TRAP" and isBigCandle and lonWasTight and brokeAbove
        trapFiredDown = inAnyNYKz and nyRegime == "TRAP" and isBigCandle and lonWasTight and brokeBelow
        trapBias = "BEARISH-REV" if trapFiredUp else "BULLISH-REV" if trapFiredDown else "—"
        dg["trap_bars"] += int(trapFiredUp or trapFiredDown)
        trapDetail = ("London H swept on big candle — expect reversal" if trapFiredUp else
                      "London L swept on big candle — expect reversal" if trapFiredDown else
                      ("Watching London range for sweep" if lonWasTight else "London not tight — trap pattern unlikely")
                      if inAnyNYKz and nyRegime == "TRAP" else "—")
        atrPadRaw = atr14[i] * cfg["atrPadMultNY"] if inAnyNYKz and cfg["atrPadMultNY"] > 0 else 0.0
        atrPad = pmin(atrPadRaw, cfg["atrPadCapPips"] * pipZone)
        atrPadActive = atrPad > 0
        pendHiPadded = pendHiSrc + atrPad if not na(pendHiSrc) else NA
        pendLoPadded = pendLoSrc - atrPad if not na(pendLoSrc) else NA
        tgtSource = ("Asia (FRESH)" if inLondon and not na(asiaH) and not na(asiaL) else
                     "London (FRESH)" if inNewYork and not na(lonH) and not na(lonL) else
                     "NY yest (STALE)" if not na(nyH) and not na(nyL) else "PDH/PDL (STALE)")
        tgtSourceFresh = (inLondon and not na(asiaH) and not na(asiaL)) or (inNewYork and not na(lonH) and not na(lonL))
        pendHiFromGate = psm != "Session range" and not na(pendHiGate)
        pendLoFromGate = psm != "Session range" and not na(pendLoGate)
        pendHiSrcTxt = "──" if na(pendHiSrc) else ("OB" if sellZnOB else "FVG" if sellZnFVG else "SWING-H") if pendHiFromGate else tgtSource
        pendLoSrcTxt = "──" if na(pendLoSrc) else ("OB" if buyZnOB else "FVG" if buyZnFVG else "SWING-L") if pendLoFromGate else tgtSource
        pendRange = pendHiSrc - pendLoSrc if not na(pendHiSrc) and not na(pendLoSrc) else NA
        tightThreshold = TIGHT_THR.get(market, 5.0) if cfg["tightAutoPerSym"] else cfg["tightManualPts"]
        rangeTooTight = cfg["useTightFilter"] and not na(pendRange) and pendRange < tightThreshold
        rangeTightTxt = (tostr(pendRange, "#.####") + (" < " if rangeTooTight else " ≥ ") + tostr(tightThreshold, "#.####")
                         if not na(pendRange) else "no range yet")
        hideEntries = rangeTooTight and cfg["tightAction"] == "Warn + hide entries"
        redWarn = rangeTooTight and cfg["tightAction"] == "Warn + red background"
        pendHiEntrySrc = pendHiPadded if atrPadActive else pendHiSrc
        pendLoEntrySrc = pendLoPadded if atrPadActive else pendLoSrc
        pendSellE = pendHiEntrySrc - pipZone if not na(pendHiEntrySrc) else NA
        pendSellSL = pendHiSrc + atrSL if not na(pendHiSrc) else NA
        pendSellTP1 = pendHiSrc - (pendHiSrc - pendLoSrc) * 0.5 if not na(pendHiSrc) and not na(pendLoSrc) else NA
        pendSellTP2 = pendLoSrc if not na(pendLoSrc) else NA
        pendBuyE = pendLoEntrySrc + pipZone if not na(pendLoEntrySrc) else NA
        pendBuySL = pendLoSrc - atrSL if not na(pendLoSrc) else NA
        pendBuyTP1 = pendLoSrc + (pendHiSrc - pendLoSrc) * 0.5 if not na(pendHiSrc) and not na(pendLoSrc) else NA
        pendBuyTP2 = pendHiSrc if not na(pendHiSrc) else NA
        pendTPbuf = atrValue * cfg["tpBufAtr"] if cfg["useFillBuffer"] else 0.0
        pendSLbuf = atrValue * cfg["slBufAtr"] if cfg["useFillBuffer"] else 0.0
        pendSellTP1, pendSellTP2, pendSellSL = pendSellTP1 + pendTPbuf, pendSellTP2 + pendTPbuf, pendSellSL + pendSLbuf
        pendBuyTP1, pendBuyTP2, pendBuySL = pendBuyTP1 - pendTPbuf, pendBuyTP2 - pendTPbuf, pendBuySL - pendSLbuf
        pendRiskS = abs(pendSellE - pendSellSL) if not na(pendSellE) and not na(pendSellSL) else NA
        pendRiskB = abs(pendBuyE - pendBuySL) if not na(pendBuyE) and not na(pendBuySL) else NA
        distSell = pround(abs(c - pendSellE) * 100) / 100 if not na(pendSellE) else NA
        distBuy = pround(abs(c - pendBuyE) * 100) / 100 if not na(pendBuyE) else NA
        pendRRS = (pround(abs(pendSellTP2 - pendSellE) / abs(pendSellE - pendSellSL) * 10) / 10
                   if not any(na(x) for x in (pendSellTP2, pendSellE, pendSellSL)) and abs(pendSellE - pendSellSL) > 0.001 else NA)
        pendRRB = (pround(abs(pendBuyTP2 - pendBuyE) / abs(pendBuyE - pendBuySL) * 10) / 10
                   if not any(na(x) for x in (pendBuyTP2, pendBuyE, pendBuySL)) and abs(pendBuyE - pendBuySL) > 0.001 else NA)
        pendSellAtMkt = not na(pendSellE) and c >= pendSellE
        pendBuyAtMkt = not na(pendBuyE) and c <= pendBuyE
        buyStopE = pendHiRaw + pipZone if not na(pendHiRaw) else NA
        sellStopE = pendLoRaw - pipZone if not na(pendLoRaw) else NA

        # SMART SCALP (f_smartScalp)
        ss = _smart_scalp(cfg, c=c, atrValue=atrValue, atrSL=atrSL, pipZone=pipZone, mintick=mintick, aeSLFloor=aeSLFloor,
                          lastLow=lastLow, prevLow=prevLow, lastHigh=lastHigh, prevHigh=prevHigh, recentLow10=lo10[i],
                          recentHigh10=hi10[i], bFt=bFt, bFb=bFb, sFt=sFt, sFb=sFb, bOBh=bOBh, bOBl=bOBl, sOBh=sOBh, sOBl=sOBl,
                          ma50=ema50S[i], rangeLow=rangeLow, rangeHigh=rangeHigh, pivots=(pivotR1, pivotR2, pivotR3, pivotS1, pivotS2, pivotS3),
                          pdHigh=pdHigh, pdLow=pdLow)
        threshold = cfg["fcThreshold"]
        scoreOKbuy = scoreBuy >= threshold and (not cfg["fcRequireDom"] or scoreBuy > scoreSell)
        scoreOKsell = scoreSell >= threshold and (not cfg["fcRequireDom"] or scoreSell > scoreBuy)
        baseGate = cfg["ssEnable"] and tradeAllowed and sessionTrade
        buyRR, sellRR, buyRisk, sellRisk = ss["buyRR"], ss["sellRR"], ss["buyRisk"], ss["sellRisk"]
        v1b = not (isDownTrend and st["lastChoch"] == "DOWN" and bearInducement)
        v2b = h4Bull or not h4Bear
        v3b = not (sweepRecent and lastSweepType == "BUY-SIDE SWEPT")
        v4b = buyRR >= cfg["fcMinRR"]
        v5b = ss["buyTP1struct"]
        v6b = spreadOk
        v1s = not (isUpTrend and st["lastChoch"] == "UP" and bullInducement)
        v2s = h4Bear or not h4Bull
        v3s = not (sweepRecent and lastSweepType == "SELL-SIDE SWEPT")
        v4s = sellRR >= cfg["fcMinRR"]
        v5s = ss["sellTP1struct"]
        v6s = spreadOk
        bV = sum(map(int, (v1b, v2b, v3b, v4b, v5b, v6b)))
        sV = sum(map(int, (v1s, v2s, v3s, v4s, v5s, v6s)))
        macroBuyRaw = ((((1 if dxyFalling else 0) + (-1 if dxyRising else 0) + (-1 if oilSpike else 0)) if isMetals else 0) +
                       (((1 if dxyFalling else 0) + (-1 if dxyRising else 0)) if isBTC else 0) +
                       (((1 if dxyRising else 0) + (-1 if dxyFalling else 0)) if isJPY else 0) +
                       (((1 if yieldFalling else 0) + (-1 if yieldRising else 0)) if isMetals else 0) +
                       (((1 if yieldFalling else 0) + (-1 if yieldRising else 0)) if isBTC else 0) +
                       (((1 if yieldRising else 0) + (-1 if yieldFalling else 0)) if isJPY else 0) +
                       (((1 if yieldFalling else 0) + (-1 if yieldRising else 0)) if isIndex else 0))
        macroSellRaw = ((((1 if dxyRising else 0) + (-1 if dxyFalling else 0) + (-1 if oilSpike else 0)) if isMetals else 0) +
                        (((1 if dxyRising else 0) + (-1 if dxyFalling else 0)) if isBTC else 0) +
                        (((1 if dxyFalling else 0) + (-1 if dxyRising else 0)) if isJPY else 0) +
                        (((1 if yieldRising else 0) + (-1 if yieldFalling else 0)) if isMetals else 0) +
                        (((1 if yieldRising else 0) + (-1 if yieldFalling else 0)) if isBTC else 0) +
                        (((1 if yieldFalling else 0) + (-1 if yieldRising else 0)) if isJPY else 0) +
                        (((1 if yieldRising else 0) + (-1 if yieldFalling else 0)) if isIndex else 0))
        macroBuy = max(macroBuyRaw, -cfg["fcMacroCap"])
        macroSell = max(macroSellRaw, -cfg["fcMacroCap"])
        adjScoreBuy = min(10, max(0, scoreBuy + macroBuy))
        adjScoreSell = min(10, max(0, scoreSell + macroSell))
        bGrade = ("A+" if adjScoreBuy >= 9 and bV == 6 and dailyBull and h4Bull else "A" if adjScoreBuy >= 8 and bV >= 5 and h4Bull else
                  "B" if adjScoreBuy >= 7 and bV >= 5 else "C" if adjScoreBuy >= 7 and bV >= 4 else "D")
        sGrade = ("A+" if adjScoreSell >= 9 and sV == 6 and dailyBear and h4Bear else "A" if adjScoreSell >= 8 and sV >= 5 and h4Bear else
                  "B" if adjScoreSell >= 7 and sV >= 5 else "C" if adjScoreSell >= 7 and sV >= 4 else "D")
        fireBuy = baseGate and scoreOKbuy and buyRisk > 0.0 and (not cfg["lgApplyChart"] or (locBuyOK and lgBuyCooldownOK))
        fireSell = baseGate and scoreOKsell and sellRisk > 0.0 and (not cfg["lgApplyChart"] or (locSellOK and lgSellCooldownOK))
        bGradeOK = cfg["fcFireAllGrades"] or bGrade in ("A+", "A", "B")
        sGradeOK = cfg["fcFireAllGrades"] or sGrade in ("A+", "A", "B")
        fireBuyBot = fireBuy and v4b and bGradeOK and locBuyOK and lgBuyCooldownOK and buyTrigOK
        fireSellBot = fireSell and v4s and sGradeOK and locSellOK and lgSellCooldownOK and sellTrigOK
        htfAlign = (isUpTrend and h1Bull and h4Bull) or (isDownTrend and h1Bear and h4Bear)
        newsOK = not cfg["newsBlockNew"] or not inNewsWindow
        md = cfg["lgMaxEntryDist"]
        fireBuyBot = fireBuyBot and allowed and not dxySquelched and newsOK and (md <= 0.0 or buyDistZ <= md)
        fireSellBot = fireSellBot and allowed and not dxySquelched and newsOK and (md <= 0.0 or sellDistZ <= md)
        trendStr = "UP" if isUpTrend else "DOWN" if isDownTrend else "NONE"
        killzone = kzLabel if inAnyNYKz else "OFF"
        for side, on in (("BUY", fireBuyBot), ("SELL", fireSellBot)):
            if not on:
                continue
            B = side == "BUY"
            fires.append(_fire(i, t, "SMART_SCALP", side, [
                ("system", "BSv18"), ("type", "SMART_SCALP"), ("mode", cfg["ssMode"]), ("signal", side), ("direction", side),
                ("signal_id", f"SS-{side}-{sigTs}"), ("symbol", ticker), ("tf", tperiod), ("entry", ("n4", c)),
                ("sl", ("n4", ss["buySL"] if B else ss["sellSL"])), ("tp", ("n4", ss["buyTP1"] if B else ss["sellTP1"])),
                ("tp1", ("n4", ss["buyTP1"] if B else ss["sellTP1"])), ("tp2", ("n4", ss["buyTP2"] if B else ss["sellTP2"])),
                ("score", scoreBuy if B else scoreSell), ("adj_score", adjScoreBuy if B else adjScoreSell),
                ("rr", ("n2", buyRR if B else sellRR)), ("grade", bGrade if B else sGrade), ("vetoes_passed", bV if B else sV),
                ("v1_trend", v1b if B else v1s), ("v2_htf", v2b if B else v2s), ("v3_sweep", v3b if B else v3s),
                ("v4_rr", v4b if B else v4s), ("v5_struct_tp", v5b if B else v5s), ("v6_spread", v6b if B else v6s),
                ("macro_score", macroBuy if B else macroSell), ("dxy_dir", dxyTxt), ("oil_spike", oilSpike), ("atr_expand", atrExpand),
                ("trend", trendStr), ("htf_align", htfAlign), ("choch", chochTxt), ("inducement", inducementTxt), ("sweep", sweepTxt),
                ("zone", fibZoneTxt), ("rsi", pround(rsiValue)), ("adx", pround(adxVal)), ("session", sessionTxt),
                ("htf_full", htfFullAgree), ("ny_regime", nyRegime), ("killzone", killzone), ("trap_bias", trapBias),
                ("atr_pad", ("n4", atrPad)), ("dxy_squelch", dxySquelched), ("vol_regime", volLevel), ("trend_day", trendDayOK),
                ("yield_dir", yieldTxt), ("loc_gate", "ON" if useLG else "OFF"),
                ("loc_zone", st["buyZoneMem"] if B else st["sellZoneMem"]), ("news_window", inNewsWindow), ("vwap_side", vwapSide)]
                + _tail(v88T) + [("dist_ideal", ("num", distIdeal)),
                                 ("entry_dist_atr", ("num", pround((buyDistZ if B else sellDistZ) * 100) / 100))] + extra))
        if fireBuyBot:
            st["lgLastBuyFireBar"] = i
        if fireSellBot:
            st["lgLastSellFireBar"] = i
        if fireBuyBot or fireSellBot:
            st["tradesToday"] += 1
        if fireBuy:
            shapes.append({"t": t, "shape": "triangleup", "location": "belowbar", "color": "#00ff88", "title": "SS BUY"})
        if fireSell:
            shapes.append({"t": t, "shape": "triangledown", "location": "abovebar", "color": "#ff3366", "title": "SS SELL"})

        # SMART SCALP — STATE TRACKING (panel latch, auto-clear, chart lines)
        for on, side in ((fireBuy, "BUY"), (fireSell, "SELL")):
            if on:
                B = side == "BUY"
                st.update(saEntry=c, saSL=ss["buySL"] if B else ss["sellSL"], saTP1=ss["buyTP1"] if B else ss["sellTP1"],
                          saTP2=ss["buyTP2"] if B else ss["sellTP2"], saScore=scoreBuy if B else scoreSell,
                          saRR=buyRR if B else sellRR, saGrade=bGrade if B else sGrade,
                          saDir=side, saBar=i, saActive=True)
        saDir = st["saDir"]
        saTpHit = (saDir == "BUY" and not na(st["saTP2"]) and h >= st["saTP2"]) or (saDir == "SELL" and not na(st["saTP2"]) and l <= st["saTP2"])
        saSlHit = (saDir == "BUY" and not na(st["saSL"]) and c < st["saSL"]) or (saDir == "SELL" and not na(st["saSL"]) and c > st["saSL"])
        saFlip = (saDir == "BUY" and isDownTrend) or (saDir == "SELL" and isUpTrend)
        saTimeout = st["saActive"] and st["saBar"] is not None and i - st["saBar"] > cfg["saExpireBars"]
        if st["saActive"] and (saTimeout or saTpHit or saSlHit or saFlip):
            st["saActive"] = False
            st["saEndWhy"] = "TP2 HIT" if saTpHit else "SL HIT" if saSlHit else "trend flip" if saFlip else "expired"
        names = ("ssLnE", "ssLnSL", "ssLnT1", "ssLnT2")
        lbls = ("ssLbE", "ssLbSL", "ssLbT1", "ssLbT2")
        if not st["saActive"] or (cfg["ssShowLines"] and (fireBuy or fireSell)):
            for nm in names:
                draw.delete("line", obj[nm]); obj[nm] = None if not st["saActive"] else obj[nm]
            for nm in lbls:
                draw.delete("label", obj[nm]); obj[nm] = None if not st["saActive"] else obj[nm]
        if cfg["ssShowLines"] and (fireBuy or fireSell):
            sV_ = ss["buySL"] if fireBuy else ss["sellSL"]
            t1V = ss["buyTP1"] if fireBuy else ss["sellTP1"]
            t2V = ss["buyTP2"] if fireBuy else ss["sellTP2"]
            obj["ssLnE"] = line(i, c, i + 40, c, "#ffaa00", 3, "solid", "right")
            obj["ssLnSL"] = line(i, sV_, i + 40, sV_, "#ff3366", 3, "dashed", "right")
            obj["ssLnT1"] = line(i, t1V, i + 40, t1V, "#00ff88", 2, "dashed", "right")
            obj["ssLnT2"] = line(i, t2V, i + 40, t2V, "#00ff88", 3, "dashed", "right")
            obj["ssLbE"] = label(i + 40, c, "E " + tostr(c, "#.####"), "label_left", "#ffaa00", "#000000", "normal")
            obj["ssLbSL"] = label(i + 40, sV_, "SL " + tostr(sV_, "#.####"), "label_left", "#ff3366", "#FFFFFF", "normal")
            obj["ssLbT1"] = label(i + 40, t1V, "TP1 " + tostr(t1V, "#.####"), "label_left", "#00ff88", "#000000", "normal")
            obj["ssLbT2"] = label(i + 40, t2V, "TP2 " + tostr(t2V, "#.####"), "label_left", "#00ff88", "#000000", "normal")
        if st["saActive"] and islast:
            for nm in lbls:
                draw.set("label", obj[nm], t=bt(i + 5))

        # series history for [1]/[2] references
        hist["lastHigh"].append(lastHigh)
        hist["lastLow"].append(lastLow)
        hist["sellRejectC"].append(sellRejectC)
        hist["buyRejectC"].append(buyRejectC)
        hist["h1Bull"].append(h1Bull)
        hist["h1Bear"].append(h1Bear)

        if islast:
            S = {k_: v_ for k_, v_ in locals().items() if not k_.startswith("_") and isinstance(v_, (bool, int, float, str, type(None)))}
            S.update(scoreBuy=scoreBuy, scoreSell=scoreSell, bGrade=bGrade, sGrade=sGrade, ss=ss)

    panels = _panels(cfg, S, st, market) if n else {}
    # WHY (v18-explain-v1), only when asked for: words over the values this run already holds for its last bar.
    # Read-only: nothing above is changed by it and no fire depends on it (see explain.py).
    why = None
    if explain and n:
        from . import explain as _explain_mod
        why = _explain_mod.build(cfg, S, st, T[-1])
    labels = list(draw.objs["label"].values())
    if diag is not None:
        diag.update(dg)
    return {
        **({"population": population(fx), "fixes": sorted(fx), "base_engine": ENGINE_VERSION, "logic_ver": pineVer} if fx else {}),
        "engine": engine_name(fx), "pine_ver": PINE_VER, "symbol": symbol, "ticker": ticker, "tf": tf, "market": market,
        "symbol_allowed": allowed, "bars": n, "through_bar": T[-1] if n else None,
        "fires": fires, "panels": panels, **({"explain": why} if explain else {}),
        "drawing": {"labels": labels, "lines": list(draw.objs["line"].values()), "boxes": list(draw.objs["box"].values()),
                    "plots": {"ema20": [{"t": T[i], "v": v, "color": cl} for i, (v, cl) in enumerate(plots["ema20"]) if not na(v)],
                              "ema50": [{"t": T[i], "v": v, "color": cl} for i, (v, cl) in enumerate(plots["ema50"]) if not na(v)],
                              "mid": [{"t": T[i], "v": v} for i, v in enumerate(plots["mid"]) if not na(v)]},
                    "barcolor": [{"t": T[i], "color": cl} for i, cl in enumerate(barcolors)],
                    "bgcolor": [{"t": T[i], "colors": cs} for i, cs in enumerate(bg) if cs],
                    "shapes": shapes},
    }


def _tail(v88T: dict) -> list:
    return [("pine_ver", v88T["pine_ver"]), ("payload_schema", v88T["payload_schema"]), ("fired_at", v88T["fired_at"]),
            ("trend_age", v88T["trend_age"]), ("trades_today", v88T["trades_today"]), ("struct", v88T["struct"])]


def _render(fields: list) -> tuple[str, dict]:
    """The alert() string exactly as the Pine concatenates it, and the same values as a dict.
    ("n4", x) = str.tostring(x, "#.####") · ("n2", x) "#.##" · ("n1", x) "#.#" · ("num", x) str.tostring(x)."""
    parts, out = [], {}
    for k, v in fields:
        if isinstance(v, tuple):
            kind, x = v
            s = tostr(x, {"n4": "#.####", "n2": "#.##", "n1": "#.#"}.get(kind, ""))
            parts.append(f'"{k}":{s}')
            out[k] = None if na(x) else float(s) if s not in ("NaN",) else None
        elif isinstance(v, bool):
            parts.append(f'"{k}":{"true" if v else "false"}')
            out[k] = v
        elif isinstance(v, float) and na(v):
            parts.append(f'"{k}":NaN')               # Pine's str.tostring(na) — the payload keeps None (JSON has no NaN)
            out[k] = None
        elif isinstance(v, int):
            parts.append(f'"{k}":{v}')
            out[k] = v
        else:
            parts.append(f'"{k}":"{v}"')
            out[k] = v
    return "{" + ",".join(parts) + "}", out


# ADDED by the terminal to its own parsed record of a PULLBACK fire (`payload`), never to the Pine's alert string: true
# when the level was armed on the very bar that fired it. The Pine can do that (line 1488: ta.lowest(low, 24) includes
# the current bar, so a bar can arm on its own low and satisfy the tap rule of line 1585 in the same pass) and its
# payload does not say so. Append-only: no Pine key is renamed or removed; `alert` stays the Pine's string, verbatim.
# Not written by the pb_fill design, whose rule is to alert on the arm bar.
SAME_BAR_KEY = "armed_and_fired_same_bar"


def _fire(i: int, t: int, kind: str, side: str, fields: list) -> dict:
    raw, payload = _render(fields)
    return {"bar": i, "bar_time": t, "type": kind, "direction": side, "alert": raw, "payload": payload}


def _smart_scalp(cfg, *, c, atrValue, atrSL, pipZone, mintick, aeSLFloor, lastLow, prevLow, lastHigh, prevHigh, recentLow10,
                 recentHigh10, bFt, bFb, sFt, sFb, bOBh, bOBl, sOBh, sOBl, ma50, rangeLow, rangeHigh, pivots, pdHigh, pdLow) -> dict:
    """f_smartScalp(): SL candidates (tightest), structure TP ladder (>= 1R, TP2 >= TP1 + 0.5R), fill buffers."""
    R1, R2, R3, S1, S2, S3 = pivots
    buySLarr = [x - pipZone for x in (lastLow, prevLow, recentLow10, bFb, bOBl, ma50, rangeLow) if not na(x) and (x - pipZone) < c]
    buySLraw = max(buySLarr) if buySLarr else c - atrSL
    buySL = pmin(pmax(buySLraw, c - atrValue * cfg["ssAtrCap"]), c - atrValue * aeSLFloor)
    buyTParr = sorted(x for x in (R1, R2, R3, lastHigh, prevHigh, recentHigh10, sFt, rangeHigh, sOBl, pdHigh) if not na(x) and x > c)
    buyRisk = abs(c - buySL)
    buyTP1 = buyTP2 = NA
    b1s = b2s = False
    idx = next((k for k, v in enumerate(buyTParr) if v >= c + buyRisk), -1) if not na(buyRisk) else -1
    if idx >= 0:
        buyTP1, b1s = buyTParr[idx], True
        for v in buyTParr[idx + 1:]:
            if v >= buyTP1 + buyRisk * 0.5:
                buyTP2, b2s = v, True
                break
    if na(buyTP1):
        buyTP1, b1s = c + buyRisk * 1.8, False
    if na(buyTP2):
        buyTP2, b2s = buyTP1 + buyRisk * 1.0, False
    if buyTP2 - buyTP1 < buyRisk * 0.5:
        buyTP2, b2s = buyTP1 + buyRisk * 0.8, False
    if cfg["useFillBuffer"]:
        buyTP1 = pmax(c + mintick, buyTP1 - atrValue * cfg["tpBufAtr"])
        buyTP2 = pmax(buyTP1 + mintick, buyTP2 - atrValue * cfg["tpBufAtr"])
        buySL = pmin(c - mintick, buySL - atrValue * cfg["slBufAtr"])

    sellSLarr = [x + pipZone for x in (lastHigh, prevHigh, recentHigh10, sFt, sOBh, ma50, rangeHigh) if not na(x) and (x + pipZone) > c]
    sellSLraw = min(sellSLarr) if sellSLarr else c + atrSL
    sellSL = pmax(pmin(sellSLraw, c + atrValue * cfg["ssAtrCap"]), c + atrValue * aeSLFloor)
    sellTParr = sorted((x for x in (S1, S2, S3, lastLow, prevLow, recentLow10, bFb, rangeLow, bOBh, pdLow) if not na(x) and x < c), reverse=True)
    sellRisk = abs(sellSL - c)
    sellTP1 = sellTP2 = NA
    s1s = s2s = False
    idx = next((k for k, v in enumerate(sellTParr) if v <= c - sellRisk), -1) if not na(sellRisk) else -1
    if idx >= 0:
        sellTP1, s1s = sellTParr[idx], True
        for v in sellTParr[idx + 1:]:
            if v <= sellTP1 - sellRisk * 0.5:
                sellTP2, s2s = v, True
                break
    if na(sellTP1):
        sellTP1, s1s = c - sellRisk * 1.8, False
    if na(sellTP2):
        sellTP2, s2s = sellTP1 - sellRisk * 1.0, False
    if sellTP1 - sellTP2 < sellRisk * 0.5:
        sellTP2, s2s = sellTP1 - sellRisk * 0.8, False
    if cfg["useFillBuffer"]:
        sellTP1 = pmin(c - mintick, sellTP1 + atrValue * cfg["tpBufAtr"])
        sellTP2 = pmin(sellTP1 - mintick, sellTP2 + atrValue * cfg["tpBufAtr"])
        sellSL = pmax(c + mintick, sellSL + atrValue * cfg["slBufAtr"])
    buyRR = abs(buyTP1 - c) / buyRisk if buyRisk > 0.0 else 0.0
    sellRR = abs(c - sellTP1) / sellRisk if sellRisk > 0.0 else 0.0
    return dict(buySL=buySL, buyTP1=buyTP1, buyTP2=buyTP2, buyRisk=buyRisk, buyRR=buyRR, buyTP1struct=b1s,
                sellSL=sellSL, sellTP1=sellTP1, sellTP2=sellTP2, sellRisk=sellRisk, sellRR=sellRR, sellTP1struct=s1s)


# ----------------------------------------------------------------- SECTION 20 — DASHBOARDS
def _fs(v) -> str:
    return tostr(v, "#.##") if not na(v) else "──"


def _panels(cfg: dict, S: dict, st: dict, market: str) -> dict:
    """The Pine's tables as rows of cells [text, colour, background], as of the last CLOSED bar.
    Row order, texts and colours follow Section 20 cell for cell."""
    g = S.get
    W, NOTE, AMBER, NAVY = "#FFFFFF", "#aaccff", "#ffaa00", "rgba(26,31,58,0.7)"
    cell = lambda text, color=W, bgc=None: [text, color, bgc]
    sc = lambda s: col("lime") if s >= 8 else col("yellow") if s >= 5 else col("red")
    isUp, isDn, c = g("isUpTrend"), g("isDownTrend"), g("c")
    rsiValue, adxVal, atrValue = g("rsiValue"), g("adxVal"), g("atrValue")
    htfBullAgree, htfBearAgree, dailyBull, dailyBear = g("htfBullAgree"), g("htfBearAgree"), g("dailyBull"), g("dailyBear")
    biasDir = ("STRONG BULL" if isUp and htfBullAgree and dailyBull and adxVal >= 20 else "BULL (weak)" if isUp and adxVal < 20 else
               "BULL" if isUp else "STRONG BEAR" if isDn and htfBearAgree and dailyBear and adxVal >= 20 else
               "BEAR (weak)" if isDn and adxVal < 20 else "BEAR" if isDn else "NEUTRAL")
    biasClr = col("lime") if "BULL" in biasDir else col("red") if "BEAR" in biasDir else col("orange")
    sb, ss_ = g("scoreBuy"), g("scoreSell")
    readyBuy = isUp and htfBullAgree and g("rsiBull") and g("volOk")
    readySell = isDn and htfBearAgree and g("rsiBear") and g("volOk")
    rangeLow, rangeHigh = g("rangeLow"), g("rangeHigh")
    nearSup = not na(rangeLow) and c <= rangeLow + atrValue * 0.3
    nearRes = not na(rangeHigh) and c >= rangeHigh - atrValue * 0.3
    ssd = g("ss") or {}
    fcT, fcMinRR = cfg["fcThreshold"], cfg["fcMinRR"]

    def why(side):
        B = side == "BUY"
        mine, other = (sb, ss_) if B else (ss_, sb)
        grade = g("bGrade") if B else g("sGrade")
        rr = ssd.get("buyRR" if B else "sellRR", 0.0)
        if g("fireBuyBot" if B else "fireSellBot"):
            return "ALL GATES PASS"
        if not cfg["ssEnable"]:
            return "webhook OFF"
        if mine < fcT:
            return f"score {mine} < {fcT}"
        if cfg["fcRequireDom"] and mine <= other:
            return ("SELL side scores >= BUY" if B else "BUY side scores >= SELL")
        if grade not in ("A+", "A", "B"):
            return f"grade {grade} (need B+)"
        if rr < fcMinRR:
            return f"R:R {tostr(rr, '#.##')} < {tostr(fcMinRR, '#.#')}"
        if not g("locBuyOK" if B else "locSellOK"):
            return "gate: " + g("locBuyTxt" if B else "locSellTxt")
        if not g("lgBuyCooldownOK" if B else "lgSellCooldownOK"):
            return "cooldown"
        return "DXY squelch" if g("dxySquelched") else "session/veto"

    trendTxt = "▲ UP" if isUp else "▼ DOWN" if isDn else "── NONE"
    tclr = lambda b, r: col("lime") if b else col("red") if r else col("orange")
    sessClr = {"NEW YORK": col("orange", 20), "LONDON": col("blue", 20), "ASIA": col("purple", 20)}.get(g("sessionTxt"), col("gray", 20))
    rsiTxt2 = "OB " if rsiValue > cfg["rsiOB"] else "OS " if rsiValue < cfg["rsiOS"] else "OK "
    srPct = ("+" + tostr(pround(((c - rangeLow) / c) * 10000) / 100) + "% above" if nearSup and not na(rangeLow) and rangeLow > 0 else
             tostr(pround(((c - rangeHigh) / c) * 10000) / 100) + "% below" if nearRes and not na(rangeHigh) and rangeHigh > 0 else
             tostr(pround(((c - rangeLow) / (rangeHigh - rangeLow)) * 100)) + "% in range"
             if not na(rangeHigh) and not na(rangeLow) and rangeHigh > rangeLow else "no S/R yet")
    sweepTxt, lastSweepType = g("sweepTxt"), st["lastSweepType"]
    sweepClr = (col("lime") if g("sweepRecent") and lastSweepType == "BUY-SIDE SWEPT" else
                col("red") if g("sweepRecent") and lastSweepType == "SELL-SIDE SWEPT" else
                col("red") if g("equalHighs") else col("lime") if g("equalLows") else col("gray"))
    fvgT = g("fvgStatusTxt")
    fvgClr = {"ABOVE FVG": col("lime"), "IN BULL FVG": col("teal"), "BELOW FVG": col("red"), "IN BEAR FVG": col("orange")}.get(fvgT, col("gray"))
    obT = st["lastOBtype"]
    obClr = col("lime") if "STRONG" in obT else col("gray") if obT == "NONE" else col("yellow")
    volLevel = g("volLevel")
    vlClr = col("red") if volLevel == "HIGH" else col("yellow") if volLevel == "MEDIUM" else col("lime")
    rr = cfg["rr"]
    nyR = g("nyRegime")
    kz = g("inAnyNYKz")
    kzc = col("yellow") if g("inKzPre") else col("orange") if g("inKzOpen") else col("aqua") if g("inKzAfter") else col("gray")
    dxySq = g("dxySquelched")
    yR, yF = g("yieldRising"), g("yieldFalling")
    newsW, volHigh = g("inNewsWindow"), g("volHigh")
    botB, botS = g("fireBuyBot"), g("fireSellBot")
    minB, minS = g("minFactorsBuy"), g("minFactorsSell")

    def hdr(a, b="", c_="WHY?", bgc=col("navy") if False else "rgba(26,31,58,0.6)", cb=W, cc=col("orange")):
        return [cell(a, W, bgc), cell(b, cb, bgc), cell(c_, cc, bgc)]

    def row(a, b, clr, c_):
        return [cell(a), cell(b, clr), cell(c_, NOTE)]

    main = [
        [cell(market, W, "#1a1f3a"), cell(g("sessionTxt"), W, sessClr), cell(tostr(c, "#.##"), col("yellow"), "#1a1f3a")],
        [cell("BIAS", W, NAVY), cell(biasDir, biasClr, NAVY), cell("HTF aligned ✔" if g("htfFullAgree") else "HTF mixed", col("lime") if g("htfFullAgree") else col("orange"), NAVY)],
        [cell("Score BUY"), cell(f"{sb}/10", sc(sb)), cell("STRONG BUY" if sb >= 8 else "POSSIBLE BUY" if sb >= 5 else "WEAK — wait", col("lime") if sb >= 8 else col("lime", 30) if sb >= 5 else col("gray"))],
        [cell("Score SELL"), cell(f"{ss_}/10", sc(ss_)), cell("STRONG SELL" if ss_ >= 8 else "POSSIBLE SELL" if ss_ >= 5 else "WEAK — wait", col("red") if ss_ >= 8 else col("red", 30) if ss_ >= 5 else col("gray"))],
        [cell("Bull/Bear"), cell(f"{minB} bull", col("lime") if minB >= 3 else col("red")), cell(f"{minS} bear", col("lime") if minS >= 3 else col("red"))],
        row("Pattern", g("currentPatternTxt"), col("lime") if g("candlePatternOk") else col("red") if g("candlePatternOkBear") else col("orange") if g("isDoji") or g("insideBar") else col("gray"),
            "Indecision" if g("isDoji") else "Consolidation" if g("insideBar") else "Active pattern"),
        hdr("── FILTERS ──"),
        row("15m Trend", trendTxt, col("lime") if isUp else col("red") if isDn else col("gray"), "STRUCT: " + g("structState") + (" ⚠" if g("structState") == "TRANSITION" else "")),
        row("H1 Trend", "▲ BULL" if g("h1Bull") else "▼ BEAR" if g("h1Bear") else "── MIX", tclr(g("h1Bull"), g("h1Bear")), "H1 context"),
        row("H4 Trend", "▲ BULL" if g("h4Bull") else "▼ BEAR" if g("h4Bear") else "── MIX", tclr(g("h4Bull"), g("h4Bear")), "H4 safe to buy" if g("h4Bull") else "H4 safe to sell" if g("h4Bear") else "H4 conflict"),
        row("Daily", "▲ BULL" if dailyBull else "▼ BEAR" if dailyBear else "── MIX", tclr(dailyBull, dailyBear), "Big picture bias"),
        row("HTF Align", "✔ YES" if g("htfFullAgree") else "✘ NO", col("lime") if g("htfFullAgree") else col("red"), "info — affects GRADE only, never blocks bot"),
        hdr("── MOMENTUM ──"),
        row("RSI", rsiTxt2 + tostr(pround(rsiValue)), col("red") if rsiValue > cfg["rsiOB"] else col("lime") if rsiValue < cfg["rsiOS"] else W,
            "Overbought caution" if rsiValue > cfg["rsiOB"] else "Oversold — possible buy" if rsiValue < cfg["rsiOS"] else "Neutral, no pressure"),
        row("Volume", "✔ OK" if g("volOk") else "✘ LOW", col("lime") if g("volOk") else col("red"), "chart signals only — NEVER blocks bot"),
        row("ATR SL", tostr(pround(g("atrSL") * 100) / 100), col("yellow"), "Mkt avg move: " + tostr(pround(atrValue * 100) / 100)),
        row("Trend Str", g("trendStrengthTxt") + " ADX:" + tostr(pround(adxVal)),
            col("lime") if g("adxTrendStrong") else col("yellow") if g("adxTrendModerate") else col("red"),
            "Strong momentum" if g("adxTrendStrong") else "Moderate push" if g("adxTrendModerate") else "Choppy — avoid"),
        row("Risk $", "$" + tostr(pround(cfg["accountSize"] * cfg["riskPct"] / 100 * 100) / 100), col("yellow"), "Max loss per trade"),
        hdr("── SMART MONEY ──"),
        row("Price Zone", "≈ SUPPORT" if nearSup else "≈ RESIST" if nearRes else "≈ MID", col("lime") if nearSup else col("red") if nearRes else col("orange"), srPct),
        row("Fib Zone", g("fibZoneTxt"), col("red") if g("inPremium") else col("lime") if g("inDiscount") else col("orange"),
            "Discount = buy zone" if g("inDiscount") else "Premium = sell zone" if g("inPremium") else "At equilibrium"),
        row("CHoCH", g("chochTxt"), (col("lime") if st["lastChoch"] == "UP" else col("red")) if g("chochRecent") else col("gray"),
            "Structure reversed recently" if g("chochRecent") else "No recent CHoCH"),
        row("Inducement", g("inducementTxt"), col("red") if g("bearInducement") else col("lime") if g("bullInducement") else col("gray"),
            "Trap before DROP" if g("bearInducement") else "Trap before RALLY" if g("bullInducement") else "No trap detected"),
        row("Liquidity", sweepTxt, sweepClr, "Pool above — sweep risk" if g("equalHighs") else "Pool below — sweep risk" if g("equalLows") else "No pool nearby"),
        row("FVG", fvgT, fvgClr, "Institutional imbalance" if g("fvgPresent") else "No active FVG"),
        row("OB Strength", obT, obClr, "Fresh — not mitigated" if g("obStatusTxt") == "FRESH" else "Mitigated — weaker" if g("obStatusTxt") == "MITIGATED" else "No OB"),
        row("Pivot Near", g("nearestPivotName") + " " + tostr(g("nearestPivotVal"), "#.##"), col("yellow") if g("atPivot") else W,
            "Above PP = bull bias" if g("abovePP") else "Below PP = bear bias"),
        row("EMA Cross", "20>50 BULL" if g("ma20") > g("ma50") else "20<50 BEAR", col("lime") if g("ma20") > g("ma50") else col("red"), "EMA momentum direction"),
        hdr("── EXECUTION ──"),
        [cell("Session"), cell(g("sessionTxt"), W, sessClr),
         cell("Active — trade allowed" if g("inLondon") or g("inNewYork") else "Asia — scoring enabled" if g("inAsia") and cfg["fcAsiaScore"] else "Off hours — avoid", NOTE)],
        row("Volatility", volLevel, vlClr, "Big move expected" if volLevel == "HIGH" else "Normal conditions"),
        row("Range stress", "NORMAL" if g("spreadOk") else "HIGH", col("lime") if g("spreadOk") else col("red"), "3-bar range proxy — real spread lives in MT5"),
        row("R:R Quality", "EXCELLENT" if rr >= 2.5 else "GOOD" if rr >= 2.0 else "POOR", col("lime") if rr >= 2.5 else col("yellow") if rr >= 2.0 else col("red"), "R:R = 1:" + tostr(rr, "#.#")),
        row("Scalp", "▲ SC BUY" if g("scalpTickBull") else "▼ SC SELL" if g("scalpTickBear") else "─",
            col("lime") if g("scalpTickBull") else col("red") if g("scalpTickBear") else col("gray"),
            "Momentum shift UP" if g("scalpTickBull") else "Momentum shift DOWN" if g("scalpTickBear") else "No scalp signal"),
        hdr("── SIGNAL ──", "", "", cc=W),
        [cell("Signal", W, NAVY), cell("▲ BUY READY" if readyBuy else "▼ SELL READY" if readySell else "● WAIT", col("lime") if readyBuy else col("red") if readySell else col("orange"), NAVY),
         cell("Session OK" if g("sessionTrade") else "Off hours", NOTE, NAVY)],
        row("▲ Gate BUY", g("locBuyTxt"), col("lime") if g("locBuyOK") and cfg["useLocationGate"] else col("gray"), "@ " + st["buyZoneMem"] if g("buyZoneOK") else "wait retest below"),
        row("▼ Gate SELL", g("locSellTxt"), col("red") if g("locSellOK") and cfg["useLocationGate"] else col("gray"), "@ " + st["sellZoneMem"] if g("sellZoneOK") else "wait retest above"),
        row("Min 3/5 Buy", ("GO " if minB >= 3 else "WAIT ") + f"{minB}/5", col("lime") if minB >= 3 else col("red"), "Trend+HTF+RSI+Vol+Zone"),
        row("Min 3/5 Sell", ("GO " if minS >= 3 else "WAIT ") + f"{minS}/5", col("lime") if minS >= 3 else col("red"), "Trend+HTF+RSI+Vol+Zone"),
        [cell("🤖 BOT ▲ BUY", W, NAVY), cell("🔥 FIRED" if botB else "wait", col("lime") if botB else col("gray"), col("green", 60) if botB else NAVY), cell(why("BUY"), col("lime") if botB else col("orange"), NAVY)],
        [cell("🤖 BOT ▼ SELL", W, NAVY), cell("🔥 FIRED" if botS else "wait", col("red") if botS else col("gray"), col("red", 60) if botS else NAVY), cell(why("SELL"), col("red") if botS else col("orange"), NAVY)],
        hdr("── v16 RISK ──", bgc=col("maroon", 30)),
        [cell("Risk Gate"), cell("BOT-SIDE", col("gray"), NAVY), cell("Pine never blocks on quota/PnL — council + bot hold the real account state", NOTE)],
        row("Fires Today", f"{st['tradesToday']} (this chart)", col("orange") if st["tradesToday"] >= cfg["maxTradesPerDay"] else col("lime"), "info + payload field — global cap lives in the bot"),
        row("Daily Loss", "-" + tostr(cfg["maxDailyLossPct"]) + "% cap", col("gray"), "enforced BOT-side — Pine can't see closed PnL"),
        hdr("── NY PROTOCOL ──", "ENABLED" if cfg["useNYProtocol"] else "OFF", "v18.3 regime-aware", bgc=col("purple", 30),
            cb=col("lime") if cfg["useNYProtocol"] else col("gray"), cc=NOTE),
        row("Killzone", g("kzLabel") if kz else "—", kzc,
            ("ATR pad active +" + tostr(pround(g("atrPad") * 10000) / 10000) if g("atrPadActive") else "no ATR pad") if kz else "outside NY windows"),
        row("NY Regime", nyR, col("fuchsia") if nyR == "TRAP" else col("aqua") if nyR == "TREND" else col("gray"),
            "metals/FX — watch for reversal" if nyR == "TRAP" else "indices — cash open drive" if nyR == "TREND" else "standard logic"),
        row("Trap Detector", g("trapBias"), col("red") if g("trapFiredUp") else col("lime") if g("trapFiredDown") else col("gray"), g("trapDetail")),
        row("DXY Squelch", g("dxySqTxt"), col("red") if dxySq else col("lime") if cfg["useDXYSquelch"] else col("gray"),
            "blocking new fires" if dxySq else ("1m: " + (tostr(pround(g("dxyM1Pct") * 1000) / 1000) + "% (thr " + tostr(cfg["dxySquelchPct"]) + "%)"
                                                         if not na(g("dxyM1Pct")) else "no data")) if cfg["useDXYSquelch"] else "filter off"),
        hdr("── LOCATION GATE ──", "ENABLED" if cfg["useLocationGate"] else "OFF", "MODE: " + cfg["lgMarketMode"] + (" | TREND DAY" if g("trendDayOK") else ""),
            bgc=col("teal", 30), cb=col("lime") if cfg["useLocationGate"] else col("gray"), cc=NOTE),
        row("US 10Y Yield", g("yieldTxt"), col("red") if yR else col("lime") if yF else col("orange"), "headwind for BUY" if yR else "tailwind for BUY" if yF else "neutral"),
        row("Adaptive", "OFF" if not cfg["useAdaptive"] else "NEWS WINDOW" if newsW else "HIGH-VOL MODE" if volHigh else "normal",
            col("gray") if not cfg["useAdaptive"] else col("orange") if newsW else col("red") if volHigh else col("lime"),
            "fixed v18.4 math" if not cfg["useAdaptive"] else "SL floor widened — no blocking" if newsW else "zones tighter, SL floor wider" if volHigh else "standard thresholds"),
    ]

    # DASHBOARD 2 — STRUCTURAL BRAIN
    pendInvalid, pendRngA = g("pendInvalid"), g("pendRngA")
    pBU, pBD, sAM, bAM = g("pendBrokeUp"), g("pendBrokeDn"), g("pendSellAtMkt"), g("pendBuyAtMkt")
    hideE = g("hideEntries")
    pendRRS, pendRRB = g("pendRRS"), g("pendRRB")
    distSell, distBuy = g("distSell"), g("distBuy")
    sessPct = g("sessPct")
    rngTight, noRng = g("rangeTooTight"), na(g("pendRange"))
    tightClr = col("silver") if noRng else W if rngTight else col("lime")
    tightBg = (col("gray", 60) if noRng else col("red") if rngTight and g("redWarn") else col("maroon", 40) if rngTight else
               col("green", 70) if cfg["useTightFilter"] else col("gray", 60))
    tsF = g("tgtSourceFresh")
    pbSt = lambda e_, dd: ("OFF" if not cfg["pbEnable"] else ("✝ " + dd if dd else "no setup") if na(e_) else "ARMED — waiting tap")
    pbStC = lambda e_, dd: (col("gray") if not cfg["pbEnable"] else (col("orange") if dd else col("gray")) if na(e_) else col("orange"))
    pSE, pBE = st["pbSellE"], st["pbBuyE"]
    sp = g("sessPct")
    sessPosNote = (("ABOVE range — expansion" if sp > 100 else "BELOW range — expansion" if sp < 0 else "near high — sell zone" if sp > 70 else
                    "near low — buy zone" if sp < 30 else "mid-range — wait") if not na(sp) else "session starting")
    isMetals = market in ("Silver", "Gold")
    dxyR, dxyF = g("dxyRising"), g("dxyFalling")
    brain = [
        [cell("⚠ FORMING " + tostr(pendRngA, "#.#") + "/1.0 ATR — stops live below" if pendInvalid else "STRUCTURAL BRAIN",
              col("orange") if pendInvalid else AMBER, col("red", 60) if pendInvalid else "#1a1f3a"),
         cell("▼ SELL ⚠ RANGE BROKEN" if pBU else "▼ SELL ⚠ LIMIT BELOW MKT" if sAM else "▼ SELL LMT",
              col("gray") if pBU else col("orange") if sAM else col("red"), col("gray", 80) if pBU else col("orange", 70) if sAM else col("red", 70)),
         cell("▲ BUY ⚠ RANGE BROKEN" if pBD else "▲ BUY ⚠ LIMIT ABOVE MKT" if bAM else "▲ BUY LMT",
              col("gray") if pBD else col("orange") if bAM else col("lime"), col("gray", 80) if pBD else col("orange", 70) if bAM else col("green", 70))],
        [cell("Entry"), cell("⚠ TIGHT" if hideE else _fs(g("pendSellE")), col("orange") if hideE or sAM else col("red")),
         cell("⚠ TIGHT" if hideE else _fs(g("pendBuyE")), col("orange") if hideE or bAM else col("lime"))],
        [cell("Stop Loss"), cell("—" if hideE else _fs(g("pendSellSL")), col("red")), cell("—" if hideE else _fs(g("pendBuySL")), col("red"))],
        [cell("TP 1"), cell("—" if hideE else _fs(g("pendSellTP1")), col("lime")), cell("—" if hideE else _fs(g("pendBuyTP1")), col("lime"))],
        [cell("TP 2"), cell("—" if hideE else _fs(g("pendSellTP2")), col("lime")), cell("—" if hideE else _fs(g("pendBuyTP2")), col("lime"))],
        # "Lots (est)" row REMOVED at Shyam's request (2026-11-28): lot size is SignalMesh's, not this display's.
        [cell("R:R (ladder)"),
         cell("1:" + tostr(pendRRS, "#.#") + (" ⚠" if pendRRS < 1 else "") if not na(pendRRS) else "──", col("red") if not na(pendRRS) and pendRRS < 1 else W),
         cell("1:" + tostr(pendRRB, "#.#") + (" ⚠" if pendRRB < 1 else "") if not na(pendRRB) else "──", col("red") if not na(pendRRB) and pendRRB < 1 else W)],
        [cell("Distance"),
         cell(tostr(distSell) + " (" + tostr(distSell / atrValue, "#.#") + " ATR)" if not na(distSell) and atrValue > 0 else "──", col("orange")),
         cell(tostr(distBuy) + " (" + tostr(distBuy / atrValue, "#.#") + " ATR)" if not na(distBuy) and atrValue > 0 else "──", col("orange"))],
        [cell("── STOP ORDERS ──", AMBER, NAVY), cell("▼ SELL STOP", col("red"), NAVY), cell("▲ BUY STOP", col("lime"), NAVY)],
        [cell("Trigger"), cell(_fs(g("sellStopE")), col("red")), cell(_fs(g("buyStopE")), col("lime"))],
        [cell("Meaning"), cell("range low breaks = momentum SELL", NOTE), cell("range high breaks = momentum BUY", NOTE)],
        [cell("── SESSIONS ──", AMBER, NAVY), cell("HIGH", NOTE, NAVY), cell("LOW", NOTE, NAVY)],
        [cell("Asia ●" if g("inAsia") else "Asia", col("lime") if g("inAsia") else NOTE), cell(_fs(g("asiaH")), col("red")), cell(_fs(g("asiaL")), col("lime"))],
        [cell("London ●" if g("inLondon") else "London", col("lime") if g("inLondon") else NOTE), cell(_fs(g("lonH")), col("red")), cell(_fs(g("lonL")), col("lime"))],
        [cell("NY ●" if g("inNewYork") else "NY", col("lime") if g("inNewYork") else NOTE), cell(_fs(g("nyH")), col("red")), cell(_fs(g("nyL")), col("lime"))],
        [cell("── KEY LEVELS ──", AMBER, NAVY), cell("Level", NOTE, NAVY), cell("Why it matters", NOTE, NAVY)],
        [cell("PDH"), cell(_fs(g("pdHigh")), col("red")), cell("yesterday high — liquidity above", NOTE)],
        [cell("PDL"), cell(_fs(g("pdLow")), col("lime")), cell("yesterday low — liquidity below", NOTE)],
        [cell("NY Close"), cell(_fs(g("nyCloseY")), col("aqua")), cell("yesterday close — day anchor", NOTE)],
        [cell("NWOG"), cell(_fs(st["nwogOpen"]), col("purple")), cell("week open gap — magnet level", NOTE)],
        [cell("ORG High"), cell(_fs(st["orgHigh"]), col("orange")), cell("NY 9:30 open range top", NOTE)],
        [cell("ORG Low"), cell(_fs(st["orgLow"]), col("orange")), cell("NY 9:30 open range bottom", NOTE)],
        [cell("Midnight"), cell(_fs(st["midnightOpen"]), col("aqua")), cell("NY 00:00 open — ICT day bias", NOTE)],
        [cell("── MACRO ──", AMBER, NAVY), cell("Reading", NOTE, NAVY), cell("Effect", NOTE, NAVY)],
        [cell("DXY"), cell(g("dxyTxt"), col("red") if dxyR else col("lime") if dxyF else col("orange")),
         cell(("metals BEAR" if dxyR else "metals BULL" if dxyF else "neutral") if isMetals else "n/a", NOTE)],
        [cell("Oil 1H"), cell(g("oilTxt"), col("orange") if g("oilSpike") else col("gray")), cell("gold ↑ likely" if g("oilSpike") else "no risk-off", NOTE)],
        [cell("ATR"), cell("EXPAND ↑" if g("atrExpand") else "normal", "#ffaa00" if g("atrExpand") else col("gray")), cell("moves bigger" if g("atrExpand") else "moves normal", NOTE)],
        [cell("Sess Pos"), cell(tostr(sessPct) + "% of range" if not na(sessPct) else "──", col("yellow")), cell(sessPosNote, NOTE)],
        [cell("— forming / no range" if noRng else "⚠ TOO TIGHT — skip" if rngTight else "✔ Range OK" if cfg["useTightFilter"] else "filter off", tightClr, tightBg),
         cell(g("rangeTightTxt"), tightClr, tightBg), cell("stop orders still live" if noRng else "no profit room" if rngTight else "range > min", tightClr, tightBg)],
        [cell("Level src (▼|▲)", W, NAVY), cell(g("pendHiSrcTxt"), col("aqua") if g("pendHiFromGate") else col("lime") if tsF else col("orange"), NAVY),
         cell(g("pendLoSrcTxt"), col("aqua") if g("pendLoFromGate") else col("lime") if tsF else col("orange"), NAVY)],
        [cell("── VWAP (v18.7) ──", AMBER, NAVY), cell("Level", NOTE, NAVY), cell("Bias", NOTE, NAVY)],
        [cell("Daily VWAP"), cell(_fs(g("dVwap")), col("aqua")),
         cell("price above — bull lean" if g("vwapSide") == "ABOVE" else "price below — bear lean", col("lime") if g("vwapSide") == "ABOVE" else col("red"))],
        [cell(""), cell(""), cell("")],
        [cell("── PULLBACK (v18.7) ──", AMBER, NAVY), cell("▼ SELL", col("red"), NAVY), cell("▲ BUY", col("lime"), NAVY)],
        [cell("Status"), cell(pbSt(pSE, st["pbSellDeath"]), pbStC(pSE, st["pbSellDeath"])), cell(pbSt(pBE, st["pbBuyDeath"]), pbStC(pBE, st["pbBuyDeath"]))],
        [cell("Entry"), cell(_fs(pSE), col("red")), cell(_fs(pBE), col("lime"))],
        [cell("Stop (1.5 ATR)"), cell(_fs(NA if na(pSE) else st["pbSellSL"]), col("red")), cell(_fs(NA if na(pBE) else st["pbBuySL"]), col("red"))],
        [cell("TP1"), cell(_fs(NA if na(pSE) else st["pbSellT1"]), col("lime")), cell(_fs(NA if na(pBE) else st["pbBuyT1"]), col("lime"))],
    ]

    # MANUAL MONITOR
    manDir, manCtr = g("manDir"), g("manCtr")
    manClr = col("lime") if manDir == "BUY" else col("red") if manDir == "SELL" else col("gray")
    mStat = g("manStatus")
    mStatClr = {"CONFIRMED": col("lime"), "REJECTION": col("orange"), "ZONE TOUCH": col("yellow")}.get(mStat, col("gray"))
    manRR, gp = g("manRR"), g("manGatePass")
    manual = [
        [cell("✋ MANUAL MONITOR", "#00e5ff", "#0a1f2a"), cell(manDir + (" ⚠CTR" if manCtr else ""), col("orange") if manCtr else manClr, "#0a1f2a")],
        [cell("Status"), cell(mStat + (" · counter-trend" if manCtr else ""), col("orange") if manCtr else mStatClr)],
        [cell("Market entry"), cell(_fs(g("manMktE")), col("aqua"))],
        [cell("Pending entry"), cell(_fs(g("manPendE")), col("orange"))],
        [cell("Stop Loss"), cell(_fs(g("manSL")), col("red"))],
        [cell("TP 1"), cell(_fs(g("manTP1")), col("lime"))],
        [cell("TP 2"), cell(_fs(g("manTP2")), col("lime"))],
        [cell("R:R"), cell("1:" + tostr(manRR, "#.#") + " (" + g("manMethod") + ")", col("lime") if manRR >= 1.5 else col("orange"))],
        [cell("Gate"), cell(("PASS — counter-trend ⚠" if manCtr else "PASS — you can trade") if gp else "wait",
                            (col("orange") if manCtr else col("lime")) if gp else col("gray"))],
    ]

    # PIVOT TABLE
    npn = g("nearestPivotName")

    def pvt(nm, lv):
        bgp = col("yellow", 50) if npn == nm else col("black", 80)
        clr = col("red") if "R" in nm else col("lime") if "S" in nm else W
        return [cell(nm, clr, bgp), cell(tostr(lv, "#.##"), clr, bgp), cell(tostr(pround(abs(c - lv) * 100) / 100), NOTE, bgp)]
    abovePP = g("abovePP")
    pivot = [[cell("PIVOT", W, NAVY), cell("Level", W, NAVY), cell("Dist", W, NAVY)]] + [pvt(nm, g(k)) for nm, k in (
        ("R3", "pivotR3"), ("R2", "pivotR2"), ("R1", "pivotR1"), ("PP", "pivotP"), ("S1", "pivotS1"), ("S2", "pivotS2"), ("S3", "pivotS3"))] + [
        [cell("vs PP"), cell("ABOVE PP" if abovePP else "BELOW PP", col("lime") if abovePP else col("red")), cell(tostr(c, "#.##"))],
        [cell("Bias", W, NAVY), cell("▲ BULL BIAS" if abovePP else "▼ BEAR BIAS", col("lime") if abovePP else col("red"), NAVY), cell(npn, col("yellow"), NAVY)]]

    # SMART SCALP PANEL
    live = st["saActive"]
    saDir, saGrade, saRR = st["saDir"], st["saGrade"], st["saRR"]
    dirClr = "#555555" if not live else "#00ff88" if saDir == "BUY" else "#ff3366" if saDir == "SELL" else "#555555"
    firedConf = g("fireBuy") or g("fireSell")
    endWhy = st["saEndWhy"]
    statTxt = "● LIVE" if live else "★ FIRED" if firedConf else endWhy if endWhy else "scanning"
    statClr = "#00ff88" if live else "#ffaa00" if firedConf else "#00ff88" if endWhy == "TP2 HIT" else "#ff3366" if endWhy == "SL HIT" else "#888888"
    grdClr = "#555555" if not live else {"A+": "#00ffff", "A": "#00ff88", "B": "#ffaa00", "C": "#ff8800", "D": "#ff3366"}.get(saGrade, "#555555")
    grdShow = saGrade if live else "—"
    grdNote = {"A+": "best", "A": "strong", "B": "good", "C": "ok", "D": "weak"}.get(grdShow, "")
    barsAgo = (g("i") - st["saBar"]) if st["saBar"] is not None else 0
    rrShow = "1:" + tostr(saRR, "#.##") if live and not na(saRR) else "—"
    rrClr = "#00ff88" if live and not na(saRR) and saRR >= 2.5 else "#ffaa00" if live and not na(saRR) and saRR >= 1.8 else "#ff3366"
    rrNote = "good" if live and not na(saRR) and saRR >= 2.5 else "ok" if live and not na(saRR) and saRR >= 1.8 else "low" if live else ""
    s4 = lambda v: tostr(v, "#.####") if live and not na(v) else "—"
    pcConf = manDir != "NONE" and saDir != "NONE" and st["saBar"] is not None and barsAgo <= 16 and manDir != saDir
    scalp = [
        [cell("★ SMART SCALP " + cfg["ssMode"], AMBER, "#1a1f3a")],
        [cell("WAITING" if not live else "▲ BUY" if saDir == "BUY" else "▼ SELL" if saDir == "SELL" else "WAITING", dirClr), cell(statTxt, statClr)],
        [cell("ENTRY", W, NAVY), cell(s4(st["saEntry"]), "#ffaa00")],
        [cell("STOP LOSS", W, NAVY), cell(s4(st["saSL"]), "#ff3366")],
        [cell("TP 1", W, NAVY), cell(s4(st["saTP1"]), "#00ff88")],
        [cell("TP 2", W, NAVY), cell(s4(st["saTP2"]), "#00ff88")],
        [cell("GRADE", W, NAVY), cell(grdShow + " " + grdNote, grdClr)],
        [cell("R:R", W, NAVY), cell(rrShow + " " + rrNote, rrClr)],
        # lots REMOVED from this row at Shyam's request (2026-11-28): lot size is SignalMesh's.
        [cell("Score", "#00ffff", NAVY), cell(f"{st['saScore']}/10" if live else f"Buy {sb} Sell {ss_}", "#ffaa00")],
        [cell("Now", "#888888", NAVY), cell(tostr(c, "#.####"), "#00ffff")],
        [cell("Age", "#888888", NAVY), cell((f"{barsAgo} bars" if live and barsAgo > 0 else "now" if live else "—") + " " + g("sessionTxt"), "#00ffff")],
        [cell("⚠ CONFLICT" if pcConf else "Panels", W if pcConf else "#666666", col("red", 10) if pcConf else NAVY),
         cell(f"Scalp {saDir} vs Manual {manDir}" if pcConf else "agree / idle", col("yellow") if pcConf else "#666666", col("red", 40) if pcConf else None)],
    ]
    out = {"main": {"position": cfg["dashPos"], "rows": main}, "brain": {"position": cfg["pendPos"], "rows": brain},
           "pivot": {"position": cfg["pvtPos"], "rows": pivot}}
    if cfg["showManual"]:
        out["manual"] = {"position": cfg["manPos"], "rows": manual}
    if cfg["ssShowPanel"]:
        out["scalp"] = {"position": cfg["ssPanelPos"], "rows": scalp}
    return out


def alert_json(fire: dict) -> dict:
    """The alert string parsed back — proves it is valid JSON (the bot contract)."""
    return json.loads(fire["alert"])
