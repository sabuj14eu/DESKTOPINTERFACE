/**
 * BROKER POSITIONS VERSUS JOURNAL (position-source-v1). Everywhere a positions / orders count or table is shown — the status
 * bar, the Open Positions and Pending Orders tabs and their badges, the Account tab (the phone views render the same
 * components) — the SOURCE is stated and four kinds are never merged: broker-confirmed open positions, broker-confirmed
 * pending orders, SignalMesh journal positions, SignalMesh journal orders. A journal number never sits under the BROKER
 * heading, and a broker figure SignalMesh did not send reads NOT AVAILABLE — never 0.
 */
import { cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import type { AccountDetail, BrokerRow, PositionSet } from '../api/types';
import StatusBar from '../components/StatusBar';
import Terminal from '../components/Terminal';
import { accounts, acct } from './accountFixtures';

afterEach(cleanup);
const NO_POS = 'NOT AVAILABLE — SignalMesh sends no broker-confirmed positions';
const NO_ORD = 'NOT AVAILABLE — SignalMesh sends no broker-confirmed pending orders';
const JSRC = 'SignalMesh trade journal (/api/v1/trades), status open · journal rows matched on their own account field · each row is the last status the MT5 reporter posted to SignalMesh for that ticket — SignalMesh\'s record, not the broker\'s current set, and not broker-confirmed';
const row = (ticket: string, symbol: string): BrokerRow => ({ ticket, symbol, direction: 'BUY', order_type: null, lots: 0.1, entry: 1, sl: 0.5, tp: 2, profit: 1, time: '2026-12-01T09:00:00', signal_id: null });
const none = (note: string): PositionSet => ({ state: 'NOT_AVAILABLE', count: null, rows: [], source: 'SignalMesh /api/v1/accounts sends no `positions` list on the account row', note });
const journal = (rows: BrokerRow[]): PositionSet => ({ state: 'OK', count: rows.length, rows, source: JSRC, note: '' });
const reported = (rows: BrokerRow[]): PositionSet => ({ state: 'REPORTED', count: rows.length, rows, source: "SignalMesh /api/v1/accounts · positions (the reporter's own whole set, on the account row)", note: '', as_of: null });
const a = acct();
// what production sends today: no broker-confirmed set; the journal holds `jp` positions and `jo` orders
const journalOnly = (jp: BrokerRow[], jo: BrokerRow[]): AccountDetail => ({ as_of: '', read_at: '', mode: 'PER_ACCOUNT', note: '', rule: '', account: a, position_rule: 'position-source-v1: four kinds, never merged',
  broker_positions: none(NO_POS), broker_orders: none(NO_ORD), journal_positions: journal(jp), journal_orders: journal(jo), positions_kind: 'SIGNALMESH_JOURNAL', orders_kind: 'SIGNALMESH_JOURNAL',
  positions: jp, orders: jo, closed: [], closed_source: 'SignalMesh trade journal, status closed/cancelled', counts: { positions: jp.length, orders: jo.length, closed: 0 } });
const withBroker = (bp: BrokerRow[], jp: BrokerRow[]): AccountDetail => ({ ...journalOnly(jp, []), broker_positions: reported(bp), broker_orders: reported([]), positions_kind: 'BROKER_REPORTED', orders_kind: 'BROKER_REPORTED', positions: bp, orders: [] });
const tab = (name: string, d: AccountDetail | null) => render(<Terminal symbol="GOLD" pollMs={600000} signals={[]} signalsErr="" tab={name} onTab={() => undefined} onSignal={() => undefined}
  accounts={accounts([a])} account={a} detail={d} detailErr="" />);

describe('Open Positions / Pending Orders tabs', () => {
  it('zero journal rows: the broker line says NOT AVAILABLE — never 0 — and the zero is named as the journal\'s', () => {
    tab('Open Positions', journalOnly([], []));
    const broker = screen.getByTestId('broker-confirmed-positions');
    expect(broker.textContent).toContain('BROKER · ACTUAL'); expect(broker.textContent).toContain('Broker-confirmed open positions');
    expect(screen.getByTestId('broker-confirmed-positions-count').textContent).toBe(NO_POS);
    expect(broker.textContent).not.toMatch(/:\s*0\b/);
    const j = screen.getByTestId('journal-positions-wall');
    expect(j.textContent).toContain('SIGNALMESH JOURNAL · NOT BROKER-CONFIRMED'); expect(j.textContent).toContain('SignalMesh journal positions');
    expect(screen.getByTestId('journal-positions-count').textContent).toBe('0'); expect(j.textContent).toContain('Not broker-confirmed open positions');
    expect(screen.getByTestId('journal-positions').textContent).toContain('a journal count, not a broker statement');
  });
  it('journal rows are tabled under the journal heading, never under BROKER · ACTUAL', () => {
    tab('Open Positions', journalOnly([row('9001', 'GOLD'), row('9002', 'SILVER')], []));
    const table = screen.getByTestId('broker-positions');                       // the old test id is kept; data-kind says what its rows are
    expect(table.getAttribute('data-kind')).toBe('SIGNALMESH_JOURNAL');
    expect(screen.getByTestId('journal-positions').contains(table)).toBe(true);
    expect(within(table).getAllByRole('row')).toHaveLength(3);
    // the broker wall comes first and holds no row and no count; the table follows the journal wall
    const broker = screen.getByTestId('broker-confirmed-positions'), jwall = screen.getByTestId('journal-positions-wall');
    expect(broker.compareDocumentPosition(jwall) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(jwall.compareDocumentPosition(table) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(broker.textContent).not.toContain('GOLD'); expect(screen.getByTestId('broker-confirmed-positions-count').textContent).toBe(NO_POS);
    expect(screen.getByTestId('journal-positions-count').textContent).toBe('2');
  });
  it('pending orders are split the same way', () => {
    tab('Pending Orders', journalOnly([], [row('9003', 'US100')]));
    expect(screen.getByTestId('broker-confirmed-orders').textContent).toContain('Broker-confirmed pending orders');
    expect(screen.getByTestId('broker-confirmed-orders-count').textContent).toBe(NO_ORD);
    expect(screen.getByTestId('journal-orders-wall').textContent).toContain('SignalMesh journal orders'); expect(screen.getByTestId('journal-orders-count').textContent).toBe('1');
    expect(screen.getByTestId('broker-orders').getAttribute('data-kind')).toBe('SIGNALMESH_JOURNAL');
  });
  it('a broker figure appears only when the adapter says the broker\'s own set was REPORTED, in its own table', () => {
    tab('Open Positions', withBroker([row('7001', 'GOLD')], [row('9001', 'GOLD'), row('9002', 'SILVER')]));
    expect(screen.getByTestId('broker-confirmed-positions-count').textContent).toBe('1');
    expect(screen.getByTestId('broker-positions').getAttribute('data-kind')).toBe('BROKER_REPORTED'); expect(within(screen.getByTestId('broker-positions')).getAllByRole('row')).toHaveLength(2);
    expect(screen.getByTestId('journal-positions-table').getAttribute('data-kind')).toBe('SIGNALMESH_JOURNAL'); expect(screen.getByTestId('journal-positions-count').textContent).toBe('2');
  });
  it('the tab badges name their source', () => {
    tab('Open Positions', journalOnly([row('9001', 'GOLD')], []));
    expect(screen.getByTestId('tab-count-positions').textContent).toBe('journal 1'); expect(screen.getByTestId('tab-count-orders').textContent).toBe('journal 0');
    expect(screen.getByRole('tab', { name: /Open Positions/ }).className).toContain('journal'); expect(screen.getByRole('tab', { name: /Open Positions/ }).className).not.toContain('broker');
    cleanup();
    tab('Open Positions', withBroker([row('7001', 'GOLD')], []));
    expect(screen.getByTestId('tab-count-positions').textContent).toBe('broker 1'); expect(screen.getByRole('tab', { name: /Open Positions/ }).className).toContain('broker');
  });
  it('an unknown journal count is said, not zeroed', () => {
    const d = journalOnly([], []); d.journal_positions = { state: 'NOT_ATTRIBUTABLE', count: null, rows: [], source: JSRC, note: 'the journal rows carry no account field, so they cannot be attributed to one of 3 accounts' };
    tab('Open Positions', d);
    expect(screen.getByTestId('journal-positions-count').textContent).toContain('NOT AVAILABLE'); expect(screen.getByTestId('tab-count-positions').textContent).toBe('journal n/a');
  });
});

describe('Account Information tab', () => {
  it('prints the four kinds as four labelled figures', () => {
    tab('Account Information', journalOnly([], []));
    expect(screen.getByTestId('acct-broker-positions').textContent).toBe('Broker-confirmed open positions' + NO_POS);
    expect(screen.getByTestId('acct-broker-orders').textContent).toBe('Broker-confirmed pending orders' + NO_ORD);
    expect(screen.getByTestId('acct-journal-positions').textContent).toBe('SignalMesh journal positions0');
    expect(screen.getByTestId('acct-journal-orders').textContent).toBe('SignalMesh journal orders0');
    const all = screen.getByTestId('account-info').textContent!;
    expect(all).not.toMatch(/Open positions\d/); expect(all).not.toMatch(/Pending orders\d/);      // the old unlabelled figures are gone
    expect(screen.getByTestId('acct-position-rule').textContent).toContain('four kinds, never merged');
  });
});

describe('status bar', () => {
  it('never prints a bare "0 position(s)": the broker item is NOT AVAILABLE and the journal item is labelled', () => {
    render(<StatusBar account={a} health={null} healthErr="" detail={journalOnly([], [])} />);
    expect(screen.getByTestId('sb-broker-positions').textContent).toBe('Broker-confirmed positions / pending orders: ' + NO_POS);
    expect(screen.getByTestId('sb-journal-positions').textContent).toBe('SignalMesh journal: positions 0 · orders 0');
    expect(screen.getByTestId('statusbar').textContent).not.toContain('position(s)');
  });
  it('prints a broker figure only when it was reported', () => {
    render(<StatusBar account={a} health={null} healthErr="" detail={withBroker([row('7001', 'GOLD')], [])} />);
    expect(screen.getByTestId('sb-broker-positions').textContent).toBe('Broker-confirmed: positions 1 · pending orders 0');
  });
});

describe('Trade History tab', () => {
  it('is headed as the SignalMesh journal, not as a broker statement', async () => {
    tab('Trade History', journalOnly([], []));
    const w = screen.getByTestId('trades-wall').textContent!;
    expect(w).toContain('SIGNALMESH JOURNAL · NOT BROKER-CONFIRMED'); expect(w).toContain('Not a live broker statement'); expect(w).not.toContain('BROKER · ACTUAL');
  });
});
