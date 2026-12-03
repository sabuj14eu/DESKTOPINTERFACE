// THE ECONOMIC CALENDAR AS A TABLE — the News & Events tab, under the calendar's freshness line: the last 24 hours and the
// next 7 days. The same read as the chart's event marks (/api/terminal/calendar), so the two can never disagree.
// SignalMesh's rows as sent: the figures are the feed's own strings, "—" is UNKNOWN (never zero), and a calendar that is
// not FRESH never reads as "no events".
import { api } from '../api/client';
import { actualCoverageLine, officialLine, emptyLine, fmtEventTime, freshnessLine, impactClass, impactRank, impactWord, isReleased, mt5Age, mt5Line, mt5OwnRows, whenText, type CalendarData, type Mt5Value } from '../events';
import { fmtAge, fmtTs, usePoll } from '../util';
import { Figure, Flag, ImpactBars } from './EventMarks';

export const TABLE_BACK_H = 24, TABLE_AHEAD_H = 24 * 7;
export const TABLE_WINDOW = 'in the last 24 h or the next 7 days';

const MULT: Record<string, string> = { THOUSAND: 'K', MILLION: 'M', BILLION: 'B', TRILLION: 'T' };
/** One MT5-only figure: MT5's own string with its unit, or "—" (MT5 had none: never zero). */
const mt5Cell = (m: Mt5Value, v: string | null) => (v === null || v === undefined || String(v).trim() === '' ? '—'
  : `${v}${String(m.unit ?? '').toUpperCase() === 'PERCENT' ? '%' : ''}${MULT[String(m.multiplier ?? '').toUpperCase()] ?? ''}`);

export function EventsTableView({ data, symbol, now }: { data: CalendarData; symbol: string; now: number }) {
  const cal = data.calendar;
  const rows = data.state === 'OK' ? data.events.filter((e) => e.epoch >= now - TABLE_BACK_H * 3600 && e.epoch <= now + TABLE_AHEAD_H * 3600) : [];
  const stale = freshnessLine(data); const empty = emptyLine(data, rows.length, rows.length, TABLE_WINDOW);
  const noActuals = actualCoverageLine(data);
  const mt5Note = mt5Line(data); const own = mt5OwnRows(data, now);
  return (
    <div data-testid="events-table" style={{ padding: '6px 10px 10px' }}>
      <div className="note" style={{ padding: '4px 0' }} data-testid="events-freshness"><b>Economic events (news-calendar-v1):</b>{' '}
        {data.state === 'OK' ? <><span className={`pill ${cal.state === 'FRESH' ? 'good' : 'warn'}`}>{cal.state}</span> · last post {fmtTs(cal.last_post_at)} · age {fmtAge(cal.age_min)} / max {fmtAge(cal.max_age_min)} · source {cal.source ?? '—'}
          {' '}· last 24 h and next 7 days · times UTC{data.is_fixture ? ' · FIXTURE DATA' : ''}</> : null}
        {stale && <b className="warn"> · {stale}</b>}
        {data.maybe_truncated && <b className="warn"> · SignalMesh returns at most 500 rows, oldest first — later events may be missing</b>}
      </div>
      {noActuals && <div className="note warn" style={{ padding: '2px 0 4px' }} data-testid="events-no-actuals"
        title={`counted over this calendar read (the last ${data.hours_back} h; the table shows the last 24 h of it): ${data.released_count} released events, ${data.actuals_seen} with an actual. ${data.actual_coverage_rule ?? ''}`}>{noActuals}</div>}
      {mt5Note && <div className="note warn" style={{ padding: '2px 0 4px' }} data-testid="events-mt5-line">{mt5Note}</div>}
      {officialLine(data) && <div className="note dim" style={{ padding: '2px 0 4px' }} data-testid="events-official">{officialLine(data)}</div>}
      {empty ? <div className={'note ' + (data.state === 'NOT_READ' ? 'bad' : data.state === 'OK' && data.calendar_fresh ? 'dim' : 'warn')} data-testid="events-empty">{empty}</div> : (
        <table className="grid"><thead><tr><th>Time (UTC)</th><th>When</th><th>Ccy</th><th>Event</th><th>Impact</th><th>Actual</th><th>Forecast</th><th>Prior</th><th title="SignalMesh maps this event to the chart's symbol (its affected_symbols)">For {symbol}?</th></tr></thead>
          <tbody>{rows.map((e) => (
            <tr key={String(e.id)} data-testid="events-table-row" className={isReleased(e, now) ? 'ev-released' : ''}>
              <td className="mono">{fmtEventTime(e.epoch)}</td><td className="muted">{whenText(e.epoch, now)}</td>
              <td><Flag currency={e.currency} /> <span className="dim">{e.currency}</span></td><td><b>{e.title}</b></td>
              <td><ImpactBars impact={e.impact} /> <span className={`imp-${impactClass(impactRank(e.impact))}`}>{impactWord(e.impact).replace(' impact', '')}</span></td>
              <td><Figure e={e} field="actual" now={now} coverage={data.actual_coverage} /></td><td><Figure e={e} field="forecast" now={now} /></td><td><Figure e={e} field="previous" now={now} /></td>
              <td>{e.for_symbol === true ? <b className="good">yes</b> : e.for_symbol === false ? <span className="dim">no</span> : <span className="dim" title="UNKNOWN">—</span>}</td>
            </tr>))}</tbody></table>)}
      {own.length > 0 && <div data-testid="events-mt5-own" style={{ paddingTop: 6 }}>
        <div className="note" style={{ padding: '4px 0' }}><b>From MT5 only</b> — values from the MT5 terminal's calendar that SignalMesh could not tie to a feed event with certainty (currency, time and name must all agree). Shown under MT5's own event name, never glued to another event. Times UTC.</div>
        <table className="grid"><thead><tr><th>Time (UTC)</th><th>When</th><th>Ccy</th><th>Event (MT5's name)</th><th>Impact</th><th>Actual</th><th>Forecast</th><th>Prior</th><th>Source</th></tr></thead>
          <tbody>{own.map((m) => (
            <tr key={m.mt5_value_id} data-testid="events-mt5-row" className={m.epoch <= now ? 'ev-released' : ''}>
              <td className="mono">{fmtEventTime(m.epoch)}</td><td className="muted">{whenText(m.epoch, now)}</td>
              <td><Flag currency={m.currency} /> <span className="dim">{m.currency}</span></td><td><b>{m.mt5_event_name || m.title}</b></td>
              <td><ImpactBars impact={m.impact} /> <span className={`imp-${impactClass(impactRank(m.impact))}`}>{String(m.impact || '—')}</span></td>
              <td>{m.epoch <= now && mt5Cell(m, m.actual) !== '—' ? <b className="mono" title="MT5's own value, as reported">{mt5Cell(m, m.actual)}</b> : <b className="dim" title={m.epoch <= now ? 'MT5 has no actual for this event: not released / not received. Not zero.' : 'not yet released'}>—</b>}</td>
              <td><b className={mt5Cell(m, m.forecast) === '—' ? 'dim' : 'mono'}>{mt5Cell(m, m.forecast)}</b></td><td><b className={mt5Cell(m, m.previous) === '—' ? 'dim' : 'mono'}>{mt5Cell(m, m.previous)}</b></td>
              <td className="dim" title={`stored by SignalMesh ${mt5Age(m, now)}; clock ${m.clock_status ?? 'UNKNOWN'}`}>MT5 · {mt5Age(m, now)}</td>
            </tr>))}</tbody></table></div>}
      <div className="note dim" style={{ padding: '4px 0' }}>Actual / Forecast / Prior are the feed's own strings (a figure marked (MT5) is the MT5 terminal's, not the feed's); "—" is UNKNOWN, never zero (a future event's actual: not yet released). Not a direction; gates nothing.</div>
    </div>);
}

export default function EventsTable({ symbol }: { symbol: string }) {
  const { data, error } = usePoll(() => api.calendar(symbol), 120000, [symbol]);
  if (error && !data) return <div className="note bad" data-testid="events-table">Economic events: NOT READ — {error}</div>;
  if (!data) return <div className="note" data-testid="events-table">Economic events: loading…</div>;
  return <EventsTableView data={data} symbol={symbol} now={Math.floor(Date.now() / 1000)} />;
}
