// account rows as the adapter sends them, for the rendering tests (not a test file)
import type { AccountView, Accounts } from '../api/types';

const SAME = 'same heartbeat: SignalMesh stores balance, equity and the heartbeat time in one request (POST /api/v1/heartbeat/account)';
export const acct = (over: Partial<AccountView> = {}): AccountView => ({ id: 'mt5-a', platform: 'MT5', environment: 'DEMO', broker: 'Fixture Markets Ltd', server: 'Fixture-Demo', login_masked: '••••4417',
  currency: 'USD', leverage: null, connection: 'ONLINE', last_heartbeat: '2026-12-01T10:15:00+00:00', last_update: null, balance: 10000, equity: 10240, floating_pnl: 240, used_margin: null,
  free_margin: 9800, margin_level: null, combined: false, accounts_in_total: 1, online_in_total: null, source: 'SignalMesh /api/v1/accounts (MT5 reporter heartbeat, per account)',
  field_sources: { last_heartbeat: '/api/v1/accounts · last_heartbeat', snapshot_at: '/api/v1/accounts · last_heartbeat — ' + SAME }, notes: [],
  connection_basis: "the reporter's last heartbeat is inside SignalMesh's own window (its `online` field) — not a broker connection test, and not proof that a balance was read",
  snapshot_at: '2026-12-01T10:15:00+00:00', snapshot_basis: 'SAME_HEARTBEAT', snapshot_note: SAME, ...over });
export const notSent = (over: Partial<AccountView> = {}) => acct({ last_heartbeat: null, snapshot_at: null, snapshot_basis: 'NOT_SENT', field_sources: {},
  snapshot_note: 'NOT SENT BY SIGNALMESH — /api/v1/portfolio is a total and carries neither a heartbeat time nor a snapshot time', ...over });
export const accounts = (list: AccountView[], off: AccountView[] = []): Accounts => ({ as_of: '', read_at: '2026-12-01T10:15:30+00:00', mode: 'PER_ACCOUNT', note: 'one row per broker account', rule: 'account-contract-v1',
  snapshot_rule: 'account-snapshot-v1: two times, never one word for both.', accounts: list, disconnected: off, supported_types: ['MT5 Demo'], default: list[0]?.id ?? null });
