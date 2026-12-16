/**
 * macro-box-v1 — the five drawing rules the platform wrote for its macro readings (9 Dec 2026, platform 5.271).
 */
import { cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import type { MacroReadingsData, MacroRow } from '../api/types';
import { MACRO_NO_ANSWER, MacroReadingsView } from '../components/MacroReadings';
import raw from './macroReadingsFixture.json';      // a copy of adapter/tests/fixtures/macro_readings.json: the web image is built without the adapter folder

afterEach(cleanup);
const data = (rows: MacroRow[] = raw.rows as unknown as MacroRow[], over: Partial<MacroReadingsData> = {}): MacroReadingsData => ({ rule: 'macro-box-v1', state: 'ANSWERED', why: '', asked_at: '2026-12-09T15:06:30+00:00',
  ask_every_s: 120, platform_rule: 'macro-readings-v1', platform_as_of: raw.as_of, authority: raw.authority, bias_live: 1, bias_of: 3, rows, ...over });
const part = (sym: string, p: string) => screen.getByTestId(`macro-${sym}`).querySelector(`[data-part="${p}"]`) as HTMLElement;

describe('the macro readings', () => {
  it('one line per symbol, three parts kept apart', () => {
    render(<MacroReadingsView data={data()} error="" />);
    for (const s of ['DXY', 'US10Y', 'VIX']) for (const p of ['bias', 'official', 'bars']) expect(part(s, p)).toBeTruthy();
    expect(part('DXY', 'bias').textContent).toBe('bias LIVE neutral 0.1 h');
    expect(part('DXY', 'bars').textContent).toContain('own 15m bars LIVE');
    expect(screen.getByTestId('macro-DXY').textContent).toContain('AGREE');
  });
  it('an official value is a dated daily close: value, unit, date, freshness word, the label FRED daily — no trend colour, no arrow', () => {
    render(<MacroReadingsView data={data()} error="" />);
    const o = part('US10Y', 'official');
    expect(o.textContent).toBe('FRED daily 5.01 percent as of 2026-12-07 AGING · change +0.03');
    expect(o.innerHTML).not.toMatch(/class="[^"]*\b(good|bad|bullish|bearish)\b/); expect(o.textContent).not.toMatch(/[▲▼↑↓]|live/i);
    expect(part('DXY', 'official').textContent).toBe('FRED daily: none');
  });
  it('official STALE or NO_DATA: the state and its why — no number without its date', () => {
    const rows = JSON.parse(JSON.stringify(raw.rows)) as MacroRow[];
    rows[1].official = { ...rows[1].official!, state: 'STALE', freshness: 'STALE', why: 'the newest observation is 12 days old (limit 7): shown with its date, not as a current level' };
    rows[2].official = { ...rows[2].official!, state: 'NO_DATA', value: null, as_of: null, freshness: null, why: 'no observation of this series is stored' };
    render(<MacroReadingsView data={data(rows)} error="" />);
    expect(part('US10Y', 'official').textContent).toBe('FRED daily STALE · 5.01 percent as of 2026-12-07 · the newest observation is 12 days old (limit 7): shown with its date, not as a current level');
    expect(part('VIX', 'official').textContent).toBe('FRED daily NO DATA · no observation of this series is stored');
  });
  it('the bias state is printed as it is: STALE with no trend, NO ROW, NEVER POSTED — never neutral, never left out', () => {
    const rows = JSON.parse(JSON.stringify(raw.rows)) as MacroRow[];
    rows[0].bias = { ...rows[0].bias, state: 'NEVER_POSTED', trend: null, age_h: null };
    render(<MacroReadingsView data={data(rows)} error="" />);
    expect(part('US10Y', 'bias').textContent).toBe('bias STALE 41.1 h');
    expect(part('VIX', 'bias').textContent).toBe('bias NO ROW');
    expect(part('DXY', 'bias').textContent).toBe('bias NEVER POSTED');
    for (const s of ['US10Y', 'VIX', 'DXY']) expect(part(s, 'bias').textContent).not.toMatch(/neutral|bullish|bearish/);
  });
  it('witness DISAGREE is printed beside the trend, in the warning colour', () => {
    const rows = JSON.parse(JSON.stringify(raw.rows)) as MacroRow[];
    rows[0].own_bars = { ...rows[0].own_bars, state: 'STALE', age_min: 300 }; rows[0].witness = { word: 'DISAGREE', why: 'the bias stamp is fresh while the bars stopped 300 min ago' };
    render(<MacroReadingsView data={data(rows)} error="" />);
    const d = within(part('DXY', 'bias')).getByTestId('macro-disagree');
    expect(d.textContent).toContain('DISAGREE'); expect(d.className).toContain('warn');
  });
  it('the note price is its own small line under US10Y: named a price, never the yield, no arrow, printed as it comes', () => {
    const rows = (raw.rows as unknown as MacroRow[]).map((r) => (r.symbol !== 'US10Y' ? r : { ...r,
      own_bars: { ...r.own_bars, state: 'NONE', newest_bar: null, age_min: null, why: 'no yield bars are stored: the old bars of this name were a note price' },
      note_price: { symbol: 'UST10Y', meaning: 'the 10-year NOTE price; it moves opposite to the yield', bars: { tf: '15m', state: 'NONE', newest_bar: null, age_min: null, limit_min: 45, source: null, why: 'the reporter has not pushed it yet' } } }));
    const { rerender } = render(<MacroReadingsView data={data(rows)} error="" />);
    const line = screen.getByTestId('macro-US10Y-note-price');
    expect(line.textContent).toContain('note price UST10Y');
    expect(line.textContent).toContain('moves opposite to the yield');
    expect(line.textContent).toContain('15m bars NONE · the reporter has not pushed it yet');
    expect(line.textContent).not.toMatch(/[↑↓▲▼]|rising|falling|bullish|bearish/i);
    expect(line.querySelector('.good, .bad, .up, .down')).toBeNull();
    expect(screen.getByTestId('macro-US10Y').textContent).not.toContain('UST10Y');       // not folded into the yield's own line
    expect(part('US10Y', 'bars').textContent).toContain('NONE · no yield bars are stored');   // the why of NONE is on the line
    expect(screen.queryByTestId('macro-DXY-note-price')).toBeNull();
    const live = rows.map((r) => (r.symbol !== 'US10Y' ? r : { ...r, note_price: { ...r.note_price!, bars: { ...r.note_price!.bars, state: 'LIVE', age_min: 4, newest_bar: '2026-12-15T23:45:00+00:00', why: '' } } }));
    rerender(<MacroReadingsView data={data(live)} error="" />);
    expect(screen.getByTestId('macro-US10Y-note-price').getAttribute('data-state')).toBe('LIVE');
    expect(screen.getByTestId('macro-US10Y-note-price').textContent).not.toMatch(/\d{3}\.\d/);   // the line prints no price of its own making
  });
  it('no answer is said, and the last rows are not kept', () => {
    const { rerender } = render(<MacroReadingsView data={data()} error="HTTP 502" fallback={<span>DXY neutral · LIVE</span>} />);
    expect(screen.getByTestId('macro-readings').textContent).toContain(MACRO_NO_ANSWER);
    expect(screen.queryByTestId('macro-DXY')).toBeNull(); expect(screen.getByTestId('macro-fallback').textContent).toContain('DXY neutral · LIVE');
    rerender(<MacroReadingsView data={data([], { state: 'NO_ANSWER', why: 'SignalMesh gave no macro readings: 404' })} error="" />);
    expect(screen.getByTestId('macro-readings').textContent).toContain('404');
  });
});
