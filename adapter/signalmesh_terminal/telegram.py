"""TELEGRAM NOTICES (telegram-notice-v2) — one message to Shyam's own chat when the terminal records a NEW, LIVE fire.

Asked for by Shyam (2026-12-06): "we need telegram message from V18 indicator and zigzag buy sell telegram message",
so that he can leave TradingView. This is the ONLY thing the terminal sends anywhere, and it is a notice to a person:
  * no order, no webhook, nothing to SignalMesh, the brain, a bridge or an executor — a chat message and nothing else;
  * a terminal fire is a paper record; only a broker ticket says a trade exists. Until 8 Dec 2026 every message said so
    in its first line (WATCH ONLY - NOT TRADED) and its last (performance NOT PROVEN). Shyam had both removed from his
    own chat that day ("remove extra text"); the facts have not changed and stay on the terminal's own screens;
  * OFF until SMT_TELEGRAM_BOT_TOKEN and SMT_TELEGRAM_CHAT_ID are both set (the box's .env, never the repository).
    The token and the chat id are never logged, never returned by a route and never part of an error text.

WHAT IS SENT (and what is not):
  * V18 indicator: a PULLBACK or SMART_SCALP fire of ONE population (SMT_TELEGRAM_V18_POPULATION, default the Pine port
    v18.12 — v18.13 fires on the same bars, so naming both would be two messages for one fire);
  * Forecast Journal modules named in SMT_TELEGRAM_JOURNAL_MODULES (default zigzag-pullback: the ZigZag BUY / SELL LIMIT plan,
    and smc-ob: the Smart Money order-block plan). SMT_TELEGRAM_JOURNAL_TIMEFRAMES limits a module to some of its timeframes
    (default smc-ob:1h — Shyam, 7 Dec 2026: "display 15m and 1h, message 1H only"); a module not named there sends on all of its own;
  * only a row the recorder has just written for the FIRST time (the stores are write-once, so a restart cannot send a
    fire twice) and only when it was recorded LIVE. BACKFILL is history and is never sent;
  * FRESHNESS LAW — a stale signal is not a current opportunity: a fire whose bar closed more than one bar of its own
    timeframe ago, or more than 30 minutes ago (whichever is shorter), is NOT sent late. It is counted as TOO_OLD and
    stays in the record. Every message prints its bar's close time and how many minutes after it the line was sent.

THE MESSAGE (v2, Shyam 8 Dec 2026: asset name bold, the possible % move, "understand day top, bottom … when sleep asset",
"system should trade all time … when small TP or when big TP, not should sleep"):
  * the asset's name is bold (Telegram HTML; every other character is escaped);
  * SL, TP1 and TP2 carry their distance from the entry in percent;
  * a DAY line from the terminal's own daily forecast (daily-forecast-v1, the ADR study): the day's state in that study's
    own words (FRESH (quiet) · MOVING UP / DOWN · NEAR FULL · DONE - sleep), how much of a normal day's range is used, and
    the room left to the day's forecast top (a BUY) or bottom (a SELL) in percent;
  * an AIM line — WORDS ONLY, the plan's levels are never changed: TP2 (big) when the plan goes WITH a moving day, TP1
    (small) when the day is quiet, late, full, or the plan goes against the day's move. This mapping is the terminal's
    own and is not a tested rule. No message is ever held back because an asset is quiet;
  * when the daily forecast cannot be read the DAY line says NOT AVAILABLE and there is no AIM line — nothing is guessed.
SMT_TELEGRAM_JOURNAL_SYMBOL_TIMEFRAMES adds timeframes for named instruments on top of a module's own list
(default smc-ob:GOLD:15m,smc-ob:SILVER:15m — "more message even 15m Smart Money, special gold, silver").
US INDEX OPEN (Shyam, 16 Dec 2026): us-index-open-v1 sends on its own switch, SMT_TELEGRAM_INDEX_OPEN (default on). Its message has
two lines of its own: the New York range it broke with how many of the three indices agree, and the day's high-impact US
events from SignalMesh's calendar (NOT AVAILABLE when the calendar is not fresh — never "no news").

SWEEP + iFVG (Shyam, 19 Dec 2026): sweep-ifvg-v1 sends on its own switch, SMT_TELEGRAM_SWEEP_IFVG (default on), on 5m ONLY since 22 Dec 2026
(SMT_TELEGRAM_SWEEP_IFVG_TIMEFRAMES): a 1m call reaches the recorder 95 to 110 s after its bar closed, later than the one bar a message may be late by. Two lines of
its own: the level it swept with the gap it closed through, and the 1h trend with the other two indices — both RECORDED, never a
condition. It carries the same US news line as the US index study.

SMART MONEY v2 (Shyam, 17 Dec 2026): smc-ob-v2 sends on its own switch, SMT_TELEGRAM_SMC_CONFIRM (default on), on the timeframes and
instruments smc-ob-v1 sends on. Its first line ends "after rejection + confirmation": a touch of the block alone never sends.

ONE MESSAGE PER FIRE: the key is sender + population / module + signal id + symbol + timeframe, never the id alone
(one Pine id is the same on every symbol that fires on that bar).

DELIVERED means Telegram answered ok with a message_id. Anything else is FAILED with the reason, kept in `status()`.
"""
from __future__ import annotations

import html
import json
import logging
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from datetime import datetime, timezone

from .forecast import rot_state
from .journal import TF_SECONDS
from .normalize import decimals_for

log = logging.getLogger("signalmesh_terminal.telegram")

RULE = "telegram-notice-v2"
FORMAT = "HTML: the asset name bold, every other character escaped; no header line, no footer line"
V18_KINDS = ("PULLBACK", "SMART_SCALP")
MAX_QUEUE = 50            # more than this waiting = something is wrong; the rest are counted, never sent in a flood
PACE_S = 1.1              # Telegram allows about one message a second to one chat
TRIES = 3
RETRY_S = 5.0
TIMEOUT_S = 10.0
MAX_AGE_S = 1800.0        # no line later than this after the bar's close, whatever the timeframe
SMC_CONFIRM = "smc-ob-confirm"                # smc-ob-v2's journal module (strategies.STUDIES)
JOURNAL_NAMES = {"zigzag-pullback": "ZigZag", "smc-ob": "Smart Money", "smc-ob-confirm": "Smart Money v2", "us-index-open": "US Index Open", "sweep-ifvg": "Sweep + iFVG"}      # the sender's name on the line; any other module prints its own id


def max_age(tf: str) -> float:
    """How long after its bar's close a fire may still be sent: one bar of its timeframe, at most 30 minutes."""
    return min(float(TF_SECONDS[tf]), MAX_AGE_S)
API = "https://api.telegram.org"


def _hm(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%H:%M")


def _px(symbol: str, v) -> str:
    try:
        return f"{float(v):.{decimals_for(symbol, v)}f}"
    except (TypeError, ValueError):
        return "not stated"


def _age_line(bar_close: float, now: float) -> str:
    late = max(0, int(round((now - bar_close) / 60)))
    return f"bar closed {_hm(bar_close)} UTC · sent {late} min after"


def _e(v) -> str:
    return html.escape(str(v), quote=False)


def _pct(level, ref) -> str:
    """' (0.39%)' — how far a level is from the entry, in percent of the entry. Empty when either is not a number."""
    try:
        level, ref = float(level), float(ref)
        return f" ({abs(level - ref) / abs(ref) * 100:.2f}%)" if ref else ""
    except (TypeError, ValueError):
        return ""


def day_lines(symbol: str, side: str, ref, tp1, ctx: dict | None) -> list[str]:
    """The DAY and AIM lines. `ctx` is the daily forecast's own answer for the instrument (daily-forecast-v1) or None.
    The state word is that study's (forecast.rot_state). The AIM mapping is this module's own words — see the module text."""
    try:
        if not ctx or ctx.get("state") != "OK":
            raise ValueError
        used, move, top, bottom, ref = float(ctx["used_pct"]), float(ctx["move_pct"]), float(ctx["top"]), float(ctx["bottom"]), float(ref)
    except (TypeError, ValueError, KeyError):
        return ["Day: NOT AVAILABLE (no daily forecast for this instrument)"]
    state, _ = rot_state(used, move)
    buy = side == "BUY"
    edge, word = (top, "top") if buy else (bottom, "bottom")
    room = (top - ref) if buy else (ref - bottom)
    room_txt = (f"room {'up' if buy else 'down'} {room / abs(ref) * 100:.2f}% to the day {word} {_px(symbol, edge)}" if room > 0 and ref
                else f"entry is already beyond the day {word} {_px(symbol, edge)}")
    if state.startswith("DONE"):
        aim = "TP1 (small) - the day's range is full"
    elif state.startswith("NEAR"):
        aim = "TP1 (small) - late in the day's range"
    elif state.startswith("MOVING"):
        aim = "TP2 (big) - with the day's move" if buy == state.endswith("UP") else "TP1 (small) - against the day's move"
    else:
        aim = "TP1 (small) - quiet so far today"
    try:
        if room > 0 and abs(float(tp1) - ref) > room:
            aim += f" · TP1 is beyond the day {word}"
    except (TypeError, ValueError):
        pass
    return [f"Day: {state} · {used:.0f}% of a normal day's range used · {room_txt}", f"Aim: {aim}"]


def v18_text(symbol: str, tf: str, fire: dict, engine_version: str, population: str, now: float, ctx: dict | None = None) -> str:
    """The message for one v18 fire. Every level is the fire's own payload value, reformatted, never recalculated."""
    p = fire["payload"]
    side, kind = fire["direction"], str(fire["type"]).replace("_", " ")
    close = fire["bar_time"] + TF_SECONDS[tf]
    grade = f" · grade {p['grade']}" if p.get("grade") not in (None, "") else ""
    rr = f" · RR {p['rr']}" if p.get("rr") not in (None, "") else ""
    ref = p.get("entry")
    return "\n".join([
        f"<b>{_e(symbol)}</b> {_e(tf)} · V18 {_e(kind)} {_e(side)}{_e(grade)}{_e(rr)}",
        _e(f"Entry {_px(symbol, ref)} · SL {_px(symbol, p.get('sl'))}{_pct(p.get('sl'), ref)}"),
        _e(f"TP1 {_px(symbol, p.get('tp1'))}{_pct(p.get('tp1'), ref)} · TP2 {_px(symbol, p.get('tp2'))}{_pct(p.get('tp2'), ref)}"),
        *[_e(x) for x in day_lines(symbol, str(side).upper(), ref, p.get("tp1"), ctx)],
        _e(_age_line(close, now)),
        _e(f"id {p.get('signal_id') or 'not stated'} · {population}"),
    ])


def journal_text(f: dict, now: float, ctx: dict | None = None, extra: list[str] | None = None) -> str:
    """The message for one Forecast Journal forecast (the ZigZag pullback plan, the Smart Money plan and any module named beside them)."""
    sym, tf = f["symbol"], f["timeframe"]
    side = "BUY" if str(f.get("direction")).upper() == "LONG" else "SELL" if str(f.get("direction")).upper() == "SHORT" else str(f.get("direction"))
    lo, hi = f.get("entry_low"), f.get("entry_high")
    zone = f.get("entry_mode") == "zone" and lo is not None and hi is not None and lo != hi
    entry = f"Zone {_px(sym, lo)} – {_px(sym, hi)}" if zone else f"Entry {_px(sym, lo if lo is not None else f.get('made_price'))}"
    ref = (float(lo) + float(hi)) / 2 if zone else (lo if lo is not None else f.get("made_price"))     # percent is measured from the middle of a zone
    order = (" LIMIT" if f.get("entry_mode") == "zone" else "")
    name = JOURNAL_NAMES.get(str(f.get("module")), str(f.get("module")))
    after = (f.get("detail") or {}).get("after")
    at = " at the order block" if f.get("module") in ("smc-ob", SMC_CONFIRM) else ""
    close = f["made_bar"] + TF_SECONDS[tf]
    return "\n".join([
        f"<b>{_e(sym)}</b> {_e(tf)} · {_e(name)} · {_e(side)}{order}{at}" + (f" after {_e(after)}" if after else ""),
        _e(f"Price {_px(sym, f.get('made_price'))} · {entry}"),
        _e(f"SL {_px(sym, f.get('sl'))}{_pct(f.get('sl'), ref)} · TP1 {_px(sym, f.get('tp1'))}{_pct(f.get('tp1'), ref)} · TP2 {_px(sym, f.get('tp2'))}{_pct(f.get('tp2'), ref)}"),
        *[_e(x) for x in index_open_lines(f)],
        *[_e(x) for x in sweep_ifvg_lines(f)],
        *[_e(x) for x in (extra or [])],
        *[_e(x) for x in day_lines(sym, side, ref, f.get("tp1"), ctx)],
        _e(_age_line(close, now)),
    ])


def index_open_lines(f: dict) -> list[str]:
    """us-index-open-v1 only: the opening range it broke and how many of the three indices agree, from what the call recorded."""
    d = f.get("detail") or {}
    if f.get("module") != "us-index-open" or d.get("range_low") is None or d.get("range_high") is None:
        return []
    return [f"New York range {_px(f['symbol'], d['range_low'])} – {_px(f['symbol'], d['range_high'])} · {d.get('agree', '?')} of 3 indices agree · 1h trend {d.get('trend_1h', '?')}"]


def sweep_ifvg_lines(f: dict) -> list[str]:
    """sweep-ifvg-v1 only: the level it swept, the gap it closed through, and the two things it records without requiring them
    (the 1h trend and the other two indices) — all from what the call recorded."""
    d = f.get("detail") or {}
    if f.get("module") != "sweep-ifvg" or d.get("swept_level") is None or d.get("ifvg_low") is None or d.get("ifvg_high") is None:
        return []
    sym = f["symbol"]
    short = str(f.get("direction")).upper() == "SHORT"
    kind = {"swing": "swing", "equal": "equal", "PDH-PDL": "previous day", "ONH-ONL": "overnight"}.get(str(d.get("level_type")), str(d.get("level_type")))
    what = f"{kind} {'highs' if short else 'lows'}" if d.get("level_type") == "equal" else f"{kind} {'high' if short else 'low'}" + (" (ONH)" if short else " (ONL)") * (d.get("level_type") == "ONH-ONL")
    peers = ", ".join(f"{p} {v}" for p, v in sorted((d.get("peers") or {}).items())) or "not read"
    n = d.get("bars_sweep_to_inversion")
    return [f"Swept the {what} {_px(sym, d['swept_level'])} by {d.get('sweep_depth_atr', '?')} ATR · iFVG {_px(sym, d['ifvg_low'])} – {_px(sym, d['ifvg_high'])} · closed through it {n} bar{'' if n == 1 else 's'} after the sweep",
            f"1h trend {d.get('trend_1h', '?')} ({d.get('trend_vs_call', '?')}) · other indices: {peers} — recorded, not a condition; the indices are one risk"]


def post(token: str, chat_id: str, text: str) -> dict:
    """One sendMessage call; `text` is Telegram HTML (the builders escape everything but their own <b>). Returns Telegram's own JSON answer. Raises OSError / ValueError on anything else.
    urllib is used on purpose: it writes no request line to any log, so the token (which is part of the URL) cannot leak."""
    body = json.dumps({"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(f"{API}/bot{token}/sendMessage", data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:          # Telegram answers 4xx with a JSON body that says why
        try:
            return json.loads(exc.read().decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            return {"ok": False, "error_code": exc.code, "description": f"HTTP {exc.code}"}


class Notifier:
    def __init__(self, token: str = "", chat_id: str = "", *, v18_population: str = "v18.12", v18_kinds: tuple = V18_KINDS,
                 journal_modules: tuple = ("zigzag-pullback",), journal_timeframes: dict | None = None, journal_symbol_timeframes: dict | None = None,
                 day_context=None, transport=None, clock=time.time,
                 pace_s: float = PACE_S, retry_s: float = RETRY_S):
        self._token, self._chat = (token or "").strip(), (chat_id or "").strip()
        self.v18_population, self.v18_kinds, self.journal_modules = v18_population, tuple(v18_kinds), tuple(journal_modules)
        self.journal_timeframes = {m: tuple(t) for m, t in (journal_timeframes or {}).items()}      # module -> the only timeframes it sends on
        # (module, SYMBOL) -> timeframes ADDED for that instrument on top of the module's own list
        self.journal_symbol_timeframes = {(m, str(sym).upper()): tuple(t) for (m, sym), t in (journal_symbol_timeframes or {}).items()}
        self.day_context = day_context          # symbol -> the daily forecast's answer (or None); set by the app, absent in a bare Notifier
        self.news_context = None                # us-index-open only: () -> one line naming the day's high-impact US events; set by the app
        self._transport = transport or post
        self._clock, self._pace, self._retry = clock, pace_s, retry_s
        self._lock = threading.Lock()
        self._queue: deque = deque()
        self._seen: set[str] = set()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.counts = {"queued": 0, "delivered": 0, "failed": 0, "too_old": 0, "not_live": 0, "not_selected": 0, "duplicate": 0, "queue_full": 0}
        self.recent: deque = deque(maxlen=30)      # newest deliveries and failures, without the message text's secrets (there are none)

    # ------------------------------------------------------------------ state
    @property
    def configured(self) -> bool:
        return bool(self._token and self._chat)

    def _scrub(self, text: str) -> str:
        for secret in (self._token, self._chat):
            if secret:
                text = text.replace(secret, "***")
        return text

    def status(self) -> dict:
        with self._lock:
            return {"rule": RULE, "state": "ON" if self.configured else "NOT CONFIGURED",
                    "note": ("sends one Telegram line for every NEW LIVE fire of the kinds below; BACKFILL and fires older than one bar (at most 30 min) are never sent"
                             if self.configured else "SMT_TELEGRAM_BOT_TOKEN and SMT_TELEGRAM_CHAT_ID are not both set — nothing is sent"),
                    "token_set": bool(self._token), "chat_set": bool(self._chat),
                    "v18_population": self.v18_population, "v18_kinds": list(self.v18_kinds), "journal_modules": list(self.journal_modules),
                    "journal_timeframes": {m: list(t) for m, t in self.journal_timeframes.items()},
                    "journal_symbol_timeframes": {f"{m}:{sym}": list(t) for (m, sym), t in self.journal_symbol_timeframes.items()},
                    "format": FORMAT, "day_context": "daily-forecast-v1" if self.day_context else "NOT CONNECTED",
                    "waiting": len(self._queue), "counts": dict(self.counts), "recent": list(self.recent),
                    "worker": bool(self._thread and self._thread.is_alive())}

    # ------------------------------------------------------------------ the two doors (called by the recorders)
    def v18_fire(self, symbol: str, tf: str, fire: dict, mode: str, engine_version: str, population: str) -> str:
        if population != self.v18_population or fire.get("type") not in self.v18_kinds:
            return self._count("not_selected")
        sid = (fire.get("payload") or {}).get("signal_id") or f"{fire.get('type')}-{fire.get('bar_time')}"
        key = f"terminal-v18|{population}|{sid}|{symbol}|{tf}"
        close = fire["bar_time"] + TF_SECONDS[tf]
        return self._offer(key, mode, close, max_age(tf), lambda now: v18_text(symbol, tf, fire, engine_version, population, now, self._ctx(symbol)),
                           {"sender": "v18", "population": population, "signal_id": sid, "symbol": symbol, "tf": tf,
                            "kind": fire.get("type"), "side": fire.get("direction")})

    def journal_forecast(self, forecast: dict, fid: str, origin: str) -> str:
        if forecast.get("module") not in self.journal_modules:
            return self._count("not_selected")
        tf = forecast["timeframe"]
        only = self.journal_timeframes.get(forecast["module"])
        if only is not None and tf not in only and tf not in self.journal_symbol_timeframes.get((forecast["module"], str(forecast["symbol"]).upper()), ()):
            return self._count("not_selected")          # recorded and shown on this timeframe, not sent (it stays in the journal)
        close = forecast["made_bar"] + TF_SECONDS[tf]
        return self._offer(f"terminal-journal|{forecast['module']}|{fid}", origin, close, max_age(tf), lambda now: journal_text(forecast, now, self._ctx(forecast["symbol"]), self._news(forecast)),
                           {"sender": forecast["module"], "signal_id": fid, "symbol": forecast["symbol"], "tf": tf,
                            "kind": forecast.get("pattern"), "side": forecast.get("direction")})

    def _ctx(self, symbol: str) -> dict | None:
        """The daily forecast for the instrument, or None. A failure here must never cost the message: the line then says NOT AVAILABLE."""
        if self.day_context is None:
            return None
        try:
            return self.day_context(symbol)
        except Exception:  # noqa: BLE001
            return None

    def _news(self, forecast: dict) -> list[str]:
        """The NEWS line of a US Index Open message. A failure here must never cost the message: the line then says NOT AVAILABLE."""
        if forecast.get("module") not in ("us-index-open", "sweep-ifvg") or self.news_context is None:
            return []
        try:
            return [str(self.news_context())]
        except Exception:  # noqa: BLE001
            return ["US news today: NOT AVAILABLE (the calendar could not be read) — unknown is not 'no news'"]

    def _count(self, word: str) -> str:
        with self._lock:
            self.counts[word] += 1
        return word.upper()

    def _offer(self, key: str, mode: str, bar_close: float, span: float, text_at, who: dict) -> str:
        if not self.configured:
            return "NOT_CONFIGURED"
        if mode != "LIVE":
            return self._count("not_live")
        if self._clock() - bar_close > span:
            self._note(who, "TOO_OLD", "the bar closed too long ago (one bar, at most 30 min) — a stale signal is not sent late")
            return self._count("too_old")
        with self._lock:
            if key in self._seen:
                self.counts["duplicate"] += 1
                return "DUPLICATE"
            if len(self._queue) >= MAX_QUEUE:
                self.counts["queue_full"] += 1
                return "QUEUE_FULL"
            self._seen.add(key)
            self._queue.append({"key": key, "bar_close": bar_close, "span": span, "text_at": text_at, "who": who})
            self.counts["queued"] += 1
        self._wake.set()
        return "QUEUED"

    def _note(self, who: dict, state: str, detail: str, message_id=None) -> None:
        with self._lock:
            self.recent.appendleft({**who, "state": state, "detail": self._scrub(detail)[:200], "message_id": message_id,
                                    "at": datetime.now(timezone.utc).isoformat()})

    # ------------------------------------------------------------------ sending
    def _send(self, text: str) -> tuple[bool, str, int | None, float]:
        """(delivered, detail, message_id, retry_after_s). Never raises; never returns a secret."""
        try:
            ans = self._transport(self._token, self._chat, text)
        except Exception as exc:  # noqa: BLE001 — network errors are reported, never fatal
            return False, self._scrub(f"{type(exc).__name__}: {exc}"), None, 0.0
        if isinstance(ans, dict) and ans.get("ok") is True and isinstance(ans.get("result"), dict) and ans["result"].get("message_id") is not None:
            return True, "Telegram answered ok", int(ans["result"]["message_id"]), 0.0
        desc = str((ans or {}).get("description") or "no ok in Telegram's answer") if isinstance(ans, dict) else "Telegram's answer was not JSON"
        code = (ans or {}).get("error_code") if isinstance(ans, dict) else None
        wait = float(((ans or {}).get("parameters") or {}).get("retry_after") or 0) if isinstance(ans, dict) else 0.0
        return False, self._scrub(f"{code or ''} {desc}".strip()), None, wait

    def drain(self, sleep=None) -> int:
        """Send everything waiting. Called by the worker thread; tests call it directly with their own sleep."""
        sleep = sleep or (lambda s: self._stop.wait(s))
        done = 0
        while True:
            with self._lock:
                if not self._queue:
                    return done
                item = self._queue.popleft()
            ok, detail, mid = False, "", None
            for attempt in range(TRIES):
                now = self._clock()
                if now - item["bar_close"] > item["span"]:
                    detail = (detail + " · " if detail else "") + "not retried: the bar closed too long ago"
                    break
                ok, detail, mid, wait = self._send(item["text_at"](now))
                if ok:
                    break
                permanent = detail[:3] in ("400", "401", "403", "404")     # a wrong token or chat does not get better by repeating
                if permanent or attempt == TRIES - 1:
                    break
                sleep(min(max(wait, self._retry), 30.0))
            with self._lock:
                self.counts["delivered" if ok else "failed"] += 1
            self._note(item["who"], "DELIVERED" if ok else "FAILED", detail, mid)
            w = item["who"]
            if ok:
                log.info("telegram delivered: %s %s %s %s message_id=%s", w.get("sender"), w.get("symbol"), w.get("tf"), w.get("signal_id"), mid)
            else:
                log.warning("telegram FAILED: %s %s %s %s — %s", w.get("sender"), w.get("symbol"), w.get("tf"), w.get("signal_id"), detail)
            done += 1
            sleep(self._pace)

    def start(self) -> None:
        if not self.configured or (self._thread and self._thread.is_alive()):
            return

        def loop():
            while not self._stop.is_set():
                self._wake.wait(30.0)
                self._wake.clear()
                try:
                    self.drain()
                except Exception:  # noqa: BLE001 — the worker must survive anything
                    log.exception("telegram worker pass failed")
        self._thread = threading.Thread(target=loop, name="telegram-notices", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()

    def send_test(self) -> dict:
        """One TEST line, so the token and the chat can be proven before a real fire. Says plainly that it is no signal."""
        if not self.configured:
            return {"state": "NOT CONFIGURED", "delivered": False, "detail": "SMT_TELEGRAM_BOT_TOKEN and SMT_TELEGRAM_CHAT_ID are not both set"}
        text = "\n".join(["<b>TEST</b> - NOT A SIGNAL", "SignalMesh Terminal: the Telegram line works.",
                          f"sent {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC · {RULE}"])
        ok, detail, mid, _ = self._send(text)
        return {"state": "DELIVERED" if ok else "FAILED", "delivered": ok, "detail": detail, "message_id": mid}


def parse_timeframes(text: str) -> dict:
    """'smc-ob:1h,zigzag-pullback:1h+4h' -> {module: (timeframes)}. A part that is not module:known-timeframes is DROPPED, and a module
    whose every timeframe was unknown gets an empty list — it then sends nothing, never everything (a typo must not open a flood)."""
    out: dict = {}
    for part in str(text or "").split(","):
        mod, sep, tfs = part.strip().partition(":")
        if not mod.strip() or not sep:
            continue
        out[mod.strip()] = tuple(t.strip() for t in tfs.split("+") if t.strip() in TF_SECONDS)
    return out


def parse_symbol_timeframes(text: str) -> dict:
    """'smc-ob:GOLD:15m,smc-ob:SILVER:15m+1h' -> {(module, SYMBOL): (timeframes)}. A part that is not module:SYMBOL:known-timeframes
    is DROPPED: a typo adds nothing."""
    out: dict = {}
    for part in str(text or "").split(","):
        bits = [b.strip() for b in part.strip().split(":")]
        if len(bits) != 3 or not all(bits):
            continue
        tfs = tuple(t.strip() for t in bits[2].split("+") if t.strip() in TF_SECONDS)
        if tfs:
            out[(bits[0], bits[1].upper())] = tfs
    return out


def from_settings(s) -> Notifier:
    kinds = tuple(k.strip().upper() for k in str(s.telegram_v18_kinds).split(",") if k.strip().upper() in V18_KINDS)
    mods = tuple(m.strip() for m in str(s.telegram_journal_modules).split(",") if m.strip())
    if getattr(s, "telegram_index_open", False) and "us-index-open" not in mods:
        mods += ("us-index-open",)              # Shyam, 16 Dec 2026: the US index study sends its own message; its own switch, so a list written in .env need not change
    if getattr(s, "telegram_sweep_ifvg", False) and "sweep-ifvg" not in mods:
        mods += ("sweep-ifvg",)                 # Shyam, 19 Dec 2026: Strategy 7 sends like the US index study, on its own switch (SMT_TELEGRAM_SWEEP_IFVG)
    tfs = parse_timeframes(getattr(s, "telegram_journal_timeframes", ""))
    own = str(getattr(s, "telegram_sweep_ifvg_timeframes", "") or "").strip()
    if own and "sweep-ifvg" in mods and "sweep-ifvg" not in tfs:
        # 22 Dec 2026: Strategy 7 sends on 5m only — a 1m call reaches the recorder later than one 1m bar, and that limit is not moved.
        # The same parser as the list above: a typo sends nothing, never everything. A list that names the module itself wins.
        tfs.update(parse_timeframes(f"sweep-ifvg:{own}"))
    sym_tfs = parse_symbol_timeframes(getattr(s, "telegram_journal_symbol_timeframes", ""))
    if getattr(s, "telegram_smc_confirm", False) and SMC_CONFIRM not in mods:
        # Shyam, 17 Dec 2026: smc-ob-v2 sends too. Its own switch (a list written in .env need not change), and it FOLLOWS smc-ob-v1's
        # timeframes and instruments unless the settings name it themselves — so v2 can never send more widely than v1 by accident.
        mods += (SMC_CONFIRM,)
        if SMC_CONFIRM not in tfs and "smc-ob" in tfs:
            tfs[SMC_CONFIRM] = tfs["smc-ob"]
        if not any(m == SMC_CONFIRM for m, _ in sym_tfs):
            sym_tfs.update({(SMC_CONFIRM, sym): v for (m, sym), v in list(sym_tfs.items()) if m == "smc-ob"})
    return Notifier(s.telegram_bot_token, s.telegram_chat_id, v18_population=str(s.telegram_v18_population).strip() or "v18.12",
                    v18_kinds=kinds, journal_modules=mods, journal_timeframes=tfs, journal_symbol_timeframes=sym_tfs)


if __name__ == "__main__":      # python -m signalmesh_terminal.telegram  → one TEST line; prints Telegram's verdict, never a secret
    from .config import get_settings
    out = from_settings(get_settings()).send_test()
    print(f"telegram test: {out['state']} · {out['detail']}" + (f" · message_id {out['message_id']}" if out.get("message_id") else ""))
    raise SystemExit(0 if out["delivered"] else 1)
