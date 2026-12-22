"""The age inside SignalMesh's history-cells sentence, for scripts/verify_parity.py (kept apart so it can be tested).

"history cells computed 14 min ago off the page (lane-cells-v1); refreshed about every 10 minutes, fresh for 30"

The WORDS are SignalMesh's and must reach the terminal untouched. The NUMBER is a clock reading: SignalMesh prints the age of
the copy the answering worker holds, at the minute it answers. Two reads a second apart can straddle a minute, so they may
differ by ONE. A difference of two or more is not a tick: it is two copies of the cells of different ages (seen on the box
on 22 Dec 2026, when the platform's app and sweeper ran different versions) and stays a FAIL.
"""
from __future__ import annotations

import re

_AGE = re.compile(r"computed (?:(\d+) min ago|just now)")
TICK_MIN = 1


def note_age(text) -> tuple[str, int | None]:
    """(the sentence with its age taken out, the age in whole minutes — None when the sentence states no age)."""
    text = str(text or "")
    m = _AGE.search(text)
    if not m:
        return text, None
    return text[:m.start()] + "computed <age>" + text[m.end():], int(m.group(1) or 0)


def same_age(engine: int | None, terminal: int | None) -> bool:
    """Both state no age, or both state one and they are at most one minute apart."""
    if engine is None or terminal is None:
        return engine is None and terminal is None
    return abs(engine - terminal) <= TICK_MIN
