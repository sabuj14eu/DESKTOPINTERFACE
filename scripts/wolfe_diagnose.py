"""WOLFE v1 DIAGNOSIS — read-only. Runs inside the terminal container:

    docker compose exec -T terminal sh -c 'cd /srv/terminal/adapter && python -' < scripts/wolfe_diagnose.py

Part 1: the Forecast Journal, opened READ-ONLY (sqlite mode=ro): wolfe-wave rows per symbol / tf / origin and how
each ended (score-v1 events). Part 2: replays wolfe() (pattern-studies-v1, unchanged) on the series the recorder
reads now (500 closed bars, GET-only through the app's own provider) and counts, for every five-pivot window,
which v1 rule rejected it first, plus the detection lag. Writes nothing anywhere."""
import collections, json, os, sqlite3, time

PATH = os.environ.get("SMT_JOURNAL_PATH", "/data/journal.sqlite")
print("== 1. FORECAST JOURNAL (read-only) ==", PATH)
db = sqlite3.connect(f"file:{PATH}?mode=ro", uri=True)
db.row_factory = sqlite3.Row
rows = db.execute("SELECT id, symbol, timeframe, origin, method_version, made_bar, horizon_bars FROM forecasts WHERE module='wolfe-wave'").fetchall()
ev = collections.defaultdict(list)
for e in db.execute("SELECT forecast_id, event FROM outcomes ORDER BY seq"):
    ev[e["forecast_id"]].append(e["event"])
tot = db.execute("SELECT module, origin, COUNT(*) n FROM forecasts GROUP BY module, origin").fetchall()
print("all modules:", [tuple(r) for r in tot])
def end(evs):
    s = set(evs)
    if "TP2" in s: return "TP2"
    if "SL" in s: return "TP1_then_SL" if "TP1" in s else "SL"
    if "INVALIDATED" in s: return "INVALIDATED"
    if "EXPIRED" in s: return ("TP1_then_EXPIRED" if "TP1" in s else "EXPIRED") if "ENTRY" in s else "EXPIRED_never_entered"
    return "OPEN_TP1" if "TP1" in s else "OPEN"
g = collections.defaultdict(collections.Counter)
for r in rows:
    g[(r["symbol"], r["timeframe"], r["origin"], r["method_version"])][end(ev[r["id"]])] += 1
print(f"wolfe-wave forecasts: {len(rows)}")
print(f"{'symbol':10} {'tf':4} {'origin':8} {'n':>4}  outcomes")
for k in sorted(g):
    c = g[k]; print(f"{k[0]:10} {k[1]:4} {k[2]:8} {sum(c.values()):>4}  {dict(c)}")
if rows:
    print("newest wolfe row:", max(r["made_bar"] for r in rows), time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(max(r["made_bar"] for r in rows))))

print("\n== 2. REPLAY of wolfe() v1 on the recorder's current series (GET-only, nothing written) ==")
from signalmesh_terminal import routes, studies as S, recorder as rec
fun = collections.Counter(); per = []; fracs = []
def funnel(b, atr):
    conf = S._by_confirmation(b, S.WW_L); piv = []; last = None; c = collections.Counter(); lags = []
    for j in range(len(b)):
        for p in conf.get(j, []): S._add(piv, p, 5)
        if len(piv) != 5 or piv[4]["i"] == last: continue
        last = piv[4]["i"]; c["windows"] += 1
        q = [p["price"] for p in piv]; x = [p["i"] for p in piv]
        s13 = (q[2]-q[0])/(x[2]-x[0]); s24 = (q[3]-q[1])/(x[3]-x[1]); s14 = (q[3]-q[0])/(x[3]-x[0])
        hgt = abs(q[1]-q[0]); l13 = q[0]+s13*(x[4]-x[0]); bl = piv[0]["kind"] == "L"; sg = 1 if bl else -1
        Q = [v*sg for v in q]; L13 = l13*sg; tol = hgt*S.WW_TOL_PCT/100
        if not Q[2] < Q[0]: c["r1 point3 not beyond point1"] += 1; continue
        if not Q[4] < Q[2]: c["r2 point5 not beyond point3"] += 1; continue
        if not (Q[0] < Q[3] < Q[1]): c["r3 point4 not inside 1-2"] += 1; continue
        if not (s24*sg < s13*sg): c["r4 line2-4 not steeper (no wedge)"] += 1; continue
        if not Q[4] <= L13 + tol: c["r5 point5 too far inside line1-3"] += 1; continue
        if not atr[j]: c["no atr"] += 1; continue
        xa = (q[1]-q[0]+s13*x[0]-s24*x[1])/(s13-s24); epa = q[0]+s14*(xa-x[0])
        if not xa > x[4]: c["r6 apex before point5"] += 1; continue
        if not xa-x[4] <= (x[4]-x[0])*S.WW_MAX_APEX: c["r7 apex too far"] += 1; continue
        if not epa*sg > q[4]*sg: c["r8 EPA not beyond point5"] += 1; continue
        c["DETECTED"] += 1; lags.append(j - x[4])
        entry = b[j]["c"]; sl = q[4]-sg*atr[j]*S.WW_SL_ATR; tp1 = min(q[3],epa) if bl else max(q[3],epa); tp2 = max(q[3],epa) if bl else min(q[3],epa)
        if not S._in_order("LONG" if bl else "SHORT", entry, sl, tp1, tp2): c["  of which refused: entry already past TP1 or SL at detection"] += 1
        if tp1 != q[4]: fracs.append((entry - q[4]) / (tp1 - q[4]))
        if j < S.JOURNAL_WARMUP: c["  of which inside the 120-bar warm-up (never recorded)"] += 1
    return c, lags
now = time.time(); alllags = []
for tf in S.JOURNAL_TFS:
    for sym in routes._journal_symbols(tf):
        try: b = rec.closed_only(routes._journal_bars(sym, tf), tf, now)
        except Exception as e: print(sym, tf, "READ FAILED", type(e).__name__); continue
        if len(b) < S.MIN_BARS: continue
        c, lags = funnel(b, S.atr_rma(b)); fun.update(c); alllags += lags
        w = S.wolfe(b, S.atr_rma(b), S.TF_SEC[tf])
        per.append((sym, tf, len(b), c["windows"], c["DETECTED"], w["state"]))
print(f"{'symbol':10} {'tf':4} {'bars':>5} {'5-pivot windows':>16} {'detected':>9}  state now")
for r in per: print(f"{r[0]:10} {r[1]:4} {r[2]:>5} {r[3]:>16} {r[4]:>9}  {r[5]}")
print("\nFUNNEL over all series (first rule that rejected each five-pivot window):")
for k, v in sorted(fun.items(), key=lambda kv: -kv[1]): print(f"  {v:>6}  {k}")
if alllags: print(f"detection lag, bars after point 5: min {min(alllags)} median {sorted(alllags)[len(alllags)//2]} max {max(alllags)} (pivot strength {S.WW_L})")
if fracs:
    fs = sorted(fracs)
    print(f"entry at detection, as a share of the way from point 5 to TP1 (0 = at point 5, 1 = TP1 already reached): "
          f"p25 {fs[len(fs)//4]:.2f} median {fs[len(fs)//2]:.2f} p75 {fs[3*len(fs)//4]:.2f} · at or past TP1: {sum(1 for v in fs if v >= 1)} of {len(fs)}")
print("series with zero detections:", sum(1 for r in per if r[4] == 0), "of", len(per), "· bars scanned in them:", sum(r[2] for r in per if r[4] == 0))
