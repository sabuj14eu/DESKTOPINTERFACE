/**
 * ASK AI. The laws the panel must keep, each as a test:
 *  - it talks to SignalMesh's own /ai/* doors on the same origin; the Terminal holds no key, and a key is never shown;
 *  - every answer carries "AI opinion — not a signal"; a plan reads "not validated, not a signal", and a refused plan says why;
 *  - the chart goes as numbers (loaded range + levels drawn), never a picture;
 *  - nothing in the panel can place an order.
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { chartState, fitEvidenceText, MAX_AI_EVIDENCE_CHARS, refusal } from '../ai';
import AIPanel from '../components/AIPanel';

const KEY = 'sk-test-SECRET-abcdef123456';
const models = (list: unknown[]) => ({ providers: [{ provider: 'anthropic', format: 'anthropic', base_url: 'https://api.anthropic.com', example_model: 'claude-sonnet-5-5' }],
  models: list, leaves_box: 'The chart data … is sent to the provider you chose.', label: 'AI opinion - not a signal', plan_label: 'AI plan - not validated, not a signal',
  rule: 'The AI reads and explains. It never trades.' });
const model = { id: 7, provider: 'anthropic', model: 'claude-sonnet-5-5', label: 'Claude', base_url: '', enabled: true, key_stored: true, daily_limit: 50, calls_today: 1, added: null, last_used: null, last_test: 'OK 12:00 UTC' };
const turn = (plan: unknown) => ({ id: 1, created_at: '2026-12-01T18:00:00Z', thread_id: 't', provider: 'anthropic', model: 'claude-sonnet-5-5', symbol: 'GOLD', tf: '15m',
  question: 'entry sl tp?', answer: 'Sell the rally into 2010.', status: 'OK', error: '', label: 'AI opinion - not a signal', data_as_of: '2026-12-01T18:00:00Z',
  plan_allowed: true, plan_refused_because: [], plan });
const plan = (over: Record<string, unknown> = {}) => ({ id: 3, label: 'AI plan - not validated, not a signal', created_at: null, provider: 'anthropic', model: 'm', symbol: 'GOLD', tf: '15m',
  side: 'SELL', entry: 2000, sl: 2010, tp1: 1990, tp2: null, verdict: 'ACCEPTED', verdict_reason: '', bias_at_plan: 'bearish', outcome: 'WAITING', r: null,
  entered_at: null, finished_at: null, stamps: {}, score_rule: 'ai-plan-score-v1', ...over });

let calls: { url: string; init?: RequestInit }[] = [];
function serve(routes: Record<string, unknown>) {
  calls = [];
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    calls.push({ url, init });
    const path = url.split('?')[0];
    const body = routes[path];
    if (body === undefined) return new Response('<html>login</html>', { status: 200, headers: { 'content-type': 'text/html' } });
    return new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } });
  }));
}
const chart = () => chartState({ candles: [{ time: 1764600000 }, { time: 1764600900 }] }, [{ label: 'entry', value: 2001.5, kind: 'entry' }]);

beforeEach(() => { try { localStorage.clear(); } catch { /* ignore */ } });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe('Ask AI', () => {
  it('asks the user to add a model when none is stored', async () => {
    serve({ '/ai/models.json': models([]) });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    expect(await screen.findByTestId('ai-no-model')).toBeTruthy();
    expect(screen.getByTestId('ai-panel').textContent).toContain('never trades');
  });

  it('sends the Evidence Report with the question: its levels after the chart\'s own, its short text, and says what the model did NOT read', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [] }, '/ai/ask.json': turn(plan()) });
    const ev = { method_version: 'evidence-report-v2', as_of: '2026-12-15T21:00:00+00:00', text: 'LONG', text_short: 'EVIDENCE REPORT — GOLD\n1. Market structure',
      levels: [{ name: 'PDH UNSWEPT', price: 2010.5 }, { name: '1h bearish OB low FRESH', price: 2020 }, { name: 'bad', price: NaN }] };
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} evidence={async () => ev} />);
    fireEvent.change(await screen.findByTestId('ai-question'), { target: { value: 'what is the structure?' } });
    fireEvent.click(screen.getByTestId('ai-send'));
    const note = await screen.findByTestId('ai-evidence');
    const sent = JSON.parse(String(calls.find((c) => c.url === '/ai/ask.json')!.init?.body));
    expect(sent.chart.levels).toEqual([{ name: 'entry: entry', price: 2001.5 }, { name: 'report: PDH UNSWEPT', price: 2010.5 }, { name: 'report: 1h bearish OB low FRESH', price: 2020 }]);
    expect(sent.chart.terminal_evidence).toEqual({ method_version: 'evidence-report-v2', as_of: '2026-12-15T21:00:00+00:00', text: 'EVIDENCE REPORT — GOLD\n1. Market structure' });
    // SignalMesh said nothing about the report (an older build): the panel counts the text as NOT read — never "the AI read the report"
    expect(note.getAttribute('data-read')).toBe('false');
    expect(note.textContent).toContain('2 of its levels went with the question');
    expect(note.textContent).toContain('count the text as NOT read');
  });

  it('says the model read the report only when SignalMesh says so on the turn, and says NOT SENT when the report could not be read', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [] }, '/ai/ask.json': { ...turn(plan()), terminal_evidence: { read: true, chars: 41 } } });
    const { unmount } = render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} evidence={async () => ({ method_version: 'evidence-report-v2', as_of: 'x', text: 't' })} />);
    fireEvent.change(await screen.findByTestId('ai-question'), { target: { value: 'q' } });
    fireEvent.click(screen.getByTestId('ai-send'));
    const read = await screen.findByTestId('ai-evidence');
    expect(read.getAttribute('data-read')).toBe('true');
    expect(read.textContent).toContain('read by the model (41 characters)');
    unmount(); calls.length = 0;
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [] }, '/ai/ask.json': turn(plan()) });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} evidence={async () => { throw new Error('502'); }} />);
    fireEvent.change(await screen.findByTestId('ai-question'), { target: { value: 'q' } });
    fireEvent.click(screen.getByTestId('ai-send'));
    expect((await screen.findByTestId('ai-evidence')).textContent).toContain('NOT SENT');
    const sent = JSON.parse(String(calls.find((c) => c.url === '/ai/ask.json')!.init?.body));
    expect(sent.chart.terminal_evidence).toBeUndefined();
    expect(sent.chart.levels).toEqual([{ name: 'entry: entry', price: 2001.5 }]);
  });

  it('a report too long for SignalMesh is cut by whole lines, keeps its closing block, and says in the text that it was cut', () => {
    const rows = Array.from({ length: 400 }, (_, i) => `   [CONFIRMED] row ${i}: ${'x'.repeat(40)}`);
    const full = ['EVIDENCE REPORT — GOLD', ...rows, '', 'V18 — the Terminal\'s recalculated Pine, 15m bar', '   SMART SCALP SELL: WAIT — missing: grade', '', 'Not in this report: a score.'].join('\n');
    const { text, cut } = fitEvidenceText(full);
    expect(full.length).toBeGreaterThan(MAX_AI_EVIDENCE_CHARS); expect(text.length).toBeLessThanOrEqual(MAX_AI_EVIDENCE_CHARS);
    expect(cut).toBeGreaterThan(0);
    expect(text).toContain(`[CUT TO FIT: the last ${cut} line(s)`);
    expect(text.endsWith('Not in this report: a score.')).toBe(true); expect(text).toContain('SMART SCALP SELL: WAIT — missing: grade');
    expect(text.split('\n').filter((l) => l.startsWith('   [CONFIRMED] row')).length).toBe(400 - cut);      // whole lines, none half
    expect(fitEvidenceText('short')).toEqual({ text: 'short', cut: 0 });
  });

  it('prints SignalMesh\'s own word on the report: NOT read with its reason, and a stale report as stale', async () => {
    const ev = { method_version: 'evidence-report-v2', as_of: 'x', text: 't' };
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [] },
      '/ai/ask.json': { ...turn(plan()), status: 'DISABLED', error: 'this model is switched off or has no key', terminal_evidence: { read: false, chars: 0, sent_chars: 172, state: 'LIVE', why: 'no model answered this call' } } });
    const a = render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} evidence={async () => ev} />);
    fireEvent.change(await screen.findByTestId('ai-question'), { target: { value: 'q' } });
    fireEvent.click(screen.getByTestId('ai-send'));
    const no = await screen.findByTestId('ai-evidence');
    expect(no.getAttribute('data-read')).toBe('false');
    expect(no.textContent).toContain('NOT read by the model — no model answered this call');
    expect(no.textContent).not.toContain('read by the model (');
    a.unmount(); calls.length = 0;
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [] },
      '/ai/ask.json': { ...turn(plan()), terminal_evidence: { read: true, chars: 12000, sent_chars: 15000, truncated: true, state: 'STALE', age_min: 40, why: 'the report is older than 15 min' } } });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} evidence={async () => ev} />);
    fireEvent.change(await screen.findByTestId('ai-question'), { target: { value: 'q' } });
    fireEvent.click(screen.getByTestId('ai-send'));
    const st = await screen.findByTestId('ai-evidence');
    expect(st.getAttribute('data-read')).toBe('true'); expect(st.getAttribute('data-state')).toBe('STALE');
    expect(st.textContent).toContain('read by the model (12000 characters, cut from 15000)');
    expect(st.textContent).toContain('given to the model as STALE (40 min old)');
  });

  it('sends the chart as numbers and shows the answer with its label and the plan card', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [] }, '/ai/ask.json': turn(plan()) });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    fireEvent.change(await screen.findByTestId('ai-question'), { target: { value: 'entry sl tp?' } });
    fireEvent.click(screen.getByTestId('ai-send'));
    expect(await screen.findByTestId('ai-plan')).toBeTruthy();
    const ask = calls.find((c) => c.url === '/ai/ask.json')!;
    expect(ask.init?.method).toBe('POST');
    const sent = JSON.parse(String(ask.init?.body));
    expect(sent).toMatchObject({ model_id: 7, symbol: 'GOLD', tf: '15m' });
    expect(sent.chart.levels).toEqual([{ name: 'entry: entry', price: 2001.5 }]);
    expect(sent.chart.visible_from).toBe(new Date(1764600000 * 1000).toISOString());
    expect(JSON.stringify(sent)).not.toMatch(/image|base64|png/i);
    const panel = screen.getByTestId('ai-panel').textContent!;
    expect(panel).toContain('AI opinion - not a signal');
    expect(panel).toContain('AI plan - not validated, not a signal');
    expect(panel).toContain('2000.00');
    // no order button anywhere in the panel
    // (the ready questions are questions, not actions: they are read apart)
    const actions = screen.queryAllByRole('button').filter((b) => !b.closest('.ai-quick')).map((b) => b.textContent?.toLowerCase() ?? '');
    expect(actions.filter((t) => /order|buy|sell|place|execute|trade/.test(t))).toEqual([]);
  });

  it('says why a plan was refused and that it is not scored', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [turn(plan({ verdict: 'REFUSED_STALE', verdict_reason: 'data not LIVE: bias STALE', outcome: 'NOT SCORED' }))] } });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    const card = await screen.findByTestId('ai-plan');
    expect(card.textContent).toContain('REFUSED');
    expect(card.textContent).toContain('bias STALE');
    expect(card.textContent).toContain('not scored');
  });

  it('adds a model by sending the key to SignalMesh and never shows it again', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [] } });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    fireEvent.click(await screen.findByTestId('ai-view-models'));
    fireEvent.change(await screen.findByLabelText('Model name'), { target: { value: 'claude-sonnet-5-5' } });
    fireEvent.change(screen.getByLabelText('API key'), { target: { value: KEY } });
    fireEvent.click(screen.getByTestId('ai-add-btn'));
    await waitFor(() => expect(calls.some((c) => c.url === '/ai/models.json' && c.init?.method === 'POST')).toBe(true));
    const add = calls.find((c) => c.url === '/ai/models.json' && c.init?.method === 'POST')!;
    expect(JSON.parse(String(add.init?.body)).api_key).toBe(KEY);
    await waitFor(() => expect((screen.getByLabelText('API key') as HTMLInputElement).value).toBe(''));
    expect(screen.getByTestId('ai-panel').textContent).not.toContain('abcdef');
    expect(screen.getByTestId('ai-models').textContent).toContain('stored');
    expect(localStorage.getItem('smt_ai_thread') ?? '').not.toContain('sk-');
    expect(JSON.stringify(localStorage)).not.toContain(KEY);
  });

  it('says SignalMesh\'s own reason when it refuses a model, and warns when the key box holds far more than a key', async () => {
    expect(refusal('daily limit reached', 400)).toBe('daily limit reached');
    expect(refusal([{ loc: ['body', 'api_key'], msg: 'String should have at most 400 characters' }], 422)).toBe('SignalMesh refused it (422) — api_key: String should have at most 400 characters');
    expect(refusal(undefined, 500)).toBe('SignalMesh answered 500');
    serve({ '/ai/models.json': models([]), '/ai/history.json': { turns: [] } });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    fireEvent.click(await screen.findByTestId('ai-view-models'));
    fireEvent.change(await screen.findByLabelText('Model name'), { target: { value: 'claude-sonnet-5-5' } });
    fireEvent.change(screen.getByLabelText('API key'), { target: { value: KEY } });
    expect(screen.queryByTestId('ai-key-long')).toBeNull();                      // a key of normal length: no warning
    fireEvent.change(screen.getByLabelText('API key'), { target: { value: 'k'.repeat(7000) } });
    expect(screen.getByTestId('ai-key-long').textContent).toContain('7,000 characters are in the key box');
    expect(screen.getByTestId('ai-key-long').textContent).not.toContain('kkkk');  // the warning never shows the key
    expect((screen.getByTestId('ai-add-btn') as HTMLButtonElement).disabled).toBe(false);     // a warning, not a block: SignalMesh decides
    vi.stubGlobal('fetch', vi.fn(async (_url: string, init?: RequestInit) => init?.method === 'POST'
      ? new Response(JSON.stringify({ detail: [{ loc: ['body', 'api_key'], msg: 'String should have at most 400 characters' }] }), { status: 422, headers: { 'content-type': 'application/json' } })
      : new Response(JSON.stringify(models([])), { status: 200, headers: { 'content-type': 'application/json' } })));
    fireEvent.click(screen.getByTestId('ai-add-btn'));
    await waitFor(() => expect(screen.getByTestId('ai-models-note').textContent).toBe('SignalMesh refused it (422) — api_key: String should have at most 400 characters'));
    expect(screen.getByTestId('ai-add-btn').textContent).toBe('Add');             // the wait is over: the button is back
  });

  it('says plainly when SignalMesh has no AI window or the user is not logged in', async () => {
    serve({});
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    expect((await screen.findByTestId('ai-error')).textContent).toMatch(/log in/);
  });
});
