/**
 * What the SMC overlays and the v18 drawings SAY about themselves on the chart.
 *  - smc-v1's liquidity and S/R rows are regrouped on every pass (newest ATR, newest swings, last close), so a row can move,
 *    merge or be renamed after the fact. Every such label says so, and the toolbar says it in a sentence while either is on.
 *    Previous day / week / session levels come from closed bars and are not marked.
 *  - Two different "BOS" (and "CHoCH") can be on one chart: the SMC study's and the v18 indicator's. They use different
 *    levels and mark different bars. Each label names whose definition it is, so one cannot be read as the other.
 *  - The v18 card says in a sentence when a PULLBACK was armed and fired on the same bar — only when the record says true.
 */
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from '../api/client';
import SmcBar from '../components/SmcBar';
import V18FiresCard, { V18_CARD_WALL, V18_SAME_BAR } from '../components/V18FiresCard';
import { SMC_CAN_CHANGE, SMC_DEFAULT, SMC_PLAN_ID, SMC_TOGETHER, buildShapes, smcAll, smcTogether, smcTogetherState, type SmcData, type SmcSettings } from '../smc';
import { v18LabelText, type V18Latest, type V18LatestFire } from '../v18';

afterEach(() => { cleanup(); vi.restoreAllMocks(); });

const data: SmcData = {
  symbol: 'GOLD', tf: '15m', state: 'OK', rule: 'smc-v1', methodology: {}, source: 'fixture', bars_used: 300, calculated_at: '2026-12-01T10:00:00+00:00',
  through_bar: 1796120100, through_close: 1796121000, atr: 4, last_close: 4010, decimals: 2, trend: { external: 'bull', internal: 'bull' },
  structure: [{ tf: '15m', type: 'BOS', scope: 'external', dir: 'bull', level: 4005, swing_time: 1796100000, time: 1796110000, confirmed_at: 1796110900, status: 'confirmed' },
    { tf: '15m', type: 'BOS', scope: 'internal', dir: 'bull', level: 4007, swing_time: 1796105000, time: 1796112000, confirmed_at: 1796112900, status: 'confirmed' },
    { tf: '15m', type: 'CHoCH', scope: 'external', dir: 'bear', level: 4020, swing_time: 1796090000, time: 1796095000, confirmed_at: 1796095900, status: 'confirmed' }],
  pending: [{ tf: '15m', type: 'BOS', scope: 'external', dir: 'bull', level: 4030, swing_time: 1796115000, status: 'unconfirmed' }],
  fvg: [], order_blocks: [], inducement: [],
  liquidity: [{ tf: '15m', side: 'BSL', kind: 'EQH', level: 4030, touches: 2, time: 1796100000, confirmed_at: 1796104500, status: 'unswept', dir: 'bear' }],
  sr: [{ tf: '15m', kind: 'support', low: 3998, high: 4002, level: 4000, touches: 3, strength: 'strong', time: 1796080000, confirmed_at: 1796090000, status: 'active' },
    { tf: '15m', kind: 'resistance', low: 4039, high: 4041, level: 4040, touches: 1, strength: 'weak', time: 1796085000, confirmed_at: 1796091000, status: 'active' }],
};
const on = (ids: (keyof SmcSettings['on'])[]): SmcSettings => ({ ...SMC_DEFAULT, on: { ...SMC_DEFAULT.on, ...Object.fromEntries(ids.map((i) => [i, true])) } });
const labels = (s: SmcSettings, keys?: Parameters<typeof buildShapes>[3]) => buildShapes(s, '15m', { '15m': data }, keys).shapes.map((x) => x.label);

describe('SMC liquidity and S/R say they can change after the fact', () => {
  it('marks every S/R and liquidity label, and nothing else', () => {
    expect(SMC_CAN_CHANGE).toBe('can change later');
    const sr = labels(on(['sr']));
    expect(sr).toEqual(['M15 SUPPORT 4000.00 · strong ×3 · can change later', 'M15 prev swing high 4040.00 · weak · can change later']);
    const liq = labels(on(['liq']), [{ tf: '1d', side: 'BSL', kind: 'previous day high', level: 4050, touches: 1, time: 1796000000, confirmed_at: 1796086400, status: 'unswept', dir: 'bear' }]);
    expect(liq).toContain('M15 BSL EQH 4030.00 · unswept · can change later');
    expect(liq).toContain('D1 BSL previous day high 4050.00 · unswept');           // from closed daily bars: not regrouped, not marked
    for (const l of labels(on(['bos', 'choch']))) expect(l).not.toContain('can change');
  });

  it('says it in a sentence on the toolbar while S/R or Liquidity is on, and not otherwise', () => {
    const bar = (s: SmcSettings) => render(<SmcBar s={s} onChange={() => {}} chartTf="15m" data={{ '15m': data }} counts={{ sr: 2, fvg: 0, bos: 0, choch: 0, ob: 0, liq: 1, idm: 0 }} error="" />);
    const a = bar(on(['fvg']));
    expect(screen.queryByTestId('smc-note-change')).toBeNull(); expect(screen.queryByTestId('smc-note-bos')).toBeNull();
    a.unmount();
    const b = bar(on(['liq']));
    expect(screen.getByTestId('smc-note-change').textContent).toBe('S/R and Liquidity lines can change later: a new swing, the newest ATR or the last close can move, merge or rename them. Display only.');
    b.unmount();
    bar(on(['sr']));
    expect(screen.getByTestId('smc-note-change')).toBeTruthy();
  });
});

describe('two BOS definitions on one chart are told apart', () => {
  it('names the SMC study on its BOS and CHoCH labels, confirmed and unconfirmed', () => {
    expect(labels(on(['bos']))).toEqual(['SMC BOS M15 4005.00', 'SMC iBOS M15 4007.00', 'SMC M15 BOS? 4030.00 · unconfirmed']);
    expect(labels(on(['choch']))).toEqual(['SMC CHoCH M15 4020.00']);
  });

  it('names v18 on the Pine\'s BOS and CHoCH labels and leaves its other labels as the engine sent them', () => {
    expect(v18LabelText('BOS ↑')).toBe('v18 BOS ↑'); expect(v18LabelText('BOS ↓')).toBe('v18 BOS ↓');
    expect(v18LabelText('CHoCH ↑')).toBe('v18 CHoCH ↑'); expect(v18LabelText('CHoCH ↓')).toBe('v18 CHoCH ↓');
    for (const t of ['R 4012.5', 'OB★', 'SH ↑\nLiq Sweep\nBuy-Side!', '⚠ BEAR INDUCEMENT\nTrap → DROP\nPremium | Equal Highs Swept\nWatch for BOS ↓', 'PDH 4050']) expect(v18LabelText(t)).toBe(t);
  });

  it('says on the toolbar whose BOS / CHoCH the SMC buttons are', () => {
    render(<SmcBar s={on(['bos'])} onChange={() => {}} chartTf="15m" data={{ '15m': data }} counts={{ sr: 0, fvg: 0, bos: 3, choch: 0, ob: 0, liq: 0, idm: 0 }} error="" />);
    expect(screen.getByTestId('smc-note-bos').textContent).toBe('BOS and CHoCH here are the SMC study\'s own definition, not the v18 indicator\'s. Lines marked "SMC" and labels marked "v18" can mark different bars.');
    expect(screen.getByTestId('smc-bos').getAttribute('title')).toContain('SMC study\'s definition, not the v18 indicator\'s');
  });
});

describe('the v18 card says when a PULLBACK was armed and fired on the same bar', () => {
  const fire = (over: Partial<V18LatestFire>): V18LatestFire => ({
    signal_id: 'PB-BUY-20261201101500', tf: '15m', type: 'PULLBACK', direction: 'BUY', bar_time: 1796120100, bar_close: 1796121000, bar_time_utc: '2026-12-01T10:15:00+00:00',
    bar_close_utc: '2026-12-01T10:30:00+00:00', mode: 'LIVE', engine: 'v18.12-terminal-1', recorded_at: '2026-12-01T10:30:40+00:00', entry: 4012.5, sl: 4001.25, tp1: 4020.75, tp2: 4027.35,
    rr: 0.73, rr2: 1.32, grade: 'A', score: null, age_min: 42, journal_note: 'not in the Forecast Journal', journal: null, ...over });
  const latest = (f: V18LatestFire): V18Latest => ({ as_of: '2026-12-01T11:12:00+00:00', symbol: 'GOLD', wall: V18_CARD_WALL, sends: 'nothing', live_rule: '',
    recorder: { state: 'RUNNING', note: '', last_pass_at: '2026-12-01T11:11:30+00:00', interval_s: 60, tfs: ['15m'] },
    populations: [{ population: 'v18.12', engine: 'v18.12-terminal-1', fixes: [], label: 'v18.12 — the Pine as it is', tradingview_twin: true, parity_proven: false, market: 'LIVE', market_note: '',
      counts: { LIVE: 1 }, fires: { PULLBACK: f, SMART_SCALP: null } }] });

  it('prints the plain sentence when the record says true', async () => {
    expect(V18_SAME_BAR).toBe('This signal was armed and fired on the same bar.');
    vi.spyOn(api, 'v18Latest').mockResolvedValue(latest(fire({ armed_and_fired_same_bar: true })));
    render(<V18FiresCard symbol="GOLD" decimals={2} />);
    await waitFor(() => expect(screen.getByTestId('v18card-v18.12-PULLBACK')).toBeTruthy());
    expect(screen.getByTestId('v18card-v18.12-PULLBACK-samebar').textContent).toBe('This signal was armed and fired on the same bar. The entry was set on that bar, and the low of that same bar (the high, for a SELL) had already reached it.');
  });

  it.each([[false], [null], [undefined]])('prints nothing about it when the record says %s (false, or a row older than the key)', async (v) => {
    vi.spyOn(api, 'v18Latest').mockResolvedValue(latest(fire({ armed_and_fired_same_bar: v as boolean | null | undefined })));
    render(<V18FiresCard symbol="GOLD" decimals={2} />);
    await waitFor(() => expect(screen.getByTestId('v18card-v18.12-PULLBACK')).toBeTruthy());
    expect(screen.queryByTestId('v18card-v18.12-PULLBACK-samebar')).toBeNull();
    expect(screen.getByTestId('v18-card').textContent).not.toContain('same bar');
  });
});

describe('one Smart Money switch (Shyam, 6-7 Dec 2026: S/R, FVG, liquidity, CHoCH, order blocks, BOS together, and the plan with entry / SL / TP)', () => {
  it('turns exactly the six named parts on and off, and leaves inducement and every other setting as they were', () => {
    expect([...SMC_TOGETHER].sort()).toEqual(['bos', 'choch', 'fvg', 'liq', 'ob', 'sr']);
    const base: SmcSettings = { ...SMC_DEFAULT, side: 'bull', history: true, tf: { ...SMC_DEFAULT.tf, ob: '1h' } };
    const on = smcTogether(base, true);
    expect(on.on).toEqual({ sr: true, fvg: true, bos: true, choch: true, ob: true, liq: true, idm: false });
    expect(on.side).toBe('bull'); expect(on.history).toBe(true); expect(on.tf.ob).toBe('1h');
    const idmKept = smcTogether({ ...base, on: { ...base.on, idm: true } }, false);
    expect(idmKept.on).toEqual({ sr: false, fvg: false, bos: false, choch: false, ob: false, liq: false, idm: true });
  });
  it('reads all / some / none from the six parts and the plan, never from inducement', () => {
    expect(smcTogetherState(SMC_DEFAULT, false)).toBe('none');
    expect(smcTogetherState({ ...SMC_DEFAULT, on: { ...SMC_DEFAULT.on, idm: true } }, false)).toBe('none');
    expect(smcTogetherState({ ...SMC_DEFAULT, on: { ...SMC_DEFAULT.on, fvg: true } }, false)).toBe('some');
    expect(smcTogetherState(SMC_DEFAULT, true)).toBe('some');                                   // the plan alone (Strategy 5 ticked by itself)
    expect(smcTogetherState(smcTogether(SMC_DEFAULT, true), false)).toBe('some');               // the six without the plan
    expect(smcTogetherState(smcTogether(SMC_DEFAULT, true), true)).toBe('all');
    expect(smcTogetherState(smcAll(SMC_DEFAULT, true), true)).toBe('all');
    expect(SMC_PLAN_ID).toBe('st-s-smc');
  });
});
