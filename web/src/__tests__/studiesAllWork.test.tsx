import { describe, expect, it } from 'vitest';
import { render } from '@testing-library/react';
import doc from './fixtures/study_payloads.json';
import PatternReport from '../components/PatternReport';
import { PATTERN_IDS, PATTERN_STUDIES, buildPatternShapes, overnightLabel, type PShape, type PatternData, type PatternId } from '../patterns';

// DO ALL SIXTEEN STUDIES DRAW? (eleven until Strategy 5, smc-ob-v1; twelve until Strategy 6, us-index-open-v1; fifteen with smc-ob-v2 and ONH / ONL; sixteen with Strategy 7, sweep-ifvg-v1) The payloads are the adapter's own (adapter/tests/test_studies_all_work.py writes the file
// and fails when it stops matching what the adapter sends): series drawn to trigger each study. Each is fed through
// buildPatternShapes and through the report. A key the adapter does not send would arrive here as undefined — a NaN
// coordinate, an "undefined" in a label — so every number and every text is checked, not only that a shape exists.
const scenarios = doc.scenarios as unknown as Record<string, { must_draw: PatternId[]; payload: PatternData }>;
const all = (id: PatternId) => PATTERN_IDS.includes(id);
const nums = (s: PShape): number[] => s.k === 'seg' ? [s.t0, s.p0, s.p1, ...(s.t1 == null ? [] : [s.t1])] : s.k === 'path' ? s.pts.flatMap((q) => [q.t, q.p]) : s.k === 'mark' ? [s.t, s.p] : [s.lo, s.hi, s.frac, s.alpha];
const texts = (s: PShape): string[] => [s.k === 'mark' ? s.text : 'label' in s ? s.label ?? '' : '', 'tag' in s ? (s as { tag?: string }).tag ?? '' : ''];

describe('all sixteen pattern studies draw from the adapter\'s payload', () => {
  it('the file holds a series for every study in the menu', () => {
    const proven = new Set(Object.values(scenarios).flatMap((s) => s.must_draw));
    expect([...proven].sort()).toEqual([...PATTERN_IDS].sort());
    expect(PATTERN_STUDIES).toHaveLength(16);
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
      for (const id of must_draw) if (id.startsWith('st-s-') || id === 'st-onh') expect(container.querySelector(`[data-testid="${id}-table"]`), `${id} table`).not.toBeNull();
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
    for (const [name, id] of [['trend_pullback', 'st-s-trend'], ['asia_sweep', 'st-s-asia'], ['market_1h', 'st-s-break'], ['market_1h', 'st-s-range'], ['wolfe_bull_live', 'st-s-smc'], ['us_index_open', 'st-s-index'], ['smc_confirm_open', 'st-s-smc2'], ['sweep_ifvg', 'st-s-sweep']] as const) {
      const t = labels(name, id);
      for (const part of ['SL', 'TP1', 'TP2', 'hypothetical']) expect(t, `${id} ${part}`).toContain(part);
    }
    // 16 Dec 2026 — the index study says, for each New York session, what happened or what was missing (a bare "no call" explained nothing)
    const days = render(<PatternReport data={scenarios.us_index_open.payload} on={all} symbol="US100" tf="15m" />).container.querySelector('[data-testid=st-s-index-days]')?.textContent ?? '';
    expect(days).toContain('CALL BUY'); expect(days).toContain('not readable');
    expect(render(<PatternReport data={scenarios.market_1h.payload} on={all} symbol="TEST" tf="1h" />).container.querySelector('[data-testid=st-s-index-days]')).toBeNull();
    expect(labels('market_1h', 'st-swing')).toMatch(/Swing|entry/);
    // 19 Dec 2026 — Strategy 7 says the same for its own sessions, and its row is off until it is ticked
    const swp = render(<PatternReport data={scenarios.sweep_ifvg.payload} on={all} symbol="US100" tf="1m" />).container;
    expect(swp.querySelector('[data-testid=st-s-sweep-days]')?.textContent).toContain('CALL SELL');
    expect(swp.querySelector('[data-testid=st-s-sweep-report]')?.textContent).toContain('sweep-ifvg-v1');
    expect(labels('sweep_ifvg', 'st-s-sweep')).not.toMatch(/LIMIT|ZONE/);          // the entry is the close of the inversion bar: no resting order
    expect(render(<PatternReport data={scenarios.sweep_ifvg.payload} on={(x) => x !== 'st-s-sweep'} symbol="US100" tf="1m" />).container.querySelector('[data-testid=st-s-sweep-report]')).toBeNull();
    expect(PATTERN_STUDIES.find((d) => d.id === 'st-s-sweep')?.name).toBe('Strategy 7 — Sweep + iFVG (US100 / US30 / US500, NY 09:30-11:00)');
    // Strategy 5 v2 says, for each order block it read, whether it was entered or why not — a touch alone is never an entry
    const v2 = render(<PatternReport data={scenarios.smc_confirm_open.payload} on={all} symbol="TEST" tf="1h" />).container;
    expect(v2.querySelector('[data-testid=st-s-smc2-days]')?.textContent).toMatch(/ENTRY BUY at the close of (\d\d-\d\d )?\d\d:\d\d: touched (\d\d-\d\d )?\d\d:\d\d, rejection candle (\d\d-\d\d )?\d\d:\d\d, confirmed/);
    expect(v2.querySelector('[data-testid=st-s-smc2-days]')?.textContent).toContain('each order block');
    expect(v2.querySelector('[data-testid=st-s-smc2-report]')?.textContent).toContain('smc-ob-v2');
    expect(labels('smc_confirm_open', 'st-s-smc2')).not.toMatch(/LIMIT|ZONE/);          // v2 has no resting order: the plan is the close that confirmed
    expect(labels('zigzag_leg', 'st-elliott')).toContain('Elliott');
    expect(labels('zigzag_leg', 'st-fib')).toContain('FIB 1.618');
    expect(labels('zigzag_leg', 'st-vp')).toContain('POC');
    expect(labels('zigzag_leg', 'st-avwap')).toContain('AVWAP');
  });

  it('ONH / ONL: the high is a solid line and the low a dashed one, each with its price, and what is true of it now', () => {
    const lines = (name: string) => buildPatternShapes((x) => x === 'st-onh', scenarios[name].payload).shapes.map((s) => s.k === 'seg' ? { label: s.label, dash: s.dash, faded: !!s.faded, t0: s.t0, t1: s.t1, flat: s.p0 === s.p1 } : null);
    // its label is never dropped when other studies' labels are in the way (it slides along its own line instead): found in a real browser, 17 Dec.
    // The high's label sits above its line and the low's below, so neither lies over the session's own candles.
    expect(buildPatternShapes((x) => x === 'st-onh', scenarios.us_index_open.payload).shapes.map((s) => s.k === 'seg' ? s.keep : null)).toEqual(['above', 'below']);
    // a finished overnight session whose low was taken by a wick and whose high was closed through: both said, both faded
    const done = scenarios.us_index_open.payload.overnight!;
    expect(lines('us_index_open')).toEqual([
      { label: 'ONH · 101.00 · broken (close)', dash: undefined, faded: true, t0: done.start, t1: null, flat: true },
      { label: 'ONL · 99.00 · SWEPT (wick)', dash: [6, 4], faded: true, t0: done.start, t1: null, flat: true }]);
    // the session still runs: "so far", never a finished level
    expect(lines('asia_sweep').map((x) => x?.label)).toEqual(['ONH · 100.20 · so far', 'ONL · 99.45 · so far']);
    // complete and untouched: the name and the price, nothing more
    expect(lines('zigzag_leg').map((x) => [x?.label, x?.faded])).toEqual([['ONH · 116.05', false], ['ONL · 99.95', false]]);
    expect(overnightLabel({ name: 'ONH', level: 42.78, time: 0, time_utc: '', status: 'unswept', status_at: null, status_at_utc: null }, true, 2)).toBe('ONH · 42.78');
    // no 15m bars for the session: nothing is drawn and the report says NOT AVAILABLE — never a level from other bars
    expect(lines('market_1h')).toEqual([]);
    const none = render(<PatternReport data={scenarios.market_1h.payload} on={all} symbol="TEST" tf="1h" />).container;
    expect(none.querySelector('[data-testid=st-onh-state]')?.textContent).toContain('NOT AVAILABLE'); expect(none.querySelector('[data-testid=st-onh-table]')).toBeNull();
    const rep = render(<PatternReport data={scenarios.us_index_open.payload} on={all} symbol="US100" tf="15m" />).container;
    expect(rep.querySelector('[data-testid=st-onh-session]')?.textContent).toContain('RANGE COMPLETE'); expect(rep.querySelector('[data-testid=st-onh-session]')?.textContent).toContain('UTC');
    expect(rep.querySelector('[data-testid=st-onh-table]')?.textContent).toMatch(/ONH · overnight high.*BROKEN by a close.*ONL · overnight low.*SWEPT by a wick/);
    expect(render(<PatternReport data={scenarios.asia_sweep.payload} on={all} symbol="TEST" tf="15m" />).container.querySelector('[data-testid=st-onh-session]')?.textContent).toContain('RANGE NOT COMPLETE');
    // switched off: no report and no line
    expect(render(<PatternReport data={scenarios.us_index_open.payload} on={(x) => x !== 'st-onh'} symbol="US100" tf="15m" />).container.querySelector('[data-testid=st-onh-report]')).toBeNull();
  });
});
