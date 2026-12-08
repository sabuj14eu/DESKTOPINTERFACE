/**
 * v18 in the DECISION PANEL and v18.12 beside v18.13 in the chart's v18 panel.
 *  - The card shows the terminal's RECORDED fires for the symbol on screen without the chart's v18 indicator: it reads
 *    the fire record, per engine. v18.12 (the Pine as it is) and v18.13 (corrected) are two labelled blocks, never merged.
 *  - It says what it is, and it says "no fire recorded" / "recorder off" / "stale market" / "not read" instead of an empty box.
 *  - No button on it acts on a fire. It is a card of its own, apart from the SignalMesh plan card and the execution card.
 *  - The chart panel's fire lists name their engine, and the data & parity panel states what is not proven.
 */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from '../api/client';
import type { DecisionView } from '../api/types';
import TradingPanel, { PLAN_EXPIRED_SHORT } from '../components/TradingPanel';
import V18FiresCard, { NO_CURRENT_IDEA, V18_CARD_WALL } from '../components/V18FiresCard';
import V18Panels from '../components/V18Panels';
import type { V18Data, V18EngineData, V18Fire, V18Latest, V18LatestFire, V18LatestPopulation } from '../v18';
import fixture from './decisionFixture.json';

afterEach(() => { cleanup(); vi.restoreAllMocks(); });

const fire = (over: Partial<V18LatestFire>): V18LatestFire => ({
  signal_id: 'PB-BUY-20261201101500', tf: '15m', type: 'PULLBACK', direction: 'BUY', bar_time: 1796120100, bar_close: 1796121000, bar_time_utc: '2026-12-01T10:15:00+00:00',
  bar_close_utc: '2026-12-01T10:30:00+00:00', mode: 'LIVE', engine: 'v18.12-terminal-1', recorded_at: '2026-12-01T10:30:40+00:00', entry: 4012.5, sl: 4001.25, tp1: 4020.75, tp2: 4027.35,
  rr: 0.73, rr2: 1.32, grade: 'A', score: null, age_min: 42, journal_note: '', journal: { module: 'v18-pullback', method_version: 'v18.12-terminal-1', result: 'TP1 HIT', finished: false, r_multiple: 0.73, origin: 'LIVE', rule: 'score-v1' }, ...over });
const pop = (over: Partial<V18LatestPopulation>): V18LatestPopulation => ({
  population: 'v18.12', engine: 'v18.12-terminal-1', fixes: [], label: 'v18.12 — the Pine as it is', tradingview_twin: true, parity_proven: false, market: 'LIVE', market_note: '',
  counts: { LIVE: 7, BACKFILL: 31 }, fires: { PULLBACK: fire({}), SMART_SCALP: null }, ...over });
const FIVE = ['dxy_squelch', 'ny_trap', 'tickers', 'trend_age', 'whitelist_exact'];
const fixedPop = (over: Partial<V18LatestPopulation> = {}) => pop({ population: 'v18.13', engine: 'v18.13-terminal-1', fixes: FIVE, label: 'v18.13 — corrected (no TradingView twin)', tradingview_twin: false,
  counts: { LIVE: 3 }, fires: { PULLBACK: fire({ engine: 'v18.13-terminal-1', entry: 4012.5, journal: null, journal_note: 'not in the Forecast Journal (it scores only bars it saw live or in its own window)' }),
    SMART_SCALP: fire({ type: 'SMART_SCALP', direction: 'SELL', signal_id: 'SS-SELL-20261201090000', engine: 'v18.13-terminal-1', mode: 'BACKFILL', grade: 'B', score: 7, age_min: 200, rr2: null,
      journal: { module: 'v1813-smart-scalp', method_version: 'v18.13-terminal-1', result: 'SL HIT', finished: true, r_multiple: -1, rule: 'score-v1' } }) }, ...over });
const latest = (over: Partial<V18Latest> = {}): V18Latest => ({ as_of: '2026-12-01T11:12:00+00:00', symbol: 'GOLD', wall: V18_CARD_WALL, sends: 'nothing', live_rule: '',
  recorder: { state: 'RUNNING', note: '', last_pass_at: '2026-12-01T11:11:30+00:00', interval_s: 60, tfs: ['15m'] }, populations: [pop({}), fixedPop()], ...over });

describe('the v18 card of the Decision panel', () => {
  it('shows the newest recorded fire of each engine, each in its own labelled block, with age, LIVE / BACKFILL and the score-v1 state', async () => {
    const spy = vi.spyOn(api, 'v18Latest').mockResolvedValue(latest());
    render(<V18FiresCard symbol="GOLD" decimals={2} />);
    await waitFor(() => expect(screen.getByTestId('v18card-v18.12')).toBeTruthy());
    expect(spy).toHaveBeenCalledWith('GOLD');
    expect(screen.getByTestId('v18-card-wall').textContent).toBe("Terminal's recalculated Pine fire — not a TradingView alert, not a SignalMesh or council decision, no order is sent.");
    const a = screen.getByTestId('v18card-v18.12'), b = screen.getByTestId('v18card-v18.13');
    expect(a.textContent).toContain('v18.12 — the Pine as it is');
    expect(a.textContent).toContain("parity with TradingView's real fires: NOT proven");
    expect(b.textContent).toContain('v18.13 — corrected (no TradingView twin)');
    expect(b.textContent).toContain('judged only on its own live record');
    const pb = within(a).getByTestId('v18card-v18.12-PULLBACK');
    for (const t of ['PULLBACK', 'BUY', 'grade A', '4012.50', '4001.25', '4020.75', '4027.35', 'R:R 0.73 / 1.32', '2026-12-01 10:15 UTC', 'LIVE', 'PB-BUY-20261201101500']) expect(pb.textContent).toContain(t);
    expect(within(a).getByTestId('v18card-v18.12-PULLBACK-age').textContent).toBe('42 min ago');
    expect(within(a).getByTestId('v18card-v18.12-PULLBACK-journal').textContent).toBe('score-v1: TP1 HIT · +0.73R · not finished');
    expect(within(a).getByTestId('v18card-v18.12-SMART_SCALP').textContent).toBe('SMART SCALP — no fire recorded');      // said, never an empty box
    const ss = within(b).getByTestId('v18card-v18.13-SMART_SCALP');
    for (const t of ['SMART SCALP', 'SELL', 'grade B', 'score 7', 'BACKFILL', '3.3 h ago', 'score-v1: SL HIT · -1R']) expect(ss.textContent).toContain(t);
    expect(within(b).getByTestId('v18card-v18.13-PULLBACK-journal').textContent).toContain('score-v1: not available — not in the Forecast Journal');
    // the two engines are two blocks: neither block holds the other's label or fire
    expect(a.textContent).not.toContain('v18.13');
    expect(a.textContent).not.toContain('SS-SELL-20261201090000');
    expect(b.textContent).not.toContain('the Pine as it is');
    expect(screen.getByTestId('v18-card-state').textContent).toContain("the chart's v18 indicator does not have to be on");
    // information only: nothing on the card can act
    expect(screen.getByTestId('v18-card').querySelectorAll('button, a, input').length).toBe(0);
  });

  it('says RECORDER OFF, STALE MARKET, NOT RECORDED and NOT READ truthfully', async () => {
    const spy = vi.spyOn(api, 'v18Latest').mockResolvedValue(latest({ recorder: { state: 'OFF', note: 'the v18 recorder is switched off (SMT_V18_RECORDER=false) — nothing new is recorded; what it held is shown' },
      populations: [pop({ market: 'STALE', market_note: 'stale market — the newest closed bar is old or SignalMesh calls the feed STALE; a stale market makes no fire (Freshness Law)' }),
        fixedPop({ market: 'UNKNOWN', market_note: 'the recorder has not passed over this instrument yet', fires: { PULLBACK: null, SMART_SCALP: null } })] }));
    const { unmount } = render(<V18FiresCard symbol="GOLD" decimals={2} />);
    await waitFor(() => expect(screen.getByTestId('v18-card-state').textContent).toContain('RECORDER OFF'));
    expect(screen.getByTestId('v18card-v18.12-market').textContent).toBe('STALE MARKET');
    expect(screen.getByTestId('v18card-v18.12').textContent).toContain('the fires below are the last ones recorded, not current');
    expect(screen.getByTestId('v18card-v18.13-market').textContent).toBe('recorder off');
    expect(screen.getByTestId('v18card-v18.13-PULLBACK').textContent).toBe('PULLBACK — no fire recorded');
    unmount();
    spy.mockResolvedValue(latest({ recorder: { state: 'NOT_CONFIGURED', note: 'no store file (SMT_V18_PATH or SMT_JOURNAL_PATH) — nothing is recorded' }, populations: [] }));
    const two = render(<V18FiresCard symbol="GOLD" decimals={2} />);
    await waitFor(() => expect(screen.getByTestId('v18-card-state').textContent).toContain('NOT RECORDED — no store file'));
    two.unmount();
    spy.mockRejectedValue(new Error('503 upstream'));
    render(<V18FiresCard symbol="GOLD" decimals={2} />);
    await waitFor(() => expect(screen.getByTestId('v18-card-state').textContent).toContain('NOT READ — the fire record could not be read (503 upstream)'));
    expect(screen.getByTestId('v18-card-wall')).toBeTruthy();
  });

  it('says NO CURRENT IDEA above the fires when every one of them is finished or too old — and not while one is alive', async () => {
    // Shyam, 8 Dec 2026: SILVER's first card was a SMART SCALP of 1 Dec, BACKFILL, "take profit 1 hit, then stop loss", 6.7 days old
    const old = fire({ type: 'SMART_SCALP', direction: 'SELL', signal_id: 'SS-SELL-20261201213000', mode: 'BACKFILL', age_min: 6.7 * 1440,
      journal: { module: 'v18-smart-scalp', method_version: 'v18.12-terminal-1', result: 'TP1 HIT, THEN SL', finished: true, r_multiple: 0, origin: 'BACKFILL', rule: 'score-v1' } });
    vi.spyOn(api, 'v18Latest').mockResolvedValue(latest({ symbol: 'SILVER', populations: [pop({ fires: { PULLBACK: null, SMART_SCALP: old } }), fixedPop()] }));
    render(<V18FiresCard symbol="SILVER" decimals={3} />);
    const line = await screen.findByTestId('v18card-v18.12-nocurrent');
    expect(line.textContent).toBe(NO_CURRENT_IDEA);
    const block = screen.getByTestId('v18card-v18.12');
    expect(block.textContent!.indexOf('NO CURRENT IDEA')).toBeLessThan(block.textContent!.indexOf('SS-SELL-20261201213000'));     // above the old fire
    expect(screen.queryByTestId('v18card-v18.13-nocurrent')).toBeNull();          // that engine's fire is 42 minutes old and alive
  });

  it('SHORT leaves a finished or old fire out and says how many; detail shows them all', async () => {
    // Shyam, 8 Dec 2026: "what expire should not show here"
    const old = fire({ type: 'SMART_SCALP', direction: 'SELL', signal_id: 'SS-SELL-20261201213000', mode: 'BACKFILL', age_min: 6.7 * 1440,
      journal: { module: 'v18-smart-scalp', method_version: 'v18.12-terminal-1', result: 'TP1 HIT, THEN SL', finished: true, r_multiple: 0, origin: 'BACKFILL', rule: 'score-v1' } });
    vi.spyOn(api, 'v18Latest').mockResolvedValue(latest({ populations: [pop({ fires: { PULLBACK: fire({}), SMART_SCALP: old } })] }));
    const { unmount } = render(<V18FiresCard symbol="GOLD" decimals={2} short />);
    const hid = await screen.findByTestId('v18card-v18.12-hidden');
    expect(hid.textContent).toContain('1 finished or old idea not shown (SMART SCALP)');
    expect(screen.queryByText(/SS-SELL-20261201213000/)).toBeNull();                 // the old fire is not on the panel
    expect(screen.getByTestId('v18card-v18.12').textContent).toContain('PB-BUY-20261201101500');      // the live one is
    expect(screen.queryByTestId('v18card-v18.12-nocurrent')).toBeNull();
    unmount();
    render(<V18FiresCard symbol="GOLD" decimals={2} />);
    await screen.findByText(/SS-SELL-20261201213000/);                                 // detail: nothing is left out
    expect(screen.queryByTestId('v18card-v18.12-hidden')).toBeNull();
  });

  it('the Decision panel is SHORT until "detail" is pressed, and remembers the choice', async () => {
    localStorage.removeItem('smt.decision.detail');
    vi.spyOn(api, 'v18Latest').mockResolvedValue(latest());
    const d = fixture as unknown as DecisionView;
    const { unmount } = render(<TradingPanel d={d} err="" health={null} onTicket={() => undefined} />);
    const panel = screen.getByTestId('decision-panel');
    expect(panel.className).toContain('dp-short'); expect(panel.getAttribute('data-detail')).toBe('off');
    fireEvent.click(screen.getByTestId('decision-detail'));
    expect(panel.className).not.toContain('dp-short'); expect(localStorage.getItem('smt.decision.detail')).toBe('1');
    unmount();
    render(<TradingPanel d={d} err="" health={null} onTicket={() => undefined} />);
    expect(screen.getByTestId('decision-panel').getAttribute('data-detail')).toBe('on');      // remembered
    localStorage.removeItem('smt.decision.detail');
  });

  it('SHORT says NO CURRENT PLAN for an expired plan; detail does not add the line', async () => {
    localStorage.removeItem('smt.decision.detail');
    vi.spyOn(api, 'v18Latest').mockResolvedValue(latest());
    const base = fixture as unknown as DecisionView;
    if (!base.brain_plan.signal) return;                                                // the fixture carries a plan; without one there is nothing to hide
    const d = { ...base, brain_plan: { ...base.brain_plan, state: 'STALE' } } as DecisionView;
    render(<TradingPanel d={d} err="" health={null} onTicket={() => undefined} />);
    expect(screen.getByTestId('plan-expired-short').textContent).toBe(PLAN_EXPIRED_SHORT);
    expect(screen.getByTestId('brain-plan').className).toContain('plan-expired');
    fireEvent.click(screen.getByTestId('decision-detail'));
    expect(screen.queryByTestId('plan-expired-short')).toBeNull();
    localStorage.removeItem('smt.decision.detail');
  });

  it('never shows another symbol\'s record while the symbol changes', async () => {
    vi.spyOn(api, 'v18Latest').mockImplementation(async () => latest({ symbol: 'GOLD' }));
    render(<V18FiresCard symbol="BTC" decimals={2} />);
    await waitFor(() => expect(api.v18Latest).toHaveBeenCalledWith('BTC'));
    expect(screen.queryByTestId('v18card-v18.12')).toBeNull();              // the answer is GOLD's: not shown under BTC
  });

  it('sits in the Decision panel as its own card — after the SignalMesh plan card, before the execution card, inside neither', async () => {
    vi.spyOn(api, 'v18Latest').mockResolvedValue(latest());
    const d = fixture as unknown as DecisionView;
    const { container } = render(<TradingPanel d={d} err="" health={null} onTicket={() => undefined} />);
    await waitFor(() => expect(screen.getByTestId('v18card-v18.12')).toBeTruthy());
    const card = screen.getByTestId('v18-card'), plan = screen.getByTestId('brain-plan'), exec = screen.getByTestId('exec-card-line').closest('.card')!;
    expect(plan.contains(card)).toBe(false);
    expect(exec.contains(card)).toBe(false);
    expect(card.contains(screen.getByTestId('plan-state'))).toBe(false);
    const cards = [...container.querySelectorAll('.panel > .card')];
    expect(cards.indexOf(plan)).toBeLessThan(cards.indexOf(card));
    expect(cards.indexOf(card)).toBeLessThan(cards.indexOf(exec as HTMLElement));
    expect(card.querySelectorAll('button').length).toBe(0);
    expect(api.v18Latest).toHaveBeenCalledWith(d.symbol);
  });
});

const chartFire = (over: Partial<V18Fire>): V18Fire => ({ bar: 900, bar_time: 1796120100, type: 'PULLBACK', direction: 'BUY', alert: '{}', payload: { entry: 4012.5, sl: 4001.25, tp1: 4020.75, grade: 'A' }, ...over });
const chart: V18Data = { engine: 'v18.12-terminal-1', pine_ver: '18.12', symbol: 'US100', ticker: 'US100', tf: '15m', market: 'UNKNOWN', symbol_allowed: false, bars: 1000, through_bar: 1796120100,
  through_bar_utc: '2026-12-01T10:15:00+00:00', calculated_at: '2026-12-01T10:31:00+00:00', decimals: 1, wall: 'w', source: 'SignalMesh closed 15m bars', fires: [],
  parity: ['PARITY IS NOT PROVEN until the fires recorded here are compared'], coverage: {}, panels: {},
  drawing: { labels: [], lines: [], boxes: [], plots: { ema20: [], ema50: [], mid: [] }, barcolor: [], bgcolor: [], shapes: [] } };
const corrected: V18EngineData = { ...chart, engine: 'v18.13-terminal-1', market: 'NAS100', symbol_allowed: true, population: 'v18.13', fixes: FIVE, base_engine: 'v18.12-terminal-1', logic_ver: '18.13',
  engine_cpu_ms: 150, fires: [chartFire({}), chartFire({ type: 'SMART_SCALP', direction: 'SELL', bar_time: 1796116500, payload: { entry: 21010, sl: 21050, tp1: 20950, grade: 'B', score: 7 } })],
  vs_v1812: { PULLBACK: { base: 0, other: 1, identical: 0, changed_level: 0, changed_field: 0, removed: 0, added: 1, fields: {} }, SMART_SCALP: { base: 0, other: 1, identical: 0, changed_level: 0, changed_field: 0, removed: 0, added: 1, fields: {} } } };

describe('v18.12 beside v18.13 in the chart panel', () => {
  it('labels what the tables belong to, lists each engine\'s fires under its own name, and states what is not proven', async () => {
    const spy = vi.spyOn(api, 'v18Engine').mockResolvedValue(corrected);
    render(<V18Panels data={chart} err="" />);
    expect(screen.getByTestId('v18-engine').textContent).toBe('tables + drawing: the Pine as it is');
    expect(spy).not.toHaveBeenCalled();                                        // the corrected engine is read only when asked for
    fireEvent.click(screen.getByTestId('v18-fires'));
    await waitFor(() => expect(screen.getByTestId('v18-fires-v1813').textContent).toContain('SMART SCALP'));
    expect(spy).toHaveBeenCalledWith('US100', '15m', 'v18.13');
    const a = screen.getByTestId('v18-fires-v1812'), b = screen.getByTestId('v18-fires-v1813');
    expect(a.textContent).toContain('v18.12 — the Pine as it is');
    expect(a.textContent).toContain('US100 → UNKNOWN · no fire (not whitelisted / unknown)');
    expect(screen.getByTestId('v18-fires-v1812-empty').textContent).toBe('no fire on these bars');
    expect(b.textContent).toContain('v18.13 — corrected (no TradingView twin)');
    expect(b.textContent).toContain('US100 → NAS100');
    expect(b.textContent).toContain('corrections: dxy_squelch, ny_trap, tickers, trend_age, whitelist_exact');
    expect(b.querySelectorAll('tr').length).toBe(3);                           // the header and the two fires
    expect(b.textContent).toContain('4012.5');
    expect(screen.getByTestId('v18-fires-diff').textContent).toContain('PULLBACK: v18.12 0 · v18.13 1 · identical 0 · level changed 0 · another field changed 0 · removed 0 · added 1');
    fireEvent.click(screen.getByTestId('v18-info'));
    const truth = screen.getByTestId('v18-truth').textContent!;
    expect(truth).toContain('v18.12 — the Pine as it is: parity with TradingView is NOT proven');
    expect(truth).toContain('v18.13 — corrected: it has NO TradingView twin');
    expect(truth).toContain('judged only on its own live record');
    expect(truth).toContain('No order and no webhook is sent anywhere');
    expect(screen.getByTestId('v18-info-panel').textContent).toContain('PARITY IS NOT PROVEN');      // the line e2e/v18.mjs reads is still there
  });

  it('says so when the corrected engine is not available, and never shows it as the Pine\'s', async () => {
    vi.spyOn(api, 'v18Engine').mockRejectedValue(new Error('v18.13 is not switched on (SMT_V18_VARIANTS)'));
    render(<V18Panels data={{ ...chart, fires: [chartFire({})] }} err="" />);
    fireEvent.click(screen.getByTestId('v18-fires'));
    await waitFor(() => expect(screen.getByTestId('v18-fires-v1813-empty').textContent).toContain('not available: v18.13 is not switched on'));
    expect(screen.getByTestId('v18-fires-v1812').querySelectorAll('tr').length).toBe(2);
    expect(screen.queryByTestId('v18-fires-diff')).toBeNull();
  });
});
