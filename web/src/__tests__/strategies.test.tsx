import { describe, expect, it } from 'vitest';
import { buildPatternShapes, type PatternData, type StratData } from '../patterns';

const sd = (plans: StratData['plans']): StratData => ({ id: 'asia-sweep', title: 'Asian range sweep', method_version: 'asia-sweep-v1', module: 'asia-sweep', rule: 'r', deviations: 'd', indicators: 'i',
  recorded_here: true, recorded_on: ['15m', '1h'], state: 'OK', note: '', plans });
const plan = { side: 'LONG' as const, word: 'BUY LIMIT', name: 'x', made_bar: 9000, made_price: 101, entry_mode: 'zone', zone_low: 100, zone_high: 100.2, sl: 99, tp1: 102, tp2: 103,
  horizon_bars: 12, recordable: true, status: 'WAITING FOR THE ENTRY', done: false, expires_time: 9000 + 12 * 3600 };
const data = (s: StratData): PatternData => ({ symbol: 'GOLD', tf: '1h', state: 'OK', note: '', kind: '', method_version: '', methodology: {}, level_label: '', recorded: {}, recorded_note: '', source: '',
  bars_used: 500, calculated_at: '', through_close_utc: null, atr: 1, decimals: 2, fib: null, avwap: null, wolfe: null, elliott: null, vp: null, strategies: { 'asia-sweep': s } });

describe('the four strategies on the chart', () => {
  it('draws the newest open plan with zone, SL, TP1, TP2 and marks the finished ones; only its own switch draws it', () => {
    const done = { ...plan, made_bar: 100, done: true, status: 'SL HIT' };
    const { shapes, counts } = buildPatternShapes((id) => id === 'st-s-asia', data(sd([done, plan])));
    const labels = shapes.map((s) => ('label' in s ? s.label ?? '' : ''));
    expect(labels.some((l) => l.startsWith('S2 Asia sweep BUY LIMIT 100.00–100.20'))).toBe(true);
    expect(['SL', 'TP1', 'TP2'].every((n) => labels.some((l) => l.startsWith(`S2 Asia sweep ${n}`) && l.includes('hypothetical')))).toBe(true);
    expect(shapes.filter((s) => s.k === 'mark')).toHaveLength(1);
    expect(counts['st-s-asia']).toBe(6);
    expect(buildPatternShapes((id) => id === 'st-s-trend', data(sd([plan]))).shapes).toHaveLength(0);
  });
});
