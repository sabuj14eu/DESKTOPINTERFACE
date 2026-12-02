"""NO-LOOKAHEAD / NO-REPAINT AUDITS of the forecasting modules, shared by the test suite (seeded
series) and by scripts/history_check.py (recorded Gold and Silver history, on the box).

The idea is always the same as tests/test_smc.py: run the module on every prefix of the series —
what a live terminal would have seen at that moment — and require that every forecast a prefix
reports is reported IDENTICALLY by the full series, and that the full series reports no forecast
dated inside a prefix that the prefix itself did not report.
"""
from __future__ import annotations

from . import forecast as fc
from . import journal as fj
from . import studies as ps


def daily_forecast_audit(symbol: str, daily: list[dict], intraday: list[dict], tf: str = "15m", stride: int = 3) -> dict:
    """`daily` = closed 1d bars, `intraday` = closed bars of `tf`, both ascending."""
    step = fj.TF_SECONDS[tf]
    m = fc.DailyForecastModule()

    def run(bars, upto):
        closed = [d for d in daily if d["t"] + fc.DAY <= upto]          # the daily bars that had closed by then
        return {f["made_bar"]: f for f in m.forecasts(symbol, tf, bars, lambda s, t: closed)}

    end = intraday[-1]["t"] + step if intraday else 0
    full = run(intraday, end)
    checks = bad = 0
    for cut in range(max(1, len(intraday) % stride), len(intraday) + 1, stride):
        part_bars = intraday[:cut]
        upto = part_bars[-1]["t"] + step
        part = run(part_bars, upto)
        checks += 1
        if any(full.get(t) != f for t, f in part.items()):               # a forecast seen live must be the same forecast later
            bad += 1
        elif any(t < upto and t not in part for t in full if t >= part_bars[0]["t"] and _covered(full[t], part_bars)):
            bad += 1                                                     # the full series must not invent one the live view never had
    refused = 0
    for f in full.values():
        try:
            fj.validate({**f, "symbol": symbol, "timeframe": tf, "module": m.name, "method_version": m.method_version})
        except fj.ForecastRefused:
            refused += 1
    return {"forecasts": len(full), "checks": checks, "disagreements": bad, "refused": refused,
            "sides": sorted({f["detail"]["side"] for f in full.values()})}


def _covered(f: dict, part_bars: list[dict]) -> bool:
    """A prefix can only be asked about a day it holds from that day's start."""
    return part_bars[0]["t"] <= f["detail"]["day_start"] + 2 * 3600


_WOLFE_DEF = ("direction", "points", "entry", "sl", "tp1", "tp2", "epa", "apex_time", "expires_time", "made_bar", "confirmed_at")


def pattern_studies_audit(symbol: str, bars: list[dict], tf: str = "15m", stride: int = 25) -> dict:
    """pattern-studies-v1 on every prefix of `bars` ([{t,o,h,l,c,v}] ascending): the Wolfe, Elliott and
    Fibonacci logs of a prefix must be the beginning of the logs of the whole series, and nothing a prefix
    reports may be dated after its own last bar."""
    full = ps.analyse(symbol, tf, bars)
    if full["state"] != "OK":
        return {"state": full["state"], "note": full["note"], "checks": 0, "disagreements": 0, "wolfe": 0, "elliott": 0, "fib": 0}
    step = ps.TF_SEC[tf]
    wdef = lambda rows: [tuple(repr(r[k]) for k in _WOLFE_DEF) for r in rows]      # noqa: E731
    checks = bad = 0
    for n in range(ps.MIN_BARS, len(bars), stride):
        part = ps.analyse(symbol, tf, bars[:n])
        upto = bars[n - 1]["t"]
        checks += 1
        ok = (wdef(part["wolfe"]["log"]) == wdef([p for p in full["wolfe"]["log"] if p["made_bar"] <= upto])
              and part["elliott"]["log"] == [e for e in full["elliott"]["log"] if e["bar"] <= upto]
              and part["fib"]["log"] == [e for e in full["fib"]["log"] if e["made_bar"] <= upto]
              and part["through_close"] == upto + step
              and all(a["anchor_time"] <= upto and a["points"][-1]["t"] == upto for a in (part["avwap"] or {}).get("anchors", [])))
        bad += 0 if ok else 1
    # the two journal modules: every forecast passes the journal's own validation, and a prefix reports exactly the full series' forecasts up to its last bar
    recorded = refused = 0
    for m in (ps.WolfeModule(), ps.ElliottModule()):
        plain = [{k: v for k, v in x.items() if k != "v"} for x in bars]
        whole = {f["made_bar"]: f for f in m.forecasts(symbol, tf, plain)}
        for f in whole.values():
            try:
                fj.validate({**f, "symbol": symbol, "timeframe": tf, "module": m.name, "method_version": m.method_version})
                recorded += 1
            except fj.ForecastRefused:
                refused += 1
        for n in range(ps.JOURNAL_WARMUP + 10, len(plain), stride * 2):
            checks += 1
            part = {f["made_bar"]: f for f in m.forecasts(symbol, tf, plain[:n])}
            bad += 0 if part == {t: f for t, f in whole.items() if t <= plain[n - 1]["t"]} else 1
    return {"state": "OK", "checks": checks, "disagreements": bad, "journal_forecasts": recorded, "refused": refused, "wolfe": len(full["wolfe"]["log"]), "elliott": len(full["elliott"]["log"]),
            "fib": len(full["fib"]["log"]), "avwap": full["avwap"]["state"], "vp": full["vp"]["state"]}


def chart_read_audit(symbol: str, bars: list[dict], tf: str = "15m", stride: int = 40) -> dict:
    """chart-read-v1 on every prefix of `bars`: the labels a prefix reports are exactly the labels of the whole series known by then."""
    from . import chartread as cr

    step = ps.TF_SEC[tf]
    key = lambda xs: [(x["kind"], x["label"], x["side"], x["price"], x["time"], x["confirmed_at"]) for x in xs]      # noqa: E731
    full = cr.analyse(symbol, tf, bars)
    if full["state"] != "OK":
        return {"state": full["state"], "checks": 0, "disagreements": 0, "labels": 0}
    checks = bad = 0
    for n in range(80, len(bars), stride):
        checks += 1
        upto = bars[n - 1]["t"] + step
        bad += 0 if key(cr.analyse(symbol, tf, bars[:n])["labels"]) == key([x for x in full["labels"] if x["confirmed_at"] <= upto]) else 1
    return {"state": "OK", "checks": checks, "disagreements": bad, "labels": len(full["labels"]),
            "swings": sum(1 for x in full["labels"] if x["kind"] == "swing"), "patterns": sum(1 for x in full["labels"] if x["kind"] == "pattern")}


def swing_setups_audit(symbol: str, bars: list[dict], tf: str = "15m", stride: int = 25) -> dict:
    """swing-setups-v1 on every prefix of `bars`: the setups a prefix reports are exactly the whole series' setups made by
    its last bar, field for field; the journal module's forecasts likewise; every forecast passes the journal's validation."""
    from . import swingsetups as sw

    step = ps.TF_SEC[tf]
    full = sw.setups(bars, step)
    checks = bad = 0
    for n in range(ps.MIN_BARS, len(bars), stride):
        checks += 1
        upto = bars[n - 1]["t"]
        bad += 0 if sw.setups(bars[:n], step) == [s for s in full if s["made_bar"] <= upto] else 1
    m = sw.SwingSetupModule()
    whole = m.forecasts(symbol, tf, bars)
    recorded = refused = 0
    for f in whole:
        try:
            fj.validate({**f, "symbol": symbol, "timeframe": tf, "module": m.name, "method_version": m.method_version})
            recorded += 1
        except fj.ForecastRefused:
            refused += 1
    for n in range(ps.JOURNAL_WARMUP + 10, len(bars), stride * 2):
        checks += 1
        bad += 0 if m.forecasts(symbol, tf, bars[:n]) == [f for f in whole if f["made_bar"] <= bars[n - 1]["t"]] else 1
    return {"state": "OK" if len(bars) >= ps.MIN_BARS else "NOT_AVAILABLE", "checks": checks, "disagreements": bad, "setups": sum(1 for s in full if not s["skip"]),
            "journal_forecasts": recorded, "refused": refused, "against_structure": sum(1 for s in full if not s["skip"] and not s["with_structure"])}


def zigzag_audit(symbol: str, bars: list[dict], tf: str = "15m", stride: int = 25) -> dict:
    """zigzag-v2 on every prefix of `bars`: confirmed pivots and plans of a prefix are exactly those of the whole series confirmed
    by its last bar; the journal module's forecasts likewise, also on SLIDING 500-bar windows (the recorder's own view)."""
    from . import zigzag as zz

    piv, _, log = zz.walk(bars, with_log=True)
    full_plans = zz.plans(bars, log)
    key = lambda xs: [(x["kind"], x["i"], x["price"], x["ci"], x["label"]) for x in xs]      # noqa: E731
    checks = bad = 0
    for n in range(ps.MIN_BARS, len(bars), stride):
        checks += 1
        _, _, lg = zz.walk(bars[:n], with_log=True)
        bad += 0 if key(lg) == key([x for x in log if x["ci"] <= n - 1]) and zz.plans(bars[:n], lg) == [x for x in full_plans if x["made_bar"] <= bars[n - 1]["t"]] else 1
    m = zz.ZigZagPullbackModule()
    whole = {f["made_bar"]: f for f in m.forecasts(symbol, tf, bars)}
    recorded = refused = 0
    for f in whole.values():
        try:
            fj.validate({**f, "symbol": symbol, "timeframe": tf, "module": m.name, "method_version": m.method_version})
            recorded += 1
        except fj.ForecastRefused:
            refused += 1
    window = 0
    for s in range(0, max(1, len(bars) - 500), stride):
        for t, f in {f["made_bar"]: f for f in m.forecasts(symbol, tf, bars[s:s + 500])}.items():
            checks += 1
            window += 1
            bad += 0 if whole.get(t) == f else 1
    return {"state": "OK" if len(bars) >= ps.MIN_BARS else "NOT_AVAILABLE", "checks": checks, "disagreements": bad, "pivots": len(piv),
            "plans": sum(1 for x in full_plans if not x["skip"]), "journal_forecasts": recorded, "refused": refused, "window_checks": window}


def fib_plan_audit(symbol: str, bars: list[dict], tf: str = "15m", stride: int = 25) -> dict:
    """fib-plan-v1 on every prefix of `bars` (a prefix reports exactly the whole series' plans made by its last bar, field for
    field) and on SLIDING 500-bar windows (every plan a window would RECORD is the whole series' plan on that bar, recordable
    there too — the window's start decides nothing); every recordable plan passes the journal's validation; every plan is an
    A-B-C the Fibonacci study itself logged on that bar."""
    from . import fibplan as fp

    step = ps.TF_SEC[tf]
    full = fp.plans(bars, step)
    checks = bad = refused = window = 0
    for n in range(ps.MIN_BARS, len(bars), stride):
        checks += 1
        bad += 0 if fp.plans(bars[:n], step) == [x for x in full if x["made_bar"] <= bars[n - 1]["t"]] else 1
    whole = {x["made_bar"]: x for x in full}
    for x in full:
        if x["recordable"]:
            try:
                fj.validate({**fp._forecast(x), "symbol": symbol, "timeframe": tf, "module": fp.MODULE, "method_version": fp.VERSION})
            except fj.ForecastRefused:
                refused += 1
    for s in range(0, max(1, len(bars) - 500), stride):
        for x in fp.plans(bars[s:s + 500], step):
            if not x["recordable"]:
                continue
            checks += 1
            window += 1
            bad += 0 if whole.get(x["made_bar"]) == x else 1
    logged = {(e["made_bar"], e["a"]["time"], e["b"]["time"], e["c"]["time"]) for e in ps.fib_extension(bars, step)["log"] if e.get("a")}
    checks += 1
    bad += 0 if all((x["made_bar"], x["a"]["time"], x["b"]["time"], x["c"]["time"]) in logged for x in full) else 1
    return {"state": "OK" if len(bars) >= ps.MIN_BARS else "NOT_AVAILABLE", "checks": checks, "disagreements": bad, "plans": len(full),
            "passed": sum(1 for x in full if x["passed"]), "unsettled": sum(1 for x in full if not x["settled"]),
            "journal_forecasts": sum(1 for x in full if x["recordable"]), "refused": refused, "window_checks": window}


def strategies_audit(symbol: str, bars: list[dict], ctx: dict, tf: str, stride: int = 25) -> dict:
    """The four strategies on every prefix of `bars` (a prefix reports exactly the setups of the whole series made by its last
    bar) and on SLIDING 500-bar windows (every recordable setup of a window equals the whole series' setup on that bar);
    every recordable setup passes the journal's validation. `ctx` holds the other timeframes; each study reads only bars
    of them that closed before its own bar."""
    from . import strategies as stg

    step = ps.TF_SEC[tf]
    out = {}
    for sid, s in stg.STUDIES.items():
        if tf not in s["tfs"]:
            continue
        full = s["fn"](bars, step, ctx)
        checks = bad = refused = window = 0
        for n in range(ps.MIN_BARS, len(bars), stride):
            checks += 1
            upto = bars[n - 1]["t"]
            bad += 0 if s["fn"](bars[:n], step, ctx) == [x for x in full if x["made_bar"] <= upto] else 1
        whole = {(x["made_bar"], x["side"]): x for x in full}
        for x in full:
            try:
                fj.validate({**stg._forecast(x), "symbol": symbol, "timeframe": tf, "module": s["module"], "method_version": s["version"]})
            except fj.ForecastRefused:
                refused += 1
        for st in range(0, max(1, len(bars) - 500), stride):
            for x in s["fn"](bars[st:st + 500], step, ctx):
                if not x["recordable"]:
                    continue
                checks += 1
                window += 1
                w = whole.get((x["made_bar"], x["side"]))
                bad += 0 if w is not None and stg._forecast(w) == stg._forecast(x) else 1
        out[sid] = {"checks": checks, "disagreements": bad, "refused": refused, "setups": len(full), "window_checks": window}
    return {"state": "OK" if len(bars) >= ps.MIN_BARS else "NOT_AVAILABLE", "studies": out,
            "disagreements": sum(v["disagreements"] for v in out.values()), "refused": sum(v["refused"] for v in out.values())}
