/**
 * THE SIMPLE TRADE CARD (Shyam, 2 Dec: "show ENTRY, STOP LOSS and TAKE PROFIT so simply that a five-year-old understands").
 *  (a) the card itself: BUY and SELL, one target and two, a zone entry, a level that was not sent, a price now that is not
 *      known, an idea that is not proven, an idea that is over — the words, the sentence and the arithmetic of every distance;
 *  (b) every place a trade idea is shown is entered once and carries the same card, with its technical rows still under it.
 * The card is display only: every number asserted here is a subtraction or a division of the levels the card was given.
 */
// @ts-expect-error — a Node built-in; the web tsconfig carries no Node types and the test only reads one file with it
import { readFileSync } from 'node:fs';
import { cleanup, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from '../api/client';
import type { AIPlan } from '../ai';
import type { BarRef, DecisionView, LaneCard, Level } from '../api/types';
import { PlanCard } from '../components/AIPanel';
import { LimitChecklistView, type LimitChecklist } from '../components/LimitChecklistTab';
import PatternReport from '../components/PatternReport';
import SimpleTradeCard, { NOT_GIVEN, NOW_UNKNOWN, UNPROVEN, lifeOfStatus, plainPrice, plainStatus, priceNowOf, staleLife, tradeModel, unprovenFromJournal, type PriceNow, type SimpleTrade } from '../components/SimpleTradeCard';
import StudyReport from '../components/StudyReport';
import TradingPanel, { currentLife, planLife } from '../components/TradingPanel';
import V18FiresCard, { V18_CARD_WALL, fireLife, fireUnproven } from '../components/V18FiresCard';
import type { DailyForecast, FcScenario } from '../forecast';
import { FC_DEFAULT } from '../forecast';
import { NO_COUNTS, STRATEGY_OF, type PatternData, type PatternId } from '../patterns';
import type { V18Latest, V18LatestFire, V18LatestPopulation } from '../v18';
import fixture from './decisionFixture.json';
import doc from './fixtures/study_payloads.json';

afterEach(() => { cleanup(); vi.restoreAllMocks(); });

const NOW = (price: number): PriceNow => ({ price, known: true, basis: 'last closed 1-minute bar, 10:30 UTC' });
const num = (s: string) => Number(s.replace(/,/g, ''));
/** the first "12.34 (0.56%)" of a sentence, as numbers */
const amount = (s: string) => { const m = /([\d,]+\.\d+) (?:in price )?\(([\d.]+)%/.exec(s)!; return { abs: num(m[1]), pct: Number(m[2]) }; };
// the short forms the card must never print without the full word beside it
const JARGON = /\b(SL|TP\d?|RR|R:R|ATR|pts|\d+(\.\d+)?R)\b/;
const card = (t: SimpleTrade) => { const r = render(<SimpleTradeCard {...t} testid="c" />); return within(r.container).getByTestId('c'); };

describe('the simple trade card — the words, the sentence, the arithmetic', () => {
  it('BUY with one target: the stop is below the entry and says "below", the target is above and says "above"', () => {
    const t: SimpleTrade = { side: 'BUY', entry: 4120.5, stop: 4105, targets: [4150], dec: 2, now: NOW(4130) };
    const el = card(t); const m = tradeModel(t);
    expect(within(el).getByTestId('stc-side').textContent).toBe('▲ BUY');
    expect(m.rows.map((r) => r.word)).toEqual(['ENTRY', 'STOP LOSS', 'TAKE PROFIT']);
    expect(m.rows.map((r) => r.price)).toEqual(['4,120.50', '4,105.00', '4,150.00']);
    expect(t.stop!).toBeLessThan(t.entry as number); expect(t.targets[0]!).toBeGreaterThan(t.entry as number);
    // each distance is |level − price now|, and its percent is that distance ÷ the price now
    for (const [row, level] of [[m.rows[0], 4120.5], [m.rows[1], 4105], [m.rows[2], 4150]] as const) {
      const a = amount(row.distance);
      expect(a.abs).toBeCloseTo(Math.abs(level - 4130), 2); expect(a.pct).toBeCloseTo((Math.abs(level - 4130) / 4130) * 100, 2);
      expect(row.where).toBe(level > 4130 ? 'above' : 'below'); expect(row.distance).toContain(`${level > 4130 ? 'above' : 'below'} the price now`);
    }
    expect(within(el).getByTestId('stc-stop').textContent).toContain('below the price now');
    expect(within(el).getByTestId('stc-target-0').textContent).toContain('above the price now');
    expect(within(el).getByTestId('stc-now').textContent).toBe('Price now: 4,130.00 (last closed 1-minute bar, 10:30 UTC)');
    // lose = entry − stop, win = target − entry, each as a percent of the entry; the ratio is win ÷ lose
    expect(m.loss).toBeCloseTo(15.5, 6); expect(m.wins[0]).toBeCloseTo(29.5, 6);
    expect(m.lose).toBe('If it goes wrong you lose: 15.50 in price (0.38% of the entry price).');
    expect(m.win).toBe('If it goes right you win: 29.50 in price (0.72% of the entry price).');
    expect(m.ratio).toBe('You can win 1.9 times what you risk.'); expect(29.5 / 15.5).toBeCloseTo(1.9, 1);
    expect(within(el).getByTestId('stc-do').textContent).toBe('What to do: Wait for the price to come down to 4,120.50, then buy. Get out at 4,105.00 if it goes wrong. Take your win at 4,150.00.');
    expect(el.textContent).toContain('Shown in price, not in money: this idea carries no trade size.');
    expect(el.querySelector('[data-testid=stc-unproven]')).toBeNull();
    expect(el.textContent).not.toMatch(JARGON);
  });

  it('SELL with two targets: the stop is above the entry and says "above", both targets are below, and the two rows are numbered', () => {
    const t: SimpleTrade = { side: 'SELL', entry: 2000, stop: 2010, targets: [1990, 1975], dec: 2, now: NOW(1996) };
    const el = card(t); const m = tradeModel(t);
    expect(within(el).getByTestId('stc-side').textContent).toBe('▼ SELL');
    expect(m.rows.map((r) => r.word)).toEqual(['ENTRY', 'STOP LOSS', 'TAKE PROFIT 1', 'TAKE PROFIT 2']);
    expect(t.stop!).toBeGreaterThan(t.entry as number);
    expect(m.rows[1].where).toBe('above'); expect(m.rows[2].where).toBe('below'); expect(m.rows[3].where).toBe('below');
    expect(m.rows[0].distance).toBe('4.00 (0.20%) above the price now');
    expect(m.lose).toBe('If it goes wrong you lose: 10.00 in price (0.50% of the entry price).');
    expect(m.win).toBe('If it goes right you win: 10.00 in price (0.50% of the entry price) at take profit 1, or 25.00 in price (1.25% of the entry price) at take profit 2.');
    expect(m.ratio).toBe('You can win 1.0 times what you risk at take profit 1, or 2.5 times what you risk at take profit 2.');
    expect(m.sentence).toBe('Wait for the price to go up to 2,000.00, then sell. Get out at 2,010.00 if it goes wrong. Take your win at 1,990.00 (take profit 1) or 1,975.00 (take profit 2).');
    expect(el.textContent).not.toMatch(JARGON);
  });

  it('the wording follows where the price is: above the entry "come down", under it "go up", on it "at the entry now"', () => {
    const t: SimpleTrade = { side: 'BUY', entry: 100, stop: 95, targets: [110], dec: 2 };
    expect(tradeModel({ ...t, now: NOW(103) }).sentence).toContain('Wait for the price to come down to 100.00, then buy.');
    expect(tradeModel({ ...t, now: NOW(98) }).sentence).toContain('Wait for the price to go up to 100.00, then buy.');
    expect(tradeModel({ ...t, now: NOW(100) }).sentence).toContain('The price is at the entry now (100.00): buy.');
    expect(tradeModel({ ...t, now: NOW(100) }).rows[0].distance).toBe('at the price now');
    // a price already on the wrong side of the stop is said, and no instruction to trade is given
    expect(tradeModel({ ...t, now: NOW(94) }).sentence).toBe('Do nothing. The price now is already on the wrong side of the stop loss.');
    expect(tradeModel({ ...t, side: 'SELL', stop: 105, targets: [90], now: NOW(106) }).sentence).toBe('Do nothing. The price now is already on the wrong side of the stop loss.');
  });

  it('a level that was not sent reads "not given" — nothing is put in its place, and what cannot be known is said', () => {
    const noStop = tradeModel({ side: 'BUY', entry: 100, stop: null, targets: [110, null], dec: 2, now: NOW(101) });
    expect(noStop.rows[1].price).toBe(NOT_GIVEN); expect(noStop.rows[1].given).toBe(false); expect(noStop.rows[1].distance).toBe('');
    expect(noStop.rows[3].price).toBe(NOT_GIVEN); expect(noStop.loss).toBeNull();
    expect(noStop.lose).toBe('If it goes wrong you lose: not known, because the stop loss is not given.');
    expect(noStop.ratio).toBe('');
    expect(noStop.sentence).toContain('No stop loss is given, so nothing says where to get out if it goes wrong.');
    expect(noStop.sentence).toContain('Take your win at 110.00.');
    const noEntry = tradeModel({ side: 'SELL', entry: null, stop: 105, targets: [90], dec: 2, now: NOW(101) });
    expect(noEntry.rows[0].price).toBe(NOT_GIVEN);
    expect(noEntry.lose).toContain('not known, because the entry is not given'); expect(noEntry.win).toContain('not known, because the entry is not given');
    expect(noEntry.sentence).toBe('Do nothing yet. No entry price is given.');
    expect(tradeModel({ side: null, entry: 100, stop: 95, targets: [110], dec: 2 }).sentence).toBe('Do nothing. The direction (buy or sell) is not given.');
    const el = card({ side: 'BUY', entry: 100, stop: null, targets: [null], dec: 2, now: NOW(101) });
    expect(within(el).getByTestId('stc-stop').textContent).toBe('STOP LOSSnot given');
    expect(within(el).getByTestId('stc-target-0').textContent).toBe('TAKE PROFITnot given');
    expect(within(el).getByTestId('stc-win').textContent).toBe('If it goes right you win: not known, because the take profit is not given.');
  });

  it('a price now that is unknown or not LIVE: every distance reads "price now not known", never a number', () => {
    const base: SimpleTrade = { side: 'BUY', entry: 100, stop: 95, targets: [110, 120], dec: 2 };
    for (const now of [undefined, null, { price: null, known: false, basis: 'no price was read' }, { price: 101, known: false, basis: 'the last price read is not live (STALE)' }] as (PriceNow | null | undefined)[]) {
      const m = tradeModel({ ...base, now });
      expect(m.rows.map((r) => r.distance)).toEqual([NOW_UNKNOWN, NOW_UNKNOWN, NOW_UNKNOWN, NOW_UNKNOWN]);
      expect(m.rows.every((r) => r.where === null)).toBe(true);
      expect(m.nowLine.startsWith('Price now: not known')).toBe(true); expect(m.nowLine).not.toContain('101');
      expect(m.sentence).toBe('Wait for the price to reach 100.00, then buy. Get out at 95.00 if it goes wrong. Take your win at 110.00 (take profit 1) or 120.00 (take profit 2).');
      // what is lost and won needs only the idea's own levels, so it is still shown
      expect(m.lose).toContain('5.00 in price (5.00% of the entry price)');
    }
    // the header's bar: usable only while its own freshness word is LIVE
    const bar = (state: string, price: number | null = 4248.15): BarRef => ({ price, tf: '1m', bar_open_ts: '2026-12-02T23:33:00+00:00', bar_close_ts: '2026-12-02T23:34:00+00:00', since_open_min: 1, since_close_min: 0,
      freshness: { state: state as never, age_min: 1, limit_min: 5, detail: '' }, source: 'x', source_kind: 'mt5_reporter', source_warning: '' });
    expect(priceNowOf(bar('LIVE'))).toEqual({ price: 4248.15, known: true, basis: 'last closed 1-minute bar, 23:34 UTC' });
    for (const st of ['STALE', 'UNKNOWN', 'INVALID', 'CLOSED']) { expect(priceNowOf(bar(st)).known).toBe(false); expect(priceNowOf(bar(st)).basis).toContain(st); }
    expect(priceNowOf(bar('LIVE', null)).known).toBe(false); expect(priceNowOf(null)).toEqual({ price: null, known: false, basis: 'no price was read' });
  });

  it('an idea that is not proven says so in a plain sentence; the journal counts decide the words and never say "proven"', () => {
    const el = card({ side: 'BUY', entry: 100, stop: 95, targets: [110], dec: 2, now: NOW(101), unproven: unprovenFromJournal([{ origin: 'LIVE', finished: 3 }, { origin: 'BACKFILL', finished: 500 }]) });
    expect(within(el).getByTestId('stc-unproven').textContent).toBe('⚠ NOT PROVEN. This plan is not proven yet. It has not been tested on enough real trades: 3 finished so far. Under 20 is luck; about 100 are needed to judge.');
    expect(unprovenFromJournal([])).toContain('0 finished so far'); expect(unprovenFromJournal(undefined).startsWith(UNPROVEN)).toBe(true);
    expect(unprovenFromJournal([{ origin: 'LIVE', finished: 40 }])).toBe('This plan is not proven yet. 40 finished trades are recorded; about 100 are needed to judge.');
    expect(unprovenFromJournal([{ origin: 'LIVE', finished: 150 }])).toBe('This plan is a study, not a proven rule. 150 finished trades are recorded: read the record below before you trust it.');
    expect(unprovenFromJournal([{ origin: 'LIVE', finished: 150 }], false)).toContain('not recorded on this timeframe');
    for (const n of [0, 19, 20, 99, 100, 5000]) expect(unprovenFromJournal([{ origin: 'LIVE', finished: n }])).not.toMatch(/\bis proven\b|\bproven\.$/);
  });

  it('an idea that is finished, cancelled or too old says "Do nothing." instead of an instruction to trade', () => {
    const el = card({ side: 'BUY', entry: 100, stop: 95, targets: [110], dec: 2, now: NOW(101), life: { stage: 'no', why: 'This idea is too old.' } });
    expect(within(el).getByTestId('stc-do').textContent).toBe('What to do: Do nothing. This idea is too old.');
    expect(el.getAttribute('data-stage')).toBe('no'); expect(within(el).getByTestId('stc-do').textContent).not.toMatch(/then buy|then sell/);
    // the study's own status words decide, with their short forms written out
    expect(lifeOfStatus('EXPIRED — entry never reached', true)).toEqual({ stage: 'no', why: 'This idea is too old. The record says: expired — entry never reached.' });
    expect(lifeOfStatus('NEVER ENTERED · EXPIRED', true).why).toContain('too old');
    expect(lifeOfStatus('ENTRY ALREADY PASSED — not recorded', true).why).toContain('too old');
    expect(lifeOfStatus('INVALIDATED before entry', true).why).toContain('cancelled');
    expect(lifeOfStatus('TP1 HIT, THEN SL', true)).toEqual({ stage: 'no', why: 'This idea is finished. The record says: take profit 1 hit, then stop loss.' });
    expect(lifeOfStatus('TP1 HIT, THEN EXPIRED', true).why).toContain('finished');
    expect(lifeOfStatus('WAITING FOR ENTRY', false)).toEqual({ stage: 'wait' }); expect(lifeOfStatus('OPEN · waiting for entry', false)).toEqual({ stage: 'wait' });
    for (const s of ['ENTERED · open', 'TP1 HIT · open for TP2', 'OPEN', 'LIVE', 'OPEN · entered']) expect(lifeOfStatus(s, false)).toEqual({ stage: 'started' });
    expect(plainStatus('TP2 (EPA) HIT')).toBe('take profit 2 (epa) hit');
    const started = tradeModel({ side: 'SELL', entry: 100, stop: 105, targets: [90], dec: 2, now: NOW(97), life: { stage: 'started' } });
    expect(started.sentence).toBe('This idea has already started at 100.00. Do not jump in late. If you are in it: get out at 105.00 if it goes wrong. Take your win at 90.00.');
    // a study made from a bar that is not LIVE is old, whatever its status
    expect(staleLife('STALE', { stage: 'wait' })).toEqual({ stage: 'no', why: 'This idea is too old. The market data is not live (STALE).' });
    expect(staleLife('LIVE', { stage: 'wait' })).toEqual({ stage: 'wait' }); expect(staleLife(undefined, { stage: 'started' })).toEqual({ stage: 'started' });
  });

  it('a zone entry is shown as the zone the study gives — no middle price is made up; the two ends are the two edges', () => {
    const t: SimpleTrade = { side: 'SELL', entry: [4262.46, 4268.96], stop: 4292.06, targets: [4234.94, 4219.97], dec: 2, now: NOW(4248.15) };
    const m = tradeModel(t);
    expect(m.rows[0].price).toBe('4,262.46 to 4,268.96');
    expect(amount(m.rows[0].distance).abs).toBeCloseTo(4262.46 - 4248.15, 2);                 // to the nearer edge
    expect(m.loss).toEqual([expect.closeTo(4292.06 - 4268.96, 6), expect.closeTo(4292.06 - 4262.46, 6)]);
    expect(m.wins[0]).toEqual([expect.closeTo(4262.46 - 4234.94, 6), expect.closeTo(4268.96 - 4234.94, 6)]);
    expect(m.lose).toBe('If it goes wrong you lose: between 23.10 and 29.60 in price (0.54% to 0.69% of the entry price), depending on where in the zone you get in.');
    expect(m.win).toContain('between 27.52 and 34.02 in price (0.65% to 0.80% of the entry price) at take profit 1, depending on where in the zone you get in');
    // worst edge: smallest win ÷ largest loss; best edge: largest win ÷ smallest loss
    expect(m.ratio).toContain(`between ${(27.52 / 29.6).toFixed(1)} and ${(34.02 / 23.1).toFixed(1)} times what you risk at take profit 1`);
    expect(m.sentence).toContain('Wait for the price to go up into the zone from 4,262.46 to 4,268.96, then sell.');
    expect(tradeModel({ ...t, now: NOW(4265) }).rows[0].distance).toBe('the price now is inside this zone');
    expect(tradeModel({ ...t, now: NOW(4265) }).sentence).toContain('The price is inside the entry zone now (4,262.46 to 4,268.96): sell.');
    // a "zone" whose two ends print the same is one price
    expect(tradeModel({ ...t, entry: [100, 100], stop: 105, targets: [90] }).rows[0].price).toBe('100.00');
  });

  it('levels in the wrong order for the side are said, with no ratio and no instruction', () => {
    const m = tradeModel({ side: 'BUY', entry: 100, stop: 105, targets: [110], dec: 2, now: NOW(108) });
    expect(m.inOrder).toBe(false); expect(m.ratio).toBe('');
    expect(m.sentence).toBe('Do nothing. These prices are not in the right order for a BUY: read the detailed rows below.');
  });

  it('prints the level it was given, only with thousands commas, at the instrument\'s own decimals', () => {
    expect(plainPrice(4120.5, 2)).toBe('4,120.50'); expect(plainPrice(1.08345, 5)).toBe('1.08345'); expect(plainPrice(112030, 1)).toBe('112,030.0');
  });

  it('one block of CSS: entry blue, stop red, target green, each readable (over 4.5 : 1) on the card and on its tinted row; BUY / SELL uses none of the three', () => {
    const css: string = readFileSync('src/styles.css', 'utf8');     // vitest runs in web/ (scripts/check.sh, CI)
    const v = (name: string) => new RegExp(`--stc-${name}: (#[0-9a-f]{6})`, 'i').exec(css)![1];
    const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
    const lum = (c: number[]) => { const [r, g, b] = c.map((x) => { const s = x / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
    const ratio = (a: number[], b: number[]) => { const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x); return (hi + 0.05) / (lo + 0.05); };
    const bg = rgb(v('bg'));
    const hue = (c: number[]) => { const [r, g, b] = c; return r > g && r > b ? 'red' : g > r && g > b ? 'green' : 'blue'; };
    expect(hue(rgb(v('entry')))).toBe('blue'); expect(hue(rgb(v('stop')))).toBe('red'); expect(hue(rgb(v('target')))).toBe('green');
    for (const name of ['entry', 'stop', 'target', 'text', 'soft', 'warn']) {
      const fg = rgb(v(name)); const tinted = bg.map((x, i) => Math.round(x * 0.9 + fg[i] * 0.1));     // the row's own 10 % tint
      expect(ratio(fg, bg), name).toBeGreaterThan(4.5); expect(ratio(fg, tinted), `${name} on its tint`).toBeGreaterThan(4.5);
    }
    expect(ratio(rgb(v('soft')), rgb(v('entry')).map((x, i) => Math.round(bg[i] * 0.9 + x * 0.1)))).toBeGreaterThan(4.5);     // the distance line on a tinted row
    expect(css).toMatch(/\.stc-side \{ background: var\(--stc-text\); color: var\(--stc-bg\)/);
    expect((css.match(/THE SIMPLE TRADE CARD/g) ?? []).length).toBe(1);
  });
});

// ---------------------------------------------------------------- (b) every place a trade idea is shown
const scenarios = doc.scenarios as unknown as Record<string, { payload: PatternData }>;
const only = (...ids: string[]) => ((id: string) => ids.includes(id)) as never;
const report = (name: string, ids: string[], now: PriceNow | null = null, over: Partial<PatternData> = {}) => {
  const d = { ...scenarios[name].payload, ...over } as PatternData;
  return { d, ...render(<PatternReport data={d} on={only(...ids)} symbol={d.symbol} tf={d.tf} now={now} />) };
};
const sameCard = (el: Element) => { expect(el.className).toMatch(/^stc stc-(wait|started|no)$/); for (const k of ['stc-side', 'stc-now', 'stc-entry', 'stc-stop', 'stc-target-0', 'stc-lose', 'stc-win', 'stc-do']) expect(el.querySelector(`[data-testid=${k}]`), k).not.toBeNull(); expect(el.textContent).not.toMatch(JARGON); };

describe('every place a trade idea is shown carries the simple card, and keeps its technical rows', () => {
  it('the Fibonacci plan: a BUY that waits — entry at B, stop at C under it, the card first and the plan table still there', () => {
    const { d, container } = report('fib_plan_open', ['st-fib'], NOW(109));
    const x = d.fib!.plans![d.fib!.plans!.length - 1]; const el = container.querySelector('[data-testid=stc-fib]')!;
    sameCard(el); expect(el.getAttribute('data-side')).toBe('BUY'); expect(el.getAttribute('data-stage')).toBe('wait');
    expect(el.querySelector('[data-testid=stc-entry]')!.textContent).toContain(plainPrice(x.entry, 2));
    expect(el.querySelector('[data-testid=stc-stop]')!.textContent).toContain(plainPrice(x.sl, 2));
    expect(x.sl).toBeLessThan(x.entry); expect(el.querySelector('[data-testid=stc-stop]')!.textContent).toContain('below the price now');
    expect(el.querySelector('[data-testid=stc-do]')!.textContent).toContain(`Wait for the price to go up to ${plainPrice(x.entry, 2)}, then buy.`);
    expect(el.querySelector('[data-testid=stc-unproven]')!.textContent).toContain('This plan is not proven yet.');
    const table = container.querySelector('[data-testid=st-fib-plan-table]')!;
    expect(table.textContent).toContain('WAITING FOR ENTRY'); expect(el.compareDocumentPosition(table) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(container.querySelector('[data-testid=st-fib-plan]')!.textContent).toContain('HYPOTHETICAL ANALYSIS LEVEL');
  });

  it('the Fibonacci plan whose entry had already passed: "Do nothing", and it says it will never be tested', () => {
    const { container } = report('fib_plan_passed', ['st-fib'], NOW(118));
    const el = container.querySelector('[data-testid=stc-fib]')!;
    expect(el.getAttribute('data-stage')).toBe('no');
    expect(el.querySelector('[data-testid=stc-do]')!.textContent).toContain('Do nothing. This idea is too old. The record says: entry already passed — not recorded.');
    expect(el.querySelector('[data-testid=stc-unproven]')!.textContent).toContain('This one is not recorded, so it will never be tested.');
    expect(container.querySelector('[data-testid=st-fib-plan-table]')!.textContent).toContain('ENTRY ALREADY PASSED — not recorded');
  });

  it('a study on a bar that is not LIVE: the existing DATA STALE banner stays and the card says "Do nothing"', () => {
    const { container } = report('fib_plan_open', ['st-fib'], { price: 109, known: false, basis: 'the last price read is not live (STALE)' },
      { freshness: { state: 'STALE', age_min: 400, limit_min: 60, note: '', newest_bar: '' } });
    expect(container.querySelector('[data-testid=st-stale]')!.textContent).toContain('DATA STALE');
    const el = container.querySelector('[data-testid=stc-fib]')!;
    expect(el.querySelector('[data-testid=stc-do]')!.textContent).toBe('What to do: Do nothing. This idea is too old. The market data is not live (STALE).');
    expect(el.querySelector('[data-testid=stc-entry]')!.textContent).toContain(NOW_UNKNOWN);
  });

  it('the Wolfe wave: a BUY and a SELL, each entered at its bar\'s close (already started); one that was gone at confirmation says "Do nothing"', () => {
    for (const [name, side] of [['wolfe_bull_live', 'BUY'], ['wolfe_bear_live', 'SELL']] as const) {
      const { d, container } = report(name, ['st-wolfe'], NOW(scenarios[name].payload.last_close!));
      const wp = d.wolfe!.pattern!; const el = container.querySelector('[data-testid=stc-wolfe]')!;
      sameCard(el); expect(el.getAttribute('data-side')).toBe(side); expect(el.getAttribute('data-stage')).toBe('started');
      expect(side === 'BUY' ? wp.sl < wp.entry : wp.sl > wp.entry).toBe(true);
      expect(el.querySelector('[data-testid=stc-do]')!.textContent).toContain(`This idea has already started at ${plainPrice(wp.entry, 2)}. Do not jump in late.`);
      expect(container.querySelector('[data-testid=st-wolfe-pattern]')!.textContent).toContain('R:R');      // the technical table is still under it
      cleanup();
    }
    const { container } = report('wolfe_gone', ['st-wolfe'], NOW(109));
    expect(container.querySelector('[data-testid=stc-wolfe] [data-testid=stc-do]')!.textContent).toContain('Do nothing. This idea is too old. The price was already past the target or the stop');
    expect(container.querySelector('[data-testid=st-wolfe-gone]')).not.toBeNull();
  });

  it('the Elliott count sends no entry price: the ENTRY row says "not given" and nothing is put in its place', () => {
    const { d, container } = report('zigzag_leg', ['st-elliott'], NOW(112.5));
    const c = d.elliott!.count!; const el = container.querySelector('[data-testid=stc-elliott]')!;
    sameCard(el);
    expect(el.querySelector('[data-testid=stc-entry]')!.textContent).toBe('ENTRYnot given');
    expect(el.querySelector('[data-testid=stc-stop]')!.textContent).toContain(plainPrice(c.invalidation, 2));
    expect(el.querySelector('[data-testid=stc-target-1]')!.textContent).toContain(plainPrice(c.target_2, 2));
    expect(el.querySelector('[data-testid=stc-do]')!.textContent).toMatch(/Do nothing/);
    expect(el.querySelector('[data-testid=stc-lose]')!.textContent).toContain('not known, because the entry is not given');
  });

  it('swing setups, ZigZag and the four strategies: the newest plan on the card (a zone stays a zone), every plan still in the table', () => {
    const m = report('market_1h', ['st-swing', 'st-zigzag', 'st-s-asia', 'st-s-break', 'st-s-range'], NOW(scenarios.market_1h.payload.last_close!));
    const sw = m.container.querySelector('[data-testid=stc-swing]')!; sameCard(sw);
    expect(sw.getAttribute('data-side')).toBe('SELL'); expect(sw.getAttribute('data-stage')).toBe('started');
    expect(m.container.querySelector('[data-testid=st-swing-table]')).not.toBeNull();
    const zz = m.container.querySelector('[data-testid=stc-zigzag]')!; sameCard(zz);
    expect(zz.querySelector('[data-testid=stc-do]')!.textContent).toContain('Do nothing. This idea is finished. The record says: stop loss hit.');
    for (const pid of ['st-s-asia', 'st-s-break', 'st-s-range']) { sameCard(m.container.querySelector(`[data-testid=stc-${pid}]`)!); expect(m.container.querySelector(`[data-testid=${pid}-table]`)).not.toBeNull(); }
    const range = m.d.strategies!['range-revert'].plans.slice(-1)[0];
    expect(m.container.querySelector('[data-testid=stc-st-s-range] [data-testid=stc-entry]')!.textContent).toContain(plainPrice(range.zone_low, 2));
    expect(m.container.querySelector('[data-testid=stc-st-s-range] [data-testid=stc-entry]')!.textContent).not.toContain(' to ');
    cleanup();
    const z = report('zigzag_leg', ['st-zigzag'], NOW(112.5)); const p = z.d.zigzag!.plans.slice(-1)[0];
    const el = z.container.querySelector('[data-testid=stc-zigzag]')!;
    expect(el.getAttribute('data-side')).toBe('BUY'); expect(el.getAttribute('data-stage')).toBe('wait');
    expect(el.querySelector('[data-testid=stc-entry]')!.textContent).toContain(`${plainPrice(p.zone_low, 2)} to ${plainPrice(p.zone_high, 2)}`);
    expect(p.sl).toBeLessThan(p.zone_low);
    cleanup();
    const t = report('trend_pullback', ['st-s-trend'], NOW(116));
    const tp = t.container.querySelector('[data-testid=stc-st-s-trend]')!; sameCard(tp);
    expect(tp.getAttribute('data-stage')).toBe('wait'); expect(tp.querySelector('[data-testid=stc-do]')!.textContent).toContain('Wait for the price to come down into the zone');
  });

  it('the daily forecast scenario: the card first, the scenario table under it; a price that is not live means "Do nothing"', () => {
    const sc: FcScenario = { module: 'daily-forecast', side: 'bearish', direction: 'SHORT', pattern: 'ADR FULL — TOP IN (fade)', entry: 4250, sl: 4262, tp1: 4238, tp2: 4226, invalidation: 4262, rr1: 1, rr2: 2,
      horizon: 'end of the broker day', horizon_bars: 40, made_bar: 1796120100, made_bar_utc: '2026-12-01T10:15:00+00:00', status: 'confirmed', confidence: 'UNKNOWN', level_label: 'HYPOTHETICAL ANALYSIS LEVEL', rule: 'fade rule' };
    const daily = { symbol: 'GOLD', state: 'OK', kind: '', method_version: 'daily-forecast-v1', methodology: {}, level_label: 'HYPOTHETICAL ANALYSIS LEVEL', confidence: 'UNKNOWN', decimals: 2, as_of: '', adr: 40, adr_days: 14,
      day_high: 4255, day_low: 4215, last: 4248, top: 4255, bottom: 4215, top_done: true, bottom_done: false, used_pct: 100, move_pct: 20, status: 'TOP IN (ADR FULL)', room_up: 0, room_down: 33,
      scenarios: [sc], history: [], outlooks: {}, journal: [{ timeframe: '15m', origin: 'LIVE', recorded: 9, open: 2, finished: 7, tp1: 3, tp2: 1, tp1_rate_pct: 43, tp2_rate_pct: 14, sample: 'LUCK', judgeable: false }] } as unknown as DailyForecast;
    const draw = (now: PriceNow) => render(<StudyReport symbol="GOLD" daily={daily} ranking={null} showDaily showRanking={false} err="" s={FC_DEFAULT} onChange={() => undefined} now={now} />);
    let r = draw(NOW(4248));
    const el = r.container.querySelector('[data-testid=stc-forecast]')!; sameCard(el);
    expect(el.getAttribute('data-side')).toBe('SELL'); expect(el.querySelector('[data-testid=stc-stop]')!.textContent).toContain('14.00 (0.33%) above the price now');
    expect(el.querySelector('[data-testid=stc-ratio]')!.textContent).toBe('You can win 1.0 times what you risk at take profit 1, or 2.0 times what you risk at take profit 2.');
    expect(el.querySelector('[data-testid=stc-unproven]')!.textContent).toContain('7 finished so far');
    const sn = r.container.querySelector('[data-testid=fc-scenario]')!;
    expect(sn.textContent).toContain('R:R'); expect(sn.textContent).toContain('HYPOTHETICAL ANALYSIS LEVEL'); expect(sn.textContent).toContain('close beyond 4262.00');
    cleanup();
    r = draw({ price: 4248, known: false, basis: 'the last price read is not live (STALE)' });
    expect(r.container.querySelector('[data-testid=stc-forecast] [data-testid=stc-do]')!.textContent).toContain('Do nothing. This idea is too old. The price now is not known');
  });

  const fire = (over: Partial<V18LatestFire>): V18LatestFire => ({ signal_id: 'PB-BUY-20261201101500', tf: '15m', type: 'PULLBACK', direction: 'BUY', bar_time: 1796120100, bar_close: 1796121000, bar_time_utc: '2026-12-01T10:15:00+00:00',
    bar_close_utc: '2026-12-01T10:30:00+00:00', mode: 'LIVE', engine: 'v18.12-terminal-1', recorded_at: '2026-12-01T10:30:40+00:00', entry: 4012.5, sl: 4001.25, tp1: 4020.75, tp2: 4027.35,
    rr: 0.73, rr2: 1.32, grade: 'A', score: null, age_min: 42, journal_note: '', journal: null, ...over });
  const pop = (over: Partial<V18LatestPopulation>): V18LatestPopulation => ({ population: 'v18.12', engine: 'v18.12-terminal-1', fixes: [], label: 'v18.12 — the Pine as it is', tradingview_twin: true, parity_proven: false, market: 'LIVE', market_note: '',
    counts: { LIVE: 7, BACKFILL: 31 }, fires: { PULLBACK: fire({}), SMART_SCALP: null }, ...over });
  const latest = (pops: V18LatestPopulation[]): V18Latest => ({ as_of: '2026-12-01T11:12:00+00:00', symbol: 'GOLD', wall: V18_CARD_WALL, sends: 'nothing', live_rule: '', recorder: { state: 'RUNNING', note: '', last_pass_at: '2026-12-01T11:11:30+00:00', interval_s: 60, tfs: ['15m'] }, populations: pops });

  it('the v18 card: a BUY that waits and a SELL that is finished, both NOT PROVEN in the engine\'s own terms; every existing line stays', async () => {
    vi.spyOn(api, 'v18Latest').mockResolvedValue(latest([pop({}), pop({ population: 'v18.13', label: 'v18.13 — corrected (no TradingView twin)', tradingview_twin: false,
      fires: { PULLBACK: null, SMART_SCALP: fire({ type: 'SMART_SCALP', direction: 'SELL', mode: 'BACKFILL', entry: 4012.5, sl: 4020, tp1: 4005, tp2: null,
        journal: { module: 'v1813-smart-scalp', method_version: 'v18.13-terminal-1', result: 'SL HIT', finished: true, r_multiple: -1, rule: 'score-v1' } }) } })]));
    render(<V18FiresCard symbol="GOLD" decimals={2} now={NOW(4015)} />);
    await waitFor(() => expect(screen.getByTestId('v18card-v18.12-PULLBACK-simple')).toBeTruthy());
    const a = screen.getByTestId('v18card-v18.12-PULLBACK-simple'); sameCard(a);
    expect(a.getAttribute('data-side')).toBe('BUY');
    expect(within(a).getByTestId('stc-stop').textContent).toBe('STOP LOSS4,001.2513.75 (0.34%) below the price now');
    expect(within(a).getByTestId('stc-lose').textContent).toBe('If it goes wrong you lose: 11.25 in price (0.28% of the entry price).');
    expect(within(a).getByTestId('stc-do').textContent).toContain('Wait for the price to come down to 4,012.50, then buy. Get out at 4,001.25 if it goes wrong.');
    expect(within(a).getByTestId('stc-unproven').textContent).toBe("⚠ NOT PROVEN. This plan is not proven yet. It is this terminal's copy of the TradingView indicator, and the copy has not been checked against TradingView's real signals.");
    const b = screen.getByTestId('v18card-v18.13-SMART_SCALP-simple');
    expect(b.getAttribute('data-side')).toBe('SELL'); expect(within(b).getByTestId('stc-stop').textContent).toContain('above the price now');
    expect(within(b).getByTestId('stc-target-1').textContent).toBe('TAKE PROFIT 2not given');
    expect(within(b).getByTestId('stc-do').textContent).toBe('What to do: Do nothing. This idea is finished. The record says: stop loss hit.');
    expect(within(b).getByTestId('stc-unproven').textContent).toContain('It comes from a corrected rule that no TradingView script runs');
    expect(within(b).getByTestId('stc-unproven').textContent).toContain('It was also calculated afterwards from stored bars, not seen live.');
    // nothing that was on the card before is gone
    expect(screen.getByTestId('v18-card-wall').textContent).toBe(V18_CARD_WALL);
    const row = screen.getByTestId('v18card-v18.12-PULLBACK').textContent!;
    for (const t of ['R:R 0.73 / 1.32', '4012.50', '4001.25', 'PB-BUY-20261201101500', 'LIVE', 'score-v1: not available']) expect(row).toContain(t);
    expect(screen.getByTestId('v18card-v18.12').textContent).toContain("parity with TradingView's real fires: NOT proven");
  });

  it('the v18 card: what to do comes from the record — the market word, then the journal, then the 12-hour life of a signal', () => {
    expect(fireLife(fire({}), 'STALE').why).toContain('This idea is too old. The market data is not live (stale)');
    expect(fireLife(fire({}), 'UNKNOWN').stage).toBe('no'); expect(fireLife(fire({}), 'NOT_IN_THE_RECORDERS_LIST').stage).toBe('no');
    expect(fireLife(fire({ age_min: 42 }), 'LIVE')).toEqual({ stage: 'wait' });
    expect(fireLife(fire({ age_min: 42, type: 'SMART_SCALP' }), 'LIVE')).toEqual({ stage: 'started' });      // a smart scalp enters at its bar's close
    expect(fireLife(fire({ age_min: 721 }), 'LIVE')).toEqual({ stage: 'no', why: 'This idea is too old. It is 12.0 hours old and a signal lives 12 hours.' });
    const j = (result: string, finished: boolean) => fire({ age_min: 5000, journal: { module: 'v18-pullback', method_version: 'x', result, finished, r_multiple: null, rule: 'score-v1' } });
    expect(fireLife(j('EXPIRED (never entered)', true), 'LIVE').why).toContain('too old');
    expect(fireLife(j('OPEN · waiting for entry', false), 'LIVE')).toEqual({ stage: 'wait' });
    expect(fireLife(j('TP1 HIT · open for TP2', false), 'LIVE')).toEqual({ stage: 'started' });
    expect(fireUnproven({ tradingview_twin: true, parity_proven: true }, fire({}))).toBeNull();
  });

  const decision = (over: Partial<DecisionView> = {}) => ({ ...(fixture as unknown as DecisionView), ...over });
  const panel = (d: DecisionView) => { vi.spyOn(api, 'v18Latest').mockResolvedValue(latest([])); return render(<TradingPanel d={d} err="" health={null} onTicket={() => undefined} />); };

  it('SignalMesh\'s plan card: an expired plan says "Do nothing. This idea is too old."; a live one is an instruction; its own rows stay', () => {
    const d0 = decision(); const b = d0.brain_plan.signal!;
    let r = panel(d0);
    let el = within(r.getByTestId('brain-plan')).getByTestId('stc-plan'); sameCard(el);
    expect(el.getAttribute('data-side')).toBe('SELL'); expect(b.sl!).toBeGreaterThan(b.entry!);
    expect(within(el).getByTestId('stc-do').textContent).toBe(`What to do: Do nothing. This idea is too old. It is ${b.age_h} hours old and a plan lives 12 hours.`);
    expect(r.getByTestId('brain-plan').textContent).toContain('lifecycle 12h'); expect(r.getByTestId('brain-plan').textContent).toContain('not a broker order');
    cleanup();
    const live = { ...b, stale: false, bucket: 'ACTIVE' as const, age_h: 1, entry: 4260, sl: 4270, tp1: 4250, tp2: 4240 };
    r = panel(decision({ brain_plan: { ...d0.brain_plan, state: 'LIVE', signal: live } }));
    el = within(r.getByTestId('brain-plan')).getByTestId('stc-plan');
    expect(within(el).getByTestId('stc-do').textContent).toContain('Wait for the price to go up to 4,260.00, then sell. Get out at 4,270.00 if it goes wrong.');
    expect(within(el).getByTestId('stc-stop').textContent).toContain('above the price now');
    for (const [bucket, word] of [['REJECTED', 'rejected'], ['PENDING', 'waiting to be approved'], ['OTHER', 'not active'], ['EXPIRED', 'too old']] as const)
      expect(planLife({ ...d0.brain_plan, state: 'LIVE', signal: { ...live, bucket } }).why).toContain(word);
    expect(planLife({ ...d0.brain_plan, state: 'STALE', signal: live }).stage).toBe('no');
  });

  it('a desk lane with a plan: the card, marked as a paper plan that is not proven', () => {
    const lane = { label: 'Session', engine: 'session-v1', tf: '15m', decision: 'BUY', order_type: 'BUY LIMIT', entry: 4091.34, sl: 4087.66, tp1: 4147.05, tp2: 4150.73, rr1: 15.1, reasons: [], verdict: '', paper: true } as LaneCard;
    const r = panel(decision({ lanes: [lane] }));
    const el = within(r.getByTestId('desk-lanes')).getByTestId('stc-lane'); sameCard(el);
    expect(el.getAttribute('data-side')).toBe('BUY'); expect(within(el).getByTestId('stc-stop').textContent).toContain('below the price now');
    expect(within(el).getByTestId('stc-do').textContent).toContain('Wait for the price to come down to 4,091.34, then buy.');
    expect(within(el).getByTestId('stc-unproven').textContent).toContain('This plan is not proven yet. It is a paper plan');
    expect(r.getByTestId('desk-lanes').textContent).toContain('PAPER');
  });

  it('SignalMesh\'s current levels: only plan state READY is an instruction; WAIT, INVALIDATED and UNKNOWN say "Do nothing"', () => {
    const lv = (key: string, kind: Level['kind'], value: number): Level => ({ key, label: key, kind, value, stale: false, origin: 'engine' });
    const levels = [lv('entry', 'entry', 4240), lv('sl', 'sl', 4230), lv('tp1', 'tp', 4255)];
    const r = panel(decision({ summary: 'READY', engine_status: 'READY', order_type: 'BUY LIMIT', levels }));
    const el = r.getByTestId('stc-current'); sameCard(el);
    expect(el.getAttribute('data-side')).toBe('BUY');
    expect(within(el).getByTestId('stc-target-1').textContent).toBe('TAKE PROFIT 2not given');      // tp2 was not sent: said, not computed
    expect(within(el).getByTestId('stc-do').textContent).toContain('Wait for the price to come down to 4,240.00, then buy.');
    expect(currentLife(decision({ summary: 'WAIT', levels })).why).toContain('SignalMesh says WAIT');
    expect(currentLife(decision({ summary: 'INVALIDATED', levels })).why).toContain('no longer valid');
    expect(currentLife(decision({ summary: 'UNKNOWN', levels })).stage).toBe('no');
    expect(currentLife(decision({ summary: 'READY', levels: [{ ...levels[0], stale: true }] }))).toEqual({ stage: 'no', why: 'This idea is too old.' });
  });

  it('the limit checklist: its own word decides, and it says it was never tested', () => {
    const base: LimitChecklist = { symbol: 'BTC', state: 'OK', note: '', kind: 'TERMINAL STUDY', method_version: 'limit-checklist-v1', methodology: {}, recorded: false, source: '', daily_bars: 320, h4_bars: 120, side: 'SELL',
      verdict: 'WAIT', verdict_why: '', steps: [], plan: { price: 60143.3, price_basis: 'newest closed 1m close (2026-11-22 13:19 UTC)', price_is_1m: true, atr_4h: 410, side: 'SELL', order_type: 'SELL LIMIT', zone_low: 61800, zone_high: 62102,
        entry: 61951, sl: 62350.4, tp1: 59850, tp2: 59324, rr1: 5.26, rr2: 1.57 }, averages: null, calculated_at: '', through_daily_utc: null, through_h4_utc: null, level_label: 'HYPOTHETICAL ANALYSIS LEVEL', decimals: 1 };
    let r = render(<LimitChecklistView d={base} />);
    let el = r.getByTestId('stc-checklist'); sameCard(el);
    expect(within(el).getByTestId('stc-do').textContent).toBe('What to do: Do nothing. Not now: the checklist says WAIT.');
    expect(within(el).getByTestId('stc-entry').textContent).toContain('1,807.7 (3.01%) above the price now');
    expect(within(el).getByTestId('stc-unproven').textContent).toContain('it was never tested against results');
    expect(r.getByTestId('lc-plan').textContent).toContain('risk per unit');
    cleanup();
    r = render(<LimitChecklistView d={{ ...base, verdict: 'CHECKLIST HOLDS' }} />);
    expect(within(r.getByTestId('stc-checklist')).getByTestId('stc-do').textContent).toContain('Wait for the price to go up to 61,951.0, then sell.');
    cleanup();
    r = render(<LimitChecklistView d={{ ...base, verdict: 'CHECKLIST HOLDS', plan: { ...base.plan!, price_is_1m: false }, market_status: { open: false, why: 'weekend' } }} />);
    el = r.getByTestId('stc-checklist');
    expect(within(el).getByTestId('stc-entry').textContent).toContain(NOW_UNKNOWN);                 // only a 4-hour close was read: not a price now
    expect(within(el).getByTestId('stc-do').textContent).toBe('What to do: Do nothing. Not now: the market is closed.');
  });

  it('the AI plan: one target, no price now, "not validated" from SignalMesh\'s own label; a refused plan says "Do nothing"', () => {
    const plan = (over: Partial<AIPlan> = {}): AIPlan => ({ id: 3, label: 'AI plan - not validated, not a signal', created_at: null, provider: 'anthropic', model: 'm', symbol: 'GOLD', tf: '15m', side: 'SELL', entry: 2000, sl: 2010, tp1: 1990, tp2: null,
      verdict: 'ACCEPTED', verdict_reason: '', bias_at_plan: 'bearish', outcome: 'WAITING', r: null, entered_at: null, finished_at: null, stamps: {}, score_rule: '', ...over });
    let r = render(<PlanCard p={plan()} decimals={2} />);
    let el = r.getByTestId('stc-ai'); sameCard(el);
    expect(el.querySelectorAll('.stc-target').length).toBe(1); expect(within(el).getByTestId('stc-target-0').textContent).toBe(`TAKE PROFIT1,990.00${NOW_UNKNOWN}`);
    expect(within(el).getByTestId('stc-unproven').textContent).toContain('It was written by an AI model and is not validated.');
    expect(within(el).getByTestId('stc-do').textContent).toContain('Do nothing. This card cannot say whether the idea has started');
    expect(r.getByTestId('ai-plan').textContent).toContain('recorded · scored on closed candles');
    cleanup();
    r = render(<PlanCard p={plan({ verdict: 'REFUSED_STALE', verdict_reason: 'candles 3h old' })} decimals={2} />);
    el = r.getByTestId('stc-ai');
    expect(within(el).getByTestId('stc-do').textContent).toBe('What to do: Do nothing. This plan was refused: it was built on data that is not live.');
    cleanup();
    r = render(<PlanCard p={plan({ outcome: 'SL', r: -1 })} decimals={2} />);
    expect(within(r.getByTestId('stc-ai')).getByTestId('stc-do').textContent).toBe('What to do: Do nothing. This idea is finished. Its record says: stop loss.');
  });
});

describe('the sentence when the limit entry has already been passed (platform entry_state / order type)', () => {
  const sell: SimpleTrade = { side: 'SELL', entry: 4120, stop: 4140, targets: [4090, 4070], dec: 2 };
  it('entry_state PAST: says the price has passed the entry, a limit would fill at once, do nothing — not "wait for the price to come down"', () => {
    const m = tradeModel({ ...sell, now: NOW(4125), orderType: 'SELL LIMIT', entryState: { state: 'PAST', beyond_stop: false, r_if_filled: 0.25 } });
    expect(m.sentence).toMatch(/^Do nothing\. The price has already passed the entry 4,120\.00/);
    expect(m.sentence).toMatch(/would fill at once/);
    expect(m.sentence).toMatch(/not a pullback any more/);
    expect(m.sentence).not.toMatch(/Wait for the price/);
    expect(m.sentence).not.toMatch(JARGON);
  });
  it('beyond the stop is said too', () => {
    const m = tradeModel({ ...sell, now: NOW(4125), orderType: 'SELL LIMIT', entryState: { state: 'PAST', beyond_stop: true, r_if_filled: -0.3 } });
    expect(m.sentence).toMatch(/already beyond the stop loss/);
    expect(m.sentence).toMatch(/0\.30 times what you risk in loss/);
  });
  it('a LIMIT order type alone is enough when the price is on the fill side (SELL LIMIT, price above the entry; BUY LIMIT, price below)', () => {
    expect(tradeModel({ ...sell, now: NOW(4130), orderType: 'SELL LIMIT' }).sentence).toMatch(/^Do nothing\. The price has already passed the entry/);
    const buy: SimpleTrade = { side: 'BUY', entry: 4100, stop: 4080, targets: [4130, null], dec: 2 };
    expect(tradeModel({ ...buy, now: NOW(4095), orderType: 'BUY LIMIT' }).sentence).toMatch(/buy limit placed now would fill at once/);
  });
  it('AHEAD, a STOP order, no order type, or an unknown price: the old sentences, unchanged', () => {
    expect(tradeModel({ ...sell, now: NOW(4100), orderType: 'SELL LIMIT', entryState: { state: 'AHEAD' } }).sentence).toBe(tradeModel({ ...sell, now: NOW(4100) }).sentence);
    expect(tradeModel({ ...sell, now: NOW(4100), orderType: 'SELL LIMIT' }).sentence).toMatch(/^Wait for the price to go up to 4,120\.00, then sell\./);
    expect(tradeModel({ ...sell, now: NOW(4130) }).sentence).toMatch(/^Wait for the price to come down to 4,120\.00, then sell\./);   // no order type: as before
    expect(tradeModel({ ...sell, now: NOW(4130), orderType: 'SELL STOP' }).sentence).toMatch(/^Wait for the price to come down/);
    expect(tradeModel({ ...sell, now: null, orderType: 'SELL LIMIT', entryState: { state: 'UNKNOWN' } }).sentence).toMatch(/^Wait for the price to reach 4,120\.00, then sell\./);
  });
  it('a finished idea still says why it is finished, not the passed-entry sentence', () => {
    expect(tradeModel({ ...sell, now: NOW(4125), orderType: 'SELL LIMIT', entryState: { state: 'PAST' }, life: { stage: 'no', why: TOO_OLD_TEST } }).sentence).toMatch(/too old/);
  });
});
const TOO_OLD_TEST = 'This idea is too old.';

// ---------------------------------------------------------------- (c) "Do nothing" is said at the TOP (Shyam, 17 Dec 2026)
describe('an idea that says "Do nothing" says it in the head of the card, not only in the last line', () => {
  const idx: SimpleTrade = { side: 'SELL', entry: [26009.5, 26062.9], stop: 26083.6, targets: [25953.6, 25894.4], dec: 1, now: NOW(26267.8) };

  it('the card Shyam saw — a SELL whose stop the price has passed: the head reads DO NOTHING, the direction is a small label, no arrow', () => {
    for (const life of [{ stage: 'wait' as const }, { stage: 'started' as const }, { stage: 'no' as const, why: 'This idea is finished. The record says: stop loss.' }]) {
      const el = card({ ...idx, life }); const m = tradeModel({ ...idx, life });
      expect(m.nothing).toBe(true); expect(m.sentence).toMatch(/^Do nothing\./);
      expect(el.getAttribute('data-act')).toBe('none'); expect(el.getAttribute('data-side')).toBe('SELL');
      expect(within(el).getByTestId('stc-act').textContent).toBe('■ DO NOTHING');
      expect(within(el).getByTestId('stc-side').textContent).toBe('SELL idea');
      expect(el.querySelector('.stc-head')!.textContent).not.toMatch(/[▲▼]/);
      expect(el.querySelector('.stc-head')!.firstElementChild).toBe(within(el).getByTestId('stc-act'));       // it is the FIRST thing read
      expect(within(el).getByTestId('stc-stop').textContent).toContain('184.2 (0.70%) below the price now'); // the rows stay, unchanged
      cleanup();
    }
  });

  it('an idea that is live keeps its big BUY / SELL and has no DO NOTHING in the head', () => {
    const t: SimpleTrade = { side: 'SELL', entry: 2000, stop: 2010, targets: [1990, 1975], dec: 2, now: NOW(1996) };
    const el = card(t);
    expect(tradeModel(t).nothing).toBe(false); expect(el.getAttribute('data-act')).toBe('act');
    expect(el.querySelector('[data-testid=stc-act]')).toBeNull(); expect(within(el).getByTestId('stc-side').textContent).toBe('▼ SELL');
  });

  it('with no direction given the head still says DO NOTHING and never invents a side', () => {
    const el = card({ side: null, entry: 100, stop: 90, targets: [120], dec: 2, now: NOW(101) });
    expect(within(el).getByTestId('stc-act').textContent).toBe('■ DO NOTHING');
    expect(within(el).getByTestId('stc-side').textContent).toBe('BUY or SELL: not given');
  });

  it('the stylesheet shows the head word and fades the rows of a card that says Do nothing', () => {
    const css = readFileSync('src/styles.css', 'utf8') as string;
    expect(css).toMatch(/\.stc-act \{ background: var\(--stc-warn\)/);
    expect(css).toMatch(/\.stc\[data-act=none\] \.stc-row \{ opacity: \.6; \}/);
  });

  it('in every recorded study payload: head and last line agree on every card, and a finished newest plan has NO OPEN PLAN NOW above it', () => {
    const all = Object.keys(NO_COUNTS); let over = 0, open = 0, cards = 0;
    for (const [name, sc] of Object.entries(scenarios)) {
      const d = sc.payload; if (d.state !== 'OK') continue;
      const { container } = render(<PatternReport data={d} on={(() => true) as never} symbol={d.symbol} tf={d.tf} now={d.last_close != null ? NOW(d.last_close) : null} />);
      for (const el of Array.from(container.querySelectorAll('.stc'))) {
        cards++;
        const nothing = /^What to do: Do nothing/.test(el.querySelector('[data-testid=stc-do]')!.textContent!);
        expect(el.querySelector('[data-testid=stc-act]') != null, `${name}: head and sentence agree`).toBe(nothing);
        expect(el.getAttribute('data-act')).toBe(nothing ? 'none' : 'act');
        if (nothing) expect(el.querySelector('.stc-head')!.textContent).not.toMatch(/[▲▼]/);
      }
      for (const [pid, sid] of Object.entries(STRATEGY_OF) as [PatternId, string][]) {
        const sd = d.strategies?.[sid]; if (!sd || sd.state !== 'OK' || !sd.plans.length) continue;
        const isOver = sd.plans.every((x) => x.done); const line = container.querySelector(`[data-testid=stc-${pid}-noopen]`);
        expect(line != null, `${name} ${sid}`).toBe(isOver);
        if (isOver) {
          over++;
          expect(line!.textContent).toContain('NO OPEN PLAN NOW.'); expect(line!.textContent).toContain(`data ${d.freshness?.state ?? 'UNKNOWN'}`);
          const c = container.querySelector(`[data-testid=stc-${pid}]`)!;
          expect(line!.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_FOLLOWING, 'the line is above the card').toBeTruthy();
          expect(c.getAttribute('data-act')).toBe('none');
        } else open++;
      }
      const zz = d.zigzag?.plans ?? [];
      if (zz.length) expect(container.querySelector('[data-testid=stc-zigzag-noopen]') != null, `${name} zigzag`).toBe(zz.every((x) => x.done));
      cleanup();
    }
    expect(all.length).toBeGreaterThan(0); expect(cards).toBeGreaterThan(5); expect(over).toBeGreaterThan(0); expect(open).toBeGreaterThan(0);
  });
});
