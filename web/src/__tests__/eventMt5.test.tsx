/**
 * MT5 ACTUALS (platform mt5-calendar-v1). The feed sends no actual; the MT5 terminal's own economic calendar does, and the
 * platform hands it over as NEW keys (`mt5_actual` on a matched event, `mt5_events` for values it could not match with
 * certainty, `mt5` for the push state). The laws, each as a test:
 *  - the feed's own string always wins; MT5's figure is printed with its source label "MT5", never unmarked;
 *  - MT5's absent value is "—", never zero; the old sentence stays when there are no MT5 keys at all;
 *  - a value MT5 sent for a FUTURE event is not shown as an actual;
 *  - an unmatched MT5 value is shown only under its own MT5 event name, in its own section;
 *  - the age is printed, and a STALE / NEVER push is said once.
 */
import { cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { EventCard } from '../components/EventMarks';
import { EventsTableView } from '../components/EventsTable';
import { NOT_SENT_NOTE, figure, mt5Figure, mt5Line, mt5OwnRows, type CalEvent, type CalendarData, type Mt5Value } from '../events';

afterEach(cleanup);
const NOW = Date.UTC(2026, 11, 4, 13, 0) / 1000;
const H = 3600;
const iso = (sec: number) => new Date(sec * 1000).toISOString();
const m5 = (over: Partial<Mt5Value> = {}): Mt5Value => ({ source: 'mt5', mt5_value_id: '1', title: 'ISM Services PMI', mt5_event_name: 'ISM Services PMI', currency: 'USD', impact: 'high',
  event_time: iso(NOW - 3 * H), epoch: NOW - 3 * H, actual: '54.1', forecast: '53.0', previous: '51.9', revised_previous: null, actual_state: 'RECEIVED', unit: 'NONE', multiplier: 'NONE',
  clock_status: 'AGREE', received_at: iso(NOW - 8 * 60), age_s: 480, ...over });
const ev = (over: Partial<CalEvent>): CalEvent => ({ id: 1, title: 'ISM Services PMI', currency: 'USD', impact: 'high', event_time: '', epoch: NOW - 3 * H, minutes_to: -180,
  forecast: null, previous: null, actual: null, released: true, affected_symbols: ['GOLD'], for_symbol: true, ...over });
const cal = (events: CalEvent[], extra: Partial<CalendarData> = {}): CalendarData => ({ state: 'OK', rule: 'terminal-calendar-v1', platform_rule: 'news-calendar-v1', symbol: 'GOLD',
  read_at: '', is_fixture: false, hours_back: 168, hours_ahead: 168, events, count: events.length, calendar: { state: 'FRESH', age_min: 40, max_age_min: 720, last_post_at: null, source: 'ff' },
  calendar_fresh: true, empty_means: 'NO_EVENTS_IN_WINDOW', maybe_truncated: false, note: '', actual_coverage: 'NONE', released_count: 12, actuals_seen: 0, actual_coverage_rule: 'r', ...extra });

describe('mt5Figure', () => {
  it('prints the value with its source label and an age', () => {
    const f = mt5Figure(ev({ mt5_actual: m5() }), 'actual', NOW)!;
    expect(f.text).toBe('54.1 (MT5)'); expect(f.unknown).toBe(false); expect(f.age).toBe('8 min ago');
    expect(f.title).toContain("NOT the feed's figure"); expect(f.title).toContain('MT5'); expect(f.title).toContain('ISM Services PMI'); expect(f.title).toContain('8 min ago');
  });
  it('adds the unit and the multiplier the terminal reported', () => {
    expect(mt5Figure(ev({ mt5_actual: m5({ actual: '3.2', unit: 'PERCENT' }) }), 'actual', NOW)!.text).toBe('3.2% (MT5)');
    expect(mt5Figure(ev({ mt5_actual: m5({ actual: '150', unit: 'NONE', multiplier: 'THOUSAND' }) }), 'actual', NOW)!.text).toBe('150K (MT5)');
    expect(mt5Figure(ev({ mt5_actual: m5({ actual: '0', unit: 'PERCENT' }) }), 'actual', NOW)!.text).toBe('0% (MT5)');
  });
  it('an absent value is null here, not zero, and an empty string is absent', () => {
    expect(mt5Figure(ev({ mt5_actual: m5({ actual: null, actual_state: 'NOT_RECEIVED' }) }), 'actual', NOW)).toBeNull();
    expect(mt5Figure(ev({ mt5_actual: m5({ actual: '' }) }), 'actual', NOW)).toBeNull();
    expect(mt5Figure(ev({}), 'actual', NOW)).toBeNull();
  });
  it('a future event never shows an MT5 actual; forecast and previous may, and say a revision', () => {
    expect(mt5Figure(ev({ epoch: NOW + H, mt5_actual: m5() }), 'actual', NOW)).toBeNull();
    expect(mt5Figure(ev({ epoch: NOW + H, mt5_actual: m5() }), 'forecast', NOW)!.text).toBe('53.0 (MT5)');
    expect(mt5Figure(ev({ mt5_actual: m5({ revised_previous: '52.2' }) }), 'previous', NOW)!.title).toContain('revised to 52.2');
  });
});

describe('figure() precedence', () => {
  it("the feed's own string wins and is unmarked", () => {
    const f = figure(ev({ actual: '55', mt5_actual: m5() }), 'actual', NOW, 'SOME');
    expect(f.text).toBe('55'); expect(f.title).toBe("the feed's own string, as sent");
  });
  it('MT5 fills a missing feed value for a released event, labelled, and for forecast and previous too', () => {
    const e = ev({ mt5_actual: m5() });
    expect(figure(e, 'actual', NOW, 'NONE').text).toBe('54.1 (MT5)');
    expect(figure(e, 'forecast', NOW).text).toBe('53.0 (MT5)'); expect(figure(e, 'previous', NOW).text).toBe('51.9 (MT5)');
  });
  it('MT5 absent keeps the old dash and sentence; no MT5 keys at all change nothing', () => {
    const none = figure(ev({}), 'actual', NOW, 'NONE');
    expect(none.text).toBe('—'); expect(none.note).toBe(NOT_SENT_NOTE);
    const absent = figure(ev({ mt5_actual: m5({ actual: null, actual_state: 'NOT_RECEIVED' }) }), 'actual', NOW, 'NONE');
    expect(absent.text).toBe('—'); expect(absent.unknown).toBe(true); expect(absent.note).toContain(NOT_SENT_NOTE);
  });
  it('the official figure still shows when MT5 has none, and MT5 wins when both exist', () => {
    const off = { value: 165, unit: 'K', source: 'FRED:PAYEMS period 2026-10-01', indicator: 'NFP' };
    expect(figure(ev({ official_actual: off }), 'actual', NOW, 'NONE').text).toBe('165K (FRED)');
    expect(figure(ev({ official_actual: off, mt5_actual: m5({ actual: '160' }) }), 'actual', NOW, 'NONE').text).toBe('160 (MT5)');
  });
});

describe('the lines', () => {
  it('says nothing without MT5 keys, says NEVER / STALE once, and nothing when FRESH', () => {
    expect(mt5Line(cal([ev({})]))).toBe('');
    expect(mt5Line(cal([ev({})], { mt5: { state: 'NEVER' } as never }))).toContain('has never pushed');
    expect(mt5Line(cal([ev({})], { mt5: { state: 'STALE', last_push_age_min: 95, max_age_min: 30 } as never }))).toContain('95 min');
    expect(mt5Line(cal([ev({})], { mt5: { state: 'FRESH', last_push_age_min: 2, unverified_clock_in_last_push: 0 } as never }))).toBe('');
    expect(mt5Line(cal([ev({})], { mt5: { state: 'FRESH', last_push_age_min: 2, unverified_clock_in_last_push: 4 } as never }))).toContain('4');
  });
  it('lists unmatched MT5 values inside the table window, oldest first, never the unclocked', () => {
    const rows = mt5OwnRows(cal([], { mt5_events: [m5({ mt5_value_id: 'b', epoch: NOW - H }), m5({ mt5_value_id: 'a', epoch: NOW - 2 * H }), m5({ mt5_value_id: 'far', epoch: NOW + 30 * 24 * H })] }), NOW);
    expect(rows.map((r) => r.mt5_value_id)).toEqual(['a', 'b']);
  });
});

describe('the card and the table', () => {
  it('the card prints the MT5 actual with its label and age', () => {
    const e = ev({ mt5_actual: m5() });
    render(<EventCard mark={{ events: [e], future: false, gap: false }} cal={cal([e])} now={NOW} onSeeAll={() => {}} />);
    const a = screen.getByTestId('event-actual');
    expect(a.textContent).toContain('54.1 (MT5)'); expect(a.textContent).toContain('8 min ago'); expect(a.textContent).not.toContain('not sent');
    expect(screen.getByTestId('event-forecast').textContent).toBe('53.0 (MT5)');
  });
  it('the old sentence stays on the card when the event has no MT5 value', () => {
    const e = ev({});
    render(<EventCard mark={{ events: [e], future: false, gap: false }} cal={cal([e])} now={NOW} onSeeAll={() => {}} />);
    expect(screen.getByTestId('event-actual').textContent).toBe('— (not sent by this calendar feed)');
  });
  it('the table shows a matched value, and an unmatched one only under its own MT5 name in its own section', () => {
    const e = ev({ mt5_actual: m5() });
    const own = m5({ mt5_value_id: '7', title: 'Nonfarm Payrolls', mt5_event_name: 'Nonfarm Payrolls', actual: '150', multiplier: 'THOUSAND', epoch: NOW - H });
    render(<EventsTableView data={cal([e], { mt5: { state: 'FRESH', last_push_age_min: 1, unverified_clock_in_last_push: 0 } as never, mt5_events: [own] })} symbol="GOLD" now={NOW} />);
    const row = screen.getByTestId('events-table-row');
    expect(within(row).getByTestId('event-actual').textContent).toContain('54.1 (MT5)');
    expect(within(row).queryByText(/Nonfarm/)).toBeNull();
    const sec = screen.getByTestId('events-mt5-own');
    expect(sec.textContent).toContain('Nonfarm Payrolls'); expect(sec.textContent).toContain('150K'); expect(sec.textContent).toContain('MT5');
  });
  it('no MT5 section and no MT5 line when the platform sent no MT5 keys', () => {
    render(<EventsTableView data={cal([ev({})])} symbol="GOLD" now={NOW} />);
    expect(screen.queryByTestId('events-mt5-own')).toBeNull(); expect(screen.queryByTestId('events-mt5-line')).toBeNull();
  });
});
