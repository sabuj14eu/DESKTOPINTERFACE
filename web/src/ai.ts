// ASK AI — the Terminal's side of the AI chart window. Shyam, 2026-12-01: "this ai page should work in
// terminal window". The doors are SignalMesh's own (platform 5.238, /ai/*): the Terminal is served under the
// SignalMesh site at /terminal/, so these calls go to the SAME ORIGIN and the browser sends the user's SignalMesh
// login itself. The Terminal holds NO key and stores none: a key typed here goes straight to SignalMesh, which
// encrypts it and never sends it back. The adapter is not involved (it stays GET-only to SignalMesh).
//
// THE AI READS AND EXPLAINS. IT NEVER TRADES. Nothing here can place an order, and no other part of the Terminal
// reads an answer.

export interface AIProvider { provider: string; format: string; base_url: string; example_model: string }
export interface AIModel {
  id: number; provider: string; model: string; label: string; base_url: string; enabled: boolean; key_stored: boolean;
  daily_limit: number; calls_today: number; added: string | null; last_used: string | null; last_test: string;
}
export interface AIModels { providers: AIProvider[]; models: AIModel[]; leaves_box: string; label: string; plan_label: string; rule: string }
export interface AIPlan {
  id: number; label: string; created_at: string | null; provider: string; model: string; symbol: string; tf: string; side: string;
  entry: number | null; sl: number | null; tp1: number | null; tp2: number | null; verdict: 'ACCEPTED' | 'REFUSED_STALE' | 'INVALID';
  verdict_reason: string; bias_at_plan: string; outcome: string; r: number | null; entered_at: string | null; finished_at: string | null;
  stamps: Record<string, unknown>; score_rule: string;
}
export interface AITurn {
  id: number; created_at: string | null; thread_id: string; provider: string; model: string; symbol: string; tf: string; question: string;
  answer: string; status: 'OK' | 'ERROR' | 'LIMIT' | 'DISABLED'; error: string; label: string; data_as_of: string | null;
  plan_allowed: boolean | null; plan_refused_because: string[]; plan: AIPlan | null;
  /** set by a SignalMesh build that passed the Terminal's Evidence Report to the model; absent = it did not */
  terminal_evidence?: { read?: boolean; chars?: number } | null;
}
export interface AICell { cell: string; n: number; wins: number; losses: number; win_rate: number; avg_r: number; word: string }
export interface AIModelCard { model: string; plans: number; refused_stale: number; invalid: number; waiting: number; open: number; no_fill: number; expired: number; data_hole: number; cells: AICell[] }
export interface AIScorecard { rule: string; label: string; how_scored: string; law: string; models: AIModelCard[]; recent: AIPlan[] }
/** terminal_evidence (15 Dec 2026): the Evidence Report as text, sent with the question. SignalMesh passes it to the model only from the
 *  platform build that reads it; that build says so on the turn (`terminal_evidence.read`). Until then only the LEVELS reach the model. */
export interface TerminalEvidence { method_version: string; as_of: string; text: string }
export interface ChartState { visible_from: string; visible_to: string; levels: { name: string; price: number }[]; terminal_evidence?: TerminalEvidence }

export class AIError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

/** SignalMesh's site root: the Terminal lives at /terminal/, SignalMesh at /. */
export const AI_BASE = '/ai';

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(AI_BASE + path, { credentials: 'same-origin', ...init,
    headers: { Accept: 'application/json', ...(init?.body ? { 'Content-Type': 'application/json' } : {}) } });
  const ct = r.headers.get('content-type') || '';
  if (!ct.includes('json')) {
    // a login page (followed redirect) or a SignalMesh build without the AI window
    throw new AIError(r.status, r.status === 404
      ? 'SignalMesh has no AI window yet (it arrives with platform 5.238), or the Terminal is not served under SignalMesh at /terminal/'
      : 'not logged in to SignalMesh — log in and reopen the Terminal');
  }
  const body = await r.json();
  if (!r.ok) throw new AIError(r.status, typeof body?.detail === 'string' ? body.detail : `SignalMesh answered ${r.status}`);
  return body as T;
}

const post = <T>(path: string, body: unknown = {}) => call<T>(path, { method: 'POST', body: JSON.stringify(body) });

export const ai = {
  models: () => call<AIModels>('/models.json'),
  addModel: (b: { provider: string; model: string; api_key: string; label?: string; base_url?: string; daily_limit?: number }) => post<AIModel>('/models.json', b),
  updateModel: (id: number, b: { enabled?: boolean; daily_limit?: number; api_key?: string; label?: string }) => post<AIModel>(`/models/${id}/update`, b),
  deleteModel: (id: number) => post<{ deleted: number }>(`/models/${id}/delete`),
  testModel: (id: number) => post<{ ok: boolean; last_test: string }>(`/models/${id}/test`),
  ask: (b: { model_id: number; question: string; symbol: string; tf: string; thread_id: string; chart: ChartState }) => post<AITurn>('/ask.json', b),
  history: (thread: string) => call<{ turns: AITurn[]; label: string }>(`/history.json?thread_id=${encodeURIComponent(thread)}&limit=100`),
  plans: () => call<AIScorecard>('/plans.json'),
};

/** The chart as the trader sees it: what the Terminal sends with every question. Never a picture. */
export function chartState(candles: { candles?: { time: number }[] } | null | undefined, levels: { label: string; value: number; kind: string }[] | null | undefined): ChartState {
  const c = candles?.candles ?? [];
  const iso = (t?: number) => (t ? new Date(t * 1000).toISOString() : '');
  return { visible_from: iso(c[0]?.time), visible_to: iso(c[c.length - 1]?.time),
    levels: (levels ?? []).filter((l) => Number.isFinite(l.value)).slice(0, 40).map((l) => ({ name: `${l.kind}: ${l.label}`.slice(0, 40), price: l.value })) };
}

/** What of the Evidence Report goes with a question. SignalMesh takes at most 40 levels: the chart's own come first, the report's fill the rest.
 *  SignalMesh tells the model these are the levels on the Terminal's screen; a level of the report is named "report: …" so it is not taken for a line drawn on the chart. */
export const MAX_AI_LEVELS = 40, MAX_AI_EVIDENCE_CHARS = 12000;
export interface EvidenceForAI { method_version: string; as_of: string; text_short?: string; text: string; levels?: { name: string; price: number }[] }
export function withEvidence(chart: ChartState, ev: EvidenceForAI | null | undefined): { chart: ChartState; levelsAdded: number; chars: number } {
  if (!ev) return { chart, levelsAdded: 0, chars: 0 };
  const room = Math.max(0, MAX_AI_LEVELS - chart.levels.length);
  const extra = (ev.levels ?? []).filter((l) => Number.isFinite(l.price)).slice(0, room).map((l) => ({ name: `report: ${l.name}`.slice(0, 40), price: l.price }));
  const text = (ev.text_short || ev.text || '').slice(0, MAX_AI_EVIDENCE_CHARS);
  return { chart: { ...chart, levels: [...chart.levels, ...extra], terminal_evidence: { method_version: ev.method_version, as_of: ev.as_of, text } }, levelsAdded: extra.length, chars: text.length };
}

export const newThread = () => `t${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`;

export const QUICK = ['What is the structure here?', 'Entry, SL and TP for this market now?', 'What is against a trade here?', 'Where is the key level and why?'];
