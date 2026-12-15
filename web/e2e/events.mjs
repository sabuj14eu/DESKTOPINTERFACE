// ECONOMIC EVENTS ON THE CHART — a render check in a real browser (fixture adapter):
// marks are drawn on the time axis for PAST and FUTURE events (a future mark sits to the right of the last candle), a
// shared time is one mark with the count, the card opens on hover and on tap with the feed's own strings, "See all
// economic events" lands on the News & Events table, the switch and the filters work and are remembered, and a phone
// has marks, a tap card and no sideways scroll.
//   TERM_URL=http://127.0.0.1:8097 node e2e/events.mjs [screenshot.png]
// If the pinned Playwright's own browser is not installed: PLAYWRIGHT_CHROMIUM=/path/to/chromium (tried after the default launch fails).
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const BASE = (process.env.TERM_URL || 'http://127.0.0.1:8090').replace(/\/$/, '');
let fails = 0;
const ok = (c, m) => { console.log(`${c ? 'PASS' : 'FAIL'}  ${m}`); if (!c) fails++; };
let b;
try { b = await chromium.launch(); } catch (e) {
  const path = process.env.PLAYWRIGHT_CHROMIUM || '/opt/pw-browsers/chromium';
  console.log(`default browser launch failed (${String(e).split('\n')[0].slice(0, 90)}) — launching ${path}`);
  b = await chromium.launch({ executablePath: path });
}
const errs = [];
const marksOf = (p) => p.$$eval('[data-testid=event-mark]', (els) => els.map((e) => { const r = e.getBoundingClientRect(); return { future: e.dataset.future === '1', n: Number(e.dataset.n), impact: e.dataset.impact, text: e.textContent, x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, bottom: r.bottom }; }));
const geom = (p) => p.evaluate(() => {
  const c = window.__smtChart; const body = document.querySelector('.chart-body').getBoundingClientRect(); const host = document.querySelector('.chart-body > div').getBoundingClientRect();
  return { paneW: c.paneWidth(), paneH: c.paneHeight(), bars: c.bars(), range: c.range(), bodyLeft: body.left, bodyBottom: body.bottom, hostW: host.width, hostH: host.height, scroll: document.documentElement.scrollWidth, win: window.innerWidth };
});

// ---------- desktop
const p = await b.newPage({ viewport: { width: 1600, height: 950 } });
p.on('pageerror', (e) => errs.push(String(e)));
await p.goto(BASE + '/'); await p.waitForSelector('[data-testid=chart-indicators]');
const api = await p.evaluate(async () => (await fetch('api/terminal/calendar?symbol=GOLD')).json());
ok(api.state === 'OK' && api.events.some((e) => e.released) && api.events.some((e) => !e.released), `the adapter serves the calendar: ${api.count} events, ${api.calendar.state}`);
ok(await p.isChecked('[data-testid=events-toggle]'), 'the "events" switch is ON by default');
await p.waitForSelector('[data-testid=event-mark]'); await p.waitForTimeout(600);
const before = await geom(p);
let marks = await marksOf(p);
const past = marks.filter((m) => !m.future), future = marks.filter((m) => m.future);
ok(past.length >= 1, `marks are drawn for past events (${past.length})`);
ok(future.length >= 1, `marks are drawn for FUTURE events (${future.length})`);
// a future mark is to the right of the last candle; a past one is not
const lastX = await p.evaluate(() => { const c = window.__smtChart; const r = c.range(); const w = c.paneWidth(); return { r, w, n: c.bars() }; });
const pxPerBar = (lastX.w - 60) / (lastX.r.to - lastX.r.from);          // the price axis is ~60 px of the pane width; a rough scale is enough for an ordering check
const lastBarX = before.bodyLeft + (lastX.n - 1 - lastX.r.from) * pxPerBar;
ok(future.every((m) => m.x > lastBarX - 2 * pxPerBar) && past.every((m) => m.x < lastBarX + 2 * pxPerBar) && Math.min(...future.map((m) => m.x)) > Math.max(...past.map((m) => m.x)),
  `future marks sit to the right of the last candle, past marks on the candles (last bar ≈ ${Math.round(lastBarX)} px, past ≤ ${Math.round(Math.max(...past.map((m) => m.x)))}, future ≥ ${Math.round(Math.min(...future.map((m) => m.x)))})`);
const two = marks.find((m) => m.n === 2);
ok(!!two && two.text === '2' && two.impact === 'high', `two events at one time are ONE mark with the count, weighted by the stronger impact ${JSON.stringify(two && { text: two.text, impact: two.impact })}`);
ok(marks.filter((m) => m.n === 1).every((m) => m.text.length >= 2), 'a single event shows its flag (or its currency code)');
ok(marks.every((m) => Math.abs(m.w - 18) < 1.5), 'a mark is an 18 px round mark');
// on the time-axis edge of the pane, never on the price axis, and the pane is not resized
ok(marks.every((m) => m.bottom <= before.bodyBottom - 20 && m.bottom >= before.bodyBottom - 60), `marks sit just above the time axis (${Math.round(before.bodyBottom - marks[0].bottom)} px from the pane's bottom edge)`);
const priceAxisLeft = await p.evaluate(() => { const l = document.querySelector('[data-testid=event-marks]').getBoundingClientRect(); return l.right; });
ok(marks.every((m) => m.x + 9 <= priceAxisLeft + 0.5) && priceAxisLeft < before.bodyLeft + before.hostW - 30, `no mark reaches the price axis and its last-price label (marks end at ${Math.round(priceAxisLeft)}, pane ends at ${Math.round(before.bodyLeft + before.hostW)})`);

// the card: hover
await p.mouse.move(two.x, two.y); await p.waitForSelector('[data-testid=event-card]');
let card = await p.innerText('[data-testid=event-card]');
ok(card.includes('Economic events') && / UTC/.test(card) && /\d\d [A-Z][a-z]{2} '\d\d · \d\d:\d\d UTC/.test(card), 'the card opens on hover with the date and time in UTC, labelled');
ok(card.includes('Michigan Consumer Sentiment Prel') && card.includes('Michigan Inflation Expectations Prel'), 'every event at the mark is listed');
ok(/Actual\s*—/.test(card) && /Forecast\s*53/.test(card) && /Prior\s*51/.test(card) && /Prior\s*4\.5%/.test(card), 'Actual / Forecast / Prior are the feed\'s own strings; a null is a dash');
const titles = await p.$$eval('[data-testid=event-card] [data-testid=event-actual], [data-testid=event-card] [data-testid=event-forecast]', (els) => els.map((e) => `${e.textContent}|${e.title}`));
ok(titles.includes('—|not yet released') && titles.some((t) => t.startsWith('—|UNKNOWN')), `the dash says what it means: not yet released / UNKNOWN ${JSON.stringify(titles)}`);
ok(/in \d+ (min|h)/.test(card) && card.includes('high impact') && card.includes('medium impact'), 'each event says when it is and its impact');
ok((await p.$$eval('[data-testid=event-card] [data-testid=event-impact]', (els) => els.map((e) => e.dataset.rank).join(','))) === '3,2', 'the impact bars: 3 filled for high, 2 for medium');
ok(!card.includes('STALE') && !/no events/i.test(card), 'a FRESH calendar prints no staleness line');
// hover on a released event
const rel = past[past.length - 1]; await p.mouse.move(rel.x, rel.y); await p.waitForFunction(() => /released/.test(document.querySelector('[data-testid=event-card]')?.textContent || ''));
card = await p.innerText('[data-testid=event-card]');
ok(/released \d+ (min|h) ago/.test(card), `a past event reads "released … ago" (${(card.match(/released[^\n·]*/) || [''])[0]})`);
await p.mouse.move(400, 300); await p.waitForTimeout(500);
ok((await p.$$('[data-testid=event-card]')).length === 0, 'the hover card closes when the pointer leaves');
const after = await geom(p);
ok(after.hostW === before.hostW && after.hostH === before.hostH && after.paneW === before.paneW && after.paneH === before.paneH, 'the price pane was neither moved nor resized');

// click pins it; the footer opens the News & Events tab with the table
await p.mouse.click(two.x, two.y); await p.waitForSelector('[data-testid=events-see-all]');
await p.mouse.move(400, 300); await p.waitForTimeout(400);
ok((await p.$$('[data-testid=event-card]')).length === 1 && await p.isVisible('[data-testid=events-see-all]'), 'a clicked card stays open, its footer in view');
await p.click('[data-testid=events-see-all]'); await p.waitForSelector('[data-testid=events-table-row]');
const tab = await p.$eval('.tabs button.on', (e) => e.textContent);
const table = await p.innerText('[data-testid=events-table]');
ok(tab.startsWith('News & Events'), `"See all economic events" opens the News & Events tab (${tab})`);
// the macro scorecard's USD row count is a NUMBER on the platform; the line printed nothing before "USD rows" (read by the platform window, 10 Dec 2026)
await p.waitForSelector('[data-testid=scorecard-usd-rows]', { timeout: 15000 }).catch(() => {});
const usdRows = await p.$eval('[data-testid=scorecard-usd-rows]', (e) => e.textContent).catch(() => null);
const sentRows = (await (await fetch(`${BASE}/api/terminal/news?symbol=GOLD`)).json()).macro?.usd_rows;
ok(typeof sentRows === 'number' && usdRows === String(sentRows), `the macro scorecard line prints the platform's own count of USD rows (${usdRows} on screen, ${sentRows} sent)`);
ok(table.includes('FRESH') && table.includes('FIXTURE') && /time \(utc\)/i.test(table) && /for gold\?/i.test(table), 'the table sits under the calendar\'s freshness line, times in UTC');
const rows = await p.$$eval('[data-testid=events-table-row]', (els) => els.map((e) => e.innerText.replace(/\s+/g, ' ')));
const want = api.events.filter((e) => e.minutes_to >= -24 * 60 && e.minutes_to <= 7 * 24 * 60).length;
ok(rows.length === want && rows.some((r) => r.includes('MXN')) && rows.some((r) => /yes$/.test(r)) && rows.some((r) => /no$/.test(r)), `the table lists the last 24 h and next 7 days (${rows.length} of ${api.count} rows), an unknown currency as its code, and "for this symbol"`);
ok((await p.innerText('[data-testid=panel-bottom]')).includes('Calendar (news-state-v1)'), 'the tab still shows what it showed before');

// filters and the switch; remembered in the workspace
const all = (await marksOf(p)).reduce((n, m) => n + m.n, 0);
await p.selectOption('[data-testid=events-impact]', 'high'); await p.waitForTimeout(300);
marks = await marksOf(p);
ok(marks.length > 0 && marks.every((m) => m.impact === 'high') && marks.reduce((n, m) => n + m.n, 0) < all, `"high only" leaves only high-impact marks (${marks.length})`);
await p.selectOption('[data-testid=events-impact]', 'all'); await p.selectOption('[data-testid=events-scope]', 'symbol'); await p.waitForTimeout(300);
const mine = (await marksOf(p)).reduce((n, m) => n + m.n, 0);
ok(mine > 0 && mine < all, `"this symbol only" leaves the events SignalMesh maps to the symbol (${mine} of ${all} in view)`);
await p.reload(); await p.waitForSelector('[data-testid=event-mark]');
ok((await p.inputValue('[data-testid=events-scope]')) === 'symbol', 'the filter is remembered in the workspace');
await p.selectOption('[data-testid=events-scope]', 'all');
await p.uncheck('[data-testid=events-toggle]'); await p.waitForTimeout(300);
ok((await p.$$('[data-testid=event-mark]')).length === 0 && (await p.$$('[data-testid=events-impact]')).length === 0, 'switched off: no mark, no filter');
await p.reload(); await p.waitForSelector('[data-testid=events-toggle]'); await p.waitForTimeout(800);
ok(!(await p.isChecked('[data-testid=events-toggle]')) && (await p.$$('[data-testid=event-mark]')).length === 0, 'the switch is remembered in the workspace');
await p.check('[data-testid=events-toggle]'); await p.waitForSelector('[data-testid=event-mark]');
// scrolling the chart moves the marks with the bars
const x0 = (await marksOf(p)).find((m) => m.n === 2)?.x;
await p.click('.chart-tools button[title="scroll back in time"]'); await p.waitForTimeout(400);
const x1 = (await marksOf(p)).find((m) => m.n === 2)?.x;
ok(x0 !== undefined && (x1 === undefined || x1 > x0 + 50), `marks follow the time scale when the chart is scrolled (${Math.round(x0)} → ${x1 === undefined ? 'out of view' : Math.round(x1)})`);
if (process.argv[2]) { await p.click('.chart-tools button[title="jump to the newest bar"]'); await p.waitForTimeout(400); const m2 = (await marksOf(p)).find((m) => m.n === 2); await p.mouse.click(m2.x, m2.y); await p.waitForSelector('[data-testid=event-card]'); await p.screenshot({ path: process.argv[2] }); }
await p.close();

// ---------- phone: marks, a tap card, no sideways scroll
const ctx = await b.newContext({ viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true });
const m = await ctx.newPage(); m.on('pageerror', (e) => errs.push(String(e)));
await m.goto(BASE + '/'); await m.waitForSelector('[data-testid=event-mark]'); await m.waitForTimeout(600);
const pm = await marksOf(m);
ok(pm.some((k) => k.future) && pm.some((k) => !k.future), `phone: past and future marks are drawn (${pm.length})`);
const tapAt = pm.find((k) => k.future) ?? pm[0];
await m.touchscreen.tap(tapAt.x, tapAt.y); await m.waitForSelector('[data-testid=event-card]');
const box = await m.$eval('[data-testid=event-card]', (e) => { const r = e.getBoundingClientRect(); return { l: r.left, r: r.right, t: r.top }; });
const g = await geom(m);
ok(box.l >= 0 && box.r <= g.win && box.t >= 0, `phone: the tap card opens inside the screen (${Math.round(box.l)}–${Math.round(box.r)} of ${g.win})`);
ok(g.scroll <= g.win, `phone: no sideways scroll (${g.scroll} ≤ ${g.win})`);
if (process.argv[3]) await m.screenshot({ path: process.argv[3] });
await m.tap('[data-testid=events-see-all]'); await m.waitForSelector('[data-testid=events-table]');
// the table element is on screen before its rows have been read: wait for a row (the check raced it on a slow runner)
await m.waitForSelector('[data-testid=events-table-row]', { timeout: 15000 }).catch(() => {});
const seeRows = (await m.$$('[data-testid=events-table-row]')).length, seeW = await m.evaluate(() => document.documentElement.scrollWidth);
ok(seeRows > 0 && seeW <= 390, `phone: "See all economic events" opens the table, still no sideways scroll (rows ${seeRows}, width ${seeW} of 390)`);
await ctx.close();

ok(errs.length === 0, `no page errors ${JSON.stringify(errs)}`);
await b.close();
console.log(fails ? `${fails} FAIL` : 'events: all PASS');
process.exit(fails ? 1 : 0);
