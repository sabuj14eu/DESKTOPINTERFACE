import { useEffect, useState } from 'react';
import type { AccountDetail, AccountView, Health } from '../api/types';
import { NO_BROKER, brokerReported, brokerShort, journalShort } from '../positions';
import { buildWord } from '../build';
import { fmtTs, money } from '../util';
import { EnvBadge, heartbeatAt, heartbeatBasis, heartbeatWord, snapshotAt } from './AccountSelector';

/** MT5-style status line: the SELECTED account's broker figures, and the data connection. */
export default function StatusBar({ account, health, healthErr, detail }: { account: AccountView | null; health: Health | null; healthErr: string; detail: AccountDetail | null }) {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => { const t = window.setInterval(() => setNow(new Date()), 1000); return () => window.clearInterval(t); }, []);
  const up = health?.upstream;
  const ok = !healthErr && !!up?.reachable && !!up?.ok;
  return (
    <div className="statusbar" data-testid="statusbar">
      {account ? <>
        <EnvBadge a={account} />
        <span title={account.field_sources.balance}>Balance: <b className="mono" data-testid="sb-balance">{money(account.balance, account.currency)}</b></span>
        <span title={account.field_sources.equity}>Equity: <b className="mono" data-testid="sb-equity">{money(account.equity, account.currency)}</b></span>
        <span title={account.field_sources.used_margin || 'the reporter did not send this field'}>Margin: <b className="mono">{money(account.used_margin, account.currency)}</b></span>
        <span title={account.field_sources.free_margin}>Free margin: <b className="mono">{money(account.free_margin, account.currency)}</b></span>
        <span title={account.field_sources.margin_level || 'the reporter did not send this field'}>Margin level: <b className="mono">{account.margin_level == null ? 'NOT AVAILABLE' : account.margin_level.toFixed(2) + ' %'}</b></span>
        <span data-testid="sb-heartbeat" className={account.connection === 'ONLINE' ? 'good' : 'bad'} title={`${heartbeatBasis(account)} · ${account.field_sources.last_heartbeat || 'no heartbeat time sent'}`}>● {heartbeatWord(account)} <span className="mono dim">{heartbeatAt(account)}</span></span>
        <span data-testid="sb-snapshot" title={account.field_sources.snapshot_at || account.snapshot_note}>Balance/equity snapshot: <b className={`mono ${account.snapshot_at ? '' : 'warn'}`}>{snapshotAt(account)}</b>{account.snapshot_basis === 'SAME_HEARTBEAT' ? <span className="dim"> (same heartbeat)</span> : null}</span>
        {/* position-source-v1: the broker's own figures and SignalMesh's journal counts are two labelled items, never one */}
        {detail && (brokerReported(detail.broker_positions) || brokerReported(detail.broker_orders)
          ? <span data-testid="sb-broker-positions" title={`${detail.broker_positions?.note || detail.broker_positions?.source || NO_BROKER.position} · ${detail.broker_orders?.note || detail.broker_orders?.source || NO_BROKER.order}`}>Broker-confirmed: positions <b>{brokerShort(detail.broker_positions)}</b> · pending orders <b>{brokerShort(detail.broker_orders)}</b></span>
          : <span data-testid="sb-broker-positions" className="warn" title={NO_BROKER.order}>Broker-confirmed positions / pending orders: <b>{NO_BROKER.position}</b></span>)}
        {detail && <span data-testid="sb-journal-positions" className="dim" title={`${detail.journal_positions?.source ?? ''} — not broker-confirmed`}>SignalMesh journal: positions <b>{journalShort(detail.journal_positions)}</b> · orders <b>{journalShort(detail.journal_orders)}</b></span>}
      </> : <span className="muted">No account with a reporter heartbeat inside SignalMesh&apos;s window — broker figures are not shown.</span>}
      <span style={{ flex: 1 }} />
      <span className={ok ? 'good' : 'bad'}>● {ok ? 'SignalMesh connected' : healthErr ? 'adapter unreachable' : 'SignalMesh not ready'}</span>
      <span className="dim" data-testid="sb-version">{health?.build ? `${health.build.label} · ${buildWord(health.build)} · ${health.build.environment} · deployed ${fmtTs(health.build.started_at)}` : '—'} · read-only</span>
      <span className="mono dim">{now.toISOString().slice(11, 19)} UTC</span>
    </div>
  );
}
