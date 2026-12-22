"""The acceptance check and the age inside SignalMesh's history-cells sentence (scripts/parity_note.py).
22 Dec 2026, on the box: 6 FAIL, "computed 14 min ago" against "computed 16 min ago". The words were the same; the ages were
two copies of the cells. One minute may tick between two reads; two is a finding and must stay a FAIL."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from parity_note import note_age, same_age  # noqa: E402

S = "history cells computed {} off the page (lane-cells-v1); refreshed about every 10 minutes, fresh for 30"


def test_the_words_are_compared_without_the_age_and_the_age_is_read_out():
    a, n = note_age(S.format("14 min ago")); b, m = note_age(S.format("16 min ago"))
    assert a == b and (n, m) == (14, 16) and "<age>" in a and "14" not in a
    assert note_age(S.format("just now")) == (a, 0)
    assert note_age(S.format("14 min ago").replace("fresh for 30", "fresh for 45"))[0] != a          # any other word still differs
    assert note_age("history cells NOT LOADED YET — the first read is being computed") == ("history cells NOT LOADED YET — the first read is being computed", None)
    assert note_age(None) == ("", None) and note_age("") == ("", None)


def test_one_minute_may_tick_and_two_is_a_finding():
    assert same_age(14, 14) and same_age(14, 15) and same_age(15, 14) and same_age(0, 1)
    assert not same_age(14, 16) and not same_age(17, 15) and not same_age(20, 18)                     # the six lines of 22 Dec: five of them
    assert same_age(19, 18)                                                                            # and the sixth, which was a tick's width
    assert same_age(None, None) and not same_age(None, 3) and not same_age(3, None)                   # an age on one side only is not "the same"
