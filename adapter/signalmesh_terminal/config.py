"""Configuration — SEPARATE from SignalMesh's BB_* namespace (prefix SMT_).

Nothing here is shared with the production platform's .env. The adapter
holds one READ-scoped SignalMesh API key and nothing else of the platform's.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SMT_", env_file=".env", extra="ignore")

    # signalmesh = read the live platform through /api/v1 (production use)
    # fixture    = recorded responses on disk; DEVELOPMENT ONLY, loudly labelled
    provider: str = "signalmesh"
    signalmesh_url: str = "http://127.0.0.1:8000"
    signalmesh_api_key: str = ""          # a READ-scoped key (Dashboard -> API)
    signalmesh_timeout_s: float = 20.0

    # OPTIONAL pins for the Market Watch (SignalMesh canonical names). Empty = every instrument
    # SignalMesh has candles for, discovered automatically (see discovery.py).
    symbols: str = ""
    default_symbol: str = "GOLD"

    # How long one upstream answer is reused before re-asking (seconds).
    cache_ttl_s: float = 15.0
    # Suggested UI poll interval (the UI reads it from /api/terminal/health).
    poll_s: int = 15

    # WHO MAY OPEN THE TERMINAL.
    #   signalmesh  the user's own SignalMesh login: the browser's bb_session cookie
    #               (sent automatically when the terminal is served under the SignalMesh
    #               site, e.g. /terminal/) is checked against SignalMesh for every request
    #               (cached 60 s). No second password, no token.
    #   token       a separate SMT_ACCESS_TOKEN typed on the lock screen (standalone use).
    #   open        no check (local development only).
    auth: str = "signalmesh"
    access_token: str = ""
    # Where to send a browser that is not logged in (SignalMesh's own login page; the
    # path is relative to the site; ?next= brings the user back to the terminal).
    login_path: str = "/login?next=/terminal/"
    auth_cache_s: float = 60.0

    # Per-account broker rows (read). SignalMesh's /api/v1/portfolio is ONE total over every
    # reporting account; this route, when the platform has it, gives one row per account so
    # balances and positions are never mixed. A 404 falls back to the portfolio total, labelled
    # as such. Empty = do not ask.
    accounts_path: str = "/api/v1/accounts"

    # Execution. Phase 6 only. Even when true, place() refuses in this phase.
    execution_enabled: bool = False
    execution_phase: str = "PHASE_1_TO_5_DISPLAY_ONLY"

    # Where the built web UI lives (served as static files when present).
    web_dist: str = "../web/dist"

    # Signal lifecycle TTL mirrored from SignalMesh (chart.SIGNAL_TTL_H /
    # planner.SIGNAL_FRESH_H = 12h). A display rule, not a decision rule.
    signal_ttl_h: float = 12.0

    # FORECAST JOURNAL — the terminal's OWN store: one SQLite file on the terminal container's own
    # Docker volume (compose mounts it at /data). A file path, never a URL; never SignalMesh's
    # database. Empty = no journal (the tab says NOT CONFIGURED and nothing is recorded).
    journal_path: str = ""
    # The server-side recorder (forecasts at each closed bar + scoring), one pass every N seconds.
    journal_recorder: bool = True
    journal_interval_s: float = 60.0

    # BROTHER SNIPER v18 — the Pine indicator recalculated here on closed bars (v18/engine.py).
    # Its closed-bar fires are written ONCE to the terminal's own append-only SQLite file and can
    # be collected with GET /api/terminal/v18/signals. No order and no webhook is sent; a Telegram notice only when SMT_TELEGRAM_* is set.
    v18_path: str = ""                    # empty = beside SMT_JOURNAL_PATH as v18_signals.sqlite; no journal path = not recorded
    # ON (Shyam, 2026-11-28: "automatic, every asset with live candles"): every instrument whose newest closed
    # bar is live; stale or closed markets are skipped (Freshness Law). It runs beside the journal recorder and a
    # failure in it never stops that one. SMT_V18_SYMBOLS pins a list; SMT_V18_RECORDER=false switches it off.
    v18_recorder: bool = True
    v18_interval_s: float = 60.0
    v18_tfs: str = "15m"                  # chart timeframes the recorder runs the engine on
    v18_symbols: str = ""                 # empty = every Market Watch instrument
    # The Pine reads the chart's TradingView ticker to pick the market and the whitelist. Here the
    # ticker is the SignalMesh name unless mapped, e.g. "US100=NAS100,OIL=USOIL". Unmapped names that
    # the Pine does not recognise show UNKNOWN and never fire — exactly as the Pine behaves.
    v18_tickers: str = ""
    v18_dxy_symbol: str = "DXY"           # SignalMesh names of the macro series the Pine reads from TVC:
    v18_yield_symbol: str = "US10Y"
    v18_oil_symbol: str = "OIL"
    # The key SignalMesh sends (as X-Terminal-Collect-Key) to copy the v18 fires. It opens GET /api/terminal/v18/signals
    # and nothing else. Generated on the box, written to both .env files, never printed. Empty = that door is closed.
    v18_collect_key: str = ""
    v18_inputs: str = ""                  # JSON object of Pine input overrides, e.g. {"pbEnable": false}
    # The CORRECTED engines that run and record beside the v18.12 port, each as its own population (docs/V18.md):
    # "v18.13" (five named corrections) is on; "v18.13+pb_fill" (the PULLBACK resting-limit design change) is added only
    # by naming it: "v18.13,v18.13+pb_fill". Empty = only the Pine port runs. They reuse the bars the port loaded.
    v18_variants: str = "v18.13"

    # TELEGRAM NOTICES (telegram.py, telegram-notice-v2) — one line to ONE chat when the terminal records a NEW, LIVE fire.
    # OFF until BOTH are set. Written to the box's .env only: never in the repository, never logged, never returned by a route.
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    # Which v18 population speaks (ONE: v18.13 fires on the same bars, so two would be two messages for one fire).
    telegram_v18_population: str = "v18.12"
    telegram_v18_kinds: str = "PULLBACK,SMART_SCALP"
    # Forecast Journal modules that send a line when they record a LIVE forecast. Empty = none.
    telegram_journal_modules: str = "zigzag-pullback,smc-ob"
    # "module:tf+tf,module:tf" — the only timeframes a module sends on; a module not named here sends on all of its own.
    # smc-ob is recorded and drawn on 15m and 1h and sends on 1h only (Shyam, 7 Dec 2026).
    telegram_journal_timeframes: str = "smc-ob:1h"
    # timeframes ADDED for named instruments on top of the list above: module:SYMBOL:tf+tf (Shyam, 8 Dec 2026: "more message even 15m
    # Smart Money, special gold, silver"). A part that does not parse adds nothing.
    telegram_journal_symbol_timeframes: str = "smc-ob:GOLD:15m,smc-ob:SILVER:15m"
    # us-index-open-v1 (US100 / US30 / US500, strategies.py) sends a line for each LIVE call. Shyam, 16 Dec 2026. false = recorded and drawn, not sent.
    telegram_index_open: bool = True
    # smc-ob-v2 (the Smart Money order block entered only after a rejection and a confirmation, strategies.py) sends a line for each LIVE entry,
    # on the same timeframes and instruments as smc-ob-v1 above. Shyam, 17 Dec 2026. false = recorded and drawn, not sent.
    telegram_smc_confirm: bool = True
    # sweep-ifvg-v1 (Strategy 7: a liquidity sweep, then a close through the leg's FVG; US100 / US30 / US500, 1m and 5m, strategies.py) sends a
    # line for each LIVE call. Shyam, 19 Dec 2026 ("Telegram message like us-index-open"). false = recorded and drawn, not sent.
    telegram_sweep_ifvg: bool = True
    # The timeframes Strategy 7 SENDS on ("5m", "1m+5m"; empty = every timeframe it runs on). It is drawn and recorded on 1m and 5m all the
    # same. 5m only since 22 Dec 2026: the recorder passes about once a minute, so a 1m call is seen 95 to 110 seconds after its bar closed
    # (measured that day on the box: two calls, none sent) — later than "one bar", the limit a message may be late by. That limit is NOT
    # moved; Shyam: "1m it will very hard so maybe 5 min better". A list in SMT_TELEGRAM_JOURNAL_TIMEFRAMES that names sweep-ifvg wins.
    telegram_sweep_ifvg_timeframes: str = "5m"
    # The Stress Monitor box (stress.py, platform 5.268). ON by Shyam's word of 9 Dec 2026 ("turn it on"). false = no box and SignalMesh is not asked.
    stress: bool = True
    # The Asset Radar row in the toolbar (radar.py, platform 5.289: early-move-v1). Shyam, 17 Dec 2026: "show on toolbar area".
    # false = no row and SignalMesh is not asked. One read a minute at most.
    radar: bool = True

    env: str = "development"
    cors_origins: str = ""

    @property
    def symbol_list(self) -> list[str]:
        return [s.strip().upper() for s in self.symbols.split(",") if s.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
