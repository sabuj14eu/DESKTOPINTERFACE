/**
 * OFFICIAL ACTUALS (platform 5.244). The calendar feed sends no actual; SignalMesh's macro engine holds the official
 * series' figure for the US indicators it tracks. The laws, each as a test:
 *  - the feed's own actual always wins and is never marked;
 *  - an official figure is shown only for a RELEASED event, with its source in brackets and a title that says it is not the feed's;
 *  - no official figure, or a malformed one, leaves the dash exactly as before.
 */
import { describe, expect, it } from 'vitest';
import { figure, officialFigure, officialLine, type CalEvent } from '../events';

const NOW = 1_800_000_000;
const ev = (over: Partial<CalEvent>): CalEvent => ({ id: 1, title: 'Non-Farm Employment Change', currency: 'USD', impact: 'high', event_time: '', epoch: NOW - 3600,
  forecast: '65K', previous: '50K', actual: null, affected_symbols: [], for_symbol: null, ...over });
const off = { value: 165, unit: 'K', source: 'FRED:PAYEMS period 2026-10-01', period: '2026-10-01', indicator: 'Non-Farm Payrolls' };

describe('official actuals', () => {
  it('prints the official figure with its source when the feed sent none', () => {
    const f = figure(ev({ official_actual: off }), 'actual', NOW, 'NONE');
    expect(f.text).toBe('165K (FRED)');
    expect(f.unknown).toBe(false);
    expect(f.title).toContain("NOT the feed's figure");
    expect(f.title).toContain('FRED:PAYEMS');
  });
  it('rounds to what a reader needs and keeps the sign', () => {
    expect(officialFigure(ev({ official_actual: { ...off, value: 0.292525, unit: '%' } }))!.text).toBe('0.29% (FRED)');
    expect(officialFigure(ev({ official_actual: { ...off, value: -0.425016, unit: '%' } }))!.text).toBe('-0.43% (FRED)');
    expect(officialFigure(ev({ official_actual: { ...off, value: 7.739, unit: 'M' } }))!.text).toBe('7.74M (FRED)');
    expect(officialFigure(ev({ official_actual: { ...off, value: 4.1, unit: '%' } }))!.text).toBe('4.1% (FRED)');
    expect(officialFigure(ev({ official_actual: { ...off, value: 701, unit: 'K' } }))!.text).toBe('701K (FRED)');
  });
  it("lets the feed's own actual win, unmarked", () => {
    const f = figure(ev({ actual: '160K', official_actual: off }), 'actual', NOW, 'SOME');
    expect(f.text).toBe('160K');
  });
  it('shows nothing official before the release, or from a malformed figure', () => {
    expect(figure(ev({ epoch: NOW + 3600, official_actual: off }), 'actual', NOW).text).toBe('—');
    expect(figure(ev({ official_actual: { ...off, source: '' } }), 'actual', NOW).text).toBe('—');
    expect(figure(ev({ official_actual: { ...off, value: Number.NaN } }), 'actual', NOW).text).toBe('—');
    expect(figure(ev({}), 'actual', NOW, 'NONE').text).toBe('—');
  });
  it('explains the bracket once, only when a row uses it', () => {
    const base = { state: 'OK' as const };
    expect(officialLine({ ...base, events: [ev({})] })).toBe('');
    expect(officialLine({ ...base, events: [ev({ actual: '160K', official_actual: off })] })).toBe('');
    expect(officialLine({ ...base, events: [ev({ official_actual: off })] })).toContain('official US series');
  });
});
