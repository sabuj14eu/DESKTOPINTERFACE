/**
 * MACRO READINESS and EXECUTION GATES (readiness-v1).
 *  - READY is always said OF something: the macro engine's READY carries "analysis data only — not an execution state", the
 *    decision panel's READY is headed as a SignalMesh plan state, and the execution state is visible in the same view.
 *  - Every execution gate is listed by name and reads NOT BUILT; nothing here can render a gate as passed.
 *  - The System Health readiness summary prints the adapter's rows; none of them is hardcoded green.
 */
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { api } from '../api/client';
import type { DecisionView, Health } from '../api/types';
import { EXEC_FALLBACK, type ExecReadiness, ExecutionLine, type Gate, GateList, type ReadinessRow, ReadinessSummary, execTone, rowTone } from '../components/Readiness';
import Terminal from '../components/Terminal';
import TicketModal from '../components/TicketModal';
import TradingPanel from '../components/TradingPanel';
import fixture from './decisionFixture.json';

afterEach(() => { cleanup(); vi.restoreAllMocks(); });
const GATES = ['engine READY (fresh snapshot)', 'explicit user approval of this exact ticket', 'duplicate protection on signal_id per account', 'position reconciliation against the broker',
  'SignalMesh risk limits and emergency stop', 'audit journal entry'];
const gates: Gate[] = GATES.map((gate) => ({ gate, state: 'NOT BUILT' }));
const exec: ExecReadiness = { state: 'NOT READY', line: 'Execution: NOT READY — gates NOT BUILT (6 of 6)', gates_total: 6, gates_not_built: 6, enabled: false, can_place: false };
const health = (readiness?: ExecReadiness): Health => ({ adapter: { version: 'x', as_of: '', env: 'test', poll_s: 15, cache: {}, auth: 'open' }, provider: { name: 'fixture', is_fixture: true, configured: true, url: null },
  upstream: { reachable: true, ok: true }, execution: { enabled: false, phase: 'PHASE_1_TO_5_DISPLAY_ONLY', can_place: false, modes: [], gates, readiness }, symbols: [], default_symbol: 'GOLD', timeframes: [] });
const decision = (over: Partial<DecisionView>): DecisionView => ({ ...(fixture as unknown as DecisionView), ...over });
const rows: ReadinessRow[] = [
  { key: 'account_heartbeat', label: 'Account heartbeat', state: 'PARTIAL', line: 'Account heartbeat — PARTIAL', detail: 'heartbeat known for 1 of 2 account(s); broker snapshot time not confirmed by a field of its own for 2', fact: '/api/v1/accounts · online, last_heartbeat' },
  { key: 'position_reconciliation', label: 'Broker position reconciliation', state: 'NOT VERIFIED', line: 'Broker position reconciliation — NOT VERIFIED', detail: 'SignalMesh sends no broker-confirmed positions for 2 of 2 account(s)', fact: 'a positions list on the account row' },
  { key: 'v18_connectivity', label: 'V18 account connectivity', state: 'WARNING', line: 'V18 account connectivity — WARNING', detail: '••••1228 OFFLINE, last heartbeat 2026-11-28T09:00:00+00:00', fact: 'the account whose journal rows are linked to a v18 signal' },
  { key: 'execution_gates', label: 'Execution safety gates', state: 'NOT READY', line: 'Execution safety gates — NOT READY', detail: '6 of 6 gates NOT BUILT; can_place false', fact: 'brokers/base.GATES' },
  { key: 'live_trading', label: 'Live trading readiness', state: 'NOT READY', line: 'Live trading readiness — NOT READY', detail: 'blocked by: Execution safety gates — NOT READY', fact: 'the four rows above' }];
const system = (macro: Record<string, unknown>) => ({ as_of: '2026-12-01T10:00:00+00:00', adapter: { version: 'x', env: 'test', provider: 'fixture', is_fixture: true, cache: {}, poll_s: 15, signalmesh_url: null },
  upstream: { reachable: true, ok: true, http: 200 }, execution: { enabled: false, phase: 'PHASE_1_TO_5_DISPLAY_ONLY', can_place: false, gates, readiness: exec }, portfolio: { accounts: 2, online: 1 },
  macro_engine: { snap_state: 'FRESH', snap_ready: true }, macro_reading: macro, readiness: { rule: 'readiness-v1', rows } });
const systemTab = () => render(<Terminal symbol="GOLD" pollMs={600000} signals={[]} signalsErr="" tab="System Health" onTab={() => undefined} onSignal={() => undefined} accounts={null} account={null} detail={null} detailErr="" />);
const modes = { enabled: false, phase: 'PHASE_1_TO_5_DISPLAY_ONLY', can_place: false, modes: [], gates, readiness: exec, architecture: '', rules: [] };

describe('execution gates', () => {
  it('lists every gate by name, each NOT BUILT', () => {
    render(<GateList gates={gates} />);
    const items = screen.getAllByTestId('execution-gate');
    expect(items.map((i) => i.textContent)).toEqual(GATES.map((g) => `${g} — NOT BUILT`));
    expect(items.every((i) => i.getAttribute('data-state') === 'NOT BUILT')).toBe(true);
    expect(screen.getByTestId('execution-gates').querySelector('.good')).toBeNull();
  });
  it('cannot render a gate as passed, whatever state word arrives', () => {
    for (const state of ['PASSED', 'OK', 'READY', 'BUILT', 'LIVE', 'TESTED']) {
      render(<GateList gates={[{ gate: 'audit journal entry', state }]} />);
      const li = screen.getByTestId('execution-gate');
      expect(li.textContent).toBe(`audit journal entry — ${state} (not independently tested)`);
      expect(li.querySelector('.good')).toBeNull(); expect(li.querySelector('.warn')).not.toBeNull();
      cleanup();
    }
  });
  it('says NOT READY while the gates are loading or missing', () => {
    render(<GateList gates={null} />); expect(screen.getByTestId('execution-gates').textContent).toContain('NOT READY'); cleanup();
    render(<GateList gates={[]} />); expect(screen.getByTestId('execution-gates').textContent).toContain('NOT READY');
  });
  it('has no green for any execution word, and prints NOT READY when the adapter sent no statement', () => {
    for (const w of ['READY', 'PASSED', 'OK', 'NOT READY', 'NOT VERIFIED', undefined]) expect(execTone(w)).not.toBe('good');
    render(<ExecutionLine r={undefined} testid="x" />);
    expect(screen.getByTestId('x').textContent).toBe(EXEC_FALLBACK); expect(EXEC_FALLBACK).toContain('NOT READY');
  });
  it('the manual ticket lists the gates as NOT BUILT beside its disabled buttons', async () => {
    vi.spyOn(api, 'ticket').mockResolvedValue({ mode: 'MANUAL', available: false, sent_to_broker: false, note: 'no ticket — the engine says WAIT, not READY' });
    vi.spyOn(api, 'executionModes').mockResolvedValue(modes as never);
    render(<TicketModal symbol="GOLD" onClose={() => undefined} />);
    await waitFor(() => expect(screen.getAllByTestId('execution-gate')).toHaveLength(6));
    expect(screen.getByTestId('ticket-execution-line').textContent).toBe('Execution: NOT READY — gates NOT BUILT (6 of 6)');
    expect(screen.getByTestId('ticket-gates').textContent).not.toMatch(/PASSED|— OK|— READY/);
    for (const b of screen.getAllByRole('button').filter((x) => /Place via/.test(x.textContent || ''))) expect((b as HTMLButtonElement).disabled).toBe(true);
  });
});

describe('the decision panel', () => {
  it('heads READY as a SignalMesh plan state and shows the execution state in the same card', () => {
    render(<TradingPanel d={decision({ summary: 'READY', engine_status: 'READY' })} err="" health={health(exec)} onTicket={() => undefined} />);
    const card = screen.getByTestId('plan-state').closest('.card')!;
    expect(card.textContent).toContain('SignalMesh plan state'); expect(card.textContent).toContain('not execution readiness');
    expect(screen.getByTestId('plan-state').textContent).toBe('PLAN READY');
    expect(screen.getByTestId('plan-state-note').textContent).toContain('It is NOT execution readiness');
    expect(screen.getByTestId('plan-execution-line').textContent).toBe('Execution: NOT READY — gates NOT BUILT (6 of 6)');
    expect(screen.getByTestId('exec-card-line').textContent).toBe('Execution: NOT READY — gates NOT BUILT (6 of 6)');
    expect(card.textContent).not.toContain('Final decision');
  });
  it('still says execution is NOT READY when the adapter sent no statement', () => {
    render(<TradingPanel d={decision({ summary: 'READY', engine_status: 'READY' })} err="" health={health(undefined)} onTicket={() => undefined} />);
    expect(screen.getByTestId('plan-execution-line').textContent).toContain('Execution: NOT READY');
  });
  it('labels the planner\'s own condition pills as plan conditions, not execution gates', () => {
    render(<TradingPanel d={decision({ gates: [{ gate: 'bias', ok: true, detail: '' }] as never })} err="" health={health(exec)} onTicket={() => undefined} />);
    const t = screen.getByTestId('plan-conditions').textContent!;
    expect(t).toContain('SignalMesh plan conditions'); expect(t).toContain('not the execution gates, which are all NOT BUILT');
  });
});

describe('System Health tab', () => {
  it('prints the macro engine READY with what it is ready for, directly under the execution state', async () => {
    vi.spyOn(api, 'system').mockResolvedValue(system({ state: 'READY', snapshot: 'FRESH', source: 'SignalMesh /api/v1/macro/engine', line: 'Macro engine: READY (analysis data only — not an execution state) · snapshot FRESH' }));
    vi.spyOn(api, 'executionModes').mockResolvedValue(modes as never);
    systemTab();
    await waitFor(() => screen.getByTestId('sys-macro'));
    expect(screen.getByTestId('sys-macro').textContent).toBe('Macro engine: READY (analysis data only — not an execution state) · snapshot FRESH');
    expect(screen.getByTestId('sys-execution-line').textContent).toBe('Execution: NOT READY — gates NOT BUILT (6 of 6)');
    const ex = screen.getByTestId('sys-execution'), macro = screen.getByTestId('sys-macro');
    expect(ex.compareDocumentPosition(macro) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    // no bare READY: every READY on the tab is inside a sentence that says of what, or inside a gate's own name
    const text = screen.getByTestId('system-health').textContent!;
    for (const m of text.matchAll(/(.{0,14})READY(.{0,48})/g)) expect(m[0]).toMatch(/NOT READY|Macro engine: READY \(analysis data only — not an execution state\)|engine READY \(fresh snapshot\)/);
    expect(text).not.toContain('ready true');
    await waitFor(() => expect(screen.getAllByTestId('execution-gate')).toHaveLength(6));
    expect(screen.getAllByTestId('execution-gate').every((g) => g.textContent!.endsWith('NOT BUILT'))).toBe(true);
  });
  it('prints the readiness summary rows as the adapter computed them', async () => {
    vi.spyOn(api, 'system').mockResolvedValue(system({ state: 'READY', snapshot: 'FRESH', source: '', line: 'Macro engine: READY (analysis data only — not an execution state) · snapshot FRESH' }));
    vi.spyOn(api, 'executionModes').mockResolvedValue(modes as never);
    systemTab();
    await waitFor(() => screen.getByTestId('readiness-summary'));
    const line = (k: string) => screen.getByTestId(`readiness-${k}`).querySelector('b')!.textContent;
    expect(line('account_heartbeat')).toBe('Account heartbeat — PARTIAL'); expect(line('position_reconciliation')).toBe('Broker position reconciliation — NOT VERIFIED');
    expect(line('v18_connectivity')).toBe('V18 account connectivity — WARNING'); expect(line('execution_gates')).toBe('Execution safety gates — NOT READY');
    expect(line('live_trading')).toBe('Live trading readiness — NOT READY');
    expect(screen.getByTestId('readiness-v18_connectivity').textContent).toContain('driven by: the account whose journal rows are linked to a v18 signal');
    expect(screen.getByTestId('readiness-summary').querySelector('.good')).toBeNull();
  });
});

describe('readiness summary', () => {
  it('is green only for the two words that state a positive fact read from SignalMesh', () => {
    const tone = (state: string) => rowTone({ ...rows[0], state });
    expect(tone('OK')).toBe('good'); expect(tone('HEARTBEAT ONLINE')).toBe('good');
    for (const s of ['PARTIAL', 'NOT VERIFIED', 'WARNING', 'NOT READY', 'UNKNOWN', 'NOT AVAILABLE', 'READY', 'PASSED']) expect(tone(s)).not.toBe('good');
  });
  it('says NOT AVAILABLE — treat as NOT READY — when the adapter sent no rows', () => {
    render(<ReadinessSummary rows={undefined} />);
    expect(screen.getByTestId('readiness-summary').textContent).toContain('NOT AVAILABLE'); expect(screen.getByTestId('readiness-summary').textContent).toContain('NOT READY');
  });
});
