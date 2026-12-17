import { OVERNIGHT_ID, PATTERN_NOTE, PLAN_LEGEND, PLAN_LEVELS, STRATEGY_OF, WOLFE_GONE, fibPlanShown, type ElliottCount, type PatternData, type PatternId, type Pt } from '../patterns';
import { fmtTs, px } from '../util';
import SimpleTradeCard, { TOO_OLD, UNPROVEN, lifeOfStatus, sideOf, staleLife, unprovenFromJournal, type PriceNow } from './SimpleTradeCard';

// THE PATTERN STUDY TABLES — read-only, beside the chart, like an indicator's table. Every value comes
// from /studies (pattern-studies-v1); nothing is typed in and nothing is sent anywhere. The page records
// nothing: Wolfe and Elliott forecasts are recorded by the adapter's own recorder, whoever is looking.
const ts = (t?: number | null) => (t == null ? '—' : fmtTs(new Date(t * 1000).toISOString()));
const hyp = <span className="tag hyp">HYPOTHETICAL ANALYSIS LEVEL</span>;

export function PatternMethod({ data, onClose, finished = false }: { data: PatternData | null; onClose: () => void; finished?: boolean }) {
  return (
    <div className="modal-bg" onClick={onClose}>
      <div className="modal about" onClick={(e) => e.stopPropagation()} data-testid="st-method-panel">
        <div style={{ display: 'flex', alignItems: 'center' }}><h3 style={{ margin: 0 }}>Pattern studies — how they are calculated</h3><span style={{ flex: 1 }} /><button onClick={onClose}>✕</button></div>
        <p className="warn" style={{ fontSize: 12 }}>Display-only studies calculated by this terminal from SignalMesh's stored CLOSED candles of the chart's timeframe. They are not SignalMesh engine output. They produce no BUY / SELL signal, change no SignalMesh decision, entry, stop-loss, take-profit or statistic, and place no order. A CONFIRMED Wolfe wave, a VALID Elliott stage and the Fibonacci entry / SL / TP plan (fib-plan-v1) are recorded in the terminal's own Forecast Journal (append-only, scored from closed bars); a developing Wolfe, an unknown or alternative Elliott count, a Fibonacci plan whose entry had already passed, the Fibonacci extension levels themselves, anchored VWAP and the volume profile are context only and kept nowhere. Every entry, stop and target shown is a HYPOTHETICAL ANALYSIS LEVEL. Volume is MT5 tick volume (activity), not traded volume.</p>
        {/* moved here from the Indicators list (Shyam, 7 Dec 2026: "remove this and write method … save space for indicator list") */}
        <h4>On the chart</h4>
        <div className="kv wide">
          <span className="k">plan lines</span><span data-testid="plan-legend" title={PLAN_LEGEND}>study plans (hypothetical) — the same in every study:{' '}
            {PLAN_LEVELS.map((l) => <b key={l.name} style={{ color: l.hex, marginRight: 6 }} data-testid={`plan-level-${l.name.replace(/ /g, '-')}`}>┅ {l.name}</b>)}
            · the tag before a label names the study, in its own colour · dashed and thinner than SignalMesh's own Entry / SL / TP</span>
          <span className="k">finished plans</span><span data-testid="st-valid-note">{finished ? '"finished plans too" is ticked: finished plans are drawn faded' : 'valid only: a finished plan leaves the chart; it stays in the table and the Forecast Journal ("finished plans too" in the Indicators list draws them faded)'}</span>
          <span className="k">what they are</span><span data-testid="st-pattern-note">{PATTERN_NOTE}</span>
        </div>
        <h4>Method ({data?.method_version ?? 'pattern-studies-v1'})</h4>
        {data ? <div className="kv wide">{Object.entries(data.methodology).map(([k, v]) => <span key={k} style={{ display: 'contents' }}><span className="k">{k.replace(/_/g, ' ')}</span><span>{v}</span></span>)}</div>
          : <div className="dim">switch a pattern study on to load the method text</div>}
        {data && <><h4>Calculation on screen</h4><div className="kv wide">
          <span className="k">instrument</span><span>{data.symbol} · {data.tf}</span>
          <span className="k">closed bars used</span><span>{data.bars_used} · through bar close {fmtTs(data.through_close_utc)}</span>
          <span className="k">source</span><span>{data.source}</span>
          <span className="k">recorded</span><span>{data.recorded_note}</span>
          <span className="k">calculated</span><span>{fmtTs(data.calculated_at)}</span>
        </div></>}
      </div>
    </div>
  );
}

// THE SIMPLE CARD of a study (SimpleTradeCard): the plan the chart draws — the newest one not finished, else the newest of all,
// which then reads "Do nothing". The table under it keeps every plan and every technical word.
const newest = <T extends { done: boolean }>(xs: T[]): T | null => [...xs].reverse().find((x) => !x.done) ?? (xs.length ? xs[xs.length - 1] : null);
const MORE = <div className="stc-more">THE DETAILED ROWS</div>;
/** Said ABOVE a study's card when the plan it shows is over (Shyam, 17 Dec 2026: an old finished idea must not read as today's).
 *  The study is alive — it has read the closed bars up to the time printed, with its own freshness word — it just has no open plan. */
function NoOpen({ over, d, id }: { over: boolean; d: PatternData; id: string }) {
  if (!over) return null;
  return <div className="stc-old" data-testid={`${id}-noopen`}><b>NO OPEN PLAN NOW.</b> The plan below is the last one this study made, and it is over. The study has read the closed {d.tf} bars up to {fmtTs(d.through_close_utc)} (data {d.freshness?.state ?? 'UNKNOWN'}) and has made no newer plan.</div>;
}
/** the study's own "not proven" sentence, from the Forecast Journal counts of ITS module on this instrument and timeframe */
const unproven = (d: PatternData, module: string) => unprovenFromJournal((d.journal ?? []).filter((x) => x.module === module), (d.journal_timeframes ?? []).includes(d.tf));

function Count({ c, dec, title, now, fresh, unprovenText }: { c: ElliottCount; dec: number; title: string; now?: PriceNow | null; fresh?: string; unprovenText: string }) {
  const setup = !!c.setup && c.setup !== 'NONE';
  return (
    <div className={`scen ${c.dir === 1 ? 'bullish' : 'bearish'}`}>
      <div><b className={c.dir === 1 ? 'good' : 'bad'}>{title} · {c.direction}</b> · {c.text} {hyp}</div>
      {/* the count sends an invalidation price and two targets but NO entry price: the entry row says so, nothing is put in its place */}
      <SimpleTradeCard testid="stc-elliott" title={`Elliott wave · ${title.toLowerCase()}`} side={c.target_1 > c.invalidation ? 'BUY' : c.target_1 < c.invalidation ? 'SELL' : null} entry={null} stop={c.invalidation} targets={[c.target_1, c.target_2]} dec={dec} now={now}
        life={staleLife(fresh, setup ? { stage: 'wait' } : { stage: 'no', why: 'The study says there is no trade setup yet.' })} unproven={unprovenText} />
      {MORE}
      {c.count_status && <table className="grid sr" data-testid="st-elliott-status"><tbody>
        <tr><td>PIVOTS</td><td>{c.pivots_status}</td></tr>
        <tr><td>COUNT</td><td className={c.wave === 6 ? 'good' : 'warn'}><b>{c.count_status}</b></td></tr>
        <tr><td>TRADE SETUP</td><td className={c.setup && c.setup !== 'NONE' ? 'good' : 'warn'}><b>{c.setup_status}</b></td></tr>
      </tbody></table>}
      <table className="grid sr"><thead><tr><th>Invalidation</th><th>Target 1</th><th>Target 2</th><th>Ratios</th></tr></thead><tbody><tr className="mono">
        <td className="bad">{px(c.invalidation, dec)}</td><td>{px(c.target_1, dec)} <span className="dim">{c.target_1_name}</span></td><td>{px(c.target_2, dec)} <span className="dim">{c.target_2_name}</span></td>
        <td>{Object.entries(c.ratios).map(([k, v]) => `${k.replace(/_/g, ' ')} ${v}`).join(' · ')}</td></tr></tbody></table>
      <div className="dim">pivots: {c.points.map((p) => `${p.name}=${px(p.price, dec)}`).join('  ')} · {c.rules_met}</div>
    </div>
  );
}
function Record({ d, module }: { d: PatternData; module: string }) {
  const g = (d.journal ?? []).filter((x) => x.module === module);
  const tfOk = (d.journal_timeframes ?? []).includes(d.tf);
  if (!tfOk) return <div className="dim" data-testid={`st-record-${module}`}>RECORD: not recorded on {d.tf} — the journal records this study on {(d.journal_timeframes ?? []).join(', ')}</div>;
  return <div className="dim" data-testid={`st-record-${module}`}>RECORD (Forecast Journal, {d.symbol} {d.tf}): <b>{g.some((x) => x.finished >= 20) ? g.filter((x) => x.finished >= 20).map((x) => `${x.origin} TP1 ${x.tp1_rate_pct}% · avg ${x.r_avg ?? '—'} R (${x.sample})`).join(' · ') : 'CONFIDENCE UNKNOWN'}</b> — {g.length ? g.map((x) => `${x.origin}: ${x.finished} finished of ${x.recorded} recorded${x.r_avg != null ? `, avg ${x.r_avg} R over ${x.r_n}` : ''}`).join(' · ') + ' · under 20 is luck' : 'no forecast of this study recorded here yet'}</div>;
}
const pts = (q: Pt[], dec: number) => q.map((p) => `${p.name}: ${px(p.price, dec)}`).join('   ');

export default function PatternReport({ data, on, symbol, tf, now }: { data: PatternData | null; on: (id: PatternId) => boolean; symbol: string; tf: string; now?: PriceNow | null }) {
  const d = data && data.symbol === symbol && data.tf === tf ? data : null;
  if (!d) return <section data-testid="st-report"><h5>PATTERN STUDIES · {symbol}</h5><div className="dim">loading…</div></section>;
  if (d.state !== 'OK') return <section data-testid="st-report"><h5>PATTERN STUDIES · {symbol} · {tf}</h5><div className="warn" data-testid="st-state">NOT AVAILABLE — {d.note}</div></section>;
  const dec = d.decimals; const { fib, avwap, wolfe, elliott, vp } = d;
  const wp = wolfe?.pattern ?? null;
  const fresh = d.freshness?.state;
  const fx = fib?.plans?.length ? (fibPlanShown(fib.plans).plan ?? fib.plans[fib.plans.length - 1]) : null;
  return (
    <section data-testid="st-report">
      {d.freshness && d.freshness.state !== 'LIVE' && <div className="scen bearish" data-testid="st-stale"><b className="bad">DATA {d.freshness.state}</b> — the newest closed bar ended {fmtTs(d.through_close_utc)}{d.freshness.age_min != null ? ` (${Math.round(d.freshness.age_min)} min old, limit ${d.freshness.limit_min ?? '—'})` : ''}. Everything below is calculated from that bar: it is the last known picture, not a live market. No new setup is made or recorded until a new bar closes.</div>}
      <div className="dim">pattern studies · {symbol} {tf} · {d.bars_used} closed bars through {fmtTs(d.through_close_utc)} · Wolfe, Elliott and the Fibonacci plan are recorded in the Forecast Journal; anchored VWAP, the volume profile and the Fibonacci levels are context only</div>
      {on(OVERNIGHT_ID) && d.overnight && (() => { const o = d.overnight; return <div data-testid="st-onh-report">
        <h5>ONH / ONL — OVERNIGHT HIGH AND LOW <span className="dim">· {o.version} · session 16:00 to 09:30 New York · every time below is UTC</span></h5>
        {o.state !== 'OK' ? <div className="warn" data-testid="st-onh-state">NOT AVAILABLE — {o.note}</div> : <>
          <div data-testid="st-onh-session">Session {fmtTs(o.start_utc)} → {fmtTs(o.end_utc)} · <b className={o.complete ? 'good' : 'warn'}>{o.complete ? 'RANGE COMPLETE' : 'RANGE NOT COMPLETE — both levels are "so far"'}</b> · {o.bars} closed 15m bars, first {fmtTs(o.first_bar_utc)}, last closed {fmtTs(o.last_bar_close_utc)}</div>
          <table className="grid sr" data-testid="st-onh-table"><thead><tr><th>Level</th><th>Price</th><th>Made</th><th>Swept?</th></tr></thead><tbody>
            {o.levels.map((l) => <tr key={l.name} className="mono"><td><b>{l.name}</b> · overnight {l.name === 'ONH' ? 'high' : 'low'}</td><td>{px(l.level, dec)}</td><td>{fmtTs(l.time_utc)}</td>
              <td className={l.status === 'unswept' ? '' : l.status === 'forming' ? 'dim' : 'warn'}>{l.status === 'forming' ? 'not judged — the range is not complete' : l.status === 'unswept' ? 'NOT SWEPT' : `${l.status === 'swept' ? 'SWEPT by a wick' : 'BROKEN by a close'} — bar closed ${fmtTs(l.status_at_utc)}`}</td></tr>)}
          </tbody></table>
          <div className="dim">{o.note} · a level, not a signal: recorded nowhere, an input to nothing · US holidays are not known · the Asian high / low are a different study and keep their own name</div>
        </>}
      </div>; })()}
      {on('st-fib') && fib && <div data-testid="st-fib-report">
        <h5>FIBONACCI EXTENSION <span className="dim">· last three confirmed swings</span></h5>
        {fib.state !== 'OK' ? <div className="dim" data-testid="st-fib-state">NONE — {fib.note}</div> : <>
          <div><b className={fib.direction === 'UP' ? 'good' : 'bad'}>{fib.direction === 'UP' ? 'UPWARD targets' : 'DOWNWARD targets'}</b> · <b className={fib.status === 'INVALIDATED' ? 'bad' : ''}>{fib.status}</b> · A {px(fib.a!.price, dec)} → B {px(fib.b!.price, dec)} → C {px(fib.c!.price, dec)} · C retraced {fib.retrace_pct}% of A-B {hyp}</div>
          <table className="grid sr" data-testid="st-fib-levels"><thead><tr><th>Ratio</th><th>Level</th><th>State</th></tr></thead><tbody>
            {fib.levels!.map((l) => <tr key={l.ratio} className="mono"><td>{l.ratio}</td><td>{px(l.price, dec)}</td><td className={l.reached ? 'good' : fib.next_level?.ratio === l.ratio ? 'warn' : 'dim'}>{l.reached ? 'reached' : fib.next_level?.ratio === l.ratio ? 'next target' : 'open'}</td></tr>)}
          </tbody></table>
          <div className="dim">{fib.rule} at {px(fib.invalidation, dec)}{fib.invalidated_bar ? ` — happened on the bar of ${ts(fib.invalidated_bar)}` : ''} · C confirmed {ts(fib.confirmed_at)}</div>
        </>}
        {fib.plans && <div data-testid="st-fib-plan">
          <h5>FIBONACCI PLAN <span className="dim">· {fib.method_version} · made on the bar that confirms C · stop entry at B, SL at C, TP1 = the 1.0 extension, TP2 = the 1.618 extension · {fib.plan_note}</span></h5>
          {fib.plans.length === 0 ? <div className="dim" data-testid="st-fib-plan-state">NONE — no A-B-C with C between A and B was confirmed in the loaded bars, so there is no entry / SL / TP plan</div> : <>
            {fx && <NoOpen over={fx.done} d={d} id="stc-fib" />}
            {fx && <SimpleTradeCard testid="stc-fib" title={`Fibonacci plan · made ${ts(fx.made_bar)}`} side={sideOf(fx.side)} entry={fx.entry} stop={fx.sl} targets={[fx.tp1, fx.tp2]} dec={dec} now={now}
              life={staleLife(fresh, lifeOfStatus(fx.status, fx.done))} unproven={fx.passed || !fx.recordable ? `${UNPROVEN} This one is not recorded, so it will never be tested.` : unproven(d, 'fib-plan')} />}
            {MORE}
            <table className="grid sr" data-testid="st-fib-plan-table"><thead><tr><th>Made</th><th>Plan</th><th>Entry (B)</th><th>SL (C)</th><th>TP1 (1.0)</th><th>TP2 (1.618)</th><th>R:R</th><th>Expires</th><th>Status</th></tr></thead><tbody>
              {[...fib.plans].reverse().slice(0, 8).map((x) => <tr key={x.made_bar + x.side} className="mono" data-testid={x === fibPlanShown(fib.plans).plan ? 'st-fib-plan-shown' : undefined}>
                <td>{ts(x.made_bar)}</td><td className={x.side === 'LONG' ? 'good' : 'bad'}><b>{x.word}</b></td>
                <td>{px(x.entry, dec)}</td><td className="bad">{px(x.sl, dec)}</td><td>{px(x.tp1, dec)}</td><td>{px(x.tp2, dec)}</td><td>{x.rr1 ?? '—'} / {x.rr2 ?? '—'}</td><td>{ts(x.expires_time)}</td>
                <td className={x.done ? 'dim' : 'warn'}>{x.status}{!x.passed && !x.recordable ? ' · not recorded (its A-B-C starts at the first pivot of the loaded bars)' : ''}</td></tr>)}
            </tbody></table>
            <div className="dim">{fib.plans.length} plan(s) in the loaded bars, {fib.plans.filter((x) => x.passed).length} with the entry already passed when C was confirmed (shown, never recorded) · the entry must be reached within {fib.plan_horizon_bars} bars of the confirming bar · before the fill a close beyond C cancels the plan, after it a touch of C is the stop · status = the journal's own scorer (score-v1) on these bars · {hyp}</div>
          </>}
          <Record d={d} module="fib-plan" />
        </div>}
      </div>}
      {on('st-avwap') && avwap && <div data-testid="st-avwap-report">
        <h5>ANCHORED VWAP <span className="dim">· tick-volume weighted</span></h5>
        {avwap.state !== 'OK' ? <div className="dim" data-testid="st-avwap-state">{avwap.state.replace('_', ' ')} — {avwap.note}</div> : <>
          <table className="grid sr" data-testid="st-avwap-table"><thead><tr><th>Anchor</th><th>VWAP now</th><th>Band ±1σ</th><th>Price is</th><th>Anchored at</th></tr></thead><tbody>
            {avwap.anchors.map((a) => <tr key={a.id}><td>{a.name}</td><td className="mono"><b>{px(a.value, dec)}</b></td><td className="mono">{px(a.lower, dec)} – {px(a.upper, dec)}</td>
              <td className={a.side === 'ABOVE' ? 'good' : a.side === 'BELOW' ? 'bad' : ''}>{a.side} by {px(Math.abs(a.distance), dec)}{a.distance_atr != null ? ` (${Math.abs(a.distance_atr)} ATR)` : ''}</td><td className="dim">{ts(a.anchor_time)} · {a.bars} bars</td></tr>)}
          </tbody></table>
          <div className="dim">{avwap.reading} · {avwap.volume_kind}</div>
        </>}
      </div>}
      {on('st-wolfe') && wolfe && <div data-testid="st-wolfe-report">
        <h5>WOLFE WAVE <span className="dim">· 5 alternating pivots in a wedge</span></h5>
        {wp ? <div className={`scen ${wp.side === 'LONG' ? 'bullish' : 'bearish'}`} data-testid="st-wolfe-pattern">
          <div><b className={wp.side === 'LONG' ? 'good' : 'bad'}>{wp.direction} · {wp.side}</b> · CONFIRMED 5 points · <b>{wp.status}</b> {hyp}</div>
          <NoOpen over={wp.done} d={d} id="stc-wolfe" />
          <SimpleTradeCard testid="stc-wolfe" title={`Wolfe wave · made ${ts(wp.made_bar)}`} side={sideOf(wp.side)} entry={wp.entry} stop={wp.sl} targets={[wp.tp1, wp.tp2]} dec={dec} now={now}
            life={staleLife(fresh, wp.entry_in_order === false ? { stage: 'no', why: `${TOO_OLD} The price was already past the target or the stop when the pattern was confirmed.` } : lifeOfStatus(wp.status, wp.done))}
            unproven={wp.entry_in_order === false ? `${UNPROVEN} This one is not recorded, so it will never be tested.` : unproven(d, 'wolfe-wave')} />
          {MORE}
          <table className="grid sr"><thead><tr><th>Entry</th><th>SL</th><th>TP1</th><th>TP2 (EPA side)</th><th>R:R</th><th>Expires</th></tr></thead><tbody><tr className="mono">
            <td>{px(wp.entry, dec)}</td><td className="bad">{px(wp.sl, dec)}</td><td>{px(wp.tp1, dec)}</td><td>{px(wp.tp2, dec)}</td><td>{wp.rr1 ?? '—'} / {wp.rr2 ?? '—'}</td><td>{ts(wp.expires_time)} (ESTIMATE)</td></tr></tbody></table>
          <div className="dim">{pts(wp.points, dec)} · point-5 zone {px(wp.zone_5[0], dec)} – {px(wp.zone_5[1], dec)} · EPA {px(wp.epa, dec)} · made on the bar of {ts(wp.made_bar)}{wp.lag_bars != null ? ` — ${wp.lag_bars} bars after point 5 (a pivot is confirmed that late; the entry is that bar's close)` : ''}</div>
          {wp.entry_in_order === false && <div className="warn" data-testid="st-wolfe-gone">{WOLFE_GONE}</div>}
        </div> : wolfe.developing ? <div className="scen" style={{ borderColor: '#c084fc' }} data-testid="st-wolfe-developing">
          <div><b>{wolfe.developing.direction}</b> · <b className="warn">{wolfe.developing.status}</b></div>
          <div className="dim">{pts(wolfe.developing.points, dec)} · line 1-3 is now at {px(wolfe.developing.line_13_now, dec)} · waiting for {wolfe.developing.waiting_for}: {px(wolfe.developing.point_5_limit, dec)}. No entry, stop or target until point 5 is confirmed.</div>
        </div> : <div className="dim" data-testid="st-wolfe-state">NONE — {wolfe.note}</div>}
        <Record d={d} module="wolfe-wave" />
        {wolfe.last_finished && <div className="dim">last finished: {wolfe.last_finished.direction} made {ts(wolfe.last_finished.made_bar)} → {wolfe.last_finished.status} on {ts(wolfe.last_finished.status_bar)} · {wolfe.log.length} pattern(s) in the loaded bars</div>}
      </div>}
      {on('st-elliott') && elliott && <div data-testid="st-elliott-report">
        <h5>ELLIOTT WAVE <span className="dim">· impulse count on confirmed pivots</span></h5>
        {elliott.count ? <>
          <Count c={elliott.count} dec={dec} title="MAIN COUNT" now={now} fresh={fresh} unprovenText={unproven(d, 'elliott-wave')} />
          {elliott.abc.length ? <div className="dim">correction so far: {pts(elliott.abc, dec)}</div> : null}
          {elliott.alternative ? <Count c={elliott.alternative} dec={dec} title="ALTERNATIVE" now={now} fresh={fresh} unprovenText={`${UNPROVEN} An alternative count is context only: it is recorded nowhere, so it will never be tested.`} /> : <div className="dim">alternative count: NONE — {elliott.note}</div>}
        </> : <div className="warn" data-testid="st-elliott-state">UNKNOWN — {elliott.note}</div>}
        <Record d={d} module="elliott-wave" />
      </div>}
      {on('st-swing') && d.swing && <div data-testid="st-swing-report">
        <h5>SWING SETUPS <span className="dim">· {d.swing.method_version} · candle pattern on a confirmed swing · made on the bar that confirms the swing (5 bars after it), never on the swing bar</span></h5>
        {d.swing.state !== 'OK' ? <div className="dim" data-testid="st-swing-state">{d.swing.state} — {d.swing.note}</div> : <>
          {(() => { const x = newest(d.swing!.setups); return x ? <><NoOpen over={x.done} d={d} id="stc-swing" /><SimpleTradeCard testid="stc-swing" title={`Swing setup · made ${ts(x.made_bar)}`} side={sideOf(x.signal_word)} entry={x.entry} stop={x.sl} targets={[x.tp1, x.tp2]} dec={dec} now={now}
            life={staleLife(fresh, lifeOfStatus(x.status, x.done))} unproven={unproven(d, 'swing-setup')} /></> : null; })()}
          {MORE}
          <table className="grid sr" data-testid="st-swing-table"><thead><tr><th>Confirmed</th><th>Setup</th><th>Entry</th><th>SL</th><th>TP1 (1R)</th><th>TP2</th><th>Status</th></tr></thead><tbody>
            {[...d.swing.setups].reverse().slice(0, 8).map((x) => <tr key={x.made_bar + x.side} className="mono">
              <td>{ts(x.made_bar)}</td>
              <td className={x.side === 'LONG' ? 'good' : 'bad'}><b>{x.signal_word}</b> at {x.swing} · {x.pattern}{x.with_structure ? '' : <span className="warn"> · against the structure</span>}</td>
              <td>{px(x.entry, dec)}</td><td className="bad">{px(x.sl, dec)}</td><td>{px(x.tp1, dec)}</td><td>{px(x.tp2, dec)} <span className="dim">{x.tp2_rule}</span></td>
              <td className={x.done ? 'dim' : 'warn'}>{x.status}</td></tr>)}
          </tbody></table>
          <div className="dim">{d.swing.setups.length} setup(s) in the loaded bars · status on screen = the journal's own scorer (score-v1) on these bars · {hyp}</div>
        </>}
        <Record d={d} module="swing-setup" />
      </div>}
      {on('st-zigzag') && d.zigzag && <div data-testid="st-zigzag-report">
        <h5>ZIGZAG <span className="dim">· {d.zigzag.method_version} · pivots on a {d.zigzag.params?.reversal_atr} ATR reversal, each known only from its confirming bar (+n = bars later) · the last leg is unconfirmed</span></h5>
        {d.zigzag.state !== 'OK' ? <div className="dim" data-testid="st-zigzag-state">{d.zigzag.state} — {d.zigzag.note}</div> : <>
          <div>structure: <b>{d.zigzag.structure ?? 'UNKNOWN'}</b> · last pivots: <span className="mono">{d.zigzag.pivots.slice(-6).map((p) => `${p.label} ${px(p.price, dec)} (+${p.lag_bars})`).join('  ')}</span></div>
          {(() => { const x = newest(d.zigzag!.plans); return x ? <><NoOpen over={x.done} d={d} id="stc-zigzag" /><SimpleTradeCard testid="stc-zigzag" title={`ZigZag pullback · made ${ts(x.made_bar)}`} side={sideOf(x.side)} entry={[x.zone_low, x.zone_high]} stop={x.sl} targets={[x.tp1, x.tp2]} dec={dec} now={now}
            life={staleLife(fresh, lifeOfStatus(x.status, x.done))} unproven={unproven(d, 'zigzag-pullback')} /></> : null; })()}
          {MORE}
          <table className="grid sr" data-testid="st-zigzag-table"><thead><tr><th>Made</th><th>Plan (best entry = pullback)</th><th>Entry zone</th><th>SL</th><th>TP1</th><th>TP2</th><th>Status</th></tr></thead><tbody>
            {[...d.zigzag.plans].reverse().slice(0, 8).map((x) => <tr key={x.made_bar + x.side} className="mono">
              <td>{ts(x.made_bar)}</td><td className={x.side === 'LONG' ? 'good' : 'bad'}><b>{x.word}</b> after {x.after}</td>
              <td>{px(x.zone_low, dec)} – {px(x.zone_high, dec)}</td><td className="bad">{px(x.sl, dec)}</td><td>{px(x.tp1, dec)}</td><td>{px(x.tp2, dec)}</td>
              <td className={x.done ? 'dim' : 'warn'}>{x.status}</td></tr>)}
          </tbody></table>
          <div className="dim">a plan is made only with the structure (HH from a HL → buy the pullback; LL from a LH → sell the pullback) and waits for the 50–61.8% zone instead of chasing · status = the journal's scorer on these bars · {hyp}</div>
        </>}
        <Record d={d} module="zigzag-pullback" />
      </div>}
      {(Object.entries(STRATEGY_OF) as [PatternId, string][]).filter(([pid]) => on(pid)).map(([pid, sid]) => { const sd = d.strategies?.[sid]; return sd ? <div key={pid} data-testid={`${pid}-report`}>
        <h5>{sd.title.toUpperCase()} <span className="dim">· {sd.method_version} · {sd.rule}</span></h5>
        <div className="dim">differs from the text: {sd.deviations} · {sd.indicators}</div>
        {sd.days?.length ? <div className="dim" data-testid={`${pid}-days`}>{sd.days_label ?? 'each New York session, from the stored bars only'}: {sd.days.map((x) => <div key={x.day} className="mono">{x.day.slice(5)} · {x.result}</div>)}</div> : null}
        {sd.state !== 'OK' ? <div className="dim" data-testid={`${pid}-state`}>{sd.state} — {sd.note}</div> : <>
          {(() => { const x = newest(sd.plans); return x ? <><NoOpen over={x.done} d={d} id={`stc-${pid}`} /><SimpleTradeCard testid={`stc-${pid}`} title={`${sd.title} · made ${ts(x.made_bar)}`} side={sideOf(x.side)} entry={[x.zone_low, x.zone_high]} stop={x.sl} targets={[x.tp1, x.tp2]} dec={dec} now={now}
            life={staleLife(fresh, lifeOfStatus(x.status, x.done))} unproven={x.recordable === false ? `${UNPROVEN} This one is not recorded, so it will never be tested.` : unproven(d, sd.module)} /></> : null; })()}
          {MORE}
          <table className="grid sr" data-testid={`${pid}-table`}><thead><tr><th>Made</th><th>Setup</th><th>Entry</th><th>SL</th><th>TP1</th><th>TP2</th><th>Status</th></tr></thead><tbody>
            {[...sd.plans].reverse().slice(0, 8).map((x) => <tr key={x.made_bar + x.side} className="mono">
              <td>{ts(x.made_bar)}</td><td className={x.side === 'LONG' ? 'good' : 'bad'}><b>{x.word}</b></td>
              <td>{x.zone_low === x.zone_high ? px(x.zone_low, dec) : `${px(x.zone_low, dec)} – ${px(x.zone_high, dec)}`}</td><td className="bad">{px(x.sl, dec)}</td><td>{px(x.tp1, dec)}</td><td>{px(x.tp2, dec)}</td>
              <td className={x.done ? 'dim' : 'warn'}>{x.status}</td></tr>)}
          </tbody></table>
          <div className="dim">status = the journal's scorer on these bars (it scores the levels, not the text's 50% close / breakeven) · {hyp}</div>
        </>}
        <Record d={d} module={sd.module} />
      </div> : null; })}
      {on('st-vp') && vp && <div data-testid="st-vp-report">
        <h5>VOLUME PROFILE <span className="dim">· TICK-VOLUME ACTIVITY, not traded volume</span></h5>
        {vp.state !== 'OK' ? <div className="dim" data-testid="st-vp-state">NOT AVAILABLE — {vp.note}</div> : <>
          <table className="grid sr" data-testid="st-vp-table"><tbody>
            <tr><td>POC (busiest price)</td><td className="mono" style={{ color: '#fb923c' }}><b>{px(vp.poc, dec)}</b></td><td className="dim">{vp.bars} bars · {ts(vp.from_time)} → {ts(vp.to_time)}</td></tr>
            <tr><td>VALUE AREA HIGH</td><td className="mono">{px(vp.vah, dec)}</td><td className="dim" rowSpan={2}>{vp.value_area_pct}% of the activity is between them</td></tr>
            <tr><td>VALUE AREA LOW</td><td className="mono">{px(vp.val, dec)}</td></tr>
            <tr><td>PRICE IS</td><td colSpan={2}><b>{vp.position}</b> <span className="dim">— {vp.reading}</span></td></tr>
            <tr><td>HIGH ACTIVITY NODES</td><td colSpan={2} className="mono">{vp.hvn?.length ? vp.hvn.map((v) => px(v, dec)).join(' · ') : '—'}</td></tr>
            <tr><td>LOW ACTIVITY NODES</td><td colSpan={2} className="mono">{vp.lvn?.length ? vp.lvn.map((v) => px(v, dec)).join(' · ') : '—'}</td></tr>
          </tbody></table>
        </>}
      </div>}
    </section>
  );
}
