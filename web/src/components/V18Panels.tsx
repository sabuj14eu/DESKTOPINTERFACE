import { useState } from 'react';
import { V18_TABLES, loadTableState, saveTableState, type TableState, type V18Data } from '../v18';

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
        {err && <span className="bad" data-testid="v18-error">{err}</span>}
        {data && <span className={data.market === 'UNKNOWN' ? 'warn' : 'dim'} title="the market and whitelist are decided from this ticker by the Pine's own rules">
          {data.ticker} → {data.market}{data.symbol_allowed ? '' : ' · no fire (not whitelisted / unknown)'}</span>}
        {data && <span className="dim">through {data.through_bar_utc?.slice(0, 16).replace('T', ' ')} UTC · {data.fires.length} fires in {data.bars} bars</span>}
        {minimised.map((t) => <button key={t.id} onClick={() => set(t.id, 'open')} data-testid={`v18-restore-${t.id}`} title="restore this table">▣ {t.title}</button>)}
        <button onClick={() => all('folded')} title="fold every table to its header" data-testid="v18-fold-all">▸ fold all</button>
        <button onClick={() => all('open')} title="open every table" data-testid="v18-open-all">▾ open all</button>
        <button onClick={() => all('min')} title="minimise every table into this bar" data-testid="v18-min-all">– hide all</button>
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
      {info && data && <div className="v18-info" data-testid="v18-info-panel">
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
