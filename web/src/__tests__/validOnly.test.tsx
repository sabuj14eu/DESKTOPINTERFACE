/** VALID ONLY (Shyam, 6 Dec 2026: "all indicator should show until valid, if not valid then disappear").
 *  With `finished: false` a plan that is over draws nothing on the chart; a plan that is still open draws exactly what it drew before.
 *  The record is untouched: this is the chart's picture only — the study table and the Forecast Journal keep every finished plan. */
import { describe, expect, it } from 'vitest';
import doc from './fixtures/study_payloads.json';
import { PATTERN_IDS, buildPatternShapes, type PShape, type PatternData, type PatternId, type SwingSetup } from '../patterns';

const scenarios = doc.scenarios as unknown as Record<string, { must_draw: PatternId[]; payload: PatternData }>;
const all = (id: PatternId) => PATTERN_IDS.includes(id);
const key = (s: PShape) => JSON.stringify(s);
const setup = (over: Partial<SwingSetup>): SwingSetup => ({
  side: 'LONG', signal_word: 'BUY', swing: 'HL', pattern: 'HAMMER', name: 'SWING BUY at HL · HAMMER', with_structure: true, swing_price: 99, swing_time: 1000,
  made_bar: 1000 + 5 * 900, confirmed_at: 1000 + 6 * 900, lag_bars: 5, entry: 100, sl: 98.5, tp1: 101.5, tp2: 103, tp2_rule: 'opposite swing', rr2: 2,
  expires_time: 1000 + 55 * 900, recordable: true, status: 'OPEN', done: false, events: [], ...over });
const swing = (setups: SwingSetup[]): PatternData => ({
  symbol: 'GOLD', tf: '15m', state: 'OK', note: '', kind: '', method_version: 'pattern-studies-v1', methodology: {}, level_label: '', recorded: {}, recorded_note: '',
  source: '', bars_used: 500, calculated_at: '', through_close_utc: null, atr: 1, decimals: 2, fib: null, avwap: null, wolfe: null, elliott: null, vp: null,
  swing: { state: 'OK', note: '', method_version: 'swing-setups-v1', methodology: {}, recorded_here: true, recorded_on: ['15m'], setups, skipped: 0 } });

describe('valid only: a finished plan leaves the chart', () => {
  it('the default of the function is the old picture (finished plans drawn), so nothing else changed', () => {
    for (const { payload } of Object.values(scenarios))
      expect(buildPatternShapes(all, payload).shapes.map(key)).toEqual(buildPatternShapes(all, payload, { finished: true }).shapes.map(key));
  });

  for (const [name, { payload }] of Object.entries(scenarios)) {
    it(`${name}: valid-only draws a subset of the full picture, nothing faded that names a result, nothing new`, () => {
      const full = buildPatternShapes(all, payload, { finished: true }).shapes.map(key);
      const valid = buildPatternShapes(all, payload, { finished: false }).shapes;
      for (const s of valid) expect(full).toContain(key(s));                       // never a shape the full picture does not have
      // what is left carries no plan line that is faded (a faded plan line is a plan that is over or whose entry had passed)
      for (const s of valid) if (s.k === 'seg' && ['entry', 'SL', 'TP1', 'TP2'].includes(s.level ?? '')) expect(s.faded ?? false).toBe(false);
    });
  }

  it('a finished swing setup draws nothing; the open one keeps its mark and its four lines', () => {
    const done = setup({ made_bar: 500, swing_time: 500 - 5 * 900, done: true, status: 'SL HIT' });
    const both = buildPatternShapes((id) => id === 'st-swing', swing([done, setup({})]), { finished: false }).shapes;
    expect(both.filter((s) => s.k === 'mark').map((m) => (m.k === 'mark' ? m.text : ''))).toEqual(['BUY HL']);
    expect(both.filter((s) => s.k === 'seg')).toHaveLength(4);
    expect(buildPatternShapes((id) => id === 'st-swing', swing([done]), { finished: false }).shapes).toHaveLength(0);
    expect(buildPatternShapes((id) => id === 'st-swing', swing([done]), { finished: true }).shapes).toHaveLength(1);       // the faded result mark
  });

  it('a finished Wolfe wave and an invalidated Fibonacci set are not drawn; the live ones are', () => {
    const fin = scenarios.wolfe_finished.payload;
    expect(buildPatternShapes((x) => x === 'st-wolfe', fin, { finished: true }).shapes.length).toBeGreaterThan(0);
    expect(buildPatternShapes((x) => x === 'st-wolfe', fin, { finished: false }).shapes).toHaveLength(0);
    const live = scenarios.wolfe_bull_live.payload;
    expect(buildPatternShapes((x) => x === 'st-wolfe', live, { finished: false }).shapes.map(key)).toEqual(buildPatternShapes((x) => x === 'st-wolfe', live, { finished: true }).shapes.map(key));
    const open = scenarios.fib_plan_open.payload;
    const dead = { ...open, fib: { ...open.fib!, status: 'INVALIDATED', plans: [] } } as PatternData;
    expect(buildPatternShapes((x) => x === 'st-fib', dead, { finished: true }).shapes.length).toBeGreaterThan(0);
    expect(buildPatternShapes((x) => x === 'st-fib', dead, { finished: false }).shapes).toHaveLength(0);
    const lines = (o: { finished: boolean }) => buildPatternShapes((x) => x === 'st-fib', open, o).shapes.filter((s) => s.k === 'seg').map(key);
    expect(lines({ finished: false })).toEqual(lines({ finished: true }));                                                    // an open plan is untouched
  });
});
