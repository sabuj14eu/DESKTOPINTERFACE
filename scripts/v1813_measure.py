"""v18.13 measured against v18.12 — what each named correction does, one at a time, on every series this checkout
can compute. Reads nothing from SignalMesh, writes nothing, sends nothing.

    python scripts/v1813_measure.py            (from the repository root)

SERIES: the fixture provider's GOLD / SILVER / BTC 15m (with their 1h / 1d, BTC 4h), five synthetic markets, and one
series BUILT for each correction (adapter/tests/v1813_series.py). ALL OF IT IS MADE-UP DATA: it proves the MECHANISM of
a correction (this rule changes that output on these bars), never a trading result. The trading result of v18.13 is its
own LIVE record on the box, per engine and symbol, and nothing else.

Columns: v18.12 fires · corrected fires · identical · changed in level (entry / SL / TP) · changed in another payload
field only · removed · added — per engine (PULLBACK, SMART_SCALP)."""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "adapter"))
sys.path.insert(0, str(ROOT / "adapter" / "tests"))

import v1813_series as S  # noqa: E402
from signalmesh_terminal import journal as fj  # noqa: E402
from signalmesh_terminal.normalize import decimals_for  # noqa: E402
from signalmesh_terminal.providers.fixture import FixtureProvider  # noqa: E402
from signalmesh_terminal.v18 import engine, service  # noqa: E402

FIVE = sorted(engine.V1813_FIXES)


def series() -> dict:
    out = {}
    fp = FixtureProvider()
    names = {"dxy": "DXY", "yield": "US10Y", "oil": "OIL"}
    for sym in ("GOLD", "SILVER", "BTC"):
        bars, ctx, _ = service.load(fp.candles, sym, "15m", names)
        out[f"fixture {sym} 15m"] = (sym, bars, ctx, 10 ** -decimals_for(sym, bars[-1]["c"]), {})
    for name in S.PLAIN:
        out[f"synthetic {name}"] = (*S.plain(name), {})
    out["built: chart named US100"] = (*S.named("US100"), {})
    out["built: chart named OIL (Pine default: Oil off)"] = (*S.named("OIL"), {})
    out["built: chart named OIL, wlOil switched ON"] = (*S.named("OIL"), {"wlOil": True})
    out["built: chart named BTCDOM"] = (*S.named("BTCDOM"), {})
    out["built: DXY chaos minute in bar 350"] = (*S.dxy_chaos(), {})
    out["built: no H1 flip in the history"] = (*S.no_h1_flip(), {})
    out["built: London sweep in the NY killzone"] = (*S.london_sweep(), {})
    out["built: a fire ON a trap bar (GOLD seed 147)"] = (*S.trap_on_fire(), {})
    return out


def run(s, fixes=None, **kw):
    ticker, bars, ctx, mintick, cfg = s
    d: dict = {}
    r = engine.run(ticker, "15m", bars, ctx, cfg, mintick=mintick, fixes=fixes, diag=d, **kw)
    r["diag"] = d
    return r


def line(name, cmp, note=""):
    cells = []
    for kind in ("PULLBACK", "SMART_SCALP"):
        c = cmp[kind]
        cells.append(f"{c['base']:>3} {c['other']:>3} {c['identical']:>3} {c['changed_level']:>3} {c['changed_field']:>3} {c['removed']:>3} {c['added']:>3}")
    print(f"  {name:48} | {cells[0]} | {cells[1]} |{(' ' + note) if note else ''}")


def head(title):
    print(f"\n{title}")
    print(f"  {'series':48} | {'PULLBACK':^27} | {'SMART_SCALP':^27} |")
    print(f"  {'':48} | {'v12 fix same lvl fld  rm add':27} | {'v12 fix same lvl fld  rm add':27} |")


def fields(cmp) -> str:
    f = {**cmp["PULLBACK"]["fields"], **{k: v + cmp["PULLBACK"]["fields"].get(k, 0) for k, v in cmp["SMART_SCALP"]["fields"].items()}}
    return "fields: " + ", ".join(f"{k}×{v}" for k, v in f.items()) if f else ""


def fate(s, fire, horizon) -> str:
    """score-v1 on the series' own later bars: what happened to ONE limit at the fire's levels (made-up market)."""
    p, bars = fire["payload"], s[1]
    v = fj.validate({"symbol": s[0], "timeframe": "15m", "module": "measure", "method_version": "m", "direction": "LONG" if fire["direction"] == "BUY" else "SHORT",
                     "pattern": "x", "status": "fired", "entry_mode": "zone", "entry_low": p["entry"], "entry_high": p["entry"], "sl": p["sl"], "tp1": p["tp1"],
                     "tp2": p["tp2"], "invalidation": p["sl"], "horizon_bars": horizon, "made_bar": fire["bar_time"], "made_price": bars[fire["bar"]]["c"]})
    return fj.result_of([e["event"] for e in fj.score(v, bars)])


def tally(xs) -> str:
    out: dict = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return ", ".join(f"{k} {v}" for k, v in sorted(out.items())) or "—"


def pb_sent(s, r) -> str:
    """v18.12 / v18.13 PULLBACK: a limit sent AFTER the tap, alive for SignalMesh's 12 h (48 bars)."""
    return tally(fate(s, f, service.HORIZON_BARS) for f in r["fires"] if f["type"] == "PULLBACK")


def pb_resting(s, r) -> str:
    """+pb_fill: each alert's fate by the engine's own life rows; a FILLED one is then scored from its fill bar on."""
    alerts = {f["payload"]["signal_id"]: f for f in r["fires"] if f["type"] == "PULLBACK"}
    ends = {f["payload"]["ref"]: f for f in r["fires"] if f["type"] in ("PULLBACK_FILL", "PULLBACK_CANCEL")}
    out = []
    for sid, f in alerts.items():
        e = ends.get(sid)
        if e is None:
            out.append("still resting at the end")
        elif e["type"] == "PULLBACK_CANCEL":
            out.append("cancelled unfilled (" + e["payload"]["reason"].split(" ")[0] + ")")
        else:
            out.append("FILLED -> " + fate(s, f, e["bar"] - f["bar"] + service.HORIZON_BARS))
    return tally(out)


def main():
    ALL = series()
    base = {k: run(s) for k, s in ALL.items()}
    print(__doc__)
    print("=" * 118)
    for fx in FIVE:
        head(f"CORRECTION `{fx}` ALONE  (v18.12 + {fx}  vs  v18.12)")
        for k, s in ALL.items():
            r = run(s, {fx})
            cmp = service.compare(base[k]["fires"], r["fires"])
            note = fields(cmp)
            if fx == "ny_trap":
                note = f"trap bars {base[k]['diag']['trap_bars']} -> {r['diag']['trap_bars']}  " + note
            if fx == "trend_age":
                note = f"bars with trend_age unknown: {r['diag']['trend_age_unknown_bars']}/{r['bars']}  " + note
            if fx in ("tickers", "whitelist_exact"):
                note = f"market {base[k]['market']} -> {r['market']}, allowed {base[k]['symbol_allowed']} -> {r['symbol_allowed']}  " + note
            if fx == "dxy_squelch":
                note = f"squelched bars {base[k]['diag']['squelched_bars']} -> {r['diag']['squelched_bars']}  " + note
            line(k, cmp, note.strip())

    head("`dxy_squelch` AGAINST TRADINGVIEW'S HISTORY CLOCK  (timenow = the load time on every historical bar; loaded 1 h after the last bar)")
    for k in ("built: DXY chaos minute in bar 350", "synthetic GOLD"):
        s = ALL[k]
        load = s[1][-1]["t"] + 900 + 3600
        tv = run(s, None, loaded_at=load)
        fx = run(s, {"dxy_squelch"}, loaded_at=load)
        cmp = service.compare(tv["fires"], fx["fires"])
        line(k, cmp, f"squelched bars {tv['diag']['squelched_bars']} -> {fx['diag']['squelched_bars']}  (v12 column = the Pine on TradingView history; fires after bar {S.CHAOS_BAR}: "
                     f"{sum(1 for f in tv['fires'] if f['bar'] > S.CHAOS_BAR)} -> {sum(1 for f in fx['fires'] if f['bar'] > S.CHAOS_BAR)})")
        same = service.compare(base[k]["fires"], [{**f, "payload": {**f["payload"], "fired_at": (f["bar_time"] + 900) * 1000}} for f in fx["fires"]])
        print(f"  {'':48}   with the correction the answer no longer depends on the load: equal to the port's own run = "
              f"{all(c['identical'] == c['base'] == c['other'] for c in same.values())}")

    print("\n`trend_age` — THE SAME BARS LOADED FROM TWO STARTS  (series: no H1 flip in the history)")
    a, b = S.no_h1_flip(), S.no_h1_flip(start=200)
    for label, fx in (("v18.12", None), ("v18.12 + trend_age", {"trend_age"})):
        ra, rb = run((*a, {}), fx), run((*b, {}), fx)
        fa = {(f["bar_time"], f["type"], f["direction"]): f["payload"]["trend_age"] for f in ra["fires"]}
        fb = {(f["bar_time"], f["type"], f["direction"]): f["payload"]["trend_age"] for f in rb["fires"]}
        both = sorted(fa.keys() & fb.keys())
        diff = sum(1 for k in both if fa[k] != fb[k])
        ex = [(fa[k], fb[k]) for k in both[-3:]]
        print(f"  {label:20} fires on the same bar in both loads: {len(both)} · trend_age differs between the loads on {diff} · last three (full load, load 200 bars later): {ex}")

    print("\n`ny_trap` — THE DASHBOARD ROW ON THE SWEEP CANDLE  (series: London sweep in the NY killzone)")
    for label, fx in (("v18.12", None), ("v18.12 + ny_trap", {"ny_trap"})):
        r = run(ALL["built: London sweep in the NY killzone"], fx)
        row = next(x for x in r["panels"]["main"]["rows"] if x[0][0] == "Trap Detector")
        print(f"  {label:20} Trap Detector: {row[1][0]} · {row[2][0]}")

    head("v18.13 (all five)  vs  v18.12")
    cpu12, cpu13, runs = 0.0, 0.0, 0
    for k, s in ALL.items():
        r = run(s, engine.V1813_FIXES)
        line(k, service.compare(base[k]["fires"], r["fires"]), fields(service.compare(base[k]["fires"], r["fires"])))
        if len(s[1]) >= 1000:
            for _ in range(3):
                t0 = time.process_time(); run(s); t1 = time.process_time(); run(s, engine.V1813_FIXES); t2 = time.process_time()
                cpu12, cpu13, runs = cpu12 + t1 - t0, cpu13 + t2 - t1, runs + 1

    print("\n`pb_fill` (DESIGN CHANGE, not in v18.13)  —  v18.13+pb_fill vs v18.13, PULLBACK only")
    print("  v18.13: the limit is sent AFTER a bar tapped the entry and closed back; scored for the 12 h a sent signal lives.")
    print("  +pb_fill: the limit is sent when the level ARMS and rests until the Pine's own death paths; fate from the engine's FILL / CANCEL rows.")
    for k, s in ALL.items():
        r13, rpf = run(s, engine.V1813_FIXES), run(s, engine.V1813_PB_FILL)
        n13, npf = sum(1 for f in r13["fires"] if f["type"] == "PULLBACK"), sum(1 for f in rpf["fires"] if f["type"] == "PULLBACK")
        if not n13 and not npf:
            continue
        d = rpf["diag"]
        print(f"  {k}")
        print(f"      v18.13    {n13:>3} alerts: {pb_sent(s, r13)}")
        print(f"      +pb_fill  {npf:>3} alerts: {pb_resting(s, rpf)}   [levels armed {d['pb_arms']}, tapped before the alert could go out {d['pb_tapped_unsent']}]")

    print(f"\nCPU, one engine run on 1000 bars (mean of {runs} runs, this machine): v18.12 {cpu12 / runs * 1000:.0f} ms · v18.13 {cpu13 / runs * 1000:.0f} ms "
          f"— the second run is the EXTRA cost per instrument per chart-bar close; no upstream read is added.")
    print("\nMADE-UP DATA: mechanism only. Nothing above says whether v18.13 trades better or worse than v18.12.")


if __name__ == "__main__":
    main()
