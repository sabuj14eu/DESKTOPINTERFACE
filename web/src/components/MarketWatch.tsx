import { useState } from 'react';
import type { GapRow, Instrument, MarketWatchRow } from '../api/types';
import { fmtAge, pct, px, sourceShort, sourceTone, sourceWord, toneOf } from '../util';

const ORDER = ['metals', 'indices', 'forex', 'crypto', 'energy', 'stocks', 'other'];
const KEY = 'smt.watch.detail';
const loadDetail = () => { try { return localStorage.getItem(KEY) === '1'; } catch { return false; } };
const saveDetail = (v: boolean) => { try { localStorage.setItem(KEY, v ? '1' : '0'); } catch { /* private window */ } };

/** The full sentence for a price that is not live — the DETAIL view prints it, the SHORT view keeps it in the hover text. */
const feedSentence = (r: MarketWatchRow) => (r.feed_state === 'MARKET QUIET' ? 'MARKET QUIET (inferred) · last price, not live'
  : r.feed_state === 'MARKET CLOSED' ? `MARKET CLOSED${r.market_status?.reopens_in ? ` · reopens in ${r.market_status.reopens_in}` : ''} · last price, not live`
  : r.feed_state === 'NO NEW BARS' ? 'NO NEW BARS · old price, not live'
  : r.feed_state === 'RETIRED' ? `RETIRED${r.retired?.since ? ` ${r.retired.since.slice(0, 10)}` : ''} · old price, not live` : r.feed_state || '');
const feedQuiet = (s: string | undefined) => s === 'MARKET QUIET' || s === 'MARKET CLOSED' || s === 'NO NEW BARS' || s === 'RETIRED';
const closedAgo = (r: MarketWatchRow) => (r.since_close_min != null ? `closed ${fmtAge(Math.max(r.since_close_min, 0))} ago` : '');

/** SHORT view: the one word that says why a price is not live, or null when it is live and fresh. A price that is not live
 *  is never printed without it (Freshness Law) — the long sentence is in the hover text and in the DETAIL view. */
export function shortState(r: MarketWatchRow): { word: string; tone: string } | null {
  const fs = r.feed_state;
  if (fs === 'MARKET CLOSED') return { word: `CLOSED${r.market_status?.reopens_in ? ` · opens ${r.market_status.reopens_in}` : ''}`, tone: 'dim' };
  if (fs === 'MARKET QUIET') return { word: 'QUIET', tone: 'dim' };
  if (fs === 'NO NEW BARS') return { word: 'NO NEW BARS', tone: 'dim' };
  if (fs === 'RETIRED') return { word: 'RETIRED', tone: 'dim' };
  if (fs && fs !== 'LIVE') return { word: fs, tone: 'bad' };
  const st = (r.freshness?.state || '').toUpperCase();
  if (st && st !== 'LIVE' && st !== 'FRESH') return { word: `${st}${r.since_close_min != null ? ` ${fmtAge(Math.max(r.since_close_min, 0))}` : ''}`, tone: toneOf(st) };
  return null;
}
const hhmm = (iso: string | null | undefined) => (iso ? `${iso.slice(11, 16)} UTC` : '—');
const signed = (v: number, d: number) => `${v > 0 ? '+' : ''}${v.toFixed(d)}`;

/** gap-v2 written out — the hover text of the change cell and the DETAIL view's line. Says NOT AVAILABLE / not read / no break, never nothing. */
export function gapSentence(g: GapRow | undefined, d: number, notRead = ''): string {
  if (!g) return `gap: not read${notRead ? ` (${notRead})` : ''}`;
  if (g.state !== 'OK') return `gap: NOT AVAILABLE — ${g.note}`;
  if (g.gap == null) return `gap: none — ${g.note}`;
  const gapped = g.word === 'GAP UP' || g.word === 'GAP DOWN';
  const state = !gapped ? '' : g.filled ? ` · FILLED ${hhmm(g.filled_at_utc)}${g.filled_early ? ' — inside the first hour, never confirmed' : ''}`
    : ` · ${g.confirmed ? 'OPEN' : `NOT CONFIRMED (${g.bars_since_open ?? '?'} of ${g.confirm_bars ?? '?'} bars)`} — ${px(g.to_fill, d)} from the prior close`;
  return `${g.word} ${signed(g.gap, d)} (${pct(g.gap_pct)}, ${g.gap_atr}× a normal 15m bar) · opened ${px(g.open, d)} at ${hhmm(g.open_bar_utc)} · prior close ${px(g.prior_close, d)} at ${hhmm(g.prior_close_at_utc)}`
    + ` · break ${fmtAge(g.break_min)}${state}${g.current ? '' : ' · an open more than a day ago, not the current one'}${g.note ? ` · ${g.note}` : ''} · ${g.rule}: closed bid bars, a fact about the open, not a signal`;
}
/** The short tag: only for a gap at the CURRENT open. Coloured only when CONFIRMED (four bars closed and the gap still open, or filled later);
 *  in the first hour it is a grey question; a gap that filled inside the first hour gets no tag at all — on bid bars that is what a wide opening
 *  spread alone looks like. A flat open, no break, a past open and an unknown one print no tag — the hover says which. */
export function gapTag(g: GapRow | undefined): { text: string; short: string; tone: string } | null {
  if (!g || g.state !== 'OK' || !g.current || g.gap == null || (g.word !== 'GAP UP' && g.word !== 'GAP DOWN')) return null;
  if (g.filled && g.filled_early !== false) return null;
  const a = g.word === 'GAP UP' ? '▲' : '▼';
  // kept short: the watch panel is narrow and the tag must not push the Plan column out of it. The size of a filled gap is in the hover text.
  // `short` is for a row whose price is not live: the word under the price (CLOSED · opens …) needs the room beside it
  if (g.filled) return { text: `${a} gap filled`, short: `${a} gap`, tone: 'dim' };
  if (g.confirmed !== true) return { text: `${a} gap? ${Math.abs(g.gap_pct ?? 0).toFixed(2)}%`, short: `${a} gap?`, tone: 'dim' };
  return { text: `${a} gap ${Math.abs(g.gap_pct ?? 0).toFixed(2)}%`, short: `${a} gap`, tone: g.word === 'GAP UP' ? 'good' : 'bad' };
}

const biasMark = (b: string | null) => { const u = (b || '').toUpperCase(); return u.includes('BULL') ? '▲' : u.includes('BEAR') ? '▼' : u.includes('NEUTRAL') ? '–' : '?'; };

export default function MarketWatch({ rows, instruments, selected, onSelect, error, rule, gaps = null, gapsError = '' }: { rows: MarketWatchRow[]; instruments: Instrument[]; selected: string; onSelect: (s: string) => void; error: string; rule: string; gaps?: GapRow[] | null; gapsError?: string }) {
  const gapOf = new Map((gaps ?? []).map((g) => [g.symbol, g]));
  const gapCell = (r: MarketWatchRow) => { const g = gapOf.get(r.symbol); const t = gapTag(g); return { title: gapSentence(g, r.decimals, gapsError || (gaps ? 'no row for this symbol' : 'loading')), tag: t }; };
  const [showAll, setShowAll] = useState(false);
  const [detail, setDetail] = useState(loadDetail);
  const unavailable = instruments.filter((i) => !i.available);
  const cats = Array.from(new Set([...rows.map((r) => r.category || 'other'), ...(showAll ? unavailable.map((i) => i.category) : [])])).sort((a, b) => ORDER.indexOf(a) - ORDER.indexOf(b));
  const planTitle = (r: MarketWatchRow) => `SignalMesh plan state — not execution readiness${r.plan_code ? ` · ${r.plan_code}` : ''}`;
  return (
    <div className={`watch${detail ? '' : ' short'}`}>
      <div className="section-title" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        <span style={{ flex: 1 }}>Market watch · last closed 1m bar</span>
        <button className="watch-density" data-testid="watch-density" onClick={() => { saveDetail(!detail); setDetail(!detail); }}
          title={detail ? 'short rows: symbol, price, change, plan — every sentence stays in the hover text and on the symbol page' : 'detail rows: bias, source, bar age and the plan reason written out'}>{detail ? 'short' : 'detail'}</button>
      </div>
      {error && <div className="note bad">{error}</div>}
      <table className="grid">
        <thead><tr><th>Symbol</th><th style={{ textAlign: 'right' }}>Close 1m</th><th style={{ textAlign: 'right' }} title="change of the last closed 1m bar's close; under it, ▲ gap / ▼ gap when the market opened after a break away from the close before it; grey 'gap?' = first hour, not confirmed (gap-v2 — hover a cell for the two prices and whether it filled)">Chg</th><th title="SignalMesh plan state for the symbol (READY / WAIT / INVALIDATED) and its side — a recommendation, not execution readiness">Plan</th></tr></thead>
        <tbody>
          {cats.map((cat) => [
            <tr key={'cat-' + cat}><td colSpan={4} className="catrow">{cat.toUpperCase()}</td></tr>,
            ...rows.filter((r) => (r.category || 'other') === cat).map((r) => (detail ? (
            <tr key={r.symbol} className={'row' + (r.symbol === selected ? ' sel' : '')} onClick={() => onSelect(r.symbol)} title={r.error || r.source_warning || r.source}>
              <td><b>{r.symbol}</b><div className="dim" style={{ fontSize: 10 }}>bias <span className={toneOf(r.bias)}>{r.bias ?? 'UNKNOWN'}</span></div>
                <div className={sourceTone(r.source_kind)} style={{ fontSize: 9, fontWeight: 700 }}>{sourceWord(r.source_kind)}</div></td>
              <td className="mono" style={{ textAlign: 'right' }}>{px(r.price, r.decimals)}
                <div className={toneOf(r.freshness.state)} style={{ fontSize: 10 }} title={r.freshness.detail}>{r.freshness.state}{r.since_close_min != null ? ` · ${closedAgo(r)}` : ''}</div>
                {r.feed_state && r.feed_state !== 'LIVE' && <div className={`feedword ${feedQuiet(r.feed_state) ? 'dim' : 'bad'}`} title={r.feed_note} data-testid={`feed-${r.symbol}`}>{feedSentence(r)}</div>}</td>
              <td className={`mono ${r.change_pct == null ? 'dim' : r.change_pct >= 0 ? 'good' : 'bad'}`} style={{ textAlign: 'right' }} title={`${r.change_basis} — ${gapCell(r).title}`}>{pct(r.change_pct)}
                {gapCell(r).tag && <div className={`gaptag ${gapCell(r).tag!.tone}`} data-testid={`gap-${r.symbol}`}>{gapCell(r).tag!.text}</div>}</td>
              <td>
                <span className={`pill ${r.summary_label === 'NO PLAN' ? 'muted' : toneOf(r.summary)}`} data-testid={`plan-${r.symbol}`} title={planTitle(r)}>{r.summary_label || r.summary}</span>
                {r.direction && <div className={toneOf(r.direction)} style={{ fontSize: 10, fontWeight: 700 }}>{r.direction}</div>}
                {r.plan_reason && r.summary !== 'READY' && <div className="dim" style={{ fontSize: 10, maxWidth: 220, whiteSpace: 'normal' }} data-testid={`plan-reason-${r.symbol}`} title={`${r.plan_reason}${r.plan_since ? ` · since ${r.plan_since}` : ''}`}>{r.plan_reason.length > 80 ? `${r.plan_reason.slice(0, 78)}…` : r.plan_reason}</div>}
                {r.error && <div className="bad" style={{ fontSize: 10 }}>ERR</div>}
              </td>
            </tr>
            ) : (() => {
              // SHORT view (Shyam, 6 Dec: "too much text"): one line when the price is live, one short word under it when it is not.
              // Nothing is dropped — bias, source, bar age, the feed sentence and the plan reason are the hover text of their cell.
              const st = shortState(r);
              const live = !st;
              const srcOk = r.source_kind === 'mt5_reporter';
              const priceTitle = [r.freshness.state, closedAgo(r), r.feed_state && r.feed_state !== 'LIVE' ? feedSentence(r) : '', r.feed_note, r.freshness.detail].filter(Boolean).join(' · ');
              const gap = gapCell(r);
              const reason = r.plan_reason && r.summary !== 'READY' ? `${r.plan_reason}${r.plan_since ? ` · since ${r.plan_since}` : ''}` : '';
              return (
            <tr key={r.symbol} className={'row' + (r.symbol === selected ? ' sel' : '')} onClick={() => onSelect(r.symbol)} title={r.error || r.source_warning || r.source}>
              <td title={`bias ${r.bias ?? 'UNKNOWN'} · ${sourceWord(r.source_kind)}${r.source_warning ? ` · ${r.source_warning}` : ''}`}>
                <span className={`biasmark ${toneOf(r.bias)}`} data-testid={`bias-${r.symbol}`}>{biasMark(r.bias)}</span><b>{r.symbol}</b>
                {!srcOk && <span className={`srctag ${sourceTone(r.source_kind)}`} data-testid={`src-${r.symbol}`} title={`${sourceWord(r.source_kind)}${r.source_warning ? ` — ${r.source_warning}` : ''}`}>{sourceShort(r.source_kind)}</span>}</td>
              <td className="mono" style={{ textAlign: 'right' }} title={priceTitle}><span className={live ? '' : 'notlive'}>{px(r.price, r.decimals)}</span>
                {st && <div className={`feedshort ${st.tone}`} data-testid={`feed-${r.symbol}`}>{st.word}</div>}</td>
              <td className={`mono ${r.change_pct == null ? 'dim' : r.change_pct >= 0 ? 'good' : 'bad'}`} style={{ textAlign: 'right' }} title={`${r.change_basis} — ${gap.title}`}>{pct(r.change_pct)}
                {gap.tag && <div className="gapline"><span className={`gaptag ${gap.tag.tone}`} data-testid={`gap-${r.symbol}`}>{live ? gap.tag.text : gap.tag.short}</span></div>}</td>
              <td title={[planTitle(r), reason].filter(Boolean).join(' — ')}>
                <span className={`pill ${r.summary_label === 'NO PLAN' ? 'muted' : toneOf(r.summary)}`} data-testid={`plan-${r.symbol}`}>{r.summary_label || r.summary}</span>
                {r.direction && <span className={`plandir ${toneOf(r.direction)}`} data-testid={`dir-${r.symbol}`}>{r.direction}</span>}
                {r.error && <span className="plandir bad">ERR</span>}
              </td>
            </tr>);
            })())),
            ...(showAll ? unavailable.filter((i) => i.category === cat) : []).map((i) => (
              <tr key={i.symbol} className="row unavail" onClick={() => onSelect(i.symbol)} title={`${i.symbol}: SignalMesh has no stored candles (seen in: ${i.origins.join(', ')})`}>
                <td><b>{i.symbol}</b>{detail && <div className="dim" style={{ fontSize: 10 }}>no candles stored</div>}</td>
                <td className="dim mono" style={{ textAlign: 'right' }}>—</td><td className="dim" style={{ textAlign: 'right' }}>—</td><td className="dim" style={{ fontSize: 10 }}>{i.origins.includes('signals') ? 'signals only' : 'not chartable'}</td>
              </tr>)),
          ])}
          {!rows.length && !error && <tr><td colSpan={4} className="dim">discovering instruments…</td></tr>}
          {unavailable.length > 0 && <tr><td colSpan={4} className="dim" style={{ cursor: 'pointer' }} onClick={() => setShowAll((v) => !v)} title="instruments SignalMesh knows (its symbol table, DEFAULT_SYMBOLS or signals) but has no stored candles for — the reporter does not push them">
            {showAll ? '▾ hide' : '▸ show'} {unavailable.length} instrument{unavailable.length > 1 ? 's' : ''} without stored candles</td></tr>}
        </tbody>
      </table>
      {detail ? <div className="note">{rule}</div>
        : <div className="note" data-testid="watch-legend" title={rule}>▲▼ bias · – neutral · ? not known · grey price = last price, not live · ▲▼ gap = the market opened above / below the close before a break · grey gap? = first hour, not confirmed (no tag = flat, no break, filled in the first hour, or not known) · hover a cell or press <b>detail</b> for the sentences</div>}
    </div>
  );
}
