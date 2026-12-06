import { useState } from 'react';
import type { Instrument, MarketWatchRow } from '../api/types';
import { fmtAge, pct, px, sourceTone, sourceWord, toneOf } from '../util';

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
const biasMark = (b: string | null) => { const u = (b || '').toUpperCase(); return u.includes('BULL') ? '▲' : u.includes('BEAR') ? '▼' : u.includes('NEUTRAL') ? '–' : '?'; };

export default function MarketWatch({ rows, instruments, selected, onSelect, error, rule }: { rows: MarketWatchRow[]; instruments: Instrument[]; selected: string; onSelect: (s: string) => void; error: string; rule: string }) {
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
        <thead><tr><th>Symbol</th><th style={{ textAlign: 'right' }}>Close 1m</th><th style={{ textAlign: 'right' }}>Chg</th><th title="SignalMesh plan state for the symbol (READY / WAIT / INVALIDATED) and its side — a recommendation, not execution readiness">Plan</th></tr></thead>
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
              <td className={`mono ${r.change_pct == null ? 'dim' : r.change_pct >= 0 ? 'good' : 'bad'}`} style={{ textAlign: 'right' }} title={r.change_basis}>{pct(r.change_pct)}</td>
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
              const reason = r.plan_reason && r.summary !== 'READY' ? `${r.plan_reason}${r.plan_since ? ` · since ${r.plan_since}` : ''}` : '';
              return (
            <tr key={r.symbol} className={'row' + (r.symbol === selected ? ' sel' : '')} onClick={() => onSelect(r.symbol)} title={r.error || r.source_warning || r.source}>
              <td title={`bias ${r.bias ?? 'UNKNOWN'} · ${sourceWord(r.source_kind)}${r.source_warning ? ` · ${r.source_warning}` : ''}`}>
                <span className={`biasmark ${toneOf(r.bias)}`} data-testid={`bias-${r.symbol}`}>{biasMark(r.bias)}</span><b>{r.symbol}</b>
                {!srcOk && <span className={`srctag ${sourceTone(r.source_kind)}`} data-testid={`src-${r.symbol}`}>{sourceWord(r.source_kind)}</span>}</td>
              <td className="mono" style={{ textAlign: 'right' }} title={priceTitle}><span className={live ? '' : 'notlive'}>{px(r.price, r.decimals)}</span>
                {st && <div className={`feedshort ${st.tone}`} data-testid={`feed-${r.symbol}`}>{st.word}</div>}</td>
              <td className={`mono ${r.change_pct == null ? 'dim' : r.change_pct >= 0 ? 'good' : 'bad'}`} style={{ textAlign: 'right' }} title={r.change_basis}>{pct(r.change_pct)}</td>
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
        : <div className="note" data-testid="watch-legend" title={rule}>▲▼ bias · – neutral · ? not known · grey price = last price, not live · hover a cell or press <b>detail</b> for the sentences</div>}
    </div>
  );
}
