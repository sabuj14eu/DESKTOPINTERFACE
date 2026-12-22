import { describe, expect, it } from 'vitest';
import doc from './fixtures/study_payloads.json';
import { PLAN_NOT_YET, PLAN_REACHED, SWING_ENTERED, buildPatternShapes, planLive, swingLive, type PShape, type PatternData } from '../patterns';

// plan-live-v1 — Shyam, 22 Dec 2026: "entry should write waiting, tp1 write reach so i can understand it is live".
// The words on a study plan's lines come from the plan's OWN status (the adapter's score of closed bars), never from the live price.
const scenarios = doc.scenarios as unknown as Record<string, { payload: PatternData }>;
type Seg = Extract<PShape, { k: 'seg' }>;
const lines = (name: string, id: string) => (buildPatternShapes((x: string) => x === id, scenarios[name].payload).shapes.filter((s) => s.k === 'seg' && !!s.label && ['entry', 'SL', 'TP1', 'TP2'].includes(s.level ?? '')) as Seg[]);
const label = (ls: Seg[], level: string) => ls.find((s) => s.level === level)?.label ?? '';

describe('the live word on a study plan (plan-live-v1)', () => {
  it('says REACHED only when the status says TP1 was hit, "not reached yet" only when the plan is entered, and nothing otherwise', () => {
    expect(planLive('TP1', 'TP1 HIT · open for TP2')).toBe(` · ${PLAN_REACHED}`);
    expect(planLive('TP1', 'TP1 HIT, THEN SL')).toBe(` · ${PLAN_REACHED}`);
    expect(planLive('TP1', 'ENTERED · open')).toBe(` · ${PLAN_NOT_YET}`);
    for (const waiting of ['WAITING FOR ENTRY', 'WAITING FOR THE ZONE', 'WAITING FOR THE ENTRY', 'EXPIRED (never entered)', 'NOT VALID (x)', 'OPEN', '', null, undefined])
      expect(planLive('TP1', waiting)).toBe('');                                  // a word that does not say is not read as "entered"
    for (const other of ['entry', 'SL', 'TP2']) expect(planLive(other, 'TP1 HIT · open for TP2')).toBe('');
  });

  it('a plan that waits: the entry line says WAITING and the TP1 line says nothing — a price above TP1 is not "reached"', () => {
    const ls = lines('fib_plan_open', 'st-fib');
    expect(label(ls, 'entry')).toContain('WAITING FOR ENTRY');
    expect(label(ls, 'TP1')).toMatch(/^TP1 [\d.]+ · hypothetical$/);
  });

  it('a plan whose TP1 was hit: its TP1 line says REACHED and its entry line carries the status', () => {
    const ls = lines('zigzag_leg', 'st-fib');
    expect(label(ls, 'entry')).toContain('TP1 HIT · open for TP2');
    expect(label(ls, 'TP1')).toContain(PLAN_REACHED); expect(label(ls, 'TP2')).not.toContain(PLAN_REACHED); expect(label(ls, 'SL')).not.toContain(PLAN_REACHED);
  });

  it('an entered plan of a strategy study: TP1 says "not reached yet"', () => {
    const ls = lines('sweep_ifvg', 'st-s-sweep');
    expect(label(ls, 'entry')).toContain('ENTERED · open');
    expect(label(ls, 'TP1')).toContain(PLAN_NOT_YET); expect(label(ls, 'TP1')).toContain('hypothetical');
  });

  it('a swing setup enters at its bar close: the bare word OPEN is spelled out, every other status is left as it is', () => {
    expect(swingLive('OPEN')).toBe(SWING_ENTERED); expect(swingLive('SL HIT')).toBe('SL HIT'); expect(swingLive(null)).toBe('');
    const ls = lines('market_1h', 'st-swing');
    expect(label(ls, 'entry')).toContain(SWING_ENTERED);
    expect(label(ls, 'TP1')).toContain(PLAN_NOT_YET);
  });
});
