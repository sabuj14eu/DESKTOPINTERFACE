import { describe, expect, it } from 'vitest';
import { countOf, oldWord } from '../util';

// The platform's macro scorecard sends `usd_rows` as a NUMBER (the count). The News line read it as a list and printed
// nothing before "USD rows" (found by the platform window reading the code, 10 Dec 2026).
describe('countOf — a count a feed may send as a number or as the rows', () => {
  it('a number is the count', () => { expect(countOf(3)).toBe(3); expect(countOf(0)).toBe(0); });
  it('a list is counted', () => { expect(countOf([{}, {}])).toBe(2); expect(countOf([])).toBe(0); });
  it('anything else is not a count — null, never 0', () => {
    for (const v of [undefined, null, '3', {}, NaN, Infinity]) expect(countOf(v)).toBeNull();
  });
});

// A journal row that still reads "pending" four months after it was placed looked like a fresh order (read on the box, 15 Dec 2026).
describe('oldWord — the age of a stated time, in plain words', () => {
  const now = Date.parse('2026-12-15T20:00:00Z');
  it('days, hours and minutes', () => {
    expect(oldWord('2026-08-19T11:03:37.422431+00:00', now)).toBe('118 d old');
    expect(oldWord('2026-12-15T08:00:00Z', now)).toBe('12 h old');
    expect(oldWord('2026-12-15T19:40:00Z', now)).toBe('20 min old');
  });
  it('no time, an unreadable time or a time ahead of the clock has no age', () => {
    expect(oldWord(null, now)).toBeNull(); expect(oldWord('', now)).toBeNull();
    expect(oldWord('not a time', now)).toBeNull(); expect(oldWord('2026-12-16T00:00:00Z', now)).toBeNull();
  });
});
