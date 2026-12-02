/**
 * "Actual —" on a released event: is it "not sent yet for THIS event" or "this calendar feed never sends actuals"?
 * The adapter COUNTS it from the answer (actual_coverage: SOME / NONE / UNKNOWN); the screen says it and guesses nothing.
 *   NONE    — the card's released Actual reads "— (not sent by this calendar feed)", the table says it once above the rows;
 *   SOME    — a released event without an actual keeps the wording it had;
 *   UNKNOWN — too few released events to say (or an adapter that does not send the field): the wording it had.
 * A future event reads "not yet released" in every state. No value is ever filled in.
 */
import { cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { EventCard } from '../components/EventMarks';
import { EventsTableView } from '../components/EventsTable';
import { NOT_SENT_NOTE, NOT_SENT_TEXT, NOT_SENT_TITLE, NOT_YET_TITLE, NO_ACTUAL_TITLE, actualCoverageLine, figure, type ActualCoverage, type CalEvent, type CalendarData } from '../events';

afterEach(cleanup);
const NOW = Date.UTC(2026, 11, 4, 13, 0) / 1000;
const H = 3600;
const ev = (over: Partial<CalEvent>): CalEvent => ({ id: 1, title: 'ISM Services PMI', currency: 'USD', impact: 'high', event_time: '', epoch: NOW - 3 * H, minutes_to: -180,
  forecast: '53', previous: '51', actual: null, released: true, affected_symbols: ['GOLD'], for_symbol: true, ...over });
const cal = (events: CalEvent[], coverage: ActualCoverage | undefined, released = 0, seen = 0): CalendarData => ({ state: 'OK', rule: 'terminal-calendar-v1', platform_rule: 'news-calendar-v1', symbol: 'GOLD',
  read_at: '', is_fixture: false, hours_back: 168, hours_ahead: 168, events, count: events.length, calendar: { state: 'FRESH', age_min: 40, max_age_min: 720, last_post_at: null, source: 'ff' },
  calendar_fresh: true, empty_means: 'NO_EVENTS_IN_WINDOW', maybe_truncated: false, note: '',
  ...(coverage ? { actual_coverage: coverage, released_count: released, actuals_seen: seen, actual_coverage_rule: 'counted, never assumed' } : {}) });
const past = ev({}); const future = ev({ id: 2, epoch: NOW + 2 * H, released: false, title: 'Michigan Consumer Sentiment Prel' });
const card = (c: CalendarData, e: CalEvent) => { render(<EventCard mark={{ events: [e], future: false, gap: false }} cal={c} now={NOW} onSeeAll={() => {}} />); return screen.getByTestId('event-actual'); };

describe('the words', () => {
  it('only NONE changes a released event\'s dash; a future event and a real value are untouched in every state', () => {
    expect(figure(past, 'actual', NOW, 'NONE')).toEqual({ text: '—', title: NOT_SENT_TITLE, unknown: true, note: NOT_SENT_NOTE });
    for (const c of ['SOME', 'UNKNOWN', undefined] as const) expect(figure(past, 'actual', NOW, c)).toEqual({ text: '—', title: NO_ACTUAL_TITLE, unknown: true });
    for (const c of ['SOME', 'NONE', 'UNKNOWN', undefined] as const) {
      expect(figure(future, 'actual', NOW, c)).toEqual({ text: '—', title: NOT_YET_TITLE, unknown: true });
      expect(figure(ev({ actual: '0' }), 'actual', NOW, c).text).toBe('0');
      expect(figure(ev({ forecast: null }), 'forecast', NOW, c).note).toBeUndefined();
    }
    expect(NOT_SENT_TEXT).toBe('— (not sent by this calendar feed)');
  });
  it('the table line is said only for NONE, with the adapter\'s own count', () => {
    expect(actualCoverageLine(cal([past], 'NONE', 23, 0))).toBe('This calendar feed has sent no actual value for any of the 23 released events in view — Actual is UNKNOWN here, not zero.');
    expect(actualCoverageLine(cal([past], 'SOME', 23, 4))).toBe(''); expect(actualCoverageLine(cal([past], 'UNKNOWN', 3, 0))).toBe('');
    expect(actualCoverageLine(cal([past], undefined))).toBe(''); expect(actualCoverageLine(null)).toBe('');
    expect(actualCoverageLine({ ...cal([past], 'NONE', 9, 0), state: 'NOT_READ' })).toBe('');
  });
});

describe('the card', () => {
  it('NONE: a released event\'s Actual reads "— (not sent by this calendar feed)"', () => {
    const a = card(cal([past], 'NONE', 12, 0), past);
    expect(a.textContent).toBe('— (not sent by this calendar feed)'); expect(a.title).toBe(NOT_SENT_TITLE); expect(a.title).toContain('Not zero');
    expect(screen.getByTestId('event-forecast').textContent).toBe('53'); expect(screen.getByTestId('event-previous').textContent).toBe('51');
  });
  it('SOME: a released event without an actual keeps the wording it had', () => {
    const a = card(cal([past], 'SOME', 12, 7), past);
    expect(a.textContent).toBe('—'); expect(a.title).toBe(NO_ACTUAL_TITLE);
  });
  it('UNKNOWN (too few released events) and an adapter that does not send the field: the wording it had, nothing claimed about the feed', () => {
    let a = card(cal([past], 'UNKNOWN', 2, 0), past);
    expect(a.textContent).toBe('—'); expect(a.title).toBe(NO_ACTUAL_TITLE); cleanup();
    a = card(cal([past], undefined), past);
    expect(a.textContent).toBe('—'); expect(a.title).toBe(NO_ACTUAL_TITLE);
  });
  it('a future event reads "not yet released" in every state, and an actual the feed did send is printed as sent', () => {
    for (const c of ['SOME', 'NONE', 'UNKNOWN'] as const) {
      const a = card(cal([future], c, 12, 0), future);
      expect(a.textContent).toBe('—'); expect(a.title).toBe(NOT_YET_TITLE); cleanup();
    }
    const a = card(cal([past], 'SOME', 12, 7), ev({ actual: '53.0' }));
    expect(a.textContent).toBe('53.0');
  });
});

describe('the News & Events table', () => {
  const rows = [past, ev({ id: 3, epoch: NOW - 5 * H, title: 'ADP Employment Change' }), future];
  const actualCells = () => screen.getAllByTestId('events-table-row').map((r) => within(r).getByTestId('event-actual'));
  it('NONE: one line above the rows with the count; a released row\'s dash carries the same meaning in its title', () => {
    render(<EventsTableView data={cal(rows, 'NONE', 23, 0)} symbol="GOLD" now={NOW} />);
    const line = screen.getByTestId('events-no-actuals');
    expect(line.textContent).toBe('This calendar feed has sent no actual value for any of the 23 released events in view — Actual is UNKNOWN here, not zero.');
    expect(line.title).toContain('23 released events, 0 with an actual'); expect(line.title).toContain('last 168 h');
    expect(actualCells().map((c) => [c.textContent, c.title])).toEqual([['—', NOT_SENT_TITLE], ['—', NOT_SENT_TITLE], ['—', NOT_YET_TITLE]]);
  });
  it('SOME and UNKNOWN: no such line, and the cells read as before', () => {
    for (const [c, n, seen] of [['SOME', 23, 4], ['UNKNOWN', 2, 0]] as const) {
      render(<EventsTableView data={cal(rows, c, n, seen)} symbol="GOLD" now={NOW} />);
      expect(screen.queryByTestId('events-no-actuals')).toBeNull();
      expect(actualCells().map((x) => [x.textContent, x.title])).toEqual([['—', NO_ACTUAL_TITLE], ['—', NO_ACTUAL_TITLE], ['—', NOT_YET_TITLE]]);
      expect(screen.getByTestId('events-table').textContent).not.toContain('not sent by this calendar feed'); cleanup();
    }
    render(<EventsTableView data={cal(rows, undefined)} symbol="GOLD" now={NOW} />);
    expect(screen.queryByTestId('events-no-actuals')).toBeNull();
  });
});
