/**
 * ASK AI. The laws the panel must keep, each as a test:
 *  - it talks to SignalMesh's own /ai/* doors on the same origin; the Terminal holds no key, and a key is never shown;
 *  - every answer carries "AI opinion — not a signal"; a plan reads "not validated, not a signal", and a refused plan says why;
 *  - the chart goes as numbers (loaded range + levels drawn), never a picture;
 *  - nothing in the panel can place an order.
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { chartState, fitEvidenceText, MAX_AI_EVIDENCE_CHARS, refusal, withEvidence } from '../ai';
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
  // ---- platform 5.285 / 5.286 (16 Dec 2026)
  const math = (over: Record<string, unknown> = {}) => ({ rule: 'ai-plan-math-v1', source: 'computed by the platform from the plan\'s own levels and its stored CLOSED candles; no model wrote these numbers',
    levels_in_order: true, risk: 10, reward_tp1: 10, rr_tp1: 1, reward_tp2: null, rr_tp2: null, targets_in_order: null, first_target: 'on the way down from the entry, price meets tp1 (1990) first',
    at_birth: { last_close: 1996, atr: 4, last_closed_bar: '2026-12-16T22:00:00+00:00', entry_dist: 4, entry_dist_atr: 1, risk_atr: 2.5, entry_side: 'above the last close' },
    status: 'WAITING — entry not touched yet; after 48 closed bars (12 h) it is NO_FILL', entry_touched: 'NO — not in the 3 closed 15m bar(s) since the plan', plan_age_min: 47.5,
    now: { bars_closed_since_plan: 3, live_quote: 'UNKNOWN — the platform holds closed candles only; a quote on the screen is the Terminal\'s, with its own time', last_closed_bar: '2026-12-16T22:45:00+00:00',
      last_close: 1997.5, entry_dist: 2.5, entry_dist_atr: 0.63, atr_used: 'the ATR stored at birth', entry_side: 'above the last close' },
    reassess: '3 bar(s) have closed since this plan was written. Its reasons were true for the data of its own time; ask again before acting on it.', ...over });
  const NOW = { price: 1997.25, known: true, basis: 'last closed 1-minute bar, 22:58 UTC' };

  it('shows SignalMesh\'s arithmetic beside the plan, the Terminal\'s own price with its time, and SignalMesh\'s own word on where the plan stands', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [{ ...turn(plan({ math: math() })), prompt_version: 'chartchat-v2+te1' }] } });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} now={NOW} />);
    const m = await screen.findByTestId('ai-math');
    for (const part of ['no model wrote these numbers', 'risk 10.00', 'TP1 reward 10.00 = 1.00 R', '1.00 ATR', 'risk = 2.50 ATR', 'WAITING — entry not touched yet', 'NO — not in the 3 closed 15m bar(s)', '47.5 min old',
      'close 1997.50', '0.63 ATR', 'the ATR stored at birth', '3 bar(s) closed since the plan', 'UNKNOWN — the platform holds closed candles only', 'ask again before acting on it', 'Where they differ, these are the arithmetic'])
      expect(m.textContent, part).toContain(part);
    expect(m.textContent).not.toContain('TP2');                                   // no second target was sent: none is invented
    expect(screen.getByTestId('ai-prompt').textContent).toContain('chartchat-v2+te1');
    const card = screen.getByTestId('ai-plan').textContent ?? '';
    expect(card).toContain('Price now: 1,997.25 (last closed 1-minute bar, 22:58 UTC)');
    expect(card).toContain("SignalMesh's record says: WAITING — entry not touched yet");
    expect(card).toContain('Do nothing');                                         // still no instruction to trade an unvalidated plan
  });

  it('a field SignalMesh could not compute is said with its reason, an unreadable plan is said, and a plan of another instrument gets no borrowed price', async () => {
    const m1 = math({ at_birth: { last_close: null, atr: null, why: 'the last close / ATR stored with the question is missing: distances in ATR are UNKNOWN' }, now: { why: 'no closed 15m bar is stored for this symbol: the distance now is UNKNOWN', bars_closed_since_plan: null }, reassess: undefined });
    const bad = { rule: 'ai-plan-math-v1', source: 's', levels_in_order: false, why: 'side, entry, stop and target 1 are not a readable plan: nothing is computed on them' };
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [turn(plan({ math: m1, symbol: 'SILVER' })), { ...turn(plan({ id: 4, math: bad })), id: 2 }] } });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} now={NOW} onDraw={() => {}} />);
    const blocks = await screen.findAllByTestId('ai-math');
    expect(blocks[0].textContent).toContain('distances in ATR are UNKNOWN');
    expect(blocks[0].textContent).toContain('the distance now is UNKNOWN');
    expect(blocks[1].textContent).toContain('The levels are not a readable plan');
    expect(blocks[1].textContent).not.toContain('risk ');
    const cards = screen.getAllByTestId('ai-plan');
    expect(cards[0].textContent).toContain('Price now: not known (this plan is for SILVER; the chart shows GOLD)');
    expect(cards[0].querySelector('[data-testid=ai-draw]')).toBeNull();           // a plan of another instrument cannot be drawn on this chart
    expect(cards[1].querySelector('[data-testid=ai-draw]')).not.toBeNull();
  });

  it('an older SignalMesh build (no math, no prompt version) shows the card as before and no empty math block', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [turn(plan())] } });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    const card = await screen.findByTestId('ai-plan');
    expect(screen.queryByTestId('ai-math')).toBeNull(); expect(screen.queryByTestId('ai-prompt')).toBeNull(); expect(screen.queryByTestId('ai-answer-cut')).toBeNull();
    expect(card.textContent).toContain('This card cannot say whether the idea has started');
  });

  it('says NOT COMPLETE when SignalMesh says the answer limit cut the answer', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [{ ...turn(null), answer_cut: 'the answer was cut by the answer limit (8000 tokens); it is not complete' }] } });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    const w = await screen.findByTestId('ai-answer-cut');
    expect(w.textContent).toContain('NOT COMPLETE'); expect(w.textContent).toContain('8000 tokens');
  });

  it('"Draw on chart" hands the plan to the chart and "Remove from chart" takes it away — a switch for lines, nothing else', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/history.json': { turns: [turn(plan())] } });
    const drawn: unknown[] = [];
    const view = render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} drawnId={null} onDraw={(p) => drawn.push(p)} />);
    const b = await screen.findByTestId('ai-draw');
    expect(b.textContent).toBe('Draw on chart');
    fireEvent.click(b);
    expect((drawn[0] as { id: number; entry: number }).id).toBe(3);
    view.rerender(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} drawnId={3} onDraw={(p) => drawn.push(p)} />);
    expect(screen.getByTestId('ai-draw').textContent).toBe('Remove from chart');
    fireEvent.click(screen.getByTestId('ai-draw'));
    expect(drawn[1]).toBeNull();
    expect(calls.every((c) => !c.init || c.init.method !== 'POST')).toBe(true);    // drawing sends nothing anywhere
  });

  it('sends the report\'s zones and structure as numbers under chart.terminal_zones, exactly as the adapter built them, and nothing when there are none', () => {
    const numbers = { version: 'terminal-zones-v1', as_of: '2026-12-16T22:00:00+00:00', symbol: 'GOLD', decimals: 2, rule: 'top is the higher price', zones_left_out: 0, not_read: ['4h'],
      structure: [{ tf: '1h', state: 'CONFIRMED', external: 'bearish', internal: 'bearish', last_change: { type: 'BOS', dir: 'down', level: 2001, at: '2026-12-16T15:00:00+00:00' } }],
      zones: [{ kind: 'OB', tf: '1h', dir: 'bearish', top: 2010, bottom: 2005, status: 'fresh', created_at: '2026-12-16T14:00:00+00:00', bar_at: '2026-12-16T13:00:00+00:00', last_close: 1996 }] };
    const ev = { method_version: 'evidence-report-v2', as_of: '2026-12-16T22:00:00+00:00', text: 'T', numbers };
    expect(withEvidence(chart(), ev).chart.terminal_zones).toEqual(numbers);
    expect('terminal_zones' in withEvidence(chart(), { ...ev, numbers: undefined }).chart).toBe(false);
    expect('terminal_zones' in withEvidence(chart(), { ...ev, numbers: { ...numbers, zones: 'x' as unknown as unknown[] } }).chart).toBe(false);
  });

  const cell = (over: Record<string, unknown> = {}) => ({ plans: 3, waiting: 1, not_scored: 0, resolved: 2, filled: 1, no_fill: 1, fill_pct: 50, tp1: 1, sl: 0, held: 0, n: 1, tp1_rate: 100, avg_r: 1.2, word: 'LUCK (n<20)', ...over });
  const cut = (bucket: string, c: Record<string, unknown>) => ({ bucket, all: c, by_side: { BUY: cell({ plans: 0 }), SELL: c }, by_alignment: { 'WITH-TREND': c, 'AGAINST-BIAS': cell({ plans: 0 }), UNKNOWN: cell({ plans: 0 }) } });
  const compare = (over: Record<string, unknown> = {}) => ({ rule: 'plan-compare-v1', label: 'AI plan - not validated, not a signal', symbol: 'GOLD',
    law: 'Two PAPER populations, each scored by its own fixed rule. Under 20 finished plans in a cell is luck.', differences: ['Fill window: AI plan 48 closed 15m bars (12 h); lane plan its engine\'s horizon.', 'No costs and no spread on either side.'],
    cell_keys: 'plans = all plans born; n = TP1 + SL.', lanes_state: { state: 'FRESH', age_s: 120, plans: 5000 },
    lanes: [{ engine: 'session-v1', horizon_h: 48, all: cell({ plans: 400, n: 150, word: 'ENOUGH TO JUDGE', avg_r_with_held: 0.1 }), cuts: [cut('0.5-1', cell({ plans: 90, n: 40, word: 'FEW' })), cut('>3', cell({ plans: 0, n: 0 }))] }],
    models: [{ model: 'anthropic:claude-sonnet-4-6 · prompt chartchat-v2+te1', all: cell(), cuts: [cut('0.5-1', cell())],
      against: [{ engine: 'session-v1', cells: [{ bucket: '0.5-1', cut: 'all', ai: cell(), lane: cell({ n: 40 }), verdict: 'CANNOT SEPARATE — anthropic:claude-sonnet-4-6 · prompt chartchat-v2+te1 n=1 (under 20)' }] }] }], ...over });

  it('the compare table shows SignalMesh\'s law, the differences and its own verdict, asks for the symbol on screen, and names no winner', async () => {
    serve({ '/ai/models.json': models([model]), '/ai/plan-compare.json': compare() });
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    fireEvent.click(await screen.findByTestId('ai-view-compare'));
    const box = await screen.findByTestId('ai-cmp-law');
    expect(box.textContent).toContain('Two PAPER populations');
    expect(screen.getByTestId('ai-cmp-diff').textContent).toContain('Fill window: AI plan 48 closed 15m bars');
    expect(calls.find((c) => c.url.startsWith('/ai/plan-compare.json'))!.url).toBe('/ai/plan-compare.json?symbol=GOLD');
    const all = screen.getByTestId('ai-compare').textContent ?? '';
    for (const part of ['session-v1', 'horizon 48 h', 'anthropic:claude-sonnet-4-6 · prompt chartchat-v2+te1', 'LUCK (n<20)', 'ENOUGH TO JUDGE', 'names no winner'])
      expect(all, part).toContain(part);
    expect(all).not.toContain('>3');                                               // a depth with no plan is not a row of zeros
    expect(screen.getByTestId('ai-cmp-verdict').textContent).toBe('CANNOT SEPARATE — anthropic:claude-sonnet-4-6 · prompt chartchat-v2+te1 n=1 (under 20)');
    expect(all).not.toMatch(/\b(better|worse|wins|winner is|beats)\b/i);
    fireEvent.click(screen.getByTestId('ai-cmp-all'));
    await waitFor(() => expect(calls.filter((c) => c.url.startsWith('/ai/plan-compare.json')).pop()!.url).toBe('/ai/plan-compare.json'));
  });

  it('COMPUTING means NOT KNOWN YET, never zero: it is said, asked once more after a few seconds, and then not again', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      serve({ '/ai/models.json': models([model]), '/ai/plan-compare.json': compare({ lanes_state: { state: 'COMPUTING', age_s: null, plans: null, note: 'the lane half is being computed: it is NOT zero, it is not known yet' }, lanes: [],
        models: [{ model: 'm · prompt p', all: cell(), cuts: [], against: [] }] }) });
      render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
      fireEvent.click(await screen.findByTestId('ai-view-compare'));
      const w = await screen.findByTestId('ai-cmp-computing');
      expect(w.textContent).toContain('NOT KNOWN YET'); expect(w.textContent).toContain('It is not zero');
      expect(screen.getByTestId('ai-compare').textContent).not.toContain('No lane plan');
      const n = () => calls.filter((c) => c.url.startsWith('/ai/plan-compare.json')).length;
      expect(n()).toBe(1);
      await vi.advanceTimersByTimeAsync(7000);
      await waitFor(() => expect(n()).toBe(2));
      await vi.advanceTimersByTimeAsync(60000);
      expect(n()).toBe(2);                                                         // one more ask, then it stops: no polling
    } finally { vi.useRealTimers(); }
  });

  it('a SignalMesh build without the compare table says so plainly', async () => {
    serve({ '/ai/models.json': models([model]) });
    vi.stubGlobal('fetch', vi.fn(async (url: string) => (url.startsWith('/ai/plan-compare.json')
      ? new Response(JSON.stringify({ detail: 'Not Found' }), { status: 404, headers: { 'content-type': 'application/json' } })
      : new Response(JSON.stringify(url.startsWith('/ai/history.json') ? { turns: [] } : models([model])), { status: 200, headers: { 'content-type': 'application/json' } }))));
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    fireEvent.click(await screen.findByTestId('ai-view-compare'));
    expect((await screen.findByTestId('ai-cmp-error')).textContent).toContain('arrives with platform 5.285');
  });
});
