// label-desk-v1 — ONE place where every label of the chart's drawing layers asks for room (Shyam, 22 Dec 2026, with a picture of the
// chart with every indicator on: "check how to make this window make better view when i open all indicators togeter").
//
// Before this each layer (Smart Money Concepts, forecasting studies, chart read, gaps) kept its own list of the labels it had drawn, so a
// layer never printed over itself — and printed freely over every other layer, and over the titles SignalMesh's own lines carry at the
// right edge (Entry / SL / TP, forecast top and bottom, the ladder). With the desk ON:
//   1. SignalMesh's own titles are given their room FIRST: no study label is ever printed over them.
//   2. A STUDY label on a level line whose place is taken SLIDES along its own line to the first free place — a horizontal level is
//      the same price everywhere on it, so the label says the same thing there — first to the left, then to the right. Smart Money
//      labels do not slide (twenty of them sliding left would cover the candles): one whose place is taken is left out, as before.
//   3. With no free place: a study plan's entry / SL / TP label is tried one and two rows above and below its line and only then
//      drawn where it was (a plan never loses its words); any other label is left out for this picture — its LINE is always drawn.
// It moves and leaves out LABELS only. It removes no line, no zone, no level and no word from a label, and it decides nothing about
// the market. Switched OFF ("tidy labels" in the chart toolbar) every layer draws exactly as it did before.
export type Rect = [x: number, y: number, w: number, h: number];
export type Reserve = (ctx: CanvasRenderingContext2D, W: number, H: number) => Rect[];

export const DESK_GAP = 6;           // px between two labels on one line
export const DESK_STEPS = 10;        // places tried on each side before giving up
export const DESK_ROWS = [-14, 14, -28, 28];      // px: the rows a must-draw label tries when its own row is full

export const hits = (rects: readonly Rect[], x: number, y: number, w: number, h: number): boolean =>
  rects.some(([a, b, c, d]) => x < a + c && x + w > a && y < b + d && y + h > b);

/** Where a label of width w may stand on the row y: x itself, else the first free place sliding left, then right; null = none. */
export function place(rects: readonly Rect[], x: number, y: number, w: number, h: number, W: number): number | null {
  if (!hits(rects, x, y, w, h)) return x;
  for (let k = 1; k <= DESK_STEPS; k++) { const at = x - k * (w + DESK_GAP); if (at < 2) break; if (!hits(rects, at, y, w, h)) return at; }
  for (let k = 1; k <= DESK_STEPS; k++) { const at = x + k * (w + DESK_GAP); if (at > W - w - 2) break; if (!hits(rects, at, y, w, h)) return at; }
  return null;
}

export class LabelDesk {
  on = true;
  /** the room SignalMesh's own titles take in this picture (the chart library draws them; the desk only keeps others off them) */
  reserve: Reserve | null = null;
  private rects: Rect[] = [];
  private open = false;
  /** The last finished picture: labels placed, moved, left out, and `forced` — drawn over another because they are never left out. */
  last = { moved: 0, left_out: 0, placed: 0, forced: 0 };
  private now = { moved: 0, left_out: 0, placed: 0, forced: 0 };

  /** The shared list of this picture. Every layer of one paint runs in the same task, so the list is closed in a microtask after it. */
  frame(ctx: CanvasRenderingContext2D, W: number, H: number): Rect[] {
    if (!this.open) {
      this.open = true; this.now = { moved: 0, left_out: 0, placed: 0, forced: 0 };
      let own: Rect[] = [];
      try { own = this.reserve ? this.reserve(ctx, W, H) : []; } catch { own = []; }      // a reserve that fails reserves nothing; the picture is still drawn
      this.rects = own;
      queueMicrotask(() => { this.open = false; this.last = this.now; });
    }
    return this.rects;
  }

  /** Ask for room. Returns where to draw ([x, y]), or null when the label is left out.
   *  `slide`: the label sits on a HORIZONTAL line and may move along it; a label of a point, a slanted line or a zone may not.
   *  `must`: a label that is never left out (a plan's entry / SL / TP). With no room on its own row it is tried one and two rows
   *  above and below its line — its words name the study and the price — and only then drawn where it was. */
  ask(rects: Rect[], x: number, y: number, w: number, h: number, W: number, must = false, slide = false): [number, number] | null {
    const row = (yy: number) => (slide ? place(rects, x, yy, w, h, W) : (hits(rects, x, yy, w, h) ? null : x));
    let at = row(y); let yy = y;
    if (at == null && must) for (const dy of DESK_ROWS) { const a = row(y + dy); if (a != null) { at = a; yy = y + dy; break; } }
    if (at == null) { if (!must) { this.now.left_out++; return null; } at = x; this.now.forced++; }
    else if (at !== x || yy !== y) this.now.moved++;
    rects.push([at, yy, w, h]); this.now.placed++;
    return [at, yy];
  }

  /** A label that is ALWAYS drawn where it is (a pivot's mark): it takes its room, and is counted when that room was taken. */
  force(rects: Rect[], x: number, y: number, w: number, h: number): void {
    if (hits(rects, x, y, w, h)) this.now.forced++;
    rects.push([x, y, w, h]); this.now.placed++;
  }
}

/** The room a price line's title takes at the right edge of the pane: the library centres a filled box on the line. */
export function titleRects(ctx: CanvasRenderingContext2D, W: number, font: string, titles: { y: number | null; title: string }[]): Rect[] {
  const out: Rect[] = [];
  const before = ctx.font; ctx.font = font;
  for (const t of titles) {
    if (t.y == null || !t.title) continue;
    const w = ctx.measureText(t.title).width + 16;
    out.push([W - w, t.y - 10, w, 20]);
  }
  ctx.font = before;
  return out;
}
