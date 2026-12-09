"""The cache must not keep what it will never serve again (8 Dec 2026).

Found on the box, 7 and 8 Dec 2026: several routes put the newest bar's time in the cache key, an expired entry was
never removed, and the process grew about 0.35 GiB an hour until it was killed. These tests replay that shape."""
from signalmesh_terminal.cache import SWEEP_S, TTLCache


class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t


def test_a_key_that_is_never_asked_again_leaves_the_store():
    """One new key a minute, each good for ten minutes, for a week: the store holds the live ones, not all 10,080."""
    clk = Clock(); c = TTLCache(15.0, clock=clk)
    peak = 0
    for bar in range(7 * 24 * 60):
        c.get_or_compute(f"studies:GOLD:15m:{bar}:500", lambda: [0] * 10, 600)
        clk.t += 60
        peak = max(peak, c.stats()["entries"])
    s = c.stats()
    assert peak <= 11, peak                      # ten minutes of one-a-minute keys, plus the one just written
    assert s["expired_removed"] >= 7 * 24 * 60 - 11 and s["cap_removed"] == 0
    assert s["misses"] == 7 * 24 * 60 and s["hits"] == 0


def test_a_live_entry_is_still_served_and_an_expired_one_is_computed_again():
    clk = Clock(); c = TTLCache(15.0, clock=clk); calls = []
    f = lambda: calls.append(1) or len(calls)
    assert c.get_or_compute("k", f) == 1 and c.get_or_compute("k", f) == 1          # second read is the stored one
    clk.t += 14.9; assert c.get_or_compute("k", f) == 1
    clk.t += 0.2;  assert c.get_or_compute("k", f) == 2                             # past its time: computed again
    assert c.stats()["hits"] == 2 and c.stats()["misses"] == 2


def test_sweeping_removes_only_what_has_expired():
    clk = Clock(); c = TTLCache(15.0, clock=clk)
    c.get_or_compute("short", lambda: 1, 10); c.get_or_compute("long", lambda: 2, 600)
    clk.t += 10 + SWEEP_S
    c.get_or_compute("new", lambda: 3, 10)                                          # a write: the sweep runs
    assert set(c._store) == {"long", "new"}
    assert c.get_or_compute("long", lambda: 99, 600) == 2                           # untouched, still the stored value


def test_the_answer_decides_its_own_lifetime_and_leaves_at_its_end():
    clk = Clock(); c = TTLCache(15.0, clock=clk)
    c.get_or_compute("cal", lambda: {"complete": False}, ttl_for=lambda v: 600 if v["complete"] else 5)
    clk.t += 5 + SWEEP_S; c.get_or_compute("other", lambda: 1)
    assert "cal" not in c._store


def test_the_ceiling_drops_the_entries_nearest_their_end_and_counts_them():
    clk = Clock(); c = TTLCache(15.0, max_entries=3, clock=clk)
    for i, ttl in enumerate((50, 10, 40, 30)):
        c.get_or_compute(f"k{i}", lambda i=i: i, ttl)
    assert set(c._store) == {"k0", "k2", "k3"} and c.stats()["cap_removed"] == 1    # k1 had the least time left
    assert c.stats()["entries"] == 3 and c.stats()["live"] == 3


def test_stats_separate_held_from_live():
    clk = Clock(); c = TTLCache(15.0, clock=clk)
    c.get_or_compute("a", lambda: 1, 10); c.get_or_compute("b", lambda: 2, 100)
    clk.t += 20
    s = c.stats()
    assert s["entries"] == 2 and s["live"] == 1                                     # "a" is over but no write has swept it yet


# ---------------------------------------------------------------- 9 Dec 2026: a SLOW upstream must not be asked more often
def test_a_slow_answer_is_kept_for_its_whole_lifetime():
    """The read takes 20 s and the entry is good for 15 s. Timed from the question it was stored already expired and
    every caller asked again; timed from the answer the next caller within 15 s is served from the store."""
    clk = Clock(); c = TTLCache(15.0, clock=clk); calls = []

    def slow():
        calls.append(1); clk.t += 20.0; return len(calls)
    assert c.get_or_compute("candles:GOLD:15m:300", slow) == 1
    clk.t += 10.0
    assert c.get_or_compute("candles:GOLD:15m:300", slow) == 1 and len(calls) == 1      # still the stored answer
    clk.t += 6.0
    assert c.get_or_compute("candles:GOLD:15m:300", slow) == 2 and len(calls) == 2      # 16 s after it ARRIVED: asked again


def test_callers_that_arrive_together_share_one_read():
    import threading
    c = TTLCache(15.0); calls = []; go = threading.Event(); started = threading.Event(); got = []

    def slow():
        calls.append(1); started.set(); go.wait(5); return "bars"
    ts = [threading.Thread(target=lambda: got.append(c.get_or_compute("k", slow))) for _ in range(8)]
    ts[0].start(); assert started.wait(5)
    for t in ts[1:]: t.start()
    for _ in range(200):                                 # until the seven others are waiting on the first one's read
        if c.stats()["in_flight"] == 1 and sum(t.is_alive() for t in ts) == 8: break
    import time as _t; _t.sleep(0.2)
    go.set()
    for t in ts: t.join(5)
    assert got == ["bars"] * 8 and len(calls) == 1, (got, len(calls))
    s = c.stats()
    assert s["misses"] == 1 and s["shared"] == 7 and s["in_flight"] == 0 and s["wait_timeouts"] == 0


def test_an_error_is_shared_too_and_is_not_remembered():
    import threading
    c = TTLCache(15.0); calls = []; go = threading.Event(); started = threading.Event(); seen = []

    def down():
        calls.append(1); started.set(); go.wait(5); raise RuntimeError("SignalMesh unreachable")

    def one():
        try: c.get_or_compute("k", down)
        except RuntimeError as e: seen.append(str(e))
    ts = [threading.Thread(target=one) for _ in range(4)]
    ts[0].start(); assert started.wait(5)
    for t in ts[1:]: t.start()
    import time as _t; _t.sleep(0.2)
    go.set()
    for t in ts: t.join(5)
    assert seen == ["SignalMesh unreachable"] * 4 and len(calls) == 1
    assert c.stats()["entries"] == 0 and c.stats()["in_flight"] == 0          # nothing stored: the next caller asks again
    assert c.get_or_compute("k", lambda: "back") == "back"


def test_no_caller_waits_for_ever_and_a_thread_never_waits_for_itself():
    import threading
    c = TTLCache(15.0); c.wait_s = 0.2; go = threading.Event(); started = threading.Event(); got = []

    def stuck():
        started.set(); go.wait(5); return "late"
    t = threading.Thread(target=lambda: got.append(c.get_or_compute("k", stuck))); t.start(); assert started.wait(5)
    assert c.get_or_compute("k", lambda: "mine") == "mine"                    # waited 0.2 s, then read itself
    assert c.stats()["wait_timeouts"] == 1
    go.set(); t.join(5); assert got == ["late"]
    # the same key asked again from inside its own read is computed, not waited for
    assert c.get_or_compute("outer", lambda: c.get_or_compute("outer", lambda: "inner")) == "inner"
