"""A tiny TTL cache so the terminal's polling never multiplies load on the
production platform. One upstream answer, many readers.

An entry that has expired is REMOVED (since 8 Dec 2026). Before that it only stopped
being served: several routes put the newest bar's time in the key, so every closed
bar made keys that were never asked for again and never left — the process grew by
about 0.35 GiB an hour on the box until the kernel killed it (7 and 8 Dec 2026).

Two more rules since 9 Dec 2026, both about SignalMesh being SLOW (asked by the platform window: "since when do you
ask candles about 5 a second, how many requests do you hold in flight at once"):
  * ONE READ IN FLIGHT PER KEY. When several callers want the same expired key at the same moment, one asks and the
    others wait for that answer (or that error). Before, each of them asked SignalMesh.
  * AN ENTRY LIVES FROM THE MOMENT ITS ANSWER ARRIVED. Before, its time ran from the moment the read STARTED: an
    answer that took longer than its own lifetime was stored already expired, so the next caller asked again at once
    — the slower SignalMesh answered, the more it was asked."""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

SWEEP_S = 5.0            # expired entries are removed on a write, at most this often
WAIT_S = 30.0           # a caller waits this long for another caller's read of the same key, then reads itself (no wait can hang the terminal)
MAX_ENTRIES = 4000       # a ceiling, not a working size: the box held about 700 live entries. Reaching it is a fault to read in /health


class _Flight:
    """One read in progress: the callers that arrive meanwhile wait for `done` and take its value or its error."""
    __slots__ = ("done", "value", "exc")

    def __init__(self):
        self.done = threading.Event()
        self.value: Any = None
        self.exc: BaseException | None = None


class TTLCache:
    def __init__(self, ttl_s: float, max_entries: int = MAX_ENTRIES, clock: Callable[[], float] = time.monotonic):
        self.ttl_s = ttl_s
        self.max_entries = max_entries
        self._clock = clock
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()
        self._next_sweep = 0.0
        self._flights: dict[str, _Flight] = {}
        self._mine = threading.local()    # the keys THIS thread is reading now: a thread never waits for itself
        self.wait_s = WAIT_S
        self.shared = 0               # callers that took another caller's read instead of asking again
        self.wait_timeouts = 0        # callers that waited wait_s for another caller's read and then read themselves (should stay 0)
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
        own = getattr(self._mine, "keys", None)
        if own is None:
            own = self._mine.keys = set()
        with self._lock:
            hit = self._store.get(key)
            if hit and hit[0] > self._clock():
                self.hits += 1
                return hit[1]
            other = self._flights.get(key) if key not in own else None
            flight = None
            if other is None and key not in own:
                flight = self._flights[key] = _Flight()
        if other is not None:
            if other.done.wait(self.wait_s):
                with self._lock:
                    self.shared += 1
                if other.exc is not None:
                    raise other.exc
                return other.value
            with self._lock:
                self.wait_timeouts += 1           # the other read is still running: ask ourselves, as before 9 Dec 2026
        own.add(key)
        try:
            value = fn()
        except BaseException as exc:
            if flight is not None:
                flight.exc = exc
                with self._lock:
                    if self._flights.get(key) is flight:
                        del self._flights[key]
                flight.done.set()
            raise
        finally:
            own.discard(key)
        if ttl_for is not None:
            ttl = ttl_for(value)
        with self._lock:
            arrived = self._clock()               # the lifetime runs from the answer, not from the question
            self._sweep(arrived)
            self._store[key] = (arrived + ttl, value)
            self.misses += 1
            over = len(self._store) - self.max_entries
            if over > 0:                                  # full of LIVE entries: the ones nearest their end go first
                for k in sorted(self._store, key=lambda k: self._store[k][0])[:over]:
                    del self._store[k]
                self.cap_removed += over
            if flight is not None and self._flights.get(key) is flight:
                del self._flights[key]
        if flight is not None:
            flight.value = value
            flight.done.set()
        return value

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def stats(self) -> dict:
        with self._lock:
            now = self._clock()
            return {"entries": len(self._store), "live": sum(1 for exp, _ in self._store.values() if exp > now),
                    "hits": self.hits, "misses": self.misses, "shared": self.shared, "in_flight": len(self._flights),
                    "wait_timeouts": self.wait_timeouts, "expired_removed": self.expired_removed,
                    "cap_removed": self.cap_removed, "max_entries": self.max_entries, "ttl_s": self.ttl_s}
