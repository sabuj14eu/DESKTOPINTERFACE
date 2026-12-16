import { useCallback, useEffect, useRef, useState } from 'react';
import { ai, AIError, KEY_LONG, newThread, QUICK, withEvidence, type AIEvidenceAnswer } from '../ai';
import type { AIModel, AIModels, AIPlan, AIScorecard, AITurn, ChartState, EvidenceForAI } from '../ai';
import { fmtTs, px } from '../util';
import SimpleTradeCard, { UNPROVEN, plainStatus, sideOf } from './SimpleTradeCard';

// ASK AI — chat about the chart on screen, with the user's own model (added here, stored by SignalMesh).
// THE AI READS AND EXPLAINS. IT NEVER TRADES: there is no button here that places, stages or copies an order.

type View = 'chat' | 'models' | 'score';
const THREAD_KEY = 'smt_ai_thread', MODEL_KEY = 'smt_ai_model';
const load = (k: string) => { try { return localStorage.getItem(k) || ''; } catch { return ''; } };
const save = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* private window */ } };
const msg = (e: unknown) => (e instanceof AIError || e instanceof Error ? e.message : String(e));

/** evidence: the Terminal's Evidence Report for the instrument on screen, read when a question is sent (null = it could not be read) */
interface Props { symbol: string; tf: string; decimals: number; chart: () => ChartState; evidence?: () => Promise<EvidenceForAI | null> }
type Sent = { levels: number; chars: number; cut: number } | 'NOT_READ';

export default function AIPanel({ symbol, tf, decimals, chart, evidence }: Props) {
  const [view, setView] = useState<View>('chat');
  const [models, setModels] = useState<AIModels | null>(null);
  const [err, setErr] = useState('');
  const refresh = useCallback(() => ai.models().then((m) => { setModels(m); setErr(''); }).catch((e) => setErr(msg(e))), []);
  useEffect(() => { refresh(); }, [refresh]);
  const usable = (models?.models ?? []).filter((m) => m.enabled && m.key_stored);
  return (
    <div className="panel ai" data-testid="ai-panel">
      <div className="ai-head">
        {(['chat', 'models', 'score'] as View[]).map((v) => (
          <button key={v} className={v === view ? 'on' : ''} onClick={() => setView(v)} data-testid={`ai-view-${v}`}>{v === 'chat' ? 'Chat' : v === 'models' ? 'Models' : 'Scorecard'}</button>))}
      </div>
      <div className="ai-rule">AI opinion — not a signal. It reads and explains; it never trades. Nothing here can place an order.</div>
      {err && <div className="note bad" data-testid="ai-error">{err}</div>}
      {view === 'chat' && <Chat models={usable} all={models} symbol={symbol} tf={tf} decimals={decimals} chart={chart} evidence={evidence} onModels={() => setView('models')} />}
      {view === 'models' && <Models data={models} onChange={refresh} />}
      {view === 'score' && <Score decimals={decimals} />}
    </div>
  );
}

function Chat({ models, all, symbol, tf, decimals, chart, evidence, onModels }: { models: AIModel[]; all: AIModels | null; symbol: string; tf: string; decimals: number; chart: () => ChartState; evidence?: () => Promise<EvidenceForAI | null>; onModels: () => void }) {
  const [thread, setThread] = useState(() => load(THREAD_KEY) || newThread());
  const [modelId, setModelId] = useState<number>(() => Number(load(MODEL_KEY)) || 0);
  const [turns, setTurns] = useState<AITurn[]>([]);
  const [q, setQ] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [sent, setSent] = useState<Record<number, Sent>>({});      // what of the Evidence Report went with each question of this sitting
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { save(THREAD_KEY, thread); ai.history(thread).then((h) => setTurns(h.turns)).catch(() => setTurns([])); }, [thread]);
  useEffect(() => { if (models.length && !models.some((m) => m.id === modelId)) setModelId(models[0].id); }, [models, modelId]);
  useEffect(() => { if (modelId) save(MODEL_KEY, String(modelId)); }, [modelId]);
  useEffect(() => { end.current?.scrollIntoView?.({ block: 'end' }); }, [turns.length, busy]);
  if (!all) return null;                       // the models could not be read: the panel's own error line says why
  if (!models.length) {
    return <div className="note" data-testid="ai-no-model">No model yet. <a onClick={onModels}>Add one in Models</a> — a provider, a model name and your API key from that provider's site.</div>;
  }
  const send = async (text: string) => {
    const question = text.trim();
    if (!question || !modelId || busy) return;
    setBusy(true); setErr('');
    try {
      // the Evidence Report goes with the question: its levels (SignalMesh reads those today) and its text (read from the platform build that says so)
      const ev = evidence ? await evidence().catch(() => null) : null;
      const w = withEvidence(chart(), ev);
      const t = await ai.ask({ model_id: modelId, question, symbol, tf, thread_id: thread, chart: w.chart });
      if (evidence) setSent((s) => ({ ...s, [t.id]: ev ? { levels: w.levelsAdded, chars: w.chars, cut: w.cut } : 'NOT_READ' }));
      setTurns((x) => [...x, t]); setQ('');
    } catch (e) { setErr(msg(e)); } finally { setBusy(false); }
  };
  return (
    <div className="ai-chat">
      <div className="ai-bar">
        <select value={modelId} onChange={(e) => setModelId(Number(e.target.value))} data-testid="ai-model" aria-label="Model">
          {models.map((m) => <option key={m.id} value={m.id}>{m.label} · {m.provider}</option>)}
        </select>
        <span className="dim">{symbol} · {tf}</span>
        <span style={{ flex: 1 }} />
        <button onClick={() => { setThread(newThread()); setTurns([]); }} title="start a new conversation (the old one stays stored)">New chat</button>
      </div>
      <div className="ai-turns" data-testid="ai-turns">
        {!turns.length && <div className="note dim">Ask about the chart on screen. It is read from SignalMesh's own closed candles, levels, bias and news — no picture needed.</div>}
        {turns.map((t) => <Turn key={t.id} t={t} decimals={decimals} sent={sent[t.id]} />)}
        {busy && <div className="note dim" data-testid="ai-busy">reading {symbol} {tf} and asking the model…</div>}
        <div ref={end} />
      </div>
      {err && <div className="note bad" data-testid="ai-ask-error">{err}</div>}
      <div className="ai-quick">{QUICK.map((s) => <button key={s} disabled={busy} onClick={() => send(s)}>{s}</button>)}</div>
      <div className="ai-input">
        <textarea value={q} onChange={(e) => setQ(e.target.value)} rows={2} maxLength={4000} placeholder={`Ask about ${symbol} ${tf}… (Enter sends, Shift+Enter new line)`}
          onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(q); } }} data-testid="ai-question" aria-label="Question" />
        <button className="on" disabled={busy || !q.trim()} onClick={() => send(q)} data-testid="ai-send">Send</button>
      </div>
    </div>
  );
}

/** What became of the Evidence Report that went with a question. Every word about the model is SignalMesh's own answer on the turn:
 *  "read by the model" only when it says read; NOT read with its reason when it says so; and when it says nothing at all
 *  (an older platform build) the text counts as NOT read. Never "the AI read the report" on the Terminal's own word. */
function EvidenceLine({ e, sent }: { e?: AIEvidenceAnswer | null; sent?: Sent }) {
  if (!e && !sent) return null;
  const levels = sent && sent !== 'NOT_READ' ? <> {sent.levels} of its levels went with the question.{sent.cut ? <span className="warn"> The text was cut to fit: {sent.cut} line(s) left out, and the text says so.</span> : null}</> : null;
  return (
    <div className="dim" style={{ fontSize: 10.5 }} data-testid="ai-evidence" data-read={String(!!e?.read)} data-state={e?.state ?? ''}>
      {e?.read
        ? <>Evidence Report: read by the model{e.chars ? ` (${e.chars} characters${e.truncated ? `, cut from ${e.sent_chars ?? 'a longer text'}` : ''})` : ''}
            {e.state === 'LIVE' ? <> · {e.age_min != null ? `${e.age_min} min old` : 'fresh'}</>
              : e.state ? <span className="warn"> · given to the model as {e.state}{e.age_min != null ? ` (${e.age_min} min old)` : ''}{e.why ? ` — ${e.why}` : ''}</span> : null}.{levels}</>
        : e
          ? <>Evidence Report: <span className="warn">NOT read by the model</span> — {e.why || 'SignalMesh gave no reason'}.{levels}</>
          : sent === 'NOT_READ'
            ? <span className="warn">Evidence Report: NOT SENT — it could not be read for this question.</span>
            : <>Evidence Report:{levels} Its text was sent too, but SignalMesh did not say whether a model read it (an older platform build) — <span className="warn">count the text as NOT read</span>.</>}
    </div>);
}

function Turn({ t, decimals, sent }: { t: AITurn; decimals: number; sent?: Sent }) {
  return (
    <div className="ai-turn" data-testid="ai-turn">
      <div className="ai-q"><b>You</b> <span className="dim">{t.symbol} {t.tf} · {fmtTs(t.created_at)}</span><div>{t.question}</div></div>
      {t.status === 'OK'
        ? <div className="ai-a"><div className="ai-meta"><span className="tag">{t.label}</span> {t.model} · data as of {fmtTs(t.data_as_of)}
            {t.plan_allowed === false && <span className="warn"> · no plan possible: {t.plan_refused_because.join('; ')}</span>}</div>
            <div className="ai-text">{t.answer}</div>
            <EvidenceLine e={t.terminal_evidence} sent={sent} />
            {t.plan && <PlanCard p={t.plan} decimals={decimals} />}</div>
        : <><div className="note bad">{t.status}: {t.error}</div><EvidenceLine e={t.terminal_evidence} sent={sent} /></>}
    </div>
  );
}

const OUTCOME_TONE: Record<string, string> = { TP1: 'good', SL: 'bad', NO_FILL: 'dim', EXPIRED: 'dim', DATA_HOLE: 'warn', OPEN: 'accent', WAITING: 'muted' };

export function PlanCard({ p, decimals }: { p: AIPlan; decimals: number }) {
  const ok = p.verdict === 'ACCEPTED';
  return (
    <div className={`ai-plan ${ok ? '' : 'refused'}`} data-testid="ai-plan">
      <div><span className="tag">{p.label}</span> <b className={p.side === 'BUY' ? 'good' : p.side === 'SELL' ? 'bad' : ''}>{p.side}</b> {p.symbol}</div>
      {/* the AI's plan row carries no price now; "not validated" is SignalMesh's own label for it. WAITING / OPEN are SignalMesh's
          words and their exact meaning is not defined in this repository, so the card gives no instruction from them */}
      <SimpleTradeCard testid="stc-ai" side={sideOf(p.side)} entry={p.entry} stop={p.sl} targets={p.tp2 != null ? [p.tp1, p.tp2] : [p.tp1]} dec={decimals}
        life={!ok ? { stage: 'no', why: p.verdict === 'REFUSED_STALE' ? 'This plan was refused: it was built on data that is not live.' : 'This plan is not valid.' }
          : p.outcome === 'WAITING' || p.outcome === 'OPEN' ? { stage: 'no', why: `This card cannot say whether the idea has started: SignalMesh's record only says "${p.outcome.toLowerCase()}".` }
          : { stage: 'no', why: p.outcome === 'EXPIRED' || p.outcome === 'NO_FILL' ? `This idea is too old. Its record says: ${p.outcome.replace('_', ' ').toLowerCase()}.` : `This idea is finished. Its record says: ${plainStatus(p.outcome.replace('_', ' '))}.` }}
        unproven={/not validated|unproven|not proven/i.test(p.label) ? `${UNPROVEN} It was written by an AI model and is not validated.` : null} />
      <div className="stc-more">THE DETAILED ROWS</div>
      <div className="mono">entry {px(p.entry, decimals)} · SL {px(p.sl, decimals)} · TP1 {px(p.tp1, decimals)}{p.tp2 != null ? ` · TP2 ${px(p.tp2, decimals)}` : ''}</div>
      <div>{ok
        ? <>recorded · scored on closed candles: <b className={OUTCOME_TONE[p.outcome] ?? ''}>{p.outcome}</b>{p.r != null ? ` (${p.r > 0 ? '+' : ''}${p.r}R)` : ''}</>
        : <span className="warn">{p.verdict === 'REFUSED_STALE' ? 'REFUSED — built on data that is not live; not scored' : 'INVALID — not scored'}: {p.verdict_reason}</span>}</div>
    </div>
  );
}

function Models({ data, onChange }: { data: AIModels | null; onChange: () => void }) {
  const [f, setF] = useState({ provider: 'anthropic', model: '', api_key: '', label: '', base_url: '', daily_limit: 50 });
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState('');
  const prov = data?.providers.find((p) => p.provider === f.provider);
  const act = async (fn: () => Promise<unknown>, done: string) => {
    setBusy(true); setNote('');
    try { await fn(); setNote(done); onChange(); } catch (e) { setNote(msg(e)); } finally { setBusy(false); }
  };
  return (
    <div className="ai-models">
      {data && <div className="note">{data.leaves_box}</div>}
      {/* cards, not a table: the right panel is narrow, and on a phone narrower still */}
      <div data-testid="ai-models" className="ai-model-list">
        {data && !data.models.length && <div className="note dim">No model stored yet.</div>}
        {(data?.models ?? []).map((m) => (
          <div key={m.id} className={'ai-model' + (m.enabled ? '' : ' off')} data-testid="ai-model-row">
            <div className="ai-model-top"><b>{m.label}</b> <span className="dim">{m.provider}{m.label !== m.model ? ` · ${m.model}` : ''}</span>
              <span style={{ flex: 1 }} />
              <label className="ai-switch"><input type="checkbox" checked={m.enabled} disabled={busy} aria-label={`switch ${m.label}`} onChange={(e) => act(() => ai.updateModel(m.id, { enabled: e.target.checked }), e.target.checked ? 'switched on' : 'switched off')} /> {m.enabled ? 'on' : 'off'}</label></div>
            <div className="ai-model-facts">
              <span title="the key is stored encrypted by SignalMesh and never shown, not even in part">key <b>{m.key_stored ? 'stored' : 'none'}</b></span>
              <span>today <b>{m.calls_today}</b> of <input type="number" min={1} max={1000} defaultValue={m.daily_limit} style={{ width: 58 }} aria-label="daily limit"
                onBlur={(e) => { const n = Number(e.target.value); if (n !== m.daily_limit) act(() => ai.updateModel(m.id, { daily_limit: n }), 'limit saved'); }} /> calls</span>
            </div>
            <div className="ai-model-test" data-testid="ai-last-test">last test: <span className={m.last_test.startsWith('OK') ? 'good' : m.last_test ? 'bad' : 'dim'}>{m.last_test || 'not tested yet'}</span></div>
            <div className="ai-model-btns">
              <button disabled={busy} onClick={() => act(() => ai.testModel(m.id), 'tested')}>Test</button>
              <button disabled={busy} onClick={() => { const k = window.prompt(`New API key for ${m.label} (it goes to SignalMesh only)`); if (k) act(() => ai.updateModel(m.id, { api_key: k.trim() }), 'key replaced'); }}>New key</button>
              <button disabled={busy} onClick={() => { if (window.confirm(`Delete ${m.label}? Its key is wiped; its recorded plans stay.`)) act(() => ai.deleteModel(m.id), 'deleted'); }}>Delete</button>
            </div>
          </div>))}
      </div>
      <fieldset className="ai-add" data-testid="ai-add">
        <legend>Add a model</legend>
        <label>Provider <select value={f.provider} onChange={(e) => setF({ ...f, provider: e.target.value })} aria-label="Provider">
          {(data?.providers ?? []).map((p) => <option key={p.provider} value={p.provider}>{p.provider}</option>)}</select></label>
        <label>Model <input value={f.model} onChange={(e) => setF({ ...f, model: e.target.value })} placeholder={prov?.example_model ?? 'model name'} aria-label="Model name" /></label>
        <label>Name <input value={f.label} onChange={(e) => setF({ ...f, label: e.target.value })} placeholder="optional" aria-label="Name" /></label>
        {f.provider === 'custom' && <label>Address <input value={f.base_url} onChange={(e) => setF({ ...f, base_url: e.target.value })} placeholder="https://…/v1" aria-label="Address" /></label>}
        <label>API key <input type="password" autoComplete="off" value={f.api_key} onChange={(e) => setF({ ...f, api_key: e.target.value })} placeholder="from the provider's site" aria-label="API key" /></label>
        {f.api_key.trim().length > KEY_LONG && <div className="note warn" data-testid="ai-key-long">{f.api_key.trim().length.toLocaleString('en-US')} characters are in the key box. A provider key is usually 40 to 200. If more than the key was pasted, or it was pasted more than once, clear the box and paste the key one time.</div>}
        <label>Calls a day <input type="number" min={1} max={1000} value={f.daily_limit} onChange={(e) => setF({ ...f, daily_limit: Number(e.target.value) })} style={{ width: 70 }} aria-label="Calls a day" /></label>
        <button className="on" disabled={busy || !f.model.trim() || !f.api_key.trim()} data-testid="ai-add-btn"
          onClick={() => act(async () => { await ai.addModel({ ...f, model: f.model.trim(), api_key: f.api_key.trim() }); setF({ ...f, api_key: '', model: '', label: '', base_url: '' }); }, 'added — press Test')}>{busy ? 'Waiting for SignalMesh…' : 'Add'}</button>
      </fieldset>
      {note && <div className="note" data-testid="ai-models-note">{note}</div>}
      {data && <div className="note dim">{data.rule}</div>}
    </div>
  );
}

function Score({ decimals }: { decimals: number }) {
  const [d, setD] = useState<AIScorecard | null>(null);
  const [err, setErr] = useState('');
  useEffect(() => { ai.plans().then(setD).catch((e) => setErr(msg(e))); }, []);
  if (err) return <div className="note bad">{err}</div>;
  if (!d) return <div className="note dim">reading the scorecard…</div>;
  return (
    <div className="ai-score" data-testid="ai-score">
      <div className="note"><b>{d.label}.</b> {d.law}</div>
      {!d.models.length && <div className="note dim">No plan recorded yet. Ask a model for an entry, SL and TP on a live market.</div>}
      {d.models.map((m) => (
        <div key={m.model} className="ai-model-card">
          <div><b>{m.model}</b> <span className="dim">· {m.plans} plans · refused (stale data) {m.refused_stale} · invalid {m.invalid} · waiting {m.waiting} · open {m.open} · no fill {m.no_fill} · expired {m.expired} · data hole {m.data_hole}</span></div>
          {m.cells.length ? (
            <table className="grid"><thead><tr><th>Cell</th><th>n</th><th>Wins</th><th>Losses</th><th>Win %</th><th>Avg R</th><th>Evidence</th></tr></thead>
              <tbody>{m.cells.map((c) => <tr key={c.cell}><td>{c.cell}</td><td>{c.n}</td><td>{c.wins}</td><td>{c.losses}</td><td>{c.win_rate}</td><td>{c.avg_r}</td><td className={c.n < 20 ? 'warn' : c.n < 100 ? 'muted' : 'good'}>{c.word}</td></tr>)}</tbody></table>
          ) : <div className="note dim">no finished plan yet</div>}
        </div>))}
      <div className="note dim">How scored ({d.rule}): {d.how_scored}</div>
      {d.recent.length > 0 && <><div className="muted" style={{ marginTop: 6 }}>Recent plans</div>{d.recent.slice(0, 15).map((p) => <PlanCard key={p.id} p={p} decimals={decimals} />)}</>}
    </div>
  );
}
