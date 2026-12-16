import SenderCardsView from './SenderCards';
import { useState } from 'react';
import { api } from '../api/client';
import type { AccountDetail, AccountView, Accounts, BrokerRow, SignalRef, TradeRow, TradeSender } from '../api/types';
import { countOf, fmtAge, fmtTs, money, oldWord, orNA, px, sourceTone, sourceWord, toneOf, usePoll } from '../util';
import { EnvBadge, NOT_SENT, heartbeatAt, heartbeatBasis, heartbeatWord, snapshotAt, typeLabel, INACTIVE_WORD } from './AccountSelector';
import JournalTab from './JournalTab';
import { type Kind, NO_BROKER, brokerReported, brokerSet, brokerWord, journalSet, journalShort, journalWord } from '../positions';
import { CallLedgerTab, MarketOutlookTab, TurningPointTab } from './OutlookTabs';
import LimitChecklistTab from './LimitChecklistTab';
import EvidenceReportTab from './EvidenceReportTab';
import EventsTable from './EventsTable';
import { type ExecReadiness, ExecutionLine, type Gate, GateList, type MacroReading, type ReadinessRow, ReadinessSummary } from './Readiness';

export const TABS = ['Active Signals', 'Pending Setups', 'Open Positions', 'Pending Orders', 'Trade History', 'Performance', 'News & Events', 'Market Outlook', 'Call Ledger', 'Turning Point', 'Limit Checklist', 'Evidence Report', 'Data Sources', 'Account Information', 'Forecast Journal', 'System Health'] as const;
export type Tab = typeof TABS[number];
// which side of the wall each tab is on: SignalMesh's recommendations, the broker's own records, SignalMesh's journal of what the
// reporter posted, or the terminal's own studies. Open Positions / Pending Orders are 'broker' ONLY while the adapter says the
// broker's own set was reported (see sideOf); otherwise they are the journal's.
type Side = 'signal' | 'broker' | 'journal' | 'info' | 'study';
const SIDE: Record<Tab, Side> = { 'Active Signals': 'signal', 'Pending Setups': 'signal', 'Open Positions': 'journal', 'Pending Orders': 'journal',
  'Trade History': 'journal', Performance: 'info', 'News & Events': 'info', 'Market Outlook': 'signal', 'Call Ledger': 'signal', 'Turning Point': 'signal', 'Limit Checklist': 'study', 'Evidence Report': 'study', 'Data Sources': 'info', 'Account Information': 'broker', 'Forecast Journal': 'study', 'System Health': 'info' };

interface Props {
  symbol: string; pollMs: number; signals: SignalRef[]; signalsErr: string; tab: string; onTab: (t: Tab) => void; onSignal: (id: string) => void; onHide?: () => void;
  accounts: Accounts | null; account: AccountView | null; detail: AccountDetail | null; detailErr: string;
}

export default function Terminal({ symbol, pollMs, signals, signalsErr, tab: tabIn, onTab, onSignal, onHide, accounts, account, detail, detailErr }: Props) {
  const tab: Tab = (TABS as readonly string[]).includes(tabIn) ? (tabIn as Tab) : 'Active Signals';
  const d = detail && detail.account?.id === account?.id ? detail : null;
  const count: Partial<Record<Tab, number>> = { 'Active Signals': signals.filter((s) => s.bucket === 'ACTIVE').length, 'Pending Setups': signals.filter((s) => s.bucket === 'PENDING').length };
  // the badge of a positions / orders tab NAMES its source: "broker N" only when the broker's own set was reported, else "journal N"
  const kindOf = (t: Tab): Kind | null => (t === 'Open Positions' ? 'position' : t === 'Pending Orders' ? 'order' : null);
  const sideOf = (t: Tab): Side => { const k = kindOf(t); return k && brokerReported(brokerSet(d, k)) ? 'broker' : SIDE[t]; };
  const badge = (t: Tab) => {
    const k = kindOf(t);
    if (!k) return count[t] != null ? <span className="cnt">{count[t]}</span> : null;
    if (!d) return null;
    const b = brokerSet(d, k), j = journalSet(d, k);
    return brokerReported(b) ? <span className="cnt" data-testid={`tab-count-${k}s`} title={b!.source}>broker {b!.count}</span>
      : <span className="cnt" data-testid={`tab-count-${k}s`} title={`SignalMesh journal rows — not broker-confirmed. Broker-confirmed: ${NO_BROKER[k]}`}>journal {journalShort(j)}</span>;
  };
  return (
    <div className="bottom" data-testid="toolbox">
      <div className="tabbody">
        {tab === 'Active Signals' && <><Wall side="signal">Plans of every sender whose row reads approved or executed within 12h — the <b>Sender</b> column says whose. Only a v18 row is the brain's. <b>Not broker orders.</b> Click a row for its origin and how far it really got.</Wall>
          <SignalTable rows={signals.filter((s) => s.bucket === 'ACTIVE')} err={signalsErr} onSignal={onSignal} empty="no ACTIVE signal (approved/executed within 12h) — the engine has nothing current" /></>}
        {tab === 'Pending Setups' && <PendingTab signals={signals} err={signalsErr} symbol={symbol} pollMs={pollMs} onSignal={onSignal} />}
        {tab === 'Open Positions' && <BrokerRows kind="position" account={account} detail={d} err={detailErr} />}
        {tab === 'Pending Orders' && <BrokerRows kind="order" account={account} detail={d} err={detailErr} />}
        {tab === 'Trade History' && <TradesTab pollMs={pollMs} signals={signals} signalsErr={signalsErr} onSignal={onSignal} />}
        {tab === 'Performance' && <PerformanceTab pollMs={pollMs} />}
        {tab === 'News & Events' && <NewsTab symbol={symbol} pollMs={pollMs} />}
        {tab === 'Market Outlook' && <MarketOutlookTab symbol={symbol} pollMs={pollMs} />}
        {tab === 'Call Ledger' && <CallLedgerTab pollMs={pollMs} />}
        {tab === 'Turning Point' && <TurningPointTab pollMs={pollMs} />}
        {tab === 'Limit Checklist' && <LimitChecklistTab symbol={symbol} pollMs={pollMs} />}
        {tab === 'Evidence Report' && <EvidenceReportTab symbol={symbol} pollMs={pollMs} />}
        {tab === 'Data Sources' && <SourcesTab pollMs={pollMs} />}
        {tab === 'Account Information' && <AccountTab accounts={accounts} account={account} detail={d} err={detailErr} />}
        {tab === 'Forecast Journal' && <JournalTab pollMs={pollMs} />}
        {tab === 'System Health' && <SystemTab pollMs={pollMs} />}
      </div>
      <div className="tabs" role="tablist">
        {TABS.map((t) => <button key={t} role="tab" aria-selected={t === tab} className={(t === tab ? 'on ' : '') + sideOf(t)} onClick={() => onTab(t)}>{t}{badge(t)}</button>)}
        <span style={{ flex: 1 }} />
        {onHide && <button onClick={onHide} title="hide the Toolbox (Ctrl+T)" aria-label="Hide toolbox">▾ hide</button>}
      </div>
    </div>
  );
}

/** Who sent a trade: the sensor and its engine, as SignalMesh's trade row names them. Nothing is inferred when it names none. */
export function Sender({ s }: { s?: TradeSender | null }) {
  if (!s || !(s.sensor_system || s.engine || s.route)) return <span className="dim" title="SignalMesh's trade row names no sender for this trade">not stated</span>;
  // a sender SignalMesh names only by its route (no sensor, no engine): print the route, and say the rest is not stated
  if (!(s.sensor_system || s.engine)) return <span data-testid="trade-sender" title={`SignalMesh names the route only — sensor and engine not stated · ${s.rule ?? ''}`}><span className="dim">route</span> <b>{s.route}</b></span>;
  return <span data-testid="trade-sender" title={`route ${s.route ?? 'not stated'} · read by SignalMesh's ${s.rule ?? 'own rule'} — the terminal infers nothing`}><b>{s.sensor_system ?? 'sensor not stated'}</b>{s.engine ? <span className="dim"> · {s.engine}</span> : null}</span>;
}

// THE WALL. Three sides, never one word for two of them: a SignalMesh recommendation, a broker fact (only what the broker's own
// report produced), and SignalMesh's journal of what the MT5 reporter posted (a record kept by SignalMesh — not broker-confirmed).
const WALL_TAG = { signal: 'SIGNALMESH · RECOMMENDATION', broker: 'BROKER · ACTUAL', journal: 'SIGNALMESH JOURNAL · NOT BROKER-CONFIRMED' } as const;
function Wall({ side, children, testid }: { side: keyof typeof WALL_TAG; children: React.ReactNode; testid?: string }) {
  return <div className={`wall ${side}`} data-testid={testid}><span className="tag">{WALL_TAG[side]}</span> {children}</div>;
}

/** What SignalMesh's own status says about execution — never more than it says. */
export const execWord = (s: SignalRef) => (s.status === 'executed' || s.status === 'closed' ? `SignalMesh: ${s.status}` : s.status === 'rejected' || s.status === 'cancelled' ? s.status : 'NOT EXECUTED');

function SignalTable({ rows, err, empty, onSignal }: { rows: SignalRef[]; err: string; empty: string; onSignal: (id: string) => void }) {
  if (err) return <div className="note bad">{err}</div>;
  if (!rows.length) return <div className="note">{empty}</div>;
  return (
    <table className="grid" data-testid="signal-table">
      <thead><tr><th>Signal</th><th title="who sent the row — from its own system field, nothing else (signal-sender-v1). Only a v18 row is the brain's">Sender</th><th>Symbol</th><th>TF</th><th>Dir</th><th>Entry</th><th>SL</th><th>TP1</th><th>TP2</th><th>R:R</th><th>Grade</th><th>Conf</th><th>Council</th><th>Signal status</th><th>Broker execution</th><th>Age</th><th>Created (UTC)</th></tr></thead>
      <tbody>{rows.map((s) => (
        <tr key={s.signal_id} className="row" onClick={() => onSignal(s.signal_id)} title="open the full signal information">
          <td className="mono accent">{s.signal_id}</td><td data-testid="signal-sender" className={s.sender?.brain ? '' : 'warn'} title={`system ${s.system || 'empty'} · ${s.sender?.note ?? ''}`}>{s.sender?.name ?? (s.system || 'UNKNOWN')}</td><td><b>{s.symbol}</b></td><td>{s.tf}</td>
          <td className={toneOf(s.direction)}><b>{s.direction}</b></td>
          <td className="mono">{s.entry ?? '—'}</td><td className="mono">{s.sl ?? '—'}</td><td className="mono">{s.tp1 ?? '—'}</td><td className="mono">{s.tp2 ?? '—'}</td>
          <td className="mono">{s.rr ?? '—'}</td><td>{s.grade || '—'}</td><td>{s.confidence ?? '—'}</td>
          <td title={s.sender && !s.sender.brain ? 'not judged by the council — the sender\'s own row' : undefined}>{s.council_total ? `${s.council_approve}/${s.council_total}` : s.sender && !s.sender.brain ? <span className="dim">not judged</span> : '—'}</td>
          <td><span className={`pill ${toneOf(s.bucket)}`}>{s.status}{s.stale ? ' · EXPIRED' : ''}</span></td>
          <td><span className={`pill ${s.status === 'executed' || s.status === 'closed' ? 'warn' : 'muted'}`} title={s.status === 'executed' || s.status === 'closed' ? "SignalMesh's own status word — open the signal to see whether a broker trade is linked" : 'this is a recommendation; no order was recorded for it'}>{execWord(s)}</span></td>
          <td>{s.age_h != null ? `${s.age_h}h` : '—'}</td><td className="dim">{fmtTs(s.created_at)}</td>
        </tr>))}</tbody>
    </table>
  );
}

function PendingTab({ signals, err, symbol, pollMs, onSignal }: { signals: SignalRef[]; err: string; symbol: string; pollMs: number; onSignal: (id: string) => void }) {
  const { data } = usePoll(() => api.decision(symbol), pollMs, [symbol]);
  const lane = data?.lane;
  return (
    <>
      <Wall side="signal">Plans whose row still reads pending — a v18 row waits for the council; an EA's row is the EA's own. <b>Not broker pending orders</b> — pending orders (broker-confirmed and SignalMesh journal, kept apart) are under Pending Orders.</Wall>
      <div className="note">
        <b>Desk lane candidate ({symbol}, engine {lane?.engine || '?'}):</b> {lane ? <>{lane.decision} · {lane.stage}{lane.reasons.length ? ` · ${lane.reasons.join(', ')}` : ''} — {lane.confirmation_text}
          {lane.entry != null && <> · entry <span className="mono">{px(lane.entry, data?.decimals)}</span> SL <span className="mono">{px(lane.sl, data?.decimals)}</span> TP1 <span className="mono">{px(lane.tp1, data?.decimals)}</span></>}</> : '…'}
        <span className="dim"> · PAPER research — never an executable plan</span>
      </div>
      <SignalTable rows={signals.filter((s) => s.bucket === 'PENDING')} err={err} onSignal={onSignal} empty="no PENDING signal candidate within 12h" />
    </>
  );
}

function AccountLine({ a }: { a: AccountView }) {
  return <><EnvBadge a={a} /> <b>{typeLabel(a)}</b> <span className="mono">{a.login_masked ?? ''}</span>{a.server ? ` · ${a.server}` : ''}</>;
}

function RowsTable({ kind, rows, testid, source, empty, loading }: { kind: Kind; rows: BrokerRow[]; testid: string; source: 'BROKER_REPORTED' | 'SIGNALMESH_JOURNAL'; empty: string; loading?: boolean }) {
  return (
    <table className="grid" data-testid={testid} data-kind={source}>
      <thead><tr><th>Ticket</th><th>Symbol</th><th>Dir</th>{kind === 'order' && <th>Type</th>}<th>Lots</th><th>{kind === 'position' ? 'Open price' : 'Order price'}</th><th>SL</th><th>TP</th>{kind === 'position' && <th>Floating P/L</th>}<th>{kind === 'position' ? 'Opened (UTC)' : 'Placed (UTC)'}</th><th>Linked signal</th><th title="the sensor and engine that sent the trade, when SignalMesh names them">Sender</th></tr></thead>
      <tbody>{rows.map((r, i) => (
        <tr key={String(r.ticket ?? i)}><td className="mono">{r.ticket ?? '—'}</td><td><b>{r.symbol}</b></td><td className={toneOf(r.direction)}><b>{r.direction ?? '—'}</b></td>{kind === 'order' && <td>{r.order_type ?? '—'}</td>}
          <td className="mono">{r.lots ?? '—'}</td><td className="mono">{r.entry ?? '—'}</td><td className="mono">{r.sl ?? '—'}</td><td className="mono">{r.tp ?? '—'}</td>
          {kind === 'position' && <td className={`mono ${r.profit == null ? 'dim' : r.profit >= 0 ? 'good' : 'bad'}`}>{r.profit ?? '—'}</td>}
          <td className="dim">{fmtTs(r.time)}{oldWord(r.time) ? <span data-testid="row-age"> · {oldWord(r.time)}</span> : null}</td><td className="mono">{r.signal_id ?? <span className="dim" title="the row names no signal">none stated</span>}</td><td><Sender s={r.sender} /></td></tr>))}
        {!loading && !rows.length && <tr><td colSpan={12} className="dim">{empty}</td></tr>}
        {loading && <tr><td colSpan={12} className="dim">loading…</td></tr>}
      </tbody>
    </table>
  );
}

/** Open Positions / Pending Orders. TWO walls, always both: what the broker's own report confirmed (NOT AVAILABLE — never 0 — when
 *  SignalMesh sends no such report), and what SignalMesh's journal holds. The journal rows never sit under the broker heading. */
function BrokerRows({ kind, account, detail, err }: { kind: Kind; account: AccountView | null; detail: AccountDetail | null; err: string }) {
  const what = kind === 'position' ? 'open positions' : 'pending orders';
  const jwhat = kind === 'position' ? 'positions' : 'orders';
  if (!account) return <><Wall side="broker" testid={`broker-confirmed-${kind}s`}>Broker-confirmed {what}: <b className="warn">NOT AVAILABLE — no account with a reporter heartbeat is selected</b>.</Wall>
    <Wall side="journal" testid={`journal-${kind}s-wall`}>SignalMesh journal {jwhat}: <b className="warn">NOT AVAILABLE — no account is selected</b>.</Wall>
    <div className="note">No account has a reporter heartbeat inside SignalMesh&apos;s window, so neither broker-confirmed {what} nor SignalMesh journal {jwhat} are shown. SignalMesh signals are under Active Signals.</div></>;
  const b = brokerSet(detail, kind), j = journalSet(detail, kind);
  const reported = brokerReported(b);
  const jrows: BrokerRow[] = j?.rows ?? [];
  return (
    <>
      <Wall side="broker" testid={`broker-confirmed-${kind}s`}>Broker-confirmed {what} on <AccountLine a={account} />: {!detail ? '…' : reported
        ? <><b data-testid={`broker-confirmed-${kind}s-count`}>{b!.count}</b> <span className="dim">source: {b!.source} · {b!.as_of ? `as of ${fmtTs(b!.as_of)}` : 'the row names no time for this list'}</span></>
        : <b className="warn" data-testid={`broker-confirmed-${kind}s-count`}>{brokerWord(b, kind)}</b>}. <b>Not SignalMesh signals.</b></Wall>
      {reported && <RowsTable kind={kind} rows={b!.rows} testid={`broker-${kind}s`} source="BROKER_REPORTED" empty={`the broker's reported set of ${what} is empty`} />}
      <Wall side="journal" testid={`journal-${kind}s-wall`}>SignalMesh journal {jwhat} for <AccountLine a={account} />: <b data-testid={`journal-${kind}s-count`}>{detail ? journalWord(j) : '…'}</b> — SignalMesh&apos;s own record of what the MT5 reporter posted, each row the last status reported for its ticket. <b>Not broker-confirmed {what}</b>, and not SignalMesh signals. <span className="dim">source: {j?.source ?? '…'}</span></Wall>
      {err && <div className="note bad">{err}</div>}
      {j?.note && <div className="note warn">{j.note}</div>}
      <div data-testid={`journal-${kind}s`}>
        {/* the table keeps its old test id while its rows are the journal's (it IS detail.positions / detail.orders); data-kind says which kind they are */}
        <RowsTable kind={kind} rows={jrows} testid={reported ? `journal-${kind}s-table` : `broker-${kind}s`} source="SIGNALMESH_JOURNAL" loading={!detail && !err}
          empty={j && j.count == null ? `SignalMesh journal ${jwhat}: not known for this account` : `no SignalMesh journal ${jwhat} for this account — a journal count, not a broker statement`} />
      </div>
    </>
  );
}

function AccountTab({ accounts, account, detail, err }: { accounts: Accounts | null; account: AccountView | null; detail: AccountDetail | null; err: string }) {
  const off = accounts?.disconnected ?? [];
  if (!account) return (
    <div style={{ padding: '4px 10px' }}>
      <Wall side="broker">Broker-reported account values.</Wall>
      <div className="note"><b>No broker account has a reporter heartbeat inside SignalMesh&apos;s window.</b> {accounts?.note}</div>
      {off.length > 0 && <OfflineTable rows={off} />}
    </div>);
  const a = account; const src = (k: string) => a.field_sources[k] || 'the reporter did not send this field';
  const cell = (label: string, key: keyof AccountView, text: string, tone = '') => (
    <span className="stat" key={label} title={src(String(key))} data-field={String(key)}><span className="k">{label}</span><span className={`v ${a[key] == null ? 'na' : tone}`}>{text}</span></span>);
  const pl = a.floating_pnl;
  return (
    <div style={{ padding: '4px 10px' }} data-testid="account-info">
      <Wall side="broker">Balance, equity and margin the MT5 reporter read from the broker for <AccountLine a={a} />, as SignalMesh stored them. <b>Not SignalMesh calculations.</b> Positions and orders are listed by source below.</Wall>
      {a.combined && <div className="note bad" style={{ fontWeight: 700 }}>{a.notes[0]}</div>}
      <div className="kv wide" style={{ margin: '6px 0' }}>
        <span className="k">Broker</span><span>{orNA(a.broker)}</span>
        <span className="k">Account type</span><span><EnvBadge a={a} /> {typeLabel(a)}</span>
        <span className="k">Account identifier</span><span className="mono">{orNA(a.login_masked)} <span className="dim">(masked)</span></span>
        <span className="k">Server</span><span>{orNA(a.server)}</span>
        <span className="k">Reporter heartbeat status</span><span data-testid="acct-heartbeat-state"><b className={a.connection === 'ONLINE' ? 'good' : a.connection === 'INACTIVE' ? 'dim' : 'bad'}>● {heartbeatWord(a)}{a.combined ? ` (${a.online_in_total}/${a.accounts_in_total} accounts)` : ''}</b><span className="dim"> — {heartbeatBasis(a)}</span></span>
        <span className="k">Reporter&apos;s last heartbeat</span><span data-testid="acct-heartbeat-at" title={a.field_sources.last_heartbeat || 'SignalMesh sent no heartbeat time for this entry'}>{a.last_heartbeat ? <>{heartbeatAt(a)}<span className="dim"> · when the MT5 reporter last reached SignalMesh</span></> : <span className="warn">{NOT_SENT}</span>}</span>
        <span className="k">Last balance / equity snapshot from the broker</span><span data-testid="acct-snapshot-at" title={a.field_sources.snapshot_at || a.snapshot_note}>{a.snapshot_at ? <>{snapshotAt(a)}<span className="dim"> · source: {a.snapshot_note}</span></> : <><span className="warn">{NOT_SENT}</span>{a.snapshot_note ? <span className="dim"> · {a.snapshot_note.replace(NOT_SENT + ' — ', '')}</span> : null}</>}</span>
        <span className="k">Terminal last read SignalMesh</span><span className="dim" data-testid="acct-read-at">{fmtTs(detail?.read_at ?? accounts?.read_at)}</span>
      </div>
      <div>
        {cell('Balance', 'balance', money(a.balance, a.currency))}{cell('Equity', 'equity', money(a.equity, a.currency))}
        {cell('Floating P/L', 'floating_pnl', money(pl, a.currency), pl == null ? '' : pl >= 0 ? 'good' : 'bad')}
        {cell('Used margin', 'used_margin', money(a.used_margin, a.currency))}{cell('Free margin', 'free_margin', money(a.free_margin, a.currency))}
        {cell('Margin level', 'margin_level', a.margin_level == null ? 'NOT AVAILABLE' : `${a.margin_level.toFixed(2)} %`)}
      </div>
      <div data-testid="acct-position-sources">
        {(['position', 'order'] as const).map((k) => { const b = brokerSet(detail, k); return (
          <span className="stat" key={'b' + k} data-testid={`acct-broker-${k}s`} title={b?.source}><span className="k">Broker-confirmed {k === 'position' ? 'open positions' : 'pending orders'}</span><span className={`v ${brokerReported(b) ? '' : 'na'}`}>{detail ? brokerWord(b, k) : '…'}</span></span>); })}
        {(['position', 'order'] as const).map((k) => { const j = journalSet(detail, k); return (
          <span className="stat" key={'j' + k} data-testid={`acct-journal-${k}s`} title={j?.source}><span className="k">SignalMesh journal {k === 'position' ? 'positions' : 'orders'}</span><span className={`v ${j && j.count != null ? '' : 'na'}`}>{detail ? journalWord(j) : '…'}</span></span>); })}
        <span className="stat" title={detail?.closed_source}><span className="k">SignalMesh journal closed trades</span><span className="v">{detail ? detail.closed.length : '…'}</span></span>
      </div>
      {err && <div className="note bad">{err}</div>}
      <div className="note" style={{ paddingLeft: 0 }}>Source: {a.source}. NOT AVAILABLE means the MT5 reporter does not provide that field through SignalMesh — it is never filled with a calculation.</div>
      {a.notes.slice(a.combined ? 1 : 0).map((n, i) => <div key={i} className="note dim" style={{ paddingLeft: 0 }}>{n}</div>)}
      {detail && <div className="note dim" style={{ paddingLeft: 0 }} data-testid="acct-position-rule">{detail.position_rule} · closed: {detail.closed_source}</div>}
      {accounts && <div className="note dim" style={{ paddingLeft: 0 }}>{accounts.note} · {accounts.rule}</div>}
      {accounts?.snapshot_rule && <div className="note dim" style={{ paddingLeft: 0 }}>{accounts.snapshot_rule}</div>}
      {off.length > 0 && <OfflineTable rows={off} />}
    </div>
  );
}

function OfflineTable({ rows }: { rows: AccountView[] }) {
  return <><div className="note" style={{ paddingLeft: 0 }}><b>Known accounts without a reporter heartbeat inside SignalMesh&apos;s window, or taken out of use</b> (last reported values, of the date of the last heartbeat; not selectable):</div>
    <table className="grid" style={{ width: 'auto' }} data-testid="offline-accounts"><thead><tr><th>Type</th><th>Account</th><th>Server</th><th>Reporter heartbeat</th><th>Reporter&apos;s last heartbeat</th><th>Balance / equity snapshot</th><th>Last balance</th><th>Last equity</th></tr></thead>
      <tbody>{rows.map((a) => <tr key={a.id}><td><EnvBadge a={a} /> {typeLabel(a)}</td><td className="mono">{orNA(a.login_masked)}</td><td>{orNA(a.server)}</td><td className={a.connection === 'INACTIVE' ? 'dim' : 'bad'} data-connection={a.connection} title={heartbeatBasis(a)}>{a.connection === 'INACTIVE' ? INACTIVE_WORD : a.connection}</td><td className="dim">{heartbeatAt(a)}</td><td className="dim" title={a.snapshot_note}>{snapshotAt(a)}</td><td className="mono">{money(a.balance, a.currency)}</td><td className="mono">{money(a.equity, a.currency)}</td></tr>)}</tbody></table></>;
}

function TradesTab({ pollMs, signals, signalsErr, onSignal }: { pollMs: number; signals: SignalRef[]; signalsErr: string; onSignal: (id: string) => void }) {
  const [status, setStatus] = useState('all');
  const [view, setView] = useState<'trades' | 'plans'>('trades');
  const { data, error } = usePoll(() => api.trades(status), pollMs, [status]);
  const rows: TradeRow[] = data?.rows ?? [];
  const history = signals.filter((s) => s.bucket === 'EXPIRED' || s.bucket === 'REJECTED' || s.bucket === 'OTHER');
  const switcher = <span><button className={view === 'trades' ? 'on' : ''} onClick={() => setView('trades')} style={{ marginRight: 4 }}>journal trades</button><button className={view === 'plans' ? 'on' : ''} onClick={() => setView('plans')} style={{ marginRight: 10 }}>expired & rejected signals ({history.length})</button></span>;
  if (view === 'plans') {
    return (
      <>
        <Wall side="signal">Signals past the 12h lifecycle or rejected (by the brain for a v18 row; on its own row for an EA) — history. <b>Never executed trades.</b></Wall>
        <div className="note">{switcher}</div>
        <SignalTable rows={history} err={signalsErr} onSignal={onSignal} empty="no expired or rejected signals" />
      </>
    );
  }
  return (
    <>
      <Wall side="journal" testid="trades-wall">Trades the MT5 reporter posted to SignalMesh, as SignalMesh&apos;s journal keeps them — each row the last status reported for its ticket. <b>Not a live broker statement</b>, and not SignalMesh signals. <span className="dim">{data?.scope}</span></Wall>
      <div className="note">{switcher}
        {['all', 'open', 'closed'].map((s) => <button key={s} className={s === status ? 'on' : ''} onClick={() => setStatus(s)} style={{ marginRight: 4 }}>{s}</button>)} <span className="dim">{data?.source}</span></div>
      {error && <div className="note bad">{error}</div>}
      <table className="grid">
        <thead><tr><th>#</th><th>Account</th><th>Symbol</th><th>Dir</th><th>Lots</th><th>Entry</th><th>Exit</th><th>SL</th><th>TP</th><th>Status</th><th>P/L</th><th>Session</th><th>Open (UTC)</th><th>Close (UTC)</th><th>Linked signal</th><th title="the sensor and engine that sent the trade, when SignalMesh names them">Sender</th></tr></thead>
        <tbody>{rows.map((t) => (
          <tr key={t.id}><td className="dim">{t.id}</td><td className="mono dim" title="present only when the journal row carries an account">{t.account_masked ?? 'not stated'}</td><td><b>{t.symbol}</b></td><td className={toneOf(t.direction)}>{t.direction}</td><td className="mono">{t.lots}</td>
            <td className="mono">{t.entry ?? '—'}</td><td className="mono">{t.exit ?? '—'}</td><td className="mono">{t.sl ?? '—'}</td><td className="mono">{t.tp ?? '—'}</td>
            <td><span className={`pill ${t.status === 'open' ? 'good' : t.status === 'pending' ? 'warn' : 'muted'}`}>{t.status}</span></td>
            <td className={`mono ${t.profit == null ? 'dim' : t.profit >= 0 ? 'good' : 'bad'}`}>{t.profit ?? '—'}</td><td>{t.session}</td>
            <td className="dim">{fmtTs(t.open_time)}</td><td className="dim">{fmtTs(t.close_time)}</td>
            <td className="mono">{t.signal_id ? <a onClick={() => onSignal(t.signal_id!)}>{t.signal_id}</a> : <span className="dim" title="the journal row names no signal">none stated</span>}</td><td><Sender s={t.sender} /></td></tr>))}
          {!rows.length && !error && <tr><td colSpan={16} className="dim">no trades reported</td></tr>}
        </tbody>
      </table>
    </>
  );
}

function PerformanceTab({ pollMs }: { pollMs: number }) {
  const { data, error } = usePoll(() => api.performance(), pollMs * 4);
  if (error) return <div className="note bad">{error}</div>;
  if (!data) return <div className="note">loading…</div>;
  const s = data.stats as Record<string, number | boolean | Record<string, number> | null>;
  const p = data.portfolio as Record<string, number>;
  const num = (k: string) => { const v = s[k]; return typeof v === 'number' ? v : null; };
  const bucket = (k: string) => (s[k] && typeof s[k] === 'object' ? (s[k] as Record<string, number>) : {});
  return (
    <div style={{ padding: '4px 10px' }}>
      <div>
        {[['Closed trades', num('count')], ['Profit factor', num('profit_factor')], ['Expectancy', num('expectancy')], ['Avg R:R', num('avg_rr')],
          ['Total P/L', num('total_profit')], ['Today', num('today_profit')], ['Week', num('weekly_profit')], ['Month', num('monthly_profit')], ['Max DD %', num('max_drawdown')], ['Current DD %', num('current_dd')], ['Consec. losses', num('consecutive_losses')]]
          .map(([k, v]) => <span className="stat" key={String(k)}><span className="k">{k}</span><span className={`v ${typeof v === 'number' && String(k).match(/P\/L|Today|Week|Month|Expectancy/) ? (v >= 0 ? 'good' : 'bad') : ''}`}>{v ?? '—'}</span></span>)}
      </div>
      <div className={s.low_sample ? 'warn' : 'dim'} style={{ marginBottom: 6 }}>{s.low_sample ? `LOW SAMPLE (n < ${s.min_sample}) — ` : ''}{data.evidence_law}</div>
      <div className="dim" style={{ marginBottom: 4 }}>Account money results — SignalMesh analytics over closed trades, every sender together ({String(p.accounts ?? '—')} account(s) reporting). Broker balance, equity and margin are per account under <b>Account Information</b>.</div>
      <div className="dim" style={{ marginTop: 10, marginBottom: 2 }} data-testid="no-pooled-rate">No single win rate is printed for the account: it pooled every sender into one number with no break-even beside it. Win rates are below, by sender and by line.</div>
      <SenderCardsView s={data.senders} />
      <div className="dim" style={{ marginTop: 10 }}><b>Account money by symbol, session, weekday and month</b> — every sender together</div>
      <div style={{ display: 'flex', gap: 30, flexWrap: 'wrap', marginTop: 6 }}>
        {(['by_symbol', 'by_session', 'by_weekday', 'monthly_returns'] as const).map((k) => (
          <table className="grid" key={k} style={{ width: 'auto' }}><thead><tr><th>{k.replace('_', ' ')}</th><th>P/L</th></tr></thead>
            <tbody>{Object.entries(bucket(k)).map(([n, v]) => <tr key={n}><td>{n}</td><td className={`mono ${v >= 0 ? 'good' : 'bad'}`}>{v}</td></tr>)}</tbody></table>))}
      </div>
      <div className="dim" style={{ marginTop: 6 }}>as of {fmtTs(data.as_of)} · SignalMesh analytics.full_report, verbatim</div>
    </div>
  );
}

/** News & Events: what the tab always showed, then the economic calendar as a table (where the chart card's "See all economic events" lands). */
function NewsTab({ symbol, pollMs }: { symbol: string; pollMs: number }) {
  return <><NewsBoard symbol={symbol} pollMs={pollMs} /><EventsTable symbol={symbol} /></>;
}

function NewsBoard({ symbol, pollMs }: { symbol: string; pollMs: number }) {
  const { data, error } = usePoll(() => api.news(symbol), pollMs * 2, [symbol]);
  if (error) return <div className="note bad">{error}</div>;
  if (!data) return <div className="note">loading…</div>;
  const st = data.state as { calendar?: Record<string, unknown>; rows?: Array<Record<string, unknown>>; error?: string };
  const ev = (data.events_next_12h as Array<{ title: string; impact: string; in_min: number }>) ?? [];
  const facts = data.facts as { feed?: { state?: string; note?: string }; facts?: Array<Record<string, unknown>>; covered?: boolean; error?: string };
  const macro = data.macro as { calendar?: Record<string, unknown>; usd_rows?: unknown; coverage?: unknown; error?: string };
  const cal = st?.calendar ?? {};
  return (
    <div style={{ padding: '4px 10px' }}>
      <div className="note" style={{ padding: '4px 0' }}><b>Calendar (news-state-v1):</b> last post {fmtTs(cal.last_post_at as string)} · age {fmtAge(cal.age_min as number)} / max {fmtAge(cal.max_age_min as number)} · events 24h ahead {String(cal.events_24h_ahead ?? '—')} (high {String(cal.high_24h_ahead ?? '—')}) · source {String(cal.source ?? '—')}{st?.error ? <span className="bad"> · {st.error}</span> : null}</div>
      <table className="grid"><thead><tr><th>Symbol</th><th>State</th><th>Reason</th><th>Next high</th><th>Expires</th></tr></thead>
        <tbody>{(st?.rows ?? []).map((r) => {
          const nh = r.next_high as { title?: string; in_min?: number } | null;
          return <tr key={String(r.symbol)}><td><b>{String(r.symbol)}</b></td><td><span className={`pill ${toneOf(String(r.state))}`}>{String(r.state)}</span></td><td className="muted">{String(r.reason ?? '')}</td><td>{nh ? `${nh.title} in ${nh.in_min}m` : '—'}</td><td className="dim">{fmtTs(r.expires_at as string)}</td></tr>;
        })}</tbody></table>
      <div className="note" style={{ padding: '6px 0 2px' }}><b>Events next 12h for {symbol}:</b> {ev.length ? ev.map((e, i) => <span key={i} className={toneOf(e.impact)} style={{ marginRight: 10 }}>{e.title} · {e.impact} · in {e.in_min}m</span>) : <span className="dim">none mapped</span>}</div>
      <div className="note" style={{ padding: '2px 0' }}><b>Geopolitical facts feed:</b> {facts?.error ? <span className="bad">{facts.error}</span> : <>{facts?.feed?.state ?? 'UNKNOWN'} · {facts?.feed?.note ?? ''} · {(facts?.facts ?? []).length} fact(s){facts?.covered === false ? ' · NOT COVERED for this asset' : ''}</>}</div>
      <div className="note" style={{ padding: '2px 0' }}><b>Macro scorecard:</b> {macro?.error ? <span className="bad">{macro.error}</span> : <><span data-testid="scorecard-usd-rows">{countOf(macro?.usd_rows) ?? 'NOT STATED'}</span> USD rows{(() => { const c = macro?.coverage as { indicators?: number; released_pct?: number; missed?: number; note?: string } | undefined; return c ? ` · ${c.indicators ?? '—'} indicators · released ${c.released_pct ?? '—'}% · missed ${c.missed ?? '—'}` : ''; })()}</>}</div>
    </div>
  );
}

function SourcesTab({ pollMs }: { pollMs: number }) {
  const { data, error } = usePoll(() => api.sources(), pollMs * 2);
  if (error) return <div className="note bad">{error}</div>;
  if (!data) return <div className="note">loading…</div>;
  const feeds = data.feeds as Array<Record<string, unknown>>;
  const ev = data.evidence as { symbols?: Record<string, Record<string, Record<string, unknown>>>; error?: string; alerts?: Record<string, unknown> };
  const prov = data.provider as { name: string; is_fixture: boolean };
  return (
    <div>
      <div className="note"><b>Provider:</b> {prov.name}{prov.is_fixture ? <b className="warn"> · FIXTURE — NOT A MARKET</b> : ''} · <b>verdict:</b> <b className={String(data.verdict).startsWith('ALL MT5') ? 'good' : 'bad'}>{String(data.verdict)}</b>
        <div className="dim">{String(data.source_rule)}</div></div>
      <table className="grid"><thead><tr><th>Symbol</th><th>TF</th><th>State</th><th>Since open</th><th>Limit</th><th>Newest bar</th><th>Last ts (UTC)</th><th>Per-candle source (authority)</th><th>Kind</th><th>Platform label</th></tr></thead>
        <tbody>{feeds.map((f, i) => <tr key={i}><td><b>{String(f.symbol)}</b></td><td>{String(f.tf)}</td><td className={toneOf(String(f.state))}>{String(f.state)}</td><td>{fmtAge(f.age_min as number)}</td><td>{fmtAge(f.limit_min as number)}</td><td>{String(f.newest_bar ?? '—')}</td><td className="dim">{fmtTs(f.last_ts as string)}</td><td className="mono">{String(f.source || f.error || '—')}</td><td className={sourceTone(String(f.source_kind))} title={String(f.source_warning ?? '')}>{sourceWord(String(f.source_kind))}</td><td className="dim">{String(f.platform_label ?? '—')}</td></tr>)}</tbody></table>
      {ev?.symbols && <table className="grid" style={{ marginTop: 6 }}><thead><tr><th>Symbol</th><th>Pine alert</th><th>EA18</th><th>v7 analysis</th><th>Parity</th><th>Primary</th></tr></thead>
        <tbody>{Object.entries(ev.symbols).map(([s, v]) => <tr key={s}><td><b>{s}</b></td><td>{String(v.pine_alert?.state)}</td><td>{String(v.ea18?.state)}</td><td>{String(v.v7_analysis?.state)}</td><td>{String(v.parity?.word)}</td><td>{String((v as Record<string, unknown>).primary)}</td></tr>)}</tbody></table>}
      {ev?.error && <div className="note bad">{ev.error}</div>}
    </div>
  );
}

function SystemTab({ pollMs }: { pollMs: number }) {
  const { data, error } = usePoll(() => api.system(), pollMs);
  const ex2 = usePoll(() => api.executionModes(), pollMs * 20);
  if (error) return <div className="note bad">{error}</div>;
  if (!data) return <div className="note">loading…</div>;
  const a = data.adapter as Record<string, unknown>;
  const up = data.upstream as Record<string, unknown>;
  const ex = data.execution as Record<string, unknown> & { readiness?: ExecReadiness; gates?: Gate[] };
  const p = data.portfolio as Record<string, unknown>;
  const me = data.macro_engine as Record<string, unknown>;
  const macro = data.macro_reading as MacroReading | undefined;
  const gates = ex.gates ?? ex2.data?.gates ?? null;
  const rd = data.readiness as { rule?: string; rows?: ReadinessRow[] } | undefined;
  const tgm = data.telegram as TelegramStatus | undefined;
  return (
    <div style={{ padding: '4px 10px' }} className="kv" data-testid="system-health">
      <span className="k">Readiness</span><ReadinessSummary rows={rd?.rows} rule={rd?.rule} />
      <span className="k">Adapter</span><span>v{String(a.version)} · env {String(a.env)} · provider {String(a.provider)}{a.is_fixture ? <b className="warn"> FIXTURE</b> : ''} · poll {String(a.poll_s)}s · cache {JSON.stringify(a.cache)}</span>
      <span className="k">SignalMesh</span><span className={up.reachable && up.ok ? 'good' : 'bad'}>{up.reachable ? `reachable · http ${String(up.http)} · schema ${String(up.schema ?? '—')} · ok ${String(up.ok)}` : `UNREACHABLE · ${String(up.error ?? up.state ?? '')}`} <span className="dim">({String(a.signalmesh_url ?? '—')})</span></span>
      <span className="k">MT5 accounts</span><span>{p.error ? <span className="bad">{String(p.error)}</span> : `${String(p.online)}/${String(p.accounts)} with a reporter heartbeat inside SignalMesh's window (a heartbeat — not a broker connection test)`}</span>
      {/* readiness-v1: the execution state sits directly above the macro engine's, so one READY can never be read for the other */}
      <span className="k">Execution</span><span data-testid="sys-execution"><ExecutionLine r={ex.readiness} testid="sys-execution-line" /> <span className="dim">· {String(ex.phase)} · enabled {String(ex.enabled)} · can place {String(ex.can_place)}</span></span>
      <span className="k">Macro engine</span><span data-testid="sys-macro" title={macro?.source}>{macro ? <span className={macro.state === 'READY' ? '' : 'warn'}>{macro.line}</span>
        : <span className="warn">Macro engine: {me.error ? `NOT AVAILABLE — ${String(me.error)}` : `snapshot ${String(me.snap_state ?? 'UNKNOWN')} · snap_ready ${String(me.snap_ready ?? 'UNKNOWN')}`} (analysis data only — not an execution state)</span>}</span>
      <span className="k">Execution adapters</span><span>{(ex2.data?.modes ?? []).map((m) => <span key={m.mode} className={`pill ${m.state === 'AVAILABLE' ? 'good' : 'muted'}`} style={{ marginRight: 4 }} title={m.note}>{m.mode} · {m.state}{m.account_types?.length ? ` · ${m.account_types.join(' / ')}` : ''}</span>)}
        <div className="dim">{ex2.data?.architecture}</div>
        <div className="dim">gates before any order — every one must be built and independently tested first:</div>
        <GateList gates={gates} /></span>
      {tgm && <><span className="k">Telegram</span><TelegramLine t={tgm} /></>}
      <span className="k">As of</span><span className="dim">{fmtTs(String(data.as_of))}</span>
    </div>
  );
}

// telegram-notice-v2: what the terminal's own Telegram line is doing. DELIVERED = Telegram answered ok with a message id;
// the token and the chat id are never sent to the browser (only whether each is set).
export interface TelegramStatus { rule: string; state: string; note: string; token_set: boolean; chat_set: boolean; v18_population: string; v18_kinds: string[]; journal_modules: string[]; format?: string; day_context?: string; waiting: number; counts: Record<string, number>; recent: { sender?: string; symbol?: string; tf?: string; signal_id?: string; side?: string; state: string; detail: string; message_id: number | null; at: string }[] }
export function TelegramLine({ t }: { t: TelegramStatus }) {
  const on = t.state === 'ON';
  const c = t.counts || {};
  return (
    <span data-testid="sys-telegram" title={t.rule}>
      <b className={on ? 'good' : 'muted'}>{t.state}</b> <span className="dim">· {t.note}</span>
      {on && <div>V18 indicator <b>{t.v18_population}</b> ({t.v18_kinds.join(', ') || 'none'}) · studies: {t.journal_modules.join(', ') || 'none'} · a message is a notice about a paper record, never a trade{t.day_context ? ` · day line: ${t.day_context}` : ''}</div>}
      {on && <div>delivered <b className="good">{c.delivered ?? 0}</b> · failed <b className={c.failed ? 'bad' : ''}>{c.failed ?? 0}</b> · not sent, older than one bar <b>{c.too_old ?? 0}</b> · waiting {t.waiting} <span className="dim">(since this adapter started)</span></div>}
      {on && t.recent.slice(0, 5).map((r, i) => <div key={i} className={r.state === 'DELIVERED' ? 'dim' : 'bad'}>{fmtTs(r.at)} · {r.state} · {r.sender} {r.symbol} {r.tf} {r.side} · {r.signal_id}{r.message_id != null ? ` · message ${r.message_id}` : ` · ${r.detail}`}</div>)}
    </span>
  );
}
