import { describe, expect, it } from 'vitest';
import { DESK_GAP, DESK_ROWS, LabelDesk, hits, place, titleRects, type Rect } from '../labeldesk';

// label-desk-v1 — no label printed over another: SignalMesh's titles first, a label on a level line slides, a plan's label is never lost.
const ctx = { font: '', measureText: (t: string) => ({ width: t.length * 6 }) } as unknown as CanvasRenderingContext2D;
const flush = () => new Promise<void>((r) => queueMicrotask(r));

describe('the label desk (label-desk-v1)', () => {
  it('a free place is kept; a taken place slides left first, then right; with no room there is no place', () => {
    const rects: Rect[] = [[500, 100, 80, 13]];
    expect(place(rects, 300, 100, 80, 13, 1000)).toBe(300);                       // free: where it asked
    expect(place(rects, 500, 120, 80, 13, 1000)).toBe(500);                       // another row is free
    expect(place(rects, 520, 100, 80, 13, 1000)).toBe(520 - 2 * (80 + DESK_GAP)); // taken, and one step left still touches it: two steps
    expect(place([[0, 100, 600, 13]], 520, 100, 80, 13, 1000)).toBe(520 + 80 + DESK_GAP);   // nothing free on the left: to the right
    expect(place([[0, 100, 1000, 13]], 520, 100, 80, 13, 1000)).toBeNull();
    expect(hits(rects, 579, 100, 10, 13)).toBe(true); expect(hits(rects, 580, 100, 10, 13)).toBe(false);
  });

  it("SignalMesh's own titles take their room first and every layer of one picture shares one list", async () => {
    const desk = new LabelDesk();
    desk.reserve = (c, W) => titleRects(c, W, '11px x', [{ y: 200, title: 'Entry 41.337 -1.7ATR · WAITING' }, { y: null, title: 'not on screen' }, { y: 300, title: '' }]);
    const a = desk.frame(ctx, 1000, 600);
    expect(a).toHaveLength(1);                                                    // one title on screen: one room; none for a line off screen or without a title
    const [x, y, w, h] = a[0]; expect(x + w).toBe(1000); expect(y).toBe(190); expect(h).toBe(20);
    const b = desk.frame(ctx, 1000, 600);
    expect(b).toBe(a);                                                            // the second layer of the same paint gets the SAME list
    const at = desk.ask(b, 900, 195, 90, 13, 1000, false, true);
    expect(at).not.toBeNull(); expect(at![1]).toBe(195); expect(hits([a[0]], at![0], 195, 90, 13)).toBe(false);          // a study label is never printed over the title
    await flush();
    expect(desk.last).toEqual({ moved: 1, left_out: 0, placed: 1, forced: 0 });
    expect(desk.frame(ctx, 1000, 600)).not.toBe(a);                               // the next paint starts a new list
  });

  it('a label that may not slide is left out when its place is taken; a plan\'s label is never left out: another row, then where it was', async () => {
    const desk = new LabelDesk(); const r = desk.frame(ctx, 400, 300);
    expect(desk.ask(r, 100, 50, 80, 13, 400)).toEqual([100, 50]);
    expect(desk.ask(r, 120, 50, 80, 13, 400)).toBeNull();                         // a point's label: not moved, left out
    expect(desk.ask(r, 120, 50, 80, 13, 400, false, true)![1]).toBe(50);          // a level line's label: slides along its own row
    expect(desk.ask(r, 120, 50, 300, 13, 400, true, true)).toEqual([120, 50 + DESK_ROWS[0]]);   // a plan's label too wide to slide: the row above its line
    const full = desk.frame(ctx, 400, 300); for (const dy of [0, ...DESK_ROWS]) full.push([0, 200 + dy, 400, 13]);
    expect(desk.ask(full, 120, 200, 80, 13, 400, true, true)).toEqual([120, 200]);             // every row full: drawn where it was
    desk.force(full, 120, 200, 80, 13);                                            // a pivot's mark: always where it is, and counted
    await flush();
    expect(desk.last.left_out).toBe(1); expect(desk.last.placed).toBe(5); expect(desk.last.forced).toBe(2);
  });

  it('a reserve that throws reserves nothing and the picture is still drawn', () => {
    const desk = new LabelDesk(); desk.reserve = () => { throw new Error('x'); };
    expect(desk.frame(ctx, 100, 100)).toEqual([]);
  });
});
