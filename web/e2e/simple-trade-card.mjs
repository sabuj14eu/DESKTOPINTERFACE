// THE SIMPLE TRADE CARD in a real browser (fixture adapter): the card is on the Fibonacci plan, on another study, on the
// v18 card and on a desk lane; on a phone it fits the screen without a sideways scroll. With OUT=<dir> it also saves the
// pictures (deviceScaleFactor 2). Every picture is the whole window, so the toolbar's LOCAL / TEST FIXTURES is in it.
//   TERM_URL=http://127.0.0.1:8097 [OUT=../docs/screenshots] node e2e/simple-trade-card.mjs
// Not part of scripts/check.sh: the fixture's bars move with the clock, so which plan is newest changes by the hour.
import { mkdirSync } from 'node:fs';
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const BASE = (process.env.TERM_URL || 'http://127.0.0.1:8090').replace(/\/$/, '');
const OUT = process.env.OUT || '';
if (OUT) mkdirSync(OUT, { recursive: true });
let fails = 0;
const ok = (c, m) => { console.log(`${c ? 'PASS' : 'FAIL'}  ${m}`); if (!c) fails++; };
const b = await chromium.launch();
const open = async (w, h, inds, right = 400) => {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2 });
  await ctx.addInitScript(() => { try { localStorage.setItem('smt.decision.detail', '1'); } catch { /* no storage */ } });   // this script reads the FULL card: the Decision panel's "detail" is on
  const p = await ctx.newPage();
  await p.goto(BASE + '/');
  await p.evaluate(([i, r]) => localStorage.setItem('smt_workspace_v2', JSON.stringify({ v: 2, left: { open: false, w: 300 }, right: { open: true, w: r }, bottom: { open: false, h: 300 }, full: false, tab: 'Active Signals', bars: 500, indicators: i, fc: { side: 'both', history: false, report: true } })), [inds, right]);
  await p.reload(); await p.waitForFunction(() => window.__smtChart?.range() != null, null, { timeout: 45000 });
  return p;
};
const show = async (p, sel, name, what) => {
  const el = p.locator(sel).first();
  const n = await el.count(); ok(n > 0, `${what}: the simple card is there (${sel})`);
  if (!n) return null;
  await el.evaluate((e) => e.scrollIntoView({ block: 'start' })); await p.waitForTimeout(500);
  const t = await el.evaluate((e) => ({ words: [...e.querySelectorAll('.stc-word')].map((x) => x.textContent), side: e.querySelector('.stc-side')?.textContent, doit: e.querySelector('.stc-do')?.textContent, act: e.querySelector('.stc-act')?.textContent ?? '', first: e.querySelector('.stc-head')?.firstElementChild?.className ?? '', unproven: e.querySelector('.stc-unproven')?.textContent ?? '',
    colors: ['entry', 'stop', 'target'].map((k) => getComputedStyle(e.querySelector(`.stc-${k}`)).color), wide: e.scrollWidth > e.clientWidth + 1 }));
  ok(t.words[0] === 'ENTRY' && t.words[1] === 'STOP LOSS' && /^TAKE PROFIT/.test(t.words[2]), `${what}: rows ${t.words.join(' · ')}`);
  ok(JSON.stringify(t.colors) === JSON.stringify(['rgb(96, 165, 250)', 'rgb(251, 113, 133)', 'rgb(74, 222, 128)']), `${what}: entry blue, stop red, target green ${JSON.stringify(t.colors)}`);
  ok(/BUY|SELL/.test(t.side) && /^What to do: /.test(t.doit) && !t.wide, `${what}: ${t.side} · ${t.doit}`);
  // 17 Dec 2026: "Do nothing" is said in the head, first, and then no arrow stands beside it — the head and the last line are one fact
  const nothing = /^What to do: Do nothing/.test(t.doit);
  ok(nothing ? (t.act === '■ DO NOTHING' && t.first === 'stc-act' && !/[▲▼]/.test(t.side)) : (t.act === '' && /[▲▼]/.test(t.side)), `${what}: the head says ${nothing ? `"${t.act}" first, then "${t.side}"` : `"${t.side}" and no DO NOTHING`}`);
  if (OUT) { await p.screenshot({ path: `${OUT}/${name}.png` }); console.log(`  saved ${OUT}/${name}.png`); }
  return t;
};

let p = await open(1500, 1250, ['st-fib']);
await p.getByTestId('st-fib-plan').waitFor({ timeout: 60000 });
await show(p, '[data-testid=stc-fib]', 'simple-trade-card-fib-plan', 'Fibonacci plan');
await p.context().close();

p = await open(1500, 1250, ['st-zigzag']);
await p.getByTestId('st-zigzag-report').waitFor({ timeout: 60000 });
const zz = await show(p, '[data-testid=stc-zigzag]', 'simple-trade-card-study-zigzag', 'ZigZag study');
ok(!zz || /NOT PROVEN/.test(zz.unproven), 'ZigZag study: says it is not proven');
await p.context().close();

p = await open(1500, 1250, []);
await p.getByTestId('v18-card').waitFor({ timeout: 60000 });
const v = await show(p, '[data-testid^="v18card-"][data-testid$="-simple"]', 'simple-trade-card-v18-card', 'v18 card');
ok(!v || /NOT PROVEN/.test(v.unproven), 'v18 card: says it is not proven');
await show(p, '[data-testid=stc-lane]', 'simple-trade-card-desk-lane-paper-unproven', 'desk lane (paper)');
await p.context().close();

p = await open(390, 844, []);
await p.getByTestId('nav-signal').click();
await p.getByTestId('desk-lanes').waitFor({ timeout: 60000 });
await show(p, '[data-testid=stc-lane]', 'simple-trade-card-phone', 'phone, 390 px wide');
ok(await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), 'phone: no sideways scroll');
await p.context().close();
await b.close();
console.log(fails ? `FAIL: ${fails} check(s)` : 'simple trade card: all checks passed');
process.exit(fails ? 1 : 0);
