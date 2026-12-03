"""v18 — KNOWN-ANSWER tests. Every expectation below was worked out BY HAND from the text of the pinned Pine file
(tests/fixtures/pine/BrotherSniperULTIMATE_v18_FINAL_v6.pine — the "Pine NNN" numbers are its line numbers), never by
running the port and copying what it printed. The golden hashes of test_v1813.py pin the engine to its own earlier
output; these tests pin it to the Pine's rules. A failure here is a FINDING about the port (or about the reading of the
Pine written in the docstring) — the test is not to be bent to make it pass.

WHAT THEY DO NOT PROVE: that the port equals TradingView on real bars. No TradingView output is used anywhere in this
file; ta.pivothigh / ta.atr / ta.rsi / ta.ema are TradingView built-ins whose arithmetic is not in the Pine text, so the
series are built to make their values obvious (see below) and to avoid every case the Pine text leaves open (ties).

HOW THE SERIES ARE BUILT (so a person can check them with a pencil)
  * 15-minute bars. Every bar is exactly 1.0 high (high - low = 1.0) and the previous close always lies inside the
    bar's range, so the true range of every bar is 1.0 and ta.atr(14) (Pine 497) is 1.0 on every bar that has it.
  * A "plain" bar P(m) is open = close = m, high = m + 0.5, low = m - 0.5. It has no body, so it is never a rejection
    candle (Pine 1446 needs close > open), never an engulfing / pin / marubozu pattern (Pine 1198-1207), never an order
    block origin (Pine 1070-1071 need open[2] != close[2]) and, moving 0.5 or less per bar, never leaves a fair value gap
    (Pine 1020: low > high[2] would need more than 1.0 in two bars).
  * B(low, open, close) is a hand-made bar (high = low + 1.0), used only where a test needs a wick or a gap.
  * All prices sit on a 1/8 grid, so they are exact binary numbers; no expectation depends on a tie or on rounding.
  * The instrument is XAGUSD: autoMarket "Silver" (Pine 450), pipZone 0.10 (Pine 468-469), whitelisted (Pine 463).
  * H1 and H4 are straight rising lines. For a line rising s per bar, an average over n bars seeded by the simple
    average (ta.ema) sits (n-1)/2 bars behind: ema20 = close - 9.5 s, ema50 = close - 24.5 s. So ema20 > ema50 and
    close > ema20: h1Bull and h4Bull are true on every bar (Pine 780, 784). No daily, DXY, yield or oil series is
    given: those requests return na, so pdHigh/pdLow and the pivot levels are na (Pine 613-614, 862-871), dailyBull is
    false (Pine 788) and the macro adjustment is 0 (Pine 2258-2277).
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

from signalmesh_terminal.v18 import engine

PINE = (Path(__file__).parent / "fixtures" / "pine" / "BrotherSniperULTIMATE_v18_FINAL_v6.pine").read_text().splitlines()
SPAN = 900


def utc(y, mo, d, h=0, mi=0) -> int:
    return int(datetime(y, mo, d, h, mi, tzinfo=timezone.utc).timestamp())


def P(m: float) -> tuple:
    """a plain bar: open = close = m, range m-0.5 .. m+0.5"""
    return (m - 0.5, m, m)


def B(low: float, o: float, c: float) -> tuple:
    return (low, o, c)


def bars_of(rows: list[tuple], t0: int) -> list[dict]:
    out = []
    for k, (low, o, c) in enumerate(rows):
        assert low <= min(o, c) and max(o, c) <= low + 1.0
        if k:   # the previous close is inside this bar: true range = high - low = 1.0 (so ATR is 1.0 by construction)
            assert low <= rows[k - 1][2] <= low + 1.0, f"bar {k}: the series is mis-built"
        out.append({"t": t0 + k * SPAN, "o": o, "h": low + 1.0, "l": low, "c": c, "v": 100.0})
    return out


def ramp(t0: int, span: int, n_before: int = 70, n_after: int = 30) -> list[dict]:
    """a straight rising line of `span`-second bars around t0 (aligned to the span): bull on every chart bar"""
    start = (t0 // span - n_before) * span
    return [{"t": start + k * span, "o": 50.0 + k, "h": 51.0 + k, "l": 49.5 + k, "c": 50.5 + k, "v": 1.0} for k in range(n_before + n_after)]


def ctx_for(t0: int) -> dict:
    return {"h1": ramp(t0, 3600), "h4": ramp(t0, 14400)}


def run(rows, t0, cfg=None, ctx=None, ticker="XAGUSD", **kw):
    return engine.run("SILVER", "15m", bars_of(rows, t0), ctx_for(t0) if ctx is None else ctx, cfg, ticker=ticker, mintick=0.001, **kw)


def labels(r, text):
    return [(lb["t"], lb["p"]) for lb in r["drawing"]["labels"] if lb["text"] == text]


def trend_at(rows, t0, k) -> str:
    """the trend as of bar k: the Pine's own trend label on the last bar (Pine 997-1005, input showTrendBox)"""
    r = run(rows[:k + 1], t0, {"showTrendBox": True})
    got = [lb["text"].split("\n")[0] for lb in r["drawing"]["labels"] if lb["text"].split("\n")[0] in ("▲ UPTREND", "▼ DOWNTREND", "── NO TREND")]
    assert len(got) == 1
    return {"▲ UPTREND": "UP", "▼ DOWNTREND": "DOWN", "── NO TREND": "NONE"}[got[0]]


def choch_row(rows, t0, k) -> str:
    """the dashboard's CHoCH cell as of bar k (Pine 2468: f_row(dash, 21, "CHoCH", chochTxt, ...))"""
    r = run(rows[:k + 1], t0)
    return next(row[1][0] for row in r["panels"]["main"]["rows"] if row[0][0] == "CHoCH")


# ------------------------------------------------------------------ the structure story (46 plain bars)
# index:  0     1     2     3     4     5     6   | 7     8     9     10    11  | 12 ... 20 (up 0.5 a bar)        |
STORY = ([P(100.0 + 0.5 * k) for k in range(7)]                   # 0-6   up to 103.0          bar 6  high 103.5 = PH1
         + [P(102.5 - 0.5 * k) for k in range(5)]                 # 7-11  down to 100.5        bar 11 low  100.0 = PL1
         + [P(101.0 + 0.5 * k) for k in range(9)]                 # 12-20 up to 105.0          bar 20 high 105.5 = PH2
         + [P(104.5 - 0.5 * k) for k in range(9)]                 # 21-29 down to 100.5
         + [P(100.25), P(99.75), P(99.5)]                         # 30-32                      bar 32 low   99.0 = PL2
         + [P(100.0 + 0.5 * k) for k in range(7)]                 # 33-39 up to 103.0
         + [P(103.25), P(103.75)]                                 # 40-41
         + [P(104.25), P(104.75), P(105.25), P(105.75)])          # 42-45
T_STORY = utc(2026, 1, 13, 14, 45)        # a Tuesday in winter; bar 25 opens 21:00 UTC = 16:00 New York = 06:00 Tokyo


def T(k: int, t0: int = T_STORY) -> int:
    return t0 + k * SPAN


def test_a_pivot_exists_only_after_five_closed_bars_on_its_right():
    """Pine 216: length = 5.  Pine 800-801: highSwing = ta.pivothigh(high, length, length), lowSwing = ta.pivotlow(...).
    Pine 927-929: when highSwing is not na a label "R <price>" is put at bar_index[length] — the pivot's own bar; Pine
    933-935 the same with "S <price>" for a low.
    Bar 6 (high 103.5) is above bars 1-5 and above bars 7-11, so it is a pivot high — but the pivot function can only say
    so on bar 11, when five bars to its right have closed. Bar 11 (low 100.0) is below bars 6-10 and 12-16: known on bar 16.
    So: bars 0-10 -> no R label; bars 0-11 -> "R 103.5" at bar 6; bars 0-15 -> no S label; bars 0-16 -> "S 100" at bar 11."""
    assert labels(run(STORY[:11], T_STORY), "R 103.5") == []
    assert labels(run(STORY[:12], T_STORY), "R 103.5") == [(T(6), 103.5)]
    assert labels(run(STORY[:16], T_STORY), "S 100") == []
    assert labels(run(STORY[:17], T_STORY), "S 100") == [(T(11), 100.0)]
    whole = run(STORY, T_STORY)
    assert labels(whole, "R 105.5") == [(T(20), 105.5)] and labels(whole, "S 99") == [(T(32), 99.0)]
    # the whole story has exactly these four pivots (R and S labels are the Pine's record of every confirmed pivot)
    assert sorted(lb["text"] for lb in whole["drawing"]["labels"] if re.fullmatch(r"[RS] [\d.]+", lb["text"])) == ["R 103.5", "R 105.5", "S 100", "S 99"]


def test_trend_needs_two_pivots_of_one_kind_and_the_last_pivot_alone_sets_it():
    """Pine 808-813: a new pivot high moves lastHigh to prevHigh; the same for lows.
    Pine 815-819:  var string trend = "NONE"
                   if not na(highSwing) and not na(prevHigh)  trend := highSwing > prevHigh ? "UP" : "DOWN"
                   if not na(lowSwing)  and not na(prevLow)   trend := lowSwing  > prevLow  ? "UP" : "DOWN"
    The trend is rewritten by EVERY confirmed pivot that has a predecessor of its own kind, and by nothing else.
      bar 11  PH1 103.5 confirmed, no previous high       -> trend stays NONE
      bar 16  PL1 100.0 confirmed, no previous low        -> trend stays NONE (a high and a low are not compared)
      bar 25  PH2 105.5 confirmed, 105.5 > 103.5          -> UP
      bar 37  PL2  99.0 confirmed,  99.0 < 100.0          -> DOWN — ONE pivot flips it, although the two highs are still
              higher-high (finding 2a: "trend is set by the LAST pivot alone").
      bar 45  the close goes above the last high (a CHoCH up, see below): trend does NOT change — only a pivot can."""
    want = {10: "NONE", 11: "NONE", 16: "NONE", 24: "NONE", 25: "UP", 31: "UP", 36: "UP", 37: "DOWN", 41: "DOWN", 45: "DOWN"}
    assert {k: trend_at(STORY, T_STORY, k) for k in want} == want


def test_choch_is_a_close_through_the_last_pivot_against_the_trend():
    """Pine 900-901: chochUp   = not na(lastHigh) and ta.crossover(close, lastHigh)  and isDownTrend
                     chochDown = not na(lastLow)  and ta.crossunder(close, lastLow)  and isUpTrend
    (ta.crossunder(a, b): a < b on this bar and a[1] >= b[1] on the previous one.)
    Pine 906-915: lastChoch is set, and with showCHoCH a label goes on the PREVIOUS bar: "CHoCH ↓" at high[1],
    "CHoCH ↑" at low[1].
    Trend is UP from bar 25 to bar 36 and lastLow is 100.0 (PL1) all that time. Closes: bar 29 100.5, bar 30 100.25,
    bar 31 99.75, bar 32 99.5. Bar 31 is the only bar whose close is below 100.0 while the close before it was not:
    chochDown on bar 31, label on bar 30 at its high 100.75.
    Trend is DOWN from bar 37 and lastHigh is 105.5 (PH2). Closes: bar 44 105.25, bar 45 105.75: chochUp on bar 45,
    label on bar 44 at its low 104.75. Nothing else crosses a last pivot against the trend."""
    r = run(STORY, T_STORY)
    assert labels(r, "CHoCH ↓") == [(T(30), 100.75)]
    assert labels(r, "CHoCH ↑") == [(T(44), 104.75)]
    assert labels(run(STORY[:31], T_STORY), "CHoCH ↓") == [] and labels(run(STORY[:32], T_STORY), "CHoCH ↓") == [(T(30), 100.75)]
    assert labels(run(STORY[:45], T_STORY), "CHoCH ↑") == []


def test_bos_is_a_close_through_the_pivot_before_the_last_one_with_no_trend_condition():
    """Pine 1007-1008: bosUp   = showBOS and showAllLabels and not na(prevHigh) and close > prevHigh and close[1] <= prevHigh
                       bosDown = showBOS and showAllLabels and not na(prevLow)  and close < prevLow  and close[1] >= prevLow
    Pine 1010-1015: a label "BOS ↑" at the bar's high (or "BOS ↓" at its low) and a dashed line at the level.
    Two things in that text (finding 2b):
      * the level is prevHigh / prevLow — the pivot BEFORE the last one — not lastHigh / lastLow;
      * there is no trend term in it at all.
    prevHigh is na until bar 25, then 103.5 (PH1). Closes from bar 25: 102.5, 102.0 ... never above 103.5 until bar 40
    closes 103.25 and bar 41 closes 103.75: bosUp on bar 41, label at its high 104.25. The trend on bar 41 is DOWN
    (since bar 37) — a "break of structure up" in a downtrend. prevLow is na until bar 37, then 100.0; no close after
    bar 37 is below 100.0, so there is no BOS ↓ at all."""
    r = run(STORY, T_STORY)
    assert labels(r, "BOS ↑") == [(T(41), 104.25)] and labels(r, "BOS ↓") == []
    assert trend_at(STORY, T_STORY, 41) == "DOWN"
    line = [ln for ln in r["drawing"]["lines"] if ln["p1"] == 103.5 and ln["p2"] == 103.5 and ln["style"] == "dashed" and ln["extend"] == "none"]
    assert [(ln["t1"], ln["t2"]) for ln in line] == [(T(38), T(46))]          # Pine 1012: bar_index-3 .. bar_index+5


def test_bos_gates_nothing_in_the_pine_and_nothing_in_the_port():
    """Finding 2b, second half. In the Pine the names bosUp / bosDown occur on lines 1007-1015 only: they are computed,
    drawn and never read again — no score term, no veto, no fire condition. So switching the BOS labels off (input
    showBOS, Pine 394) must change nothing but those drawings. The port must agree: same fires, same payloads."""
    used = [n + 1 for n, ln in enumerate(PINE) if re.search(r"\bbos(Up|Down)\b", ln)]
    assert used and min(used) >= 1007 and max(used) <= 1015, used
    for rows, t0, cfg in ((STORY, T_STORY, {}), (SCALP, T_SCALP, SCALP_CFG), (SAME_BAR, T_STORY, {})):
        on, off = run(rows, t0, cfg), run(rows, t0, {**cfg, "showBOS": False})
        assert on["fires"], "no fire: the comparison would prove nothing"
        assert [f["alert"] for f in on["fires"]] == [f["alert"] for f in off["fires"]]
        assert on["panels"] == off["panels"]
    assert labels(run(STORY, T_STORY, {"showBOS": False}), "BOS ↑") == []


# ------------------------------------------------------------------ PULLBACK
def test_pullback_arms_on_the_first_uptrend_bar_and_fires_four_bars_later_when_price_comes_back():
    """Pine 1488: pbSwLo = ta.lowest(low, 24).   Pine 1490/1492/1494: the buy level is the highest of the structure
    levels below the close; with no daily bars and no opening range (PDL, S1, ORG are na) it is pbSwLo.
    Pine 1533-1540 (ARM): if na(pbBuyE) and h1Bull and isUpTrend and not na(pbLvlB)
                             and (close - (pbLvlB + pbFront*atr)) >= pbRoomAtr*atr
        pbBuyE = level + 0.15 atr, pbBuySL = level - 1.5 atr, pbBuyT1 = pbBuyE + pbTpM*atr, pbBuyT2 = pbBuyE + pbTpM*1.8*atr
        (Pine 1479-1481 defaults 0.15 / 1.5 / 0.4;  Pine 1496: pbTpM = inAsia ? 1.0 : 1.8), pbBuySrc "SWING24".
    Pine 1585 (FIRE): ... not na(pbBuyE) and low <= pbBuyE and close >= pbBuyE ...;  Pine 1588-1595: the alert, then
        pbBuyE := na.  Pine 1591: grade "A" when pbHtfAln (Pine 1579: isUpTrend and h1Bull and h4Bull), trend "UP".
    THE STORY: the trend is NONE until bar 25, so nothing can arm before it. On bar 25 (close 102.5) the trend turns UP;
    the lowest low of the last 24 bars (bars 2-25) is bar 11's 100.0; room = 102.5 - 100.15 = 2.35 >= 0.4: ARMED on bar
    25 with entry 100.15, stop 98.5. Bar 25 opens 21:00 UTC = 06:00 Tokyo: not Asia, so pbTpM = 1.8: TP1 101.95,
    TP2 = 100.15 + 3.24 = 103.39. R:R = 1.8 / 1.65 = 1.09, rr2 = 3.24 / 1.65 = 1.96.
    Lows after bar 25: bar 26 101.5, bar 27 101.0, bar 28 100.5 (all above 100.15), bar 29 100.0 with close 100.5:
    low <= entry and close >= entry -> FIRES on bar 29 (opens 2026-01-13 22:00 UTC), four bars after it armed.
    Pine 1576 puts structState in the tail: the only high comparison so far is HH and no low comparison exists, so it
    is neither HH+HL nor LH+LL: "TRANSITION" (Pine 834-844) — while `trend` says "UP".
    The fire is the only one in the 46 bars: every other bar is plain (no SMART SCALP trigger, see the SMART SCALP
    tests), the level re-armed on bar 33 (entry 99.15) is never traded and dies with the trend flip on bar 37, and no
    sell can arm because H1 is never bear (Pine 1552)."""
    r = run(STORY, T_STORY)
    assert [(f["type"], f["direction"], f["bar"]) for f in r["fires"]] == [("PULLBACK", "BUY", 29)]
    p = engine.alert_json(r["fires"][0])
    want = {"system": "BSv18", "type": "PULLBACK", "signal": "BUY", "direction": "BUY", "signal_id": "PB-BUY-20260113220000",
            "symbol": "XAGUSD", "tf": "15", "entry": 100.15, "sl": 98.5, "tp": 101.95, "tp1": 101.95, "tp2": 103.39, "rr": 1.09,
            "grade": "A", "trend": "UP", "htf_align": True, "rr2": 1.96, "level_src": "SWING24", "pine_ver": "18.12",
            "payload_schema": 2, "trades_today": 0, "struct": "TRANSITION"}
    assert {k: p[k] for k in want} == want
    assert r["fires"][0]["bar_time"] == T(29)
    # armed on bar 25, fired on bar 29: NOT a same-bar fire
    assert r["fires"][0]["payload"]["armed_and_fired_same_bar"] is False


# The same-bar case. Bars 0-20 are plain; bars 21-24 fall 1.0 a bar (open at the high, close at the low); bar 25 makes
# the lowest low of the last 24 bars and closes 0.75 above it.
SAME_BAR = ([P(100.0 + 0.5 * k) for k in range(8)]                # 0-7   up to 103.5          bar 7  high 104.0 = PH1
            + [P(103.0 - 0.5 * k) for k in range(5)]              # 8-12  down to 101.0        bar 12 low  100.5 = PL1
            + [P(101.5 + 0.5 * k) for k in range(8)]              # 13-20 up to 105.0          bar 20 high 105.5 = PH2
            + [B(104.0, 105.0, 104.0), B(103.0, 104.0, 103.0), B(102.0, 103.0, 102.0), B(101.0, 102.0, 101.0)]   # 21-24
            + [B(100.25, 101.0, 101.0)])                          # 25    low 100.25, close 101.0


def test_pullback_can_arm_and_fire_on_the_same_bar():
    """Finding 2c: "PULLBACK can arm and fire on the SAME bar (the 24-bar low includes the current bar)".
    Pine 1488: pbSwLo = ta.lowest(low, 24) — ta.lowest includes the current bar. When the current bar itself makes the
    24-bar low, the level is this bar's own low, and then by the Pine's own lines, in the order they run on one bar:
      Pine 1533 (arm) needs close - (low + 0.15 atr) >= 0.4 atr, i.e. a close at least 0.55 ATR above the bar's low;
      Pine 1534       pbBuyE = low + 0.15 atr;
      Pine 1585 (fire) needs low <= pbBuyE — always true, the entry was just put 0.15 ATR above this low — and
                       close >= pbBuyE — true, the arm rule just required more.
    So any bar that arms on its own low fires in the same pass: the "pullback" it reports already happened inside the bar
    before the level existed.
    THE SERIES: the trend is NONE until PH2 (bar 20, 105.5 > PH1 104.0) is confirmed on bar 25, so nothing is armed
    before bar 25. Lows of bars 2-25: the lowest of the others is 100.5 (bars 2 and 12); bar 25's low is 100.25: its own
    low is the level. Close 101.0: room = 101.0 - 100.40 = 0.60 >= 0.4 -> ARMED: entry 100.40, stop 100.25 - 1.5 = 98.75.
    low 100.25 <= 100.40 <= close 101.0 -> FIRED, same bar. Bar 25 opens 21:00 UTC (not Asia): TP1 = 100.40 + 1.8 =
    102.20, TP2 = 100.40 + 3.24 = 103.64; R:R 1.09 and 1.96.
    The alert string is the Pine's, untouched; the terminal ADDS one key to its own parsed record of the fire —
    armed_and_fired_same_bar — so the card can say it in a sentence. Nothing is renamed or removed."""
    r = run(SAME_BAR, T_STORY)
    assert [(f["type"], f["direction"], f["bar"]) for f in r["fires"]] == [("PULLBACK", "BUY", 25)]
    f = r["fires"][0]
    p = engine.alert_json(f)
    want = {"signal_id": "PB-BUY-20260113210000", "entry": 100.4, "sl": 98.75, "tp1": 102.2, "tp2": 103.64, "rr": 1.09, "rr2": 1.96,
            "grade": "A", "trend": "UP", "level_src": "SWING24"}
    assert {k: p[k] for k in want} == want
    assert f["payload"]["armed_and_fired_same_bar"] is True
    # append-only: the Pine's alert string does not carry the key; the parsed record is the alert's values plus that key
    assert "armed_and_fired_same_bar" not in p
    assert list(f["payload"])[:-1] == list(p) and {k: f["payload"][k] for k in p} == p and list(f["payload"])[-1] == "armed_and_fired_same_bar"


def test_a_bar_that_closes_too_near_its_own_low_does_not_arm():
    """The other side of Pine 1533. Same series, but bar 25 closes 100.75 (0.5 above its low 100.25): room = 100.75 -
    100.40 = 0.35 < 0.4 -> not armed, so nothing can fire (Pine 1585 needs not na(pbBuyE))."""
    rows = SAME_BAR[:25] + [B(100.25, 101.0, 100.75)]
    assert run(rows, T_STORY)["fires"] == []


def test_the_resting_limit_design_never_carries_the_same_bar_flag():
    """v18.13+pb_fill alerts when the level ARMS, by design (a resting limit): "armed and alerted on one bar" is its
    rule, not a surprise, so the key is not written there. v18.13 keeps the Pine's tap rule and carries it."""
    assert all("armed_and_fired_same_bar" not in f["payload"] for f in run(SAME_BAR, T_STORY, fixes=engine.V1813_PB_FILL)["fires"])
    v = [f for f in run(SAME_BAR, T_STORY, fixes=engine.V1813_FIXES)["fires"] if f["type"] == "PULLBACK"]
    assert [f["payload"]["armed_and_fired_same_bar"] for f in v] == [True]


# ------------------------------------------------------------------ SMART SCALP
# Bars 0-28 are plain. 29-31 leave a bullish fair value gap, 32 pulls back, 33 is the rejection candle, 34 confirms.
SCALP = ([P(100.0 + 0.5 * k) for k in range(7)]                   # 0-6   up to 103.0          bar 6  high 103.5 = PH1
         + [P(102.5 - 0.5 * k) for k in range(5)]                 # 7-11  down to 100.5        bar 11 low  100.0 = PL1
         + [P(101.0 + 0.5 * k) for k in range(9)]                 # 12-20 up to 105.0          bar 20 high 105.5 = PH2
         + [P(104.5 - 0.5 * k) for k in range(8)]                 # 21-28 down to 101.0        bar 28 low  100.5 = PL2
         + [B(100.75, 101.0, 101.75),                             # 29    high 101.75
            B(101.25, 101.5, 102.25),                             # 30
            P(102.5),                                             # 31    low 102.0 > bar 29's high 101.75: bull FVG 101.75-102.0
            P(102.25),                                            # 32    pullback
            B(101.5, 102.0, 102.25),                              # 33    REJECTION: up candle, lower wick 0.5 of a 1.0 range
            B(101.875, 102.625, 102.75)])                         # 34    CONFIRM: closes 102.75 > bar 33's high 102.5; a pin bar
T_SCALP = utc(2026, 1, 13, 0, 0)          # bar 34 opens 08:30 UTC = 08:30 London (winter) = 03:30 New York = 17:30 Tokyo
SCALP_CFG = {"rsiLength": 2}              # Pine 372: input.int(14, minval=2) — see the RSI paragraph of the docstring below


def ss(r):
    return [f for f in r["fires"] if f["type"] == "SMART_SCALP"]


def test_smart_scalp_fires_once_on_the_confirm_bar_with_the_levels_score_and_grade_the_pine_text_gives():
    """STRUCTURE on bar 34. Pivots: PH1 103.5 (bar 6), PL1 100.0 (bar 11), PH2 105.5 (bar 20, confirmed bar 25: UP),
    PL2 100.5 (bar 28, confirmed bar 33: 100.5 > 100.0, still UP). lastHigh 105.5, prevHigh 103.5, lastLow 100.5,
    prevLow 100.0; rangeHigh 105.5, rangeLow 100.5 (Pine 846-851); equilibrium 103.0 (Pine 853).
    FVG (Pine 1020-1030): bar 31 low 102.0 > bar 29 high 101.75 -> lastBullFVGtop 102.0, lastBullFVGbot 101.75. No later
    close is below 101.75, so it is never mitigated (Pine 1042). No other bar gaps.

    SCORE (Pine 1322-1331), bar 34, close 102.75:
      isUpTrend                                  +1
      htfBullCount: H1 bull, H4 bull, daily na   +2   (Pine 794, 1324)
      bullInducement                              0   (Pine 1245 needs a sweep of prevLow 100.0 or equal lows; neither)
      bull order block                            0   (Pine 1070 needs a down candle two bars before an impulse; none exists)
      fvgPresent and bullFVGabove                +1   (Pine 1049: close 102.75 > top 102.0)
      rsiValue > 50 and rsiBull (rsi < 70)        0   see RSI below
      session point                              +1   (Pine 1320: London)
      inDiscount                                 +1   (Pine 855: 102.75 < 103.0)
      candlePatternOk                            +1   (Pine 1200: lower wick 0.75 > 2 x body 0.125 and > 2 x upper wick 0.125)
                                           scoreBuy 7
    scoreSell (Pine 1333-1342) is the session point only: 1. Macro adjustment 0, so adj_score 7.
    RSI: the built-in's arithmetic is not in the Pine text, so the series makes its side obvious instead. With
    rsiLength 2 (Wilder: avg = (previous avg + new value) / 2) the average gain on bar 34 is at least half of its own
    +0.5 close change = 0.25; the average loss is bar 32's 0.25 halved three times (0.03125) plus one eighth of an older
    average that cannot exceed the largest fall in the series, 0.5 (0.0625): at most 0.094. Gain / loss > 2.33, so RSI is
    above 70: rsiBull is false (Pine 495) and neither side gets the RSI point.

    STOP (Pine 2064-2083): candidates below the close, each minus pipZone 0.10: lastLow 100.4, prevLow 99.9, 10-bar low
    100.5 -> 100.4, FVG bottom 101.75 -> 101.65, rangeLow 100.4 (no order block; ema50 is na with 35 bars). Tightest =
    101.65. Cap (Pine 2080, 2.5 ATR): max(101.65, 100.25) = 101.65. Floor (Pine 2083, aeSLFloor 0.7 — Pine 537/568: with
    under 50 ATR values volLevel is not HIGH): min(101.65, 102.05) = 101.65. buyRisk = 102.75 - 101.65 = 1.10 (Pine 2109).
    TARGETS (Pine 2086-2140): candidates above the close, ascending: 10-bar high 103.0, prevHigh 103.5, lastHigh 105.5,
    rangeHigh 105.5. 1R = 103.85: the first candidate at or beyond it is 105.5 -> TP1 105.5, structural. TP2 must be at
    least 105.5 + 0.55; none is, so the fallback TP2 = TP1 + 1.0 x risk = 106.6.
    FILL BUFFER (Pine 2143-2146, 0.10 / 0.05 ATR): TP1 105.4, TP2 106.5, SL 101.6.
    R:R (Pine 2232) = (105.4 - 102.75) / 1.10 = 2.41 — the buffered target over the UN-buffered risk.

    VETOES (Pine 2237-2242): not downtrend; H4 bull; no sweep; 2.41 >= 1.6; structural TP1; spread 0.1 <= 0.3. All six.
    GRADE (Pine 2290): A+ needs 9, A needs 8, B needs adj >= 7 and 5 vetoes -> "B".
    LOCATION GATE (Pine 1402-1460): price is in the FVG zone on bars 33 and 34 (zone tolerance 0.5): zone "FVG". Chase
    guard: the 20-bar high 105.5 is 2.75 above the close, >= 0.8. Trigger "Reject + Confirm" (Pine 1446-1451): bar 33 is
    the rejection (close > open, lower wick 0.5 >= 0.35 of its range, in the zone) and bar 34 closes above its high.
    Bars 29 and 30 are up candles too, but their lower wicks are 0.25 < 0.35, so nothing could confirm earlier, and
    every other bar is plain. No sell can trigger: no bar closes below its open (Pine 1445).
    PULLBACK: a buy level arms on bar 25 at 100.15 (as in the story) and is never traded (the low after it is 100.5), so
    the only fire in 35 bars is SMART SCALP BUY on bar 34. dist_ideal (Pine 1577) = |102.75 - 100.15| / 1 = 2.6."""
    r = run(SCALP, T_SCALP, SCALP_CFG)
    assert [(f["type"], f["direction"], f["bar"]) for f in r["fires"]] == [("SMART_SCALP", "BUY", 34)]
    p = engine.alert_json(r["fires"][0])
    want = {"system": "BSv18", "type": "SMART_SCALP", "mode": "Balanced", "signal": "BUY", "direction": "BUY",
            "signal_id": "SS-BUY-20260113083000", "symbol": "XAGUSD", "tf": "15", "entry": 102.75, "sl": 101.6, "tp": 105.4, "tp1": 105.4,
            "tp2": 106.5, "score": 7, "adj_score": 7, "rr": 2.41, "grade": "B", "vetoes_passed": 6, "v1_trend": True, "v2_htf": True,
            "v3_sweep": True, "v4_rr": True, "v5_struct_tp": True, "v6_spread": True, "macro_score": 0, "dxy_dir": "N/A",
            "trend": "UP", "htf_align": True, "choch": "NONE", "inducement": "NONE", "sweep": "NONE", "zone": "DISCOUNT",
            "session": "LONDON", "htf_full": False, "dxy_squelch": False, "loc_gate": "ON", "loc_zone": "FVG", "news_window": False,
            "trades_today": 0, "dist_ideal": 2.6, "entry_dist_atr": 0}
    assert {k: p[k] for k in want} == want
    assert p["rsi"] >= 70
    assert "armed_and_fired_same_bar" not in r["fires"][0]["payload"]          # a PULLBACK-only key


# Each gate, closed by the ONE thing the Pine text says closes it, next to a control that still fires.
T_ASIA = utc(2026, 1, 12, 21, 0)          # bar 34 opens Tue 05:30 UTC = 14:30 Tokyo: Asia only (London opens 08:00, NY is 00:30)
T_NEWS = utc(2026, 1, 13, 5, 0)           # bar 34 opens 13:30 UTC = 08:30 New York: inside the 08:25-09:05 news window
NO_REJECTION = SCALP[:33] + [P(102.0), SCALP[34]]      # bar 33 plain: no rejection candle before the confirm bar


def dxy_minute(pct: float, t0: int = T_SCALP) -> dict:
    """one 1-minute DXY bar inside chart bar 34 whose range is `pct` % of its close (Pine 580-596)"""
    return {**ctx_for(t0), "dxy_1m": [{"t": t0 + 34 * SPAN + 300, "o": 100.0, "h": 100.0 + pct, "l": 100.0, "c": 100.0, "v": 1.0}]}


GATES = [
    # name, Pine lines, rows, t0, cfg that still FIRES (control), cfg / change that must NOT fire
    ("master switch", "2058 baseGate = ssEnable and ...", SCALP, T_SCALP, {}, {"ssEnable": False}),
    ("session filter", "535 sessionTrade = not useSessionFilter or inLondon or inNewYork; 2058", SCALP, T_ASIA, {}, {"useSessionFilter": True}),
    ("score threshold", "2056 scoreOKbuy = scoreBuy >= threshold: 7 >= 8 is false", SCALP, T_SCALP, {}, {"fcThreshold": 8}),
    ("minimum R:R (v4)", "2240 v4b = buyRR >= fcMinRR: 2.41 >= 3.0 is false; 2301 fireBuyBot needs v4b", SCALP, T_SCALP, {}, {"fcMinRR": 3.0}),
    ("grade", "1320 without the Asia point the score is 6: 2056 passes (6 >= 6) but 2290 grades it D; 2299 only A+/A/B fire",
     SCALP, T_ASIA, {"fcAsiaScore": False, "fcFireAllGrades": True}, {"fcAsiaScore": False}),
    ("chase guard", "1440 buyChaseOK = buyZnTrend or ... (lgPbHi - close) >= atr*lgChaseAtr: 2.75 >= 3.0 is false; RANGE mode (1389) "
     "switches the EMA trend zone off so nothing else can pass it; 1460 locBuyOK", SCALP, T_SCALP, {"lgMarketMode": "RANGE"},
     {"lgMarketMode": "RANGE", "lgChaseAtr": 3.0}),
    ("whitelist", "463 symbolAllowed; 2314", SCALP, T_SCALP, {"wlSilver": False, "ssWhitelistOnly": False}, {"wlSilver": False}),
    ("news block", "562 inNewsWindow; 2314 (not newsBlockNew or not inNewsWindow)", SCALP, T_NEWS, {}, {"newsBlockNew": True}),
]


@pytest.mark.parametrize("name,pine,rows,t0,fires,blocked", GATES, ids=[g[0] for g in GATES])
def test_each_smart_scalp_gate_is_closed_by_what_the_pine_says_closes_it(name, pine, rows, t0, fires, blocked):
    """The base case fires (previous test). Here one input — or one bar, or the clock — is changed so that exactly ONE
    condition of the Pine's fire chain becomes false, and the control beside it shows that the series itself still fires:
      Pine 2294  fireBuy    = baseGate and scoreOKbuy and buyRisk > 0 and (not lgApplyChart or ...)
      Pine 2301  fireBuyBot = fireBuy and v4b and bGradeOK and locBuyOK and lgBuyCooldownOK and buyTrigOK
      Pine 2314  fireBuyBot := fireBuyBot and symbolAllowed and notSquelched and (not newsBlockNew or not inNewsWindow) and ...
    The Pine lines each case rests on are in the GATES table. The other clocks change nothing in the arithmetic: in
    Asia the session point comes from fcAsiaScore (Pine 1320); in the news window aeSLFloor is 1.0 (Pine 568) and the
    floor min(101.65, 101.75) is still 101.65."""
    ok = ss(run(rows, t0, {**SCALP_CFG, **fires}))
    assert [(f["direction"], f["bar"]) for f in ok] == [("BUY", 34)], f"{name}: the control must fire ({pine})"
    assert ss(run(rows, t0, {**SCALP_CFG, **blocked})) == [], f"{name}: {pine}"
    if name == "grade":
        p = engine.alert_json(ok[0])
        assert (p["score"], p["adj_score"], p["grade"], p["session"]) == (6, 6, "D", "ASIA")


def test_the_entry_trigger_needs_the_rejection_candle_before_the_confirm_bar():
    """Pine 1446: buyRejectC = close > open and lower wick >= 0.35 x range and buyZoneNear.
    Pine 1449: buyConfirmC = (buyRejectC[1] and close > high[1]) or (buyRejectC[2] and close > high[2]).
    Pine 1451: buyTrigOK = "Zone touch only" ? true : "Rejection candle" ? buyRejectC : buyConfirmC (default).
    Pine 2301: fireBuyBot needs buyTrigOK.
    NO_REJECTION is the base series with bar 33 made plain (open = close = 102.0, same range 101.5-102.5): there is now
    no rejection candle one or two bars before bar 34, so the default "Reject + Confirm" cannot fire on it, and no other
    bar can either (bars 29 and 30: lower wick 0.25; every other bar has no body).
    Bar 34 itself IS a rejection candle (up, lower wick 0.75, in the FVG zone), so with the input set to "Rejection
    candle" the same series fires on bar 34. (Score still 7: the RSI bound holds — gain average >= 0.75 / 2, loss average
    <= 0.125 / 2 + 0.125 / 4 + 0.0625 / 8 = 0.102.)
    "Zone touch only" is NOT used as the control: it opens the trigger on every bar, and the first attempt at this test
    showed the consequence — bar 32 fires first (its RSI is between 50 and 70, score 7) and the 6-bar cooldown (Pine
    1456) then silences bar 34. The port was right; the expectation was wrong, and is not kept."""
    assert [(f["direction"], f["bar"]) for f in ss(run(SCALP, T_SCALP, SCALP_CFG))] == [("BUY", 34)]
    assert ss(run(NO_REJECTION, T_SCALP, SCALP_CFG)) == []
    assert [(f["direction"], f["bar"]) for f in ss(run(NO_REJECTION, T_SCALP, {**SCALP_CFG, "lgEntryMode": "Rejection candle"}))] == [("BUY", 34)]


def test_an_unrecognised_chart_never_fires_even_with_the_whitelist_off():
    """Pine 450: a ticker none of the names match is autoMarket "UNKNOWN". Pine 463: symbolAllowed = effectiveMarket !=
    "UNKNOWN" and (...) — false whatever the whitelist switch says. Pine 488-489: its pipZone falls back to 0.10, the
    same as Silver's, so every number of the base case is unchanged and only this gate differs."""
    assert ss(run(SCALP, T_SCALP, {**SCALP_CFG, "ssWhitelistOnly": False}, ticker="XAGUSD")) != []
    r = run(SCALP, T_SCALP, {**SCALP_CFG, "ssWhitelistOnly": False}, ticker="FOOBAR")
    assert r["market"] == "UNKNOWN" and r["fires"] == []


def test_the_dxy_squelch_blocks_the_bar_whose_minute_went_wild():
    """Pine 580-596: dxyM1Pct = the largest (high - low) / close x 100 of the 1-minute DXY bars inside the chart bar.
    Pine 598-601: dxyChaos = dxyM1Pct >= dxySquelchPct (0.15); squelchUntil := timenow + 180 s; dxySquelched = timenow <
    squelchUntil — true on the bar that set it. Pine 2310/2314: fireBuyBot needs notSquelched.
    A minute with a 0.20 % range inside bar 34 blocks the fire; a 0.10 % minute does not."""
    assert [(f["direction"], f["bar"]) for f in ss(run(SCALP, T_SCALP, SCALP_CFG, ctx=dxy_minute(0.10)))] == [("BUY", 34)]
    assert ss(run(SCALP, T_SCALP, SCALP_CFG, ctx=dxy_minute(0.20))) == []


# ------------------------------------------------------------------ lastChoch (veto) never expires; the `choch` field does
# The story up to bar 32, then: 33-36 leave two bull FVGs on the way up (the second replaces the first), 37-41 plain,
# 42 sweeps PH1 and is rejected.
VETO = (STORY[:33]
        + [B(99.25, 99.5, 100.25),        # 33    high 100.25
           B(99.75, 100.0, 100.75),       # 34
           P(101.0),                      # 35    low 100.5 > bar 33's high 100.25: bull FVG 100.25-100.5
           P(101.5),                      # 36    low 101.0 > bar 34's high 100.75: bull FVG 100.75-101.0 (replaces it)
           P(102.0),                      # 37    (PL2 99.0 confirmed on bar 37: trend DOWN)
           P(102.25), P(102.5), P(102.75), P(103.0),     # 38-41
           B(102.875, 103.0, 103.125)])   # 42    high 103.875, close 103.125: upper wick 0.75, body 0.125, lower wick 0.125
VETO_CFG = {"fcFireAllGrades": True, "fcThreshold": 4, "fcRequireDom": False, "useLocationGate": False,
            "lgEntryMode": "Zone touch only", "lgCooldownBars": 0}


def test_the_choch_field_forgets_after_ten_bars_but_the_v1_veto_never_does():
    """Finding 2d. Two different memories of the same event:
      Pine 904-913: var string lastChoch = "NONE"; set to "UP" / "DOWN" by a CHoCH and by nothing else — it never resets.
      Pine 917-918: chochRecent = (bar_index - lastChochBar) <= 10;  chochTxt = chochRecent ? ("UP ↑" / "DOWN ↓") : "NONE".
      Pine 2468: the dashboard's CHoCH row shows chochTxt; Pine 2327: the payload's "choch" is chochTxt.
      Pine 2237: v1b = not (isDownTrend and (lastChoch == "DOWN") and bearInducement) — lastChoch, NOT chochRecent.
    THE DISPLAY: the CHoCH down happens on bar 31 (see the CHoCH test). Bars 31-41 are within 10 bars: "DOWN ↓". From
    bar 42 the row reads "NONE" — until bar 45, where the CHoCH up sets it to "UP ↑".
    THE VETO, 11 bars after the CHoCH: on bar 42 of VETO the trend is DOWN (PL2 99.0 < PL1 100.0, confirmed on bar 37),
    lastChoch is still "DOWN" from bar 31, and the bar is a bearish inducement (Pine 1231-1244): in premium (close
    103.125 > equilibrium (105.5 + 99.0) / 2 = 102.25), a sweep of prevHigh (high 103.875 > 103.5 + 0.10, close below
    103.5), and a rejection (upper wick 0.75 > 1.8 x body 0.125 and > 2 x lower wick 0.125). So v1b is FALSE on bar 42 —
    while the same payload says "choch":"NONE", because 42 - 31 = 11 > 10.
    To see v1b a BUY has to fire on that bar, so the inputs open the other gates (all are the Pine's own inputs, inside
    their ranges): all grades fire, threshold 4, no dominance, location gate off, zone-touch trigger, no cooldown.
    scoreBuy is then H1+H4 (2) + the FVG above which price trades (1) + the Asia session point (1, bar 42 opens 01:15
    UTC = 10:15 Tokyo) = at least 4.
    STOP AND TARGET. The last bull FVG is bars 34-36 (bar 36 low 101.0 > bar 34 high 100.75; Pine 1028-1030 overwrite the
    earlier one of bars 33-35): bottom 100.75. Stop candidates below the close, minus 0.10: FVG bottom 100.65, prevLow
    99.9, 10-bar low 99.25 -> 99.15, lastLow / rangeLow 98.9: tightest 100.65. Cap: max(100.65, 103.125 - 2.5 = 100.625)
    = 100.65. Floor: min(100.65, 102.425) = 100.65. Risk 2.475; buffered stop 100.60. No candidate above the close
    reaches 1R (105.6), so TP1 = 103.125 + 1.8 x 2.475 = 107.58 (Pine 2133), buffered 107.48;
    R:R = (107.48 - 103.125) / 2.475 = 1.76 >= 1.6.
    (The first draft of this docstring missed the second gap and expected stop 100.575 / TP1 107.525; the port said
    100.6 / 107.48. Re-reading Pine 1020-1030 against the bars showed the port right and the draft wrong.)
    Vetoes: v1 false, v2 true, v3 true (the last sweep label is 9 bars old, Pine 1159), v4 true, v5 false (fallback
    target), v6 true = 4."""
    want = {30: "NONE", 31: "DOWN ↓", 36: "DOWN ↓", 41: "DOWN ↓", 42: "NONE", 44: "NONE", 45: "UP ↑"}
    assert {k: choch_row(STORY, T_STORY, k) for k in want} == want
    r = run(VETO, T_STORY, VETO_CFG)
    buy = [f for f in ss(r) if f["direction"] == "BUY" and f["bar"] == 42]
    assert len(buy) == 1
    p = engine.alert_json(buy[0])
    want = {"trend": "DOWN", "inducement": "BEARISH", "choch": "NONE", "v1_trend": False, "v2_htf": True, "v3_sweep": True,
            "v4_rr": True, "v5_struct_tp": False, "v6_spread": True, "vetoes_passed": 4, "entry": 103.125, "sl": 100.6,
            "tp1": 107.48, "rr": 1.76}
    assert {k: p[k] for k in want} == want
    assert p["score"] >= 4
