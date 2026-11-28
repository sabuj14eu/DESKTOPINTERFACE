import { describe, expect, it } from 'vitest';
import { buildPatternShapes, type PatternData, type SwingSetup } from '../patterns';

const setup = (over: Partial<SwingSetup>): SwingSetup => ({
  side: 'LONG', signal_word: 'BUY', swing: 'HL', pattern: 'HAMMER', name: 'SWING BUY at HL · HAMMER', with_structure: true, swing_price: 99, swing_time: 1000,
  made_bar: 1000 + 5 * 900, confirmed_at: 1000 + 6 * 900, lag_bars: 5, entry: 100, sl: 98.5, tp1: 101.5, tp2: 103, tp2_rule: 'opposite swing', rr2: 2,
  expires_time: 1000 + 55 * 900, recordable: true, status: 'OPEN', done: false, events: [], ...over });
const data = (setups: SwingSetup[]): PatternData => ({
  symbol: 'GOLD', tf: '15m', state: 'OK', note: '', kind: '', method_version: 'pattern-studies-v1', methodology: {}, level_label: '', recorded: {}, recorded_note: '',
  source: '', bars_used: 500, calculated_at: '', through_close_utc: null, atr: 1, decimals: 2, fib: null, avwap: null, wolfe: null, elliott: null, vp: null,
  swing: { state: 'OK', note: '', method_version: 'swing-setups-v1', methodology: {}, recorded_here: true, recorded_on: ['15m'], setups, skipped: 0 } });

describe('swing setups on the chart', () => {
  it('marks each setup on its CONFIRMING bar and draws levels only for the newest open one', () => {
    const done = setup({ made_bar: 500, swing_time: 500 - 5 * 900, done: true, status: 'SL HIT' });
    const { shapes, counts } = buildPatternShapes((id) => id === 'st-swing', data([done, setup({})]));
    const marks = shapes.filter((s) => s.k === 'mark');
    expect(marks.map((m) => (m.k === 'mark' ? m.t : 0))).toEqual([500, 1000 + 5 * 900]);
    const segs = shapes.filter((s) => s.k === 'seg');
    expect(segs).toHaveLength(4);
    expect(segs.every((s) => s.k === 'seg' && s.t0 === 1000 + 5 * 900 && (s.label ?? '').includes('hypothetical'))).toBe(true);
    expect(counts['st-swing']).toBe(6);
  });
  it('draws nothing when switched off', () => {
    expect(buildPatternShapes(() => false, data([setup({})])).shapes).toHaveLength(0);
  });
});
