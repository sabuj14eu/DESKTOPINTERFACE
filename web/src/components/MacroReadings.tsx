// The macro readings of DXY, US10Y and VIX as SignalMesh sends them (macro-box-v1, 10 Dec 2026; platform 5.271, asked by Shyam
// through the platform window on 9 Dec: "draw the macro readings"). The five drawing rules the platform wrote, kept line by line:
//   1. One line per row, THREE PARTS KEPT APART: the bias (sent by the bot), the official daily value, the platform's own bars.
//      They are never merged into one word.
//   2. An official value is a DATED DAILY CLOSE: value + unit + "as of <date>" + freshness word + the label "FRED daily".
//      Never "live", never coloured as a trend, never an arrow. `change` is printed as a number only.
//   3. official STALE or NO_DATA: the state and its why. No number without its date.
//   4. The bias state is printed as it is: STALE stays STALE with no trend, NO_ROW reads "NO ROW", NEVER_POSTED "NEVER POSTED".
//      A missing bias is never shown as neutral and never left out.
//   5. witness DISAGREE: printed beside the trend in the warning colour — do not lean on that trend.
//   6. (platform 5.281, 16 Dec 2026) US10Y may carry `note_price`: the 10-year NOTE's PRICE (UST10Y). It moves OPPOSITE to the yield.
//      Its own small line under US10Y with the words "note price" — never as the yield, no arrow, no trend. Printed as it comes.
//      own bars NONE prints its why on the line (the platform's own reason), not only in the hover text.
// DISPLAY ONLY. A failed read says NO ANSWER; the last rows are not kept on screen.
import { Fragment, type ReactNode } from 'react';
import { api } from '../api/client';
import type { MacroBias, MacroNotePrice, MacroOfficial, MacroOwnBars, MacroReadingsData, MacroRow } from '../api/types';
import { fmtAge, toneOf, usePoll } from '../util';

export const MACRO_POLL_MS = 120000;
export const MACRO_NO_ANSWER = 'MACRO READINGS: NO ANSWER';
const WORD: Record<string, string> = { NO_ROW: 'NO ROW', NEVER_POSTED: 'NEVER POSTED', NOT_COMPARED: 'NOT COMPARED', NO_DATA: 'NO DATA' };
const word = (s: string | null | undefined) => (s ? WORD[s] ?? s : 'NOT STATED');

function Bias({ b, w }: { b: MacroBias; w: MacroRow['witness'] }) {
  const live = b.state === 'LIVE';
  return (
    <span className="mr-part" data-part="bias" title={[b.why, b.clock, b.limit_h != null ? `limit ${b.limit_h} h` : ''].filter(Boolean).join(' · ')}>
      <span className="mr-k">bias</span> <b className={live ? '' : 'warn'}>{word(b.state)}</b>
      {live && b.trend ? <> <b className={toneOf(b.trend)}>{b.trend}</b></> : null}
      {b.age_h != null ? <span className="dim"> {b.age_h} h</span> : null}
      {w.word === 'DISAGREE' ? <b className="warn" data-testid="macro-disagree" title={w.why}> · DISAGREE — do not lean on this trend</b> : null}
    </span>
  );
}

function Official({ o }: { o: MacroOfficial | null }) {
  if (!o) return <span className="mr-part dim" data-part="official" title="SignalMesh stores no official daily series for this symbol">FRED daily: none</span>;
  const dated = o.state === 'MEASURED' && o.value != null && !!o.as_of;
  return (
    <span className="mr-part" data-part="official" title={[o.name, o.meaning, o.why, o.previous != null && o.previous_as_of ? `previous ${o.previous} as of ${o.previous_as_of}` : ''].filter(Boolean).join(' · ')}>
      <span className="mr-k">FRED daily</span>{' '}
      {dated
        ? <><b>{o.value} {o.unit}</b> <span className="dim">as of {o.as_of}</span> <span className={o.freshness === 'FRESH' ? 'dim' : 'warn'}>{word(o.freshness)}</span>{o.change != null ? <span className="dim"> · change {o.change > 0 ? '+' : ''}{o.change}</span> : null}</>
        : <><b className="warn">{word(o.state)}</b>{o.value != null && o.as_of ? <span className="dim"> · {o.value} {o.unit} as of {o.as_of}</span> : null}<span className="dim"> · {o.why || 'no reason sent'}</span></>}
    </span>
  );
}

function Bars({ x }: { x: MacroOwnBars }) {
  return (
    <span className="mr-part" data-part="bars" title={[x.why, x.source ? `source ${x.source}` : '', x.newest_bar ? `newest bar ${x.newest_bar}` : '', x.limit_min != null ? `limit ${x.limit_min} min` : ''].filter(Boolean).join(' · ')}>
      <span className="mr-k">own {x.tf} bars</span> <b className={x.state === 'LIVE' ? '' : 'warn'}>{word(x.state)}</b>
      {x.state === 'LIVE' && x.age_min != null ? <span className="dim"> {fmtAge(x.age_min)}</span> : null}
      {x.state === 'STALE' && x.newest_bar ? <span className="dim"> · last bar {x.newest_bar.slice(0, 10)}</span> : null}
      {x.state === 'NONE' && x.why ? <span className="dim" data-testid="macro-bars-why"> · {x.why}</span> : null}
    </span>
  );
}

/** The 10-year NOTE's PRICE, as SignalMesh sends it. A price, not a yield: no arrow, no trend colour, no number made here. */
function NotePrice({ sym, n }: { sym: string; n: MacroNotePrice }) {
  const b = n.bars;
  return (
    <div className="mr-row mr-sub dim" data-testid={`macro-${sym}-note-price`} data-state={b?.state ?? ''} title={n.meaning}>
      <span className="mr-k">note price</span> <b>{n.symbol}</b> — a price, it moves opposite to the yield; never read as the yield
      {b ? <> · {b.tf} bars <b className={b.state === 'LIVE' ? '' : 'warn'}>{word(b.state)}</b>
        {b.state === 'LIVE' && b.age_min != null ? <> {fmtAge(b.age_min)}</> : null}
        {b.state === 'STALE' && b.newest_bar ? <> · last bar {b.newest_bar.slice(0, 10)}</> : null}
        {b.state !== 'LIVE' && b.why ? <> · {b.why}</> : null}</> : <> · bars NOT STATED</>}
    </div>);
}

export function MacroReadingsView({ data, error, fallback }: { data: MacroReadingsData | null; error: string; fallback?: ReactNode }) {
  if (!error && !data) return <div className="dim" data-testid="macro-readings">macro readings: reading…</div>;
  if (error || !data || data.state !== 'ANSWERED') {
    return <><div className="warn" data-testid="macro-readings" data-state="NO_ANSWER" title={error || data?.why || ''}>{MACRO_NO_ANSWER}<span className="dim"> — {error ? 'the terminal could not read its own route' : data?.why}</span></div>{fallback ? <div data-testid="macro-fallback"><div className="dim" style={{ fontSize: 10 }}>the snapshot&apos;s own bias words instead:</div>{fallback}</div> : null}</>;
  }
  return (
    <div className="macro-readings" data-testid="macro-readings" data-state="ANSWERED" title={data.authority}>
      {data.rows.map((r) => (
        <Fragment key={r.symbol}>
          <div className="mr-row" data-testid={`macro-${r.symbol}`}>
            <b className="mr-sym">{r.symbol}</b>
            <Bias b={r.bias} w={r.witness} /><span className="mr-sep">│</span><Official o={r.official} /><span className="mr-sep">│</span><Bars x={r.own_bars} />
            {r.witness.word !== 'DISAGREE' ? <span className="dim mr-wit" title={r.witness.why}> · {word(r.witness.word)}</span> : null}
          </div>
          {r.note_price && typeof r.note_price === 'object' ? <NotePrice sym={r.symbol} n={r.note_price} /> : null}
        </Fragment>
      ))}
      {data.why ? <div className="warn" style={{ fontSize: 10 }}>{data.why}</div> : null}
      <div className="dim" style={{ fontSize: 10 }}>three separate things per symbol: the bot&apos;s bias · an official daily close (dated, not live) · SignalMesh&apos;s own bars — display only</div>
    </div>
  );
}

export default function MacroReadings({ fallback }: { fallback?: ReactNode }) {
  const { data, error } = usePoll<MacroReadingsData>(() => api.macroReadings(), MACRO_POLL_MS, []);
  return <MacroReadingsView data={data} error={error} fallback={fallback} />;
}
