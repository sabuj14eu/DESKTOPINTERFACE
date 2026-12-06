import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { GAP_ID, GAP_STUDY, GapReport, buildGapShapes, type GapHistory } from '../gapStudy';
import type { GapRow } from '../api/types';

// The chart indicator "Gap up / gap down" (Shyam, 6 Dec: "one more indicator same as other for gap up and down").
// An OPEN gap is drawn to the right edge; a FILLED one leaves the chart (valid only) and stays in the table.
const T = 1_796_000_000;
const row = (over: Partial<GapRow> = {}): GapRow => ({
  symbol: 'GOLD', state: 'OK', word: 'GAP UP', note: '', current: true, rule: 'gap-v1', gap: 12.5, gap_pct: 0.33, gap_atr: 3.1, open: 3806.32, open_bar_utc: '2026-12-06T23:00:00+00:00',
  prior_close: 3793.82, prior_close_at_utc: '2026-12-04T22:00:00+00:00', break_min: 2940, filled: false, filled_at_utc: null, to_fill: 4.1, open_t: T, prior_close_t: T - 177300, filled_t: null, ...over,
});
const hist = (rows: GapRow[], over: Partial<GapHistory> = {}): GapHistory => ({ symbol: 'GOLD', state: 'OK', note: '2 day opens read', rule: 'gap-v1', kind: 'TERMINAL READ', rows, days_read: 2, flat_days: 0, from_utc: '2026-12-01T22:00:00+00:00', decimals: 2, ...over });
const filled = row({ word: 'GAP DOWN', gap: -8, gap_pct: -0.21, open: 3780, prior_close: 3788, open_t: T - 86400, prior_close_t: T - 86400 - 3600, filled: true, filled_t: T - 80000, filled_at_utc: '2026-12-05T01:00:00+00:00', to_fill: null, current: false });

describe('gap indicator', () => {
  it('an open gap is three lines to the right edge: the prior close (the fill level), the open, and the gap itself', () => {
    const { shapes, drawn } = buildGapShapes(hist([row()]));
    expect(drawn).toEqual({ open: 1, filled: 0 });
    expect(shapes).toHaveLength(3);
    const [fill, open, bar] = shapes as Extract<(typeof shapes)[number], { k: 'seg' }>[];
    expect(fill).toMatchObject({ k: 'seg', study: GAP_ID, t0: T - 177300, p0: 3793.82, p1: 3793.82, t1: null, color: '74,222,128', tag: 'Gap' });
    expect(fill.label).toBe('GAP UP +12.50 (+0.33%) · open 3806.32 · fills at 3793.82');
    expect(open).toMatchObject({ t0: T, p0: 3806.32, t1: null }); expect(open.label).toBeUndefined();
    expect(bar).toMatchObject({ t0: T, t1: T, p0: 3793.82, p1: 3806.32, width: 3 });
    for (const s of shapes) expect(s.color).toMatch(/^\d{1,3},\d{1,3},\d{1,3}$/);
  });
  it('a filled gap leaves the chart; with "finished plans too" it is drawn faded and ends at the bar that filled it', () => {
    expect(buildGapShapes(hist([filled, row()]), { finished: false }).drawn).toEqual({ open: 1, filled: 0 });
    const { shapes, drawn } = buildGapShapes(hist([filled, row()]), { finished: true });
    expect(drawn).toEqual({ open: 1, filled: 1 });
    const old = shapes.filter((s) => s.k === 'seg' && s.faded) as Extract<(typeof shapes)[number], { k: 'seg' }>[];
    expect(old).toHaveLength(3);
    expect(old[0]).toMatchObject({ t1: T - 80000, color: '248,113,113', label: 'GAP DOWN -8.00 (-0.21%) · filled' });
  });
  it('draws nothing when the read is not available, and never a row with a missing number', () => {
    expect(buildGapShapes(null).shapes).toHaveLength(0);
    expect(buildGapShapes(hist([], { state: 'NOT_AVAILABLE', note: 'no closed daily bar' })).shapes).toHaveLength(0);
    expect(buildGapShapes(hist([row({ open_t: undefined })])).shapes).toHaveLength(0);
    expect(GAP_STUDY.what).toContain('closed 15m bars');
  });
  it('the table keeps every gap, says OPEN or FILLED with the time, and says NOT AVAILABLE with the reason', () => {
    const { unmount } = render(<GapReport data={hist([filled, row()])} symbol="GOLD" />);
    const text = screen.getByTestId('gap-table').textContent!;
    expect(text).toContain('GAP UP · today'); expect(text).toContain('OPEN · 4.10 from the prior close');
    expect(text).toContain('GAP DOWN'); expect(text).toContain('FILLED 2026-12-05 01:00 UTC');
    expect(text.indexOf('GAP UP')).toBeLessThan(text.indexOf('GAP DOWN'));            // newest first
    expect(screen.getByTestId('gap-report').textContent).not.toMatch(/undefined|NaN/);
    unmount();
    render(<GapReport data={hist([], { state: 'NOT_AVAILABLE', note: 'no closed daily bar is stored' })} symbol="GOLD" />);
    expect(screen.getByTestId('gap-state').textContent).toBe('NOT AVAILABLE — no closed daily bar is stored');
  });
  it('no gap in the days read is said, not left blank', () => {
    render(<GapReport data={hist([], { flat_days: 2 })} symbol="GOLD" />);
    expect(screen.getByTestId('gap-none').textContent).toContain('no gap in the days read');
  });
});
