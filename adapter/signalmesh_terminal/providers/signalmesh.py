"""The production provider: GET-only reads of SignalMesh /api/v1.

THE ONLY HTTP VERB IN THIS FILE IS GET. tests/test_read_only.py asserts it
by inspection, so a write cannot be added by accident.
"""
from __future__ import annotations

import httpx

from .base import ProviderError
from .meter import METER


class SignalMeshProvider:
    name = "signalmesh"
    is_fixture = False

    def __init__(self, base_url: str, api_key: str, timeout_s: float = 20.0):
        self.base_url = base_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {api_key}", "User-Agent": "signalmesh-terminal/0.1 (read-only)"}
        self._client = httpx.Client(timeout=timeout_s)
        self.configured = bool(api_key)
        self.meter = METER                    # every GET below is counted (health: adapter.upstream_requests)

    def _get(self, path: str, params: dict | None = None):
        if not self.configured:
            raise ProviderError("SMT_SIGNALMESH_API_KEY is empty — the adapter has no read key", state="NOT_CONFIGURED")
        try:
            with self.meter.request(path):
                r = self._client.get(self.base_url + path, params=params, headers=self._headers)
        except httpx.HTTPError as exc:
            raise ProviderError(f"SignalMesh unreachable: {type(exc).__name__}: {exc}", state="DOWN") from exc
        if r.status_code in (401, 403):
            raise ProviderError(f"SignalMesh refused the API key ({r.status_code})", state="UNAUTHORIZED", status=r.status_code)
        if r.status_code >= 400:
            detail = ""
            try:
                detail = str(r.json().get("detail", ""))[:200]
            except Exception:  # noqa: BLE001
                detail = r.text[:200]
            raise ProviderError(f"SignalMesh answered {r.status_code} for {path}: {detail}", state="ERROR", status=r.status_code)
        try:
            return r.json()
        except ValueError as exc:
            raise ProviderError(f"SignalMesh answered non-JSON for {path}", state="ERROR") from exc

    # --- readiness (public, no key) -------------------------------------
    def readiness(self) -> dict:
        try:
            with self.meter.request("/readyz"):
                r = self._client.get(self.base_url + "/readyz")
            body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            return {"reachable": True, "http": r.status_code, **(body if isinstance(body, dict) else {})}
        except httpx.HTTPError as exc:
            return {"reachable": False, "ok": False, "error": f"{type(exc).__name__}: {exc}"}

    # --- market mirror ---------------------------------------------------
    def candles(self, symbol: str, tf: str, n: int) -> dict:
        return self._get("/api/v1/market/candles", {"symbol": symbol, "tf": tf, "n": n})

    def snapshot(self, symbol: str) -> dict:
        return self._get("/api/v1/market/snapshot", {"symbol": symbol})

    def market_stress(self, symbols: list[str]) -> dict:
        """The Global Stress Monitor (platform 5.268): one word per market module and, for `symbols`, the word each name reads.
        ONE request for all names — the platform asked for that, and for at most one request in 5 minutes (routes: the cache)."""
        return self._get("/api/v1/market/stress", {"symbols": ",".join(symbols)})

    def market_early_move(self) -> dict:
        """The Asset Radar (platform 5.289, early-move-v1): which instruments show early-move evidence. ONE request for all
        of them, at most one a minute (routes: the cache). The platform serves it from its own snapshot."""
        return self._get("/api/v1/market/early-move", {})

    def desk(self, symbol: str) -> dict:
        return self._get("/api/v1/market/desk", {"symbol": symbol})

    # --- records ---------------------------------------------------------
    def signals(self, limit: int = 200, system: str = "") -> list[dict]:
        return self._get("/api/v1/signals", {"limit": limit, **({"system": system} if system else {})})

    def trades(self, limit: int = 200, status: str = "") -> list[dict]:
        return self._get("/api/v1/trades", {"limit": limit, **({"status": status} if status else {})})

    def stats(self) -> dict:
        return self._get("/api/v1/stats")

    def portfolio(self) -> dict:
        return self._get("/api/v1/portfolio")

    # --- news / macro / sources -----------------------------------------
    def news_state(self, symbols: list[str]) -> dict:
        return self._get("/api/v1/news/state", {"symbols": ",".join(symbols)})

    def news_facts(self, symbol: str) -> dict:
        return self._get("/api/v1/news/facts", {"symbol": symbol})

    def news_calendar(self, hours_back: int, hours_ahead: int) -> dict:
        """The economic calendar as the platform stores it (news-calendar-v1, platform 5.236; a 404 = an older build).
        No impact filter is sent: the terminal shows every row and filters on screen."""
        return self._get("/api/v1/news/calendar", {"hours_back": hours_back, "hours_ahead": hours_ahead})

    def macro_scorecard(self) -> dict:
        return self._get("/api/v1/macro/scorecard")

    def macro_readings(self) -> dict:
        """What stands behind the macro symbols (macro-readings-v1, platform 5.271; a 404 = an older build). Display only."""
        return self._get("/api/v1/macro/readings")

    def macro_yield_history(self, symbol: str, days: int) -> dict:
        """The official DAILY yield series as the platform stores it (platform 5.282; a 404 = an older build). One row per
        published day, oldest first; weekends and holidays have no row. Display only."""
        return self._get("/api/v1/macro/yield-history", {"symbol": symbol, "days": days})

    def macro_engine(self) -> dict:
        return self._get("/api/v1/macro/engine")

    def sources_evidence(self) -> dict:
        return self._get("/api/v1/sources/evidence")

    def ea_performance(self) -> dict:
        return self._get("/api/v1/ea/performance")

    def sources_senders(self) -> dict:
        """GROUP S of the platform's /sources page — the signal-sender cards (platform 5.233; a 404 = an older build)."""
        return self._get("/api/v1/sources/senders")

    # --- outlook views (platform 5.210; a 404 = this platform build has no such route) ---
    def market_outlook(self, symbol: str) -> dict:
        return self._get("/api/v1/market/outlook", {"symbol": symbol})

    def ledger_system(self) -> dict:
        return self._get("/api/v1/ledger/system")

    def turning_points(self) -> dict:
        return self._get("/api/v1/turning-points")          # rows=0: the stored rows are hundreds per cell and are not shown

    # --- the platform's live chart feed (session cookie, read) -----------
    def live_candles(self, symbol: str, tf_minutes: str, n: int, session_cookie: str) -> dict:
        """SignalMesh's own /chart/candles.json — the bot box live feed with its forming bar,
        proxied by the platform for signed-in users. Read with the user's OWN session cookie
        (the one their browser sent to the terminal); redirects are not followed, so an expired
        session is an error here, never a login page parsed as data."""
        if not session_cookie:
            raise ProviderError("no SignalMesh session cookie on this request", state="NO_SESSION")
        try:
            with self.meter.request("/chart/candles.json"):
                r = self._client.get(self.base_url + "/chart/candles.json", params={"symbol": symbol, "tf": tf_minutes, "n": n},
                                     cookies={"bb_session": session_cookie}, headers={"Accept": "application/json"})
        except httpx.HTTPError as exc:
            raise ProviderError(f"SignalMesh unreachable: {type(exc).__name__}", state="DOWN") from exc
        if r.status_code in (301, 302, 303, 307, 308, 401, 403):
            raise ProviderError("SignalMesh session expired", state="NO_SESSION", status=r.status_code)
        if r.status_code >= 500 or "json" not in r.headers.get("content-type", ""):
            raise ProviderError(f"SignalMesh answered {r.status_code} for the live feed", state="ERROR", status=r.status_code)
        return r.json()

    # --- broker accounts (read) ------------------------------------------
    def accounts(self, path: str):
        """Per-account broker rows, if this SignalMesh version has the route (SMT_ACCOUNTS_PATH).
        A 404 raises ProviderError(status=404); the caller then shows the portfolio total."""
        return self._get(path)
