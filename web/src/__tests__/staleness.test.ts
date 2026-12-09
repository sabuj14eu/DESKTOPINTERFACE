import { describe, expect, it } from 'vitest';
import { staleSentence } from '../staleness';
import type { BarRef } from '../api/types';

const bar = (min: number | null, state = 'LIVE', close = '2026-12-08T09:52:00+00:00') =>
  ({ price: 1, tf: '1m', bar_open_ts: null, bar_close_ts: close, since_open_min: null, since_close_min: min, freshness: { state } } as unknown as BarRef);

describe('NO NEW BAR on the chart', () => {
  it('says nothing while bars arrive', () => {
    expect(staleSentence('GOLD', '15m', { since_close_min: 14, bar_close_ts: 'x' }, 'LIVE', bar(0.7))).toBeNull();
    expect(staleSentence('GOLD', '15m', { since_close_min: 29.9 }, 'LIVE', bar(9.9))).toBeNull();
    expect(staleSentence('GOLD', '1d', { since_close_min: 1400 }, 'LIVE', bar(1))).toBeNull();
  });
  it('speaks ten minutes into an outage on every timeframe: the 1-minute bar is the witness', () => {
    for (const tf of ['1m', '15m', '1h', '4h', '1d']) {
      const s = staleSentence('GOLD', tf, { since_close_min: 12 }, 'LIVE', bar(12));
      expect(s).toContain('NO NEW BAR for 12m'); expect(s).toContain("GOLD's newest 1-minute bar closed 09:52 UTC"); expect(s).toContain('not a current price');
    }
  });
  it('the outage of 8 Dec: 15m chart, newest bar an hour and a half old', () => {
    expect(staleSentence('SILVER', '15m', { since_close_min: 91, bar_close_ts: '2026-12-08T09:45:00+00:00' }, 'STALE', bar(106))).toContain('NO NEW BAR for 1.8h');
  });
  it('without a 1-minute reading the chart\'s own bar decides: more than two of its bars', () => {
    expect(staleSentence('GOLD', '15m', { since_close_min: 30 }, 'LIVE', null)).toBeNull();
    expect(staleSentence('GOLD', '15m', { since_close_min: 31, bar_close_ts: '2026-12-08T09:45:00+00:00' }, 'LIVE', null)).toContain("newest 15m bar closed 09:45 UTC");
    expect(staleSentence('GOLD', '1m', { since_close_min: 9 }, 'LIVE', null)).toBeNull();     // never under ten minutes
  });
  it('a closed market is not stale', () => {
    expect(staleSentence('GOLD', '15m', { since_close_min: 3000 }, 'CLOSED', bar(3000, 'CLOSED'))).toBeNull();
    expect(staleSentence('GOLD', '15m', { since_close_min: 3000 }, 'LIVE', bar(3000, 'CLOSED'))).toBeNull();
  });
  it('an unknown age is never turned into a sentence', () => {
    expect(staleSentence('GOLD', '15m', { since_close_min: null }, 'UNKNOWN', bar(null, 'UNKNOWN'))).toBeNull();
    expect(staleSentence('GOLD', '15m', null, undefined, null)).toBeNull();
  });
  it('an instrument inside its own usual break is not stale — and only that word silences it', () => {
    const ub = (state: 'USUAL_BREAK' | 'NOT_A_BREAK' | 'UNKNOWN') => ({ rule: 'usual-break-v1', state, slot_utc: '22:00', days_read: 3, days_without_bar: state === 'USUAL_BREAK' ? 3 : 0, days_needed: 3, why: '' });
    const silver = () => bar(11, 'LIVE');                                      // the picture of 8 Dec, 22:10 UTC: SILVER, no 1m bar for 11 minutes
    expect(staleSentence('SILVER', '15m', { since_close_min: 10 }, 'LIVE', silver(), ub('USUAL_BREAK'))).toBeNull();
    expect(staleSentence('SILVER', '15m', { since_close_min: 10 }, 'LIVE', silver(), ub('NOT_A_BREAK'))).toContain('NO NEW BAR for 11m');
    expect(staleSentence('SILVER', '15m', { since_close_min: 10 }, 'LIVE', silver(), ub('UNKNOWN'))).toContain('NO NEW BAR');
    expect(staleSentence('SILVER', '15m', { since_close_min: 10 }, 'LIVE', silver(), null)).toContain('NO NEW BAR');
  });
});
