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
    expect(labels.some((l) => l.startsWith('BUY LIMIT 100.00–100.20'))).toBe(true);
    expect(['SL', 'TP1', 'TP2'].every((n) => labels.some((l) => l.startsWith(`${n} `) && l.includes('hypothetical')))).toBe(true);
    expect(shapes.filter((s) => s.k === 'seg' && s.label).every((s) => s.k === 'seg' && s.tag === 'S2 Asia sweep')).toBe(true);
    expect(shapes.filter((s) => s.k === 'mark')).toHaveLength(1);
    expect(counts['st-s-asia']).toBe(6);
    expect(buildPatternShapes((id) => id === 'st-s-trend', data(sd([plan]))).shapes).toHaveLength(0);
  });
});

describe('plan lines: the colour says the level, the tag says the study', () => {
  it('entry / SL / TP have the same colour in every study; the tag is the study\'s short name on its own colour', async () => {
    const { PATTERN_STUDIES, PLAN_COLOR, PLAN_HEX, PLAN_LEGEND, PLAN_STYLE, rgbOf, studyTag } = await import('../patterns');
    const both: PatternData = { ...data(sd([plan])), strategies: { 'asia-sweep': sd([plan]), 'break-retest': sd([plan]) } };
    const { shapes } = buildPatternShapes((id) => id === 'st-s-asia' || id === 'st-s-break', both);
    type Seg = { study: string; color: string; dash?: number[]; width?: number; label?: string; tag?: string; tagColor?: string; level?: string };
    const segs = shapes.filter((s) => s.k === 'seg') as Seg[];
    const of = (id: string, level: string) => segs.filter((s) => s.study === id && s.level === level);
    for (const id of ['st-s-asia', 'st-s-break']) {
      expect(segs.filter((s) => s.study === id)).toHaveLength(5);                // zone high, zone low, SL, TP1, TP2
      expect(of(id, 'entry')).toHaveLength(2);
      for (const level of ['entry', 'SL', 'TP1', 'TP2'] as const) for (const s of of(id, level)) {
        expect(s.color).toBe(PLAN_COLOR[level]); expect(s.dash).toEqual(PLAN_STYLE[level].dash); expect(s.width).toBeLessThan(2);   // dashed and thinner than SignalMesh's own
        if (s.label) { expect(s.label).toContain('hypothetical'); expect({ tag: s.tag, tagColor: s.tagColor }).toEqual(studyTag(id)); }
      }
      const st = PATTERN_STUDIES.find((x) => x.id === id)!;
      expect(studyTag(id)).toEqual({ tag: st.short, tagColor: rgbOf(st.color) });   // the colour beside its name in the menu
    }
    // the same level, the same colour, whichever study drew it; only the tag differs
    for (const level of ['entry', 'SL', 'TP1', 'TP2']) expect(of('st-s-asia', level)[0].color).toBe(of('st-s-break', level)[0].color);
    expect(of('st-s-asia', 'SL')[0].tagColor).not.toBe(of('st-s-break', 'SL')[0].tagColor);
    expect(of('st-s-asia', 'SL')[0].tag).toBe('S2 Asia sweep'); expect(of('st-s-break', 'SL')[0].tag).toBe('S3 Break-retest');
    // stop loss red, take profit green, entry neither — and none of them one of SignalMesh's own Entry / SL / TP colours (ChartPanel COLORS)
    expect(PLAN_HEX).toEqual({ entry: '#f1f5f9', sl: '#f87171', tp: '#4ade80' });
    expect(PLAN_COLOR.TP1).toBe(PLAN_COLOR.TP2); expect(new Set([PLAN_COLOR.entry, PLAN_COLOR.SL, PLAN_COLOR.TP1]).size).toBe(3);
    for (const own of ['#38bdf8', '#f43f5e', '#a78bfa']) expect(Object.values(PLAN_HEX)).not.toContain(own);
    for (const word of ['entry white', 'stop loss red', 'take profit green', 'same in every study', 'tag']) expect(PLAN_LEGEND).toContain(word);
  });

  it('every study that draws a plan uses those three colours: Wolfe, the Fibonacci plan, swing setups, ZigZag, the four strategies; Elliott and the Fibonacci levels follow the same red / green', async () => {
    const { PLAN_COLOR, studyTag } = await import('../patterns');
    const doc = (await import('./fixtures/study_payloads.json')).default as unknown as { scenarios: Record<string, { payload: PatternData }> };
    type Seg = { k: string; study: string; color: string; label?: string; tag?: string; tagColor?: string; level?: string };
    const segs = Object.values(doc.scenarios).flatMap((s) => buildPatternShapes(() => true, s.payload).shapes.filter((x) => x.k === 'seg') as Seg[]);
    const planners = ['st-wolfe', 'st-fib', 'st-swing', 'st-zigzag', 'st-s-trend', 'st-s-asia', 'st-s-break', 'st-s-range', 'st-s-smc'];
    for (const id of planners) for (const level of ['entry', 'SL', 'TP1', 'TP2'] as const) {
      const mine = segs.filter((s) => s.study === id && s.level === level);
      expect(mine.length, `${id} ${level}`).toBeGreaterThan(0);
      expect(new Set(mine.map((s) => s.color))).toEqual(new Set([PLAN_COLOR[level]]));
      expect(mine.filter((s) => s.label).every((s) => s.tag === studyTag(id).tag && s.tagColor === studyTag(id).tagColor)).toBe(true);
    }
    // no plan line anywhere in another colour
    expect(segs.filter((s) => s.level && !['target', 'invalid'].includes(s.level)).every((s) => Object.values(PLAN_COLOR).includes(s.color))).toBe(true);
    // Elliott: invalidation red, targets green. Fibonacci: extension levels are targets (green), the close beyond C is its stop (red). Wolfe's 1-4 target line: green
    for (const id of ['st-elliott', 'st-fib']) {
      const inv = segs.filter((s) => s.study === id && s.level === 'invalid'); const tg = segs.filter((s) => s.study === id && s.level === 'target');
      expect(inv.length).toBeGreaterThan(0); expect(tg.length).toBeGreaterThan(1);
      expect(inv.every((s) => s.color === PLAN_COLOR.SL && s.tag === studyTag(id).tag)).toBe(true);
      expect(tg.every((s) => s.color === PLAN_COLOR.TP1 && s.tagColor === studyTag(id).tagColor)).toBe(true);
    }
    expect(segs.filter((s) => s.study === 'st-wolfe' && s.level === 'target').every((s) => s.color === PLAN_COLOR.TP2)).toBe(true);
  });
});
