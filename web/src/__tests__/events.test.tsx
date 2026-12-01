/**
 * Economic events on the chart (terminal-calendar-v1 over SignalMesh's news-calendar-v1).
 *  - an event belongs to the bar that contains its time; in a market gap it goes to the NEXT bar; after the last bar it is
 *    counted forward in whole bars; events on one bar are ONE mark with the count;
 *  - the card prints the feed's strings as sent, "—" for null with a title that says UNKNOWN / not yet released, never 0;
 *  - a calendar that is not FRESH says so and never says "no events";
 *  - an unknown currency is its code, never a guessed flag; the switch and the two filters live in the workspace.
 */
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { EventCard, EventControls } from '../components/EventMarks';
import { EventsTableView } from '../components/EventsTable';
import { FLAGS, FUTURE_NOTE, GAP_NOTE, NOT_YET_TITLE, NO_ACTUAL_TITLE, SEE_ALL, UNKNOWN_TITLE, barIndexFor, clusterMarks, emptyLine, figure, filterEvents, flagOf, flagText, fmtEventTime, freshnessLine,
  groupMarks, impactRank, impactWord, markText, toolbarState, whenText, type CalEvent, type CalendarData } from '../events';
import { DEFAULT, KEY, load } from '../workspace';

afterEach(cleanup);
const NOW = Date.UTC(2026, 11, 4, 13, 0) / 1000;      // 04 Dec '26 13:00 UTC, a Friday
const H = 3600, M15 = 900;
const ev = (over: Partial<CalEvent>): CalEvent => ({ id: 1, title: 'Michigan Consumer Sentiment Prel', currency: 'USD', impact: 'high', event_time: '', epoch: NOW + 2 * H, minutes_to: 120,
  forecast: '53', previous: '51', actual: null, released: false, affected_symbols: ['GOLD'], for_symbol: true, ...over });
const cal = (events: CalEvent[], over: Partial<CalendarData> = {}): CalendarData => ({ state: 'OK', rule: 'terminal-calendar-v1', platform_rule: 'news-calendar-v1', symbol: 'GOLD', read_at: '', is_fixture: false,
  hours_back: 168, hours_ahead: 168, events, count: events.length, calendar: { state: 'FRESH', age_min: 40, max_age_min: 720, last_post_at: '2026-12-04T12:20:00+00:00', source: 'ff' },
  calendar_fresh: true, empty_means: 'NO_EVENTS_IN_WINDOW', maybe_truncated: false, note: '', ...over });
const stale = (events: CalEvent[], state = 'STALE') => cal(events, { calendar: { state, age_min: 900, max_age_min: 720, last_post_at: null, source: 'ff' }, calendar_fresh: false, empty_means: 'UNKNOWN', note: `calendar ${state} — list may be incomplete` });
// 15m bars from 12:00 to 13:00 (the last bar opens 13:00)
const TIMES = [0, 1, 2, 3, 4].map((i) => NOW - H + i * M15);

describe('which bar an event belongs to', () => {
  it('is the bar whose period contains its time', () => {
    expect(barIndexFor(TIMES[2], TIMES, M15)).toEqual({ idx: 2, where: 'bar' });
    expect(barIndexFor(TIMES[2] + 899, TIMES, M15)).toEqual({ idx: 2, where: 'bar' });
    expect(barIndexFor(TIMES[4] + 60, TIMES, M15)).toEqual({ idx: 4, where: 'bar' });          // inside the newest (forming) bar
  });
  it('is counted forward from the last bar for a future event, in whole bars', () => {
    expect(barIndexFor(TIMES[4] + M15, TIMES, M15)).toEqual({ idx: 5, where: 'future' });
    expect(barIndexFor(NOW + 2 * H, TIMES, M15)).toEqual({ idx: 12, where: 'future' });
    expect(barIndexFor(NOW + 2 * H + 400, TIMES, M15)).toEqual({ idx: 12, where: 'future' });
  });
  it('is the NEXT bar when the market had no bar at its time (a weekend gap)', () => {
    const fri = NOW, mon = NOW + 62 * H;                 // nothing between Friday 13:00 and Monday 03:00
    const t = [fri - M15, fri, mon, mon + M15];
    expect(barIndexFor(fri + 30 * H, t, M15)).toEqual({ idx: 2, where: 'gap' });
    expect(barIndexFor(fri + 100, t, M15)).toEqual({ idx: 1, where: 'bar' });
    expect(barIndexFor(mon, t, M15)).toEqual({ idx: 2, where: 'bar' });
  });
  it('is not drawn when it is older than the loaded bars, or when there are no bars', () => {
    expect(barIndexFor(TIMES[0] - 1, TIMES, M15)?.where).toBe('before');
    expect(barIndexFor(NOW, [], M15)).toBeNull();
    expect(groupMarks([ev({ epoch: TIMES[0] - H })], TIMES, M15)).toEqual([]);
  });
});

describe('events become marks', () => {
  const a = ev({ id: 1, epoch: NOW + 2 * H }), b = ev({ id: 2, title: 'Michigan Inflation Expectations Prel', impact: 'medium', forecast: null, previous: '4.5%', epoch: NOW + 2 * H });
  const c = ev({ id: 3, title: 'ISM Services PMI', epoch: NOW - 30 * 60, actual: '53.0', released: true }), d = ev({ id: 4, title: 'Ivey PMI', currency: 'CAD', impact: 'low', epoch: NOW + 5 * H, for_symbol: false });
  const x = ev({ id: 5, title: 'Banxico Rate Statement', currency: 'MXN', epoch: NOW + 9 * H, for_symbol: false });
  it('one mark a bar: a single event shows its flag, several show the count and take the strongest impact', () => {
    const marks = groupMarks([d, b, a, c, x], TIMES, M15);
    expect(marks.map((m) => [m.idx, m.events.map((e) => e.id), m.rank, m.future])).toEqual([[2, [3], 3, false], [12, [1, 2], 3, true], [24, [4], 1, true], [40, [5], 3, true]]);
    expect(marks.map(markText)).toEqual(['🇺🇸', '2', '🇨🇦', 'MXN']);
  });
  it('marks closer than the minimum distance on screen merge into one with all their events', () => {
    const placed = groupMarks([a, b, c, d], TIMES, M15).map((m) => ({ ...m, x: ({ 2: 6, 12: 36, 24: 50 } as Record<number, number>)[m.idx] }));   // zoomed far out: the last two are 14 px apart
    const merged = clusterMarks(placed, 22);
    expect(merged.map((m) => [m.events.map((e) => e.id), m.x, m.future])).toEqual([[[3], 6, false], [[1, 2, 4], 36, true]]);
    expect(merged[1].key).toBe('1-2-4');
    expect(markText(merged[1])).toBe('3');
    expect(clusterMarks(placed.map((m) => ({ ...m, x: m.idx * 12 })), 22)).toHaveLength(3);          // 12 px a bar: nothing merges
  });
  it('a merged past + future mark is not called a future mark', () => {
    const m = clusterMarks(groupMarks([c, ev({ id: 9, epoch: TIMES[4] + M15 })], TIMES, M15).map((k) => ({ ...k, x: k.idx })), 22);
    expect(m).toHaveLength(1); expect(m[0].future).toBe(false);
  });
  it('the filters: high only, and this symbol only (SignalMesh\'s affected_symbols)', () => {
    const all = [a, b, c, d, x];
    expect(filterEvents(all, { impact: 'all', scope: 'all' })).toHaveLength(5);
    expect(filterEvents(all, { impact: 'high', scope: 'all' }).map((e) => e.id)).toEqual([1, 3, 5]);
    expect(filterEvents(all, { impact: 'all', scope: 'symbol' }).map((e) => e.id)).toEqual([1, 2, 3]);
    expect(filterEvents([ev({ for_symbol: null })], { impact: 'all', scope: 'symbol' })).toEqual([]);   // unknown is not "for this symbol"
  });
});

describe('currency → flag', () => {
  it('maps the nine major currencies and nothing else', () => {
    expect(Object.keys(FLAGS).sort()).toEqual(['AUD', 'CAD', 'CHF', 'CNY', 'EUR', 'GBP', 'JPY', 'NZD', 'USD']);
    expect(flagText('usd')).toBe('🇺🇸'); expect(flagText('EUR')).toBe('🇪🇺'); expect(flagText('JPY')).toBe('🇯🇵');
  });
  it('prints an unknown currency as its code, never a guessed flag', () => {
    expect(flagOf('MXN')).toEqual({ flag: null, code: 'MXN' }); expect(flagText('SEK')).toBe('SEK'); expect(flagText('All')).toBe('ALL'); expect(flagText(null)).toBe('?');
  });
  it('impact is the platform\'s own three words; anything else is shown as sent', () => {
    expect([impactRank('high'), impactRank('Medium'), impactRank('low'), impactRank('holiday'), impactRank(null)]).toEqual([3, 2, 1, 0, 0]);
    expect(impactWord('high')).toBe('high impact'); expect(impactWord('holiday')).toBe('impact "holiday"'); expect(impactWord('')).toBe('impact not stated');
  });
});

describe('the card\'s words', () => {
  it('prints the time in UTC, labelled, in TradingView\'s order', () => {
    expect(fmtEventTime(Date.UTC(2026, 11, 4, 15, 0) / 1000)).toBe("04 Dec '26 · 15:00 UTC");
    expect(fmtEventTime(Date.UTC(2027, 0, 9, 3, 5) / 1000)).toBe("09 Jan '27 · 03:05 UTC");
  });
  it('says "in N" before the time and "released N ago" after it', () => {
    expect(whenText(NOW + 2 * H, NOW)).toBe('in 2 h'); expect(whenText(NOW + 25 * 60, NOW)).toBe('in 25 min'); expect(whenText(NOW + 72 * H, NOW)).toBe('in 3 d');
    expect(whenText(NOW - 3 * H, NOW)).toBe('released 3 h ago'); expect(whenText(NOW - 10 * 60, NOW)).toBe('released 10 min ago'); expect(whenText(NOW + 20, NOW)).toBe('now');
  });
  it('a figure is the feed\'s string exactly; null is a dash that says what it means — never 0', () => {
    const e = ev({ forecast: '0.30%', previous: '-0.4%', actual: null });
    expect(figure(e, 'forecast', NOW).text).toBe('0.30%'); expect(figure(e, 'previous', NOW).text).toBe('-0.4%');
    expect(figure(e, 'actual', NOW)).toEqual({ text: '—', title: NOT_YET_TITLE, unknown: true });
    expect(figure(ev({ epoch: NOW - H, actual: null }), 'actual', NOW)).toEqual({ text: '—', title: NO_ACTUAL_TITLE, unknown: true });
    expect(figure(ev({ forecast: null }), 'forecast', NOW)).toEqual({ text: '—', title: UNKNOWN_TITLE, unknown: true });
    expect(figure(ev({ epoch: NOW - H, actual: '0' }), 'actual', NOW).text).toBe('0');           // a real zero from the feed stays a zero
  });

  const open = (events: CalEvent[], c: CalendarData, flags: { future?: boolean; gap?: boolean } = {}) => {
    const seeAll = vi.fn();
    render(<EventCard mark={{ events, future: !!flags.future, gap: !!flags.gap }} cal={c} now={NOW} onSeeAll={seeAll} />);
    return { seeAll, card: screen.getByTestId('event-card') };
  };
  it('a future event: time, flag, title, impact, Actual — (not yet released), Forecast, Prior, and the footer', () => {
    const e = ev({ epoch: Date.UTC(2026, 11, 4, 15, 0) / 1000 });
    const { card, seeAll } = open([e], cal([e]), { future: true });
    expect(card.textContent).toContain("Economic events · 04 Dec '26 · 15:00 UTC");
    expect(card.textContent).toContain('🇺🇸 Michigan Consumer Sentiment Prel');
    expect(card.textContent).toContain('high impact · in 2 h');
    expect(screen.getByTestId('event-actual').textContent).toBe('—'); expect(screen.getByTestId('event-actual').title).toBe(NOT_YET_TITLE);
    expect(screen.getByTestId('event-forecast').textContent).toBe('53'); expect(screen.getByTestId('event-previous').textContent).toBe('51');
    expect(screen.getByTestId('event-impact').dataset.rank).toBe('3');
    expect(card.textContent).toContain(FUTURE_NOTE); expect(card.textContent).not.toContain(GAP_NOTE);
    expect(screen.queryByTestId('event-stale')).toBeNull();
    fireEvent.click(screen.getByText(SEE_ALL)); expect(seeAll).toHaveBeenCalledTimes(1);
  });
  it('a released event: its actual as sent and "released … ago"', () => {
    const e = ev({ epoch: NOW - 3 * H, actual: '53.0', released: true });
    const { card } = open([e], cal([e]));
    expect(screen.getByTestId('event-actual').textContent).toBe('53.0'); expect(screen.getByTestId('event-when').textContent).toBe('released 3 h ago');
    expect(card.textContent).not.toContain(FUTURE_NOTE);
  });
  it('null figures are dashes titled UNKNOWN; a passed event with no actual is UNKNOWN, not "not yet"', () => {
    const e = ev({ epoch: NOW - H, forecast: null, previous: null, actual: null, released: true });
    open([e], cal([e]));
    expect(screen.getByTestId('event-forecast').title).toBe(UNKNOWN_TITLE); expect(screen.getByTestId('event-previous').title).toBe(UNKNOWN_TITLE);
    expect(screen.getByTestId('event-actual').title).toBe(NO_ACTUAL_TITLE);
    expect(screen.getByTestId('event-card').textContent).not.toMatch(/\b0\b(?! min)/);
  });
  it('several events at one mark are all listed; with different times each carries its own', () => {
    const a = ev({ id: 1 }), b = ev({ id: 2, title: 'Michigan Inflation Expectations Prel', impact: 'medium', forecast: null, previous: '4.5%' });
    const first = open([a, b], cal([a, b]));
    expect(screen.getAllByTestId('event-row')).toHaveLength(2);
    expect(first.card.textContent).toContain('Michigan Inflation Expectations Prel'); expect(first.card.textContent).toContain('medium impact');
    expect(screen.getAllByTestId('event-impact').map((x) => x.dataset.rank)).toEqual(['3', '2']);
    expect((first.card.textContent!.match(/UTC/g) ?? []).length).toBe(1);          // one shared time, in the header
    cleanup();
    const c = ev({ id: 3, title: 'Ivey PMI', currency: 'CAD', impact: 'low', epoch: NOW + 5 * H, for_symbol: false });
    const second = open([a, c], cal([a, c]));
    expect(second.card.textContent).toContain('2 events at this mark');
    expect(second.card.textContent).toContain("04 Dec '26 · 15:00 UTC"); expect(second.card.textContent).toContain("04 Dec '26 · 18:00 UTC");
  });
  it('a calendar that is not FRESH says so on the card and never says "no events"', () => {
    for (const st of ['STALE', 'EMPTY', 'UNKNOWN']) {
      const e = ev({}); open([e], stale([e], st));
      expect(screen.getByTestId('event-stale').textContent).toBe(`calendar ${st} — list may be incomplete`);
      expect(screen.getByTestId('event-card').textContent).not.toMatch(/no events/i);
      cleanup();
    }
  });
  it('an unknown currency is printed as its code; a gap mark says the time above is the real one', () => {
    const e = ev({ currency: 'MXN', title: 'Banxico Rate Statement' });
    const { card } = open([e], cal([e]), { gap: true });
    expect(card.querySelector('.ev-code')!.textContent).toBe('MXN'); expect(card.querySelector('.ev-flag')).toBeNull();
    expect(card.textContent).toContain(GAP_NOTE);
  });
});

describe('what is said when nothing is listed', () => {
  it('"no events" only for a FRESH calendar', () => {
    expect(emptyLine(cal([]), 0, 0, 'in view')).toBe('no events in view');
    expect(emptyLine(cal([ev({})]), 0, 1, 'in view')).toBe('no events match the filters in view');
    expect(emptyLine(cal([ev({})]), 1, 1, 'in view')).toBe('');
    for (const st of ['STALE', 'EMPTY', 'UNKNOWN']) {
      expect(emptyLine(stale([], st), 0, 0, 'in view')).toBe(`calendar ${st} — events UNKNOWN (an empty list is not "none")`);
      expect(emptyLine(stale([], st), 0, 0, 'in view')).not.toMatch(/no events/i);
      expect(freshnessLine(stale([ev({})], st))).toBe(`calendar ${st} — list may be incomplete`);
    }
    expect(freshnessLine(cal([]))).toBe('');
  });
  it('a platform without the route, and a failed read, are named as such', () => {
    const nb = cal([], { state: 'NOT_BUILT', calendar_fresh: false, note: 'this SignalMesh build has no calendar route — GET /api/v1/news/calendar arrived in platform 5.236' });
    expect(emptyLine(nb, 0, 0, '')).toBe('this SignalMesh build has no calendar route');
    expect(toolbarState(nb, 0, 0)).toMatchObject({ text: 'no calendar route', tone: 'muted' });
    const nr = cal([], { state: 'NOT_READ', calendar_fresh: false, note: 'NOT READ — the economic calendar could not be read from SignalMesh: down' });
    expect(emptyLine(nr, 0, 0, '')).toContain('NOT READ'); expect(toolbarState(nr, 0, 0)).toMatchObject({ text: 'calendar NOT READ', tone: 'bad' });
    expect(toolbarState(stale([]), 0, 0)).toMatchObject({ text: 'calendar STALE', tone: 'warn' });
    expect(toolbarState(cal([ev({})]), 1, 1)).toBeNull();
    expect(toolbarState(cal([ev({})], { maybe_truncated: true }), 1, 1)?.text).toBe('list may be cut');
  });
});

describe('the News & Events table', () => {
  it('lists the last 24 h and the next 7 days with the feed\'s strings and "for this symbol"', () => {
    const rows = [ev({ id: 1, epoch: NOW - 30 * H, title: 'too old' }), ev({ id: 2, epoch: NOW - 3 * H, title: 'ISM Services PMI', actual: '53.0' }), ev({ id: 3 }),
      ev({ id: 4, epoch: NOW + 5 * H, title: 'Banxico Rate Statement', currency: 'MXN', forecast: null, for_symbol: false }), ev({ id: 5, epoch: NOW + 8 * 24 * H, title: 'too far' })];
    render(<EventsTableView data={cal(rows)} symbol="GOLD" now={NOW} />);
    const tr = screen.getAllByTestId('events-table-row');
    expect(tr.map((r) => within(r).getAllByRole('cell')[3].textContent)).toEqual(['ISM Services PMI', 'Michigan Consumer Sentiment Prel', 'Banxico Rate Statement']);
    expect(within(tr[0]).getAllByRole('cell').map((c) => c.textContent!.trim())).toEqual(["04 Dec '26 · 10:00 UTC", 'released 3 h ago', '🇺🇸 USD', 'ISM Services PMI', 'high', '53.0', '53', '51', 'yes']);
    expect(within(tr[2]).getAllByRole('cell').map((c) => c.textContent!.trim()).slice(2)).toEqual(['MXN MXN', 'Banxico Rate Statement', 'high', '—', '—', '51', 'no']);
    expect(screen.getByTestId('events-freshness').textContent).toContain('FRESH'); expect(screen.getByTestId('events-freshness').textContent).toContain('times UTC');
    expect(screen.queryByTestId('events-empty')).toBeNull();
  });
  it('an empty FRESH calendar says no events; a STALE one says UNKNOWN; an older platform says it has no route', () => {
    render(<EventsTableView data={cal([])} symbol="GOLD" now={NOW} />);
    expect(screen.getByTestId('events-empty').textContent).toBe('no events in the last 24 h or the next 7 days'); cleanup();
    render(<EventsTableView data={stale([])} symbol="GOLD" now={NOW} />);
    expect(screen.getByTestId('events-empty').textContent).toBe('calendar STALE — events UNKNOWN (an empty list is not "none")');
    expect(screen.getByTestId('events-table').textContent).not.toMatch(/no events/i);
    expect(screen.getByTestId('events-freshness').textContent).toContain('calendar STALE — list may be incomplete'); cleanup();
    render(<EventsTableView data={cal([], { state: 'NOT_BUILT', calendar_fresh: false })} symbol="GOLD" now={NOW} />);
    expect(screen.getByTestId('events-empty').textContent).toBe('this SignalMesh build has no calendar route');
  });
});

describe('the switch and the filters', () => {
  beforeEach(() => localStorage.clear());
  it('events are ON by default with all impacts and all currencies, and are remembered in the workspace', () => {
    expect(DEFAULT.chart).toMatchObject({ events: true, eventsImpact: 'all', eventsScope: 'all' });
    localStorage.setItem(KEY, JSON.stringify({ ...DEFAULT, chart: { ladder: false } }));                       // a workspace saved before the switch existed
    expect(load().chart).toMatchObject({ ladder: false, events: true, eventsImpact: 'all', eventsScope: 'all' });
    localStorage.setItem(KEY, JSON.stringify({ ...DEFAULT, chart: { ...DEFAULT.chart, events: false, eventsImpact: 'high', eventsScope: 'symbol' } }));
    expect(load().chart).toMatchObject({ events: false, eventsImpact: 'high', eventsScope: 'symbol' });
    localStorage.setItem(KEY, JSON.stringify({ ...DEFAULT, chart: { ...DEFAULT.chart, eventsImpact: 'everything', eventsScope: 7 } }));
    expect(load().chart).toMatchObject({ eventsImpact: 'all', eventsScope: 'all' });
  });
  it('the toolbar: a checkbox, two selects that write the workspace, and the calendar\'s state when it is not FRESH', () => {
    const onOpts = vi.fn(); const e = ev({});
    const { rerender } = render(<EventControls opts={DEFAULT.chart} onOpts={onOpts} cal={cal([e])} error="" symbol="GOLD" />);
    expect((screen.getByTestId('events-toggle') as HTMLInputElement).checked).toBe(true);
    expect(screen.queryByTestId('events-state')).toBeNull();
    expect(Array.from(screen.getByTestId('events-impact').querySelectorAll('option')).map((o) => o.textContent)).toEqual(['all impacts', 'high only']);
    expect(Array.from(screen.getByTestId('events-scope').querySelectorAll('option')).map((o) => o.textContent)).toEqual(['all currencies', 'GOLD only']);
    fireEvent.change(screen.getByTestId('events-impact'), { target: { value: 'high' } }); expect(onOpts).toHaveBeenLastCalledWith({ eventsImpact: 'high' });
    fireEvent.change(screen.getByTestId('events-scope'), { target: { value: 'symbol' } }); expect(onOpts).toHaveBeenLastCalledWith({ eventsScope: 'symbol' });
    fireEvent.click(screen.getByTestId('events-toggle')); expect(onOpts).toHaveBeenLastCalledWith({ events: false });
    rerender(<EventControls opts={DEFAULT.chart} onOpts={onOpts} cal={stale([])} error="" symbol="GOLD" />);
    expect(screen.getByTestId('events-state').textContent).toBe('calendar STALE'); expect(screen.getByTestId('events-state').title).not.toMatch(/no events/i);
    rerender(<EventControls opts={{ ...DEFAULT.chart, events: false }} onOpts={onOpts} cal={null} error="" symbol="GOLD" />);
    expect(screen.queryByTestId('events-impact')).toBeNull(); expect(screen.queryByTestId('events-state')).toBeNull();
  });
});
