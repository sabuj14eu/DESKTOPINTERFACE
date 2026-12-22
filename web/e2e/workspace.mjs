// TERMINAL V2 ACCEPTANCE, in the real UI (fixture adapter or a real one):
//   1 full-screen chart · 2 hide/restore both side panels · 3 resize by dragging · 4 layout survives a reload
//   5 open a signal and read its originating engine and strategy · 6 switch between two connected accounts
//   7/8 the account figures, positions and orders on screen are the selected account's own
//   9 a signal is never shown as a broker execution · phone layout: chart + bottom navigation
//   TERM_URL=http://127.0.0.1:8090 node e2e/workspace.mjs      SHOTS=dir also writes screenshots
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const BASE = (process.env.TERM_URL || 'http://127.0.0.1:8090').replace(/\/$/, '');
const headers = process.env.TERM_KEY ? { 'X-Terminal-Key': process.env.TERM_KEY } : {};
const SHOTS = process.env.SHOTS || '';
const api = async (p) => (await fetch(BASE + p, { headers })).json();
let fails = 0;
const check = (label, ok, detail = '') => { console.log(`  ${ok ? 'OK  ' : 'FAIL'} ${label}${detail ? ' — ' + detail : ''}`); if (!ok) fails++; };
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: SHOTS ? 2 : 1 });
const pg = await ctx.newPage();
if (process.env.TERM_KEY) await pg.setExtraHTTPHeaders(headers);
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` }); };
const ready = (page) => page.waitForFunction(() => window.__smtChart?.bars() > 0 && window.__smtChart?.range() != null, null, { timeout: 30000 });
const W = () => pg.evaluate(() => ({ chart: window.__smtChart.paneWidth(), h: window.__smtChart.paneHeight(), win: window.innerWidth, winH: window.innerHeight }));
const box = async (id) => (await pg.getByTestId(id).count()) ? await pg.getByTestId(id).boundingBox() : null;

await pg.goto(BASE + '/', { waitUntil: 'networkidle' });
await pg.evaluate(() => localStorage.removeItem('smt_workspace_v2'));
await pg.reload({ waitUntil: 'networkidle' });
await ready(pg);
await shot(pg, '01-default-workspace');
check('no indicator is drawn by default (moving averages stay off until switched on)', (await pg.evaluate(() => window.__smtChart.studies().length)) === 0);

console.log('== version identification ==');
const hb = (await api('/api/terminal/health')).build;
check('toolbar shows the running version', (await pg.getByTestId('version').innerText()) === `V${hb.version}`, await pg.getByTestId('version').innerText());
check('toolbar shows the environment', (await pg.getByTestId('environment').innerText()) === hb.environment, hb.environment);
// stress-box-v1 (9 Dec 2026; in the menu bar since 10 Dec): SignalMesh's stress word of the instrument — word, coverage as n/m, age; the full display and date on hover
{ const sb = pg.getByTestId('stress-box'); await sb.waitFor({ timeout: 15000 }); const t = (await sb.innerText()).replace(/\s+/g, ' ');
  const tip = await sb.getAttribute('title');
  check('the Stress Monitor box in the menu bar prints the word with its coverage and its age', /^STRESS (NORMAL|ELEVATED|CRITICAL|UNKNOWN) \d+\/\d+( · not measured)? · (\d+ d old|no date)$/.test(t), t);
  check('its hover text starts with SignalMesh\'s full display and the date', /^(NORMAL|ELEVATED|CRITICAL|UNKNOWN) \(\d+ of \d+ indicators measured\) · as of \d{4}-\d{2}-\d{2}/.test(tip || ''), (tip || '').slice(0, 80));
  check('the stress box is inside the top bar, not in the chart', await sb.evaluate((e) => !e.closest('.chart-sub') && !e.closest('.chart-body')));
  check('the stress box is still (daily data, not an alarm) and its tooltip says display only', await sb.evaluate((e) => getComputedStyle(e).animationName === 'none' && /not a signal/.test(e.getAttribute('title') || ''))); }
// radar-strip-v1 (17 Dec 2026): SignalMesh's Asset Radar (early-move-v1) as a third row of the toolbar — the attention assets in SignalMesh's order; a click opens the chart
{ const rs = pg.getByTestId('radar-strip'); await rs.waitFor({ timeout: 15000 });
  const rad = await api('/api/terminal/early-move'); const chips = pg.getByTestId('radar-chip'); const texts = (await chips.allInnerTexts()).map((t) => t.replace(/\s+/g, ' '));
  check('the Asset Radar row is in the top bar and lists what SignalMesh lists, in its order', await rs.evaluate((e) => !!e.closest('.topbar')) && rad.state === 'ANSWERED' && texts.length === Math.min(rad.rows.length, 12) && texts.every((t, i) => t.startsWith(rad.rows[i].symbol + ' ')), texts.join(' | '));
  check('each radar asset prints SignalMesh\'s state word, and an arrow only with a measured direction', texts.every((t, i) => new RegExp(`^[A-Z0-9]+${rad.rows[i].direction ? ' [▲▼]' : ''} · ${rad.rows[i].state}( [+-]?\\d+\\.\\d{2}%)?$`).test(t)), texts[0]);
  const rh = (await rs.boundingBox()).height;
  check('the radar row is one line and says display only on hover', rh <= 26 && /not a signal/.test(await chips.first().getAttribute('title') || ''), `${rh}px`);
  // 2.40.1 (Shyam, 17 Dec: "this slider text very hard to read" · "all show red color"): the last change stands still and whole; a colour says one thing
  if (rad.feed.length) { const rf = pg.getByTestId('radar-feed'); const fb = await rf.boundingBox(), rb = await rs.boundingBox(); const ft = (await rf.innerText()).replace(/\s+/g, ' ');
    const moves = await rs.evaluate((e) => [e, ...e.querySelectorAll('*')].filter((x) => getComputedStyle(x).animationName !== 'none' || getComputedStyle(x).transform !== 'none').length);
    check('the radar\'s last change stands still, is whole and is inside the row', moves === 0 && fb.x >= rb.x && fb.x + fb.width <= rb.x + rb.width + 0.5 && new RegExp(`^(change \\d+/${rad.feed.length}|last change) \\d\\d:\\d\\d [A-Z0-9]+ .+ → .+$`).test(ft), `${ft} · ${moves} moving part(s) · ${Math.round(fb.x + fb.width)} of ${Math.round(rb.x + rb.width)}px`); }
  else check('the radar\'s last change stands still, is whole and is inside the row', false, 'this feed sent no change to look at');
  { const seen = await rs.evaluate((e) => [...e.querySelectorAll('[data-testid=radar-chip]')].map((c) => ({ word: c.getAttribute('data-word'), frame: getComputedStyle(c).color, up: [...c.querySelectorAll('.radar-up')].map((x) => getComputedStyle(x).color), down: [...c.querySelectorAll('.radar-down')].map((x) => getComputedStyle(x).color) })));
    const RED = 'rgb(251, 113, 133)', GREEN = 'rgb(52, 211, 153)'; const frames = {}; for (const c of seen) (frames[c.word] ||= new Set()).add(c.frame);
    check('a radar colour says one thing: the frame is the stage (MOVING is not red), green and red are the direction only', seen.length > 0 && seen.every((c) => c.frame !== RED && c.frame !== GREEN && c.up.every((x) => x === GREEN) && c.down.every((x) => x === RED))
      && Object.values(frames).every((f) => f.size === 1) && new Set(Object.values(frames).map((f) => [...f][0])).size === Object.keys(frames).length, Object.entries(frames).map(([w, f]) => `${w} ${[...f][0]}`).join(' · ')); }
  const before = await pg.locator('select[aria-label=Symbol]').inputValue();
  const open = pg.locator('[data-testid=radar-chip]:not([disabled])'); let want = null;
  for (let i = 0; i < await open.count(); i++) { const s = await open.nth(i).getAttribute('data-symbol'); if (s !== before) { want = s; break; } }
  if (want) { await pg.locator(`[data-testid=radar-chip][data-symbol="${want}"]`).click(); await pg.waitForFunction((s) => document.querySelector('.pricebox')?.getAttribute('data-symbol') === s, want, { timeout: 15000 });
    check('a click on a radar asset opens its chart', (await pg.locator('select[aria-label=Symbol]').inputValue()) === want, want);
    await pg.locator('select[aria-label=Symbol]').selectOption(before); await pg.waitForFunction((s) => document.querySelector('.pricebox')?.getAttribute('data-symbol') === s, before, { timeout: 15000 }); await ready(pg); }
  else check('a click on a radar asset opens its chart', false, 'no radar asset other than the open one is in the instrument list of this feed'); }
check('toolbar shows build number and git commit of the server build', (await pg.getByTestId('build-commit').innerText()).includes(hb.commit), await pg.getByTestId('build-commit').innerText());
check('fixture data is named in the toolbar when it is fixtures', hb.data !== 'TEST FIXTURES' || (await pg.getByTestId('data-kind').innerText()) === 'TEST FIXTURES');
check('the page in the browser is the same build as the server', !(await pg.getByTestId('version-badge').innerText()).includes('RELOAD'));
await pg.getByTestId('version-badge').click(); await pg.getByTestId('about').waitFor();
check('release history lists the running version first', (await pg.locator('.release').first().innerText()).startsWith(hb.version));
await pg.keyboard.press('Escape'); await pg.getByTestId('about').waitFor({ state: 'detached' });

console.log('== live forming bar (display only) ==');
const lv = await api('/api/terminal/live?symbol=GOLD&tf=15m');
if (lv.state === 'LIVE' || lv.state === 'FROM_1M') {
  await pg.waitForFunction(() => window.__smtChart.liveBars() > 0, null, { timeout: 15000 });
  const closedN = await pg.evaluate(() => window.__smtChart.bars());
  let a1 = await pg.evaluate(() => window.__smtChart.lastValue());
  const lastClosed = (await api('/api/terminal/candles?symbol=GOLD&tf=15m&n=10')).candles.at(-1).time;
  // The chart and the candles route are read at two moments. When a 15m bar closes between them, the bar the chart had
  // as forming IS the route's newest closed bar and the two times are equal (seen in CI at 15:30:00 UTC). That is the
  // check racing the clock, not the chart: give the chart its next poll, then judge what it draws.
  if (!(a1.time > lastClosed)) {
    await pg.waitForFunction((t) => window.__smtChart.lastValue()?.time > t, lastClosed, { timeout: 20000 }).catch(() => {});
    a1 = await pg.evaluate(() => window.__smtChart.lastValue());
  }
  check('a forming bar is drawn after the newest closed bar', a1.time > lastClosed, JSON.stringify(a1));
  await pg.waitForFunction((c) => window.__smtChart.lastValue()?.close !== c, a1.close, { timeout: 15000 });
  check('and it moves between polls', true);
  check('the closed series is unchanged by it', (await pg.evaluate(() => window.__smtChart.bars())) === closedN);
  check('the chart says which source the forming bar has', (await pg.getByTestId('live-state').innerText()).includes(lv.state === 'LIVE' ? 'LIVE BAR' : 'from 1m'));
} else console.log(`  NOTE no forming bar available here (${lv.state}) — live checks skipped`);

console.log('== brain plan and desk lanes ==');
const dv = await api(`/api/terminal/decision?symbol=${await pg.locator('.pricebox').getAttribute('data-symbol')}`);
await pg.getByTestId('desk-lanes').waitFor();
// macro-box-v1 (10 Dec 2026): three parts per macro symbol, kept apart; the plan-state card is one state and its Why in the short view
{ const mr = pg.getByTestId('macro-readings'); await mr.waitFor({ timeout: 15000 });
  check('macro readings: DXY, US10Y and VIX each have a bias, an official and an own-bars part', await mr.evaluate((e) => ['DXY', 'US10Y', 'VIX'].every((s) => { const r = e.querySelector(`[data-testid="macro-${s}"]`); return r && ['bias', 'official', 'bars'].every((p) => r.querySelector(`[data-part="${p}"]`)); })));
  check('macro readings: the official value carries its date and the label FRED daily', /FRED daily [\d.]+ percent as of \d{4}-\d{2}-\d{2}/i.test((await pg.getByTestId('macro-US10Y').innerText()).replace(/\s+/g, ' ')), (await pg.getByTestId('macro-US10Y').innerText()).replace(/\s+/g, ' '));
  { const np = await pg.getByTestId('macro-US10Y-note-price').innerText(); const row = await pg.getByTestId('macro-US10Y').innerText();
    check('macro readings: the note price is its own line under US10Y — named a price, with its bars state and why, no arrow; US10Y own bars NONE prints its why',
      /note price UST10Y/i.test(np) && /opposite to the yield/.test(np) && /bars NONE · /.test(np) && !/[↑↓▲▼]/.test(np) && !row.includes('UST10Y') && /own 15m bars NONE · /i.test(row)); }
  if (dv.summary !== 'READY') check('short view, no plan ready: the plan card hides the planner note, the execution line and the idle side cards', await pg.evaluate(() => { const off = (q) => { const e = document.querySelector(q); return !e || getComputedStyle(e).display === 'none' || e.offsetParent === null; };
    return document.querySelector('[data-testid=decision-panel]').getAttribute('data-detail') !== 'off' || (off('[data-testid=plan-state-note]') && off('[data-testid=plan-execution-line]') && off('[data-testid=plan-sides]') && !off('[data-testid=plan-state]')); })); }
check('Latest brain plan shows the engine\'s plan state', (await pg.getByTestId('brain-plan').innerText()).toUpperCase().includes(dv.brain_plan.state.replace('_', ' ')));
check('one row per desk lane, marked PAPER', (await pg.locator('[data-testid=desk-lanes] .lane').count()) === dv.lanes.length && (await pg.getByTestId('desk-lanes').innerText()).includes('PAPER'), `${dv.lanes.length} lanes`);
// desk-evidence-v1 — the platform's own evidence beside the lanes (PAPER): a break word, a lane's own history, the verdict board
const staleLane = dv.lanes.find((l) => l.stale_context && l.stale_context.word);
check('a stale lane shows the platform\'s break word beside its reason and is still WAIT', !staleLane || ((await pg.getByTestId('lane-break-word').first().innerText()).includes(staleLane.stale_context.word) && staleLane.decision === 'WAIT' && staleLane.entry == null));
const histLane = dv.lanes.find((l) => l.own_history);
check('a lane holding a setup shows its OWN history with both verdict words, as the platform sent them', !histLane || (await (async () => { const t = await pg.getByTestId('lane-own-history').first().innerText(); return histLane.own_history.n ? t.includes(`n=${histLane.own_history.n}`) && (!histLane.verdict_v2 || t.includes(histLane.verdict_v2.verdict)) && (!histLane.verdict_v1 || t.includes(histLane.verdict_v1.verdict)) : t.includes('UNKNOWN (n=0)'); })()));
check('lanes without a setup show no history line at all', (await pg.getByTestId('lane-own-history').count()) === dv.lanes.filter((l) => l.own_history).length);
const vbd = dv.verdict_board;
check('the verdict board is labelled PAPER and is folded until asked for', (await pg.getByTestId('verdict-board').innerText()).includes('PAPER') && (await pg.getByTestId('verdict-board-rows').count()) === 0);
if (vbd.state === 'OK') {
  check('the platform\'s sentence about its history cells is printed word for word, before the box is opened', !vbd.cells_note || (await pg.getByTestId('verdict-board-cells-note').innerText()).trim() === vbd.cells_note);
  await pg.getByTestId('verdict-board-toggle').click(); await pg.getByTestId('verdict-board-rows').waitFor();
  const vt = await pg.getByTestId('verdict-board').innerText();
  check('the verdict board has one row per platform cell, the live setup marked', (await pg.locator('[data-testid=verdict-board-rows] .vrow').count()) === vbd.rows.length && (await pg.locator('[data-testid=verdict-board-rows] .vrow.sel').count()) === vbd.rows.filter((r) => r.current).length);
  check('every cell shows the platform\'s own n, V2 word, V1 word and change word', vbd.rows.every((r) => vt.includes(r.change) && vt.includes(r.v2.verdict) && vt.includes(r.v1.verdict) && vt.includes(String(r.n))));
  check('the platform\'s "not" and "authority" sentences are printed verbatim', (await pg.getByTestId('verdict-board-not').innerText()).includes(vbd.is_not) && (await pg.getByTestId('verdict-board-authority').innerText()).includes(vbd.authority));
  check('it is never titled or described as a performance comparison', !/performs? better than|outperform|performance comparison/i.test(vt.replace(vbd.is_not, '')));
  await shot(pg, '06g-verdict-board');
  await pg.getByTestId('verdict-board-toggle').click();
} else {
  check('a verdict board that is absent or failed says so in words', /NOT AVAILABLE|FAULT/.test(await pg.getByTestId('verdict-board-state').innerText()));
}

console.log('== 2. hide and restore both side panels ==');
const w0 = await W();
await pg.getByTestId('toggle-left').click(); await pg.getByTestId('toggle-right').click(); await pg.waitForTimeout(300);
const w1 = await W();
check('both side panels hidden', !(await box('panel-left')) && !(await box('panel-right')));
check('chart takes the full width when both are hidden', w1.chart >= w1.win - 4, `chart ${w1.chart}px of ${w1.win}px (was ${w0.chart}px)`);
await shot(pg, '02-side-panels-hidden');
await pg.getByTestId('toggle-left').click(); await pg.getByTestId('toggle-right').click(); await pg.waitForTimeout(300);
check('both side panels restored at their widths', (await box('panel-left'))?.width === 300 && (await box('panel-right'))?.width === 330);
check('chart back to its previous width', (await W()).chart === w0.chart);

console.log('== 1. full-screen chart ==');
await pg.getByTestId('toggle-full').click(); await pg.waitForTimeout(300);
const wf = await W();
check('every panel hidden in full-screen', !(await box('panel-left')) && !(await box('panel-right')) && !(await box('panel-bottom')));
check('chart fills the window', wf.chart >= wf.win - 4 && wf.h >= wf.winH * 0.82, `${wf.chart}x${wf.h} of ${wf.win}x${wf.winH}`);
check('in the full-screen chart the Asset Radar sits inside the tools row and takes no height of its own', await pg.getByTestId('radar-strip').evaluate((e) => e.getAttribute('data-form') === 'inline' && !!e.closest('.bar-row.tools')) && (await pg.getByTestId('radar-chip').count()) > 0);
check('chart still has its data and newest bar in view', await pg.evaluate(() => { const h = window.__smtChart; const y = h.lastBarY(); return h.bars() > 0 && y != null && y > 0 && y < h.paneHeight(); }));
await shot(pg, '03-full-screen-chart');
await pg.keyboard.press('Escape'); await pg.waitForTimeout(300);
check('Esc restores the panels', !!(await box('panel-left')) && !!(await box('panel-right')) && !!(await box('panel-bottom')));

console.log('== 3. resize panels by dragging their borders ==');
const drag = async (id, dx, dy) => { const s = await pg.getByTestId(id).boundingBox(); const x = s.x + s.width / 2, y = s.y + s.height / 2;
  await pg.mouse.move(x, y); await pg.mouse.down(); await pg.mouse.move(x + dx / 2, y + dy / 2, { steps: 4 }); await pg.mouse.move(x + dx, y + dy, { steps: 4 }); await pg.mouse.up(); await pg.waitForTimeout(200); };
await drag('split-market-watch-width', 120, 0);
await drag('split-decision-panel-width', -90, 0);
await drag('split-toolbox-height', 0, -110);
const L = (await box('panel-left')).width, R = (await box('panel-right')).width, Bh = (await box('panel-bottom')).height;
check('Market Watch widened by the drag', Math.abs(L - 420) <= 3, `${L}px`);
check('Decision panel widened independently', Math.abs(R - 420) <= 3, `${R}px`);
check('Toolbox made taller', Math.abs(Bh - 360) <= 3, `${Bh}px`);
await shot(pg, '04-resized-panels');

console.log('== 4. workspace persists across a reload ==');
await pg.getByTestId('toggle-right').click();
await pg.getByRole('tab', { name: /Account Information/ }).click();
await pg.reload({ waitUntil: 'networkidle' }); await ready(pg);
check('widths and heights restored', (await box('panel-left'))?.width === L && (await box('panel-bottom'))?.height === Bh, `left ${(await box('panel-left'))?.width} bottom ${(await box('panel-bottom'))?.height}`);
check('hidden panel stays hidden', !(await box('panel-right')));
check('selected Toolbox tab restored', (await pg.getByRole('tab', { selected: true }).innerText()).startsWith('Account Information'));
await pg.getByTestId('toggle-right').click(); await pg.waitForTimeout(200);
check('re-shown panel kept its dragged width', (await box('panel-right'))?.width === R);
await pg.getByTestId('reset-layout').click(); await pg.waitForTimeout(300);
check('reset layout restores the defaults', (await box('panel-left'))?.width === 300 && (await box('panel-right'))?.width === 330 && (await box('panel-bottom'))?.height === 250);

console.log('== 5. open a signal: originating engine and strategy ==');
const all = await api('/api/terminal/signals?bucket=all');
const sig = all.rows.find((s) => s.bucket === 'EXPIRED') || all.rows[0];
const det = await api(`/api/terminal/signals/${encodeURIComponent(sig.signal_id)}`);
await pg.getByRole('tab', { name: /Trade History/ }).click();
await pg.getByRole('button', { name: /expired & rejected signals/ }).click();
await pg.locator('[data-testid=signal-table] tr.row', { hasText: sig.signal_id }).first().click();
await pg.getByTestId('signal-headline').waitFor();
const field = async (k) => (await pg.locator(`[data-testid=signal-origin] [data-field=${k}]`).innerText()).trim();
check('signal id shown', (await field('signal_id')).startsWith(sig.signal_id));
check('originating engine shown with its source field', (await field('originating_engine')).startsWith(String(det.origin.originating_engine.value)), await field('originating_engine'));
check('strategy name is the engine\'s word or UNKNOWN, never invented', (await field('strategy_name')).startsWith(String(det.origin.strategy_name.value)), await field('strategy_name'));
check('strategy version is the engine\'s word or UNKNOWN', (await field('strategy_version')).startsWith(String(det.origin.strategy_version.value)), await field('strategy_version'));
console.log('== 9. a signal is not shown as a broker execution ==');
const head = await pg.getByTestId('signal-headline').innerText();
check('headline says recommendation unless a broker row is linked', det.is_broker_execution ? head.includes('BROKER EXECUTION') : head.includes('RECOMMENDATION') && !head.includes('BROKER EXECUTION'), head.replace(/\n/g, ' | '));
const stages = await pg.$$eval('ol.stages li', (els) => Object.fromEntries(els.map((e) => [e.dataset.stage, e.dataset.state])));
check('five stages kept apart (generated / approved / submitted / filled / closed)', ['generated', 'council', 'user', 'submitted', 'filled', 'closed'].every((k) => k in stages), JSON.stringify(stages));
check('lifecycle states equal the adapter\'s', JSON.stringify(stages) === JSON.stringify(Object.fromEntries(det.lifecycle.map((s) => [s.key, s.state]))));
await shot(pg, '05-signal-information');
await pg.keyboard.press('Escape');
await pg.getByRole('tab', { name: /Active Signals/ }).click();
check('Active Signals is labelled as recommendations, not broker orders', (await pg.locator('.wall.signal').first().innerText()).includes('Not broker orders'));
await pg.getByRole('tab', { name: /Open Positions/ }).click();
check('Open Positions is labelled as broker records, not signals', (await pg.locator('.wall.broker').first().innerText()).includes('BROKER'));

console.log('== 6/7/8. accounts: only connected ones, switch, figures are the selected account\'s ==');
const acc = await api('/api/terminal/accounts');
const money = (v) => v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
if (!acc.accounts.length) { console.log('  NOTE no broker account connected — account checks skipped'); }
else {
  await pg.getByRole('tab', { name: /Account Information/ }).click();
  for (const a of acc.accounts.slice(0, 2)) {
    await pg.getByTestId('account-selector').locator('button.acct-btn').click();
    check(`selector lists exactly the ${acc.accounts.length} connected account(s)`, (await pg.getByTestId('account-option').count()) === acc.accounts.length);
    await pg.getByTestId('account-option').nth(acc.accounts.indexOf(a)).click();
    const d = await api(`/api/terminal/account?id=${a.id}`);
    await pg.waitForFunction((t) => document.querySelector('[data-testid=sb-balance]')?.textContent?.startsWith(t), a.balance == null ? 'NOT AVAILABLE' : money(a.balance), { timeout: 15000 });
    const eq = await pg.getByTestId('sb-equity').innerText();
    check(`${a.environment} ${a.login_masked ?? 'account'}: balance and equity on screen are this account's`, eq.startsWith(a.equity == null ? 'NOT AVAILABLE' : money(a.equity)), `equity ${eq}`);
    const info = pg.getByTestId('account-info');
    for (const k of ['used_margin', 'margin_level']) if (a[k] == null) check(`${a.environment}: ${k} not reported -> NOT AVAILABLE (not calculated)`, (await info.locator(`[data-field=${k}] .v`).innerText()) === 'NOT AVAILABLE');
    check(`${a.environment}: DEMO/LIVE badge matches the broker row`, (await pg.getByTestId('statusbar').locator('.env').innerText()).includes(a.environment === 'UNKNOWN' ? 'UNKNOWN' : a.environment));
    await pg.getByRole('tab', { name: /Open Positions/ }).click();
    await pg.waitForFunction((n) => document.querySelectorAll('[data-testid=broker-positions] tbody tr td.mono').length >= 0 && !document.querySelector('[data-testid=broker-positions]')?.textContent?.includes('loading'), d.positions.length);
    const rows = await pg.$$eval('[data-testid=broker-positions] tbody tr', (els) => els.map((e) => e.children[1]?.textContent).filter((x) => x && x.trim()));
    check(`${a.environment}: open positions are this account's only`, JSON.stringify(rows) === JSON.stringify(d.positions.map((p) => p.symbol)), JSON.stringify(rows));
    await pg.getByRole('tab', { name: /Pending Orders/ }).click();
    const orows = await pg.$$eval('[data-testid=broker-orders] tbody tr', (els) => els.map((e) => e.children[1]?.textContent).filter((x) => x && x.trim()));
    check(`${a.environment}: pending orders are this account's only`, JSON.stringify(orows) === JSON.stringify(d.orders.map((p) => p.symbol)), JSON.stringify(orows));
    await pg.getByRole('tab', { name: /Account Information/ }).click();
    await shot(pg, `06-account-${a.environment.toLowerCase()}-${acc.accounts.indexOf(a)}`);
  }
  if (acc.accounts.length < 2) console.log('  NOTE only one connected account — switching between two could not be demonstrated here');
}

console.log('== Smart Money Concepts overlays (display only) ==');
const smc = () => pg.evaluate(() => window.__smtChart.smc());
const FEATS = ['sr', 'fvg', 'bos', 'choch', 'ob', 'liq', 'idm'];
const settle = (fn, arg) => pg.waitForFunction(fn, arg, { timeout: 15000 });
await pg.getByRole('button', { name: 'M15', exact: true }).click(); await ready(pg);
const dec0 = await api('/api/terminal/decision?symbol=GOLD'); const price0 = await pg.getByTestId('header-price').innerText();
check('every study is off by default', Object.values((await smc()).counts).every((n) => n === 0));
let indep = true; const seen = {};
for (const f of FEATS) {
  await pg.getByTestId(`smc-${f}`).click();
  await settle((x) => window.__smtChart.smc().counts[x] > 0, f).catch(() => {});
  const c = (await smc()).counts; seen[f] = c[f];
  if (!(c[f] > 0) || FEATS.some((o) => o !== f && c[o] !== 0)) indep = false;
  await pg.getByTestId(`smc-${f}`).click();
  await settle((x) => window.__smtChart.smc().counts[x] === 0, f);
}
check('1. each overlay switches on and off by itself', indep, JSON.stringify(seen));
// label-desk-v1 (2.42.0) — "tidy labels": ON by default, one list of labels for every drawing layer; OFF = every layer as before
{
  const tidy = pg.getByTestId('tidy-labels').locator('input');
  for (const f of FEATS) await pg.getByTestId(`smc-${f}`).click();
  await settle((n) => Object.values(window.__smtChart.smc().counts).filter((x) => x > 0).length >= n, FEATS.length - 1).catch(() => {});
  await pg.waitForTimeout(400);
  const on = await pg.evaluate(() => window.__smtChart.labelDesk());
  check('tidy labels is on by default and the label desk places the labels of the picture', (await tidy.isChecked()) && on.on === true && on.placed > 0, JSON.stringify(on));
  await tidy.uncheck(); await pg.waitForTimeout(300);
  check('tidy labels off: the desk is off and the chart still draws', (await pg.evaluate(() => window.__smtChart.labelDesk().on)) === false && Object.values((await smc()).counts).some((n) => n > 0));
  // 2.42.0: `.chart-body > div { inset: 0 }` stretched the structure badge to the chart's full height: a dark veil over the left of the candles
  const badge = await pg.evaluate(() => { const b = document.querySelector('.chart-badge'), c = document.querySelector('.chart-body'); if (!b || !c) return null; const r = b.getBoundingClientRect(), k = c.getBoundingClientRect(), cs = getComputedStyle(b); return { h: Math.round(r.height), body: Math.round(k.height), right: cs.right, bottom: cs.bottom }; });
  check('the structure badge is a small box, not a veil over the chart', badge != null && badge.bottom !== '0px' && badge.right !== '0px' && badge.h < badge.body * 0.75, JSON.stringify(badge));
  await tidy.check();
  for (const f of FEATS) await pg.getByTestId(`smc-${f}`).click();
  await settle(() => Object.values(window.__smtChart.smc().counts).every((n) => n === 0));
}
// ONE SWITCH in the Indicators list for the six parts Shyam named (S/R, FVG, liquidity, CHoCH, order blocks, BOS) and the plan
// with entry / SL / TP (Strategy 5, smc-ob-v1); inducement is not one of them
const SIX = ['sr', 'fvg', 'liq', 'choch', 'ob', 'bos'];
const together = pg.getByTestId('ind-smc-together');
await pg.getByTestId('chart-indicators').click(); await together.check(); await pg.keyboard.press('Escape');
await settle((six) => six.every((f) => window.__smtChart.smc().counts[f] > 0), SIX);
const six = (await smc()).counts;
check('1a. the one Smart Money switch turns the six parts on together, and inducement stays off', SIX.every((f) => six[f] > 0) && six.idm === 0, JSON.stringify(six));
await pg.getByTestId('chart-indicators').click();
check('1a2. the same switch ticks the Smart Money plan (Strategy 5) in the pattern studies, and its report is on screen', (await pg.getByTestId('ind-st-s-smc').isChecked()) && (await pg.getByTestId('st-s-smc-report').count()) === 1);
await pg.keyboard.press('Escape');
check('1b. each part\'s own switch shows ON in the Smart Money bar', (await Promise.all(SIX.map((f) => pg.getByTestId(`smc-${f}`).getAttribute('aria-pressed')))).every((v) => v === 'true'));
await pg.getByTestId('smc-fvg').click(); await settle(() => window.__smtChart.smc().counts.fvg === 0);
await pg.getByTestId('chart-indicators').click();
const part = await together.evaluate((el) => ({ checked: el.checked, some: el.indeterminate }));
check('1c. with one part switched off the one switch reads "some", not on', part.checked === false && part.some === true && (await pg.getByTestId('smc-together-label').getAttribute('title')).includes('some of the seven are on'), JSON.stringify(part));
await together.check(); await settle(() => window.__smtChart.smc().counts.fvg > 0); await together.uncheck(); await pg.keyboard.press('Escape');
await settle(() => Object.values(window.__smtChart.smc().counts).every((n) => n === 0));
await pg.getByTestId('chart-indicators').click();
check('1d. switching it off switches the six and the plan off', Object.values((await smc()).counts).every((n) => n === 0) && !(await pg.getByTestId('ind-st-s-smc').isChecked()) && (await pg.getByTestId('st-s-smc-report').count()) === 0);
await pg.keyboard.press('Escape');
await pg.getByTestId('smc-show-all').click(); await settle(() => Object.values(window.__smtChart.smc().counts).filter((n) => n > 0).length >= 6);
const allOn = await smc();
check('2. several overlays operate at once', Object.values(allOn.counts).filter((n) => n > 0).length >= 6, JSON.stringify(allOn.counts));
check('7. the chart stays responsive (overlay paint time)', allOn.drawMs < 25, `${allOn.drawMs.toFixed(1)} ms`);
await pg.getByTestId('smc-tf-ob').selectOption('1h'); await settle(() => window.__smtChart.smc().tfs.includes('1h'));
check('3a. a higher-timeframe study loads its own timeframe beside the chart\'s', (await smc()).tfs === '15m,1h', (await smc()).tfs);
await pg.getByRole('button', { name: 'H1', exact: true }).click(); await ready(pg);
// the timeframe word changes on the click, the 1h study arrives from the adapter after it: wait for what the check asserts, not only for the word
await settle(() => window.__smtChart.smc().tfs === '1h' && Object.values(window.__smtChart.smc().counts).some((n) => n > 0));
check('3b. switching the chart timeframe re-analyses on the new timeframe', (await smc()).tfs === '1h' && Object.values((await smc()).counts).some((n) => n > 0));
await pg.getByRole('button', { name: 'M15', exact: true }).click(); await ready(pg);
const bull = await (async () => { await pg.getByTestId('smc-side').selectOption('bull'); await pg.waitForTimeout(300); return (await smc()).counts; })();
check('bullish-only draws fewer structures than both sides', bull.fvg <= allOn.counts.fvg && bull.bos <= allOn.counts.bos && (bull.fvg + bull.bos + bull.ob) < (allOn.counts.fvg + allOn.counts.bos + allOn.counts.ob));
await pg.getByTestId('smc-side').selectOption('both');
const dec1 = await api('/api/terminal/decision?symbol=GOLD');
check('6. SignalMesh decision, levels and price are untouched by the overlays', ['engine_status', 'summary', 'entry', 'sl', 'tp1', 'tp2', 'grade', 'score'].every((k) => JSON.stringify(dec0[k]) === JSON.stringify(dec1[k])) && JSON.stringify(dec0.levels) === JSON.stringify(dec1.levels) && (await pg.getByTestId('header-price').innerText()) === price0);
await pg.getByTestId('smc-method').click(); await pg.getByTestId('smc-method-panel').waitFor();
check('the method and calculation times are shown', (await pg.getByTestId('smc-method-panel').innerText()).includes('no lookahead') && (await pg.locator('[data-testid=smc-method-panel] tbody tr').count()) >= 1);
await shot(pg, '06c-smc-method'); await pg.locator('[data-testid=smc-method-panel] button').first().click();
await shot(pg, '06d-smc-all-overlays');
await pg.reload({ waitUntil: 'networkidle' }); await ready(pg);
await settle(() => Object.values(window.__smtChart.smc().counts).filter((n) => n > 0).length >= 6);
check('8. overlay choices survive a reload', (await pg.getByTestId('smc-ob').getAttribute('aria-pressed')) === 'true' && (await pg.getByTestId('smc-tf-ob').inputValue()) === '1h');
await pg.getByTestId('smc-reset').click(); await settle(() => Object.values(window.__smtChart.smc().counts).every((n) => n === 0));
check('reset switches every study off', (await pg.getByTestId('smc-fvg').getAttribute('aria-pressed')) === 'false');

console.log('== narrow desktop window ==');
await pg.setViewportSize({ width: 930, height: 620 }); await pg.waitForTimeout(400);
const nw = await W();
check('chart keeps at least 320px in a 930px window with every panel open', nw.chart >= 320, `${nw.chart}px`);
check('chart keeps at least 160px of height in a 620px-high window', nw.h >= 160, `${nw.h}px`);
check('no sideways page scroll in a narrow window', (await pg.evaluate(() => document.documentElement.scrollWidth)) <= 930);
await shot(pg, '06b-narrow-window');
await pg.setViewportSize({ width: 1600, height: 900 }); await pg.waitForTimeout(300);

console.log('== chart tools ==');
await pg.getByTestId('chart-fit').click(); await pg.waitForTimeout(300);
const fitv = await pg.evaluate(() => { const h = window.__smtChart; const r = h.range(); return { from: r.from, to: r.to, n: h.bars() }; });
check('fit shows every loaded bar', fitv.from <= 1 && fitv.to >= fitv.n - 2, JSON.stringify(fitv));
await pg.getByTestId('chart-indicators').click(); await pg.locator('.menu label').first().click(); await pg.waitForTimeout(200);
check('an indicator from the registry is drawn', (await pg.evaluate(() => window.__smtChart.studies().length)) === 1);
await pg.locator('.menu label').first().click(); await pg.keyboard.press('Escape');
check('and removed again (off by default)', (await pg.evaluate(() => window.__smtChart.studies().length)) === 0);

console.log('== forecast journal (terminal study, own store) ==');
const jv = await api('/api/terminal/journal?limit=300');
await pg.evaluate(() => { const w = JSON.parse(localStorage.getItem('smt_workspace_v2') || '{}'); if (w.bottom) { w.full = false; w.bottom.open = true; w.bottom.h = 420; localStorage.setItem('smt_workspace_v2', JSON.stringify(w)); } });
await pg.reload({ waitUntil: 'networkidle' }); await ready(pg);
await pg.getByRole('tab', { name: /Forecast Journal/ }).click();
await pg.getByTestId('journal').waitFor();
const jwall = await pg.locator('.wall.study').innerText();
check('the journal is labelled a terminal study, not SignalMesh, with hypothetical levels', jwall.includes('NOT SIGNALMESH') && jwall.includes('HYPOTHETICAL ANALYSIS LEVEL') && jwall.includes('Not SignalMesh signals, not broker orders'));
check('the method is shown: how forecasts are recorded and scored', (await pg.locator('[data-testid=journal-method] li').count()) === jv.rules.length && jv.rules.length >= 10);
if (jv.state !== 'READY') {
  check('no journal file configured is said plainly', (await pg.getByTestId('journal-state').innerText()).includes('NOT CONFIGURED'));
} else {
  check('the store is the terminal\'s own and append-only', jv.store.append_only === true && (await pg.getByTestId('journal-store').innerText()).includes('YES'));
  if (!jv.rows.length) {
    check('an empty journal says 0 forecasts and UNKNOWN, never a number', (await pg.getByTestId('journal-empty').innerText()).startsWith('0 forecasts') && (await pg.getByTestId('journal-stats').innerText()).includes('UNKNOWN'));
  } else {
    const now = await api('/api/terminal/journal?limit=300');
    check('every recorded forecast is listed', Math.abs((await pg.locator('[data-testid=journal-rows] tbody tr.row').count()) - now.rows.length) <= 6, `${now.rows.length} rows`);
    check('hit rates are shown per module / symbol / timeframe with the sample size', (await pg.locator('[data-testid=journal-stats] tbody tr').count()) === now.stats.length && now.stats.every((g) => /LUCK|SMALL SAMPLE|JUDGEABLE|NO FINISHED/.test(g.sample)));
    const sumRows = pg.locator('[data-testid=journal-summary] tbody tr');
    const sumKeys = new Set(now.stats.map((g) => `${g.module}|${g.method_version}|${g.origin}`));
    const sumFinished = (await sumRows.evaluateAll((trs) => trs.map((tr) => Number(tr.children[3].textContent)))).reduce((n, v) => n + v, 0);
    check('each study at a glance: one row per study / method version / record kind, and no finished forecast lost or counted twice', (await sumRows.count()) === sumKeys.size && Math.abs(sumFinished - now.stats.reduce((n, g) => n + g.finished, 0)) <= 6, `${sumKeys.size} rows, ${sumFinished} finished`);
    check('the summary says it pools symbols and is not a verdict, above the per-symbol table', await pg.getByTestId('journal').evaluate((el) => { const t = el.innerText; return t.includes('a first look, not a verdict') && t.indexOf('Each study at a glance') < t.indexOf('Hit rates'); }));
    check('Gold and Silver are separate rows, never pooled', new Set(now.stats.map((g) => `${g.module}|${g.method_version}|${g.symbol}|${g.timeframe}|${g.origin}`)).size === now.stats.length);
    check('losing forecasts are in the record', now.rows.some((r) => r.result.includes('SL')) || now.rows.every((r) => !r.finished), now.rows.filter((r) => r.result.includes('SL')).length + ' SL');
    check('fixture forecasts name the fixture module (never shown as a study)', !(await api('/api/terminal/health')).provider.is_fixture || now.rows.every((r) => ['fixture-demo', 'daily-forecast', 'wolfe-wave', 'elliott-wave', 'swing-setup', 'zigzag-pullback', 'fib-plan', 'trend-pullback', 'asia-sweep', 'break-retest', 'range-revert', 'smc-ob', 'smc-ob-confirm', 'us-index-open', 'sweep-ifvg', 'v18-pullback', 'v18-smart-scalp', 'v1813-pullback', 'v1813-smart-scalp'].includes(r.module)));
    await pg.locator('[data-testid=journal-rows] tbody tr.row').first().click();
    check('a row opens its id and outcome history', (await pg.getByTestId('journal-detail').innerText()).includes('F-'));
  }
}
await shot(pg, '06b-forecast-journal');
check('the journal has no write route', (await fetch(BASE + '/api/terminal/journal', { method: 'POST', headers: { ...headers, 'Content-Type': 'application/json' }, body: '{}' })).status === 405);

console.log('== outlook views (SignalMesh\'s own Market Outlook, Call Ledger and Turning Point record — display only) ==');
// outlook-views-v1: three Toolbox tabs that print what SignalMesh sends (platform 5.210). The terminal calculates none of it.
const osym = await pg.locator('.pricebox').getAttribute('data-symbol');
const ovw = await api(`/api/terminal/outlook?symbol=${osym}`);
await pg.getByTestId('toggle-bottom').click();          // hide the Toolbox: the tabs are gone from the screen
check('with the Toolbox hidden, the Outlook button in the top bar is the way in', (await pg.getByTestId('outlook').count()) === 0 && (await pg.getByTestId('open-outlook').count()) === 1);
await pg.getByTestId('open-outlook').click(); await pg.getByTestId('outlook').waitFor();
check('the Outlook button opens the Toolbox on Market Outlook, with the Call Ledger and Turning Point tabs beside it', (await pg.getByTestId('panel-bottom').count()) === 1 && (await pg.getByRole('tab', { name: /Call Ledger/ }).count()) === 1 && (await pg.getByRole('tab', { name: /Turning Point/ }).count()) === 1);
const ovText = await pg.getByTestId('outlook').innerText();
if (ovw.state === 'NOT_BUILT') {
  check('Market Outlook on a platform without the route says NOT BUILT, never an empty panel', ovText.includes('NOT BUILT'));
} else {
  check('Market Outlook opens with the platform\'s plain sentence', (await pg.getByTestId('outlook-plain').innerText()).trim() === ovw.plain);
  const rd = ovw.read || {};
  if (rd.heading && !rd.series_fault) {
    const up = ovText.toUpperCase();
    check('the three questions are asked in the platform\'s words', ['WHERE HAS PRICE BEEN HEADING?', 'AT WHICH LEVEL DOES IT GET INTERESTING?', 'WHAT WOULD PROVE THIS WRONG?'].every((q) => up.includes(q)));
    check('question one prints the platform\'s own word for what price HAS done', (await pg.getByTestId('outlook-heading').innerText()).trim() === rd.heading.word);
    check('every measured level above and below price is listed with its bar date', (await pg.locator('[data-testid=outlook-above] .ov-level').count()) === rd.above.length && (await pg.locator('[data-testid=outlook-below] .ov-level').count()) === rd.below.length && (rd.above.length + rd.below.length === 0 || / bar · /.test(ovText)));
    check('what would prove it wrong is the platform\'s level, or said to be none', rd.wrong ? (await pg.getByTestId('outlook-q3').innerText()).includes(`a daily close ${rd.wrong.side}`) : (await pg.getByTestId('outlook-q3').innerText()).includes('no trend reading to break'));
  } else {
    check('a reading SignalMesh could not make is printed as UNKNOWN or SERIES FAULT with its reason, and no question is answered', /UNKNOWN|SERIES FAULT/.test(await pg.getByTestId('outlook-state').innerText()) && (await pg.getByTestId('outlook-q1').count()) === 0);
  }
  check('one overview row per asset SignalMesh sent', (await pg.locator('[data-testid=outlook-overview] tbody tr[data-row]').count()) === ovw.overview.length, `${ovw.overview.length} assets`);
  check('the counted record prints the platform\'s verdict word for word', !ovw.track || ovw.track.fault || (await pg.getByTestId('outlook-track-verdict').innerText()).trim() === ovw.track.board.verdict);
  check('the counted record is never coloured green or red', (await pg.locator('[data-testid=outlook-track] .good, [data-testid=outlook-track] .bad').count()) === 0);
  check('no likelihood figure and no certainty word anywhere in Market Outlook', !/probab|confiden/i.test(ovText));
  check('nothing in Market Outlook can be pressed: no button, no ticket', (await pg.locator('[data-testid=outlook] button, [data-testid=outlook] input, [data-testid=outlook] a').count()) === 0);
  await shot(pg, '06h-market-outlook');
}
const led = await api('/api/terminal/call-ledger');
await pg.getByRole('tab', { name: /Call Ledger/ }).click(); await pg.getByTestId('ledger').waitFor();
if (led.state === 'NOT_BUILT') {
  check('the Call Ledger on a platform without the route says NOT BUILT', (await pg.getByTestId('ledger').innerText()).includes('NOT BUILT'));
} else {
  check('the Call Ledger opens with the platform\'s plain sentence', (await pg.getByTestId('ledger-plain').innerText()).trim() === led.plain);
  check('one row per call SignalMesh wrote, or a sentence that none is written yet', led.rows.length ? (await pg.locator('[data-testid=ledger-rows] tbody tr').count()) === led.rows.length : (await pg.getByTestId('ledger-rows').innerText()).includes('No call is written yet'), `${led.rows.length} calls`);
  check('the scoreboard verdict is the platform\'s, word for word', (await pg.getByTestId('ledger-verdict').innerText()).trim() === led.board.verdict);
  check('nothing in the Call Ledger is green or red — a few results are not a trend', (await pg.locator('[data-testid=ledger] .good, [data-testid=ledger] .bad').count()) === 0);
  await shot(pg, '06i-call-ledger');
}
const tpr = await api('/api/terminal/turning-points');
await pg.getByRole('tab', { name: /Turning Point/ }).click(); await pg.getByTestId('turning-points').waitFor();
if (tpr.state === 'NOT_BUILT') {
  check('Turning Point on a platform without the route says NOT BUILT', (await pg.getByTestId('turning-points').innerText()).includes('NOT BUILT'));
} else {
  check('Turning Point opens with the platform\'s plain sentence and its overall word', (await pg.getByTestId('tp-plain').innerText()).trim() === tpr.plain && (await pg.getByTestId('tp-word').innerText()).trim() === tpr.overall.word);
  check('it says why there is no forecast card, in the platform\'s words', (await pg.getByTestId('tp-gate').innerText()).includes(tpr.gate.why));
  check('one box per cell SignalMesh examined', (await pg.getByTestId('tp-cell').count()) === tpr.cells.length, `${tpr.cells.length} cells`);
  check('it shows no direction for today and offers nothing to press', (await pg.locator('[data-testid=turning-points] .good, [data-testid=turning-points] .bad, [data-testid=turning-points] button').count()) === 0);
  await shot(pg, '06j-turning-point');
}

console.log('== limit checklist (terminal study: seven steps for a pending limit order, not a signal) ==');
const lcs = await pg.locator('.pricebox').getAttribute('data-symbol');
const lcd = await api(`/api/terminal/limit-checklist?symbol=${lcs}`);
await pg.getByRole('tab', { name: /Limit Checklist/ }).click(); await pg.getByTestId('limit-checklist').waitFor();
const lct = await pg.getByTestId('limit-checklist').innerText();
check('the limit checklist is labelled a terminal study and not a signal', lct.includes('NOT A SIGNAL') && lct.toLowerCase().includes('not a signal') && lct.includes('In plain words'));
check('it shows the seven steps with the adapter\'s own words, or says why it cannot read', lcd.state === 'OK'
  ? (await pg.locator('[data-testid=lc-steps] tbody tr').count()) === 7 && (await pg.getByTestId('lc-word').innerText()).trim() === lcd.verdict
  : /NOT AVAILABLE|SERIES FAULT/.test(await pg.getByTestId('lc-state').innerText()));
check('nothing in the limit checklist can be pressed: no order button, no ticket', (await pg.locator('[data-testid=limit-checklist] button, [data-testid=limit-checklist] input, [data-testid=limit-checklist] a').count()) === 0);
await shot(pg, '06k-limit-checklist');

console.log('== evidence report (terminal read: twenty questions from what the studies already say, not a signal) ==');
const erd = await api(`/api/terminal/evidence-report?symbol=${lcs}`);
await pg.getByRole('tab', { name: /Evidence Report/ }).click(); await pg.getByTestId('evidence-report').waitFor();
const ert = await pg.getByTestId('evidence-report').innerText();
check('the evidence report is labelled a terminal read and not a signal', ert.includes('NOT A SIGNAL') && ert.includes('In plain words') && (await pg.getByTestId('evidence-report').getAttribute('data-symbol')) === lcs);
check('it shows the twenty sections in order, each with at least one row', erd.sections.length === 20 && (await pg.locator('[data-testid^=er-section-]').count()) === 20
  && (await pg.locator('[data-testid^=er-section-]').evaluateAll((els) => els.every((e, i) => e.getAttribute('data-testid') === `er-section-${i + 1}` && e.querySelectorAll('tbody tr').length > 0))));
const erRows = erd.sections.reduce((n, s) => n + s.rows.length, 0);
check('every row of the adapter is on screen with its own state', (await pg.locator('[data-testid=evidence-report] tr[data-state]').count()) === erRows
  && JSON.stringify(await pg.locator('[data-testid=evidence-report] tr[data-state]').evaluateAll((els) => els.map((e) => e.getAttribute('data-state')))) === JSON.stringify(erd.sections.flatMap((s) => s.rows.map((r) => r.state))), `${erRows} rows`);
const erRow = (n, label) => erd.sections.find((x) => x.n === n).rows.find((r) => r.label === label);
const erSpread = erRow(14, 'current spread');
check('a third target reads NO SOURCE; the current spread is the live bridge\'s own quote or NOT AVAILABLE — on screen as in the adapter; no score is made', erRow(20, 'TP3').state === 'NO SOURCE'
  && ['AS SENT', 'NOT AVAILABLE'].includes(erSpread.state) && (erSpread.state === 'AS SENT') === erSpread.value.includes('bid')
  && (await pg.locator('[data-testid=er-section-20] tr[data-state="NO SOURCE"]').count()) >= 1 && (await pg.locator(`[data-testid=er-section-14] tr[data-state="${erSpread.state}"]`).count()) >= 1
  && !('score' in erd) && erd.not_included.some((t) => t.startsWith('a score')) && (await pg.getByTestId('er-not-included').innerText()).includes('a score'), `current spread ${erSpread.state}`);
const erWhy = await pg.getByTestId('er-v18-why').innerText();
check('the v18 explanation is on the report in the adapter\'s own words (why wait, buy or sell), and in the text for pasting', erd.v18_why.state === 'OK' && erd.v18_why.lines.length === 4
  && erd.v18_why.lines.every((l) => erWhy.includes(l) && erd.text.includes(l)) && erWhy.includes('not TradingView'));
check('the only thing that can be pressed is "copy": no order button, no ticket, no link', (await pg.locator('[data-testid=evidence-report] button').count()) === 1 && (await pg.locator('[data-testid=evidence-report] input, [data-testid=evidence-report] a').count()) === 0);
const erText = (await pg.getByTestId('er-text').textContent()).split('\n');
check('the plain text for pasting is the adapter\'s own (its first line carries the time of the read, its spread line the quote of that moment)', erText[0].startsWith(`EVIDENCE REPORT — ${lcs} — read `) && erText.length === erd.text.split('\n').length
  && erText.slice(1).filter((l) => !l.includes('current spread')).join('\n') === erd.text.split('\n').slice(1).filter((l) => !l.includes('current spread')).join('\n'), `${erText.length} lines`);
await shot(pg, '06l-evidence-report');

console.log('== forecasting studies in the indicators menu (terminal studies, display only) ==');
await pg.evaluate(() => { const w = JSON.parse(localStorage.getItem('smt_workspace_v2') || '{}'); w.full = false; if (w.bottom) w.bottom.open = false; w.indicators = []; localStorage.setItem('smt_workspace_v2', JSON.stringify(w)); });
await pg.reload({ waitUntil: 'networkidle' }); await ready(pg);
check('"fit lines" is off by default: the price scale fits the candles', (await pg.getByTestId('fit-lines').isChecked()) === false);
check('forecasting studies are off by default: no line, no report', (await pg.evaluate(() => window.__smtChart.forecast().lines)) === 0 && (await pg.getByTestId('study-report').count()) === 0);
const indBtn = () => pg.getByTestId('chart-indicators').click();
const menuOpen = async () => { if (!(await pg.getByTestId('indicator-menu').count())) await indBtn(); await pg.getByTestId('indicator-menu').waitFor(); };
const menuShut = async () => { if (await pg.getByTestId('indicator-menu').count()) await pg.keyboard.press('Escape'); await pg.getByTestId('indicator-menu').waitFor({ state: 'detached' }); await pg.waitForTimeout(200); };
await menuOpen();
const menuText = await pg.getByTestId('indicator-menu').innerText();
check('the indicators menu lists the forecasting studies', menuText.includes('Daily forecast') && menuText.includes('Asset ranking table') && menuText.includes('HYPOTHETICAL'));
await pg.getByTestId('ind-fc-daily').check(); await pg.getByTestId('ind-fc-ranking').check();
await menuShut(); await pg.getByTestId('fc-ranking').waitFor(); await pg.waitForTimeout(600);
const fcd = await api('/api/terminal/forecast/daily?symbol=' + (await pg.evaluate(() => window.__smtChart.symbol())));
const rk = await api('/api/terminal/forecast/ranking');
const repText = await pg.getByTestId('study-report').innerText();
check('the report is labelled a terminal study, not SignalMesh', repText.includes('TERMINAL STUDY · NOT SIGNALMESH'));
if (fcd.state === 'OK') {
  check('two forecast lines are drawn on the chart (top and bottom)', (await pg.evaluate(() => window.__smtChart.forecast().lines)) >= 2);
  check('the report shows the adapter\'s top and bottom', (await pg.getByTestId('fc-top').innerText()) === fcd.top.toFixed(fcd.decimals) && (await pg.getByTestId('fc-bottom').innerText()) === fcd.bottom.toFixed(fcd.decimals));
  check('confidence reads UNKNOWN until the journal has evidence', /CONFIDENCE\s+UNKNOWN/.test(repText) || fcd.journal.some((g) => g.finished >= 20));
  check('a scenario is shown only when the range is full, with hypothetical levels', fcd.scenarios.length ? (await pg.getByTestId('fc-scenario').first().innerText()).includes('HYPOTHETICAL ANALYSIS LEVEL') : (await pg.getByTestId('fc-no-scenario').innerText()).includes('NOT AVAILABLE'));
  check('longer outlooks without enough history read UNKNOWN', Object.values(fcd.outlooks).filter((o) => o.state !== 'OK').length === (await pg.locator('[data-testid=fc-outlooks] b', { hasText: 'UNKNOWN' }).count()));
  await menuOpen(); await pg.getByTestId('fc-side').selectOption('top'); await menuShut(); await pg.waitForTimeout(300);
  check('"top only" draws one forecast line', (await pg.evaluate(() => window.__smtChart.forecast().lines)) === 1 + 4 * fcd.scenarios.length);
  await menuOpen(); await pg.getByTestId('fc-side').selectOption('both'); await pg.getByTestId('fc-history').check(); await menuShut(); await pg.waitForTimeout(300);
  check('"history" adds the finished days\' lines', (await pg.evaluate(() => window.__smtChart.forecast().history)) >= 1);
} else {
  check('a daily forecast that cannot be calculated says NOT AVAILABLE and draws nothing', (await pg.getByTestId('fc-daily-state').innerText()).includes('NOT AVAILABLE') && (await pg.evaluate(() => window.__smtChart.forecast().lines)) === 0);
}
check('the ranking table lists every instrument once, with a GO TRADE line', (await pg.locator('[data-testid=fc-ranking] tbody tr').count()) === rk.rows.length && (await pg.getByTestId('fc-go').innerText()).startsWith('GO TRADE:'));
await pg.getByTestId('fc-method').click(); await pg.getByTestId('fc-method-panel').waitFor();
check('the method panel says how, from which closed bars, and when', (await pg.getByTestId('fc-method-panel').innerText()).includes('CLOSED candles') && (await pg.locator('[data-testid=fc-method-panel] .kv .k').count()) >= 10);
await shot(pg, '06c-forecasting-studies-method');
await pg.locator('[data-testid=fc-method-panel] button').first().click();
await shot(pg, '06d-forecasting-studies');
await pg.reload({ waitUntil: 'networkidle' }); await ready(pg); await pg.getByTestId('fc-ranking').waitFor();
check('the studies are remembered in the workspace after a reload', (await pg.getByTestId('study-report').count()) === 1);
await pg.getByTestId('fc-report-toggle').click();
check('the report folds away and the lines stay', (await pg.getByTestId('fc-ranking').count()) === 0 && (fcd.state !== 'OK' || (await pg.evaluate(() => window.__smtChart.forecast().lines)) >= 2));
await pg.getByTestId('fc-report-toggle').click();
await menuOpen(); await pg.getByTestId('ind-fc-daily').uncheck(); await pg.getByTestId('ind-fc-ranking').uncheck(); await menuShut(); await pg.waitForTimeout(300);
check('switched off again: nothing is left on the chart', (await pg.evaluate(() => window.__smtChart.forecast().lines)) === 0 && (await pg.getByTestId('study-report').count()) === 0);

console.log('== pattern studies in the indicators menu (Fibonacci, anchored VWAP, Wolfe, Elliott, volume profile) ==');
const stIds = ['st-fib', 'st-avwap', 'st-wolfe', 'st-elliott', 'st-vp', 'st-swing', 'st-zigzag', 'st-s-trend', 'st-s-asia', 'st-s-break', 'st-s-range', 'st-s-smc', 'st-s-smc2', 'st-onh'];
const drawn = () => pg.evaluate(() => window.__smtChart.patterns());
check('pattern studies are off by default: nothing drawn, no report', Object.values(await drawn()).every((n) => n === 0) && (await pg.getByTestId('st-report').count()) === 0);
await menuOpen();
const stMenu = await pg.getByTestId('indicator-menu').innerText();
check('the indicators menu lists the five pattern studies', ['Fibonacci extension', 'Anchored VWAP', 'Wolfe wave', 'Elliott wave', 'Volume profile', 'Swing setups', 'ZigZag', 'Trend pullback', 'Asian range sweep', 'Break and retest', 'Range mean reversion'].every((t) => stMenu.includes(t)) && stMenu.includes('Smart Money order block') && !stMenu.includes('study plans (hypothetical)') && !stMenu.includes('anchored VWAP, the volume profile and the Fibonacci levels themselves are context only'));
// valid only is the default: a finished plan is not drawn. The checks below count the FULL picture, so "finished plans too" is ticked
// first; the valid-only picture is checked right after them, from the same adapter answer.
check('valid only is the default: "finished plans too" is off, and its hover text says a finished plan stays in the table and the journal',
  !(await pg.getByTestId('st-finished').isChecked()) && /leaves the chart when it is over; it stays in the table and the journal/.test(await pg.getByTestId('st-finished').locator('xpath=..').getAttribute('title')));
await pg.getByTestId('st-finished').check();
for (const id of stIds) await pg.getByTestId('ind-' + id).check();
await menuShut(); await pg.getByTestId('st-report').waitFor(); await pg.getByTestId('st-vp-table').waitFor(); await pg.waitForTimeout(700);
const stSym = await pg.evaluate(() => window.__smtChart.symbol());
const stTf = ((await pg.getByTestId('st-report').innerText()).match(new RegExp(stSym + ' (\\w+) ·')) || [])[1];
const stApi = await api(`/api/terminal/studies?symbol=${stSym}&tf=${stTf}`);
const dn = await drawn();
check('the pattern report is labelled a terminal study and says what is recorded', (await pg.getByTestId('study-report').innerText()).includes('NOT SIGNALMESH') && (await pg.getByTestId('st-report').innerText()).includes('context only') && stApi.recorded.wolfe === true && stApi.recorded.fib === true && stApi.recorded.avwap === false);
check('Wolfe and Elliott show their journal record: UNKNOWN confidence until 20 are finished, never a typed number', (await pg.getByTestId('st-record-wolfe-wave').innerText()).includes('RECORD') && (await pg.getByTestId('st-record-elliott-wave').innerText()).includes('RECORD') && ((stApi.journal || []).some((g) => g.finished >= 20) || (await pg.getByTestId('st-record-wolfe-wave').innerText()).match(/CONFIDENCE UNKNOWN|not recorded on/) !== null));
check('the volume profile is drawn and labelled tick-volume activity', dn['st-vp'] > 3 && (await pg.getByTestId('st-vp-report').innerText()).includes('TICK-VOLUME ACTIVITY') && (await pg.getByTestId('st-vp-table').innerText()).includes(stApi.vp.poc.toFixed(stApi.decimals)));
check('anchored VWAP draws one line per anchor and the table shows the adapter\'s values', dn['st-avwap'] === stApi.avwap.anchors.length * 2 && stApi.avwap.anchors.every((a) => a.value != null) && (await pg.locator('[data-testid=st-avwap-table] tbody tr').count()) === stApi.avwap.anchors.length);
// fib-plan-v1: every plan is one mark, except the one that gets four lines (the newest not finished; else the newest of all when its entry had already passed)
const fbPlans = stApi.fib.plans || [];
const fbShown = [...fbPlans].reverse().find((x) => !x.done) || (fbPlans.length && fbPlans[fbPlans.length - 1].passed ? fbPlans[fbPlans.length - 1] : null);
const fbPlanShapes = fbPlans.length + (fbShown ? 3 : 0);
check('Fibonacci extension is drawn only when the adapter has a set, with its six levels in the table; beside it only the plan marks and lines', stApi.fib.state === 'OK' ? dn['st-fib'] === 11 + fbPlanShapes && (await pg.locator('[data-testid=st-fib-levels] tbody tr').count()) === 6 : dn['st-fib'] === fbPlanShapes && (await pg.getByTestId('st-fib-state').count()) === 1);
check('the Fibonacci plan (fib-plan-v1) table lists the adapter\'s plans with entry / SL / TP, or says NONE; it is labelled unproven and shows its journal record',
  stApi.fib.method_version === 'fib-plan-v1' && (fbPlans.length ? (await pg.locator('[data-testid=st-fib-plan-table] tbody tr').count()) === Math.min(8, fbPlans.length) && (await pg.getByTestId('st-fib-plan-table').innerText()).includes(fbPlans[fbPlans.length - 1].status) : (await pg.getByTestId('st-fib-plan-state').count()) === 1)
  && (await pg.getByTestId('st-fib-plan').innerText()).includes('unproven') && (await pg.getByTestId('st-record-fib-plan').innerText()).includes('RECORD'));
check('a Fibonacci plan whose entry had already passed is never recordable, and no plan is shown without its four levels', fbPlans.every((x) => !(x.passed && x.recordable) && [x.entry, x.sl, x.tp1, x.tp2].every((v) => Number.isFinite(v))));
check('a Wolfe wave is shown as confirmed only when the adapter has five confirmed points', stApi.wolfe.pattern ? (await pg.getByTestId('st-wolfe-pattern').innerText()).includes('CONFIRMED 5 points') : (await pg.getByTestId('st-wolfe-pattern').count()) === 0);
check('Elliott shows the adapter\'s count, or UNKNOWN — never a forced one', stApi.elliott.count ? (await pg.getByTestId('st-elliott-report').innerText()).includes(stApi.elliott.count.text) && dn['st-elliott'] > 0 : (await pg.getByTestId('st-elliott-state').innerText()).includes('UNKNOWN') && dn['st-elliott'] === 0);
check('Elliott shows pivots, count and trade setup as three separate lines; a partial count is never called confirmed', !stApi.elliott.count || ((await pg.getByTestId('st-elliott-status').first().innerText()).includes(stApi.elliott.count.wave === 6 ? 'COMPLETE IMPULSE' : 'PARTIAL COUNT') && !stApi.elliott.count.count_status.includes('CONFIRMED')));
check('swing setups: one mark per setup on its confirming bar, the table shows the adapter\'s levels, and its journal record reads UNKNOWN until 20 finish', stApi.swing && (stApi.swing.state === 'OK'
  ? dn['st-swing'] >= stApi.swing.setups.length && (await pg.locator('[data-testid=st-swing-table] tbody tr').count()) === Math.min(8, stApi.swing.setups.length)
    && stApi.swing.setups.every((x) => x.made_bar > x.swing_time) && (await pg.getByTestId('st-swing-report').innerText()).includes('HYPOTHETICAL ANALYSIS LEVEL')
  : dn['st-swing'] === 0) && (await pg.getByTestId('st-record-swing-setup').innerText()).includes('RECORD'));
check('zigzag: labelled pivots drawn from the adapter, the live leg named unconfirmed, plans in the table, journal record shown', stApi.zigzag && (stApi.zigzag.state === 'OK'
  ? dn['st-zigzag'] >= stApi.zigzag.pivots.length && stApi.zigzag.pivots.every((p) => p.confirmed_bar > p.time) && (await pg.locator('[data-testid=st-zigzag-table] tbody tr').count()) === Math.min(8, stApi.zigzag.plans.length)
    && (await pg.getByTestId('st-zigzag-report').innerText()).includes('unconfirmed')
  : dn['st-zigzag'] === 0) && (await pg.getByTestId('st-record-zigzag-pullback').innerText()).includes('RECORD'));
{
  const map = { 'st-s-trend': 'trend-pullback', 'st-s-asia': 'asia-sweep', 'st-s-break': 'break-retest', 'st-s-range': 'range-revert', 'st-s-smc': 'smc-ob', 'st-s-smc2': 'smc-ob-confirm' };
  let ok = true; const seen = [];
  for (const [pid, sid] of Object.entries(map)) {
    const sd = (stApi.strategies || {})[sid];
    if (!sd) { ok = false; continue; }
    seen.push(`${sid} ${sd.state} ${sd.plans.length}`);
    ok = ok && (await pg.getByTestId(`${pid}-report`).count()) === 1 && (await pg.getByTestId(`${pid}-report`).innerText()).includes(sd.method_version)
      && (sd.state === 'OK' ? dn[pid] >= 1 && (await pg.locator(`[data-testid=${pid}-table] tbody tr`).count()) === Math.min(8, sd.plans.length) : dn[pid] === 0)
      && (await pg.getByTestId(`st-record-${sd.module}`).innerText()).includes('RECORD');
  }
  check('the strategies: each has its own report with its method version and journal record, drawn only when the adapter has setups', ok, seen.join(' · '));
}
{
  // ONH / ONL (overnight-v1): two lines when the adapter has the session's 15m bars, none and NOT AVAILABLE when it does not; a level, never a journal row
  const ov = stApi.overnight || {}; const rep = await pg.getByTestId('st-onh-report').innerText();
  check('ONH / ONL: drawn exactly when the adapter has the overnight session, its times said in UTC, and it records nothing',
    ov.version === 'overnight-v1' && ov.times_are === 'UTC' && (ov.state === 'OK'
      ? dn['st-onh'] === 2 && ov.levels.map((l) => l.name).join() === 'ONH,ONL' && ov.levels[0].level >= ov.levels[1].level && (await pg.locator('[data-testid=st-onh-table] tbody tr').count()) === 2 && /RANGE (NOT )?COMPLETE/.test(rep) && rep.includes('UTC')
      : dn['st-onh'] === 0 && rep.includes('NOT AVAILABLE')) && (await pg.getByTestId('st-record-overnight').count()) === 0 && !/undefined|NaN/.test(rep),
    `${ov.state} · complete ${ov.complete} · ${(ov.levels || []).map((l) => `${l.name} ${l.level} ${l.status}`).join(' · ') || ov.note}`);
}
{
  // VALID ONLY: untick "finished plans too" — every finished plan's mark leaves the chart, an open plan keeps everything, the tables keep every row
  await menuOpen(); await pg.getByTestId('st-finished').uncheck(); await menuShut(); await pg.waitForTimeout(400);
  const vo = await drawn();
  const openOf = (xs) => [...xs].reverse().find((x) => !x.done) || null;
  const gone = (plans) => plans.length - (openOf(plans) ? 1 : 0);          // finished-plan marks the full picture drew
  let ok = stIds.every((id) => vo[id] <= dn[id]) && ['st-avwap', 'st-vp', 'st-elliott'].every((id) => vo[id] === dn[id]);
  const why = [];
  if (stApi.swing && stApi.swing.state === 'OK') { const S = stApi.swing.setups; const want = S.filter((x) => !x.done).length + (openOf(S) ? 4 : 0); ok = ok && vo['st-swing'] === want; why.push(`swing ${dn['st-swing']}→${vo['st-swing']} (want ${want})`); }
  if (stApi.zigzag && stApi.zigzag.state === 'OK') { const want = dn['st-zigzag'] - gone(stApi.zigzag.plans); ok = ok && vo['st-zigzag'] === want; why.push(`zigzag ${dn['st-zigzag']}→${vo['st-zigzag']} (want ${want})`); }
  for (const [pid, sid] of Object.entries({ 'st-s-trend': 'trend-pullback', 'st-s-asia': 'asia-sweep', 'st-s-break': 'break-retest', 'st-s-range': 'range-revert', 'st-s-smc': 'smc-ob', 'st-s-smc2': 'smc-ob-confirm' })) {
    const sd = (stApi.strategies || {})[sid]; if (!sd || sd.state !== 'OK') continue;
    const want = dn[pid] - gone(sd.plans); ok = ok && vo[pid] === want; why.push(`${sid} ${dn[pid]}→${vo[pid]} (want ${want})`);
  }
  const rowsKept = (!stApi.swing || stApi.swing.state !== 'OK' || (await pg.locator('[data-testid=st-swing-table] tbody tr').count()) === Math.min(8, stApi.swing.setups.length))
    && (!stApi.zigzag || stApi.zigzag.state !== 'OK' || (await pg.locator('[data-testid=st-zigzag-table] tbody tr').count()) === Math.min(8, stApi.zigzag.plans.length));
  check('valid only: a finished plan draws nothing on the chart, an open plan keeps its lines, and every finished plan is still in its table', ok && rowsKept, why.join(' · '));
  await shot(pg, '06f-valid-only');
  await menuOpen(); await pg.getByTestId('st-finished').check(); await menuShut(); await pg.waitForTimeout(300);     // the rest of this run counts the full picture
}
check('every level in the pattern report is labelled hypothetical', !(stApi.wolfe.pattern || stApi.elliott.count || stApi.fib.state === 'OK') || (await pg.getByTestId('st-report').innerText()).includes('HYPOTHETICAL ANALYSIS LEVEL'));
await pg.getByTestId('st-method').click(); await pg.getByTestId('st-method-panel').waitFor();
const stPanel = (await pg.getByTestId('st-method-panel').innerText()).toLowerCase();
check('the pattern method panel says how, from which closed bars, and what is recorded', ['pattern-studies-v1', 'closed bars used', 'forecast journal', 'context only'].every((t) => stPanel.includes(t)));
check('the method window holds what the indicators list used to: the plan colours, valid only, and what is recorded', ['entry', 'stop loss', 'take profit'].every((t) => stPanel.includes(t))
  && /finished plans/.test(stPanel) && stPanel.includes('recorded in the forecast journal') && stPanel.includes('hypothetical analysis levels'));
await shot(pg, '06e-pattern-studies-method');
await pg.locator('[data-testid=st-method-panel] button').first().click();
await shot(pg, '06f-pattern-studies');
await pg.reload({ waitUntil: 'networkidle' }); await ready(pg); await pg.getByTestId('st-vp-table').waitFor(); await pg.waitForTimeout(600);
check('the pattern studies are remembered in the workspace after a reload', (await drawn())['st-vp'] > 3);
const jr = await api('/api/terminal/journal?limit=300');
check('the journal holds only the daily forecast, Wolfe, Elliott, swing setups, zigzag plans, Fibonacci plans and the strategies (and the test module): no VWAP or profile row, and a Fibonacci row is a fib-plan-v1 plan', (jr.rows || []).every((r) => ['daily-forecast', 'wolfe-wave', 'elliott-wave', 'swing-setup', 'zigzag-pullback', 'fib-plan', 'trend-pullback', 'asia-sweep', 'break-retest', 'range-revert', 'smc-ob', 'smc-ob-confirm', 'us-index-open', 'sweep-ifvg', 'v18-pullback', 'v18-smart-scalp', 'v1813-pullback', 'v1813-smart-scalp', 'fixture-demo'].includes(r.module)) && ['wolfe-wave', 'elliott-wave', 'swing-setup', 'zigzag-pullback', 'fib-plan'].every((m) => ((jr.recorder || {}).modules || []).includes(m)) && (jr.rows || []).filter((r) => r.module === 'fib-plan').every((r) => r.method_version === 'fib-plan-v1'));
check('every journal row carries a result in R, or none when it is not measured', (jr.rows || []).every((r) => 'r_multiple' in r));
await menuOpen(); for (const id of stIds) await pg.getByTestId('ind-' + id).uncheck(); await menuShut(); await pg.waitForTimeout(300);
check('pattern studies switched off again: nothing is left on the chart', Object.values(await drawn()).every((n) => n === 0) && (await pg.getByTestId('study-report').count()) === 0);

console.log('== chart read (a read of closed bars: table and labels, not a signal) ==');
const crDrawn = () => pg.evaluate(() => window.__smtChart.chartRead());
check('chart read is off by default: no label, no table', (await crDrawn()).swings === 0 && (await pg.getByTestId('cr-report').count()) === 0);
await menuOpen();
check('the indicators menu has the Chart read switch and says it is not a signal', (await pg.getByTestId('indicator-menu').innerText()).includes('Chart read') && (await pg.getByTestId('indicator-menu').innerText()).includes('not a signal'));
await pg.getByTestId('ind-cr-read').check(); await menuShut(); await pg.getByTestId('cr-table').waitFor(); await pg.waitForTimeout(700);
const crSym = await pg.evaluate(() => window.__smtChart.symbol());
const crTf = ((await pg.getByTestId('cr-report').innerText()).match(new RegExp(crSym + ' (\\w+) ·', 'i')) || [])[1];
const crApi = await api(`/api/terminal/chart-read?symbol=${crSym}&tf=${crTf}`);
const crText = await pg.getByTestId('cr-table').innerText();
check('the table has one row per adapter row, each value as the adapter sent it', (await pg.locator('[data-testid=cr-table] tbody tr').count()) === crApi.rows.length && crApi.rows.every((r) => crText.toUpperCase().includes(r.value.toUpperCase().slice(0, 24))));
check('swing labels and candle patterns are drawn from the adapter\'s labels (the newest only)', (await crDrawn()).swings === Math.min(28, crApi.labels.filter((x) => x.kind === 'swing').length) && (await crDrawn()).patterns === Math.min(14, crApi.labels.filter((x) => x.kind === 'pattern').length));
check('rows the data cannot support read NOT AVAILABLE, including TradingView\'s tester statistics', crApi.rows.find((r) => r.key === 'tester').value === 'NOT AVAILABLE' && crText.includes('NOT AVAILABLE'));
await pg.getByTestId('cr-detail-toggle').click(); await pg.getByTestId('cr-cond-sell').waitFor();
const condText = (await pg.getByTestId('cr-cond-sell').innerText()) + (await pg.getByTestId('cr-cond-buy').innerText());
check('every condition shows its status and its reason, six per side', crApi.conditions.SELL.conditions.length === 6 && ['SELL', 'BUY'].every((k) => crApi.conditions[k].conditions.every((c) => condText.includes(c.status) && condText.includes(c.reason.slice(0, 30)))));
check('the chart read never tells the operator to trade', !/sell now|buy now|enter now|place (an |the )?order/i.test((await pg.getByTestId('cr-report').innerText())));
await pg.getByTestId('cr-method').click(); await pg.getByTestId('cr-method-panel').waitFor();
check('the method panel says it is not a signal, not recorded, and how it differs from TradingView', /not a signal/i.test(await pg.getByTestId('cr-method-panel').innerText()) && /is not recorded/i.test(await pg.getByTestId('cr-method-panel').innerText()) && /TradingView/.test(await pg.getByTestId('cr-method-panel').innerText()));
await shot(pg, '06h-chart-read');
await pg.locator('[data-testid=cr-method-panel] button').first().click();
await pg.reload({ waitUntil: 'networkidle' }); await ready(pg); await pg.getByTestId('cr-table').waitFor(); await pg.waitForTimeout(500);
check('chart read is remembered in the workspace after a reload', (await crDrawn()).swings > 0);
await menuOpen(); await pg.getByTestId('ind-cr-read').uncheck(); await menuShut(); await pg.waitForTimeout(300);
check('switched off again: no label and no table are left', (await crDrawn()).swings === 0 && (await crDrawn()).patterns === 0 && (await pg.getByTestId('study-report').count()) === 0);

console.log('== phone layout ==');
const phone = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: SHOTS ? 2 : 1, isMobile: true, hasTouch: true });
const mp = await phone.newPage();
if (process.env.TERM_KEY) await mp.setExtraHTTPHeaders(headers);
await mp.goto(BASE + '/', { waitUntil: 'networkidle' }); await ready(mp);
const m = await mp.evaluate(() => ({ chart: window.__smtChart.paneWidth(), h: window.__smtChart.paneHeight(), win: window.innerWidth, winH: window.innerHeight, scroll: document.documentElement.scrollWidth }));
check('phone: chart spans the screen width', m.chart >= m.win - 2, `${m.chart}px of ${m.win}px`);
check('phone: chart is the main area', m.h >= m.winH * 0.5, `${m.h}px of ${m.winH}px`);
check('phone: no sideways page scroll', m.scroll <= m.win);
await shot(mp, '07-phone-chart');
for (const v of ['quotes', 'signal', 'trade', 'account']) { await mp.getByTestId(`nav-${v}`).tap(); await mp.waitForTimeout(400); await shot(mp, `08-phone-${v}`); }
check('phone: Account view shows the broker account panel', (await mp.getByTestId('account-info').count()) === 1 || (await mp.locator('.wall.broker').count()) === 1);
await mp.getByTestId('nav-quotes').tap(); await mp.locator('.watch tbody tr.row').first().tap(); await ready(mp);
check('phone: tapping a quote opens its chart', (await mp.getByTestId('chart').count()) === 1);

console.log(fails ? `${fails} FAIL` : 'workspace acceptance: all checks passed');
await b.close();
process.exit(fails ? 1 : 0);
