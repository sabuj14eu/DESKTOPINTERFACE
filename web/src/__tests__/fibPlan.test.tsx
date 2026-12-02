import { describe, expect, it } from 'vitest';
import { render } from '@testing-library/react';
import doc from './fixtures/study_payloads.json';
import PatternReport from '../components/PatternReport';
import { PATTERN_NOTE, PATTERN_STUDIES, PLAN_COLOR, PLAN_STYLE, buildPatternShapes, fibPlanShown, studyTag, type FibPlan, type PShape, type PatternData } from '../patterns';

// THE FIBONACCI PLAN (fib-plan-v1) ON THE CHART AND IN THE TABLE. The payloads are the adapter's own, from series drawn for it
// (adapter/tests/study_series.py: fib_plan_open — C confirmed, price still under B; fib_plan_passed — price went through B before
// C could be confirmed). Shyam: "Fib indicators do not show entry, sl, tp".
const scenarios = doc.scenarios as unknown as Record<string, { payload: PatternData }>;
const onlyFib = (id: string) => id === 'st-fib';
type Seg = Extract<PShape, { k: 'seg' }>;
const segs = (d: PatternData) => buildPatternShapes(onlyFib, d).shapes.filter((s): s is Seg => s.k === 'seg');
const planSegs = (d: PatternData) => segs(d).filter((s) => ['entry', 'SL', 'TP1', 'TP2'].includes(s.level ?? ''));
const marks = (d: PatternData) => buildPatternShapes(onlyFib, d).shapes.filter((s) => s.k === 'mark' && /STOP/.test(s.text)) as Extract<PShape, { k: 'mark' }>[];

describe('Fibonacci extension — the entry / SL / TP plan', () => {
  it('an open plan: entry white, SL red, TP1 and TP2 green, from the bar that made it to its expiry, tagged "Fib ext", hypothetical', () => {
    const d = scenarios.fib_plan_open.payload; const x = fibPlanShown(d.fib!.plans).plan!;
    expect(x.word).toBe('BUY STOP'); expect(x.status).toBe('WAITING FOR ENTRY'); expect(fibPlanShown(d.fib!.plans).gone).toBe(false);
    const lines = planSegs(d);
    expect(lines.map((s) => s.level)).toEqual(['entry', 'SL', 'TP1', 'TP2']);
    for (const s of lines) {
      const level = s.level as 'entry' | 'SL' | 'TP1' | 'TP2';
      expect(s.color).toBe(PLAN_COLOR[level]); expect(s.dash).toEqual(PLAN_STYLE[level].dash);
      expect(s.t0).toBe(x.made_bar); expect(s.t1).toBe(x.expires_time); expect(s.faded).toBeFalsy();
      expect(s.tag).toBe('Fib ext'); expect(s.tagColor).toBe(studyTag('st-fib').tagColor); expect(s.label).toContain('hypothetical');
    }
    expect(lines.map((s) => s.p0)).toEqual([x.entry, x.sl, x.tp1, x.tp2]);
    expect(lines[0].label).toContain('BUY STOP entry'); expect(lines[0].label).toContain('WAITING FOR ENTRY');
    expect(x.sl).toBeLessThan(x.entry); expect(x.entry).toBeLessThan(x.tp1); expect(x.tp1).toBeLessThan(x.tp2);
    // the plan's levels are the study's own: entry = B, stop = C, targets = the 1.0 and 1.618 extension lines already drawn
    expect(x.entry).toBeCloseTo(d.fib!.b!.price, 6); expect(x.sl).toBeCloseTo(d.fib!.c!.price, 6);
    expect(x.tp1).toBeCloseTo(d.fib!.levels!.find((l) => l.ratio === 1)!.price, 6); expect(x.tp2).toBeCloseTo(d.fib!.levels!.find((l) => l.ratio === 1.618)!.price, 6);
  });

  it('the extension levels, the invalidation line and the A-B-C polyline stay as they were', () => {
    const d = scenarios.fib_plan_open.payload; const all = buildPatternShapes(onlyFib, d).shapes;
    expect(segs(d).filter((s) => s.level === 'target')).toHaveLength(6);
    expect(segs(d).filter((s) => s.level === 'invalid').map((s) => s.label)[0]).toContain('invalid on a close beyond C');
    expect(all.filter((s) => s.k === 'path')).toHaveLength(1);
    expect(all.filter((s) => s.k === 'mark').map((s) => (s.k === 'mark' ? s.text : '')).slice(0, 3)).toEqual(['A', 'B', 'C']);
    // with no plan in the payload (an older adapter) the study draws exactly what it drew before
    const old = { ...d, fib: { ...d.fib!, plans: undefined } } as PatternData;
    expect(buildPatternShapes(onlyFib, old).shapes).toEqual(all.filter((s) => !(s.k === 'seg' && ['entry', 'SL', 'TP1', 'TP2'].includes(s.level ?? '')) && !(s.k === 'mark' && /STOP/.test(s.text))));
  });

  it('entry already passed: the four lines are drawn faded and the label says it is not recorded', () => {
    const d = scenarios.fib_plan_passed.payload; const { plan: x, gone } = fibPlanShown(d.fib!.plans);
    expect(gone).toBe(true); expect(x!.passed).toBe(true); expect(x!.recordable).toBe(false);
    const lines = planSegs(d);
    expect(lines).toHaveLength(4); expect(lines.every((s) => s.faded)).toBe(true);
    expect(lines[0].label).toContain('ENTRY ALREADY PASSED — not recorded');
    const { container } = render(<PatternReport data={d} on={onlyFib as never} symbol="TEST" tf="15m" />);
    expect(container.querySelector('[data-testid=st-fib-plan-table]')!.textContent).toContain('ENTRY ALREADY PASSED — not recorded');
    expect(container.querySelector('[data-testid=st-fib-plan]')!.textContent).toContain('1 with the entry already passed');
  });

  it('every older plan is one small faded mark on the bar that made it, with its outcome; only the newest unfinished one has lines', () => {
    const d = scenarios.fib_plan_open.payload; const open = fibPlanShown(d.fib!.plans).plan!;
    const older: FibPlan[] = [
      { ...open, made_bar: open.made_bar - 9000, status: 'TP1 HIT, THEN SL', done: true },
      { ...open, made_bar: open.made_bar - 5400, side: 'SHORT', word: 'SELL STOP', status: 'ENTRY ALREADY PASSED — not recorded', done: true, passed: true, recordable: false },
    ];
    const two = { ...d, fib: { ...d.fib!, plans: [...older, open] } } as PatternData;
    expect(planSegs(two)).toHaveLength(4); expect(planSegs(two)[0].t0).toBe(open.made_bar);
    const m = marks(two);
    expect(m.map((s) => s.text)).toEqual(['BUY STOP · TP1 HIT, THEN SL', 'SELL STOP · ENTRY ALREADY PASSED — not recorded']);
    expect(m.map((s) => s.t)).toEqual(older.map((x) => x.made_bar)); expect(m.every((s) => s.faded)).toBe(true);
    // nothing open and the newest plan finished in the ordinary way: marks only, no lines
    const done = { ...d, fib: { ...d.fib!, plans: [older[1], older[0]] } } as PatternData;
    expect(planSegs(done)).toHaveLength(0); expect(marks(done)).toHaveLength(2);
    // the set on screen can be NONE while earlier plans exist: their marks and the table are still shown
    const none = { ...d, fib: { state: 'NONE', note: 'no A-B-C', plans: [older[1], older[0]], method_version: 'fib-plan-v1', plan_note: d.fib!.plan_note, plan_horizon_bars: 60 } } as PatternData;
    expect(marks(none)).toHaveLength(2); expect(segs(none)).toHaveLength(0);
    const { container } = render(<PatternReport data={none} on={onlyFib as never} symbol="TEST" tf="15m" />);
    expect(container.querySelector('[data-testid=st-fib-state]')).not.toBeNull();
    expect(container.querySelectorAll('[data-testid=st-fib-plan-table] tbody tr')).toHaveLength(2);
  });

  it('the table: plan rows with entry, SL, TP1, TP2, R:R, expiry and status; the method, the caveat and the journal record line', () => {
    const d = scenarios.fib_plan_open.payload; const x = fibPlanShown(d.fib!.plans).plan!;
    const { container } = render(<PatternReport data={d} on={onlyFib as never} symbol="TEST" tf="15m" />);
    const box = container.querySelector('[data-testid=st-fib-plan]')!;
    expect([...box.querySelectorAll('th')].map((t) => t.textContent)).toEqual(['Made', 'Plan', 'Entry (B)', 'SL (C)', 'TP1 (1.0)', 'TP2 (1.618)', 'R:R', 'Expires', 'Status']);
    const row = box.querySelector('[data-testid=st-fib-plan-shown]')!;
    expect(row.textContent).toContain('BUY STOP'); expect(row.textContent).toContain(`${x.rr1} / ${x.rr2}`); expect(row.textContent).toContain('WAITING FOR ENTRY');
    for (const v of [x.entry, x.sl, x.tp1, x.tp2]) expect(row.textContent).toContain(v.toFixed(d.decimals));
    expect(box.textContent).toContain('fib-plan-v1');
    expect(box.textContent).toContain('unproven — judged only on its own recorded live rows; under 20 is luck, about 100 to judge');
    expect(box.textContent).toContain('HYPOTHETICAL ANALYSIS LEVEL'); expect(box.textContent).toContain('within 60 bars');
    expect(container.querySelector('[data-testid=st-record-fib-plan]')!.textContent).toContain('RECORD');
    expect(container.textContent).not.toMatch(/undefined|NaN/);
    // the six-level table is untouched
    expect(container.querySelectorAll('[data-testid=st-fib-levels] tbody tr')).toHaveLength(6);
    // a plan the journal does not record for a reason other than a passed entry says so in its row
    const unsettled = { ...d, fib: { ...d.fib!, plans: [{ ...x, settled: false, recordable: false }] } } as PatternData;
    expect(render(<PatternReport data={unsettled} on={onlyFib as never} symbol="TEST" tf="15m" />).container.querySelector('[data-testid=st-fib-plan-table]')!.textContent).toContain('not recorded (its A-B-C starts at the first pivot of the loaded bars)');
    // no plan in the loaded bars: said, not left blank
    const empty = { ...d, fib: { ...d.fib!, plans: [] } } as PatternData;
    expect(render(<PatternReport data={empty} on={onlyFib as never} symbol="TEST" tf="15m" />).container.querySelector('[data-testid=st-fib-plan-state]')!.textContent).toContain('NONE');
  });

  it('the menu and the note say the study now shows a plan and that it is recorded', () => {
    const st = PATTERN_STUDIES.find((s) => s.id === 'st-fib')!;
    expect(st.name).toContain('entry / SL / TP plan'); expect(st.short).toBe('Fib ext');
    for (const part of ['STOP entry at B', 'SL at C', 'TP1 at the 1.0 extension', 'TP2 at 1.618', 'fib-plan-v1', 'unproven']) expect(st.what).toContain(part);
    expect(PATTERN_NOTE).toContain('Fibonacci entry / SL / TP plan are recorded');
  });
});
