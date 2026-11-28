import { describe, expect, it } from 'vitest';
import { buildPatternShapes, type PatternData, type ZigZagData } from '../patterns';

const zz: ZigZagData = { state: 'OK', note: '', method_version: 'zigzag-v1', methodology: {}, recorded_here: true, params: { reversal_atr: 2, depth: 5, zone: [0.5, 0.618] }, structure: 'UP (HH + HL)',
  pivots: [{ kind: 'L', label: 'HL', price: 100, time: 1000, confirmed_bar: 1000 + 6 * 900, confirmed_at: 1000 + 7 * 900, lag_bars: 6 },
    { kind: 'H', label: 'HH', price: 110, time: 1000 + 12 * 900, confirmed_bar: 1000 + 16 * 900, confirmed_at: 1000 + 17 * 900, lag_bars: 4 }],
  live_leg: { from_time: 1000 + 12 * 900, from_price: 110, to_time: 1000 + 18 * 900, to_price: 106, direction: 'DOWN', status: 'UNCONFIRMED — can move' },
  plans: [{ side: 'LONG', word: 'BUY LIMIT', name: 'x', after: 'HH', leg_from: 100, leg_to: 110, made_bar: 1000 + 16 * 900, lag_bars: 4, zone_low: 103.82, zone_high: 105, sl: 99.5, tp1: 110, tp2: 112.72,
    rr1_mid: 1.2, rr2_mid: 1.7, status: 'WAITING FOR THE ZONE', done: false, expires_time: 1000 + 76 * 900 }] };
const data: PatternData = { symbol: 'GOLD', tf: '15m', state: 'OK', note: '', kind: '', method_version: '', methodology: {}, level_label: '', recorded: {}, recorded_note: '', source: '', bars_used: 500,
  calculated_at: '', through_close_utc: null, atr: 1, decimals: 2, fib: null, avwap: null, wolfe: null, elliott: null, vp: null, zigzag: zz };

describe('zigzag on the chart', () => {
  it('draws confirmed legs, labelled pivots, a dashed unconfirmed live leg and the best-entry zone with SL / TP', () => {
    const { shapes } = buildPatternShapes((id) => id === 'st-zigzag', data);
    const marks = shapes.filter((s) => s.k === 'mark').map((s) => (s.k === 'mark' ? s.text : ''));
    expect(marks).toEqual(['HL +6', 'HH +4']);
    const live = shapes.find((s) => s.k === 'seg' && s.label === 'unconfirmed — can move');
    expect(live && live.k === 'seg' && live.dash).toBeTruthy();
    const labels = shapes.map((s) => ('label' in s ? s.label ?? '' : ''));
    expect(labels.some((l) => l.startsWith('BEST BUY ZONE 103.82–105.00'))).toBe(true);
    expect(['SL', 'TP1', 'TP2'].every((n) => labels.some((l) => l.startsWith(`ZigZag ${n}`) && l.includes('hypothetical')))).toBe(true);
  });
});
