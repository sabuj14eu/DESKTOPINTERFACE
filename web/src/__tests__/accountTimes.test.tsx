/**
 * ACCOUNT FRESHNESS (account-snapshot-v1). The account panel, the status bar and the Account Information tab print TWO
 * separately labelled times — the reporter's last heartbeat, and the last balance / equity snapshot — and ONLINE is
 * never shown as more than "a reporter heartbeat inside SignalMesh's window". A time SignalMesh did not send reads
 * NOT SENT BY SIGNALMESH; it is never filled in.
 */
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import type { AccountView, Accounts } from '../api/types';
import { accounts, acct, notSent } from './accountFixtures';
import AccountSelector from '../components/AccountSelector';
import StatusBar from '../components/StatusBar';
import Terminal from '../components/Terminal';

afterEach(cleanup);
const tab = (a: AccountView | null, all: Accounts) => render(<Terminal symbol="GOLD" pollMs={600000} signals={[]} signalsErr="" tab="Account Information" onTab={() => undefined} onSignal={() => undefined}
  accounts={all} account={a} detail={null} detailErr="" />);

describe('Account Information tab', () => {
  it('shows the heartbeat and the balance / equity snapshot as two labelled lines, and names the source of the second', () => {
    const a = acct(); tab(a, accounts([a]));
    const info = screen.getByTestId('account-info').textContent!;
    expect(info).toContain("Reporter's last heartbeat"); expect(info).toContain('Last balance / equity snapshot from the broker');
    expect(screen.getByTestId('acct-heartbeat-at').textContent).toContain('2026-12-01 10:15 UTC');
    const snap = screen.getByTestId('acct-snapshot-at').textContent!;
    expect(snap).toContain('2026-12-01 10:15 UTC'); expect(snap).toContain('same heartbeat'); expect(snap).toContain('POST /api/v1/heartbeat/account');
    // the old single line and its unexplained NOT AVAILABLE are gone
    expect(info).not.toContain('Last successful account update'); expect(info).not.toContain('Connection status');
  });
  it('labels ONLINE as a reporter heartbeat inside SignalMesh\'s window — never a bare ONLINE', () => {
    const a = acct(); tab(a, accounts([a]));
    const st = screen.getByTestId('acct-heartbeat-state').textContent!;
    expect(st).toContain('REPORTER HEARTBEAT ONLINE'); expect(st).toContain("inside SignalMesh's own window"); expect(st).toContain('not a broker connection test');
  });
  it('prints NOT SENT BY SIGNALMESH for a time SignalMesh did not send, and no time', () => {
    const a = notSent(); tab(a, accounts([a]));
    expect(screen.getByTestId('acct-heartbeat-at').textContent).toBe('NOT SENT BY SIGNALMESH');
    const snap = screen.getByTestId('acct-snapshot-at').textContent!;
    expect(snap).toContain('NOT SENT BY SIGNALMESH'); expect(snap).not.toMatch(/\d{4}-\d{2}-\d{2}/);
  });
  it('a heartbeat with no established snapshot time keeps the two lines different', () => {
    const a = acct({ snapshot_at: null, snapshot_basis: 'NOT_SENT', snapshot_note: 'NOT SENT BY SIGNALMESH — the row carries no snapshot time' }); tab(a, accounts([a]));
    expect(screen.getByTestId('acct-heartbeat-at').textContent).toContain('2026-12-01 10:15 UTC');
    expect(screen.getByTestId('acct-snapshot-at').textContent).toContain('NOT SENT BY SIGNALMESH');
  });
  it('lists an account outside the heartbeat window with both times too', () => {
    const on = acct(); const off = acct({ id: 'mt5-b', login_masked: '••••1228', connection: 'OFFLINE', last_heartbeat: '2026-11-28T09:00:00+00:00', snapshot_at: '2026-11-28T09:00:00+00:00' });
    tab(on, accounts([on], [off]));
    const t = screen.getByTestId('offline-accounts').textContent!;
    expect(t).toContain("Reporter's last heartbeat"); expect(t).toContain('Balance / equity snapshot'); expect(t).toContain('OFFLINE'); expect(t).toContain('2026-11-28 09:00 UTC');
  });
  it('an account taken out of use reads INACTIVE — out of use, never OFFLINE, and is not painted as a fault', () => {
    const on = acct(); const idle = acct({ id: 'mt5-b', login_masked: '••••0001', connection: 'INACTIVE', last_heartbeat: '2026-09-15T21:42:00+00:00', snapshot_at: '2026-09-15T21:42:00+00:00',
      connection_basis: 'SignalMesh marks this account INACTIVE: taken out of use by its owner. It is not an expected heartbeat and it is not OFFLINE.' });
    tab(on, accounts([on], [idle]));
    const cell = screen.getByTestId('offline-accounts').querySelector('[data-connection="INACTIVE"]') as HTMLElement;
    expect(cell.textContent).toBe('INACTIVE — out of use'); expect(cell.className).toBe('dim'); expect(cell.title).toContain('not OFFLINE');
    expect(screen.getByTestId('offline-accounts').textContent).not.toContain('OFFLINE');
    expect(screen.getByTestId('offline-accounts').textContent).toContain('2026-09-15 21:42 UTC');       // its old balance carries its date
  });
});

describe('status bar', () => {
  it('prints the heartbeat word with its time and the snapshot time under its own label', () => {
    render(<StatusBar account={acct()} health={null} healthErr="" detail={null} />);
    expect(screen.getByTestId('sb-heartbeat').textContent).toContain('REPORTER HEARTBEAT ONLINE'); expect(screen.getByTestId('sb-heartbeat').textContent).toContain('2026-12-01 10:15 UTC');
    expect(screen.getByTestId('sb-snapshot').textContent).toContain('Balance/equity snapshot: 2026-12-01 10:15 UTC'); expect(screen.getByTestId('sb-snapshot').textContent).toContain('(same heartbeat)');
  });
  it('prints NOT SENT BY SIGNALMESH when neither time was sent', () => {
    render(<StatusBar account={notSent()} health={null} healthErr="" detail={null} />);
    expect(screen.getByTestId('sb-heartbeat').textContent).toContain('NOT SENT BY SIGNALMESH'); expect(screen.getByTestId('sb-snapshot').textContent).toContain('NOT SENT BY SIGNALMESH');
  });
});

describe('account selector', () => {
  it('lists each account with a labelled heartbeat and a labelled snapshot time', () => {
    const a = acct(); render(<AccountSelector data={accounts([a])} error="" selected={a} onSelect={() => undefined} />);
    expect(screen.getByTestId('acct-btn-heartbeat').getAttribute('title')).toContain('REPORTER HEARTBEAT ONLINE');
    fireEvent.click(screen.getByRole('button'));
    expect(screen.getByTestId('acct-option-heartbeat').textContent).toBe('● REPORTER HEARTBEAT ONLINE');
    expect(screen.getByTestId('acct-option-heartbeat-at').textContent).toBe('2026-12-01 10:15 UTC');
    expect(screen.getByTestId('acct-option-snapshot-at').textContent).toBe('2026-12-01 10:15 UTC · same heartbeat');
    expect(screen.getByTestId('account-selector').textContent).toContain('Accounts with a reporter heartbeat');
  });
});
