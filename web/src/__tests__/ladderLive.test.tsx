import { describe, expect, it } from 'vitest';
import { LADDER_PAST, LADDER_WAITING, entryWord } from '../ladder';

// ladder-live-v1 — the word on SignalMesh's own entry line. Never "filled": a price is not a broker fact.
const W = ` · ${LADDER_WAITING}`; const P = ` · ${LADDER_PAST}`;
const lane = (entry: number | null, state?: string) => ({ entry, entry_state: state ? { state } : null });

describe('the word on the ladder entry line (ladder-live-v1)', () => {
  it("uses SignalMesh's own word when a desk lane carries the same entry", () => {
    expect(entryWord(41.337, 3, [lane(41.337, 'AHEAD')], null, 41.5)).toBe(W);
    expect(entryWord(41.337, 3, [lane(41.337, 'PAST')], 'BUY LIMIT', 41.5)).toBe(P);            // the platform's word wins over the terminal's comparison
    expect(entryWord(41.337, 3, [lane(41.3374, 'AHEAD')], null, null)).toBe(W);                // the same price at the symbol's decimals
    expect(entryWord(41.337, 3, [lane(41.34, 'AHEAD')], null, null)).toBe('');                 // another entry is another plan
    expect(entryWord(41.337, 3, [lane(41.337, 'AHEAD'), lane(41.337, 'PAST')], 'BUY LIMIT', 41.5)).toBe('');   // lanes that disagree: nothing
    for (const st of ['UNKNOWN', 'NOT_APPLICABLE', '', undefined]) expect(entryWord(41.337, 3, [lane(41.337, st)], null, 41.5)).toBe('');
  });

  it("for the plan's own LIMIT entry it compares the last closed price, as the trade card does", () => {
    expect(entryWord(41.337, 3, [], 'BUY LIMIT', 41.5)).toBe(W);          // a buy limit under the price waits
    expect(entryWord(41.337, 3, [], 'BUY LIMIT', 41.337)).toBe(P);
    expect(entryWord(41.337, 3, [], 'BUY LIMIT', 41.2)).toBe(P);
    expect(entryWord(42.0, 3, null, 'sell limit', 41.5)).toBe(W);
    expect(entryWord(42.0, 3, undefined, 'SELL LIMIT', 42.1)).toBe(P);
  });

  it('says nothing when it cannot know: no price, a stop or market order, no side, a level that is not the plan\'s', () => {
    expect(entryWord(41.337, 3, [], 'BUY LIMIT', null)).toBe('');
    expect(entryWord(41.337, 3, [], 'BUY STOP', 41.5)).toBe('');
    expect(entryWord(41.337, 3, [], 'LIMIT', 41.5)).toBe('');
    expect(entryWord(41.337, 3, [], null, 41.5)).toBe('');
    expect(entryWord(NaN, 3, [lane(41.337, 'AHEAD')], 'BUY LIMIT', 41.5)).toBe('');
    expect(`${W}${P}`).not.toMatch(/fill/i);                              // the word never claims a fill
  });
});
