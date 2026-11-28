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

export const V18_ID = 'v18';
export const V18_NAME = 'Brother Sniper ULTIMATE v18.12';
export const V18_NOTE = 'the Pine recalculated by the terminal on SignalMesh closed bars · display + record only · sends nothing';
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
          const lines = lb.text.split('\n'); const w = Math.max(...lines.map((s) => ctx.measureText(s).width)) + 8; const h = lines.length * (fs + 2) + 4;
          // label styles anchor the bubble the way Pine does: _up sits below the point, _down above, _left to the right, _right to the left
          let bx = x - w / 2, by = y - h - 6;
          if (lb.style === 'label_up') by = y + 6; else if (lb.style === 'label_left') { bx = x + 6; by = y - h / 2; } else if (lb.style === 'label_right') { bx = x - w - 6; by = y - h / 2; }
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
