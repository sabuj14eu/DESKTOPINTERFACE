// ECONOMIC EVENTS ON THE CHART — the pure part: which bar an event belongs to, how events become marks, and every word the
// card prints. Display only. The rows are SignalMesh's own (news-calendar-v1, handed over by /api/terminal/calendar):
// forecast / previous / actual are the feed's strings, never parsed; null is UNKNOWN, never zero; a calendar that is not
// FRESH never reads as "no events". Nothing here says anything about market direction and nothing here gates anything.

export interface CalEvent {
  id: number | string; title: string; currency: string; impact: string; event_time: string; epoch: number; minutes_to?: number | null;
  forecast: string | null; previous: string | null; actual: string | null; released?: boolean; affected_symbols: string[]; for_symbol: boolean | null;
  // platform 5.244, optional: SignalMesh's macro engine's reading of the OFFICIAL series for this exact release (US indicators it tracks only).
  // Beside the feed's `actual`, never in place of it. Absent = the engine has none for this row.
  official_actual?: { value: number; unit?: string; source?: string; period?: string | null; indicator?: string } | null;
  // platform mt5-calendar-v1, optional, NEW key: MT5's own calendar values for this event, matched by the platform only when it was
  // certain (currency + time + name). Beside the feed's strings, never in place of them. Absent = no certain MT5 match.
  mt5_actual?: Mt5Value | null;
}
/** One MT5 calendar value as the platform hands it over. Every figure is a string as MT5 reported it; null = MT5 had none
 *  (not released / not received) — never zero. `unit` / `multiplier` are MT5's own enum names (PERCENT, THOUSAND, NONE, ...). */
export interface Mt5Value {
  source: 'mt5'; mt5_value_id: string; title: string; mt5_event_name: string; currency: string; impact: string; importance?: string;
  event_time: string; epoch: number; actual: string | null; forecast: string | null; previous: string | null; revised_previous: string | null;
  actual_state?: 'RECEIVED' | 'NOT_RECEIVED'; unit?: string; multiplier?: string; clock_status?: string; received_at: string; age_s?: number;
}
export interface Mt5Block { state: 'NEVER' | 'FRESH' | 'STALE' | 'UNKNOWN'; last_push_at?: string | null; last_push_age_min?: number | null; max_age_min?: number;
  values_in_window?: number; matched?: number; unmatched?: number; unverified_clock_in_last_push?: number; fault?: string }
export interface CalendarData {
  state: 'OK' | 'NOT_BUILT' | 'NOT_READ'; rule: string; platform_rule?: string | null; symbol: string | null; read_at: string; is_fixture: boolean;
  as_of?: string | null; from?: string | null; to?: string | null; hours_back: number; hours_ahead: number; events: CalEvent[]; count: number;
  calendar: { state: string; age_min: number | null; max_age_min: number | null; last_post_at: string | null; source: string | null };
  calendar_fresh: boolean; empty_means: 'NO_EVENTS_IN_WINDOW' | 'UNKNOWN'; maybe_truncated: boolean; note: string; platform_note?: string | null;
  // counted by the adapter from this answer (routes.actual_coverage): how many RELEASED events carry an actual at all.
  // SOME = at least one · NONE = five or more released and not one actual · UNKNOWN = too few released events to say (or an older adapter)
  actuals_seen?: number; released_count?: number; actual_coverage?: ActualCoverage; actual_coverage_rule?: string;
  // platform mt5-calendar-v1 (NEW keys, passed on by the adapter; null / [] from an older platform): the push state and the MT5 values
  // the platform could not tie to a feed event with certainty — shown only under their own MT5 name.
  mt5?: Mt5Block | null; mt5_events?: Mt5Value[];
}
export type ActualCoverage = 'SOME' | 'NONE' | 'UNKNOWN';
export type ImpactFilter = 'all' | 'high';
export type ScopeFilter = 'all' | 'symbol';
export interface EventFilters { impact: ImpactFilter; scope: ScopeFilter }

// ── currency → flag. The platform sends a CURRENCY, not a country; these nine are the issuers of the major currencies
// (EUR is the euro area's flag). Any other code is printed as the code: a flag is never guessed.
export const FLAGS: Record<string, string> = { USD: '🇺🇸', EUR: '🇪🇺', GBP: '🇬🇧', JPY: '🇯🇵', CHF: '🇨🇭', CAD: '🇨🇦', AUD: '🇦🇺', NZD: '🇳🇿', CNY: '🇨🇳' };
export const flagOf = (currency: string | null | undefined): { flag: string | null; code: string } => {
  const code = String(currency ?? '').trim().toUpperCase();
  return { flag: FLAGS[code] ?? null, code: code || '?' };
};
/** What a mark or a row prints for a currency: the flag for a major currency, otherwise the code itself. */
export const flagText = (currency: string | null | undefined) => { const f = flagOf(currency); return f.flag ?? f.code; };

// ── impact: the platform's own three words. Anything else is shown as sent, with no bar filled.
export const impactRank = (impact: string | null | undefined) => ({ high: 3, medium: 2, low: 1 } as Record<string, number>)[String(impact ?? '').toLowerCase()] ?? 0;
export const impactClass = (rank: number) => (rank === 3 ? 'high' : rank === 2 ? 'medium' : rank === 1 ? 'low' : 'unstated');
export const impactWord = (impact: string | null | undefined) => { const w = String(impact ?? '').trim(); return impactRank(w) ? `${w.toLowerCase()} impact` : w ? `impact "${w}"` : 'impact not stated'; };
export const IMPACT_TITLE = "SignalMesh's own impact word for this event (low / medium / high) — bars filled: 1 / 2 / 3. Not a forecast of direction or of size.";

export function filterEvents(events: CalEvent[], f: EventFilters): CalEvent[] {
  return events.filter((e) => (f.impact === 'all' || impactRank(e.impact) === 3) && (f.scope === 'all' || e.for_symbol === true));
}

// ── which bar. `times` are the bar OPEN times drawn on the chart (UTC seconds, ascending), `step` the timeframe in seconds.
export type Where = 'bar' | 'gap' | 'future' | 'before';
/** The bar an event's time belongs to:
 *   bar    — the bar whose period contains it;
 *   gap    — no bar contains it (weekend, session break): the NEXT bar, and the card still prints the real time;
 *   future — after the last bar's period: counted forward in whole bars from the last bar, as the forecast studies and the
 *            pattern primitive do. That assumes bars continue without a break, so a mark beyond a weekend sits further
 *            right than where its bar will finally be drawn;
 *   before — older than the first loaded bar: not drawn. */
export function barIndexFor(t: number, times: number[], step: number): { idx: number; where: Where } | null {
  const n = times.length; if (!n || !(step > 0) || !Number.isFinite(t)) return null;
  if (t < times[0]) return { idx: -1, where: 'before' };
  const last = times[n - 1];
  if (t >= last + step) return { idx: n - 1 + Math.floor((t - last) / step), where: 'future' };
  let lo = 0, hi = n - 1;                      // the last bar that opened at or before t
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (times[m] <= t) lo = m; else hi = m - 1; }
  return t < times[lo] + step ? { idx: lo, where: 'bar' } : { idx: lo + 1, where: 'gap' };
}

export interface EventMark { idx: number; events: CalEvent[]; rank: number; future: boolean; gap: boolean }
const byTime = (a: CalEvent, b: CalEvent) => a.epoch - b.epoch || impactRank(b.impact) - impactRank(a.impact) || String(a.title).localeCompare(String(b.title));

/** One mark a bar: every event whose time falls in that bar (or is placed on it from a gap). Ascending by bar. */
export function groupMarks(events: CalEvent[], times: number[], step: number): EventMark[] {
  const by = new Map<number, EventMark>();
  for (const e of events) {
    const at = barIndexFor(e.epoch, times, step); if (!at || at.where === 'before') continue;
    const m = by.get(at.idx) ?? { idx: at.idx, events: [], rank: 0, future: at.where === 'future', gap: false };
    m.events.push(e); m.rank = Math.max(m.rank, impactRank(e.impact)); m.gap = m.gap || at.where === 'gap';
    by.set(at.idx, m);
  }
  return Array.from(by.values()).map((m) => ({ ...m, events: [...m.events].sort(byTime) })).sort((a, b) => a.idx - b.idx);
}

export interface PlacedMark extends EventMark { x: number; key: string }
/** Marks closer together than `minPx` on screen become ONE mark carrying all their events (a zoomed-out chart). The merged
 *  mark sits at its first event's bar; the card lists every event with its own time. */
export function clusterMarks(marks: (EventMark & { x: number })[], minPx: number): PlacedMark[] {
  const out: PlacedMark[] = [];
  for (const m of [...marks].sort((a, b) => a.x - b.x)) {
    const prev = out[out.length - 1];
    if (prev && m.x - prev.x < minPx) {
      prev.events = [...prev.events, ...m.events].sort(byTime); prev.rank = Math.max(prev.rank, m.rank);
      prev.future = prev.future && m.future; prev.gap = prev.gap || m.gap;
    } else out.push({ ...m, events: [...m.events], key: '' });
  }
  return out.map((m) => ({ ...m, key: m.events.map((e) => e.id).join('-') }));
}
/** What is written inside a mark: one event → its flag (or its currency code); several → how many. */
export const markText = (m: { events: CalEvent[] }) => (m.events.length === 1 ? flagText(m.events[0].currency) : String(m.events.length));

// ── the card's words
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const p2 = (n: number) => String(n).padStart(2, '0');
/** "04 Dec '26 · 15:00 UTC" — UTC like every other time in the terminal, and labelled. */
export function fmtEventTime(epoch: number): string {
  const d = new Date(epoch * 1000); if (Number.isNaN(d.getTime())) return 'time UNKNOWN';
  return `${p2(d.getUTCDate())} ${MONTHS[d.getUTCMonth()]} '${p2(d.getUTCFullYear() % 100)} · ${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())} UTC`;
}
const span = (sec: number) => { const m = Math.round(sec / 60); return m < 60 ? `${m} min` : m < 48 * 60 ? `${Math.round(m / 60)} h` : `${Math.round(m / 1440)} d`; };
/** "in 2 h" before the event's time, "released 3 h ago" after it — by this screen's clock against the event's own time. */
export function whenText(epoch: number, nowSec: number): string {
  const d = epoch - nowSec;
  if (Math.abs(d) < 60) return 'now';
  return d > 0 ? `in ${span(d)}` : `released ${span(-d)} ago`;
}
export const isReleased = (e: CalEvent, nowSec: number) => e.epoch <= nowSec;

export const UNKNOWN_TITLE = 'UNKNOWN — the feed sent no value. Not zero.';
export const NOT_YET_TITLE = 'not yet released';
export const NO_ACTUAL_TITLE = 'UNKNOWN — the event time has passed and the feed has sent no actual. Not zero.';
// When the adapter has COUNTED that this calendar feed sent no actual for any released event of the read (actual_coverage NONE),
// a released event's dash says so: "not sent yet for this event" and "this feed never sends actuals" are different things.
export const NOT_SENT_NOTE = '(not sent by this calendar feed)';
export const NOT_SENT_TEXT = `— ${NOT_SENT_NOTE}`;
export const NOT_SENT_TITLE = 'UNKNOWN — this calendar feed has sent no actual value for any released event in this read. Not zero.';
/** The official-series figure of a released event the feed sent no actual for, or null. The number is SignalMesh's (its macro engine,
 *  from the official series); it is printed with its source in brackets so it is never read as the feed's headline. */
export function officialFigure(e: CalEvent): { text: string; title: string } | null {
  const o = e.official_actual;
  if (!o || typeof o.value !== 'number' || !Number.isFinite(o.value) || !o.source) return null;
  const abs = Math.abs(o.value);
  const num = (abs >= 100 ? o.value.toFixed(0) : abs >= 10 ? o.value.toFixed(1) : o.value.toFixed(2)).replace(/(\.\d*?)0+$/, '$1').replace(/\.$/, '');
  const who = String(o.source).split(/[:\s]/)[0] || 'official';
  return { text: `${num}${o.unit ?? ''} (${who})`,
    title: `NOT the feed's figure — the feed sent no actual. SignalMesh's reading of the official series ${o.source}${o.indicator ? ` for ${o.indicator}` : ''}, for this exact release. Computed from the series, so the last digit can differ from the headline.` };
}
// ── MT5 values (platform mt5-calendar-v1). Source label "MT5" on every figure; the age is the time since the platform stored it.
const MT5_MULT: Record<string, string> = { THOUSAND: 'K', MILLION: 'M', BILLION: 'B', TRILLION: 'T' };
const mt5Suffix = (m: Mt5Value) => `${String(m.unit ?? '').toUpperCase() === 'PERCENT' ? '%' : ''}${MT5_MULT[String(m.multiplier ?? '').toUpperCase()] ?? ''}`;
const mt5Has = (v: string | null | undefined): v is string => v !== null && v !== undefined && String(v).trim() !== '';
/** "8 min ago" — from the platform's own received_at against this screen's clock (age_s only when the stamp is unreadable). */
export function mt5Age(m: Mt5Value, nowSec: number): string {
  const t = Date.parse(m.received_at);
  const sec = Number.isFinite(t) ? Math.max(0, nowSec - t / 1000) : typeof m.age_s === 'number' ? m.age_s : NaN;
  return Number.isFinite(sec) ? `${span(sec)} ago` : 'age UNKNOWN';
}
/** MT5's value for one field of an event, with its source label and age, or null. null = MT5 has none (never zero). An ACTUAL is
 *  taken only for a released event: MT5 cannot have the result of a release that has not happened. */
export function mt5Figure(e: CalEvent, field: 'actual' | 'forecast' | 'previous', nowSec: number): { text: string; title: string; unknown: false; age: string } | null {
  const m = e.mt5_actual; if (!m || m.source !== 'mt5') return null;
  const v = m[field]; if (!mt5Has(v)) return null;
  if (field === 'actual' && !isReleased(e, nowSec)) return null;
  const age = mt5Age(m, nowSec);
  const rev = field === 'previous' && mt5Has(m.revised_previous) ? ` MT5 also reports it revised to ${m.revised_previous}.` : '';
  return { text: `${v}${mt5Suffix(m)} (MT5)`, age, unknown: false,
    title: `NOT the feed's figure — MT5's own economic calendar, event "${m.mt5_event_name || m.title}", stored by SignalMesh ${age} (clock ${m.clock_status || 'UNKNOWN'}).${rev}` };
}
/** The one line the table prints about the MT5 push when it is not FRESH (never / stale / unreadable), or when rows were held back for an
 *  unverified clock; '' when there is nothing to say or the platform sent no MT5 block (an older platform). */
export function mt5Line(d: Pick<CalendarData, 'state' | 'mt5'> | null | undefined): string {
  const b = d?.mt5; if (!d || d.state !== 'OK' || !b) return '';
  if (b.state === 'NEVER') return 'MT5 calendar: the Windows box has never pushed its calendar values — Actual from MT5 is UNKNOWN here, not zero.';
  if (b.state === 'STALE') return `MT5 calendar: last push ${b.last_push_age_min ?? '?'} min ago (older than ${b.max_age_min ?? 30} min) — a missing MT5 Actual may simply not have arrived.`;
  if (b.state !== 'FRESH') return `MT5 calendar: state ${b.state}${b.fault ? ` (${b.fault})` : ''} — nothing from MT5 is shown.`;
  const u = b.unverified_clock_in_last_push ?? 0;
  return u > 0 ? `MT5 calendar: ${u} value(s) were held back because their clock could not be verified against the broker calendar.` : '';
}
/** MT5 values the platform could NOT tie to a feed event with certainty, inside the table's window (24 h back, 7 days ahead), oldest first. */
export function mt5OwnRows(d: Pick<CalendarData, 'state' | 'mt5_events'> | null | undefined, nowSec: number): Mt5Value[] {
  if (!d || d.state !== 'OK' || !Array.isArray(d.mt5_events)) return [];
  return d.mt5_events.filter((m) => m && m.source === 'mt5' && Number.isFinite(m.epoch) && m.epoch >= nowSec - 24 * 3600 && m.epoch <= nowSec + 7 * 24 * 3600)
    .sort((a, b) => a.epoch - b.epoch);
}

/** One figure of the card or the table: the feed's string exactly as sent; null is "—" with a title that says what the dash means.
 *  `coverage` is the adapter's counted actual_coverage; only NONE changes anything, and only for a released event's actual. */
export function figure(e: CalEvent, field: 'actual' | 'forecast' | 'previous', nowSec: number, coverage?: ActualCoverage): { text: string; title: string; unknown: boolean; note?: string } {
  const v = e[field];
  if (v !== null && v !== undefined && String(v) !== '') return { text: String(v), title: "the feed's own string, as sent", unknown: false };
  // the feed has none: MT5's own value (labelled, with its age) comes next, then — for an actual — the official series figure
  const mt5 = mt5Figure(e, field, nowSec);
  if (mt5) return { text: mt5.text, title: mt5.title, unknown: false, note: mt5.age };
  if (field === 'actual') {
    if (!isReleased(e, nowSec)) return { text: '—', title: NOT_YET_TITLE, unknown: true };
    const off = officialFigure(e);
    if (off) return { ...off, unknown: false };
    // MT5 was asked for this event and has no actual yet: say so, beside the old words (they stay true of the feed)
    const mt5None = e.mt5_actual?.source === 'mt5' ? ' · MT5 has none for it yet (not released / not received)' : '';
    return coverage === 'NONE' ? { text: '—', title: NOT_SENT_TITLE + (mt5None ? ' MT5 has none for it yet either. Not zero.' : ''), unknown: true, note: NOT_SENT_NOTE + mt5None }
      : { text: '—', title: NO_ACTUAL_TITLE + (mt5None ? ' MT5 has none for it yet either.' : ''), unknown: true, ...(mt5None ? { note: mt5None.slice(3) } : {}) };
  }
  return { text: '—', title: UNKNOWN_TITLE, unknown: true };
}
/** The one line the News & Events table prints when the feed has sent no actual for any released event of the read; '' otherwise. */
export function actualCoverageLine(d: Pick<CalendarData, 'state' | 'actual_coverage' | 'released_count'> | null | undefined): string {
  if (!d || d.state !== 'OK' || d.actual_coverage !== 'NONE') return '';
  return `This calendar feed has sent no actual value for any of the ${d.released_count ?? 0} released events in view — Actual is UNKNOWN here, not zero.`;
}
/** The one line the table prints when at least one row shows an official-series figure in place of the feed's missing actual; '' otherwise. */
export function officialLine(d: Pick<CalendarData, 'state' | 'events'> | null | undefined): string {
  if (!d || d.state !== 'OK' || !d.events.some((e) => (e.actual === null || e.actual === '') && officialFigure(e))) return '';
  return 'An Actual with a source in brackets, like (FRED), is not the feed\'s: it is SignalMesh\'s reading of the official US series for that release. Other currencies have no such source.';
}

/** The line a card or a table prints when the calendar's FETCH is not fresh; '' when it is FRESH. */
export function freshnessLine(d: Pick<CalendarData, 'state' | 'calendar' | 'calendar_fresh'> | null | undefined): string {
  if (!d || d.state !== 'OK' || d.calendar_fresh) return '';
  return `calendar ${d.calendar.state || 'UNKNOWN'} — list may be incomplete`;
}
/** What to say when there is nothing to list. "no events" is said ONLY for a FRESH calendar. */
export function emptyLine(d: CalendarData | null | undefined, shown: number, total: number, window: string): string {
  if (!d) return '';
  if (d.state === 'NOT_BUILT') return 'this SignalMesh build has no calendar route';
  if (d.state === 'NOT_READ') return d.note || 'NOT READ — the economic calendar could not be read';
  if (shown > 0) return '';
  if (!d.calendar_fresh) return `calendar ${d.calendar.state || 'UNKNOWN'} — events UNKNOWN (an empty list is not "none")`;
  return total > 0 ? `no events match the filters ${window}` : `no events ${window}`;
}
/** The short state shown beside the "events" switch in the chart toolbar. */
export function toolbarState(d: CalendarData | null | undefined, shown: number, total: number): { text: string; tone: 'muted' | 'warn' | 'bad'; title: string } | null {
  if (!d) return null;
  if (d.state === 'NOT_BUILT') return { text: 'no calendar route', tone: 'muted', title: d.note || 'this SignalMesh build has no calendar route' };
  if (d.state === 'NOT_READ') return { text: 'calendar NOT READ', tone: 'bad', title: d.note };
  if (!d.calendar_fresh) return { text: `calendar ${d.calendar.state}`, tone: 'warn', title: shown ? freshnessLine(d) : emptyLine(d, shown, total, '') };
  if (d.maybe_truncated) return { text: 'list may be cut', tone: 'warn', title: 'SignalMesh returns at most 500 calendar rows, oldest first — later events may be missing' };
  return null;
}
export const FUTURE_NOTE = 'future mark: placed by counting bars forward from the last bar — a market break before it (a weekend) is not known here';
export const GAP_NOTE = 'the market had no bar at this time: the mark sits on the next bar; the time above is the real one';
export const SEE_ALL = 'See all economic events';
