import { useState } from 'react';
import type { Instrument, MarketWatchRow } from '../api/types';
import { fmtAge, pct, px, sourceTone, sourceWord, toneOf } from '../util';

const ORDER = ['metals', 'indices', 'forex', 'crypto', 'energy', 'stocks', 'other'];

export default function MarketWatch({ rows, instruments, selected, onSelect, error, rule }: { rows: MarketWatchRow[]; instruments: Instrument[]; selected: string; onSelect: (s: string) => void; error: string; rule: string }) {
  const [showAll, setShowAll] = useState(false);
  const unavailable = instruments.filter((i) => !i.available);
  const cats = Array.from(new Set([...rows.map((r) => r.category || 'other'), ...(showAll ? unavailable.map((i) => i.category) : [])])).sort((a, b) => ORDER.indexOf(a) - ORDER.indexOf(b));
  return (
    <div className="watch">
      <div className="section-title">Market watch · last closed 1m bar</div>
      {error && <div className="note bad">{error}</div>}
      <table className="grid">
        <thead><tr><th>Symbol</th><th style={{ textAlign: 'right' }}>Close 1m</th><th style={{ textAlign: 'right' }}>Chg</th><th title="SignalMesh plan state for the symbol (READY / WAIT / INVALIDATED) and its side — a recommendation, not execution readiness">Plan</th></tr></thead>
        <tbody>
          {cats.map((cat) => [
            <tr key={'cat-' + cat}><td colSpan={4} className="catrow">{cat.toUpperCase()}</td></tr>,
            ...rows.filter((r) => (r.category || 'other') === cat).map((r) => (
            <tr key={r.symbol} className={'row' + (r.symbol === selected ? ' sel' : '')} onClick={() => onSelect(r.symbol)} title={r.error || r.source_warning || r.source}>
              <td><b>{r.symbol}</b><div className="dim" style={{ fontSize: 10 }}>bias <span className={toneOf(r.bias)}>{r.bias ?? 'UNKNOWN'}</span></div>
                <div className={sourceTone(r.source_kind)} style={{ fontSize: 9, fontWeight: 700 }}>{sourceWord(r.source_kind)}</div></td>
              <td className="mono" style={{ textAlign: 'right' }}>{px(r.price, r.decimals)}
                <div className={toneOf(r.freshness.state)} style={{ fontSize: 10 }} title={r.freshness.detail}>{r.freshness.state}{r.since_close_min != null ? ` · closed ${fmtAge(Math.max(r.since_close_min, 0))} ago` : ''}</div>
                {r.feed_state && r.feed_state !== 'LIVE' && <div className={`feedword ${r.feed_state === 'MARKET QUIET' || r.feed_state === 'MARKET CLOSED' || r.feed_state === 'NO NEW BARS' || r.feed_state === 'RETIRED' ? 'dim' : 'bad'}`} title={r.feed_note} data-testid={`feed-${r.symbol}`}>{r.feed_state === 'MARKET QUIET' ? 'MARKET QUIET (inferred) · last price, not live' : r.feed_state === 'MARKET CLOSED' ? `MARKET CLOSED${r.market_status?.reopens_in ? ` · reopens in ${r.market_status.reopens_in}` : ''} · last price, not live` : r.feed_state === 'NO NEW BARS' ? 'NO NEW BARS · old price, not live' : r.feed_state === 'RETIRED' ? `RETIRED${r.retired?.since ? ` ${r.retired.since.slice(0, 10)}` : ''} · old price, not live` : r.feed_state}</div>}</td>
              <td className={`mono ${r.change_pct == null ? 'dim' : r.change_pct >= 0 ? 'good' : 'bad'}`} style={{ textAlign: 'right' }} title={r.change_basis}>{pct(r.change_pct)}</td>
              <td>
                <span className={`pill ${r.summary_label === 'NO PLAN' ? 'muted' : toneOf(r.summary)}`} data-testid={`plan-${r.symbol}`} title={`SignalMesh plan state — not execution readiness${r.plan_code ? ` · ${r.plan_code}` : ''}`}>{r.summary_label || r.summary}</span>
                {r.direction && <div className={toneOf(r.direction)} style={{ fontSize: 10, fontWeight: 700 }}>{r.direction}</div>}
                {r.plan_reason && r.summary !== 'READY' && <div className="dim" style={{ fontSize: 10, maxWidth: 220, whiteSpace: 'normal' }} data-testid={`plan-reason-${r.symbol}`} title={`${r.plan_reason}${r.plan_since ? ` · since ${r.plan_since}` : ''}`}>{r.plan_reason.length > 80 ? `${r.plan_reason.slice(0, 78)}…` : r.plan_reason}</div>}
                {r.error && <div className="bad" style={{ fontSize: 10 }}>ERR</div>}
              </td>
            </tr>
          )),
            ...(showAll ? unavailable.filter((i) => i.category === cat) : []).map((i) => (
              <tr key={i.symbol} className="row unavail" onClick={() => onSelect(i.symbol)} title={`${i.symbol}: SignalMesh has no stored candles (seen in: ${i.origins.join(', ')})`}>
                <td><b>{i.symbol}</b><div className="dim" style={{ fontSize: 10 }}>no candles stored</div></td>
                <td className="dim mono" style={{ textAlign: 'right' }}>—</td><td className="dim" style={{ textAlign: 'right' }}>—</td><td className="dim" style={{ fontSize: 10 }}>{i.origins.includes('signals') ? 'signals only' : 'not chartable'}</td>
              </tr>)),
          ])}
          {!rows.length && !error && <tr><td colSpan={4} className="dim">discovering instruments…</td></tr>}
          {unavailable.length > 0 && <tr><td colSpan={4} className="dim" style={{ cursor: 'pointer' }} onClick={() => setShowAll((v) => !v)} title="instruments SignalMesh knows (its symbol table, DEFAULT_SYMBOLS or signals) but has no stored candles for — the reporter does not push them">
            {showAll ? '▾ hide' : '▸ show'} {unavailable.length} instrument{unavailable.length > 1 ? 's' : ''} without stored candles</td></tr>}
        </tbody>
      </table>
      <div className="note">{rule}</div>
    </div>
  );
}
