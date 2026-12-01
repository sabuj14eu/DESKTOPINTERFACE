/**
 * ASK AI. The laws the panel must keep, each as a test:
 *  - it talks to SignalMesh's own /ai/* doors on the same origin; the Terminal holds no key, and a key is never shown;
 *  - every answer carries "AI opinion — not a signal"; a plan reads "not validated, not a signal", and a refused plan says why;
 *  - the chart goes as numbers (loaded range + levels drawn), never a picture;
 *  - nothing in the panel can place an order.
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { chartState } from '../ai';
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

  it('says plainly when SignalMesh has no AI window or the user is not logged in', async () => {
    serve({});
    render(<AIPanel symbol="GOLD" tf="15m" decimals={2} chart={chart} />);
    expect((await screen.findByTestId('ai-error')).textContent).toMatch(/log in/);
  });
});
