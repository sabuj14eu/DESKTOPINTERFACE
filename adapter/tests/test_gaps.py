"""gap-v1 — GAP UP / GAP DOWN on the Market Watch (Shyam, 2026-12-06). The day's open against the close before it, from CLOSED
bars only; the broker's day boundary is read from a daily bar and never assumed; a gap of a day that is over is not today's."""
from signalmesh_terminal import gaps

DAY, STEP = 86400, 900
D0 = 1_800_000_000 - 1_800_000_000 % DAY + 22 * 3600        # a broker day that begins 22:00 UTC (EET midnight, winter)


def day_bars(start, n, px, drift=0.0, rng=1.0):
    """n 15m bars from `start`, each open at the previous close; high / low `rng` around it."""
    out, p = [], px
    for i in range(n):
        o, c = p, p + drift
        out.append({"t": start + i * STEP, "o": o, "h": max(o, c) + rng / 2, "l": min(o, c) - rng / 2, "c": c})
        p = c
    return out


def daily(*starts):
    return [{"t": s, "o": 100, "h": 101, "l": 99, "c": 100} for s in starts]


def market(open_px, today_n=8, drift=0.0, prior_close=100.0):
    """Friday's last 40 bars closing at prior_close, a weekend with no bars, then the new day opening at open_px."""
    fri = day_bars(D0 + DAY - 40 * STEP, 40, prior_close)
    mon = day_bars(D0 + 3 * DAY, today_n, open_px, drift)
    return daily(D0 - DAY, D0), fri + mon, D0 + 3 * DAY + today_n * STEP + 30


def test_a_weekend_gap_up_is_named_sized_and_open():
    d, m, now = market(103.0)
    g = gaps.read("GOLD", d, m, now)
    assert g["state"] == "OK" and g["word"] == "GAP UP" and g["rule"] == "gap-v1" and g["current"] is True
    assert g["gap"] == 3.0 and round(g["gap_pct"], 4) == 3.0 and g["gap_atr"] == 3.0          # a normal 15m bar ranged 1.0
    assert g["open"] == 103.0 and g["prior_close"] == 100.0
    assert g["break_min"] == 2 * 1440 and g["first_bar_late"] is False and g["first_bar_late_min"] == 0
    assert g["filled"] is False and g["filled_at_utc"] is None and g["to_fill"] == 2.5       # the lowest low since is 102.5


def test_a_gap_down_and_the_bar_that_filled_it():
    d, m, now = market(97.0, today_n=8, drift=0.5)             # opens 3 below, climbs half a point a bar
    g = gaps.read("GOLD", d, m, now)
    assert g["word"] == "GAP DOWN" and g["gap"] == -3.0 and g["filled"] is True
    hit = next(b for b in m if b["t"] >= D0 + 3 * DAY and b["h"] >= 100.0)
    assert g["filled_at_utc"] == gaps._iso(hit["t"] + STEP) and g["to_fill"] is None


def test_an_open_at_the_prior_close_is_flat_not_a_gap_and_the_number_is_still_given():
    d, m, now = market(100.2)
    g = gaps.read("EURUSD", d, m, now)
    assert g["word"] == "FLAT" and g["gap_atr"] == 0.2 and round(g["gap"], 6) == 0.2 and g["filled"] is None
    edge = gaps.read("EURUSD", *market(100.25)[:2], market(100.25)[2])
    assert edge["word"] == "GAP UP"                                                          # the floor itself is a gap


def test_the_day_boundary_is_the_brokers_never_utc_midnight():
    # three hours into the session the UTC date has turned. Read with a UTC-midnight day, the "day open" would be the 00:00 bar
    # and the weekend gap would vanish; read with the broker's day (22:00 UTC here) it is the gap it is.
    d, m, now = market(103.0, today_n=12)
    broker = gaps.read("GOLD", d, m, now)
    assert broker["day_start_utc"].endswith("22:00:00+00:00") and broker["word"] == "GAP UP" and broker["gap"] == 3.0
    utc = gaps.read("GOLD", daily(D0 - DAY - 22 * 3600, D0 - 22 * 3600), m, now)
    assert utc["day_start_utc"].endswith("00:00:00+00:00") and utc["open_bar_utc"] != broker["open_bar_utc"] and utc["word"] == "FLAT"
    none = gaps.read("GOLD", [], m, now)
    assert none["state"] == "NOT_AVAILABLE" and "never assumed" in none["note"] and none["current"] is False


def test_a_gap_of_a_day_that_is_over_is_not_todays():
    d, m, now = market(103.0)
    later = gaps.read("GOLD", d, m, now + DAY)               # the market has been shut for a day since
    assert later["word"] == "GAP UP" and later["current"] is False


def test_only_closed_bars_are_read():
    d, m, now = market(103.0)
    forming = {"t": m[-1]["t"] + STEP, "o": 103, "h": 200, "l": 50, "c": 60}     # the bar still forming touches the prior close
    g = gaps.read("GOLD", d + [{"t": D0 + 3 * DAY, "o": 1, "h": 1, "l": 1, "c": 1}], m + [forming], now)
    assert g["filled"] is False and g["bars_today"] == 8 and g["day_start_utc"] == gaps._iso(D0 + 3 * DAY)


def test_a_late_first_bar_is_said_and_short_history_is_not_available():
    d, m, now = market(103.0)
    fri = [b for b in m if b["t"] < D0 + 3 * DAY]
    late_start = D0 + 3 * DAY + 3 * 3600                                                    # the day's first three hours are missing
    g = gaps.read("US100", d, fri + day_bars(late_start, 4, 103.0), late_start + 4 * STEP + 30)
    assert g["first_bar_late"] is True and g["first_bar_late_min"] == 180 and "may not be the true open" in g["note"]
    assert gaps.read("US100", d, m[-10:], now)["state"] == "NOT_AVAILABLE"
    assert gaps.read("US100", d, [b for b in m if b["t"] >= D0 + 3 * DAY] + day_bars(D0 + 3 * DAY + 8 * STEP, 12, 103.0), now + 12 * STEP)["state"] == "NOT_AVAILABLE"   # nothing before the day


def test_an_old_daily_bar_is_refused_not_used():
    d, m, now = market(103.0)
    g = gaps.read("GOLD", daily(D0 - 9 * DAY, D0 - 8 * DAY), m, now)
    assert g["state"] == "NOT_AVAILABLE" and "not assumed" in g["note"]
    assert gaps.read("GOLD", d, m, now)["boundary_from_utc"] == gaps._iso(D0)


def test_the_history_lists_every_gap_day_and_a_gap_can_be_filled_days_later():
    fri = day_bars(D0 + DAY - 40 * STEP, 40, 100.0)
    mon = day_bars(D0 + 3 * DAY, 96, 103.0)                       # gap up 3, never back to 100 on Monday
    tue = day_bars(D0 + 4 * DAY, 28, 98.0, drift=0.2)             # gap down 5 from Monday's close; its lows fill Monday's gap
    m, now = fri + mon + tue, D0 + 4 * DAY + 28 * STEP + 30
    h = gaps.history("GOLD", daily(D0 - DAY, D0), m, now)
    assert h["state"] == "OK" and h["rule"] == "gap-v1" and [r["word"] for r in h["rows"]] == ["GAP UP", "GAP DOWN"]
    up, down = h["rows"]
    assert up["filled"] is True and up["filled_t"] == D0 + 4 * DAY and up["current"] is False          # filled by Tuesday's first bar
    assert down["filled"] is True and down["open_t"] == D0 + 4 * DAY and down["current"] is True       # 98 + 0.2 a bar reaches 103 → filled
    assert down["prior_close_t"] == mon[-1]["t"] and h["days_read"] == 2 and h["flat_days"] == 0 and "2 with a gap" in h["note"]
    assert gaps.read("GOLD", daily(D0 - DAY, D0), m, now) == down                                      # the watch's row is the history's newest
    none = gaps.history("GOLD", [], m, now)
    assert none["state"] == "NOT_AVAILABLE" and none["rows"] == [] and "never assumed" in none["note"]
    flat = gaps.history("BTC", daily(D0 - DAY, D0), day_bars(D0 + DAY - 60 * STEP, 100, 50000.0, rng=40.0), D0 + DAY + 41 * STEP)
    assert flat["rows"] == [] and flat["flat_days"] == 1 and flat["days_read"] == 1


def test_the_history_route_answers_for_a_symbol_with_the_rule_and_decimals(client):
    d = client.get("/api/terminal/gaps/history?symbol=GOLD").json()
    assert d["rule"] == "gap-v1" and d["symbol"] == "GOLD" and d["state"] in ("OK", "NOT_AVAILABLE") and isinstance(d["rows"], list) and isinstance(d["decimals"], int)
    assert "not a signal" in d["kind"]


def test_a_continuous_market_reads_flat():
    bars = day_bars(D0 + DAY - 60 * STEP, 100, 50000.0, rng=40.0)            # crypto: no break at the day boundary
    g = gaps.read("BTC", daily(D0 - DAY, D0), bars, bars[-1]["t"] + STEP + 5)
    assert g["word"] == "FLAT" and g["break_min"] == 0 and g["gap"] == 0


def test_the_route_lists_every_instrument_with_a_state_and_the_rule(client):
    d = client.get("/api/terminal/gaps").json()
    assert d["rule"] == "gap-v1" and "not a signal" in d["kind"] and d["rows"]
    for r in d["rows"]:
        assert r["state"] in ("OK", "NOT_AVAILABLE") and r["rule"] == "gap-v1" and isinstance(r["current"], bool)
        if r["state"] == "OK":
            assert r["word"] in ("GAP UP", "GAP DOWN", "FLAT") and r["prior_close"] > 0 and r["open_bar_utc"] > r["prior_close_bar_utc"]
