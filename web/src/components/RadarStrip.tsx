// The Asset Radar row of the toolbar (radar-strip-v1, 17 Dec 2026). Shyam: "show on toolbar area because maybe i only see silver
// chart but dot asset move 10%". The platform makes the engine (early-move-v1, platform 5.289); the terminal draws the row and
// computes nothing. Its rules, kept here line by line:
//   a. Only what SignalMesh lists as attention is shown. QUIET is not on the row; "not measured" is a count, never quiet.
//   b. A radar that is not LIVE lists nothing — it prints SignalMesh's word (STALE, COLD …) and no asset.
//   c. No answer is not "nothing to watch": a failed read or a platform without the route reads ASSET RADAR: NO ANSWER, and the
//      last list is never kept on screen once a read has failed.
//   d. MOVING says the move is underway — it is not an early warning, and the hover text says so.
// In the full-screen chart the row would take height from the chart, so the same list sits INSIDE the tools row (`inline`,
// without the sliding changes). A click on an asset opens its chart. DISPLAY ONLY: attention, not a signal; nothing in the terminal reads it for a decision.
import { api } from '../api/client';
import type { RadarData, RadarRow } from '../api/types';
import { fmtHM, usePoll } from '../util';

export const RADAR_POLL_MS = 60000;
export const RADAR_NO_ANSWER = 'ASSET RADAR: NO ANSWER';
const MAX_CHIPS = 12;

const tone = (r: RadarRow) => (r.state === 'MOVING' ? 'moving' : r.state === 'BREAKOUT WATCH' ? 'breakout' : r.state === 'PREPARING' ? 'preparing' : 'early');
const arrow = (r: RadarRow) => (r.direction === 'UP' ? ' ▲' : r.direction === 'DOWN' ? ' ▼' : '');
const pct = (v: number | null) => (v == null ? '' : ` ${v > 0 ? '+' : ''}${v.toFixed(2)}%`);

function tip(r: RadarRow, d: RadarData, known: boolean): string {
  const lines = [`${r.symbol} — ${r.state}${r.n_on != null ? ` · ${r.n_on}/6 evidence on` : ''}`];
  if (r.state === 'MOVING') lines.push('The move is already underway — this is not an early warning.');
  lines.push(`Direction: ${r.direction ? `${r.direction} (${r.direction_note})` : r.direction_note || 'unconfirmed'}`);
  for (const e of r.evidence) lines.push(`${e.on === true ? '✓' : e.on === null ? '—' : '·'} ${e.label}: ${e.text}`);
  if (r.change_pct != null) lines.push(`Last 96 closed 15m bars: ${pct(r.change_pct).trim()}`);
  lines.push(`15m bar ${r.bar_ts ? fmtHM(r.bar_ts) + ' UTC' : 'no time'}${r.since ? ` · in this state since ${fmtHM(r.since)} UTC` : ''}${d.asked_at ? ` · read from SignalMesh ${fmtHM(d.asked_at)} UTC` : ''}`);
  lines.push(known ? 'Click to open its chart.' : 'Not in the terminal\'s instrument list — no chart to open.');
  lines.push('Display only — attention, not a signal. Thresholds are hand-set and not validated.');
  return lines.join('\n');
}

export function RadarStripView({ data, error, symbol, symbols, onSymbol, inline = false }: { data: RadarData | null; error: string; symbol: string; symbols: string[]; onSymbol: (s: string) => void; inline?: boolean }) {
  const Box = inline ? 'span' : 'div'; const cls = inline ? 'radar-inline' : 'bar-row radar';
  if (!error && (!data || data.state === 'OFF')) return null;                    // switched off (or not read yet): no row
  if (error || !data || data.state !== 'ANSWERED') {
    const why = error ? `the terminal could not read its own radar route: ${error}` : data?.why || 'no reason sent';
    return <Box className={cls} data-testid="radar-strip" data-state="NO_ANSWER"><span className="radar-head noanswer" title={why}>{RADAR_NO_ANSWER}</span></Box>;
  }
  if (data.radar_state !== 'LIVE') {
    return <Box className={cls} data-testid="radar-strip" data-state={data.radar_state ?? 'UNKNOWN'}>
      <span className="radar-head noanswer" title={data.why}>ASSET RADAR: {data.radar_state ?? 'UNKNOWN'} — nothing is listed</span></Box>;
  }
  const rows = data.rows.slice(0, MAX_CHIPS);
  const feed = data.feed.map((f) => `${f.ts ? fmtHM(f.ts) : '--:--'} ${f.symbol} ${f.from ?? '?'} → ${f.to ?? '?'}${f.summary ? ` (${f.summary})` : ''}`).join('   ◆   ');
  return (
    <Box className={cls} data-testid="radar-strip" data-state="LIVE" data-form={inline ? 'inline' : 'row'} role="group" aria-label="Asset Radar">
      <span className="radar-head" title={`${data.authority}\nSignalMesh rule ${data.platform_rule ?? 'not named'} · its radar computed ${data.platform_as_of ? fmtHM(data.platform_as_of) + ' UTC' : 'at no stated time'} · asked every ${Math.round(data.ask_every_s)} s`}>
        <b>ASSET RADAR</b> <span data-testid="radar-count">{data.rows.length} watching</span>{data.measured != null ? ` · ${data.measured} measured` : ''}{data.not_measured ? ` · ${data.not_measured} not measured` : ''}{data.left_out ? ` · ${data.left_out} unreadable` : ''}
      </span>
      {rows.map((r) => { const known = symbols.includes(r.symbol); return (
        <button key={r.symbol} className={`radar-chip ${tone(r)}${r.symbol === symbol ? ' on' : ''}`} data-testid="radar-chip" data-symbol={r.symbol} data-word={r.state}
          disabled={!known} onClick={() => onSymbol(r.symbol)} title={tip(r, data, known)}>
          <b>{r.symbol}</b>{arrow(r)} · {r.state}{pct(r.change_pct)}
        </button>); })}
      {data.rows.length > MAX_CHIPS && <span className="dim">+{data.rows.length - MAX_CHIPS} more</span>}
      {data.rows.length === 0 && <span className="dim" data-testid="radar-none">no asset shows early-move evidence</span>}
      {feed && !inline && <span className="radar-feed" data-testid="radar-feed" title={'The last state changes SignalMesh recorded, newest first.\n' + feed.split('   ◆   ').join('\n')}><span className="radar-feed-run">{feed}</span></span>}
    </Box>
  );
}

export default function RadarStrip({ symbol, symbols, onSymbol, inline = false }: { symbol: string; symbols: string[]; onSymbol: (s: string) => void; inline?: boolean }) {
  const { data, error } = usePoll<RadarData>(() => api.earlyMove(), RADAR_POLL_MS, []);
  return <RadarStripView data={data} error={error} symbol={symbol} symbols={symbols} onSymbol={onSymbol} inline={inline} />;
}
