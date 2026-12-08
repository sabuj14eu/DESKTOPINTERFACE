"""A tiny TTL cache so the terminal's polling never multiplies load on the
production platform. One upstream answer, many readers.

An entry that has expired is REMOVED (since 8 Dec 2026). Before that it only stopped
being served: several routes put the newest bar's time in the key, so every closed
bar made keys that were never asked for again and never left — the process grew by
about 0.35 GiB an hour on the box until the kernel killed it (7 and 8 Dec 2026)."""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

SWEEP_S = 5.0            # expired entries are removed on a write, at most this often
MAX_ENTRIES = 4000       # a ceiling, not a working size: the box held about 700 live entries. Reaching it is a fault to read in /health


class TTLCache:
    def __init__(self, ttl_s: float, max_entries: int = MAX_ENTRIES, clock: Callable[[], float] = time.monotonic):
        self.ttl_s = ttl_s
        self.max_entries = max_entries
        self._clock = clock
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()
        self._next_sweep = 0.0
        self.hits = 0
        self.misses = 0
        self.expired_removed = 0      # entries removed because their time was over
        self.cap_removed = 0          # entries removed although still alive, because the store was full (should stay 0)

    def _sweep(self, now: float) -> None:
        """Remove what has expired. Called with the lock held."""
        if now < self._next_sweep:
            return
        dead = [k for k, (exp, _) in self._store.items() if exp <= now]
        for k in dead:
            del self._store[k]
        self.expired_removed += len(dead)
        self._next_sweep = now + SWEEP_S

    def get_or_compute(self, key: str, fn: Callable[[], Any], ttl_s: float | None = None,
                       ttl_for: Callable[[Any], float] | None = None) -> Any:
        """`ttl_for(value)` lets the answer itself decide how long it may be reused
        (an incomplete answer must not be kept as long as a complete one)."""
        ttl = self.ttl_s if ttl_s is None else ttl_s
        now = self._clock()
        with self._lock:
            hit = self._store.get(key)
            if hit and hit[0] > now:
                self.hits += 1
                return hit[1]
        value = fn()
        if ttl_for is not None:
            ttl = ttl_for(value)
        with self._lock:
            self._sweep(self._clock())
            self._store[key] = (now + ttl, value)
            self.misses += 1
            over = len(self._store) - self.max_entries
            if over > 0:                                  # full of LIVE entries: the ones nearest their end go first
                for k in sorted(self._store, key=lambda k: self._store[k][0])[:over]:
                    del self._store[k]
                self.cap_removed += over
        return value

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def stats(self) -> dict:
        with self._lock:
            now = self._clock()
            return {"entries": len(self._store), "live": sum(1 for exp, _ in self._store.values() if exp > now),
                    "hits": self.hits, "misses": self.misses, "expired_removed": self.expired_removed,
                    "cap_removed": self.cap_removed, "max_entries": self.max_entries, "ttl_s": self.ttl_s}
