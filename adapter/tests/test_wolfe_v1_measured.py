"""WOLFE WAVE v1, MEASURED — what "it never works" is (Shyam, 2026-12-01), as numbers that can be run again.

Wolfe v1 (studies.wolfe, pattern-studies-v1) is NOT changed here: its rules are recorded in the Forecast Journal and a
change in place would make that record incomparable. These tests pin down what the rules DO, on the seeded market of
tests/market.py (weekday sessions, 1h bars, 300 days) — shapes, not a market; the box's own numbers are in docs/HANDOFF.md
(2026-11-28) and scripts/wolfe_diagnose.py prints them again from the live journal.

  1. It detects: a wedge is found on textbook series (test_studies_all_work.py) and here. It is not a display fault.
  2. It is RARELY THERE. Of all five-pivot windows only a few per cent are a wedge; most 500-bar charts show no live one.
  3. It is LATE BY CONSTRUCTION. Point 5 is a pivot of strength 10, so every pattern is made exactly 10 bars after it;
     the entry is that bar's close, by then a good part of the way to the first target — and sometimes past it.
"""
import collections

import pytest

from signalmesh_terminal import studies as st

import market


@pytest.fixture(scope="module")
def measured():
    c = collections.Counter()
    gone = []
    for seed in (1, 2, 3, 4):
        b = market.series(300, seed)["1h"]
        for p in st.wolfe(b, st.atr_rma(b), 3600)["log"]:
            c["patterns"] += 1
            c[f"lag {p['lag_bars']}"] += 1
            c["entry out of order"] += not p["entry_in_order"]
            p5 = p["points"][4]["price"]
            gone.append((p["entry"] - p5) / (p["tp1"] - p5))
        for end in range(500, len(b) + 1, 50):
            w = b[end - 500:end]
            r = st.wolfe(w, st.atr_rma(w), 3600)
            c["windows"] += 1
            c[f"state {r['state']}"] += 1
            c["windows with no pattern at all"] += not r["log"]
    return c, sorted(gone)


def test_every_pattern_is_made_exactly_ten_bars_after_point_five(measured):
    c, _ = measured
    assert c["patterns"] >= 30 and c["lag 10"] == c["patterns"]


def test_a_live_wedge_is_on_few_charts_and_many_charts_hold_none(measured):
    c, _ = measured
    assert c["windows"] > 300
    assert c["state OK"] / c["windows"] < 0.10, c                   # measured 0.05: a LIVE Wolfe on one 500-bar chart in twenty
    assert c["state NONE"] / c["windows"] > 0.75, c                 # measured 0.85
    assert c["windows with no pattern at all"] / c["windows"] > 0.30, c      # measured 0.44; the box: 44 of 93 series


def test_the_entry_is_already_a_good_part_of_the_way_to_the_target(measured):
    c, gone = measured
    median = gone[len(gone) // 2]
    assert 0.2 < median < 0.6, median                               # measured 0.31: a third of point 5 -> TP1 is gone at entry
    assert 0 < c["entry out of order"] < c["patterns"] * 0.25, c    # measured 7%: past TP1 or the stop already — drawn, flagged, never recorded
