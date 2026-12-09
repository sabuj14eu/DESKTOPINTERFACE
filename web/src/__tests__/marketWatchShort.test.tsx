/** Market watch, SHORT view (Shyam, 6 Dec 2026: "too much text … need short"). One line a row when the price is live; one short
 *  word under the price when it is not (a price that is not live is never printed bare). Every sentence the DETAIL view prints is
 *  still there as hover text, and one press brings the detail rows back. */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { Instrument, MarketWatchRow } from '../api/types';
import MarketWatch, { shortState } from '../components/MarketWatch';

afterEach(cleanup);
beforeEach(() => localStorage.clear());
const base = { decimals: 2, price: 3793.82, price_kind: 'last_closed_1m', price_ts: null, bar_close_ts: null, price_tf: '1m', age_min: 1, since_close_min: 1,
  freshness: { state: 'LIVE', detail: '' }, source: 'MT5 reporter', source_kind: 'mt5_reporter', source_warning: '', change_pct: 0.12, change_basis: '', bias: 'bullish',
  engine_status: 'WAIT', summary: 'WAIT', direction: 'BUY', lane_decision: 'UNKNOWN', error: '', category: 'metals', symbol: 'GOLD', feed_state: 'LIVE' } as unknown as MarketWatchRow;
const REASON = 'bullish bias gives a buy zone, but the brain has sent no confirmed entry — a zone is context, not a trade';
const closed = { ...base, freshness: { state: 'STALE', detail: 'older than the limit' }, since_close_min: 42.5 * 60, change_pct: null, feed_state: 'MARKET CLOSED', feed_note: 'SignalMesh market clock: closed',
  market_status: { reopens_in: '5h 31m' }, plan_reason: REASON } as unknown as MarketWatchRow;
const show = (rows: MarketWatchRow[]) => render(<MarketWatch rows={rows} instruments={[] as Instrument[]} selected="" onSelect={() => {}} error="" rule="the price rule" />);
const rowText = (sym: string) => screen.getByTestId(`plan-${sym}`).closest('tr')!.textContent ?? '';

describe('market watch short view', () => {
  it('a live row is one short line: mark, symbol, price, change, plan and side — no sentence', () => {
    show([base]);
    expect(rowText('GOLD')).toBe('▲GOLD3793.82+0.12%WAITBUY');
    expect(screen.queryByTestId('feed-GOLD')).toBeNull();
    expect(screen.getByTestId('bias-GOLD').className).toContain('good');
  });

  it("Shyam's weekend GOLD row: 'CLOSED · opens 5h 31m' under a greyed price, the long sentences only in the hover text", () => {
    show([closed]);
    expect(rowText('GOLD')).toBe('▲GOLD3793.82CLOSED · opens 5h 31m—WAITBUY');
    const price = screen.getByTestId('feed-GOLD').closest('td')!;
    expect(price.querySelector('.notlive')).not.toBeNull();                                         // the price is greyed: last price, not live
    expect(price.getAttribute('title')).toContain('STALE');
    expect(price.getAttribute('title')).toContain('closed 42.5h ago');
    expect(price.getAttribute('title')).toContain('MARKET CLOSED · reopens in 5h 31m · last price, not live');
    expect(screen.getByTestId('plan-GOLD').closest('td')!.getAttribute('title')).toContain(REASON);
    expect(screen.queryByTestId('plan-reason-GOLD')).toBeNull();
  });

  it('a price that is not live always carries its word — never a bare number', () => {
    const cases: [Partial<MarketWatchRow>, string, string][] = [
      [{ feed_state: 'MARKET QUIET' }, 'QUIET', 'dim'], [{ feed_state: 'NO NEW BARS' }, 'NO NEW BARS', 'dim'], [{ feed_state: 'RETIRED' }, 'RETIRED', 'dim'],
      [{ feed_state: 'FEED STALE' }, 'FEED STALE', 'bad'], [{ feed_state: 'DISCONNECTED' }, 'DISCONNECTED', 'bad'], [{ feed_state: 'NO DATA' }, 'NO DATA', 'bad'],
      [{ feed_state: undefined, freshness: { state: 'STALE', detail: '' } as MarketWatchRow['freshness'], since_close_min: 42 }, 'STALE 42m', 'warn'],
      [{ feed_state: undefined, freshness: { state: 'UNKNOWN', detail: '' } as MarketWatchRow['freshness'], since_close_min: null }, 'UNKNOWN', 'muted'],
    ];
    for (const [over, word, tone] of cases) expect(shortState({ ...base, ...over } as MarketWatchRow)).toEqual({ word, tone });
    expect(shortState(base)).toBeNull();
    expect(shortState({ ...base, feed_state: undefined } as MarketWatchRow)).toBeNull();           // older adapter: LIVE freshness alone
  });

  it('bias that is not known is a question mark, never an arrow; a source that is not the MT5 reporter is named', () => {
    show([{ ...base, symbol: 'GER40', bias: null, source_kind: 'bridge', direction: null }, { ...base, symbol: 'OIL', bias: 'bearish' }, { ...base, symbol: 'EURUSD', bias: 'neutral' }]);
    expect(screen.getByTestId('bias-GER40').textContent).toBe('?');
    expect(screen.getByTestId('bias-OIL').textContent).toBe('▼');
    expect(screen.getByTestId('bias-EURUSD').textContent).toBe('–');
    expect(screen.getByTestId('src-GER40').textContent).toBe('BRIDGE');
    expect(screen.queryByTestId('src-OIL')).toBeNull();
  });

  it('a source that is not stated is a SHORT word in the row, with the full words on hover (it made the list wide)', () => {
    show([{ ...base, symbol: 'US10Y', source_kind: 'unstated', source_warning: 'the platform sent no source for this bar' }]);
    const tag = screen.getByTestId('src-US10Y');
    expect(tag.textContent).toBe('SRC ?');
    expect(tag.getAttribute('title')).toBe('SOURCE UNSTATED — the platform sent no source for this bar');
  });

  it('detail brings every sentence back, and the choice is remembered', () => {
    const first = show([closed]);
    fireEvent.click(screen.getByTestId('watch-density'));
    expect(rowText('GOLD')).toContain('bias bullish');
    expect(rowText('GOLD')).toContain('MT5 REPORTER');
    expect(rowText('GOLD')).toContain('STALE · closed 42.5h ago');
    expect(screen.getByTestId('feed-GOLD').textContent).toBe('MARKET CLOSED · reopens in 5h 31m · last price, not live');
    expect(screen.getByTestId('plan-reason-GOLD').textContent).toMatch(/bullish bias gives a buy zone/);
    first.unmount();
    show([closed]);
    expect(screen.getByTestId('plan-reason-GOLD')).not.toBeNull();                                  // still detail after a reload
    fireEvent.click(screen.getByTestId('watch-density'));
    expect(screen.queryByTestId('plan-reason-GOLD')).toBeNull();
  });
});
