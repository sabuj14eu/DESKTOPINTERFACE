import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { V18WhyBlock } from '../components/V18FiresCard';
import type { V18Why, V18WhySide } from '../v18';

afterEach(cleanup);
// WHY WAIT, BUY OR SELL (v18-explain-v1) on the v18 card. Every word and number is the adapter's; the card decides nothing.
const side = (over: Partial<V18WhySide>): V18WhySide => ({ side: 'SELL', word: 'WAIT', line: '', gates: [], ...over });
const why: V18Why = {
  state: 'OK', tf: '15m', note: '', engine: 'v18.12-terminal-1', through_bar_utc: '2026-12-15T21:00:00+00:00', word: 'WAIT',
  smart_scalp: {
    BUY: side({ side: 'BUY', score: { got: 3, need: 6, parts: [{ name: '15m trend up', got: 0, of: 1, detail: '' }] }, gates: [{ name: 'score at least 6', ok: false, detail: 'score 3 of 10' }] }),
    SELL: side({ score: { got: 5, need: 6, parts: [{ name: '1h / 4h / daily bearish', got: 2, of: 2, detail: '3 of 3 agree' }] },
      gates: [{ name: 'score at least 6', ok: false, detail: 'score 5 of 10' }, { name: 'not chasing', ok: false, detail: 'price is 0.3 ATR above the low of the last 20 bars; the rule wants at least 0.8 ATR' },
        { name: 'session allowed', ok: true, detail: 'NEW YORK' }, { name: 'a stop distance exists', ok: null, detail: '' }] }),
  },
  pullback: { BUY: side({ side: 'BUY', state: 'NOT ARMED', gates: [{ name: 'a level is armed', ok: false, detail: '' }] }),
    SELL: side({ word: 'FIRED', state: 'FIRED', gates: [{ name: 'a level is armed', ok: true, detail: '42.188' }] }) },
};

describe('v18 card — why wait, buy or sell', () => {
  it('shows the word, the score against what is needed, and names every gate that failed', () => {
    render(<V18WhyBlock w={why} />);
    expect(screen.getByTestId('v18-why-bar').textContent).toBe('15m bar 21:00 UTC · v18.12-terminal-1');
    const sell = screen.getByTestId('v18-why-ss-SELL');
    expect(sell.getAttribute('data-word')).toBe('WAIT');
    expect(sell.querySelector('summary')!.textContent).toContain('score 5 of 6 needed');
    expect(sell.querySelector('summary')!.textContent).toContain('missing: score at least 6 · not chasing');
    expect(sell.textContent).toContain('✘ not chasing — price is 0.3 ATR above the low of the last 20 bars');
    expect(sell.textContent).toContain('✔ session allowed — NEW YORK');
    // a value the engine did not hold is NOT AVAILABLE — never shown as a pass
    expect(sell.textContent).toContain('? a stop distance exists — NOT AVAILABLE');
    expect(sell.textContent).toContain('1h / 4h / daily bearish 2/2 (3 of 3 agree)');
    expect(screen.getByTestId('v18-why-pb-SELL').getAttribute('data-word')).toBe('FIRED');
    expect(screen.getByTestId('v18-why-pb-BUY').querySelector('summary')!.textContent).toContain('not armed');
    // no button: an explanation cannot be acted on
    expect(screen.getByTestId('v18-why').querySelectorAll('button').length).toBe(0);
  });

  it('says NOT AVAILABLE with the reason when there is no explanation, and carries the stale-bars note when there is one', () => {
    const { unmount } = render(<V18WhyBlock w={{ state: 'NOT_AVAILABLE', tf: '15m', note: 'the v18 calculation could not read its bars: 502' }} />);
    expect(screen.getByTestId('v18-why').textContent).toContain('NOT AVAILABLE — the v18 calculation could not read its bars: 502');
    unmount();
    render(<V18WhyBlock w={{ ...why, note: 'the 15m bars are STALE: this explains the last STORED bar, not the market now. ' }} />);
    expect(screen.getByTestId('v18-why-note').textContent).toContain('STALE');
  });
});
