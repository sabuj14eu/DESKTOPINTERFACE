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
  /** platform 5.286: arithmetic on the plan's own levels and SignalMesh's closed candles, computed by the platform — no model wrote it. No key = an older build. */
  math?: AIPlanMath | null;
}
/** A field the platform could not compute is null and the block carries a "why". live_quote is always the platform's UNKNOWN sentence: it holds closed candles only. */
export interface AIPlanMath {
  rule?: string; source?: string; levels_in_order?: boolean; why?: string;
  risk?: number | null; reward_tp1?: number | null; rr_tp1?: number | null; reward_tp2?: number | null; rr_tp2?: number | null;
  targets_in_order?: boolean | null; first_target?: string;
  at_birth?: { last_close?: number | null; atr?: number | null; last_closed_bar?: string | null; entry_dist?: number | null; entry_dist_atr?: number | null; risk_atr?: number | null; entry_side?: string; why?: string };
  status?: string; entry_touched?: string; plan_age_min?: number | null;
  now?: { bars_closed_since_plan?: number | null; live_quote?: string; last_closed_bar?: string; last_close?: number | null; entry_dist?: number | null; entry_dist_atr?: number | null; atr_used?: string | null; entry_side?: string; why?: string };
  reassess?: string;
}
export interface AITurn {
  id: number; created_at: string | null; thread_id: string; provider: string; model: string; symbol: string; tf: string; question: string;
  answer: string; status: 'OK' | 'ERROR' | 'LIMIT' | 'DISABLED'; error: string; label: string; data_as_of: string | null;
  plan_allowed: boolean | null; plan_refused_because: string[]; plan: AIPlan | null;
  /** set by a SignalMesh build that passed the Terminal's Evidence Report to the model; absent = it did not */
  /** SignalMesh's own word on the Evidence Report it was sent with this question (platform 5.282). No key = an older platform build. */
  terminal_evidence?: AIEvidenceAnswer | null;
  /** platform 5.286: the prompt version this turn was asked under, and — only when the answer limit cut the text — a sentence saying so */
  prompt_version?: string | null; answer_cut?: string;
}
export interface AICell { cell: string; n: number; wins: number; losses: number; win_rate: number; avg_r: number; word: string }
export interface AIModelCard { model: string; plans: number; refused_stale: number; invalid: number; waiting: number; open: number; no_fill: number; expired: number; data_hole: number; cells: AICell[] }
export interface AIScorecard { rule: string; label: string; how_scored: string; law: string; models: AIModelCard[]; recent: AIPlan[] }
/** terminal_evidence (15 Dec 2026): the Evidence Report as text, sent with the question. SignalMesh (platform 5.282) hands it to the model as the
 *  Terminal's display read and says on the turn whether a model read it (`terminal_evidence.read`). An older build sends no such key. */
/** read is true ONLY when a model answered the call that held the report. state is the report's age as the platform judged it:
 *  LIVE (15 min or less), STALE (older) or UNKNOWN (no usable time) — a STALE or UNKNOWN report is still given to the model, labelled so. */
export interface AIEvidenceAnswer { read?: boolean; chars?: number; sent_chars?: number; truncated?: boolean; method_version?: string; as_of?: string; age_min?: number | null; state?: 'LIVE' | 'STALE' | 'UNKNOWN' | string; why?: string }
export interface TerminalEvidence { method_version: string; as_of: string; text: string }
/** terminal-zones-v1 (16 Dec 2026, the platform's offer): the report's standing zones and each timeframe's structure AS NUMBERS, so SignalMesh can check a
 *  plan's stop and first target against them by arithmetic. Passed on exactly as the adapter built them; a platform build that does not read the key ignores it. */
export interface TerminalNumbers { version: string; as_of: string; symbol: string; decimals: number; rule: string; structure: unknown[]; zones: unknown[]; zones_left_out: number; not_read: string[] }
export interface ChartState { visible_from: string; visible_to: string; levels: { name: string; price: number }[]; terminal_evidence?: TerminalEvidence; terminal_zones?: TerminalNumbers }

/** plan-compare-v1 (platform 5.285): AI plans beside lane plans, one cell shape. Read-only. The verdict is the platform's own sentence and never names a winner. */
export interface CmpCell { plans: number; waiting: number; not_scored: number; resolved: number; filled: number; no_fill: number; fill_pct: number | null; tp1: number; sl: number; held: number; n: number; tp1_rate: number | null; avg_r: number | null; word: string; avg_r_with_held?: number | null }
export interface CmpCut { bucket: string; all: CmpCell; by_side: Record<string, CmpCell>; by_alignment: Record<string, CmpCell> }
export interface CmpLane { engine: string; horizon_h: number | null; all: CmpCell; cuts: CmpCut[] }
export interface CmpPair { bucket: string; cut: string; ai: CmpCell; lane: CmpCell; verdict: string }
export interface CmpModel { model: string; all: CmpCell; cuts: CmpCut[]; against: { engine: string; cells: CmpPair[] }[] }
export interface AICompare {
  rule: string; label: string; symbol: string; law: string; differences: string[]; cell_keys: string; scoring?: Record<string, string>;
  lanes_state: { state: string; age_s: number | null; plans: number | null; note?: string }; lanes: CmpLane[]; models: CmpModel[];
}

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
  if (!r.ok) throw new AIError(r.status, refusal(body?.detail, r.status));
  return body as T;
}

/** SignalMesh's own reason for a refusal. A field check comes as a list of { loc, msg }: say which field and what, never only a number. */
export function refusal(detail: unknown, status: number): string {
  if (typeof detail === 'string' && detail) return detail;
  if (Array.isArray(detail) && detail.length) {
    const said = detail.map((d) => { const loc = Array.isArray(d?.loc) ? d.loc.filter((x: unknown) => x !== 'body').join('.') : ''; return typeof d?.msg === 'string' ? (loc ? `${loc}: ${d.msg}` : d.msg) : ''; }).filter(Boolean);
    if (said.length) return `SignalMesh refused it (${status}) — ${said.slice(0, 3).join(' · ')}`;
  }
  return `SignalMesh answered ${status}`;
}

/** A provider key is short. More than this in the key box is very likely not one key (a page, or the key pasted several times). */
export const KEY_LONG = 300;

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
  /** symbol '' = every symbol. Asked when the table is opened; never polled (the platform's table changes at most every 10 minutes). */
  compare: (symbol: string) => call<AICompare>(`/plan-compare.json${symbol ? `?symbol=${encodeURIComponent(symbol)}` : ''}`),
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
export interface EvidenceForAI { method_version: string; as_of: string; text_short?: string; text: string; levels?: { name: string; price: number }[]; numbers?: TerminalNumbers | null }
/** Fit the report's text into what SignalMesh takes. Whole lines only, taken from the END of the twenty sections; the closing
 *  block (v18's why-lines and "Not in this report") is kept, and a line in the text itself says that it was cut — the model is told. */
export function fitEvidenceText(full: string, max = MAX_AI_EVIDENCE_CHARS): { text: string; cut: number } {
  if (full.length <= max) return { text: full, cut: 0 };
  const lines = full.split('\n');
  const at = lines.findIndex((l) => l.startsWith('V18 — '));
  const head = at >= 0 ? lines.slice(0, at) : lines, tail = at >= 0 ? lines.slice(at) : [];
  const note = (n: number) => `[CUT TO FIT: the last ${n} line(s) of the sections above were left out here; the full report is on the Terminal's Evidence Report tab]`;
  let cut = 0;
  const join = () => [...head, ...(cut ? [note(cut), ''] : []), ...tail].join('\n');
  while (head.length > 1 && join().length > max) { if ((head.pop() ?? '').trim()) cut += 1; }      // a blank line is not a line of the report
  const text = join();
  return text.length <= max ? { text, cut } : { text: text.slice(0, max), cut: cut + 1 };
}
export function withEvidence(chart: ChartState, ev: EvidenceForAI | null | undefined): { chart: ChartState; levelsAdded: number; chars: number; cut: number } {
  if (!ev) return { chart, levelsAdded: 0, chars: 0, cut: 0 };
  const room = Math.max(0, MAX_AI_LEVELS - chart.levels.length);
  const extra = (ev.levels ?? []).filter((l) => Number.isFinite(l.price)).slice(0, room).map((l) => ({ name: `report: ${l.name}`.slice(0, 40), price: l.price }));
  const { text, cut } = fitEvidenceText(ev.text_short || ev.text || '');
  const zones = ev.numbers && Array.isArray(ev.numbers.zones) && Array.isArray(ev.numbers.structure) ? { terminal_zones: ev.numbers } : {};
  return { chart: { ...chart, levels: [...chart.levels, ...extra], terminal_evidence: { method_version: ev.method_version, as_of: ev.as_of, text }, ...zones }, levelsAdded: extra.length, chars: text.length, cut };
}

export const newThread = () => `t${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`;

export const QUICK = ['What is the structure here?', 'Entry, SL and TP for this market now?', 'What is against a trade here?', 'Where is the key level and why?'];
