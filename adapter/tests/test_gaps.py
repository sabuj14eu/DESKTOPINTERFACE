"""gap-v2 — GAP UP / GAP DOWN (Shyam, 2026-12-06). A gap needs a BREAK in trading; it is NOT CONFIRMED for the first hour,
because the bars are bid prices and a wide opening spread alone looks like a gap; a market that trades without a break has no
open to gap at. gap-v1 (the broker day's first bar) printed a gap down on every FX pair at one open on real bars — the tests
named "spread" below are that case."""
from signalmesh_terminal import gaps

DAY, STEP = 86400, 900
D0 = 1_800_000_000 - 1_800_000_000 % DAY + 22 * 3600        # a Friday close at 22:00 UTC in these series; no clock is read from it


def run(start, n, px, drift=0.0, rng=1.0):
    """n 15m bars from `start`, each open at the previous close; high / low `rng` around it."""
    out, p = [], px
    for i in range(n):
        o, c = p, p + drift
        out.append({"t": start + i * STEP, "o": o, "h": max(o, c) + rng / 2, "l": min(o, c) - rng / 2, "c": c})
        p = c
    return out


def market(open_px, n=8, drift=0.0, prior_close=100.0, rng=1.0):
    """40 bars closing at prior_close, a weekend with no bars, then a session opening at open_px."""
    fri = run(D0 - 40 * STEP, 40, prior_close)
    mon = run(D0 + 2 * DAY, n, open_px, drift, rng)
    return fri + mon, D0 + 2 * DAY + n * STEP + 30


def test_a_weekend_gap_up_is_named_sized_confirmed_and_open():
    m, now = market(103.0)
    g = gaps.read("GOLD", m, now)
    assert g["state"] == "OK" and g["word"] == "GAP UP" and g["rule"] == "gap-v2" and g["current"] is True
    assert g["gap"] == 3.0 and round(g["gap_pct"], 4) == 3.0 and g["gap_atr"] == 3.0          # a normal 15m bar ranged 1.0
    assert g["open"] == 103.0 and g["prior_close"] == 100.0 and g["break_min"] == 2 * 1440
    assert g["open_bar_utc"] == gaps._iso(D0 + 2 * DAY) and g["prior_close_at_utc"] == gaps._iso(D0)
    assert g["confirmed"] is True and g["bars_since_open"] == 8 and g["note"] == ""
    assert g["filled"] is False and g["filled_at_utc"] is None and g["filled_early"] is None and g["to_fill"] == 2.5   # the lowest low since is 102.5


def test_a_gap_is_not_confirmed_in_its_first_hour():
    for n in (1, 2, 3):
        m, now = market(97.0, n=n)
        g = gaps.read("EURUSD", m, now)
        assert g["word"] == "GAP DOWN" and g["confirmed"] is False and g["filled"] is False and g["bars_since_open"] == n
        assert f"NOT CONFIRMED — {n} of 4 bars" in g["note"] and "spread" in g["note"]
    m, now = market(97.0, n=4)
    assert gaps.read("EURUSD", m, now)["confirmed"] is True


def test_a_gap_that_fills_inside_the_first_hour_is_never_confirmed__the_opening_spread_case():
    # the bid opens 3 below the close on a wide spread and is back at it two bars later: what every FX pair did on 6 Dec 2026
    m, now = market(97.0, n=8, drift=1.5)
    g = gaps.read("EURUSD", m, now)
    assert g["word"] == "GAP DOWN" and g["filled"] is True and g["filled_early"] is True and g["confirmed"] is False
    assert "never confirmed" in g["note"] and "spread" in g["note"] and g["to_fill"] is None
    hit = next(b for b in m if b["t"] >= D0 + 2 * DAY and b["h"] >= 100.0)
    assert g["filled_at_utc"] == gaps._iso(hit["t"] + STEP) and g["filled_t"] == hit["t"]


def test_a_gap_down_filled_after_the_first_hour_was_confirmed():
    m, now = market(97.0, n=12, drift=0.5)             # opens 3 below, climbs half a point a bar: back at 100 on the sixth bar
    g = gaps.read("GOLD", m, now)
    assert g["word"] == "GAP DOWN" and g["gap"] == -3.0 and g["filled"] is True and g["filled_early"] is False and g["confirmed"] is True
    assert g["note"] == ""


def test_an_open_at_the_prior_close_is_flat_not_a_gap_and_the_number_is_still_given():
    m, now = market(100.2)
    g = gaps.read("EURUSD", m, now)
    assert g["word"] == "FLAT" and g["gap_atr"] == 0.2 and round(g["gap"], 6) == 0.2 and g["filled"] is None and g["confirmed"] is None
    assert gaps.read("EURUSD", *market(100.25))["word"] == "GAP UP"                           # the floor itself is a gap


def test_a_market_that_trades_without_a_break_has_no_gap__whatever_the_day_boundary():
    # crypto, and FX inside the week: bars every 15 minutes across the broker's midnight. v1 read the midnight bar as an open.
    bars = run(D0 - 60 * STEP, 200, 50000.0, rng=40.0)
    g = gaps.read("BTC", bars, bars[-1]["t"] + STEP + 5)
    assert g["state"] == "OK" and g["word"] == "NO BREAK" and g["current"] is False and "no break in trading" in g["note"] and "gap" not in g
    h = gaps.history("BTC", bars, bars[-1]["t"] + STEP + 5)
    assert h["state"] == "OK" and h["rows"] == [] and h["opens_read"] == 0 and "no break in trading" in h["note"]


def test_one_or_two_missing_bars_are_not_a_break_and_45_minutes_is():
    a = run(D0 - 40 * STEP, 40, 100.0)
    for missing, word in ((1, "NO BREAK"), (2, "NO BREAK"), (3, "GAP UP")):
        b = run(D0 + missing * STEP, 6, 103.0)
        g = gaps.read("GOLD", a + b, b[-1]["t"] + STEP + 5)
        assert g["word"] == word, (missing, g["word"])
    assert g["break_min"] == 45


def test_a_gap_of_an_open_more_than_a_day_old_is_not_current():
    m, now = market(103.0)
    later = gaps.read("GOLD", m, now + DAY)               # the market has been shut for a day since
    assert later["word"] == "GAP UP" and later["current"] is False


def test_only_closed_bars_are_read():
    m, now = market(103.0)
    forming = {"t": m[-1]["t"] + STEP, "o": 103, "h": 200, "l": 50, "c": 60}     # the bar still forming touches the prior close
    g = gaps.read("GOLD", m + [forming], now)
    assert g["filled"] is False and g["bars_since_open"] == 8


def test_too_few_bars_is_not_available_never_a_guess():
    m, now = market(103.0)
    assert gaps.read("US100", m[-10:], now)["state"] == "NOT_AVAILABLE"
    short = run(D0 - 5 * STEP, 5, 100.0) + run(D0 + 2 * DAY, 20, 103.0)          # an open with only 5 bars before it
    g = gaps.read("US100", short, short[-1]["t"] + STEP + 5)
    assert g["state"] == "NOT_AVAILABLE" and "cannot be sized" in g["note"]
    assert gaps.history("US100", short, short[-1]["t"] + STEP + 5)["rows"] == []
    assert gaps.read("US100", [], now)["state"] == "NOT_AVAILABLE"


def test_the_history_lists_every_gap_and_a_gap_can_be_filled_days_later():
    fri = run(D0 - 40 * STEP, 40, 100.0)
    mon = run(D0 + 2 * DAY, 80, 103.0)                            # gap up 3, never back to 100 in this session
    tue = run(mon[-1]["t"] + 5 * STEP, 28, 98.0, drift=0.2)       # an hour's break, then a gap down 5; its lows fill Monday's gap
    m, now = fri + mon + tue, tue[-1]["t"] + STEP + 30
    h = gaps.history("GOLD", m, now)
    assert h["state"] == "OK" and h["rule"] == "gap-v2" and [r["word"] for r in h["rows"]] == ["GAP UP", "GAP DOWN"]
    up, down = h["rows"]
    assert up["filled"] is True and up["filled_t"] == tue[0]["t"] and up["filled_early"] is False and up["confirmed"] is True and up["current"] is False
    assert down["open_t"] == tue[0]["t"] and down["prior_close_t"] == mon[-1]["t"] and down["break_min"] == 60 and down["current"] is True
    assert down["filled"] is True and down["filled_early"] is False          # 98 + 0.2 a bar reaches 103 on the 23rd bar
    assert h["opens_read"] == 2 and h["flat_opens"] == 0 and "2 with a gap" in h["note"]
    assert gaps.read("GOLD", m, now) == down                                 # the watch's row is the history's newest
    flat = gaps.history("GOLD", fri + run(D0 + 2 * DAY, 8, 100.1), D0 + 2 * DAY + 8 * STEP + 5)
    assert flat["rows"] == [] and flat["flat_opens"] == 1 and flat["opens_read"] == 1


def test_the_history_keeps_only_the_newest_opens():
    bars, t = [], D0
    for k in range(20):                                           # twenty sessions of 20 bars, an hour's break between them
        bars += run(t, 20, 100.0 + k * 3)
        t = bars[-1]["t"] + 5 * STEP
    h = gaps.history("US100", bars, bars[-1]["t"] + STEP + 5)
    assert h["opens_read"] == gaps.MAX_OPENS and len(h["rows"]) == gaps.MAX_OPENS and h["rows"][-1]["current"] is True
    assert all(not r["current"] for r in h["rows"][:-1])


def test_the_history_route_answers_for_a_symbol_with_the_rule_and_decimals(client):
    d = client.get("/api/terminal/gaps/history?symbol=GOLD").json()
    assert d["rule"] == "gap-v2" and d["symbol"] == "GOLD" and d["state"] in ("OK", "NOT_AVAILABLE") and isinstance(d["rows"], list) and isinstance(d["decimals"], int)
    assert "not a signal" in d["kind"] and isinstance(d["opens_read"], int)


def test_the_route_lists_every_instrument_with_a_state_and_the_rule(client):
    d = client.get("/api/terminal/gaps").json()
    assert d["rule"] == "gap-v2" and "not a signal" in d["kind"] and "bid prices" in d["method"] and d["rows"]
    for r in d["rows"]:
        assert r["state"] in ("OK", "NOT_AVAILABLE") and r["rule"] == "gap-v2" and isinstance(r["current"], bool)
        if r["state"] == "OK" and r["word"] != "NO BREAK":
            assert r["word"] in ("GAP UP", "GAP DOWN", "FLAT") and r["prior_close"] > 0 and r["open_bar_utc"] > r["prior_close_bar_utc"]
