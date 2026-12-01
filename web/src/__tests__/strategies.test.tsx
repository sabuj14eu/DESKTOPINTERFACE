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

describe('plan lines: every study in its own colour', () => {
  it('two studies on one chart are told apart by colour; the line style says entry / TP / SL', async () => {
    const { PATTERN_STUDIES, planColor } = await import('../patterns');
    const both: PatternData = { ...data(sd([plan])), strategies: { 'asia-sweep': sd([plan]), 'break-retest': sd([plan]) } };
    const { shapes } = buildPatternShapes((id) => id === 'st-s-asia' || id === 'st-s-break', both);
    const segs = shapes.filter((s) => s.k === 'seg') as { study: string; color: string; dash?: number[]; label?: string }[];
    for (const id of ['st-s-asia', 'st-s-break']) {
      const mine = segs.filter((s) => s.study === id);
      expect(mine.length).toBe(5);                                             // zone high, zone low, SL, TP1, TP2
      expect(new Set(mine.map((s) => s.color))).toEqual(new Set([planColor(id)]));   // ALL its lines, its own colour
    }
    expect(planColor('st-s-asia')).not.toBe(planColor('st-s-break'));
    const of = (n: string) => segs.find((s) => s.study === 'st-s-asia' && s.label?.includes(` ${n} `))!;
    expect(of('SL').dash).toEqual([2, 3]);
    expect(of('TP1').dash).toEqual([8, 4]);
    expect(segs.find((s) => s.study === 'st-s-asia' && s.label?.includes('BUY LIMIT'))!.dash).toBeUndefined();   // entry: solid
    // the seven studies that draw a plan each have a colour no other of them has
    const planners = ['st-wolfe', 'st-swing', 'st-zigzag', 'st-s-trend', 'st-s-asia', 'st-s-break', 'st-s-range'];
    expect(new Set(planners.map(planColor)).size).toBe(planners.length);
    expect(PATTERN_STUDIES.filter((s) => planners.includes(s.id))).toHaveLength(planners.length);
  });
});
