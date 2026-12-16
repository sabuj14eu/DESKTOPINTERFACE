import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { V18Latest, V18LatestFire, V18LatestPopulation, V18Why, V18WhySide } from '../v18';
import { px } from '../util';
import SimpleTradeCard, { TOO_OLD, UNPROVEN, lifeOfStatus, sideOf, type PriceNow, type TradeLife } from './SimpleTradeCard';

// THE DECISION PANEL'S v18 CARD (Shyam, 2026-12-01: "pine alert signal [in the] decision window … if I not click v18
// indicator then is better"). It reads the fire RECORD the server-side recorder writes for every live instrument
// (GET /api/terminal/v18/latest) — the chart's v18 indicator does not have to be on. It shows, per ENGINE, the newest
// PULLBACK and SMART SCALP fire. v18.12 (the Pine as it is) and v18.13 (corrected) are two labelled blocks, never merged.
// It is information: no button here acts on a fire, and no order is sent anywhere.
export const V18_CARD_WALL = "Terminal's recalculated Pine fire — not a TradingView alert, not a SignalMesh or council decision, no order is sent.";

const age = (min: number) => (min < 90 ? `${Math.max(0, Math.round(min))} min ago` : min < 2880 ? `${(min / 60).toFixed(1)} h ago` : `${(min / 1440).toFixed(1)} d ago`);
const KIND: Record<string, string> = { PULLBACK: 'PULLBACK', SMART_SCALP: 'SMART SCALP' };

// THE SIMPLE CARD of a fire. What to do comes from what the record itself says, in this order: the recorder's market word
// (a market that is not live makes the idea old); the Forecast Journal's score-v1 word for this fire; else its age against the
// journal's own horizon for a v18 fire (48 bars of 15m = 12 hours, SignalMesh's signal lifetime). A SMART SCALP enters at its
// bar's close, a PULLBACK is a limit that waits (v18/service.py) — so without a journal row the first has started, the second waits.
export const V18_LIFE_MIN = 720;
export const NO_CURRENT_IDEA = 'NO CURRENT IDEA. Everything below is finished or too old — history, not a trade for now.';
/** Shown only when the fire record carries armed_and_fired_same_bar: true (PULLBACK, v18.12 / v18.13). */
export const V18_SAME_BAR = 'This signal was armed and fired on the same bar.';
export function fireLife(f: V18LatestFire, market: string): TradeLife {
  if (market !== 'LIVE') return { stage: 'no', why: `${TOO_OLD} The market data is not live (${market.replace(/_/g, ' ').toLowerCase()}), so this is the last fire recorded, not a current one.` };
  if (f.journal) return lifeOfStatus(f.journal.result, f.journal.finished);
  if (f.age_min > V18_LIFE_MIN) return { stage: 'no', why: `${TOO_OLD} It is ${(f.age_min / 60).toFixed(1)} hours old and a signal lives 12 hours.` };
  return { stage: f.type === 'SMART_SCALP' ? 'started' : 'wait' };
}
/** parity_proven is false for every engine today; the sentence says WHY in the engine's own terms */
export const fireUnproven = (b: Pick<V18LatestPopulation, 'tradingview_twin' | 'parity_proven'>, f: V18LatestFire) => (b.parity_proven ? null
  : `${UNPROVEN} ${b.tradingview_twin ? 'It is this terminal\'s copy of the TradingView indicator, and the copy has not been checked against TradingView\'s real signals.' : 'It comes from a corrected rule that no TradingView script runs, and it has not been tested on enough real trades.'}${f.mode === 'BACKFILL' ? ' It was also calculated afterwards from stored bars, not seen live.' : ''}`);

function Fire({ pop, kind, f, dec, b, now }: { pop: string; kind: string; f: V18LatestFire | null | undefined; dec: number; b: V18LatestPopulation; now?: PriceNow | null }) {
  const id = `v18card-${pop}-${kind}`;
  if (f === undefined) return null;
  if (f === null) return <div className="dim" data-testid={id}><b>{KIND[kind]}</b> — no fire recorded</div>;
  const j = f.journal;
  return (
    <div data-testid={id} style={{ marginTop: 3 }}>
      <div style={{ fontSize: 11 }}><b>{KIND[kind]}</b> <b className={f.direction === 'BUY' ? 'good' : 'bad'}>{f.direction}</b>
        <span> · grade {f.grade ?? '—'}{f.score != null ? ` · score ${f.score}` : ''}</span>
        <span className={`pill ${f.mode === 'LIVE' ? 'good' : 'muted'}`} style={{ float: 'right' }} title="LIVE = first recorded within 2 bars of its bar's close; BACKFILL = calculated later from stored bars. Never pooled.">{f.mode}</span></div>
      <SimpleTradeCard testid={`${id}-simple`} side={sideOf(f.direction)} entry={f.entry} stop={f.sl} targets={[f.tp1, f.tp2]} dec={dec} now={now} life={fireLife(f, b.market)} unproven={fireUnproven(b, f)} />
      <div className="stc-more">THE DETAILED ROWS</div>
      <div className="plan4">
        <div><span className="lab">ENTRY</span><span className="mono">{px(f.entry, dec)}</span></div><div><span className="lab">SL</span><span className="mono bad">{px(f.sl, dec)}</span></div>
        <div><span className="lab">TP1</span><span className="mono">{px(f.tp1, dec)}</span></div><div><span className="lab">TP2</span><span className="mono">{px(f.tp2, dec)}</span></div>
      </div>
      <div className="dim" style={{ fontSize: 10.5 }}>R:R {f.rr ?? '—'}{f.rr2 != null ? ` / ${f.rr2}` : ''} · {f.tf} bar {f.bar_time_utc.slice(0, 16).replace('T', ' ')} UTC · closed <b data-testid={`${id}-age`}>{age(f.age_min)}</b> · <span className="mono">{f.signal_id}</span></div>
      {f.armed_and_fired_same_bar === true && <div className="warn" style={{ fontSize: 10.5 }} data-testid={`${id}-samebar`}>{V18_SAME_BAR} The entry was set on that bar, and the low of that same bar (the high, for a SELL) had already reached it.</div>}
      <div className="dim" style={{ fontSize: 10.5 }} data-testid={`${id}-journal`} title="score-v1: what later CLOSED bars did to these levels, from the terminal's Forecast Journal">
        {j ? <>score-v1: <b className={/TP/.test(j.result) && !/SL/.test(j.result) ? 'good' : /^SL/.test(j.result) ? 'bad' : ''}>{j.result}</b>{j.r_multiple != null ? ` · ${j.r_multiple >= 0 ? '+' : ''}${j.r_multiple}R` : ''}{j.finished ? '' : ' · not finished'}</>
          : <>score-v1: not available — {f.journal_note}</>}</div>
    </div>);
}

function Block({ b, dec, recorderOff, now, short }: { b: V18LatestPopulation; dec: number; recorderOff: boolean; now?: PriceNow | null; short?: boolean }) {
  const none = Object.values(b.fires).every((f) => f === null);
  // NO CURRENT IDEA (8 Dec 2026): when every fire shown is finished or too old, say so ABOVE them. The top card is read as "now"
  // (Shyam, 8 Dec: a SMART SCALP of 1 Dec, finished, stood first for SILVER and read as "trading not refresh").
  const noCurrent = !none && Object.values(b.fires).every((f) => !f || fireLife(f, b.market).stage === 'no');
  // short: a finished or too-old fire is left out and counted in one line ("what expire should not show here")
  const hidden = short ? Object.keys(b.fires).filter((k) => { const f = b.fires[k]; return !!f && fireLife(f, b.market).stage === 'no'; }) : [];
  return (
    <div className="lane" data-testid={`v18card-${b.population}`} title={`engine ${b.engine}${b.fixes.length ? ` · corrections: ${b.fixes.join(', ')}` : ''}`}>
      <div className="lane-head"><b>{b.label}</b><span style={{ flex: 1 }} />
        <span className={b.market === 'LIVE' ? 'dim' : 'warn'} data-testid={`v18card-${b.population}-market`}>{b.market === 'LIVE' ? 'market live' : b.market === 'STALE' ? 'STALE MARKET' : b.market === 'UNKNOWN' ? (recorderOff ? 'recorder off' : 'no recorder pass yet') : b.market.replace(/_/g, ' ')}</span></div>
      {b.market !== 'LIVE' && b.market_note && <div className="warn" style={{ fontSize: 10.5 }}>{b.market_note}{none ? '' : ' — the fires below are the last ones recorded, not current'}</div>}
      {noCurrent && <div className="warn" style={{ fontSize: 11.5, fontWeight: 700, margin: '3px 0' }} data-testid={`v18card-${b.population}-nocurrent`}>{NO_CURRENT_IDEA}</div>}
      {Object.keys(b.fires).filter((k) => !hidden.includes(k)).map((k) => <Fire key={k} pop={b.population} kind={k} f={b.fires[k]} dec={dec} b={b} now={now} />)}
      {hidden.length > 0 && <div className="dim" style={{ fontSize: 10.5 }} data-testid={`v18card-${b.population}-hidden`}>{hidden.length} finished or old idea{hidden.length === 1 ? '' : 's'} not shown ({hidden.map((k) => KIND[k] ?? k).join(', ')}) — press "detail", or see the Forecast Journal</div>}
      <div className="dim" style={{ fontSize: 10 }}>{b.tradingview_twin ? 'parity with TradingView\'s real fires: NOT proven' : 'no TradingView twin — judged only on its own live record'} · recorded: {b.counts.LIVE ?? 0} LIVE, {b.counts.BACKFILL ?? 0} BACKFILL (all instruments)</div>
    </div>);
}

/** WHY WAIT, BUY OR SELL (15 Dec 2026, Shyam: "add a clear explanation of why every signal is WAIT, BUY or SELL").
 *  Every word and number is the adapter's (v18-explain-v1): the engine's own gate values on the last closed bar. Nothing is decided here. */
export function V18WhyBlock({ w }: { w: V18Why }) {
  if (w.state !== 'OK' || !w.smart_scalp || !w.pullback) {
    return <div className="lane" data-testid="v18-why" data-state={w.state}><div className="lane-head"><b>Why wait, buy or sell</b></div>
      <div className="warn" style={{ fontSize: 10.5 }}><b>NOT AVAILABLE</b> — {w.note || 'the explanation could not be calculated'}</div></div>;
  }
  const rows: [string, V18WhySide][] = [['SMART SCALP', w.smart_scalp.BUY], ['SMART SCALP', w.smart_scalp.SELL], ['PULLBACK', w.pullback.BUY], ['PULLBACK', w.pullback.SELL]];
  const mark = (ok: boolean | null) => (ok === true ? '✔' : ok === false ? '✘' : '?');
  return (
    <div className="lane" data-testid="v18-why" data-state="OK" data-word={w.word}>
      <div className="lane-head"><b>Why wait, buy or sell</b><span style={{ flex: 1 }} />
        <span className="dim" data-testid="v18-why-bar">{w.tf} bar {w.through_bar_utc ? w.through_bar_utc.slice(11, 16) + ' UTC' : 'time not stated'} · {w.engine}</span></div>
      {w.note && <div className="warn" style={{ fontSize: 10.5 }} data-testid="v18-why-note">{w.note}</div>}
      {rows.map(([kind, x]) => {
        const key = `${kind === 'PULLBACK' ? 'pb' : 'ss'}-${x.side}`;
        const failed = x.gates.filter((g) => g.ok === false);
        return (
          <details key={key} data-testid={`v18-why-${key}`} data-word={x.word} style={{ fontSize: 11, margin: '2px 0' }}>
            <summary><b>{kind} {x.side === 'BUY' ? '▲ BUY' : '▼ SELL'}</b> · <b className={x.word === 'FIRED' ? 'good' : 'warn'}>{x.word}</b>
              {x.score && <> · score {x.score.got ?? 'NOT AVAILABLE'} of {x.score.need} needed</>}
              {kind === 'PULLBACK' && x.state && <> · {x.state.toLowerCase()}</>}
              {x.word !== 'FIRED' && failed.length > 0 && <span className="dim"> · missing: {failed.map((g) => g.name).join(' · ')}</span>}</summary>
            <div className="dim" style={{ fontSize: 10.5, margin: '2px 0 2px 10px' }}>
              {x.gates.map((g) => <div key={g.name} data-ok={String(g.ok)}>{mark(g.ok)} {g.name}{g.ok === null ? ' — NOT AVAILABLE' : ''}{g.detail ? ` — ${g.detail}` : ''}</div>)}
              {x.score && <div style={{ marginTop: 2 }}>score parts: {x.score.parts.map((p) => `${p.name} ${p.got}/${p.of}${p.detail ? ` (${p.detail})` : ''}`).join(' · ')}</div>}
            </div>
          </details>);
      })}
      <div className="dim" style={{ fontSize: 10 }}>The engine's own values on that closed bar, in words. It adds no rule and sends nothing; press a line for every gate.</div>
    </div>);
}

export default function V18FiresCard({ symbol, decimals, now, short }: { symbol: string; decimals: number; now?: PriceNow | null; short?: boolean }) {
  const [d, setD] = useState<V18Latest | null>(null);
  const [err, setErr] = useState('');
  useEffect(() => {
    let alive = true;
    const load = () => api.v18Latest(symbol).then((x) => { if (alive) { setD(x); setErr(''); } }).catch((e) => { if (alive) setErr(String((e as Error)?.message ?? e)); });
    setD(null); load();
    const t = setInterval(load, 60000);          // the record changes when a bar closes: a slow poll is enough
    return () => { alive = false; clearInterval(t); };
  }, [symbol]);
  const ok = d && d.symbol === symbol ? d : null;
  const off = ok?.recorder.state !== 'RUNNING';
  return (
    <div className="card" data-testid="v18-card" style={{ borderStyle: 'dashed', borderColor: 'rgba(255,170,0,.6)' }}>
      <h4>v18 fires · {symbol} <span className="pill muted" style={{ float: 'right' }} title="calculated by this terminal from SignalMesh's closed bars; a record, an input to nothing">TERMINAL RECORD</span></h4>
      <div className="warn" style={{ fontSize: 10.5 }} data-testid="v18-card-wall">{V18_CARD_WALL}</div>
      {!ok && err && <div className="warn" data-testid="v18-card-state"><b>NOT READ</b> — the fire record could not be read ({err}). Nothing is said about the market.</div>}
      {!ok && !err && <div className="dim" data-testid="v18-card-state">reading the fire record…</div>}
      {ok && ok.recorder.state === 'NOT_CONFIGURED' && <div className="warn" data-testid="v18-card-state"><b>NOT RECORDED</b> — {ok.recorder.note}</div>}
      {ok && ok.recorder.state === 'OFF' && <div className="warn" data-testid="v18-card-state"><b>RECORDER OFF</b> — {ok.recorder.note}</div>}
      {ok && ok.recorder.state === 'RUNNING' && <div className="dim" style={{ fontSize: 10 }} data-testid="v18-card-state">recorder running · last pass {ok.recorder.last_pass_at ? ok.recorder.last_pass_at.slice(11, 19) + ' UTC' : 'not yet'} · the chart's v18 indicator does not have to be on</div>}
      {ok && ok.config_error && <div className="bad" style={{ fontSize: 10.5 }}>{ok.config_error}</div>}
      {ok && ok.populations.map((b) => <Block key={b.population} b={b} dec={decimals} recorderOff={!!off} now={now} short={short} />)}
      {ok && ok.why && <V18WhyBlock w={ok.why} />}
      <div className="dim" style={{ fontSize: 10, marginTop: 3 }}>Information only. Not the SignalMesh plan above, not a broker order; no button acts on it.</div>
    </div>);
}
