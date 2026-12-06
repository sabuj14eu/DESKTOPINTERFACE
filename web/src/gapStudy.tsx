// GAP UP / GAP DOWN on the chart (gap-v2) — asked for by Shyam, 6 Dec 2026: "one more indicator same as other for gap up and down".
// The adapter reads the open after each BREAK in trading against the close before it, from CLOSED 15m bars (adapter gaps.py); this file only draws.
// A gap is drawn from the bar it opened on to the bar that filled it — or to the right edge while it is still OPEN:
//   · a dashed line at the PRIOR CLOSE (the level that fills the gap), green for a gap up, red for a gap down
//   · a thin grey line at the OPEN, and a short solid bar joining the two at the open: the gap itself
// NOT CONFIRMED (the first hour after the open): drawn grey, with a question mark — the bars are bid prices and a wide opening spread alone looks
// like a gap. A gap that filled inside that hour was never confirmed; it is in the table, marked, and drawn only with "finished plans too".
// Its dashes (4,2 and 1,4) are its own: 6,3 / 2,3 / 10,4 mean entry / stop / target in every study plan and are not used here.
// VALID ONLY, as every study since 2.28.0: an OPEN gap is drawn; a FILLED one leaves the chart and stays in the table —
// unless "finished plans too" is ticked, then it is drawn faded up to the bar that filled it.
// A fact about what price HAS done. Not a signal, not a direction, not recorded, never an input to SignalMesh.
import type { GapRow } from './api/types';
import { rgbOf, type PShape } from './patterns';
import { fmtAge, fmtTs, pct, px } from './util';

export const GAP_ID = 'gap-day';
export const GAP_STUDY = { id: GAP_ID, name: 'Gap up / gap down — the open after a break against the close before it', short: 'Gap', color: '#5eead4',
  what: 'the open after each break in trading against the last close before it, from closed 15m bars: a line at the prior close (the level that fills the gap) and at the open, kept until price trades back to the prior close; grey with a question mark in the first hour (not confirmed); a filled gap leaves the chart; a market that trades without a break has none' };
export const GAP_NOTE = 'a fact about the open, from closed 15m bid bars · needs a break in trading of 45 minutes or more · not confirmed in the first hour (a wide opening spread alone looks like a gap) · not a signal · not recorded · a filled gap leaves the chart ("finished plans too" keeps it, faded)';

export interface GapHistory { symbol: string; state: string; note: string; rule: string; kind: string; rows: GapRow[]; opens_read: number; flat_opens: number; from_utc: string | null; as_of?: string; decimals?: number }

const UP = '74,222,128', DOWN = '248,113,113', GREY = '148,163,184';
const sg = (v: number, d: number) => `${v > 0 ? '+' : ''}${v.toFixed(d)}`;

export function buildGapShapes(data: GapHistory | null, opts: { finished?: boolean } = {}): { shapes: PShape[]; drawn: { open: number; filled: number } } {
  const shapes: PShape[] = []; const drawn = { open: 0, filled: 0 };
  if (!data || data.state !== 'OK') return { shapes, drawn };
  const d = data.decimals ?? 2; const tagColor = rgbOf(GAP_STUDY.color);
  for (const g of data.rows) {
    if (g.gap == null || g.open == null || g.prior_close == null || g.open_t == null || g.prior_close_t == null) continue;
    const filled = g.filled === true;
    if (filled && (opts.finished === false || g.filled_t == null)) continue;
    const up = g.word === 'GAP UP'; const sure = filled ? g.filled_early === false : g.confirmed === true;
    const col = !sure ? GREY : up ? UP : DOWN; const t1 = filled ? g.filled_t! : null;
    const size = `${sg(g.gap, d)} (${pct(g.gap_pct)})`;
    shapes.push({ k: 'seg', study: GAP_ID, t0: g.prior_close_t, p0: g.prior_close, t1, p1: g.prior_close, color: col, width: 1.4, dash: [4, 2], faded: filled, tag: GAP_STUDY.short, tagColor,
      label: filled ? `${g.word}${sure ? '' : '?'} ${size} · filled${sure ? '' : ' in the first hour'}`
        : sure ? `${g.word} ${size} · open ${px(g.open, d)} · fills at ${px(g.prior_close, d)}`
          : `${g.word}? ${size} · not confirmed (${g.bars_since_open ?? '?'} of ${g.confirm_bars ?? '?'} bars) · fills at ${px(g.prior_close, d)}` });
    shapes.push({ k: 'seg', study: GAP_ID, t0: g.open_t, p0: g.open, t1, p1: g.open, color: GREY, width: 1, dash: [1, 4], faded: filled });
    shapes.push({ k: 'seg', study: GAP_ID, t0: g.open_t, p0: g.prior_close, t1: g.open_t, p1: g.open, color: col, width: 3, faded: filled });
    drawn[filled ? 'filled' : 'open']++;
  }
  return { shapes, drawn };
}

/** The table under the chart: every gap of the opens read, the open ones first in the reader's mind — a filled one says when. */
export function GapReport({ data, symbol, error }: { data: GapHistory | null; symbol: string; error?: string }) {
  const d = data && data.symbol === symbol ? data : null;
  if (!d) return <section data-testid="gap-report"><h5>GAPS · {symbol}</h5><div className={error ? 'warn' : 'dim'}>{error ? `NOT READ — ${error}` : 'loading…'}</div></section>;
  if (d.state !== 'OK') return <section data-testid="gap-report"><h5>GAPS · {symbol}</h5><div className="warn" data-testid="gap-state">NOT AVAILABLE — {d.note}</div></section>;
  const dp = d.decimals ?? 2; const rows = [...d.rows].reverse();
  return (
    <section data-testid="gap-report">
      <h5>GAPS · {symbol} <span className="dim">· {d.note} · since {fmtTs(d.from_utc)} · a fact about the open, not a signal</span></h5>
      {!rows.length ? <div className="dim" data-testid="gap-none">{d.opens_read ? 'no gap at the opens read — every open was within 0.25 of a normal 15m bar of the close before it' : `no gap to read — ${d.note}`}</div> : (
        <table className="grid sr" data-testid="gap-table"><thead><tr><th>Opened (UTC)</th><th>Gap</th><th>Size</th><th>Prior close</th><th>Open</th><th>Break</th><th>State</th></tr></thead><tbody>
          {rows.map((g) => (
            <tr key={g.open_t} className={g.filled ? 'dim' : ''} title={g.note || undefined}>
              <td className="mono">{fmtTs(g.open_bar_utc)}</td>
              <td><b className={g.filled || !g.confirmed ? '' : g.word === 'GAP UP' ? 'good' : 'bad'}>{g.word}</b>{g.current ? <span className="dim"> · current open</span> : null}</td>
              <td className="mono">{sg(g.gap ?? 0, dp)} · {pct(g.gap_pct)} · {g.gap_atr}× 15m bar</td>
              <td className="mono">{px(g.prior_close, dp)}</td><td className="mono">{px(g.open, dp)}</td><td className="mono">{fmtAge(g.break_min)}</td>
              <td>{g.filled ? <>FILLED {fmtTs(g.filled_at_utc)}{g.filled_early ? <span className="warn" title={g.note}> · in the first hour — never confirmed</span> : null}</>
                : g.confirmed ? <b>OPEN · {px(g.to_fill, dp)} from the prior close</b>
                  : <span className="warn" title={g.note}>NOT CONFIRMED · {g.bars_since_open ?? '?'} of {g.confirm_bars ?? '?'} bars · {px(g.to_fill, dp)} from the prior close</span>}</td>
            </tr>))}
        </tbody></table>)}
    </section>);
}
