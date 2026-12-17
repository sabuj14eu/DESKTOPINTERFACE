import type { AccountDetail, Accounts, SignalDetail, CandleSeries, Coverage, DecisionView, GapRow, Health, Instruments, MarketWatchRow, SignalRef, Ticket, TradeRow } from './types';

const TOKEN_KEY = 'smt_token';
// The terminal may be served at "/" (own port/subdomain) or under a path prefix such as
// "/terminal/" behind a path-stripping reverse proxy. API calls are made relative to the
// directory the page was loaded from, so both work without configuration.
const PAGE_DIR = (() => { const p = window.location.pathname; return p.endsWith('/') ? p : p.replace(/\/[^/]*$/, '/'); })();
export const apiUrl = (path: string) => PAGE_DIR + path.replace(/^\//, '');
export const getToken = () => { try { return localStorage.getItem(TOKEN_KEY) || ''; } catch { return ''; } };
export const setToken = (t: string) => { try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY); } catch { /* private window */ } };

export class ApiError extends Error {
  constructor(public status: number, message: string, public body?: unknown) { super(message); }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json', ...(init?.headers as Record<string, string> | undefined) };
  const tok = getToken();
  if (tok) headers['X-Terminal-Token'] = tok;
  const r = await fetch(apiUrl(path), { ...init, headers });
  const text = await r.text();
  let body: unknown = null;
  try { body = text ? JSON.parse(text) : null; } catch { body = text; }
  if (!r.ok) {
    const b = (body && typeof body === 'object') ? (body as { detail?: unknown; auth?: string; login_url?: string }) : {};
    // Same login as SignalMesh: not logged in -> go to SignalMesh's login page, come back after.
    if (r.status === 401 && b.auth === 'signalmesh' && b.login_url && !sessionStorage.getItem('smt_redirecting')) {
      try { sessionStorage.setItem('smt_redirecting', '1'); } catch { /* ignore */ }
      window.location.href = b.login_url;
    }
    const detail = 'detail' in b ? b.detail : body;
    throw new ApiError(r.status, typeof detail === 'string' ? detail : JSON.stringify(detail), body);
  }
  try { sessionStorage.removeItem('smt_redirecting'); } catch { /* ignore */ }
  return body as T;
}

export const api = {
  health: () => call<Health>('/api/terminal/health'),
  marketWatch: () => call<{ as_of: string; provider: string; is_fixture: boolean; rows: MarketWatchRow[]; price_rule: string; source_rule: string; instrument_rule?: string; portfolio: { accounts?: number; online?: number; error?: string } }>('/api/terminal/market-watch'),
  candles: (symbol: string, tf: string, n = 300) => call<CandleSeries>(`/api/terminal/candles?symbol=${encodeURIComponent(symbol)}&tf=${tf}&n=${n}`),
  live: (symbol: string, tf: string) => call<import('./types').LiveBars>(`/api/terminal/live?symbol=${encodeURIComponent(symbol)}&tf=${tf}`),
  smc: (symbol: string, tf: string) => call<import('../smc').SmcData>(`/api/terminal/smc?symbol=${encodeURIComponent(symbol)}&tf=${tf}`),
  smcKeyLevels: (symbol: string) => call<{ levels: import('../smc').SmcLevel[]; note: string }>(`/api/terminal/smc/key-levels?symbol=${encodeURIComponent(symbol)}`),
  instruments: () => call<Instruments>('/api/terminal/instruments'),
  coverage: (symbol: string) => call<Coverage>(`/api/terminal/coverage?symbol=${encodeURIComponent(symbol)}`),
  decision: (symbol: string) => call<DecisionView>(`/api/terminal/decision?symbol=${encodeURIComponent(symbol)}`),
  signals: (bucket: string, symbol = '') => call<{ as_of: string; bucket: string; ttl_h: number; rule: string; kind?: string; rows: SignalRef[] }>(`/api/terminal/signals?bucket=${bucket}&symbol=${encodeURIComponent(symbol)}`),
  trades: (status: string) => call<{ as_of: string; source: string; kind?: string; scope?: string; rows: TradeRow[] }>(`/api/terminal/trades?status=${status}`),
  performance: () => call<{ as_of: string; stats: Record<string, unknown>; portfolio: Record<string, unknown>; ea_performance: Record<string, unknown>; evidence_law: string; senders?: import('../components/SenderCards').SenderCards }>('/api/terminal/performance'),
  news: (symbol: string) => call<Record<string, unknown>>(`/api/terminal/news?symbol=${encodeURIComponent(symbol)}`),
  calendar: (symbol: string) => call<import('../events').CalendarData>(`/api/terminal/calendar?symbol=${encodeURIComponent(symbol)}`),
  stress: () => call<import('./types').StressData>('/api/terminal/stress'),
  earlyMove: () => call<import('./types').RadarData>('/api/terminal/early-move'),
  macroReadings: () => call<import('./types').MacroReadingsData>('/api/terminal/macro-readings'),
  gaps: () => call<{ as_of: string; rule: string; kind: string; method: string; rows: GapRow[] }>('/api/terminal/gaps'),
  gapHistory: (symbol: string) => call<import('../gapStudy').GapHistory>(`/api/terminal/gaps/history?symbol=${encodeURIComponent(symbol)}`),
  sources: () => call<Record<string, unknown>>('/api/terminal/sources'),
  signal: (id: string) => call<SignalDetail>(`/api/terminal/signals/${encodeURIComponent(id)}`),
  accounts: () => call<Accounts>('/api/terminal/accounts'),
  account: (id: string) => call<AccountDetail>(`/api/terminal/account?id=${encodeURIComponent(id)}`),
  executionModes: () => call<{ enabled: boolean; phase: string; can_place: boolean; modes: import('./types').ExecutionMode[]; gates: { gate: string; state: string }[]; readiness?: import('../components/Readiness').ExecReadiness; architecture: string; rules: string[] }>('/api/terminal/execution/modes'),
  version: () => call<{ as_of: string; build: import('./types').BuildIdentity; releases: import('./types').Release[]; rule: string }>('/api/terminal/version'),
  chartRead: (symbol: string, tf: string) => call<import('../chartread').ChartReadData>(`/api/terminal/chart-read?symbol=${encodeURIComponent(symbol)}&tf=${tf}`),
  studies: (symbol: string, tf: string) => call<import('../patterns').PatternData>(`/api/terminal/studies?symbol=${encodeURIComponent(symbol)}&tf=${tf}`),
  forecastDaily: (symbol: string) => call<import('../forecast').DailyForecast>(`/api/terminal/forecast/daily?symbol=${encodeURIComponent(symbol)}`),
  forecastRanking: (symbol: string) => call<import('../forecast').Ranking>(`/api/terminal/forecast/ranking?symbol=${encodeURIComponent(symbol)}`),
  v18: (symbol: string, tf: string) => call<import('../v18').V18Data>(`/api/terminal/v18?symbol=${encodeURIComponent(symbol)}&tf=${tf}`),
  // a CORRECTED engine's fires and tables for the same bars (v18.13): its own population, no drawing, no TradingView twin
  v18Engine: (symbol: string, tf: string, engine: string) => call<import('../v18').V18EngineData>(`/api/terminal/v18?symbol=${encodeURIComponent(symbol)}&tf=${tf}&engine=${encodeURIComponent(engine)}`),
  // the Decision panel's card: the newest recorded fire of each kind, per engine — read from the record, not from the chart
  v18Latest: (symbol: string) => call<import('../v18').V18Latest>(`/api/terminal/v18/latest?symbol=${encodeURIComponent(symbol)}`),
  // the fire RECORD (what the server-side recorder wrote, LIVE or BACKFILL) of one engine — never two engines in one answer
  v18Signals: (symbol: string, engine = '', limit = 50) => call<import('../v18').V18Record>(`/api/terminal/v18/signals?symbol=${encodeURIComponent(symbol)}&limit=${limit}${engine ? `&engine=${encodeURIComponent(engine)}` : ''}`),
  journal: () => call<import('../components/JournalTab').JournalView>('/api/terminal/journal?limit=300'),
  system: () => call<Record<string, unknown>>('/api/terminal/system'),
  evidenceReport: (symbol: string) => call<import('../components/EvidenceReportTab').EvidenceReport>(`/api/terminal/evidence-report?symbol=${encodeURIComponent(symbol)}`),
  limitChecklist: (symbol: string) => call<import('../components/LimitChecklistTab').LimitChecklist>(`/api/terminal/limit-checklist?symbol=${encodeURIComponent(symbol)}`),
  outlook: (symbol: string) => call<import('../outlook').MarketOutlook>(`/api/terminal/outlook?symbol=${encodeURIComponent(symbol)}`),
  callLedger: () => call<import('../outlook').CallLedger>('/api/terminal/call-ledger'),
  turningPoints: () => call<import('../outlook').TurningPoints>('/api/terminal/turning-points'),
  ticket: (symbol: string, mode = 'MANUAL') => call<Ticket>('/api/terminal/execution/ticket', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ symbol, mode }) }),
};
