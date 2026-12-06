import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import MarketWatch, { gapSentence, gapTag } from '../components/MarketWatch';
import type { GapRow, MarketWatchRow } from '../api/types';

// gap-v2 on the Market Watch (Shyam, 6 Dec: "show somewhere gap up or gap down"). A tag only for a gap at the CURRENT open, coloured only when
// CONFIRMED; grey 'gap?' in the first hour; nothing for a gap that filled inside it (bid bars: the opening spread), a flat open, no break,
// a past open or an unknown one — the hover text says which.
const gap = (over: Partial<GapRow> = {}): GapRow => ({
  symbol: 'GOLD', state: 'OK', word: 'GAP UP', note: '', current: true, rule: 'gap-v2', gap: 12.5, gap_pct: 0.33, gap_atr: 3.1, open: 3806.32, open_bar_utc: '2026-12-06T23:00:00+00:00',
  prior_close: 3793.82, prior_close_at_utc: '2026-12-04T22:00:00+00:00', break_min: 2940, bars_since_open: 9, confirm_bars: 4, confirmed: true, filled: false, filled_at_utc: null, filled_early: null, to_fill: 4.1, ...over,
});
const row = (symbol: string): MarketWatchRow => ({
  symbol, decimals: 2, price: 3806.3, price_kind: 'close', price_ts: null, bar_close_ts: null, price_tf: '1m', age_min: 1, since_close_min: 0.5,
  freshness: { state: 'LIVE', detail: '' } as MarketWatchRow['freshness'], source: 'mt5', source_kind: 'mt5_reporter', source_warning: '', change_pct: 0.1, change_basis: 'vs prior close',
  bias: 'bullish', engine_status: 'OK', summary: 'WAIT', direction: null, lane_decision: '', error: '', category: 'metals', feed_state: 'LIVE',
});

describe('gap tag', () => {
  it('names an open gap up and a gap down with the size, and greys a filled one', () => {
    expect(gapTag(gap())).toEqual({ text: '▲ gap 0.33%', short: '▲ gap', tone: 'good' });
    expect(gapTag(gap({ word: 'GAP DOWN', gap: -12.5, gap_pct: -0.33 }))).toEqual({ text: '▼ gap 0.33%', short: '▼ gap', tone: 'bad' });
    expect(gapTag(gap({ filled: true, filled_early: false, filled_at_utc: '2026-12-07T01:15:00+00:00', to_fill: null }))).toEqual({ text: '▲ gap filled', short: '▲ gap', tone: 'dim' });
  });
  it('in the first hour the gap is a grey question, and one that filled inside it gets no tag — the opening spread on bid bars', () => {
    const early = gap({ word: 'GAP DOWN', gap: -0.0006, gap_pct: -0.05, confirmed: false, bars_since_open: 2 });
    expect(gapTag(early)).toEqual({ text: '▼ gap? 0.05%', short: '▼ gap?', tone: 'dim' });
    expect(gapSentence(early, 5)).toContain('NOT CONFIRMED (2 of 4 bars)');
    const spread = gap({ word: 'GAP DOWN', gap: -0.0006, gap_pct: -0.05, confirmed: false, filled: true, filled_early: true, filled_at_utc: '2026-12-06T22:30:00+00:00', to_fill: null });
    expect(gapTag(spread)).toBeNull();
    expect(gapSentence(spread, 5)).toContain('FILLED 22:30 UTC — inside the first hour, never confirmed');
    expect(gapTag(gap({ confirmed: undefined }))).toMatchObject({ tone: 'dim' });            // an answer that does not say confirmed is not coloured
  });
  it('prints no tag for a flat open, a past open, a market with no break, a gap that is not available or not read', () => {
    expect(gapTag(gap({ word: 'FLAT', gap: 0.2, filled: null }))).toBeNull();
    expect(gapTag(gap({ current: false }))).toBeNull();
    expect(gapTag({ symbol: 'GOLD', state: 'NOT_AVAILABLE', word: 'NOT AVAILABLE', note: 'no closed daily bar', current: false, rule: 'gap-v2' })).toBeNull();
    const noBreak: GapRow = { symbol: 'BTC', state: 'OK', word: 'NO BREAK', note: 'no break in trading of 45 minutes or more', current: false, rule: 'gap-v2' };
    expect(gapTag(noBreak)).toBeNull();
    expect(gapSentence(noBreak, 2)).toBe('gap: none — no break in trading of 45 minutes or more');
    expect(gapTag(undefined)).toBeNull();
  });
  it('the sentence carries both prices, both times, the break and what is not known', () => {
    const s = gapSentence(gap(), 2);
    expect(s).toContain('GAP UP +12.50 (+0.33%, 3.1× a normal 15m bar)');
    expect(s).toContain('opened 3806.32 at 23:00 UTC');
    expect(s).toContain('prior close 3793.82 at 22:00 UTC');
    expect(s).toContain('OPEN — 4.10 from the prior close');
    expect(s).toContain('not a signal');
    expect(gapSentence(gap({ current: false }), 2)).toContain('an open more than a day ago, not the current one');
    expect(gapSentence(gap({ filled: true, filled_early: false, filled_at_utc: '2026-12-07T01:15:00+00:00' }), 2)).toContain('FILLED 01:15 UTC');
    expect(gapSentence({ symbol: 'X', state: 'NOT_AVAILABLE', word: 'NOT AVAILABLE', note: 'no closed daily bar', current: false, rule: 'gap-v2' }, 2)).toBe('gap: NOT AVAILABLE — no closed daily bar');
    expect(gapSentence(undefined, 2, 'loading')).toBe('gap: not read (loading)');
  });
  it('the watch row shows the tag under the change in both views, and nothing when there is no gap row', () => {
    const { unmount } = render(<MarketWatch rows={[row('GOLD'), row('SILVER')]} instruments={[]} selected="GOLD" onSelect={() => {}} error="" rule="" gaps={[gap()]} />);
    expect(screen.getByTestId('gap-GOLD').textContent).toBe('▲ gap 0.33%');
    expect(screen.queryByTestId('gap-SILVER')).toBeNull();
    expect(screen.getByTestId('gap-GOLD').closest('td')!.getAttribute('title')).toContain('GAP UP +12.50');
    unmount();
    // a price that is not live has a word under it (CLOSED · opens …): the tag beside it is cut to the arrow and "gap", the size stays in the hover text
    const closed = { ...row('GOLD'), feed_state: 'MARKET CLOSED' };
    const c = render(<MarketWatch rows={[closed]} instruments={[]} selected="GOLD" onSelect={() => {}} error="" rule="" gaps={[gap()]} />);
    expect(screen.getByTestId('gap-GOLD').textContent).toBe('▲ gap');
    expect(screen.getByTestId('gap-GOLD').closest('td')!.getAttribute('title')).toContain('+0.33%');
    c.unmount();
    localStorage.setItem('smt.watch.detail', '1');
    render(<MarketWatch rows={[row('GOLD')]} instruments={[]} selected="GOLD" onSelect={() => {}} error="" rule="" gaps={[gap({ word: 'GAP DOWN', gap: -12.5, gap_pct: -0.33 })]} />);
    expect(screen.getByTestId('gap-GOLD').textContent).toBe('▼ gap 0.33%');
    localStorage.removeItem('smt.watch.detail');
  });
});
