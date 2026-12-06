/** The Plan column read INVALIDATED for symbols that simply had no plan (the engine's NO TRADE). The platform now names the cause
 *  (plan_state_*); the Terminal prints a plain reason beside the word, and says NO PLAN instead of INVALIDATED when the cause is not a touched stop.
 *  Without the new keys (older platform) nothing changes. */
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import type { Instrument, MarketWatchRow } from '../api/types';
import MarketWatch from '../components/MarketWatch';

afterEach(cleanup);
const base = { decimals: 2, price: 1.1, price_kind: 'last_closed_1m', price_ts: null, bar_close_ts: null, price_tf: '1m', age_min: 1, since_close_min: 1,
  freshness: { state: 'LIVE', detail: '' }, source: 'MT5', source_kind: 'mt5', source_warning: '', change_pct: 0, change_basis: '', bias: 'UNKNOWN',
  engine_status: 'NO TRADE', summary: 'INVALIDATED', direction: null, lane_decision: 'UNKNOWN', error: '', category: 'forex' } as unknown as MarketWatchRow;
// the reason is written out in the DETAIL view (the SHORT view keeps it as hover text — marketWatchShort.test.tsx)
const show = (rows: MarketWatchRow[]) => { localStorage.setItem('smt.watch.detail', '1'); return render(<MarketWatch rows={rows} instruments={[] as Instrument[]} selected="" onSelect={() => {}} error="" rule="" />); };

describe('market watch plan column', () => {
  it('NO TRADE with a stated cause reads NO PLAN with the reason beside it', () => {
    show([{ ...base, symbol: 'GER40', summary_label: 'NO PLAN', plan_code: 'BIAS_UNKNOWN', plan_reason: 'bias unknown — no zone and no plan can form until one arrives' }]);
    expect(screen.getByTestId('plan-GER40').textContent).toBe('NO PLAN');
    expect(screen.getByTestId('plan-reason-GER40').textContent).toMatch(/bias unknown/);
  });
  it('a touched stop keeps the word INVALIDATED and says which stop', () => {
    show([{ ...base, symbol: 'EURUSD', summary_label: 'INVALIDATED', plan_code: 'STOP_TOUCHED', plan_reason: 'price went through the stop at 16:02' }]);
    expect(screen.getByTestId('plan-EURUSD').textContent).toBe('INVALIDATED');
    expect(screen.getByTestId('plan-reason-EURUSD').textContent).toMatch(/16:02/);
  });
  it('an older platform (no plan_state keys): the old word, no invented reason', () => {
    show([{ ...base, symbol: 'US30' }]);
    expect(screen.getByTestId('plan-US30').textContent).toBe('INVALIDATED');
    expect(screen.queryByTestId('plan-reason-US30')).toBeNull();
  });
});
