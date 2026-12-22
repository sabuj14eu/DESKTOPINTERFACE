// PATTERN STUDIES — Fibonacci extension, anchored VWAP, Wolfe wave, Elliott wave, volume profile.
// The terminal's own DISPLAY-ONLY studies in the chart's "indicators" menu. The adapter calculates
// them from SignalMesh's stored CLOSED candles of the chart's timeframe (studies.py,
// pattern-studies-v1); this file only decides what to draw and paints it. They are not SignalMesh
// engine output and feed nothing. Confirmed Wolfe and valid Elliott setups and the Fibonacci entry / SL / TP
// plan (fib-plan-v1) are recorded server-side in the terminal's own Forecast Journal; anchored VWAP, the volume
// profile and the Fibonacci levels themselves are kept nowhere. Every entry / stop / target is a
// HYPOTHETICAL ANALYSIS LEVEL. All are OFF by default and remembered in the workspace.
// Swing setups (swing-setups-v1) come in the same payload under `swing` and are journalled too.
import type { IPrimitivePaneRenderer, IPrimitivePaneView, ISeriesPrimitive, Logical, SeriesAttachedParameter, Time } from 'lightweight-charts';
import type { LabelDesk } from './labeldesk';

export type PatternId = 'st-fib' | 'st-avwap' | 'st-wolfe' | 'st-elliott' | 'st-vp' | 'st-swing' | 'st-zigzag' | 'st-s-trend' | 'st-s-asia' | 'st-s-break' | 'st-s-range' | 'st-s-smc' | 'st-s-index' | 'st-s-smc2' | 'st-s-sweep' | 'st-onh';
export interface PatternStudy { id: PatternId; name: string; short: string; color: string; what: string }
export const PATTERN_STUDIES: PatternStudy[] = [
  { id: 'st-fib', name: 'Fibonacci extension — targets from the last swing, with an entry / SL / TP plan', short: 'Fib ext', color: '#fbbf24', what: 'levels C + ratio × (B − A) from the last three confirmed swing pivots, with which are reached; and a plan made when C is confirmed: BUY / SELL STOP entry at B, SL at C, TP1 at the 1.0 extension, TP2 at 1.618; recorded in the Forecast Journal (fib-plan-v1) — unproven' },
  { id: 'st-avwap', name: 'Anchored VWAP — from swing high, swing low, day start', short: 'AVWAP', color: '#38bdf8', what: 'tick-volume-weighted average price since each anchor, with a one-deviation band in the table' },
  { id: 'st-wolfe', name: 'Wolfe wave — 5-point wedge, EPA target', short: 'Wolfe', color: '#c084fc', what: 'five alternating pivots in a converging wedge: points 1-5, lines 1-3 / 2-4 / 1-4, entry, SL, TP1, TP2; a four-point wedge reads DEVELOPING' },
  { id: 'st-elliott', name: 'Elliott wave — impulse count and alternative', short: 'Elliott', color: '#34d399', what: 'impulse count 1-5 on confirmed pivots with invalidation and targets, an alternative count, A-B-C after a finished five' },
  { id: 'st-vp', name: 'Volume profile — tick-volume activity by price', short: 'Vol profile', color: '#fb923c', what: 'tick volume by price over the loaded bars: POC, value area high / low, high and low activity nodes' },
  { id: 'st-swing', name: 'Swing setups — candle pattern on a confirmed swing, entry / SL / TP', short: 'Swing setups', color: '#f472b6', what: 'BUY / SELL on the bar that CONFIRMS a swing (5 bars after it) when the swing bar is a hammer, star or engulfing; entry, SL, TP1 = 1R, TP2; recorded in the Forecast Journal (swing-setups-v1)' },
  { id: 'st-zigzag', name: 'ZigZag — HH / HL / LH / LL with a pullback entry zone, SL, TP', short: 'ZigZag', color: '#22d3ee', what: 'swing line through CONFIRMED pivots (highest of 10 bars, then a 2 ATR reversal), labels with their confirmation lag, the live leg dashed as unconfirmed; after a HH from a HL a BUY LIMIT zone at 50-61.8% of the leg (mirror for SELL), SL, TP1, TP2; recorded in the Forecast Journal (zigzag-v2)' },
  { id: 'st-s-trend', name: 'Strategy 1 — Trend pullback 61.8% (daily EMA filter)', short: 'S1 Trend pullback', color: '#a3e635', what: 'zigzag leg with the structure + daily EMA50 vs EMA200 + a broken level at 61.8%: BUY / SELL LIMIT, SL, TP1, TP2; recorded (trend-pullback-v1, 1h / 4h)' },
  { id: 'st-s-asia', name: 'Strategy 2 — Asian range sweep (London)', short: 'S2 Asia sweep', color: '#fbbf24', what: 'London sweeps the 00-06 UTC range and closes back inside: LIMIT at 50% of the sweep candle, SL, TP1 opposite side, TP2 previous day; recorded (asia-sweep-v1, 15m / 1h)' },
  { id: 'st-s-break', name: 'Strategy 3 — Break and retest', short: 'S3 Break-retest', color: '#60a5fa', what: 'a level touched twice, broken with a strong body and RSI: LIMIT at the level, SL 1 ATR, TP1 1.5R, TP2 next swing; recorded (break-retest-v1, 1h / 4h)' },
  { id: 'st-s-range', name: 'Strategy 4 — Range mean reversion (VWAP ±2 SD, RSI, 4h ADX)', short: 'S4 Range revert', color: '#f97316', what: 'quiet 4h market, rejection of the weekly anchored VWAP ±2 SD band with RSI extreme: entry at close, SL, TP1 the VWAP, TP2 the opposite 1 SD; recorded (range-revert-v1, 1h)' },
  { id: 'st-s-smc', name: 'Strategy 5 — Smart Money order block (BOS pullback)', short: 'S5 Smart Money', color: '#c084fc', what: 'a bar closes beyond a swing WITH the structure (a BOS; a CHoCH makes no plan): LIMIT at the order block, SL 0.5 ATR beyond it, TP1 the broken level, TP2 127.2% of the leg; the terminal\'s own rule, NOT PROVEN; recorded (smc-ob-v1, 15m / 1h), Telegram on 1h only' },
  { id: 'st-s-index', name: 'Strategy 6 — US index open (US100 / US30 / US500 only)', short: 'S6 US index', color: '#f43f5e', what: 'the 09:30-10:00 New York range: a 15m bar CLOSES outside it with the 1h trend, a later bar retests the edge and holds, and a second index agrees: entry at that close, SL beyond the far side of the range, TP1 1R, TP2 the previous day or 2R; at most one call per index per day; the terminal\'s own rule, NOT PROVEN; recorded (us-index-open-v1, 15m), Telegram on each live call' },
  { id: 'st-s-smc2', name: 'Strategy 5 v2 — Smart Money order block, entered only after rejection + confirmation', short: 'S5 v2 Smart Money', color: '#e879f9', what: 'the same order block as Strategy 5, but a TOUCH ALONE IS NEVER AN ENTRY: price trades into the block, a rejection candle forms in it (wick of 35% of its range, closing away from the block), and within 2 bars a bar CLOSES beyond that candle — only then an entry, at that close. SL beyond the invalidation level, TP1 = 1.6 times the risk. The terminal\'s own rule, NOT PROVEN; recorded beside Strategy 5 (smc-ob-v2, 15m / 1h) so the journal can compare them; Telegram as Strategy 5' },
  { id: 'st-s-sweep', name: 'Strategy 7 — Sweep + iFVG (US100 / US30 / US500, NY 09:30-11:00)', short: 'S7 Sweep + iFVG', color: '#14b8a6', what: 'between 09:30 and 11:00 New York a bar SWEEPS a resting level (a swing or equal high / low, the previous day\'s high / low, ONH / ONL): a wick beyond it, a close back — a close beyond is a break and makes no setup. Then, within 10 bars, a bar CLOSES through the fair value gap of the leg that ran into the sweep (the inverted FVG): entry at that close, SL just beyond the iFVG (not beyond the sweep), TP1 the nearest resting level on the other side or 50% of the range, TP2 the next level or 2R; no call under 1.3R; at most two calls per index per day. The 1h trend and the other two indices are recorded, never a condition. The terminal\'s own rule from two chosen screenshots, NOT PROVEN; recorded (sweep-ifvg-v1, 1m / 5m), Telegram on each live call' },
  { id: 'st-onh', name: 'ONH / ONL — overnight high and low (16:00 to 09:30 New York, shown in UTC)', short: 'ONH / ONL', color: '#a78bfa', what: 'the highest high and the lowest low of the closed 15m bars between the US cash close (16:00 New York) and the US cash open (09:30 New York), summer / winter time followed, every time shown in UTC. While the session runs the range is NOT COMPLETE ("so far"); afterwards a wick beyond a level sweeps it and a close beyond it breaks it. A level, not a signal: recorded nowhere, an input to nothing. Not the Asian high / low, which keep their own name' },
];
/** Strategy 6 has its own heading in the indicator menu (16 Dec 2026: it sat at the end of a list longer than the window and was not found). */
export const US_INDEX_ID: PatternId = 'st-s-index';
/** Strategy 7 (19 Dec 2026) is for the same three indices and sits under the same heading. */
export const US_INDEX_IDS: PatternId[] = ['st-s-index', 'st-s-sweep'];
export const STRATEGY_OF: Record<string, string> = { 'st-s-trend': 'trend-pullback', 'st-s-asia': 'asia-sweep', 'st-s-break': 'break-retest', 'st-s-range': 'range-revert', 'st-s-smc': 'smc-ob', 'st-s-index': 'us-index-open', 'st-s-smc2': 'smc-ob-confirm', 'st-s-sweep': 'sweep-ifvg' };
/** ONH / ONL (overnight-v1) is a pair of levels, not a strategy: it has no plan, no record and no Telegram line. */
export const OVERNIGHT_ID: PatternId = 'st-onh';
// PLAN LINES — the line's COLOUR says the LEVEL and is the same in every study (Shyam, 2026-12-01: "the same colour
// combination"): entry white, stop loss red, take profit green. WHICH STUDY drew the line is said by the small tag its label
// starts with — the study's short name on the study's own colour, the colour beside its name in the menu and the legend.
// They stay apart from SignalMesh's own Entry / SL / TP (ChartPanel COLORS: sky-blue / rose / violet, full-width price lines of
// width 2 with a label on the price axis): a study's line is dashed, thinner, ends at the plan's expiry, carries the tag and
// the word "hypothetical", and neither its white entry nor its green target is a SignalMesh colour. Display only.
// The painter writes every colour as `rgba(${color},alpha)`, so a shape's colour is an "r,g,b" triplet, never a hex string: a hex
// there is not a colour at all, the canvas silently keeps the colour of whatever was drawn before, and the label's text keeps the
// label's own background (dark on dark). That is what the plan lines did when they were first given the studies' hex colours.
export const rgbOf = (hex: string) => { const m = /^#([0-9a-f]{6})$/i.exec(hex); const n = m ? parseInt(m[1], 16) : 0xe2e8f0; return `${n >> 16},${(n >> 8) & 255},${n & 255}`; };
export type PlanLevel = 'entry' | 'SL' | 'TP1' | 'TP2';
export const PLAN_HEX = { entry: '#f1f5f9', sl: '#f87171', tp: '#4ade80' };
export const PLAN_COLOR: Record<PlanLevel, string> = { entry: rgbOf(PLAN_HEX.entry), SL: rgbOf(PLAN_HEX.sl), TP1: rgbOf(PLAN_HEX.tp), TP2: rgbOf(PLAN_HEX.tp) };
export const PLAN_STYLE: Record<PlanLevel, { dash: number[]; width: number }> = { entry: { dash: [6, 3], width: 1.6 }, SL: { dash: [2, 3], width: 1.4 }, TP1: { dash: [10, 4], width: 1.4 }, TP2: { dash: [10, 4], width: 1.4 } };
export const PLAN_LEVELS = [{ name: 'entry', hex: PLAN_HEX.entry }, { name: 'stop loss', hex: PLAN_HEX.sl }, { name: 'take profit', hex: PLAN_HEX.tp }];
// plan-live-v1 (Shyam, 22 Dec 2026: "entry should write waiting, tp1 write reach so i can understand it is live"). The word a study
// plan's TP1 line carries. It is read from the plan's OWN status — the adapter's score of CLOSED bars, the same words the entry line and
// the journal print — and never from the live price: a price above TP1 is not "reached" for a plan whose entry never filled. The entry
// line already carries the status itself ("WAITING FOR ENTRY", "ENTERED · open", "TP1 HIT · open for TP2"). Display only.
export const PLAN_REACHED = '✓ REACHED';
export const PLAN_NOT_YET = 'not reached yet';
// A swing setup ENTERS at the close of the bar that made it (swing-setups-v1, entry_mode at_close), and its adapter status for "in the
// trade, nothing hit yet" is the bare word OPEN. On the chart that word is spelled out; every other status is printed as it is.
export const SWING_ENTERED = 'ENTERED at its bar close · open';
export const swingLive = (status: string | null | undefined): string => (String(status ?? '') === 'OPEN' ? SWING_ENTERED : String(status ?? ''));
export function planLive(name: string, status: string | null | undefined): string {
  if (name !== 'TP1') return '';
  const s = String(status ?? '').toUpperCase();
  if (s.includes('TP1 HIT')) return ` · ${PLAN_REACHED}`;
  return s.startsWith('ENTERED') ? ` · ${PLAN_NOT_YET}` : '';      // waiting, expired, not valid, unknown, or a word that does not say ("OPEN"): nothing is said
}

export const PLAN_LEGEND = 'study plans (hypothetical): entry white · stop loss red · take profit green — the same in every study · the tag in front of a label names the study, in its own colour · dashed and thinner than SignalMesh\'s own Entry / SL / TP';
/** The tag a study's label starts with: its short name, on its own colour. */
export const studyTag = (id: string) => { const st = PATTERN_STUDIES.find((x) => x.id === id); return { tag: st?.short ?? id, tagColor: rgbOf(st?.color ?? '#e2e8f0') }; };
// A Wolfe wave is known only when point 5 is a confirmed pivot, ten bars after it. By then price can already be beyond the first
// target (or the stop): the journal refuses such an entry, and the chart says so instead of showing it as a plan like any other.
export const WOLFE_GONE = 'price was already past the target or the stop when point 5 was confirmed — not recorded';
export const PATTERN_IDS = PATTERN_STUDIES.map((s) => s.id) as string[];
export const PATTERN_NOTE = 'terminal studies · display only · from stored CLOSED candles of the chart timeframe · not SignalMesh engine output · confirmed Wolfe and valid Elliott setups and the Fibonacci entry / SL / TP plan are recorded in the Forecast Journal; anchored VWAP, the volume profile and the Fibonacci levels themselves are context only · levels are HYPOTHETICAL ANALYSIS LEVELS · volume = MT5 tick volume';

// ---- adapter payload (pattern-studies-v1)
export interface Pt { name: string; kind: 'H' | 'L'; price: number; time: number }
// fib-plan-v1 (fibplan.py): the entry / SL / TP plan of one A-B-C, appended to the `fib` block. `passed` = price had already traded
// through B when C was confirmed: shown faded with its status, never recorded. `recordable` = the journal records it.
export interface FibPlan { side: 'LONG' | 'SHORT'; word: string; name: string; entry: number; sl: number; tp1: number; tp2: number; rr1: number | null; rr2: number | null;
  a: { price: number; time: number }; b: { price: number; time: number }; c: { price: number; time: number }; made_bar: number; confirmed_at: number; expires_time: number; lag_bars: number;
  horizon_bars: number; passed: boolean; settled: boolean; recordable: boolean; status: string; done: boolean; events: { event: string; bar: number; price: number }[] }
export interface FibData { state: string; note?: string; direction?: 'UP' | 'DOWN'; a?: Pt; b?: Pt; c?: Pt; leg?: number; retrace_pct?: number | null; made_bar?: number; confirmed_at?: number;
  levels?: { ratio: number; price: number; reached: boolean }[]; status?: string; invalidation?: number; invalidated_bar?: number | null; next_level?: { ratio: number; price: number } | null; rule?: string;
  plans?: FibPlan[]; method_version?: string; plan_module?: string; plan_recorded_on?: string[]; plan_recorded_here?: boolean; plan_note?: string; plan_horizon_bars?: number }
/** Which Fibonacci plan gets its four lines: the newest one not finished; else the newest plan of all when its entry had already passed (faded, said). */
export const fibPlanShown = (plans: FibPlan[] | undefined): { plan: FibPlan | null; gone: boolean } => {
  const P = plans ?? []; const open = [...P].reverse().find((x) => !x.done) ?? null;
  if (open) return { plan: open, gone: false };
  const last = P.length ? P[P.length - 1] : null;
  return last && last.passed ? { plan: last, gone: true } : { plan: null, gone: false };
};
export interface AvwapAnchor { id: string; name: string; anchor_time: number; anchor_price: number; bars: number; value: number; sd: number | null; upper: number; lower: number; side: string; distance: number; distance_atr: number | null; points: { t: number; v: number }[] }
export interface AvwapData { state: string; note?: string; anchors: AvwapAnchor[]; last?: number; reading?: string; volume_kind?: string }
export interface WolfePattern { direction: string; side: string; points: Pt[]; entry: number; sl: number; tp1: number; tp2: number; epa: number; invalidation: number; rr1: number | null; rr2: number | null;
  apex_time: number; expires_time: number; line_13_at_apex?: number; line_24_at_apex?: number; zone_5: number[]; made_bar: number; confirmed_at: number; status: string; status_bar: number; done: boolean; level_label: string; lag_bars?: number; entry_in_order?: boolean }
export interface WolfeDeveloping { direction: string; status: string; points: Pt[]; line_13_now: number; point_5_limit: number; waiting_for: string }
export interface WolfeData { state: string; note?: string; pattern: WolfePattern | null; developing: WolfeDeveloping | null; last_finished: WolfePattern | null; log: WolfePattern[] }
export interface ElliottCount { direction: string; dir: number; wave: number; text: string; invalidation: number; break_level: number; target_1: number; target_2: number; target_1_name: string; target_2_name: string;
  ratios: Record<string, number>; rules_met: string; points: Pt[]; level_label: string; made_bar?: number; confirmation?: string; pivots_status?: string; count_status?: string; setup_status?: string; setup?: string }
export interface ElliottData { state: string; note?: string; count: ElliottCount | null; alternative: ElliottCount | null; abc: Pt[]; log: { event: string; bar: number; text: string }[] }
export interface VpData { state: string; note?: string; rows: { low: number; high: number; volume: number; pct_of_max: number; in_value_area: boolean; poc: boolean }[]; poc?: number; vah?: number; val?: number;
  value_area_pct?: number; total_tick_volume?: number; hvn?: number[]; lvn?: number[]; from_time?: number; to_time?: number; bars?: number; last?: number; position?: string; reading?: string; volume_kind?: string }
export interface SwingSetup { side: 'LONG' | 'SHORT'; signal_word: 'BUY' | 'SELL'; swing: string; pattern: string; name: string; with_structure: boolean; swing_price: number; swing_time: number;
  made_bar: number; confirmed_at: number; lag_bars: number; entry: number; sl: number; tp1: number; tp2: number; tp2_rule: string; rr2: number; expires_time: number; recordable: boolean;
  status: string; done: boolean; events: { event: string; bar: number; price: number }[] }
export interface SwingData { state: string; note: string; method_version: string; methodology: Record<string, string>; recorded_here: boolean; recorded_on: string[]; setups: SwingSetup[]; skipped: number }
export interface ZzPivot { kind: 'H' | 'L'; label: string; price: number; time: number; confirmed_bar: number; confirmed_at: number; lag_bars: number }
export interface ZzPlan { side: 'LONG' | 'SHORT'; word: string; name: string; after: string; leg_from: number; leg_to: number; made_bar: number; lag_bars: number; zone_low: number; zone_high: number;
  sl: number; tp1: number; tp2: number; rr1_mid: number | null; rr2_mid: number | null; status: string; done: boolean; expires_time: number }
export interface ZigZagData { state: string; note: string; method_version: string; methodology: Record<string, string>; recorded_here: boolean; params: { reversal_atr: number; depth: number; zone: number[] };
  pivots: ZzPivot[]; live_leg: { from_time: number; from_price: number; to_time: number; to_price: number; direction: string; status: string } | null; plans: ZzPlan[]; structure: string | null }
export interface StratPlan { side: 'LONG' | 'SHORT'; word: string; name: string; made_bar: number; made_price: number; entry_mode: string; zone_low: number; zone_high: number;
  sl: number; tp1: number; tp2: number; horizon_bars: number; recordable: boolean; status: string; done: boolean; expires_time: number }
export interface StratData { id: string; title: string; method_version: string; module: string; rule: string; deviations: string; indicators: string; recorded_here: boolean; recorded_on: string[];
  state: string; note: string; plans: StratPlan[];
  /** only a study that explains itself: one sentence per session (us-index-open) or per order block (smc-ob-v2) — what happened, or what was missing */
  days?: { day: string; result: string }[];
  /** what the sentences are about, in the study's own words; absent = New York sessions (us-index-open) */
  days_label?: string }
/** overnight-v1: ONH / ONL of the running or last overnight session, from closed 15m bars. Times are unix seconds (UTC); *_utc are the same as text. */
export interface OvernightLevel { name: 'ONH' | 'ONL'; level: number; time: number; time_utc: string; status: 'forming' | 'unswept' | 'swept' | 'broken'; status_at: number | null; status_at_utc: string | null }
export interface OvernightData { version: string; state: string; note: string; rule: string; times_are: string; session_clock: string; start: number; end: number; start_utc: string; end_utc: string; as_of: string;
  complete: boolean; bars: number; first_bar_utc?: string; last_bar_close_utc?: string; levels: OvernightLevel[] }
export interface PatternData {
  symbol: string; tf: string; state: string; note: string; kind: string; method_version: string; methodology: Record<string, string>; level_label: string; recorded: Record<string, boolean>; recorded_note: string; journal?: { module: string; method_version?: string; timeframe: string; origin: string; recorded: number; open: number; finished: number; tp1: number; tp2: number; tp1_rate_pct: number | null; tp2_rate_pct: number | null; r_avg: number | null; r_n: number; sample: string }[]; journal_timeframes?: string[]; freshness?: { state: string; age_min: number | null; limit_min: number | null; note: string; newest_bar: string };
  source: string; bars_used: number; calculated_at: string; through_close_utc: string | null; atr: number | null; last_close?: number; decimals: number;
  fib: FibData | null; avwap: AvwapData | null; wolfe: WolfeData | null; elliott: ElliottData | null; vp: VpData | null; swing?: SwingData | null; zigzag?: ZigZagData | null; strategies?: Record<string, StratData> | null; overnight?: OvernightData | null;
}

// ---- what gets painted
export type PShape =
  | { k: 'seg'; study: string; t0: number; p0: number; t1: number | null; p1: number; color: string; width?: number; dash?: number[]; label?: string; faded?: boolean; keep?: 'above' | 'below'; tag?: string; tagColor?: string; level?: PlanLevel | 'target' | 'invalid' }   // t1 null = to the right edge; tag = the study's name on its own colour, before the label
  | { k: 'path'; study: string; pts: { t: number; p: number }[]; color: string; width?: number; dash?: number[]; label?: string; faded?: boolean }
  | { k: 'mark'; study: string; t: number; p: number; text: string; color: string; above: boolean; faded?: boolean }
  | { k: 'hbar'; study: string; lo: number; hi: number; frac: number; color: string; alpha: number };
const C = { fib: '251,191,36', grey: '148,163,184', red: '248,113,113', green: '74,222,128', blue: '56,189,248', purple: '192,132,252', em: '52,211,153', orange: '251,146,60', white: '226,232,240' };
const AV_COL: Record<string, string> = { 'swing-high': C.red, 'swing-low': C.green, day: C.blue };
const f = (v: number, d: number) => v.toFixed(d);
export type PatternCounts = Record<PatternId, number>;
export const NO_COUNTS: PatternCounts = { 'st-fib': 0, 'st-avwap': 0, 'st-wolfe': 0, 'st-elliott': 0, 'st-vp': 0, 'st-swing': 0, 'st-zigzag': 0, 'st-s-trend': 0, 'st-s-asia': 0, 'st-s-break': 0, 'st-s-range': 0, 'st-s-smc': 0, 'st-s-index': 0, 'st-s-smc2': 0, 'st-s-sweep': 0, 'st-onh': 0 };

// VALID ONLY (Shyam, 6 Dec 2026: "all indicator should show until valid, if not valid then disappear"): with
// `finished: false` a plan that is over (target, stop, expired, invalidated, entry already passed) draws NOTHING on the chart —
// no faded lines, no small result mark. Nothing is deleted: every finished plan stays in the study's table and in the Forecast
// Journal, loser and winner alike. `finished: true` (the old picture, and this function's default) also draws them, faded.
export const FINISHED_KEY = 'smt.studies.finished';
export const FINISHED_LABEL = 'also show finished plans (faded) — off: a plan leaves the chart when it is over; it stays in the table and the journal';
export const loadFinished = () => { try { return localStorage.getItem(FINISHED_KEY) === '1'; } catch { return false; } };
export const saveFinished = (v: boolean) => { try { localStorage.setItem(FINISHED_KEY, v ? '1' : '0'); } catch { /* private window */ } };

export function buildPatternShapes(on: (id: PatternId) => boolean, d: PatternData | null, opts: { finished?: boolean } = {}): { shapes: PShape[]; counts: PatternCounts } {
  const past = opts.finished !== false;
  const shapes: PShape[] = []; const counts = { ...NO_COUNTS };
  const add = (s: PShape) => { shapes.push(s); counts[s.study as PatternId]++; };
  if (!d || d.state !== 'OK') return { shapes, counts };
  const dp = d.decimals;
  const poly = (study: PatternId, pts: Pt[], color: string, o: { dash?: number[]; faded?: boolean; width?: number; wrap?: (n: string) => string } = {}) => {
    add({ k: 'path', study, pts: pts.map((p) => ({ t: p.time, p: p.price })), color, width: o.width ?? 1.6, dash: o.dash, faded: o.faded });
    for (const p of pts) add({ k: 'mark', study, t: p.time, p: p.price, text: o.wrap ? o.wrap(p.name) : p.name, color, above: p.kind === 'H', faded: o.faded });
  };

  // one entry / SL / TP line of a study's plan: the level's colour and dash, the study's tag
  const plan = (study: PatternId, level: PlanLevel, t0: number, t1: number | null, v: number, label: string | undefined, faded?: boolean) =>
    add({ k: 'seg', study, t0, p0: v, t1, p1: v, color: PLAN_COLOR[level], ...PLAN_STYLE[level], faded, label, level, ...(label ? studyTag(study) : {}) });
  const vp = d.vp;
  if (on('st-vp') && vp && vp.state === 'OK') {
    for (const r of vp.rows) if (r.volume > 0) add({ k: 'hbar', study: 'st-vp', lo: r.low, hi: r.high, frac: r.pct_of_max / 100, color: r.poc ? C.orange : r.in_value_area ? C.blue : C.grey, alpha: r.poc ? 0.55 : r.in_value_area ? 0.26 : 0.14 });
    add({ k: 'seg', study: 'st-vp', t0: vp.from_time!, p0: vp.poc!, t1: null, p1: vp.poc!, color: C.orange, width: 1.4, label: `POC ${f(vp.poc!, dp)} · tick-volume` });
    add({ k: 'seg', study: 'st-vp', t0: vp.from_time!, p0: vp.vah!, t1: null, p1: vp.vah!, color: C.blue, dash: [5, 4], label: `VAH ${f(vp.vah!, dp)}` });
    add({ k: 'seg', study: 'st-vp', t0: vp.from_time!, p0: vp.val!, t1: null, p1: vp.val!, color: C.blue, dash: [5, 4], label: `VAL ${f(vp.val!, dp)}` });
  }
  const av = d.avwap;
  if (on('st-avwap') && av && av.state === 'OK') {
    for (const a of av.anchors) {
      const col = AV_COL[a.id] ?? C.blue;
      add({ k: 'path', study: 'st-avwap', pts: a.points.map((p) => ({ t: p.t, p: p.v })), color: col, width: 1.8, label: `AVWAP ${a.id === 'day' ? 'day' : a.id === 'swing-high' ? 'from high' : 'from low'} ${f(a.value, dp)}` });
      add({ k: 'mark', study: 'st-avwap', t: a.anchor_time, p: a.anchor_price, text: '⚓', color: col, above: a.id === 'swing-high' });
    }
  }
  const fb = d.fib;
  if (on('st-fib') && fb && fb.state === 'OK' && fb.a && fb.b && fb.c && (past || fb.status !== 'INVALIDATED')) {
    const dead = fb.status === 'INVALIDATED';
    poly('st-fib', [fb.a, fb.b, fb.c], C.grey, { dash: [4, 3], faded: dead, width: 1.2 });
    // a Fibonacci extension level is a TARGET: take-profit green in every study; reached = dotted and faded. C is where the set dies: stop red
    for (const lv of fb.levels ?? []) add({ k: 'seg', study: 'st-fib', t0: fb.c.time, p0: lv.price, t1: null, p1: lv.price, color: PLAN_COLOR.TP1, width: lv.ratio === 1 || lv.ratio === 1.618 ? 1.5 : 1, dash: lv.reached ? [2, 4] : undefined, faded: lv.reached || dead,
      level: 'target', ...studyTag('st-fib'), label: `FIB ${lv.ratio} · ${f(lv.price, dp)}${lv.reached ? ' ✓ reached' : ''}` });
    add({ k: 'seg', study: 'st-fib', t0: fb.c.time, p0: fb.invalidation!, t1: null, p1: fb.invalidation!, color: PLAN_COLOR.SL, dash: PLAN_STYLE.SL.dash, faded: dead, level: 'invalid', ...studyTag('st-fib'),
      label: `${dead ? 'INVALIDATED' : 'invalid on a close beyond'} C ${f(fb.invalidation!, dp)}` });
  }
  if (on('st-fib') && fb && fb.plans?.length) {
    // fib-plan-v1: every plan in the loaded bars is one small faded mark on the bar that MADE it (the bar that confirmed C), with its
    // outcome; the newest one not finished gets its entry / SL / TP lines up to its expiry. A plan whose entry had already passed when
    // C was confirmed is drawn faded and says so — it is never recorded.
    const { plan: shown, gone } = fibPlanShown(fb.plans);
    if (past) for (const x of fb.plans) if (x !== shown) add({ k: 'mark', study: 'st-fib', t: x.made_bar, p: x.entry, text: `${x.word} · ${x.status}`, color: x.side === 'LONG' ? C.green : C.red, above: x.side === 'LONG', faded: true });
    if (shown && (past || !gone)) for (const [name, v] of [['entry', shown.entry], ['SL', shown.sl], ['TP1', shown.tp1], ['TP2', shown.tp2]] as const)
      plan('st-fib', name, shown.made_bar, shown.expires_time, v, `${name === 'entry' ? `${shown.word} entry` : name} ${f(v, dp)} · hypothetical${name === 'entry' ? ` · ${shown.status}` : planLive(name, shown.status)}`, gone);
  }
  const w = d.wolfe;
  if (on('st-wolfe') && w) {
    const p0 = w.pattern ?? (w.developing ? null : w.last_finished);
    const p = p0 && (past || !p0.done) ? p0 : null;
    if (p) {
      const faded = p.done; const q = p.points; const bull = p.direction === 'BULLISH';
      const at = (a: Pt, b: Pt, t: number) => a.price + (b.price - a.price) * (t - a.time) / (b.time - a.time);
      poly('st-wolfe', q, C.purple, { faded, width: 1.8 });
      add({ k: 'seg', study: 'st-wolfe', t0: q[0].time, p0: q[0].price, t1: p.apex_time, p1: p.line_13_at_apex ?? at(q[0], q[2], p.apex_time), color: C.purple, dash: [5, 3], faded, label: 'line 1-3' });
      add({ k: 'seg', study: 'st-wolfe', t0: q[1].time, p0: q[1].price, t1: p.apex_time, p1: p.line_24_at_apex ?? at(q[1], q[3], p.apex_time), color: C.purple, dash: [5, 3], faded, label: 'line 2-4' });
      add({ k: 'seg', study: 'st-wolfe', t0: q[0].time, p0: q[0].price, t1: p.apex_time, p1: p.epa, color: PLAN_COLOR.TP2, dash: [2, 3], faded, level: 'target', label: `target line 1-4 → EPA ${f(p.epa, dp)}` });
      for (const [name, v] of [['entry', p.entry], ['SL', p.sl], ['TP1', p.tp1], ['TP2', p.tp2]] as const)
        plan('st-wolfe', name, p.made_bar, p.expires_time, v, `${bull ? 'BUY' : 'SELL'} ${name} ${f(v, dp)} · hypothetical${name === 'entry' ? ` · ${p.status}${p.entry_in_order === false ? ` · ${WOLFE_GONE}` : ''}` : planLive(name, p.status)}`, faded);
    } else if (w.developing) {
      const q = w.developing.points;
      poly('st-wolfe', q, C.purple, { dash: [3, 4], faded: true, width: 1.4, wrap: (n) => `${n}?` });
      add({ k: 'seg', study: 'st-wolfe', t0: q[3].time, p0: w.developing.point_5_limit, t1: null, p1: w.developing.point_5_limit, color: C.purple, dash: [2, 4], faded: true,
        label: `Wolfe DEVELOPING (4 of 5, not confirmed) · point 5 ${w.developing.direction === 'BULLISH' ? 'at or below' : 'at or above'} ${f(w.developing.point_5_limit, dp)}` });
    }
  }
  const e = d.elliott;
  if (on('st-elliott') && e && e.state === 'OK' && e.count) {
    const c = e.count; const lastT = c.points[c.points.length - 1].time;
    if (e.alternative) poly('st-elliott', e.alternative.points, C.grey, { dash: [3, 4], faded: true, width: 1.2, wrap: (n) => `alt ${n}` });
    poly('st-elliott', c.points, C.em, { width: 1.8, wrap: (n) => (n === '0' ? '0' : `(${n})`) });
    if (e.abc.length) poly('st-elliott', [c.points[c.points.length - 1], ...e.abc].map((p, i) => (i === 0 ? { ...p, name: '' } : p)), C.orange, { dash: [4, 3], width: 1.4 });
    // the invalidation is stop-like and the two targets are targets: the same red and green as every study's SL and TP, with the Elliott tag
    add({ k: 'seg', study: 'st-elliott', t0: lastT, p0: c.invalidation, t1: null, p1: c.invalidation, color: PLAN_COLOR.SL, dash: PLAN_STYLE.SL.dash, level: 'invalid', ...studyTag('st-elliott'),
      label: `${c.wave === 6 ? 'wave-5 end' : 'invalid beyond'} ${f(c.invalidation, dp)} · hypothetical` });
    for (const [name, v] of [[c.target_1_name, c.target_1], [c.target_2_name, c.target_2]] as const)
      add({ k: 'seg', study: 'st-elliott', t0: lastT, p0: v, t1: null, p1: v, color: PLAN_COLOR.TP1, dash: PLAN_STYLE.TP1.dash, level: 'target', ...studyTag('st-elliott'), label: `target ${name} ${f(v, dp)} · hypothetical` });
  }
  const sw = d.swing;
  if (on('st-swing') && sw && sw.state === 'OK') {
    // every setup in the loaded bars is marked on the bar that CONFIRMED it (never on the swing bar: that would be hindsight);
    // the newest still-open one also gets its entry / SL / TP lines up to its expiry
    const open = [...sw.setups].reverse().find((x) => !x.done) ?? null;
    for (const x of sw.setups) {
      if (!past && x.done) continue;
      const buy = x.side === 'LONG'; const col = buy ? C.green : C.red;
      add({ k: 'mark', study: 'st-swing', t: x.made_bar, p: x.swing_price, text: `${x.signal_word} ${x.swing}${x.done ? ` · ${x.status}` : ''}`, color: col, above: !buy, faded: x.done });
    }
    if (open) {
      for (const [name, v] of [['entry', open.entry], ['SL', open.sl], ['TP1', open.tp1], ['TP2', open.tp2]] as const)
        plan('st-swing', name, open.made_bar, open.expires_time, v, `${open.signal_word} ${name} ${f(v, dp)} · hypothetical${name === 'entry' ? ` · ${swingLive(open.status)}` : planLive(name, swingLive(open.status))}`);
    }
  }
  const zz = d.zigzag;
  if (on('st-zigzag') && zz && zz.state === 'OK') {
    // confirmed legs solid, each pivot labelled with how many bars later it was confirmed; the live leg dashed and named unconfirmed
    const P = zz.pivots;
    for (let i = 1; i < P.length; i++)
      add({ k: 'seg', study: 'st-zigzag', t0: P[i - 1].time, p0: P[i - 1].price, t1: P[i].time, p1: P[i].price, color: P[i].price >= P[i - 1].price ? C.green : C.red, width: 2 });
    for (const p of P) add({ k: 'mark', study: 'st-zigzag', t: p.time, p: p.price, text: `${p.label} +${p.lag_bars}`, color: p.kind === 'H' ? C.red : C.green, above: p.kind === 'H' });
    const lv = zz.live_leg;
    if (lv) add({ k: 'seg', study: 'st-zigzag', t0: lv.from_time, p0: lv.from_price, t1: lv.to_time, p1: lv.to_price, color: C.grey, width: 1.6, dash: [5, 4], label: 'unconfirmed — can move' });
    const open = [...zz.plans].reverse().find((x) => !x.done) ?? null;
    if (past) for (const x of zz.plans) if (x !== open) add({ k: 'mark', study: 'st-zigzag', t: x.made_bar, p: x.side === 'LONG' ? x.zone_high : x.zone_low, text: `${x.word} · ${x.status}`, color: x.side === 'LONG' ? C.green : C.red, above: x.side !== 'LONG', faded: true });
    if (open) {
      plan('st-zigzag', 'entry', open.made_bar, open.expires_time, open.zone_high, `BEST ${open.side === 'LONG' ? 'BUY' : 'SELL'} ZONE ${f(open.zone_low, dp)}–${f(open.zone_high, dp)} · ${open.status} · hypothetical`);
      plan('st-zigzag', 'entry', open.made_bar, open.expires_time, open.zone_low, undefined);
      for (const [name, v] of [['SL', open.sl], ['TP1', open.tp1], ['TP2', open.tp2]] as const)
        plan('st-zigzag', name, open.made_bar, open.expires_time, v, `${name} ${f(v, dp)} · hypothetical${planLive(name, open.status)}`);
    }
  }
  for (const [pid, sid] of Object.entries(STRATEGY_OF) as [PatternId, string][]) {
    const sd = d.strategies?.[sid];
    if (!on(pid) || !sd || sd.state !== 'OK') continue;
    // every setup marked on the bar that made it; the newest one not yet finished gets its entry / SL / TP lines up to its expiry
    const open = [...sd.plans].reverse().find((x) => !x.done) ?? null;
    if (past) for (const x of sd.plans) if (x !== open) add({ k: 'mark', study: pid, t: x.made_bar, p: x.side === 'LONG' ? x.zone_low : x.zone_high, text: `${x.side === 'LONG' ? 'BUY' : 'SELL'} · ${x.status}`, color: x.side === 'LONG' ? C.green : C.red, above: x.side !== 'LONG', faded: true });
    if (open) {
      plan(pid, 'entry', open.made_bar, open.expires_time, open.zone_high, `${open.word} ${open.zone_low === open.zone_high ? f(open.zone_low, dp) : `${f(open.zone_low, dp)}–${f(open.zone_high, dp)}`} · ${open.status} · hypothetical`);
      if (open.zone_low !== open.zone_high) plan(pid, 'entry', open.made_bar, open.expires_time, open.zone_low, undefined);
      for (const [name, v] of [['SL', open.sl], ['TP1', open.tp1], ['TP2', open.tp2]] as const)
        plan(pid, name, open.made_bar, open.expires_time, v, `${name} ${f(v, dp)} · hypothetical${planLive(name, open.status)}`);
    }
  }
  // ONH / ONL: two levels from the start of the overnight session to the right edge — the high solid, the low dashed, the price in the label.
  // "so far" while the session runs; a swept or broken level fades and says so. A level, never a signal.
  const ov = d.overnight;
  if (on(OVERNIGHT_ID) && ov && ov.state === 'OK') for (const l of ov.levels) {
    const gone = l.status === 'swept' || l.status === 'broken';
    add({ k: 'seg', study: OVERNIGHT_ID, t0: ov.start, p0: l.level, t1: null, p1: l.level, color: OVERNIGHT_COLOR, width: 1.6, dash: l.name === 'ONL' ? [6, 4] : undefined, faded: gone, keep: l.name === 'ONL' ? 'below' : 'above',
      label: overnightLabel(l, ov.complete, dp) });
  }
  return { shapes, counts };
}
const OVERNIGHT_COLOR = '167,139,250';
/** "ONH · 42.78" and what is true of it now: so far (the session still runs), swept by a wick, or broken by a close. */
export const overnightLabel = (l: OvernightLevel, complete: boolean, dp: number) =>
  `${l.name} · ${f(l.level, dp)}${!complete ? ' · so far' : l.status === 'swept' ? ' · SWEPT (wick)' : l.status === 'broken' ? ' · broken (close)' : ''}`;

/** Paints the pattern studies over the candles. Coordinates are resolved at draw time, so zoom and scroll follow. */
export class PatternPrimitive implements ISeriesPrimitive<Time> {
  private p: SeriesAttachedParameter<Time> | null = null;
  private shapes: PShape[] = [];
  private times: number[] = [];
  private step = 900;
  private views: IPrimitivePaneView[] = [
    { zOrder: () => 'bottom', renderer: (): IPrimitivePaneRenderer => ({ draw: (t) => this.draw(t, true) }) },
    { zOrder: () => 'top', renderer: (): IPrimitivePaneRenderer => ({ draw: (t) => this.draw(t, false) }) },
  ];
  attached(p: SeriesAttachedParameter<Time>) { this.p = p; }
  detached() { this.p = null; }
  paneViews() { return this.views; }
  updateAllViews() { /* coordinates are computed in draw() */ }
  set(shapes: PShape[], times: number[], stepSec: number) { this.shapes = shapes; this.times = times; this.step = stepSec; this.p?.requestUpdate(); }

  private x(t: number): number | null {
    const ts = this.times; const p = this.p; if (!p || !ts.length) return null;
    let idx: number;
    if (t <= ts[0]) idx = (t - ts[0]) / this.step;
    else if (t >= ts[ts.length - 1]) idx = ts.length - 1 + (t - ts[ts.length - 1]) / this.step;
    else { let lo = 0, hi = ts.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (ts[m] < t) lo = m + 1; else hi = m; } idx = lo; }
    return p.chart.timeScale().logicalToCoordinate(idx as Logical);
  }

  desk: LabelDesk | null = null;      // label-desk-v1 — set by the chart; null = this layer's own list
  repaint() { this.p?.requestUpdate(); }

  private draw(target: Parameters<IPrimitivePaneRenderer['draw']>[0], back: boolean) {
    const p = this.p; if (!p || !this.shapes.length) return;
    target.useMediaCoordinateSpace(({ context: ctx, mediaSize }) => {
      const W = mediaSize.width, H = mediaSize.height;
      const y = (v: number) => p.series.priceToCoordinate(v);
      const desk = this.desk?.on ? this.desk : null;      // label-desk-v1: the whole chart's list instead of this layer's own
      const placed: [number, number, number, number][] = desk ? desk.frame(ctx, W, H) : [];
      // a label; with `tag`, it starts with the study's name on the study's own colour (dark text), then the label in the line's colour
      // `keep`: the label of a level line that must never be dropped (ONH / ONL). It starts where its line starts, above or below it. Where
      // that place is taken it slides RIGHT along its own line — a horizontal level is the same price everywhere on it — to the first free
      // place; with none free it is drawn where it was.
      const text = (label: string, x: number, yy: number, color: string, faded?: boolean, force?: boolean, tag?: string, tagColor?: string, keep?: boolean, must?: boolean, slide?: boolean) => {
        ctx.font = '10px ui-monospace, Menlo, monospace';
        const tw = tag ? ctx.measureText(tag).width + 8 : 0;
        const w = ctx.measureText(label).width + 8 + tw; let bx = Math.max(2, Math.min(W - w - 2, x)); let by = Math.max(2, Math.min(H - 14, yy - 7));
        const taken = (at: number) => placed.some(([a, b, c, d]) => at < a + c && at + w > a && by < b + d && by + 13 > b);
        if (desk) {
          // a pivot's mark (`force`) is always drawn where it is; ONH / ONL and a plan's entry / SL / TP are never left out
          if (force) desk.force(placed, bx, by, w, 13);
          else { const at = desk.ask(placed, bx, by, w, 13, W, !!keep || !!must, !!keep || !!slide); if (at == null) return; bx = at[0]; by = Math.max(2, Math.min(H - 14, at[1])); }
        } else {
          if (keep && taken(bx)) for (let k = 1; k <= 12; k++) { const at = bx + k * (w + 6); if (at > W - w - 2) break; if (!taken(at)) { bx = at; break; } }
          if (!force && !keep && taken(bx)) return;
          placed.push([bx, by, w, 13]);
        }
        ctx.textBaseline = 'middle';
        ctx.fillStyle = 'rgba(11,18,32,.85)'; ctx.fillRect(bx, by, w, 13);
        if (tag) { ctx.fillStyle = `rgba(${tagColor ?? color},${faded ? 0.55 : 0.95})`; ctx.fillRect(bx, by, tw, 13); ctx.fillStyle = 'rgba(11,18,32,1)'; ctx.fillText(tag, bx + 4, by + 7); }
        ctx.fillStyle = `rgba(${color},${faded ? 0.6 : 1})`; ctx.fillText(label, bx + tw + 4, by + 7);
      };
      ctx.save();
      for (const s of this.shapes) {
        if ((s.k === 'hbar') !== back) continue;
        if (s.k === 'hbar') {
          const ya = y(s.hi), yb = y(s.lo); if (ya == null || yb == null) continue;
          const w = Math.max(1, s.frac * W * 0.26);
          ctx.fillStyle = `rgba(${s.color},${s.alpha})`; ctx.fillRect(W - w, Math.min(ya, yb), w, Math.max(1, Math.abs(yb - ya) - 1));
          continue;
        }
        ctx.setLineDash('dash' in s && s.dash ? s.dash : []); ctx.lineWidth = 'width' in s && s.width ? s.width : 1;
        ctx.strokeStyle = `rgba(${s.color},${s.faded ? 0.5 : 0.95})`;
        if (s.k === 'seg') {
          const xa = this.x(s.t0), xb = s.t1 == null ? W : this.x(s.t1), ya = y(s.p0), yb = y(s.p1);
          if (xa == null || xb == null || ya == null || yb == null) continue;
          if (Math.max(xa, xb) < 0 || Math.min(xa, xb) > W) continue;
          ctx.beginPath(); ctx.moveTo(xa, ya); ctx.lineTo(xb, yb); ctx.stroke();
          if (s.label) { ctx.font = '10px ui-monospace, Menlo, monospace'; const lw = ctx.measureText(s.label).width + (s.tag ? ctx.measureText(s.tag).width + 8 : 0);
            if (s.keep) text(s.label, Math.max(0, Math.min(xa, xb)) + 4, yb + (s.keep === 'below' ? 10 : -8), s.color, s.faded, false, s.tag, s.tagColor, true);
            else text(s.label, Math.min(xb, W) - lw - 14 - (s.t1 == null ? W * 0.27 : 0), yb - 8, s.color, s.faded, false, s.tag, s.tagColor, false, s.level != null && s.level in PLAN_COLOR, s.p0 === s.p1); }
        } else if (s.k === 'path') {
          let started = false, lx = 0, ly = 0;
          ctx.beginPath();
          for (const q of s.pts) { const xx = this.x(q.t), yy = y(q.p); if (xx == null || yy == null) continue; if (started) ctx.lineTo(xx, yy); else { ctx.moveTo(xx, yy); started = true; } lx = xx; ly = yy; }
          if (!started) continue;
          ctx.stroke();
          if (s.label) text(s.label, lx + 6, ly, s.color, s.faded);
        } else {
          const xx = this.x(s.t), yy = y(s.p); if (xx == null || yy == null || xx < -20 || xx > W + 20 || !s.text) continue;
          ctx.font = 'bold 11px ui-monospace, Menlo, monospace';
          const w = ctx.measureText(s.text).width;
          text(s.text, xx - w / 2 - 4, yy + (s.above ? -12 : 12), s.color, s.faded, true);
        }
      }
      ctx.restore();
    });
  }
}
