"""scripts/v18_parity.py — one fire is arm + id + symbol. A Pine id holds no symbol, so the same id on two symbols at one bar is
two fires; the script paired by the id alone over every sender's rows, and its counts were not usable (found 6 Dec 2026)."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("v18_parity", Path(__file__).resolve().parents[2] / "scripts" / "v18_parity.py")
par = importlib.util.module_from_spec(spec)
spec.loader.exec_module(par)

T = 1_796_000_000


def fire(sym, fid, direction="SELL", close=T):
    return {"symbol": sym, "direction": direction, "bar_close": close, "payload": {"signal_id": fid}}


def row(sym, key, sent=None, direction="SELL", at=T + 5, **kw):
    r = {"symbol": sym, "signal_id": key, "direction": direction, "system": "v18",
         "created_at": par.datetime.fromtimestamp(at, par.timezone.utc).isoformat(), **kw}
    if sent is not None:
        r["sent_signal_id"] = sent
    return r


def test_the_same_id_on_two_symbols_pairs_each_fire_with_its_own_symbol():
    rows = [row("SILVER", "PB-SELL-1~v18~SILVER", sent="PB-SELL-1", shared_id=True), row("GOLD", "PB-SELL-1", sent="PB-SELL-1", shared_id=True)]
    used: set[int] = set()
    k, how = par.partner(fire("GOLD", "PB-SELL-1"), rows, used, 180)
    assert (k, how) == (1, "ID")                       # not row 0, which has the id and is SILVER's
    used.add(k)
    assert par.partner(fire("SILVER", "PB-SELL-1"), rows, used, 180) == (0, "ID")   # by the id the sender wrote, not the row key


def test_an_id_never_pairs_across_symbols_even_when_it_is_the_only_row():
    rows = [row("SILVER", "PB-SELL-1", sent="PB-SELL-1")]
    assert par.partner(fire("GOLD", "PB-SELL-1"), rows, set(), 180) == (None, "")


def test_without_an_id_match_the_same_symbol_side_and_window_pair_and_say_so():
    rows = [row("GOLD", "BRAIN-77", sent="BRAIN-77", at=T + 60), row("GOLD", "BRAIN-78", sent="BRAIN-78", direction="BUY", at=T + 60)]
    assert par.partner(fire("GOLD", "PB-SELL-1"), rows, set(), 180) == (0, "TIME")
    assert par.partner(fire("GOLD", "PB-SELL-1"), rows, set(), 30) == (None, "")           # outside the window
    assert par.partner(fire("GOLD", "PB-SELL-1"), rows, {0}, 180) == (None, "")           # a row is used once


def test_only_the_tradingview_pines_rows_are_pine_rows_and_the_rule_is_said():
    named = [row("GOLD", "PB-1", sent="PB-1", door="BRAIN", sender="TradingView Pine v18"),
             row("GOLD", "PB-2", sent="PB-2", door="BRAIN", sender="TradingView Pine v18 · shadow witness"),
             row("GOLD", "SC-3", sent="SC-3", door="BRAIN", sender="session caller"),
             {**row("GOLD", "PB-4", sent="PB-4", door="BRAIN", sender="EA18 on MT5 (BSmt5)"), "system": "mt5"},
             row("GOLD", "PB-5", sent="PB-5", door="UNKNOWN", sender="TradingView Pine v18")]
    kept, why = par.pine_only(named)
    assert [r["signal_id"] for r in kept] == ["PB-1", "PB-2"] and "2 of 5" in why and "as SignalMesh names them" in why
    old = [row("GOLD", "PB-1"), row("GOLD", "SC-3"), {**row("GOLD", "PB-4"), "system": "mt5"}]     # an older SignalMesh: no sender key
    kept, why = par.pine_only(old)
    assert [r["signal_id"] for r in kept] == ["PB-1"] and "weaker" in why and "1 of 3" in why
    assert par.pine_only([]) == ([], par.pine_only([])[1]) and "0 of 0" in par.pine_only([])[1]
