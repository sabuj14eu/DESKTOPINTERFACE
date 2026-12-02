"""No-lookahead check of the forecast scorer on RECORDED market history — runs ON THE BOX, inside
the terminal container, so production candles never have to leave it.

    python /srv/terminal/scripts/history_check.py < history-export/GOLD_15m.json          (the scorer)
    ... < a document {"intraday": <GOLD_15m.json>, "daily": <GOLD_1d.json>}              (the daily-forecast module)
    ... < a document {"studies": <GOLD_15m.json>}                                        (the pattern studies)

Reads one exported candle file from stdin (scripts/export_history.sh), writes nothing, asks
SignalMesh for nothing. For every test forecast placed on the real bars it scores every prefix
of the series and requires exactly the first events of scoring the whole series. Prints one line.
The forecasts come from the fixture demo generator (made-up levels every 24th bar): the point is
to exercise the SCORER on real bars, not to judge any study.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "adapter"))   # the adapter package sits beside scripts/, in the image and in the checkout

from signalmesh_terminal import journal as fj
from signalmesh_terminal import recorder as rec

d = json.load(sys.stdin)
if "intraday" in d and "daily" in d:
    # the DAILY-FORECAST module on recorded bars: every prefix of the 15m series must report the same forecasts as the whole series
    from signalmesh_terminal import audit

    conv = lambda doc: [{"t": k["t"], "o": k["open"], "h": k["high"], "l": k["low"], "c": k["close"]} for k in doc["candles"]]  # noqa: E731
    sym, tf = d["intraday"]["symbol"], d["intraday"]["tf"]
    a = audit.daily_forecast_audit(sym, conv(d["daily"]), conv(d["intraday"]), tf, stride=2)
    ok = a["disagreements"] == 0 and a["refused"] == 0 and a["forecasts"] > 0
    print(f"{'OK  ' if ok else 'FAIL'} {sym:7}{tf:4} daily-forecast no-lookahead / no-repaint on recorded bars: {a['forecasts']} forecasts ({', '.join(a['sides']) or 'none'}), "
          f"{a['checks']} prefix checks, {a['disagreements']} disagreements, {a['refused']} refused")
    sys.exit(0 if ok else 1)
if "studies" in d:
    # the PATTERN STUDIES (Fibonacci, anchored VWAP, Wolfe, Elliott, volume profile) on recorded bars: every prefix must agree with the whole series
    from signalmesh_terminal import audit

    doc = d["studies"]
    sym, tf = doc["symbol"], doc["tf"]
    bars = [{"t": k["t"], "o": k["open"], "h": k["high"], "l": k["low"], "c": k["close"], "v": float(k.get("tick_volume") or 0)} for k in doc["candles"]][-1200:]
    a = audit.pattern_studies_audit(sym, bars, tf, stride=40)
    ok = a["state"] == "OK" and a["disagreements"] == 0 and a["checks"] > 0 and a.get("refused", 0) == 0
    print(f"{'OK  ' if ok else 'FAIL'} {sym:7}{tf:4} pattern studies no-lookahead / no-repaint on recorded bars: {len(bars)} bars, {a['checks']} prefix checks, "
          f"{a['disagreements']} disagreements · {a.get('journal_forecasts', 0)} Wolfe / Elliott journal forecasts ({a.get('refused', 0)} refused) · logged: {a['wolfe']} Wolfe, {a['elliott']} Elliott events, {a['fib']} Fibonacci sets · "
          f"anchored VWAP {a.get('avwap', a.get('note'))} · volume profile {a.get('vp', '')}")
    c = audit.chart_read_audit(sym, bars, tf, stride=40)
    ok2 = c["state"] == "OK" and c["disagreements"] == 0 and c["checks"] > 0
    print(f"{'OK  ' if ok2 else 'FAIL'} {sym:7}{tf:4} chart read no-lookahead / no-repaint on recorded bars: {c['checks']} prefix checks, {c['disagreements']} disagreements · "
          f"{c.get('swings', 0)} swing labels, {c.get('patterns', 0)} candle patterns")
    w = audit.swing_setups_audit(sym, bars, tf, stride=40)
    ok3 = w["state"] == "OK" and w["disagreements"] == 0 and w["checks"] > 0 and w["refused"] == 0
    print(f"{'OK  ' if ok3 else 'FAIL'} {sym:7}{tf:4} swing setups no-lookahead / no-repaint on recorded bars: {w['checks']} prefix checks, {w['disagreements']} disagreements · "
          f"{w['setups']} setups ({w['against_structure']} against the structure) · {w['journal_forecasts']} journal forecasts ({w['refused']} refused)")
    z = audit.zigzag_audit(sym, bars, tf, stride=40)
    ok4 = z["state"] == "OK" and z["disagreements"] == 0 and z["checks"] > 0 and z["refused"] == 0
    print(f"{'OK  ' if ok4 else 'FAIL'} {sym:7}{tf:4} zigzag no-lookahead / no-repaint on recorded bars: {z['checks']} checks ({z['window_checks']} on sliding 500-bar windows), "
          f"{z['disagreements']} disagreements · {z['pivots']} pivots, {z['plans']} pullback plans · {z['journal_forecasts']} journal forecasts ({z['refused']} refused)")
    fbp = audit.fib_plan_audit(sym, bars, tf, stride=40)
    ok7 = fbp["state"] == "OK" and fbp["disagreements"] == 0 and fbp["checks"] > 0 and fbp["refused"] == 0
    print(f"{'OK  ' if ok7 else 'FAIL'} {sym:7}{tf:4} fib-plan no-lookahead / no-repaint on recorded bars: {fbp['checks']} checks ({fbp['window_checks']} on sliding 500-bar windows), "
          f"{fbp['disagreements']} disagreements · {fbp['plans']} plans ({fbp['passed']} entry already passed, {fbp['unsettled']} not settled) · "
          f"{fbp['journal_forecasts']} journal forecasts ({fbp['refused']} refused)")
    conv2 = lambda doc: [{"t": k["t"], "o": k["open"], "h": k["high"], "l": k["low"], "c": k["close"], "v": float(k.get("tick_volume") or 0)} for k in doc["candles"]]  # noqa: E731
    ctx = {t: conv2(v) for t, v in (d.get("ctx") or {}).items()}
    g = audit.strategies_audit(sym, bars, ctx, tf, stride=40) if tf in ("15m", "1h", "4h") else {"state": "OK", "studies": {}, "disagreements": 0, "refused": 0}
    ok5 = g["state"] == "OK" and g["disagreements"] == 0 and g["refused"] == 0
    print(f"{'OK  ' if ok5 else 'FAIL'} {sym:7}{tf:4} four strategies no-lookahead / no-repaint on recorded bars (prefixes and sliding 500-bar windows): "
          + (" · ".join(f"{k} {v['setups']} setups, {v['checks']} checks, {v['disagreements']} disagreements" for k, v in g["studies"].items()) or "none run on this timeframe")
          + ("" if ctx else " · NOTE no 1d / 4h context file, so trend-pullback, asia-sweep and range-revert had nothing to read"))
    ok6 = True
    if tf in ("15m", "1h"):
        # v18.13 (the corrected engine) BESIDE the v18.12 port on the recorded bars: with no correction the engine must be the
        # port fire for fire; every corrected fire must name its engine and corrections; and a correction may only do what it
        # says (no level of a fire the two engines share may move). The trading result is not judged here.
        from signalmesh_terminal.v18 import engine as v18e
        from signalmesh_terminal.v18 import service as v18s

        vctx = {"h1": ctx.get("1h") or [], "h4": ctx.get("4h") or [], "d": ctx.get("1d") or []}
        vb = bars[-1000:]
        r12, r0, r13 = v18e.run(sym, tf, vb, vctx), v18e.run(sym, tf, vb, vctx, fixes=()), v18e.run(sym, tf, vb, vctx, fixes=v18e.V1813_FIXES)
        cmp = v18s.compare(r12["fires"], r13["fires"])
        named = all(f["payload"].get("engine") == v18e.ENGINE_VERSION_1813 and f["payload"].get("fixes") for f in r13["fires"])
        moved = sum(c["changed_level"] for c in cmp.values())
        ok6 = (r0["fires"] == r12["fires"] and r0["engine"] == v18e.ENGINE_VERSION and named and moved == 0
               and not any("engine" in f["payload"] for f in r12["fires"]))
        print(f"{'OK  ' if ok6 else 'FAIL'} {sym:7}{tf:4} v18.13 beside v18.12 on recorded bars (v18.12: {r12['market']}, allowed {r12['symbol_allowed']} · "
              f"v18.13: {r13['market']}, allowed {r13['symbol_allowed']}): "
              + " · ".join(f"{k} v18.12 {c['base']} / v18.13 {c['other']} — identical {c['identical']}, level changed {c['changed_level']}, "
                           f"field changed {c['changed_field']}, removed {c['removed']}, added {c['added']}" for k, c in cmp.items())
              + ("" if vctx["h1"] else " · NOTE no 1h context file: the H1 trend reads N/A, so PULLBACK cannot arm")
              + " · DXY / US10Y / OIL are not in the export: macro reads N/A here")
    sys.exit(0 if ok and ok2 and ok3 and ok4 and ok5 and ok6 and ok7 else 1)
tf, sym = d["tf"], d["symbol"]
bars = [{"t": k["t"], "o": k["open"], "h": k["high"], "l": k["low"], "c": k["close"]} for k in d["candles"]][-1500:]
m = rec.FixtureDemoModule()
forecasts, refused = [], 0
for f in m.forecasts(sym, tf, bars):
    try:
        forecasts.append(fj.validate({**f, "symbol": sym, "timeframe": tf, "module": m.name, "method_version": m.method_version}))
    except fj.ForecastRefused:
        refused += 1
bad, cuts, results = 0, 0, {}
for f in forecasts:
    full = fj.score(f, bars)
    results[fj.result_of([e["event"] for e in full])] = results.get(fj.result_of([e["event"] for e in full]), 0) + 1
    for cut in range(0, len(bars) + 1, 5):
        cuts += 1
        part = fj.score(f, bars[:cut])
        late = [e for e in full[len(part):] if cut and e["bar"] <= bars[cut - 1]["t"]]
        if part != full[:len(part)] or late:
            bad += 1
ok = bad == 0 and len(forecasts) > 0
print(f"{'OK  ' if ok else 'FAIL'} {sym:7}{tf:4} scorer no-lookahead on recorded bars: {len(bars)} bars, {len(forecasts)} test forecasts"
      f"{f' ({refused} refused)' if refused else ''}, {cuts} prefix checks, {bad} disagreements · "
      + ", ".join(f"{k} {v}" for k, v in sorted(results.items())))
sys.exit(0 if ok else 1)
