# Indicator backlog 2026-11-28 — for Fable (written at Shyam's request; NOTHING BUILT YET)

Shyam showed a third-party terminal ("SuperLuxAlgo", superluxalgo.duckdns.org, 2026-11-28 screenshot, BTCUSDT 1D) and
asked that its features be written down so they can be built here, recorded in the **Limit Checklist** and the
**indicator list** (`web/src/indicators.ts`), plus a working **Wolfe wave** and a **ZigZag**.
This file is a SPEC. Each item still needs Shyam's go-ahead before code, one release per item (HANDOFF habit).

## 0. Read first — what the screenshot does and does not prove
- **It proves nothing about accuracy.** No trade count, win rate or net result is shown anywhere; the footer says
  "Yatırım Tavsiyesi Değildir" (not investment advice). The AL/SAT labels sit exactly on the swing tops and bottoms —
  the typical look of a pivot/zigzag marker drawn AFTER the swing is confirmed (repaint / hindsight). The MTF panel reads
  "SAT 6/6 · 100 %" after BTC already fell ~85k → 59k: it describes the past move.
- **What we copy is the IDEA of a feature, never code, names or branding.** LuxAlgo's library pages could not be read
  from the audit session (host blocked). From memory — **NOT VERIFIED, Fable must read the licence on each page** — most
  LuxAlgo open-source TradingView scripts are under **CC BY-NC-SA 4.0 (non-commercial)**. SignalMesh has paid plans, so
  their source must not be ported. Implement from public definitions (Bill Wolfe's rules, standard ZigZag, CVD, RSI/Stoch).
- **Shyam's decision (2026-11-28): SignalMesh is for his PERSONAL use only.** The paid plans are only shown on the web
  page; no other user is allowed. On that basis Shyam may supply LuxAlgo source (copied from TradingView) for study.
  Conditions if their code is adapted: keep LuxAlgo's attribution and licence notice in the file; keep it non-commercial
  (if SignalMesh is ever sold or opened to users, that code must be removed or rewritten first); read the actual licence
  text on the script page — the CC BY-NC-SA assumption above is still NOT VERIFIED. Note for the record: the 2026-11 audit
  saw other registered accounts (Telegram fan-out to 4 users, deleted spam registrations) — closing public sign-up
  matches this decision.
- Audit context: SignalMesh's SL/TP arithmetic is correct (hand-recomputed); its losses come from no proven edge
  (`brother-developer/docs/audit_2026-11/12_OVERALL_SUMMARY.md`). A new indicator does not change that until it is
  journalled and scored.

## 1. Notes, not new rules
Shyam (2026-11-28): **do not add more restrictions or new rules — the product has to succeed.** The points below are
suggestions from how the terminal already works; the builder may decide. Only the existing constitution rules apply.
1. **Display-only.** Computed from SignalMesh's stored CLOSED candles; no BUY/SELL signal into SignalMesh, no order, no
   change to any SignalMesh entry/SL/TP/statistic. Terminal is GET-only (`adapter/tests/test_read_only.py`).
2. **No repaint, ever, on anything shown as an event.** A pivot is drawn on the bar where it became CONFIRMED (pivot bar
   + right-length), and that lag is printed. The live, unconfirmed last leg (ZigZag, Wolfe point 5) is dashed and
   labelled "unconfirmed — can move".
3. **Anything that names an entry, stop and targets goes into the Forecast Journal** at the bar it appears (append-only,
   scored from closed bars, no lookahead) — same as Wolfe/Elliott today. Confidence reads UNKNOWN until 20 finished,
   judged at ~100 (Evidence Law). Context-only tools have no hit rate.
4. **Pine stays frozen.** None of this goes into the Pine sensor (CLAUDE.md "PINE IS THE SENSOR").
5. **Freshness.** Every panel shows source → time → age; stale = INVALID, not neutral. MTF "100 %" is a description,
   never a signal word.
6. **Tests on a series with gaps** (`gapped()` in `tests/test_studies.py`) — the 2.7.3 lesson.

## 2. Indicator list additions (`web/src/indicators.ts`, or the adapter's studies where pivots are needed)
| # | Feature (from the screenshot) | What it is, in plain terms | Where | Journalled? |
|---|---|---|---|---|
| I-1 | **ZigZag** | Swing line joining confirmed highs/lows; settings: deviation % or ATR multiple, depth (bars). Last leg dashed/unconfirmed | adapter (`smc.pivots` reuse) → chart overlay | no (context) |
| I-2 | **Trend step line** (red/green staircase on price) | ATR trailing-stop line (SuperTrend-type): flips side when a close crosses it | indicators.ts overlay | flips: no (context) unless Shyam asks |
| I-3 | **Volume + relative volume** ("6.31 B · 0.3× · weak") | volume vs its N-bar average, with a word (weak / normal / strong). MT5 tick volume for FX/metals — say so | indicators.ts pane | no |
| I-4 | **CVD panel** (flow + signal line, "sellers dominant", Δ± pressure, absorption labels) | cumulative (close−open)/range × volume approximation; signal = EMA. **True CVD needs trade-side data we do not have** — label it "estimated from candles" | adapter study pane | no |
| I-5 | **Oscillator panel** (RSI, Stoch K/D, "power", 80/20 bands, "bottom zone") | RSI 14 + Stoch K/D on one pane, zone words, momentum histogram | indicators.ts pane | no |
| I-6 | **Divergence finder** ("hidden bearish · trend continues · 24 bars ago") | regular/hidden divergence between confirmed price pivots and RSI pivots, with the confirmation bar and age | adapter study | yes, if it names entry/SL/TP |
| I-7 | **Auto support/resistance** ("Oto D/D") and **auto trendlines** ("Oto Trend") | levels from confirmed pivots (touch count, age); trendlines through ≥ 2 confirmed pivots, broken = greyed | adapter study | no |
| I-8 | **Multi-timeframe agreement panel** (2m…1D, "dominant SELL 6/6", alignment alarm) | per TF: trend state from closed bars + its age; count of agreement. Alarm = a terminal notification only | adapter + panel | no (description) |
| I-9 | **Market regime bar** ("regime 13/100 · cautious day · 2 BUY / 58 SELL of 60") | breadth across the watchlist: how many symbols are in up/down state on closed bars | adapter | no |
| I-10 | **Top ticker strip** (BTC, ETH, SOL, indices, VIX, USD/TRY, gold, DXY) and **daily range bar** | last price, % change and age per symbol from stored data; unknown = shown as unknown | UI | no |
| I-11 | **Heatmap** ("Isı Haritası") and **scanner** ("Tarayıcı / Fırsat Radarı") | grid of watchlist symbols coloured by % change / state; scanner = filter on the studies above | UI | no |
| I-12 | **Chart presets** ("Clean / Trend / Scalp") | saved sets of which overlays are on | UI (`workspace.ts`) | no |

Not to build: buy/sell labels on swing tops/bottoms (hindsight), any "accuracy %" not from the Forecast Journal,
"Strategy tester" outside the Quant Lab law (80/20 holdout spent once, platform side).

## 3. Limit Checklist additions (`LimitChecklistTab.tsx`, adapter `limit-checklist-v1` → a NEW `limit-checklist-v2`)
The checklist is Shyam's seven steps; v1 stays frozen, any change is a new method version. Proposed extra READ-ONLY lines,
each PASS / WAIT / FAIL / UNKNOWN with its number shown — they inform, they do not change the v1 verdict until Shyam says:
- **C-1 MTF agreement** (I-8): how many timeframes agree with the checklist side, each with its age.
- **C-2 Oscillator zone** (I-5): buy-limit inside oversold / sell-limit inside overbought = PASS; opposite extreme = WAIT.
- **C-3 Divergence** (I-6): a confirmed divergence against the side = WAIT, with its age in bars.
- **C-4 Flow** (I-4, estimated CVD): flow agrees with the side or not — labelled "estimated".
- **C-5 Relative volume** (I-3): weak volume at the zone = note only.
- **C-6 Nearest auto S/R and ZigZag swing** (I-1, I-7): is the stop beyond the last confirmed swing; is TP1 before the next level.
- **C-7 Wolfe** (§4): a CONFIRMED Wolfe in the same direction at the zone = note, with its journal record.
Each new line is scored in the journal before it may ever influence the verdict (Evidence Law; EVIDENCE AUTHORITY).

## 4. Wolfe wave — Shyam: "it did not work"
- **What exists:** the terminal already has a Wolfe study (release 2.7.x; `adapter/signalmesh_terminal/studies.py:266`
  `wolfe()`, rules from the Metal Hunter V15 Pine), journalled in the Forecast Journal; a 4-point wedge shows DEVELOPING.
  The 2026-11 audit "Wolfe NOT PRESENT" refers to the SignalMesh platform engine, not this terminal study.
- **"Did not work" is not yet a diagnosis.** First step for Fable, read-only: from the Forecast Journal, count Wolfe
  rows per symbol/TF (live vs BACKFILL), how many finished, hit TP1/TP2/SL/expired; and how many bars the detector
  scanned with zero patterns. Then the answer is one of: (a) it almost never detects (pivot length/tolerances too strict),
  (b) it detects but loses, (c) it detects too late (pivot lag), (d) display bug. Fix only the measured cause, as a NEW
  version (`wolfe-v2`), v1 kept for comparison.
- **Reference to study (concept only, see licence note in §0):** LuxAlgo "Wolfe Wave Detector"
  (luxalgo.com/library/indicator/wolfe-wave-detector/) and the LuxAlgo library (luxalgo.com/library/) for ZigZag /
  pivots / market-structure ideas. Use for the idea of ZigZag-based pivot detection with an adjustable length and the
  1-4 target line; write our own code from Bill Wolfe's published rules.
- **Wolfe v2 should be built ON the ZigZag (I-1)** so both use one confirmed-pivot source; points 1-5 alternate,
  3 beyond 1, 4 inside 1-2 channel, 5 beyond the 1-3 line; entry at 5 confirmation, SL beyond 5, TP on the 1-4 line;
  record in the journal at the confirmation bar.

## 5. Order suggested (each its own release and approval)
1. Wolfe diagnosis (read-only numbers) → 2. ZigZag (I-1) → 3. Wolfe v2 on the ZigZag → 4. oscillator + divergence
(I-5, I-6) → 5. MTF panel (I-8) → 6. limit-checklist-v2 lines C-1…C-7 → 7. the rest (I-2, I-3, I-4, I-7, I-9…I-12).

## 6. Four strategies — APPROVED by Shyam 2026-11-28, not built (one release each, order 1 → 4)
Shyam pasted four rule sets "someone told me are better" and asked to name and build them. The claims in the text
("high precision", "high win rate") carry no numbers; each strategy earns its place only through the Forecast Journal.
| Name | Rules as given (summary) | Builds on |
|---|---|---|
| `trend-pullback-v1` | Daily EMA50 > EMA200 and HH/HL (mirror for shorts); H4 impulse breaking a prior swing high with a strong body; Fib 61.8% overlapping a broken resistance / demand zone; buy limit just above 61.8% + spread buffer, cancel if TP1 trades first; SL below the swing low − 0.5 ATR; TP1 prior high (close 50%, SL to breakeven), TP2 127.2% / 161.8% | zigzag-v2 plan (2.16.1) |
| `asia-sweep-v1` | Asian range 00:00-06:00 UTC, skip if > 1.2 x daily ATR; London 07-10 UTC wick beyond the range by ≥ 0.2 ATR; 1h close back inside; buy limit at 50% of the sweep candle, 3-bar expiry; SL 0.3 ATR beyond the wick; TP1 opposite side of the range (1-1.5R), TP2 previous day high / low (2-2.5R) | new |
| `break-retest-v1` | 4h level tested ≥ 2 with rejections; 4h close beyond it, body > 60% of range, RSI > 55 (< 45 shorts), reject RSI > 72 (< 28); limit at the broken level + spread, valid 6 x 1h; SL 1 ATR beyond the level; TP1 1.5R, TP2 next 4h swing (2.5-3R) | I-7 levels |
| `range-revert-v1` | 4h ADX(14) < 22; price at ±2 SD of the weekly / major-swing anchored VWAP overlapping 4h S/R; RSI < 30 (> 70) then a 1h close back inside; limit at the rejection close, 2-bar expiry; SL 0.75 ATR beyond the wick; TP1 the VWAP (1.2-1.5R), TP2 the opposite ±1 SD (~2R) | anchored VWAP (pattern-studies-v1) |
Notes for the builder: the "close 50% + SL to breakeven" management needs a NEW scoring version (score-v1 is frozen); spread
buffers come from the broker's stored spread or are stated as an assumption; times are broker-day / UTC as the series stores
them (TM-01: daily bars sit on the broker grid, not the UTC grid).
