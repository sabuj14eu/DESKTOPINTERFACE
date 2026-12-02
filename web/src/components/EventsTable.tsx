// THE ECONOMIC CALENDAR AS A TABLE — the News & Events tab, under the calendar's freshness line: the last 24 hours and the
// next 7 days. The same read as the chart's event marks (/api/terminal/calendar), so the two can never disagree.
// SignalMesh's rows as sent: the figures are the feed's own strings, "—" is UNKNOWN (never zero), and a calendar that is
// not FRESH never reads as "no events".
import { api } from '../api/client';
import { actualCoverageLine, officialLine, emptyLine, fmtEventTime, freshnessLine, impactClass, impactRank, impactWord, isReleased, whenText, type CalendarData } from '../events';
import { fmtAge, fmtTs, usePoll } from '../util';
import { Figure, Flag, ImpactBars } from './EventMarks';

export const TABLE_BACK_H = 24, TABLE_AHEAD_H = 24 * 7;
export const TABLE_WINDOW = 'in the last 24 h or the next 7 days';

export function EventsTableView({ data, symbol, now }: { data: CalendarData; symbol: string; now: number }) {
  const cal = data.calendar;
  const rows = data.state === 'OK' ? data.events.filter((e) => e.epoch >= now - TABLE_BACK_H * 3600 && e.epoch <= now + TABLE_AHEAD_H * 3600) : [];
  const stale = freshnessLine(data); const empty = emptyLine(data, rows.length, rows.length, TABLE_WINDOW);
  const noActuals = actualCoverageLine(data);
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
      <div className="note dim" style={{ padding: '4px 0' }}>Actual / Forecast / Prior are the feed's own strings; "—" is UNKNOWN, never zero (a future event's actual: not yet released). Not a direction; gates nothing.</div>
    </div>);
}

export default function EventsTable({ symbol }: { symbol: string }) {
  const { data, error } = usePoll(() => api.calendar(symbol), 120000, [symbol]);
  if (error && !data) return <div className="note bad" data-testid="events-table">Economic events: NOT READ — {error}</div>;
  if (!data) return <div className="note" data-testid="events-table">Economic events: loading…</div>;
  return <EventsTableView data={data} symbol={symbol} now={Math.floor(Date.now() / 1000)} />;
}
