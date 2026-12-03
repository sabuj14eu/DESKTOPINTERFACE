// ECONOMIC EVENTS ON THE CHART — round marks just above the time axis at each event's time, and a card on hover / tap.
// An HTML layer over the chart pane: nothing is added to the chart's series or its time scale, so the price pane keeps its
// size and every primitive's coordinates stay where they were. A mark's x is the centre of its bar, resolved by candle
// index (logicalToCoordinate) exactly as the pattern primitive does — which is also how a FUTURE event gets a position.
// Display only: SignalMesh's calendar rows as sent; says nothing about direction and gates nothing.
import { useEffect, useMemo, useRef, useState, type RefObject } from 'react';
import type { IChartApi, ISeriesApi, Logical } from 'lightweight-charts';
import { api } from '../api/client';
import { usePoll } from '../util';
import type { Workspace } from '../workspace';
import { FUTURE_NOTE, GAP_NOTE, IMPACT_TITLE, SEE_ALL, clusterMarks, emptyLine, figure, filterEvents, flagOf, fmtEventTime, freshnessLine, groupMarks, impactClass, impactRank, impactWord,
  isReleased, markText, toolbarState, whenText, type ActualCoverage, type CalEvent, type CalendarData, type PlacedMark } from '../events';

export const MARK_PX = 18;          // a mark's diameter
const MIN_GAP_PX = MARK_PX + 4;     // marks closer than this merge into one with a count
const CALENDAR_POLL_MS = 120000;    // the adapter keeps the platform's answer for three minutes; asking more often brings nothing new

/** The calendar for the chart (7 days back, 7 ahead — the adapter's default window). Not read at all while the switch is off. */
export function useCalendar(symbol: string, on: boolean) {
  return usePoll<CalendarData | null>(() => (on ? api.calendar(symbol) : Promise.resolve(null)), CALENDAR_POLL_MS, [symbol, on]);
}

/** Three small bars, as many filled as the platform's impact word says (low 1 · medium 2 · high 3). */
export function ImpactBars({ impact }: { impact: string }) {
  const r = impactRank(impact);
  return <span className={`ev-impact imp-${impactClass(r)}`} title={IMPACT_TITLE} data-testid="event-impact" data-rank={r} aria-label={impactWord(impact)}>
    {[1, 2, 3].map((i) => <i key={i} className={i <= r ? 'on' : ''} style={{ height: 3 + i * 3 }} />)}</span>;
}

/** Flag for a major currency, the currency code as text for any other — never a guessed flag. */
export function Flag({ currency }: { currency: string }) {
  const f = flagOf(currency);
  return f.flag ? <span className="ev-flag" title={f.code} aria-label={f.code}>{f.flag}</span> : <span className="ev-code" title="no flag is shown for this currency: the code is SignalMesh's own">{f.code}</span>;
}

/** `coverage` = the adapter's counted actual_coverage. `spell` (the card) also prints what a NONE dash means; the table keeps the dash and says it once, above. */
export function Figure({ e, field, now, coverage, spell }: { e: CalEvent; field: 'actual' | 'forecast' | 'previous'; now: number; coverage?: ActualCoverage; spell?: boolean }) {
  const f = figure(e, field, now, coverage);
  return <b className={f.unknown ? 'dim' : 'mono'} title={f.title} data-testid={`event-${field}`}>{f.text}{spell && f.note ? (f.note.startsWith('(') ? ` ${f.note}` : ` · ${f.note}`) : ''}</b>;
}

/** The switch and the two filters, for the chart toolbar. */
export function EventControls({ opts, onOpts, cal, error, symbol }: { opts: Workspace['chart']; onOpts: (p: Partial<Workspace['chart']>) => void; cal: CalendarData | null; error: string; symbol: string }) {
  const total = cal?.events.length ?? 0;
  const shown = cal ? filterEvents(cal.events, { impact: opts.eventsImpact, scope: opts.eventsScope }).length : 0;
  const st = opts.events ? (error && !cal ? { text: 'calendar NOT READ', tone: 'bad' as const, title: error } : toolbarState(cal, shown, total)) : null;
  return (
    <span className="tool-group ev-controls" title="economic events from SignalMesh's calendar, marked on the time axis — display only">
      <label title="mark economic events on the chart's time axis (hover or tap a mark for the figures)"><input type="checkbox" data-testid="events-toggle" checked={opts.events} onChange={(e) => onOpts({ events: e.target.checked })} /> events</label>
      {opts.events && <>
        <select value={opts.eventsImpact} onChange={(e) => onOpts({ eventsImpact: e.target.value === 'high' ? 'high' : 'all' })} aria-label="Event impact shown" data-testid="events-impact" title="which impacts are marked">
          <option value="all">all impacts</option><option value="high">high only</option></select>
        <select value={opts.eventsScope} onChange={(e) => onOpts({ eventsScope: e.target.value === 'symbol' ? 'symbol' : 'all' })} aria-label="Event currencies shown" data-testid="events-scope"
          title={`all currencies, or only the events SignalMesh maps to ${symbol} (its affected_symbols)`}>
          <option value="all">all currencies</option><option value="symbol">{symbol} only</option></select>
        {st && <span className={`pill ${st.tone}`} data-testid="events-state" title={st.title}>{st.text}</span>}
      </>}
    </span>);
}

/** One event inside the card. */
function CardEvent({ e, now, showTime, coverage }: { e: CalEvent; now: number; showTime: boolean; coverage?: ActualCoverage }) {
  return (
    <div className={'ev-row' + (isReleased(e, now) ? ' released' : '')} data-testid="event-row">
      {showTime && <div className="dim ev-time">{fmtEventTime(e.epoch)}</div>}
      <div className="ev-title"><Flag currency={e.currency} /> <b>{e.title}</b></div>
      <div className="ev-meta"><ImpactBars impact={e.impact} /> <span className={`imp-${impactClass(impactRank(e.impact))}`}>{impactWord(e.impact)}</span> · <span className="muted" data-testid="event-when">{whenText(e.epoch, now)}</span>
        {e.for_symbol === true ? <span className="muted"> · mapped to this symbol</span> : null}</div>
      <div className="ev-figs"><span>Actual <Figure e={e} field="actual" now={now} coverage={coverage} spell /></span><span>Forecast <Figure e={e} field="forecast" now={now} /></span><span>Prior <Figure e={e} field="previous" now={now} /></span></div>
    </div>);
}

export function EventCard({ mark, cal, now, onSeeAll, onClose, style }: { mark: Pick<PlacedMark, 'events' | 'future' | 'gap'>; cal: CalendarData; now: number; onSeeAll: () => void; onClose?: () => void; style?: React.CSSProperties }) {
  const ev = mark.events; const same = ev.every((e) => e.epoch === ev[0].epoch);
  const stale = freshnessLine(cal);
  return (
    <div className="ev-card" data-testid="event-card" role="dialog" aria-label="Economic events" style={style}>
      <div className="ev-head"><b>Economic events</b><span className="muted"> · {same ? fmtEventTime(ev[0].epoch) : `${ev.length} events at this mark`}</span>
        {onClose && <button className="ev-close" onClick={onClose} aria-label="close" data-testid="event-card-close">×</button>}</div>
      {stale && <div className="warn ev-note" data-testid="event-stale">{stale}</div>}
      <div className="ev-list">{ev.map((e) => <CardEvent key={String(e.id)} e={e} now={now} showTime={!same} coverage={cal.actual_coverage} />)}
        {mark.gap && <div className="dim ev-note">{GAP_NOTE}</div>}
        {mark.future && <div className="dim ev-note">{FUTURE_NOTE}</div>}
        {cal.is_fixture && <div className="dim ev-note">FIXTURE DATA — not a calendar</div>}
      </div>
      <button className="ev-all" onClick={onSeeAll} data-testid="events-see-all">{SEE_ALL}</button>
    </div>);
}

interface Props {
  chart: RefObject<IChartApi | null>; series: RefObject<ISeriesApi<'Candlestick'> | null>;
  stepSec: number; dataKey: string;        // dataKey changes whenever the drawn bars change (symbol, timeframe, a new bar)
  cal: CalendarData | null; impact: Workspace['chart']['eventsImpact']; scope: Workspace['chart']['eventsScope']; onSeeAll: () => void;
}

export default function EventMarks({ chart, series, stepSec, dataKey, cal, impact, scope, onSeeAll }: Props) {
  const [tick, setTick] = useState(0);
  const [open, setOpen] = useState<{ key: string; pinned: boolean } | null>(null);
  const closing = useRef<number | undefined>(undefined);
  const root = useRef<HTMLDivElement>(null);

  // follow the chart: every scroll, zoom and resize moves the marks. The chart is created in the parent's effect, which
  // runs after this one, so wait for it.
  useEffect(() => {
    let off = () => {}; let timer: number | undefined; let alive = true;
    const bump = () => setTick((n) => n + 1);
    const hook = () => {
      const c = chart.current;
      if (!c) { if (alive) timer = window.setTimeout(hook, 60); return; }
      const ts = c.timeScale();
      ts.subscribeVisibleLogicalRangeChange(bump); ts.subscribeSizeChange(bump);
      off = () => { try { ts.unsubscribeVisibleLogicalRangeChange(bump); ts.unsubscribeSizeChange(bump); } catch { /* the chart is already gone */ } };
      bump();
    };
    hook();
    return () => { alive = false; if (timer) window.clearTimeout(timer); off(); };
  }, [chart]);
  // the bars are set in the parent's effect (after this render): place the marks once that has happened
  useEffect(() => { const t = window.setTimeout(() => setTick((n) => n + 1), 0); return () => window.clearTimeout(t); }, [dataKey, cal]);

  const now = Math.floor(Date.now() / 1000);
  const shown = useMemo(() => (cal && cal.state === 'OK' ? filterEvents(cal.events, { impact, scope }) : []), [cal, impact, scope]);
  const c = chart.current, s = series.current;
  let marks: PlacedMark[] = []; let width = 0, axisH = 26;
  if (c && s && shown.length) {
    const ts = c.timeScale(); width = ts.width(); axisH = ts.height();
    const times = s.data().map((k) => k.time as number);
    marks = clusterMarks(groupMarks(shown, times, stepSec).flatMap((m) => {
      const x = ts.logicalToCoordinate(m.idx as Logical);
      return x === null || x < MARK_PX / 2 || x > width - MARK_PX / 2 ? [] : [{ ...m, x: x as number }];   // never over the price axis, never cut in half
    }), MIN_GAP_PX);
  }
  void tick;

  const cur = open ? marks.find((m) => m.key === open.key) ?? null : null;
  useEffect(() => { if (open && !cur) setOpen(null); }, [open, cur]);
  // a pinned card closes on Esc and on a press anywhere outside it
  useEffect(() => {
    if (!open?.pinned) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(null); };
    const down = (e: PointerEvent) => { const t = e.target as HTMLElement | null; if (t && !t.closest('.ev-card') && !t.closest('.ev-mark')) setOpen(null); };
    window.addEventListener('keydown', key); document.addEventListener('pointerdown', down);
    return () => { window.removeEventListener('keydown', key); document.removeEventListener('pointerdown', down); };
  }, [open?.pinned]);
  useEffect(() => () => window.clearTimeout(closing.current), []);

  const hold = () => window.clearTimeout(closing.current);
  const leave = () => { hold(); closing.current = window.setTimeout(() => setOpen((o) => (o && !o.pinned ? null : o)), 220); };
  const enter = (m: PlacedMark) => { hold(); setOpen((o) => (o?.pinned ? o : { key: m.key, pinned: false })); };
  const click = (m: PlacedMark) => { hold(); setOpen((o) => (o && o.pinned && o.key === m.key ? null : { key: m.key, pinned: true })); };

  if (!cal || cal.state !== 'OK') return null;
  const bodyW = root.current?.parentElement?.clientWidth ?? width;
  const cardW = Math.max(200, Math.min(300, bodyW - 12));
  const empty = marks.length ? '' : emptyLine(cal, 0, cal.events.length, 'in view');
  return (
    <>
      <div ref={root} className="ev-layer" data-testid="event-marks" data-count={marks.length} style={{ width: width || '100%', bottom: axisH + 2, height: MARK_PX + 4 }}>
        {marks.map((m) => {
          const past = m.events.every((e) => isReleased(e, now));
          return <button key={m.key} type="button" className={`ev-mark imp-${impactClass(m.rank)}${past ? ' past' : ''}${m.events.length > 1 ? ' many' : ''}${open?.key === m.key ? ' open' : ''}`}
            style={{ left: m.x - MARK_PX / 2, width: MARK_PX, height: MARK_PX }} data-testid="event-mark" data-future={m.future ? '1' : '0'} data-n={m.events.length} data-impact={impactClass(m.rank)}
            aria-label={`${m.events.length === 1 ? m.events[0].title : `${m.events.length} economic events`} · ${fmtEventTime(m.events[0].epoch)}`}
            onMouseEnter={() => enter(m)} onMouseLeave={leave} onClick={() => click(m)}>{markText(m)}</button>;
        })}
        {/* a calendar that is not FRESH and shows nothing must not look like "no events" */}
        {!marks.length && !cal.calendar_fresh && <span className="ev-empty warn" data-testid="event-empty">{empty}</span>}
      </div>
      {cur && <div className="ev-card-host" onMouseEnter={hold} onMouseLeave={leave}>
        <EventCard mark={cur} cal={cal} now={now} onSeeAll={() => { setOpen(null); onSeeAll(); }} onClose={open?.pinned ? () => setOpen(null) : undefined}
          style={{ width: cardW, left: Math.max(6, Math.min(bodyW - cardW - 6, cur.x - cardW / 2)), bottom: axisH + MARK_PX + 10, maxHeight: `max(150px, calc(100% - ${axisH + MARK_PX + 18}px))` }} />
      </div>}
    </>);
}
