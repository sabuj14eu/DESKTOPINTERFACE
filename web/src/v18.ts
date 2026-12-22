// BROTHER SNIPER v18 — drawing side. Everything is computed by the adapter (`/api/terminal/v18`,
// adapter/signalmesh_terminal/v18/engine.py: the Pine v18.12 recalculated on SignalMesh's CLOSED bars).
// This file only paints what the engine reports — labels, lines, boxes and background colours — through
// a lightweight-charts series primitive. Nothing here computes a level, and nothing here sends anything.
import type { IPrimitivePaneRenderer, IPrimitivePaneView, ISeriesPrimitive, Logical, SeriesAttachedParameter, Time } from 'lightweight-charts';

export type Cell = [string, string, string | null];      // text, colour, background
export interface V18Table { position: string; rows: Cell[][] }
export interface V18Label { t: number; p: number; text: string; style: string; color: string; textcolor: string; size: string }
export interface V18Line { t1: number; p1: number; t2: number; p2: number; color: string; width: number; style: string; extend: string }
export interface V18Box { t1: number; top: number; t2: number; bottom: number; bgcolor: string; border: string; width: number }
export interface V18Fire { bar: number; bar_time: number; type: string; direction: string; alert: string; payload: Record<string, unknown> }
export interface V18Coverage { symbol: string; tf: string; bars: number; pine: string; first: string | null; last: string | null; source: string | null; state: string; error: string; note?: string }
export interface V18Data {
  engine: string; pine_ver: string; symbol: string; ticker: string; tf: string; market: string; symbol_allowed: boolean; bars: number;
  through_bar: number | null; through_bar_utc: string | null; calculated_at: string; decimals: number; wall: string; source: string;
  fires: V18Fire[]; parity: string[]; coverage: Record<string, V18Coverage>;
  panels: Partial<Record<'main' | 'brain' | 'pivot' | 'manual' | 'scalp', V18Table>>;
  drawing: {
    labels: V18Label[]; lines: V18Line[]; boxes: V18Box[];
    plots: { ema20: { t: number; v: number; color: string }[]; ema50: { t: number; v: number; color: string }[]; mid: { t: number; v: number }[] };
    barcolor: { t: number; color: string }[]; bgcolor: { t: number; colors: string[] }[];
    shapes: { t: number; shape: string; location: string; color: string; title: string }[];
  };
}

// A corrected engine (v18.13) on the same bars: fires and tables, no drawing. `vs_v1812` counts, per kind, how its fires
// differ from the Pine port's on these bars.
export interface V18Compare { base: number; other: number; identical: number; changed_level: number; changed_field: number; removed: number; added: number; fields: Record<string, number> }
export type V18EngineData = Omit<V18Data, 'drawing'> & { population: string; fixes: string[]; base_engine: string; logic_ver: string; engine_cpu_ms: number; vs_v1812: Record<string, V18Compare> };
// One row of the fire record (GET /api/terminal/v18/signals) and the answer around it.
export interface V18Row { id: string; signal_id: string; symbol: string; tf: string; type: string; direction: string; bar_time: number; bar_close: number; recorded_at: string;
  mode: 'LIVE' | 'BACKFILL'; engine: string; alert: string; payload: Record<string, unknown>; bar_time_utc: string; bar_close_utc: string; population?: string; fixes?: string[] }
export interface V18Record { as_of: string; wall: string; engine: string; pine_ver: string; live_rule: string; state: string; note?: string; population?: string; fixes?: string[];
  counts?: Record<string, number>; recorder?: { running: boolean; last?: { at?: string; errors?: string[]; not_live?: string[] } | null } | null; rows: V18Row[] }
// The Decision panel's card (GET /api/terminal/v18/latest): the newest recorded fire of each kind, per engine.
/** The Pine's own BOS / CHoCH labels, named as v18's at draw time — the SMC toolbar has a different BOS / CHoCH (smc.ts labels start "SMC").
 *  The engine's text is not changed; every other label is drawn as sent. */
export const v18LabelText = (t: string) => (/^(BOS|CHoCH) /.test(t) ? `v18 ${t}` : t);
export interface V18LatestFire { signal_id: string; tf: string; type: string; direction: string; bar_time: number; bar_close: number; bar_time_utc: string; bar_close_utc: string;
  mode: 'LIVE' | 'BACKFILL'; engine: string; recorded_at: string; entry: number | null; sl: number | null; tp1: number | null; tp2: number | null; rr: number | null; rr2: number | null;
  grade: string | null; score: number | null; age_min: number; journal_note: string;
  /** PULLBACK only, ADDED key: the setup was armed and fired on one bar. null/absent = not a PULLBACK, or a row recorded before the key existed. */
  armed_and_fired_same_bar?: boolean | null;
  journal: { module: string; method_version: string; result: string; finished: boolean; r_multiple: number | null; origin?: string | null; rule: string } | null }
export interface V18LatestPopulation { population: string; engine: string; fixes: string[]; label: string; tradingview_twin: boolean; parity_proven: boolean;
  market: 'LIVE' | 'STALE' | 'UNKNOWN' | 'ERROR' | 'NOT_IN_THE_RECORDERS_LIST'; market_note: string; counts: Record<string, number>; fires: Record<string, V18LatestFire | null> }
/** WHY WAIT, BUY OR SELL (v18-explain-v1): the engine's own gate values on the last closed bar, in words. ok === null = NOT AVAILABLE. */
export interface V18Gate { name: string; ok: boolean | null; detail: string }
export interface V18WhySide { side: 'BUY' | 'SELL'; word: 'FIRED' | 'WAIT'; line: string; gates: V18Gate[]; missing?: string[]; state?: string; level?: number | null;
  score?: { got: number | null; need: number; parts: { name: string; got: number; of: number; detail: string }[] } }
export interface V18Why { state: 'OK' | 'NOT_AVAILABLE'; tf: string; note: string; engine?: string; through_bar_utc?: string | null; chart_bars?: string; symbol_allowed?: boolean;
  method_version?: string; rule?: string; word?: string; lines?: string[]; smart_scalp?: Record<'BUY' | 'SELL', V18WhySide>; pullback?: Record<'BUY' | 'SELL', V18WhySide> }
export interface V18Latest { as_of: string; symbol: string; wall: string; sends: string; live_rule: string; config_error?: string; populations: V18LatestPopulation[]; why?: V18Why;
  recorder: { state: 'RUNNING' | 'OFF' | 'NOT_CONFIGURED'; note: string; last_pass_at?: string | null; interval_s?: number | null; tfs?: string[] } }
export const V1813 = 'v18.13';
export const V18_TRUTH = [
  'v18.12 — the Pine as it is: parity with TradingView is NOT proven (scripts/v18_parity.py on the real fires; under 20 matched fires is luck, about 100 to judge).',
  'v18.13 — corrected: it has NO TradingView twin. No Pine file runs this logic; it is judged only on its own live record, never pooled with v18.12.',
  'No order and no webhook is sent anywhere. A fire is a row in the terminal\'s own file; a Telegram line to one chat is sent only when the box is configured for it, and it starts WATCH ONLY - NOT TRADED.',
];

export const V18_ID = 'v18';
export const V18_NAME = 'Brother Sniper ULTIMATE v18.12';
export const V18_NOTE = 'the Pine recalculated by the terminal on SignalMesh closed bars · display + record only · sends no order';
export const V18_TABLES: { id: 'main' | 'brain' | 'pivot' | 'manual' | 'scalp'; title: string }[] = [
  { id: 'main', title: 'Main dashboard' }, { id: 'brain', title: 'Structural Brain' }, { id: 'scalp', title: 'Smart Scalp' },
  { id: 'manual', title: 'Manual Monitor' }, { id: 'pivot', title: 'Pivot' },
];

const DASH: Record<string, number[]> = { dashed: [6, 4], dotted: [2, 3], solid: [] };

/** Paints the Pine's drawings. Coordinates resolve at draw time, so zoom and scroll follow for free. */
export class V18Primitive implements ISeriesPrimitive<Time> {
  private p: SeriesAttachedParameter<Time> | null = null;
  private d: V18Data | null = null;
  private times: number[] = [];
  private step = 900;
  lastDrawMs = 0;
  drawn = { labels: 0, lines: 0, boxes: 0, bg: 0 };   // what the last paint actually put on screen (e2e + debugging)
  private views: IPrimitivePaneView[] = [
    { zOrder: () => 'bottom', renderer: (): IPrimitivePaneRenderer => ({ draw: (t) => this.draw(t, 'back') }) },
    { zOrder: () => 'top', renderer: (): IPrimitivePaneRenderer => ({ draw: (t) => this.draw(t, 'front') }) },
  ];
  attached(p: SeriesAttachedParameter<Time>) { this.p = p; }
  detached() { this.p = null; }
  paneViews() { return this.views; }
  updateAllViews() { /* computed in draw() */ }
  set(d: V18Data | null, times: number[], stepSec: number) { this.d = d; this.times = times; this.step = stepSec; this.p?.requestUpdate(); }

  private x(t: number): number | null {
    const ts = this.times; const p = this.p; if (!p || !ts.length) return null;
    let idx: number;
    if (t <= ts[0]) idx = (t - ts[0]) / this.step;
    else if (t >= ts[ts.length - 1]) idx = ts.length - 1 + (t - ts[ts.length - 1]) / this.step;
    else { let lo = 0, hi = ts.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (ts[m] < t) lo = m + 1; else hi = m; } idx = lo; }
    return p.chart.timeScale().logicalToCoordinate(idx as Logical);
  }

  private draw(target: Parameters<IPrimitivePaneRenderer['draw']>[0], layer: 'back' | 'front') {
    const p = this.p, d = this.d; if (!p || !d) return;
    if (layer === 'back') this.drawn = { labels: 0, lines: 0, boxes: 0, bg: 0 };
    const t0 = performance.now();
    target.useMediaCoordinateSpace(({ context: ctx, mediaSize }) => {
      const W = mediaSize.width, H = mediaSize.height;
      ctx.save();
      if (layer === 'back') {
        // bgcolor(): session colour + the midline premium/discount tint, one bar wide each
        const bw = Math.max(1, (this.x(this.times[1] ?? 0) ?? 0) - (this.x(this.times[0] ?? 0) ?? 0));
        for (const b of d.drawing.bgcolor) {
          const x = this.x(b.t); if (x == null || x < -bw || x > W + bw) continue;
          for (const c of b.colors) { ctx.fillStyle = c; ctx.fillRect(x - bw / 2, 0, bw, H); } this.drawn.bg++;
        }
        for (const b of d.drawing.boxes) {
          const xa = this.x(b.t1), xb = this.x(b.t2); const ya = p.series.priceToCoordinate(b.top), yb = p.series.priceToCoordinate(b.bottom);
          if (xa == null || xb == null || ya == null || yb == null) continue;
          const x0 = Math.min(xa, xb), x1 = Math.max(xa, xb), y0 = Math.min(ya, yb), y1 = Math.max(ya, yb);
          if (x1 < 0 || x0 > W || y1 < 0 || y0 > H) continue;
          ctx.fillStyle = b.bgcolor; ctx.fillRect(x0, y0, x1 - x0, Math.max(1, y1 - y0));
          ctx.strokeStyle = b.border; ctx.lineWidth = b.width; ctx.setLineDash([]); ctx.strokeRect(x0 + 0.5, y0 + 0.5, x1 - x0, Math.max(1, y1 - y0)); this.drawn.boxes++;
        }
      } else {
        for (const l of d.drawing.lines) {
          const xa = this.x(l.t1), xb0 = this.x(l.t2); const ya = p.series.priceToCoordinate(l.p1), yb = p.series.priceToCoordinate(l.p2);
          if (xa == null || xb0 == null || ya == null || yb == null) continue;
          const xb = l.extend === 'right' ? W : xb0;
          const yEnd = l.extend === 'right' && xb0 !== xa ? ya + (yb - ya) * (xb - xa) / (xb0 - xa) : yb;
          ctx.strokeStyle = l.color; ctx.lineWidth = l.width; ctx.setLineDash(DASH[l.style] ?? []);
          ctx.beginPath(); ctx.moveTo(xa, ya); ctx.lineTo(xb, yEnd); ctx.stroke(); this.drawn.lines++;
        }
        ctx.setLineDash([]);
        for (const lb of d.drawing.labels) {
          const x = this.x(lb.t), y = p.series.priceToCoordinate(lb.p);
          if (x == null || y == null || x < -200 || x > W + 200 || y < -200 || y > H + 200) continue;
          const fs = lb.size === 'tiny' ? 9 : lb.size === 'normal' ? 12 : 10;
          ctx.font = `${fs}px ui-monospace, Menlo, monospace`;
          const lines = v18LabelText(lb.text).split('\n'); const w = Math.max(...lines.map((s) => ctx.measureText(s).width)) + 8; const h = lines.length * (fs + 2) + 4;
          // label styles anchor the bubble the way Pine does: _up sits below the point, _down above, _left to the right, _right to the left
          let bx = x - w / 2, by = y - h - 6;
          if (lb.style === 'label_up') by = y + 6; else if (lb.style === 'label_left') { bx = x + 6; by = y - h / 2; } else if (lb.style === 'label_right') { bx = x - w - 6; by = y - h / 2; }
          // a label whose point is inside the pane is kept whole inside it (it was cut at the edges); one whose point is outside is left as it was
          if (x >= 0 && x <= W && y >= 0 && y <= H) { bx = Math.max(2, Math.min(bx, W - w - 2)); by = Math.max(2, Math.min(by, H - h - 2)); }
          ctx.fillStyle = lb.color; ctx.fillRect(bx, by, w, h);
          ctx.fillStyle = lb.textcolor; ctx.textBaseline = 'top';
          lines.forEach((s, i) => ctx.fillText(s, bx + 4, by + 2 + i * (fs + 2))); this.drawn.labels++;
        }
      }
      ctx.restore();
    });
    this.lastDrawMs = performance.now() - t0;
  }
}

// which table is folded (header only) or minimised (a chip at the edge) — a per-browser convenience
const KEY = 'smt_v18_tables';
export type TableState = Record<string, 'open' | 'folded' | 'min'>;
export function loadTableState(): TableState {
  try { const v = JSON.parse(localStorage.getItem(KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; }
}
export function saveTableState(s: TableState) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window */ } }
