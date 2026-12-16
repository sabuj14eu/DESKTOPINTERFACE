// ASK AI ON THE CHART — a render check in a real browser (fixture adapter). SignalMesh's /ai/* doors do not exist beside the
// fixture adapter, so they are answered here with made-up rows in the platform's own shape (5.285 / 5.286): the Terminal's
// handling is what is checked, not the platform. An AI plan is drawn as lines only when the user asks, with the plan's own
// prices and the words "not validated"; it is taken away again; and a plan of another instrument is never drawn here.
//   TERM_URL=http://127.0.0.1:8097 node e2e/askai.mjs [screenshot.png]
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const BASE = (process.env.TERM_URL || 'http://127.0.0.1:8090').replace(/\/$/, '');
let fails = 0;
const ok = (c, m) => { console.log(`${c ? 'PASS' : 'FAIL'}  ${m}`); if (!c) fails++; };
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1600, height: 950 } });
const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
const posts = [];
await p.goto(BASE + '/'); await p.waitForFunction(() => window.__smtChart?.bars() > 0, null, { timeout: 30000 });
const sym = await p.evaluate(() => window.__smtChart.symbol());
const last = await p.evaluate(() => window.__smtChart.lastValue().close);
const lv = (k) => Number((last * (1 + k)).toFixed(2));
const plan = (id, symbol, over = {}) => ({ id, label: 'AI plan - not validated, not a signal', created_at: new Date().toISOString(), provider: 'anthropic', model: 'made-up-model', symbol, tf: '15m', side: 'SELL',
  entry: lv(0.002), sl: lv(0.004), tp1: lv(-0.002), tp2: lv(-0.004), verdict: 'ACCEPTED', verdict_reason: '', bias_at_plan: 'bearish', outcome: 'WAITING', r: null, entered_at: null, finished_at: null, stamps: {}, score_rule: 'ai-plan-score-v1',
  math: { rule: 'ai-plan-math-v1', source: 'computed by the platform; no model wrote these numbers', levels_in_order: true, risk: 1, reward_tp1: 2, rr_tp1: 2, reward_tp2: 3, rr_tp2: 3, targets_in_order: true, first_target: 'on the way down from the entry, price meets tp1 first, then tp2',
    status: 'WAITING — entry not touched yet; after 48 closed bars (12 h) it is NO_FILL', entry_touched: 'NO — not in the 0 closed 15m bar(s) since the plan', plan_age_min: 1 }, ...over });
const turn = (id, pl) => ({ id, created_at: new Date().toISOString(), thread_id: 't', provider: 'anthropic', model: 'made-up-model', symbol: pl.symbol, tf: '15m', question: 'entry, sl, tp?', answer: 'A made-up answer.', status: 'OK', error: '',
  label: 'AI opinion - not a signal', data_as_of: new Date().toISOString(), plan_allowed: true, plan_refused_because: [], plan: pl, prompt_version: 'chartchat-v2+te1' });
const json = (route, body) => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
await p.route('**/ai/**', (route) => {
  const u = new URL(route.request().url());
  if (route.request().method() !== 'GET') posts.push(u.pathname);
  if (u.pathname === '/ai/models.json') return json(route, { providers: [], models: [{ id: 1, provider: 'anthropic', model: 'made-up-model', label: 'made-up', base_url: '', enabled: true, key_stored: true, daily_limit: 50, calls_today: 0, added: null, last_used: null, last_test: 'OK' }], leaves_box: '', label: 'AI opinion - not a signal', plan_label: 'AI plan - not validated, not a signal', rule: '' });
  if (u.pathname === '/ai/history.json') return json(route, { turns: [turn(1, plan(11, sym)), turn(2, plan(12, 'NOT_THIS_ONE'))], label: 'AI opinion - not a signal' });
  return route.fulfill({ status: 404, contentType: 'application/json', body: '{"detail":"Not Found"}' });
});
await p.click('[data-testid=right-ai]'); await p.waitForSelector('[data-testid=ai-plan]');
ok((await p.evaluate(() => window.__smtChart.aiLines().length)) === 0, 'no AI line is on the chart until the user asks for it');
const cards = p.locator('[data-testid=ai-plan]');
ok((await cards.nth(0).locator('[data-testid=ai-math]').innerText()).includes('no model wrote these numbers'), "SignalMesh's arithmetic is shown beside the plan, named as the platform's");
ok(/Price now: (?!not known)/.test(await cards.nth(0).innerText()) || /Price now: not known \((the last price read is not live|no price was read)/.test(await cards.nth(0).innerText()), `the card carries the Terminal's own price now, or says why it is not known (${(await cards.nth(0).innerText()).match(/Price now:[^\n]*/)?.[0]})`);
ok((await cards.nth(1).locator('[data-testid=ai-draw]').count()) === 0 && (await cards.nth(1).innerText()).includes(`this plan is for NOT_THIS_ONE; the chart shows ${sym}`), 'a plan of another instrument has no draw button and borrows no price');
await cards.nth(0).locator('[data-testid=ai-draw]').click();
await p.waitForFunction(() => window.__smtChart.aiLines().length === 4, null, { timeout: 5000 }).catch(() => {});
const titles = await p.evaluate(() => window.__smtChart.aiLines());
ok(titles.length === 4 && titles[0].startsWith('AI SELL entry ') && titles[1].startsWith('AI stop ') && titles[2].startsWith('AI TP1 ') && titles[3].startsWith('AI TP2 ') && titles.every((t) => t.endsWith('not validated')),
  `"Draw on chart" draws the plan's four levels as AI lines, each saying "not validated" (${JSON.stringify(titles)})`);
ok(titles[0].includes(lv(0.002).toFixed(2)) && titles[1].includes(lv(0.004).toFixed(2)), "the lines carry the plan's own prices");
ok((await cards.nth(0).locator('[data-testid=ai-draw]').innerText()) === 'Remove from chart', 'the button now offers to remove it');
if (process.argv[2]) await p.screenshot({ path: process.argv[2] });
await cards.nth(0).locator('[data-testid=ai-draw]').click();
await p.waitForFunction(() => window.__smtChart.aiLines().length === 0, null, { timeout: 5000 }).catch(() => {});
ok((await p.evaluate(() => window.__smtChart.aiLines().length)) === 0, '"Remove from chart" takes the lines away');
await p.click('[data-testid=ai-view-compare]');
ok((await p.locator('[data-testid=ai-cmp-error]').innerText()).includes('arrives with platform 5.285'), 'a SignalMesh without the compare table is said plainly, not shown as an empty table');
ok(posts.length === 0, `drawing and reading sent nothing to SignalMesh (${JSON.stringify(posts)})`);
ok(errs.length === 0, `no page errors ${JSON.stringify(errs)}`);
await b.close();
console.log(fails ? `${fails} FAIL` : 'askai: all PASS');
process.exit(fails ? 1 : 0);
