"""The terminal counts what it asks of SignalMesh (9 Dec 2026) — the platform asked for a number and there was none."""
import httpx

from signalmesh_terminal.providers.meter import UpstreamMeter
from signalmesh_terminal.providers.signalmesh import SignalMeshProvider


class Clock:
    def __init__(self): self.t = 50.0
    def __call__(self): return self.t


def test_rates_routes_in_flight_and_slow_answers_are_counted():
    clk = Clock(); m = UpstreamMeter(clock=clk)
    for _ in range(120):                       # two a second for a minute
        with m.request("/api/v1/market/candles"):
            pass
        clk.t += 0.5
    with m.request("/api/v1/signals"):
        with m.request("/api/v1/market/candles"):          # two in flight at once
            clk.t += 6.0                                    # and slow
    s = m.stats()
    assert s["total"] == 122 and s["peak_in_flight"] == 2 and s["in_flight_now"] == 0
    assert s["slower_than_5s"] == 2 and s["slowest_s"] == 6.0 and s["no_answer"] == 0
    assert s["last_5min_by_route"] == {"/api/v1/market/candles": 121, "/api/v1/signals": 1}
    assert 1.5 < s["per_second_last_60s"] <= 2.0, s["per_second_last_60s"]
    clk.t += 400.0                             # five minutes later nothing recent is left, the totals stay
    s = m.stats()
    assert s["per_second_last_5min"] == 0 and s["last_5min_by_route"] == {} and s["total"] == 122


def test_a_request_with_no_answer_is_counted_and_still_leaves_flight():
    m = UpstreamMeter()
    try:
        with m.request("/api/v1/market/candles"):
            raise httpx.ConnectTimeout("no answer")
    except httpx.ConnectTimeout:
        pass
    s = m.stats()
    assert s["no_answer"] == 1 and s["in_flight_now"] == 0 and s["total"] == 1


def test_every_read_of_the_production_provider_passes_the_meter():
    seen = []

    def handler(request):
        seen.append(request.url.path)
        return httpx.Response(200, json={"candles": []})
    p = SignalMeshProvider("https://signalmesh.invalid", "k")
    p._client = httpx.Client(transport=httpx.MockTransport(handler))
    p.meter = UpstreamMeter()                  # a meter of its own: the process-wide one is shared with every other test
    p.candles("GOLD", "15m", 2); p.candles("SILVER", "1m", 2); p.readiness()
    s = p.meter.stats()
    assert s["total"] == 3 == len(seen)
    assert s["last_5min_by_route"] == {"/api/v1/market/candles": 2, "/readyz": 1}
