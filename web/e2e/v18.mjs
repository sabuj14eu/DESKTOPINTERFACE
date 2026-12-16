// v18 ACCEPTANCE — the Brother Sniper v18 indicator in the chart's indicators menu (fixture adapter):
// it switches on, draws labels / lines / boxes / backgrounds inside the visible chart, shows the Pine's
// tables (folded by default), and every table can be unfolded, folded and minimised and comes back.
//   TERM_URL=http://127.0.0.1:8097 node e2e/v18.mjs
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const BASE = (process.env.TERM_URL || 'http://127.0.0.1:8090').replace(/\/$/, '');
let fails = 0;
const ok = (c, m) => { console.log(`${c ? 'PASS' : 'FAIL'}  ${m}`); if (!c) fails++; };
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1600, height: 950 } });
const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
await p.goto(BASE + '/'); await p.waitForSelector('[data-testid=chart-indicators]');
await p.click('[data-testid=chart-indicators]'); await p.click('[data-testid=ind-v18]'); await p.keyboard.press('Escape');
await p.waitForSelector('[data-testid=v18-table-main]', { timeout: 30000 }); await p.waitForTimeout(1200);
await p.click('[data-testid=chart-full]'); await p.waitForTimeout(600); await p.mouse.move(500, 500); await p.waitForTimeout(400);
const v = await p.evaluate(() => window.__smtChart.v18());
ok(v.series === 3, `EMA 20, EMA 50 and the midline are plotted (${v.series})`);
ok(v.drawn && v.drawn.labels > 0 && v.drawn.lines > 0 && v.drawn.bg > 0, `drawings are on screen ${JSON.stringify(v.drawn)}`);
for (const id of ['main', 'brain', 'scalp', 'manual', 'pivot']) {
  const t = `[data-testid=v18-table-${id}]`;
  ok(await p.$eval(t, (e) => e.classList.contains('folded')), `${id}: folded by default`);
  await p.click(`[data-testid=v18-fold-${id}]`);
  ok(await p.$eval(t, (e) => !e.classList.contains('folded') && e.querySelectorAll('tr').length > 5), `${id}: unfolds to its rows`);
  await p.click(`[data-testid=v18-min-${id}]`);
  ok(!(await p.$(t)) && !!(await p.$(`[data-testid=v18-restore-${id}]`)), `${id}: minimises into the v18 bar`);
  await p.click(`[data-testid=v18-restore-${id}]`);
  ok(!!(await p.$(t)), `${id}: restores`);
}
await p.reload(); await p.waitForSelector('[data-testid=v18-table-main]', { timeout: 30000 });
ok(await p.$eval('[data-testid=v18-table-main]', (e) => !e.classList.contains('folded')), 'table state is remembered after a reload');
await p.click('[data-testid=v18-info]');
ok(/PARITY IS NOT PROVEN/.test(await p.textContent('[data-testid=v18-info-panel]')), 'the data & parity panel states what is not proven');
// v18.12 (the Pine as it is) beside v18.13 (corrected): each list under its own name; what is not proven is stated
const truth = await p.textContent('[data-testid=v18-truth]');
ok(/v18\.12 — the Pine as it is: parity with TradingView is NOT proven/.test(truth) && /v18\.13 — corrected: it has NO TradingView twin/.test(truth) && /No order and no webhook is sent anywhere/.test(truth),
  'data & parity states: v18.12 parity not proven, v18.13 has no TradingView twin, nothing is sent');
ok((await p.textContent('[data-testid=v18-engine]')) === 'tables + drawing: the Pine as it is', 'the dock says which engine the tables and drawing belong to');
await p.click('[data-testid=v18-info]'); await p.click('[data-testid=v18-fires]');
await p.waitForSelector('[data-testid=v18-fires-diff]', { timeout: 30000 });
const l12 = await p.textContent('[data-testid=v18-fires-v1812]'), l13 = await p.textContent('[data-testid=v18-fires-v1813]');
ok(/^v18\.12 — the Pine as it is/.test(l12) && /engine v18\.12-terminal-1/.test(l12) && !/v18\.13/.test(l12), 'the v18.12 fire list is labelled the Pine as it is');
ok(/^v18\.13 — corrected \(no TradingView twin\)/.test(l13) && /engine v18\.13-terminal-1/.test(l13) && /corrections: dxy_squelch, ny_trap, tickers, trend_age, whitelist_exact/.test(l13),
  'the v18.13 fire list is labelled corrected, with its corrections');
ok(/PULLBACK: v18\.12 \d+ · v18\.13 \d+ · identical \d+/.test(await p.textContent('[data-testid=v18-fires-diff]')), 'the two engines are counted side by side');
await p.click('[data-testid=v18-fires]');
// the Decision panel's card reads the fire RECORD: it is there with the chart's v18 indicator switched OFF
await p.click('[data-testid=chart-indicators]'); await p.click('[data-testid=ind-v18]'); await p.keyboard.press('Escape');
ok(!(await p.$('[data-testid=v18-layer]')), 'the v18 indicator is switched off');
const leave = await p.$('[data-testid=chart-full-exit]');      // leave the full-screen chart: the Decision panel is beside it
if (leave) await leave.click();
await p.waitForSelector('[data-testid="v18card-v18.12"]', { state: 'attached', timeout: 90000 });
const card = await p.textContent('[data-testid=v18-card]');
ok(/Terminal's recalculated Pine fire — not a TradingView alert, not a SignalMesh or council decision, no order is sent\./.test(card), 'the Decision panel card says what it is');
ok(/v18\.12 — the Pine as it is/.test(await p.textContent('[data-testid="v18card-v18.12"]')) && /v18\.13 — corrected \(no TradingView twin\)/.test(await p.textContent('[data-testid="v18card-v18.13"]')),
  'the card shows v18.12 and v18.13 as two labelled blocks');
// SHORT is the default: the long sentences are not on the screen and a finished or old fire is left out and counted.
ok((await p.getAttribute('[data-testid=decision-panel]', 'data-detail')) === 'off', 'the Decision panel opens SHORT');
ok(await p.$eval('[data-testid=decision-panel]', (e) => [...e.querySelectorAll('.stc-money, .stc-more')].every((x) => getComputedStyle(x).display === 'none')), 'short: the long sentences and the repeated rows are not shown');
ok(await p.$eval('[data-testid="v18card-v18.12"]', (e) => { const kinds = ['PULLBACK', 'SMART_SCALP']; const shown = kinds.filter((k) => e.querySelector(`[data-testid="v18card-v18.12-${k}"]`)).length;
  const hid = e.querySelector('[data-testid="v18card-v18.12-hidden"]'); const n = hid ? parseInt(hid.textContent, 10) : 0; return shown + n === kinds.length; }),
  'short: every fire is either shown or counted in the "not shown" line — none is lost');
await p.click('[data-testid=decision-detail]');
ok((await p.getAttribute('[data-testid=decision-panel]', 'data-detail')) === 'on' && await p.$eval('[data-testid=decision-panel]', (e) => [...e.querySelectorAll('.stc-money')].every((x) => getComputedStyle(x).display !== 'none')),
  'detail: every sentence is back');
ok(/PULLBACK/.test(await p.textContent('[data-testid="v18card-v18.12-PULLBACK"]')) && /SMART SCALP/.test(await p.textContent('[data-testid="v18card-v18.12-SMART_SCALP"]')),
  'each block shows a PULLBACK and a SMART SCALP line (a fire, or "no fire recorded")');
// why WAIT, BUY or SELL: the adapter's own explanation of the last closed 15m bar, gate by gate — words, no control
const whySym = await p.locator('.pricebox').first().getAttribute('data-symbol');
const whyApi = (await (await p.request.get(`${BASE}/api/terminal/v18/latest?symbol=${encodeURIComponent(whySym || '')}`)).json()).why;
ok(!!whySym && whyApi && whyApi.state === 'OK' && whyApi.lines.length === 4, `the adapter explains the last closed bar of ${whySym} (${whyApi && whyApi.state})`);
await p.waitForSelector('[data-testid=v18-why][data-state=OK]', { timeout: 30000 });
ok(await p.$eval('[data-testid=v18-card]', (e) => !!e.querySelector('[data-testid=v18-why]')), 'the explanation is inside the v18 card');
for (const [key, side] of [['ss-BUY', whyApi.smart_scalp.BUY], ['ss-SELL', whyApi.smart_scalp.SELL], ['pb-BUY', whyApi.pullback.BUY], ['pb-SELL', whyApi.pullback.SELL]]) {
  const el = `[data-testid="v18-why-${key}"]`;
  const head = await p.textContent(`${el} summary`);
  ok((await p.getAttribute(el, 'data-word')) === side.word && head.includes(side.word) && (side.word === 'FIRED' || side.missing.every((m) => head.includes(m))),
    `${key}: the word on screen is the adapter's (${side.word}) and a WAIT names every missing gate`);
  ok(side.word === 'FIRED' ? side.missing.length === 0 : side.missing.length > 0, `${key}: FIRED has nothing missing, WAIT has at least one named gate`);
}
await p.click('[data-testid="v18-why-ss-SELL"] summary');
const whyOpen = await p.textContent('[data-testid="v18-why-ss-SELL"]');
ok(whyApi.smart_scalp.SELL.gates.every((g) => whyOpen.includes(g.name)) && whyOpen.includes(`${whyApi.smart_scalp.SELL.score.got}`), 'opened: every gate of the alert is listed with the score');
ok(await p.$eval('[data-testid=v18-card]', (e) => e.querySelectorAll('button, a, input').length === 0 && !e.closest('[data-testid=brain-plan]')), 'the card has no control and is not inside the SignalMesh plan card');
ok(errs.length === 0, `no page errors ${JSON.stringify(errs)}`);
await b.close();
console.log(fails ? `${fails} FAIL` : 'v18: all PASS');
process.exit(fails ? 1 : 0);
