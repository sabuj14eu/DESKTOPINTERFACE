/**
 * radar-strip-v1 — the Asset Radar row of the toolbar:
 *  a. only SignalMesh's attention list is shown   b. a radar that is not LIVE lists nothing
 *  c. no answer is not "nothing to watch"         d. MOVING says the move is underway.
 */
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { RadarData, RadarRow } from '../api/types';
import { RADAR_FEED_STEP_MS, RADAR_NO_ANSWER, RadarStripView } from '../components/RadarStrip';
// @ts-expect-error — a Node built-in; the web tsconfig carries no Node types and the test only reads one file with it
import { readFileSync } from 'node:fs';

afterEach(() => { cleanup(); vi.useRealTimers(); });
const css: string = readFileSync('src/styles.css', 'utf8');     // vitest runs in web/ (scripts/check.sh, CI)

const row = (over: Partial<RadarRow>): RadarRow => ({ symbol: 'SILVER', state: 'BREAKOUT WATCH', direction: 'DOWN', direction_note: 'structure only', n_on: 3,
  summary: 'volatility compression · liquidity nearby · market structure', change_pct: -0.82, price: 30.412, group: 'METALS', bar_ts: '2026-12-17T14:30:00+00:00', since: '2026-12-17T14:00:00+00:00',
  evidence: [{ key: 'compression', label: 'Volatility compression', on: true, text: 'range4 p12 · realised vol p18 · ATR14/ATR100 0.71' },
    { key: 'buildup', label: 'Liquidity buildup', on: false, text: 'no untaken equal highs or lows' }, { key: 'structure', label: 'Market structure', on: null, text: 'not measured: too few swings' }], ...over });
const data = (rows: RadarRow[], over: Partial<RadarData> = {}): RadarData => ({ rule: 'radar-strip-v1', state: 'ANSWERED', why: '', asked_at: '2026-12-17T14:46:00+00:00', ask_every_s: 60,
  authority: 'DISPLAY ONLY', platform_rule: 'early-move-v1', radar_state: 'LIVE', platform_as_of: '2026-12-17T14:45:00+00:00', platform_age_s: 40, rows,
  feed: [{ ts: '2026-12-17T14:40:00+00:00', symbol: 'DOT', from: 'PREPARING', to: 'MOVING', price: 8.4, n_on: 1, direction: 'UP', summary: 'already moving up', telegram: true, capped: false }],
  measured: 7, not_measured: 1, left_out: 0, ...over });
const strip = () => screen.getByTestId('radar-strip');
const chips = () => screen.queryAllByTestId('radar-chip');
const view = (d: RadarData | null, error = '', onSymbol = vi.fn(), symbols = ['GOLD', 'SILVER', 'DOT']) =>
  render(<RadarStripView data={d} error={error} symbol="GOLD" symbols={symbols} onSymbol={onSymbol} />);

describe('the Asset Radar row', () => {
  it('shows each attention asset with its state, direction and change, and counts what was not measured', () => {
    view(data([row({ symbol: 'DOT', state: 'MOVING', direction: 'UP', change_pct: 10.24 }), row({})]));
    expect(chips().map((c) => c.textContent)).toEqual(['DOT ▲ · MOVING +10.24%', 'SILVER ▼ · BREAKOUT WATCH -0.82%']);
    expect(screen.getByTestId('radar-count').textContent).toBe('2 watching');
    expect(strip().textContent).toContain('7 measured'); expect(strip().textContent).toContain('1 not measured');
    expect(screen.getByTestId('radar-feed').textContent).toContain('DOT PREPARING → MOVING');
  });
  it('markets SignalMesh says are closed are counted as closed, apart from not measured; an older platform says nothing', () => {
    view(data([row({})], { closed: 30, not_measured: 1 }));
    expect(strip().textContent).toContain('7 measured · 30 market closed · 1 not measured');
    cleanup();
    view(data([row({})], { closed: null }));
    expect(strip().textContent).not.toContain('market closed');
  });

  it('a click on an asset opens its chart; an asset the terminal does not list cannot be clicked and says why', () => {
    const on = vi.fn();
    view(data([row({ symbol: 'DOT', state: 'MOVING', direction: 'UP' }), row({ symbol: 'ZZZ' })]), '', on);
    fireEvent.click(chips()[0]); expect(on).toHaveBeenCalledWith('DOT');
    expect((chips()[1] as HTMLButtonElement).disabled).toBe(true);
    expect(chips()[1].getAttribute('title')).toContain('no chart to open');
  });
  it('MOVING says the move is underway, an unknown direction is "unconfirmed", and the hover text is display only', () => {
    view(data([row({ symbol: 'DOT', state: 'MOVING', direction: 'UP', direction_note: 'measured: the sign of the move' }), row({ direction: null, direction_note: 'unconfirmed: structure is not directional' })]));
    expect(chips()[0].getAttribute('title')).toContain('not an early warning');
    expect(chips()[1].textContent).toBe('SILVER · BREAKOUT WATCH -0.82%');                 // no arrow without a measured direction
    const tt = chips()[1].getAttribute('title') || '';
    expect(tt).toContain('Direction: unconfirmed'); expect(tt).toContain('✓ Volatility compression'); expect(tt).toContain('— Market structure: not measured');
    expect(tt).toContain('not a signal'); expect(tt).toContain('not validated');
  });
  it('a radar that is not LIVE lists nothing and prints SignalMesh\'s word', () => {
    view(data([], { radar_state: 'STALE', why: "SignalMesh's radar reads STALE — nothing is listed" }));
    expect(strip().textContent).toBe('ASSET RADAR: STALE — nothing is listed'); expect(chips()).toHaveLength(0);
  });
  it('no answer is not "nothing to watch", and the last list is not kept once a read has failed', () => {
    const { rerender } = view(data([row({})]), 'HTTP 502');
    expect(strip().textContent).toBe(RADAR_NO_ANSWER); expect(chips()).toHaveLength(0);
    rerender(<RadarStripView data={data([], { state: 'NO_ANSWER', why: 'SignalMesh gave no radar answer: 404' })} error="" symbol="GOLD" symbols={[]} onSymbol={vi.fn()} />);
    expect(strip().textContent).toBe(RADAR_NO_ANSWER); expect(strip().querySelector('[title]')?.getAttribute('title')).toContain('404');
  });
  it('an empty LIVE radar says so in words; switched off or not read yet draws no row', () => {
    const { container, rerender } = view(data([], { feed: [] }));
    expect(screen.getByTestId('radar-none').textContent).toBe('no asset shows early-move evidence');
    rerender(<RadarStripView data={data([], { state: 'OFF' })} error="" symbol="GOLD" symbols={[]} onSymbol={vi.fn()} />);
    expect(container.firstChild).toBeNull();
    rerender(<RadarStripView data={null} error="" symbol="GOLD" symbols={[]} onSymbol={vi.fn()} />);
    expect(container.firstChild).toBeNull();
  });
});

// The release after the row first ran on the box — Shyam, 17 Dec, looking at it: "this slider text very hard to read" · "all show red color".
describe('the Asset Radar row can be read', () => {
  const change = (hm: string, symbol: string, from: string, to: string, direction: string | null = null, summary = '') =>
    ({ ts: `2026-12-17T${hm}:00+00:00`, symbol, from, to, price: 1, n_on: 2, direction, summary, telegram: false, capped: false });
  const feed = [change('19:49', 'NVDA', 'MOVING', 'QUIET'), change('19:48', 'BNB', 'EARLY WATCH', 'PREPARING', null, 'volatility compression'), change('19:45', 'ANT', 'PREPARING', 'MOVING', 'UP')];
  const shown = () => (screen.getByTestId('radar-feed').textContent || '').replace(/\s+/g, ' ');

  it('the changes stand still: one whole change at a time, the next after the step, and nothing slides', () => {
    vi.useFakeTimers();
    view(data([row({})], { feed }));
    expect(shown()).toBe('change 1/3 19:49 NVDA MOVING → QUIET');
    act(() => { vi.advanceTimersByTime(RADAR_FEED_STEP_MS - 1); }); expect(shown()).toContain('change 1/3');     // it does not move before the step
    act(() => { vi.advanceTimersByTime(1); }); expect(shown()).toBe('change 2/3 19:48 BNB EARLY WATCH → PREPARING');
    act(() => { vi.advanceTimersByTime(RADAR_FEED_STEP_MS); }); expect(shown()).toBe('change 3/3 19:45 ANT PREPARING → MOVING ▲');
    act(() => { vi.advanceTimersByTime(RADAR_FEED_STEP_MS); }); expect(shown()).toContain('change 1/3');         // and round again
    expect(screen.getByTestId('radar-feed').querySelector('.radar-feed-run')).toBeNull();
    expect(css).not.toMatch(/radar-slide|radar-feed-run/); expect(css.split('\n').filter((l: string) => /^\.radar|\.bar-row\.radar/.test(l)).join('\n')).not.toMatch(/animation|@keyframes|transform/);
  });
  it('a change waits while the mouse is on it, and every change with its evidence is in the hover text', () => {
    vi.useFakeTimers();
    view(data([row({})], { feed }));
    fireEvent.mouseEnter(screen.getByTestId('radar-feed'));
    act(() => { vi.advanceTimersByTime(RADAR_FEED_STEP_MS * 3); }); expect(shown()).toContain('change 1/3');
    fireEvent.mouseLeave(screen.getByTestId('radar-feed'));
    act(() => { vi.advanceTimersByTime(RADAR_FEED_STEP_MS); }); expect(shown()).toContain('change 2/3');
    const tt = screen.getByTestId('radar-feed').getAttribute('title') || '';
    expect(tt).toContain('19:49 NVDA MOVING → QUIET'); expect(tt).toContain('19:48 BNB EARLY WATCH → PREPARING (volatility compression)'); expect(tt).toContain('19:45 ANT PREPARING → MOVING');
  });
  it('a new change is shown first, at once; with "reduce motion" the row does not step', () => {
    vi.useFakeTimers();
    const { rerender } = view(data([row({})], { feed }));
    act(() => { vi.advanceTimersByTime(RADAR_FEED_STEP_MS); }); expect(shown()).toContain('change 2/3');
    rerender(<RadarStripView data={data([row({})], { feed: [change('19:52', 'USDCAD', 'QUIET', 'PREPARING', 'UP'), ...feed] })} error="" symbol="GOLD" symbols={['SILVER']} onSymbol={vi.fn()} />);
    expect(shown()).toBe('change 1/4 19:52 USDCAD QUIET → PREPARING ▲');
    cleanup(); vi.stubGlobal('matchMedia', (q: string) => ({ matches: /reduce/.test(q), addEventListener() {}, removeEventListener() {} }));
    view(data([row({})], { feed }));
    act(() => { vi.advanceTimersByTime(RADAR_FEED_STEP_MS * 4); }); expect(shown()).toContain('change 1/3');
    vi.unstubAllGlobals();
  });
  it('a colour says one thing: the frame is the stage, green and red are the direction and the sign of the number', () => {
    view(data([row({ symbol: 'DOT', state: 'MOVING', direction: 'UP', change_pct: 10.24 }), row({ symbol: 'XRP', state: 'MOVING', direction: 'DOWN', change_pct: -3.9 }),
      row({ symbol: 'BNB', state: 'PREPARING', direction: null, change_pct: 0 }), row({}), row({ symbol: 'EURGBP', state: 'EARLY WATCH', direction: 'UP', change_pct: null })], { feed }));
    const c = chips();
    expect(c.map((x) => x.className.replace(/^radar-chip /, ''))).toEqual(['moving', 'moving', 'preparing', 'breakout', 'early']);
    expect(c[0].querySelector('.radar-up')?.textContent).toBe(' ▲'); expect(c[0].querySelectorAll('.radar-up')[1]?.textContent).toBe(' +10.24%');
    expect(c[1].querySelector('.radar-down')?.textContent).toBe(' ▼'); expect(c[1].querySelectorAll('.radar-down')[1]?.textContent).toBe(' -3.90%');
    expect(c[2].querySelector('.radar-up, .radar-down')).toBeNull(); expect(c[2].querySelector('.radar-flat')?.textContent).toBe(' 0.00%');   // no measured direction: no colour of one
    expect(c[4].textContent).toBe('EURGBP ▲ · EARLY WATCH');
    const rule = (sel: string) => css.split('\n').find((l: string) => l.includes(sel)) || '';
    expect(rule('.radar-chip.moving')).not.toMatch(/#fb7185|244,63,94/);                // MOVING is not red: red is a direction
    const colour = (cls: string) => new RegExp(`\\.radar-chip\\.${cls} \\{ color: (#[0-9a-f]{6})`).exec(css)?.[1];
    expect(new Set(['early', 'preparing', 'breakout', 'moving'].map(colour)).size).toBe(4);
    expect(rule('.radar-up {')).toContain('#34d399'); expect(rule('.radar-down {')).toContain('#fb7185');
  });
});

describe('the Asset Radar in the full-screen chart', () => {
  it('is drawn inline (no row of its own) with the same assets and without the sliding changes', () => {
    render(<RadarStripView data={data([row({})])} error="" symbol="GOLD" symbols={['SILVER']} onSymbol={vi.fn()} inline />);
    expect(strip().tagName).toBe('SPAN'); expect(strip().className).toBe('radar-inline'); expect(strip().getAttribute('data-form')).toBe('inline');
    expect(chips().map((c) => c.textContent)).toEqual(['SILVER ▼ · BREAKOUT WATCH -0.82%']); expect(screen.queryByTestId('radar-feed')).toBeNull();
  });
});
