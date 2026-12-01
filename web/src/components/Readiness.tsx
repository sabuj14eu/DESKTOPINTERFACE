// READINESS (readiness-v1) — the word READY is always said OF something, and the three things it is said of are never one line:
// the macro engine (analysis data), a SignalMesh plan (a recommendation to read), and execution (this terminal placing an order —
// NOT READY while any gate is NOT BUILT). Every sentence here is the adapter's own, computed from the state it read; this file
// only prints it. NOTHING in this file can colour an execution gate green: a gate has no "passed" rendering at all.

export interface ExecReadiness { state: string; line: string; gates_total: number; gates_not_built: number; not_built?: string[]; enabled: boolean; can_place: boolean; rule?: string }
export interface Gate { gate: string; state: string }
export interface ReadinessRow { key: string; label: string; state: string; line: string; detail: string; fact: string }
export interface MacroReading { state: string; snapshot: string | null; source: string; line: string }

export const PLAN_STATE_NOTE = "A plan state from SignalMesh's planner — a recommendation to read. It is NOT execution readiness.";
export const PLAN_STATE_TITLE = "SignalMesh plan state (READY / WAIT / INVALIDATED): whether SignalMesh's planner has a plan for this symbol. Not execution readiness — this terminal cannot place an order.";
/** what is printed when the adapter sent no execution statement: still NOT READY — the absence of a statement is never readiness */
export const EXEC_FALLBACK = 'Execution: NOT READY — the adapter sent no execution readiness statement';
export const execLine = (r: ExecReadiness | null | undefined) => r?.line || EXEC_FALLBACK;

/** warn / bad / muted only. There is deliberately no branch that returns 'good' for an execution word. */
export const execTone = (state: string | undefined) => (state === 'NOT VERIFIED' ? 'warn' : 'bad');
/** the tone of a readiness row: only the two words that state a positive FACT read from SignalMesh are green */
export const rowTone = (r: ReadinessRow) => (r.state === 'OK' || r.state === 'HEARTBEAT ONLINE' ? 'good' : r.state === 'PARTIAL' || r.state === 'NOT VERIFIED' ? 'warn' : r.state === 'UNKNOWN' || r.state === 'NOT AVAILABLE' ? 'muted' : 'bad');

export function ExecutionLine({ r, testid }: { r: ExecReadiness | null | undefined; testid: string }) {
  return <b className={execTone(r?.state)} data-testid={testid} title={r?.rule}>{execLine(r)}</b>;
}

/** Every execution gate by name with its state. NOT BUILT is red; any other word is printed as it is, amber, with
 *  "not independently tested" beside it — a gate is never shown as passed. */
export function GateList({ gates, testid = 'execution-gates' }: { gates: Gate[] | null | undefined; testid?: string }) {
  if (!gates) return <div className="dim" data-testid={testid}>execution gates: loading… (until they are listed, execution is NOT READY)</div>;
  if (!gates.length) return <div className="bad" data-testid={testid}>execution gates: none listed — execution is NOT READY</div>;
  return (
    <ul className="plain" data-testid={testid} style={{ margin: '2px 0' }}>
      {gates.map((g) => <li key={g.gate} data-testid="execution-gate" data-state={g.state}><span className="dim">{g.gate} —</span> <b className={g.state === 'NOT BUILT' ? 'bad' : 'warn'}>{g.state}{g.state === 'NOT BUILT' ? '' : ' (not independently tested)'}</b></li>)}
    </ul>
  );
}

/** The readiness summary of the System Health tab: the adapter's rows, each with its state, its detail and the fact that drives it. */
export function ReadinessSummary({ rows, rule }: { rows: ReadinessRow[] | null | undefined; rule?: string }) {
  if (!rows?.length) return <div className="warn" data-testid="readiness-summary">Readiness summary: NOT AVAILABLE — the adapter sent none. Treat every line as NOT READY.</div>;
  return (
    <div data-testid="readiness-summary" title={rule}>
      {rows.map((r) => (
        <div key={r.key} data-testid={`readiness-${r.key}`} data-state={r.state} style={{ marginBottom: 2 }}>
          <b>{r.label} — <span className={rowTone(r)}>{r.state}</span></b>
          <div className="dim" style={{ fontSize: 11 }}>{r.detail}</div>
          <div className="dim" style={{ fontSize: 10 }}>driven by: {r.fact}</div>
        </div>))}
    </div>
  );
}
