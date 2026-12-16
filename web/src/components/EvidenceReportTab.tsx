import { useState } from 'react';
import { api } from '../api/client';
import { fmtTs, usePoll } from '../util';

// EVIDENCE REPORT (evidence-report-v2) — an adviser's twenty questions about one instrument, answered by the terminal from
// what its existing studies and SignalMesh already say. A read, display only: NOT a signal, not recorded, and nothing here
// can be pressed except "copy". Every row carries its STATE: what closed bars already did is kept apart from what is only
// possible, and a value nothing provides reads NO SOURCE — never a guess and never "neutral".
export interface ErRow { label: string; value: string; state: string; tf: string | null; at: string | null; source: string; note: string }
export interface ErSection { n: number; title: string; rows: ErRow[] }
export interface EvidenceReport {
  symbol: string; rule: string; method_version: string; kind: string; as_of: string; decimals: number; sections: ErSection[];
  freshness: { state: string; age_min: number | null; note: string }; states: Record<string, string>; not_included: string[]; text: string;
  /** v2: the same rows without source and note (what goes with an Ask AI question), the priced levels as name + price, and the v18 explanation passed on */
  text_short?: string; levels?: { name: string; price: number }[];
  v18_why?: { state: string; tf?: string; engine?: string; through_bar_utc?: string | null; note?: string; word?: string; lines?: string[] };
}

// the colour of a STATE says how sure the row is, never which way to trade
const tone = (s: string) => (s === 'CONFIRMED' ? 'good' : s === 'POTENTIAL' || s === 'HYPOTHETICAL' || s === 'STALE' ? 'warn' : s === 'MEASURED' || s === 'AS SENT' ? '' : 'dim');

export function EvidenceReportView({ d }: { d: EvidenceReport }) {
  const [copied, setCopied] = useState('');
  const copy = () => {
    const done = (ok: boolean) => { setCopied(ok ? 'copied' : 'copy failed — select the text below'); };
    try { navigator.clipboard.writeText(d.text).then(() => done(true), () => done(false)); } catch { done(false); }
  };
  return (
    <div data-testid="evidence-report" data-symbol={d.symbol}>
      <div className="wall study"><span className="tag">TERMINAL READ · NOT A SIGNAL</span> Twenty questions about {d.symbol}, answered from closed bars and from what SignalMesh sends. It reports; it does not tell you to trade. Nothing is recorded and no order is placed.</div>
      <div className="ov-body">
        <div className="card ov-plain">
          <b>In plain words.</b> Each line starts with how sure it is. <b>CONFIRMED</b> = closed bars already did it. <b>POTENTIAL</b> = it could happen; nothing has happened yet.
          <b> HYPOTHETICAL</b> = a plan one of the terminal&apos;s studies made under its own rule, unproven. <b>NO SOURCE</b> = nothing in the system provides it. <b>UNKNOWN</b> is not a direction and not neutral.
          <div className="dim" style={{ marginTop: 3 }}>15m bars: <b data-testid="er-freshness">{d.freshness.state}</b>{d.freshness.age_min != null ? ` · newest closed bar ${d.freshness.age_min} min old` : ''} · read {fmtTs(d.as_of)} · {d.method_version}</div>
          <div style={{ marginTop: 4 }}>
            <button type="button" data-testid="er-copy" onClick={copy}>Copy the report as text</button>
            {copied && <span className="dim" data-testid="er-copied" style={{ marginLeft: 8 }}>{copied}</span>}
          </div>
        </div>
        {d.sections.map((s) => (
          <div className="card" key={s.n} data-testid={`er-section-${s.n}`}>
            <h4>{s.n}. {s.title}</h4>
            <table className="grid er-grid">
              <tbody>{s.rows.map((r, i) => (
                <tr key={i} data-state={r.state}>
                  <td className={`er-state ${tone(r.state)}`}>{r.state}</td>
                  <td className="er-label">{r.label}</td>
                  <td className="mono"><b>{r.value}</b>{r.note ? <div className="dim er-note">{r.note}</div> : null}</td>
                  <td className="dim er-when">{r.at ? fmtTs(r.at) : '—'}<div>{r.source}</div></td>
                </tr>))}
              </tbody>
            </table>
          </div>))}
        {d.v18_why && (
          <div className="card" data-testid="er-v18-why" data-state={d.v18_why.state}>
            <h4>v18 — why wait, buy or sell</h4>
            <div className="dim" style={{ fontSize: 11, marginBottom: 4 }}>The Terminal&apos;s recalculated Pine{d.v18_why.state === 'OK' ? `, ${d.v18_why.tf} bar ${(d.v18_why.through_bar_utc ?? '').slice(11, 16)} UTC` : ''} — not TradingView&apos;s alert, not a SignalMesh decision. Words only; nothing is sent.</div>
            {d.v18_why.state !== 'OK' && <div className="warn"><b>NOT AVAILABLE</b> — {d.v18_why.note || 'the explanation could not be read'}</div>}
            {d.v18_why.state === 'OK' && d.v18_why.note && <div className="warn" style={{ fontSize: 11 }}>{d.v18_why.note}</div>}
            {d.v18_why.state === 'OK' && (d.v18_why.lines ?? []).map((l) => <div key={l} style={{ fontSize: 11.5, margin: '2px 0' }}>{l}</div>)}
          </div>)}
        <div className="note dim" data-testid="er-not-included">Not in this report: {d.not_included.join('; ')}.</div>
        <details className="card"><summary>The report as plain text</summary><pre className="er-text" data-testid="er-text">{d.text}</pre></details>
      </div>
    </div>
  );
}

export default function EvidenceReportTab({ symbol, pollMs }: { symbol: string; pollMs: number }) {
  const { data, error } = usePoll(() => api.evidenceReport(symbol), Math.max(pollMs * 6, 60000), [symbol]);
  if (error) return <div className="note bad" data-testid="evidence-report-error">EVIDENCE REPORT: NO ANSWER — {error}</div>;
  if (!data) return <div className="note">loading…</div>;
  if (data.symbol !== symbol.toUpperCase()) return <div className="note">loading…</div>;      // never one instrument's report under another's name
  return <EvidenceReportView d={data} />;
}
