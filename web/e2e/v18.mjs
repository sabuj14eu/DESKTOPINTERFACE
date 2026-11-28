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
ok(errs.length === 0, `no page errors ${JSON.stringify(errs)}`);
await b.close();
console.log(fails ? `${fails} FAIL` : 'v18: all PASS');
process.exit(fails ? 1 : 0);
