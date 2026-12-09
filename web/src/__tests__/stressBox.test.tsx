/**
 * stress-box-v1 — the four rules the platform wrote for the box (8 Dec 2026):
 *  a. UNKNOWN is not NORMAL   b. the coverage is printed with the word   c. the date is printed   d. no answer is not a word.
 */
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import type { StressData, StressRow } from '../api/types';
import { STRESS_NO_ANSWER, StressBoxView, stressAgeDays } from '../components/StressBox';

afterEach(cleanup);

const row = (over: Partial<StressRow>): StressRow => ({ symbol: 'GOLD', state: 'ANSWERED', word: 'ELEVATED', display: 'ELEVATED (1 of 3 indicators measured)', text: 'Market pressure increasing.',
  coverage: '1 of 3 indicators measured', driver: 'GOLD_VOL', as_of: '2026-12-07', module: 'METALS', module_label: 'Metals', stored_as: 'GOLD', why: '',
  indicators: [{ key: 'GOLD_VOL', name: 'Gold volatility', state: 'MEASURED', word: 'ELEVATED', value: 0.0142, unit: null, as_of: '2026-12-07', age_days: 2, pct: 93.4, n: 2480, history_from: '2016-12-12', source: 'candle table: GOLD 1d', added: true, why: '' },
    { key: 'COMEX_STOCKS', name: 'COMEX', state: 'NO_SOURCE', word: null, value: null, unit: null, as_of: null, age_days: null, pct: null, n: 0, history_from: null, source: null, added: false, why: 'no source is connected' }],
  blind: [{ key: 'COMEX_STOCKS', state: 'NO_SOURCE', why: 'no source is connected' }], ...over });
const data = (rows: StressRow[], over: Partial<StressData> = {}): StressData => ({ rule: 'stress-box-v1', state: 'ANSWERED', why: '', asked_at: '2026-12-09T11:30:00+00:00', ask_every_s: 300,
  authority: 'DISPLAY ONLY', platform_rule: 'stress-monitor-v1', platform_computed_at: null, platform_coverage: null, assets: rows, ...over });
const box = () => screen.getByTestId('stress-box');

describe('the Stress Monitor box', () => {
  it('prints the word WITH its coverage, as SignalMesh sent it, and the date', () => {
    render(<StressBoxView symbol="GOLD" data={data([row({})])} error="" />);
    expect(box().textContent).toContain('ELEVATED (1 of 3 indicators measured)');
    expect(screen.getByTestId('stress-date').textContent).toMatch(/as of 2026-12-07 \(\d+ d old\)/);
    expect(box().className).toContain('elevated');
    expect(box().getAttribute('title')).toContain('decided by GOLD_VOL');
    expect(box().getAttribute('title')).toContain('COMEX_STOCKS: not measured (NO_SOURCE)');
    expect(box().getAttribute('title')).toContain('not a signal');
  });
  it('the hover text names the oldest reading, an aging one, and a descriptive one as giving no word', () => {
    const ratio = { key: 'GOLD_SILVER_RATIO', name: 'ratio', state: 'DESCRIPTIVE', word: null, value: 83.36, unit: null, as_of: '2026-12-08', age_days: 1, pct: 56.2, n: 2496, history_from: '2016-12-12', source: 'candle table', added: true, why: 'descriptive', freshness: 'FRESH', descriptive: true };
    const r = row({ basis: 'own', descriptive: [ratio] }); r.indicators[0] = { ...r.indicators[0], freshness: 'AGING' };
    render(<StressBoxView symbol="GOLD" data={data([r])} error="" />);
    const tt = box().getAttribute('title') || '';
    expect(tt).toContain("GOLD's own word"); expect(tt).toContain('2026-12-07 (AGING)');
    expect(tt).toContain('GOLD_SILVER_RATIO: descriptive, gives no word'); expect(tt).toContain('OLDEST reading behind the word (2026-12-07)');
  });
  it('UNKNOWN has its own look and says "not measured" — never the look of NORMAL', () => {
    render(<StressBoxView symbol="US10Y" data={data([row({ symbol: 'US10Y', word: 'UNKNOWN', display: 'UNKNOWN (0 of 3 indicators measured)', as_of: null, driver: null })])} error="" />);
    expect(box().className).toContain('unknown'); expect(box().className).not.toContain('normal');
    expect(box().textContent).toContain('UNKNOWN (0 of 3 indicators measured) · not measured');
    expect(screen.getByTestId('stress-date').textContent).toContain('no date');
  });
  it('no answer is not a word: a failed read, a failed call upstream, a missing name', () => {
    const { rerender } = render(<StressBoxView symbol="GOLD" data={data([row({})])} error="HTTP 502" />);       // the last word is NOT kept once a read has failed
    expect(box().textContent).toBe(STRESS_NO_ANSWER); expect(box().getAttribute('data-word')).toBe('NO_ANSWER');
    rerender(<StressBoxView symbol="GOLD" data={data([], { state: 'NO_ANSWER', why: 'SignalMesh gave no stress answer: 404' })} error="" />);
    expect(box().textContent).toBe(STRESS_NO_ANSWER); expect(box().getAttribute('title')).toContain('404');
    rerender(<StressBoxView symbol="EURUSD" data={data([row({})])} error="" />);                                 // GOLD answered, EURUSD is not in the answer
    expect(box().textContent).toBe(STRESS_NO_ANSWER);
    rerender(<StressBoxView symbol="GOLD" data={data([row({ state: 'NO_ANSWER', word: null, display: STRESS_NO_ANSWER })])} error="" />);
    expect(box().textContent).toBe(STRESS_NO_ANSWER); expect(box().className).not.toContain('normal');
  });
  it('the menu-bar form is short: word, coverage as 1/3, age — the full display and the date are the hover text', () => {
    render(<StressBoxView symbol="GOLD" data={data([row({ measured: 1, of: 3 })])} error="" compact />);
    expect(box().textContent).toMatch(/^STRESS ELEVATED 1\/3 · \d+ d old$/);
    expect(box().getAttribute('title')).toContain('ELEVATED (1 of 3 indicators measured) · as of 2026-12-07');
    cleanup();
    render(<StressBoxView symbol="GOLD" data={data([row({ word: 'UNKNOWN', display: 'UNKNOWN (0 of 2 indicators measured)', measured: 0, of: 2, as_of: null })])} error="" compact />);
    expect(box().textContent).toBe('STRESS UNKNOWN 0/2 · not measured · no date'); expect(box().className).toContain('unknown');
    cleanup();
    render(<StressBoxView symbol="GOLD" data={data([row({})])} error="" compact />);                              // an older answer without the count: the full display
    expect(box().textContent).toContain('ELEVATED (1 of 3 indicators measured)');
    cleanup();
    render(<StressBoxView symbol="GOLD" data={data([row({ measured: 1, of: 3 })])} error="HTTP 502" compact />);
    expect(box().textContent).toBe(STRESS_NO_ANSWER);
  });
  it('switched off, or not read yet: no box at all', () => {
    const { container, rerender } = render(<StressBoxView symbol="GOLD" data={data([], { state: 'OFF' })} error="" />);
    expect(container.firstChild).toBeNull();
    rerender(<StressBoxView symbol="GOLD" data={null} error="" />);
    expect(container.firstChild).toBeNull();
  });
  it('the age is whole UTC days, and a missing date is no age', () => {
    const now = Date.parse('2026-12-09T11:30:00Z');
    expect(stressAgeDays('2026-12-07', now)).toBe(2); expect(stressAgeDays('2026-12-09', now)).toBe(0);
    expect(stressAgeDays(null, now)).toBeNull(); expect(stressAgeDays('yesterday', now)).toBeNull();
  });
});
