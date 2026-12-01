import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { V1813, V18_TABLES, V18_TRUTH, loadTableState, saveTableState, type TableState, type V18Data, type V18EngineData, type V18Fire } from '../v18';

const num = (v: unknown) => (typeof v === 'number' ? String(v) : '—');

// One engine's fires on these bars, newest first. The title says WHICH engine: the two lists are never merged.
export function V18FireList({ testid, title, note, fires, empty }: { testid: string; title: string; note: string; fires: V18Fire[] | null; empty: string }) {
  const rows = fires ? [...fires].filter((f) => f.type === 'PULLBACK' || f.type === 'SMART_SCALP').reverse().slice(0, 15) : [];
  return (
    <div className="v18-firelist" data-testid={testid}>
      <div className="menu-title">{title}</div>
      <div className="dim">{note}</div>
      {rows.length === 0 ? <div className="dim" data-testid={`${testid}-empty`}>{empty}</div> : <table><tbody>
        <tr className="dim"><td>bar (UTC)</td><td>engine</td><td>side</td><td>entry</td><td>SL</td><td>TP1</td><td>grade</td><td>score</td></tr>
        {rows.map((f) => (
          <tr key={f.type + f.direction + f.bar_time}>
            <td className="mono">{new Date(f.bar_time * 1000).toISOString().slice(5, 16).replace('T', ' ')}</td>
            <td>{f.type === 'PULLBACK' ? 'PULLBACK' : 'SMART SCALP'}</td><td className={f.direction === 'BUY' ? 'good' : 'bad'}>{f.direction}</td>
            <td className="mono">{num(f.payload.entry)}</td><td className="mono">{num(f.payload.sl)}</td><td className="mono">{num(f.payload.tp1)}</td>
            <td>{String(f.payload.grade ?? '—')}</td><td>{f.type === 'SMART_SCALP' ? num(f.payload.score) : '—'}</td>
          </tr>))}
      </tbody></table>}
    </div>);
}

// The Pine's five tables, as the engine reports them for the last CLOSED bar, placed where the Pine's
// position inputs put them. Each can be FOLDED (header only) or MINIMISED (a chip in the dock); the
// choice is remembered in this browser only.
const POS: Record<string, React.CSSProperties> = {
  top_left: { top: 8, left: 8 }, top_center: { top: 8, left: '50%', transform: 'translateX(-50%)' }, top_right: { top: 8, right: 70 },
  middle_left: { top: '50%', left: 8, transform: 'translateY(-50%)' }, middle_center: { top: '50%', left: '50%', transform: 'translate(-50%,-50%)' },
  middle_right: { top: '50%', right: 70, transform: 'translateY(-50%)' },
  bottom_left: { bottom: 30, left: 8 }, bottom_center: { bottom: 30, left: '50%', transform: 'translateX(-50%)' }, bottom_right: { bottom: 30, right: 70 },
};

export default function V18Panels({ data, err }: { data: V18Data | null; err: string }) {
  const [st, setSt] = useState<TableState>(() => loadTableState());
  const [info, setInfo] = useState(false);
  // v18.12 (the Pine as it is) and v18.13 (corrected) side by side — the corrected engine is read only while this is open
  const [fires, setFires] = useState(false);
  const [fixed, setFixed] = useState<V18EngineData | null>(null);
  const [fixedErr, setFixedErr] = useState('');
  const key = data ? `${data.symbol}:${data.tf}:${data.through_bar}` : '';
  useEffect(() => {
    if (!fires || !data) return;
    let alive = true;
    api.v18Engine(data.symbol, data.tf, V1813).then((d) => { if (alive) { setFixed(d); setFixedErr(''); } })
      .catch((e) => { if (alive) { setFixed(null); setFixedErr(String((e as Error)?.message ?? e)); } });
    return () => { alive = false; };
  }, [fires, key]);   // eslint-disable-line react-hooks/exhaustive-deps
  const fixedOk = !!fixed && !!data && fixed.symbol === data.symbol && fixed.tf === data.tf;
  const set = (id: string, v: 'open' | 'folded' | 'min') => { const n = { ...st, [id]: v }; setSt(n); saveTableState(n); };
  // a table not yet touched starts FOLDED (header only)
  const all = (v: 'open' | 'folded' | 'min') => { const n: TableState = {}; V18_TABLES.forEach((t) => { n[t.id] = v; }); setSt(n); saveTableState(n); };
  const tables = data ? V18_TABLES.filter((t) => data.panels[t.id]) : [];
  const byPos = new Map<string, typeof tables>();
  for (const t of tables) {
    if (st[t.id] === 'min') continue;
    const pos = data!.panels[t.id]!.position;
    byPos.set(pos, [...(byPos.get(pos) ?? []), t]);
  }
  const minimised = tables.filter((t) => st[t.id] === 'min');
  return (
    <div className="v18-layer" data-testid="v18-layer">
      <div className="v18-dock">
        <b title={data?.wall}>v18.12</b>
        <span className="dim" data-testid="v18-engine" title="the tables and every drawing on the chart come from the v18.12 port — the Pine exactly as it is. The corrected engine (v18.13) is shown only in the fire lists, labelled.">tables + drawing: the Pine as it is</span>
        {err && <span className="bad" data-testid="v18-error">{err}</span>}
        {data && <span className={data.market === 'UNKNOWN' ? 'warn' : 'dim'} title="the market and whitelist are decided from this ticker by the Pine's own rules">
          {data.ticker} → {data.market}{data.symbol_allowed ? '' : ' · no fire (not whitelisted / unknown)'}</span>}
        {data && <span className="dim">through {data.through_bar_utc?.slice(0, 16).replace('T', ' ')} UTC · {data.fires.length} fires in {data.bars} bars</span>}
        {minimised.map((t) => <button key={t.id} onClick={() => set(t.id, 'open')} data-testid={`v18-restore-${t.id}`} title="restore this table">▣ {t.title}</button>)}
        <button onClick={() => all('folded')} title="fold every table to its header" data-testid="v18-fold-all">▸ fold all</button>
        <button onClick={() => all('open')} title="open every table" data-testid="v18-open-all">▾ open all</button>
        <button onClick={() => all('min')} title="minimise every table into this bar" data-testid="v18-min-all">– hide all</button>
        <button onClick={() => setFires((v) => !v)} className={fires ? 'on' : ''} title="the fires of v18.12 (the Pine as it is) and of v18.13 (corrected) on these bars, side by side" data-testid="v18-fires">⇄ fires v18.12 | v18.13</button>
        <button onClick={() => setInfo((v) => !v)} className={info ? 'on' : ''} title="data sources and where this can differ from TradingView" data-testid="v18-info">ⓘ data & parity</button>
      </div>
      {[...byPos.entries()].map(([pos, ts]) => (
        <div key={pos} className="v18-stack" style={POS[pos] ?? POS.top_right}>
          {ts.map((t) => {
            const folded = (st[t.id] ?? 'folded') === 'folded';      // first use: every table folded, so the chart stays readable
            const rows = data!.panels[t.id]!.rows;
            return (
              <div key={t.id} className={'v18-table' + (folded ? ' folded' : '')} data-testid={`v18-table-${t.id}`}>
                <div className="v18-thead">
                  <span>{t.title}</span>
                  <button onClick={() => set(t.id, folded ? 'open' : 'folded')} title={folded ? 'unfold' : 'fold to the header'} data-testid={`v18-fold-${t.id}`}>{folded ? '▸' : '▾'}</button>
                  <button onClick={() => set(t.id, 'min')} title="minimise into the v18 bar" data-testid={`v18-min-${t.id}`}>–</button>
                </div>
                {!folded && <table><tbody>{rows.map((r, i) => (
                  <tr key={i}>{r.map(([text, color, bg], k) => <td key={k} colSpan={t.id === 'scalp' && i === 0 ? 2 : undefined} style={{ color, background: bg ?? undefined }}>{text}</td>)}</tr>
                ))}</tbody></table>}
              </div>);
          })}
        </div>))}
      {fires && data && <div className="v18-info v18-fires" data-testid="v18-fires-panel">
        <div className="v18-firecols">
          <V18FireList testid="v18-fires-v1812" title="v18.12 — the Pine as it is" note={`engine ${data.engine} · ${data.ticker} → ${data.market}${data.symbol_allowed ? '' : ' · no fire (not whitelisted / unknown)'}`}
            fires={data.fires} empty="no fire on these bars" />
          <V18FireList testid="v18-fires-v1813" title="v18.13 — corrected (no TradingView twin)"
            note={fixedOk ? `engine ${fixed!.engine} · ${fixed!.ticker} → ${fixed!.market}${fixed!.symbol_allowed ? '' : ' · no fire (not whitelisted / unknown)'} · corrections: ${fixed!.fixes.join(', ')}` : fixedErr ? '' : 'loading…'}
            fires={fixedOk ? fixed!.fires : null} empty={fixedErr ? `not available: ${fixedErr}` : fixedOk ? 'no fire on these bars' : '…'} />
        </div>
        {fixedOk && <div className="dim" data-testid="v18-fires-diff">{Object.entries(fixed!.vs_v1812).map(([k, c]) =>
          `${k === 'PULLBACK' ? 'PULLBACK' : 'SMART SCALP'}: v18.12 ${c.base} · v18.13 ${c.other} · identical ${c.identical} · level changed ${c.changed_level} · another field changed ${c.changed_field} · removed ${c.removed} · added ${c.added}`).join('  |  ')}</div>}
        <ul data-testid="v18-fires-truth">{V18_TRUTH.map((t) => <li key={t}>{t}</li>)}</ul>
      </div>}
      {info && data && <div className="v18-info" data-testid="v18-info-panel">
        <div className="menu-title">What is and is not proven</div>
        <ul data-testid="v18-truth">{V18_TRUTH.map((t) => <li key={t}>{t}</li>)}</ul>
        <div className="menu-title">Where every series comes from</div>
        <table><tbody>{Object.entries(data.coverage).map(([role, c]) => (
          <tr key={role}><td className="mono">{c.symbol} {c.tf}</td><td className={c.state === 'OK' || c.state === 'LIVE' ? 'good' : /STALE|INVALID|NOT AVAILABLE/.test(c.state) ? 'bad' : 'warn'}>{c.state} · {c.bars} bars</td>
            <td className="dim">{c.pine}{c.note ? ` — ${c.note}` : ''}{c.error ? ` — ${c.error}` : ''}</td></tr>))}</tbody></table>
        <div className="menu-title" style={{ marginTop: 6 }}>Where this can differ from TradingView</div>
        <ul>{data.parity.map((p, i) => <li key={i}>{p}</li>)}</ul>
        <div className="dim">{data.source} · engine {data.engine} · calculated {data.calculated_at.slice(0, 19).replace('T', ' ')} UTC</div>
      </div>}
    </div>
  );
}
