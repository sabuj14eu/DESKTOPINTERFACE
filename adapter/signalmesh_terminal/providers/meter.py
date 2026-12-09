"""How much the terminal asks of SignalMesh — COUNTED, not estimated (9 Dec 2026).

Asked by the platform window on 8 Dec 2026: "since when do you ask candles about 5 a second; how many requests do
you hold in flight to us at once". The terminal had no number to answer with. Every upstream GET now passes through
here: how many in the last minute and the last five, by route; how many are in flight now and the most there ever
were; how long they took. Read it in /api/terminal/health (adapter.upstream_requests). It measures; it limits nothing."""
from __future__ import annotations

import threading
import time
from collections import Counter, deque
from contextlib import contextmanager
from typing import Callable

WINDOW_S = 300.0         # what is remembered request by request
SLOW_S = 5.0             # an answer slower than this is counted as slow


class UpstreamMeter:
    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._lock = threading.Lock()
        self._recent: deque[tuple[float, str]] = deque()      # (start, route) of the last WINDOW_S
        self.started = clock()
        self.total = 0
        self.failed = 0              # no answer at all (timeout, refused connection)
        self.slow = 0
        self.in_flight = 0
        self.peak_in_flight = 0
        self.slowest_s = 0.0
        self.by_route_total: Counter[str] = Counter()

    def _trim(self, now: float) -> None:
        while self._recent and self._recent[0][0] <= now - WINDOW_S:
            self._recent.popleft()

    @contextmanager
    def request(self, route: str):
        t0 = self._clock()
        with self._lock:
            self._trim(t0)
            self._recent.append((t0, route))
            self.total += 1
            self.by_route_total[route] += 1
            self.in_flight += 1
            self.peak_in_flight = max(self.peak_in_flight, self.in_flight)
        ok = False
        try:
            yield
            ok = True
        finally:
            took = self._clock() - t0
            with self._lock:
                self.in_flight -= 1
                if not ok:
                    self.failed += 1
                if took > SLOW_S:
                    self.slow += 1
                self.slowest_s = max(self.slowest_s, took)

    def stats(self) -> dict:
        with self._lock:
            now = self._clock()
            self._trim(now)
            up = now - self.started
            w5 = min(WINDOW_S, up) or 1.0
            w1 = min(60.0, up) or 1.0
            last60 = Counter(r for t, r in self._recent if t > now - 60.0)
            last300 = Counter(r for _, r in self._recent)
            return {"state": "MEASURED", "since_s": round(up),
                    "per_second_last_60s": round(sum(last60.values()) / w1, 2),
                    "per_second_last_5min": round(sum(last300.values()) / w5, 2),
                    "last_60s_by_route": dict(last60.most_common()), "last_5min_by_route": dict(last300.most_common()),
                    "in_flight_now": self.in_flight, "peak_in_flight": self.peak_in_flight,
                    "total": self.total, "no_answer": self.failed, "slower_than_5s": self.slow, "slowest_s": round(self.slowest_s, 2),
                    "note": "every GET the terminal sends to SignalMesh, counted where it is sent; an HTTP error answer is an answer, "
                            "'no_answer' is a timeout or a refused connection; nothing is limited here"}


METER = UpstreamMeter()      # the one meter of this process: the provider's reads and the login check (auth.py) both count here
