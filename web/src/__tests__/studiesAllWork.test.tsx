import { describe, expect, it } from 'vitest';
import { render } from '@testing-library/react';
import doc from './fixtures/study_payloads.json';
import PatternReport from '../components/PatternReport';
import { PATTERN_IDS, PATTERN_STUDIES, buildPatternShapes, type PShape, type PatternData, type PatternId } from '../patterns';

// DO ALL THIRTEEN STUDIES DRAW? (eleven until Strategy 5, smc-ob-v1; twelve until Strategy 6, us-index-open-v1) The payloads are the adapter's own (adapter/tests/test_studies_all_work.py writes the file
// and fails when it stops matching what the adapter sends): series drawn to trigger each study. Each is fed through
// buildPatternShapes and through the report. A key the adapter does not send would arrive here as undefined — a NaN
// coordinate, an "undefined" in a label — so every number and every text is checked, not only that a shape exists.
const scenarios = doc.scenarios as unknown as Record<string, { must_draw: PatternId[]; payload: PatternData }>;
const all = (id: PatternId) => PATTERN_IDS.includes(id);
const nums = (s: PShape): number[] => s.k === 'seg' ? [s.t0, s.p0, s.p1, ...(s.t1 == null ? [] : [s.t1])] : s.k === 'path' ? s.pts.flatMap((q) => [q.t, q.p]) : s.k === 'mark' ? [s.t, s.p] : [s.lo, s.hi, s.frac, s.alpha];
const texts = (s: PShape): string[] => [s.k === 'mark' ? s.text : 'label' in s ? s.label ?? '' : '', 'tag' in s ? (s as { tag?: string }).tag ?? '' : ''];

describe('all thirteen pattern studies draw from the adapter\'s payload', () => {
  it('the file holds a series for every study in the menu', () => {
    const proven = new Set(Object.values(scenarios).flatMap((s) => s.must_draw));
    expect([...proven].sort()).toEqual([...PATTERN_IDS].sort());
    expect(PATTERN_STUDIES).toHaveLength(13);
  });

  for (const [name, { must_draw, payload }] of Object.entries(scenarios)) {
    it(`${name}: ${must_draw.join(', ')} come out as shapes with real numbers and real colours`, () => {
      const { shapes, counts } = buildPatternShapes(all, payload);
      for (const id of must_draw) expect(counts[id], `${id} drew nothing`).toBeGreaterThan(0);
      for (const s of shapes) {
        expect(nums(s).every((v) => typeof v === 'number' && Number.isFinite(v)), `${s.study} ${s.k}: a coordinate is not a number ${JSON.stringify(s).slice(0, 200)}`).toBe(true);
        expect(s.color, `${s.study} ${s.k}: the painter needs an "r,g,b" colour`).toMatch(/^\d{1,3},\d{1,3},\d{1,3}$/);
        for (const t of texts(s)) expect(t).not.toMatch(/undefined|NaN|null/);
      }
      // one switch draws one study, and nothing else
      for (const id of must_draw) {
        const only = buildPatternShapes((x) => x === id, payload);
        expect(only.shapes.length).toBe(counts[id]);
        expect(only.shapes.every((s) => s.study === id)).toBe(true);
      }
      expect(buildPatternShapes(() => false, payload).shapes).toHaveLength(0);
    });

    it(`${name}: the report beside the chart reads every value it prints`, () => {
      const { container } = render(<PatternReport data={payload} on={all} symbol={payload.symbol} tf={payload.tf} />);
      expect(container.textContent).not.toMatch(/undefined|NaN/);
      for (const id of must_draw) if (id.startsWith('st-s-')) expect(container.querySelector(`[data-testid="${id}-table"]`), `${id} table`).not.toBeNull();
    });
  }

  it('what each study draws: the parts named in the menu are all there', () => {
    const labels = (name: string, id: PatternId) => buildPatternShapes((x) => x === id, scenarios[name].payload).shapes.flatMap(texts).join(' | ');
    const wolfe = labels('wolfe_bull_live', 'st-wolfe');
    for (const part of ['line 1-3', 'line 2-4', 'EPA', 'entry', 'SL', 'TP1', 'TP2', 'hypothetical', 'LIVE']) expect(wolfe).toContain(part);
    expect(buildPatternShapes((x) => x === 'st-wolfe', scenarios.wolfe_bull_live.payload).shapes.filter((s) => s.k === 'mark').map((s) => (s.k === 'mark' ? s.text : ''))).toEqual(['1', '2', '3', '4', '5']);
    expect(labels('wolfe_bear_live', 'st-wolfe')).toContain('SELL');
    // a finished wedge stays on the chart, faded; a four-point wedge is drawn as a question, with no levels
    const fin = buildPatternShapes((x) => x === 'st-wolfe', scenarios.wolfe_finished.payload).shapes;
    expect(fin.length).toBeGreaterThan(10); expect(fin.every((s) => s.k === 'hbar' || s.faded)).toBe(true);
    const dev = labels('wolfe_developing', 'st-wolfe');
    expect(dev).toContain('DEVELOPING'); expect(dev).toContain('4?'); expect(dev).not.toMatch(/entry|TP1/);
    // price left point 5 before it could be confirmed: still drawn (it is what the adapter found), but said, on the chart and in the table
    expect(labels('wolfe_gone', 'st-wolfe')).toContain('not recorded'); expect(wolfe).not.toContain('not recorded');
    expect(render(<PatternReport data={scenarios.wolfe_gone.payload} on={all} symbol="TEST" tf="15m" />).container.querySelector('[data-testid=st-wolfe-gone]')?.textContent).toContain('already past');
    expect(render(<PatternReport data={scenarios.wolfe_bull_live.payload} on={all} symbol="TEST" tf="15m" />).container.textContent).toContain('10 bars after point 5');
    const zz = labels('zigzag_leg', 'st-zigzag');
    for (const part of ['HL +', 'HH +', 'unconfirmed', 'BUY ZONE', 'SL', 'TP1', 'TP2']) expect(zz).toContain(part);
    for (const [name, id] of [['trend_pullback', 'st-s-trend'], ['asia_sweep', 'st-s-asia'], ['market_1h', 'st-s-break'], ['market_1h', 'st-s-range'], ['wolfe_bull_live', 'st-s-smc'], ['us_index_open', 'st-s-index']] as const) {
      const t = labels(name, id);
      for (const part of ['SL', 'TP1', 'TP2', 'hypothetical']) expect(t, `${id} ${part}`).toContain(part);
    }
    // 16 Dec 2026 — the index study says, for each New York session, what happened or what was missing (a bare "no call" explained nothing)
    const days = render(<PatternReport data={scenarios.us_index_open.payload} on={all} symbol="US100" tf="15m" />).container.querySelector('[data-testid=st-s-index-days]')?.textContent ?? '';
    expect(days).toContain('CALL BUY'); expect(days).toContain('not readable');
    expect(render(<PatternReport data={scenarios.market_1h.payload} on={all} symbol="TEST" tf="1h" />).container.querySelector('[data-testid=st-s-index-days]')).toBeNull();
    expect(labels('market_1h', 'st-swing')).toMatch(/Swing|entry/);
    expect(labels('zigzag_leg', 'st-elliott')).toContain('Elliott');
    expect(labels('zigzag_leg', 'st-fib')).toContain('FIB 1.618');
    expect(labels('zigzag_leg', 'st-vp')).toContain('POC');
    expect(labels('zigzag_leg', 'st-avwap')).toContain('AVWAP');
  });
});
