// STUDY PLAN COLOURS — a render check in a real browser (fixture adapter):
// every pattern study switched on; what the canvas was ACTUALLY asked to paint is read back, so a colour the canvas
// does not accept (it then silently keeps the previous one) cannot pass: entry lines white, stop lines red, target
// lines green in every study, each plan label in its line's colour behind a tag in the study's own colour.
//   TERM_URL=http://127.0.0.1:8097 node e2e/studies.mjs [screenshot.png]
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const BASE = (process.env.TERM_URL || 'http://127.0.0.1:8090').replace(/\/$/, '');
let fails = 0;
const ok = (c, m) => { console.log(`${c ? 'PASS' : 'FAIL'}  ${m}`); if (!c) fails++; };
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1600, height: 950 } });
const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
await p.addInitScript(() => {
  // record every stroke, filled box and text with the colour the context really holds at that moment
  const P = CanvasRenderingContext2D.prototype; const log = (window.__paint = []);
  const wrap = (name, what) => { const f = P[name]; P[name] = function (...a) { if (log.length < 200000) log.push(what(this, a)); return f.apply(this, a); }; };
  wrap('stroke', (c) => ({ k: 'stroke', color: c.strokeStyle, dash: c.getLineDash().join(','), width: c.lineWidth }));
  wrap('fillRect', (c) => ({ k: 'rect', color: c.fillStyle }));
  wrap('fillText', (c, a) => ({ k: 'text', color: c.fillStyle, text: String(a[0]) }));
});
// the Market Watch's gap tag, on made-up rows (the fixture market has no gap): it must show, and must not MOVE the Plan column.
// Where the Plan pill ends depends on the machine's fonts, so the row is measured twice on this machine — without tags, then with.
const gapRow = (symbol, over) => ({ symbol, state: 'OK', word: 'GAP UP', note: '', current: true, rule: 'gap-v2', gap: 51.4, gap_pct: 11.21, gap_atr: 2.4, open: 4284.6, prior_close: 4233.2, bars_since_open: 9, confirm_bars: 4, confirmed: true, filled: false, filled_early: null, ...over });
let gapRows = [];
await p.route('**/api/terminal/gaps', (r) => r.fulfill({ json: { rule: 'gap-v2', rows: gapRows } }));
const pillEnds = async () => { const w = await p.locator('.watch').boundingBox(); return p.$$eval('.watch [data-testid^=plan-]', (els, right) => els.map((e) => Math.round(e.getBoundingClientRect().right - right)), w.x + w.width); };
await p.goto(BASE + '/'); await p.waitForSelector('[data-testid=plan-GOLD]'); await p.waitForTimeout(800);
const pillBefore = await pillEnds();
// GOLD: confirmed and open · SILVER: in its first hour, not confirmed (grey, a question) · BTC: confirmed, filled later
gapRows = [gapRow('GOLD'), gapRow('SILVER', { word: 'GAP DOWN', gap: -51.4, gap_pct: -11.18, confirmed: false, bars_since_open: 2 }), gapRow('BTC', { filled: true, filled_early: false })];
await p.goto(BASE + '/'); await p.waitForSelector('[data-testid=chart-indicators]');
await p.waitForSelector('[data-testid=gap-GOLD]'); await p.waitForSelector('[data-testid=plan-GOLD]'); await p.waitForTimeout(800);
const pillPast = await pillEnds();
const tagText = await p.$$eval('.watch .gaptag', (els) => els.map((e) => e.textContent));
ok(JSON.stringify(tagText) === JSON.stringify(['▲ gap 11.21%', '▼ gap? 11.18%', '▲ gap filled']), `the watch shows the gap tags ${JSON.stringify(tagText)}`);
const tagTone = await p.$$eval('.watch .gaptag', (els) => els.map((e) => e.className.replace('gaptag', '').trim()));
ok(JSON.stringify(tagTone) === JSON.stringify(['good', 'dim', 'dim']), `only a confirmed open gap is coloured ${JSON.stringify(tagTone)}`);
ok(pillPast.length >= 3 && JSON.stringify(pillPast) === JSON.stringify(pillBefore), `the gap tags do not move the Plan column (px from the panel edge, without ${JSON.stringify(pillBefore)} · with ${JSON.stringify(pillPast)})`);
await p.click('[data-testid=chart-indicators]');
const ids = ['st-fib', 'st-avwap', 'st-wolfe', 'st-elliott', 'st-vp', 'st-swing', 'st-zigzag', 'st-s-trend', 'st-s-asia', 'st-s-break', 'st-s-range', 'st-s-smc', 'st-s-smc2', 'st-onh'];
// the three level colours are explained in the method window, not in the list (the list stays short)
await p.click('[data-testid=st-method-menu]'); await p.waitForSelector('[data-testid=st-method-panel]');
const legend = await p.$$eval('[data-testid=plan-legend] b', (els) => els.map((e) => [e.textContent.replace('┅', '').trim(), getComputedStyle(e).color]));
ok(JSON.stringify(legend) === JSON.stringify([['entry', 'rgb(241, 245, 249)'], ['stop loss', 'rgb(248, 113, 113)'], ['take profit', 'rgb(74, 222, 128)']]), `the method window shows the three level colours ${JSON.stringify(legend)}`);
await p.click('[data-testid=st-method-panel] button'); await p.click('[data-testid=chart-indicators]');
const menuText = await p.locator('[data-testid=indicator-menu]').innerText();
ok(!/themselves are context only|study plans \(hypothetical\)|valid only:/.test(menuText), 'the indicators list carries no paragraph of the pattern studies: it is in the method window');
// 16 Dec 2026 — the list is longer than the window. Its box ran past the bottom edge, so its last entries (the US index study) could not be reached.
const fit = async () => p.$eval('[data-testid=indicator-menu]', (el) => { const r = el.getBoundingClientRect(); const us = el.querySelector('[data-testid=ind-st-s-index]'); const h = el.querySelector('[data-testid=menu-us-indices]'); const smc = [...el.querySelectorAll('.menu-title')].find((x) => x.textContent === 'Smart Money'); return { bottom: r.bottom, win: window.innerHeight, one: el.querySelectorAll('[data-testid=ind-st-s-index]').length, after: !!(h && smc && (smc.compareDocumentPosition(h) & 4)) && !!(us && h && (h.compareDocumentPosition(us) & 4)), head: h?.textContent || '' }; });
const fit1 = await fit();
ok(fit1.bottom <= fit1.win, `the whole indicators list is inside the window (its end ${Math.round(fit1.bottom)} of ${fit1.win}) and scrolls inside itself`);
ok(fit1.one === 1 && fit1.after && /US100 · US30 · US500/.test(fit1.head), `the US index study has its own heading right after Smart Money, once (${JSON.stringify(fit1)})`);
await p.keyboard.press('Escape'); await p.setViewportSize({ width: 1600, height: 700 }); await p.click('[data-testid=chart-indicators]'); await p.waitForSelector('[data-testid=indicator-menu]');
const fit2 = await fit();
ok(fit2.bottom <= fit2.win, `…and on a low window too (its end ${Math.round(fit2.bottom)} of ${fit2.win})`);
await p.$eval('[data-testid=ind-st-s-index]', (el) => el.scrollIntoView({ block: 'nearest' }));
ok(await p.$eval('[data-testid=ind-st-s-index]', (el) => { const r = el.getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight; }), 'on that low window the US index study can be scrolled to and is on screen');
await p.keyboard.press('Escape'); await p.setViewportSize({ width: 1600, height: 950 }); await p.click('[data-testid=chart-indicators]'); await p.waitForSelector('[data-testid=indicator-menu]');
const menu = await p.$$eval('[data-testid=indicator-menu] label', (els) => els.map((e) => [e.querySelector('input')?.getAttribute('data-testid'), e.querySelector('span') ? getComputedStyle(e.querySelector('span')).color : '', e.textContent]));
await p.check('[data-testid=st-finished]');     // this run checks the colours of the FULL picture; valid-only (the default) is checked in workspace.mjs
for (const id of ids) await p.check(`[data-testid=ind-${id}]`);
await p.keyboard.press('Escape');
await p.waitForSelector('[data-testid=st-report]'); await p.waitForSelector('[data-testid=st-vp-table]'); await p.waitForTimeout(1200);
const { paint, counts } = await p.evaluate(() => ({ paint: window.__paint.slice(), counts: window.__smtChart.patterns() }));
const rgb = (c) => { const h = /^#([0-9a-f]{6})$/i.exec(String(c)); if (h) { const n = parseInt(h[1], 16); return `${n >> 16},${(n >> 8) & 255},${n & 255}`; } return (String(c).match(/\d+(\.\d+)?/g) || []).slice(0, 3).join(','); };   // the canvas reports an opaque colour as #rrggbb
const strokes = paint.filter((x) => x.k === 'stroke');
const by = (dash) => [...new Set(strokes.filter((x) => x.dash === dash).map((x) => rgb(x.color)))];
ok(Object.values(counts).filter((n) => n > 0).length >= 6, `studies are drawn ${JSON.stringify(counts)}`);
ok(JSON.stringify(by('6,3')) === '["241,245,249"]', `every entry line is white, whichever study drew it ${JSON.stringify(by('6,3'))}`);
ok(JSON.stringify(by('10,4')) === '["74,222,128"]', `every take-profit line is green ${JSON.stringify(by('10,4'))}`);
ok(JSON.stringify(by('2,3').filter((c) => c !== '74,222,128')) === '["248,113,113"]', `every stop / invalidation line is red ${JSON.stringify(by('2,3'))}`);   // 2,3 in green is Wolfe's 1-4 target line
ok(strokes.filter((x) => ['6,3', '10,4', '2,3'].includes(x.dash)).every((x) => x.width < 2), 'study plan lines are thinner than SignalMesh\'s own (width 2)');
// labels: the text of a plan label is painted in its line's colour — never in the label's own background
const texts = paint.filter((x) => x.k === 'text');
const hyp = texts.filter((x) => x.text.includes('hypothetical'));
ok(hyp.length >= 3 && hyp.every((x) => ['241,245,249', '248,113,113', '74,222,128'].includes(rgb(x.color))), `plan labels are readable, in the level's colour (${hyp.length} labels: ${[...new Set(hyp.map((x) => rgb(x.color)))].join(' · ')})`);
ok(hyp.filter((x) => /\bSL\b|invalid/.test(x.text)).every((x) => rgb(x.color) === '248,113,113') && hyp.filter((x) => /\bTP[12]\b|target/.test(x.text)).every((x) => rgb(x.color) === '74,222,128'), 'SL labels are red and TP labels are green');
// tags: the study's short name in dark text, on a box in the colour shown beside the study's name in the menu
const short = { 'Fib ext': 'st-fib', Wolfe: 'st-wolfe', Elliott: 'st-elliott', 'Swing setups': 'st-swing', ZigZag: 'st-zigzag', 'S1 Trend pullback': 'st-s-trend', 'S2 Asia sweep': 'st-s-asia', 'S3 Break-retest': 'st-s-break', 'S4 Range revert': 'st-s-range', 'S5 Smart Money': 'st-s-smc', 'S5 v2 Smart Money': 'st-s-smc2' };
const menuColor = Object.fromEntries(menu.filter((m) => m[0]).map((m) => [m[0].replace('ind-', ''), rgb(m[1])]));
const tags = paint.map((x, i) => ({ ...x, i })).filter((x) => x.k === 'text' && short[x.text]);
const seen = [...new Set(tags.map((x) => x.text))];
// which studies have something to tag depends on the fixture's bars, and those move with the clock: at least one tag, never a fixed number
ok(seen.length >= 1, `study tags are painted before the labels (${seen.join(', ')})`);
ok(tags.every((t) => rgb(t.color) === '11,18,32' && rgb(paint[t.i - 1].color) === menuColor[short[t.text]]), 'each tag is the study\'s name on the study\'s own colour (the one in the menu)');
// ONH / ONL — the overnight high is a SOLID line and the low a DASHED one, both in the study's own colour, each with its name and price
{
  const sym = await p.evaluate(() => window.__smtChart.symbol());
  const tfNow = ((await p.getByTestId('st-report').innerText()).match(new RegExp(sym + ' (\\w+) ·')) || [])[1];
  const ov = (await p.evaluate(async ([s, t]) => (await fetch(`api/terminal/studies?symbol=${s}&tf=${t}`)).json(), [sym, tfNow])).overnight || {};
  const mine = strokes.filter((x) => rgb(x.color) === '167,139,250');
  const names = texts.filter((x) => /^ON[HL] · /.test(x.text)).map((x) => x.text.slice(0, 3));
  ok(ov.state === 'OK' ? counts['st-onh'] === 2 && mine.some((x) => x.dash === '6,4') && mine.some((x) => !x.dash) && names.includes('ONH') && names.includes('ONL') && menuColor['st-onh'] === '167,139,250'
    : counts['st-onh'] === 0 && names.length === 0 && (await p.getByTestId('st-onh-state').innerText()).includes('NOT AVAILABLE'),
  `ONH / ONL on ${sym} ${tfNow}: ${ov.state} — ${ov.state === 'OK' ? `solid high and dashed low drawn (${JSON.stringify(ov.levels.map((l) => [l.name, l.level, l.status]))})` : ov.note}`);
}
// GAP UP / GAP DOWN — its own switch in the same menu; what is drawn is exactly what the adapter's gap history holds ("finished plans too" is ticked in this run)
await p.click('[data-testid=chart-indicators]'); await p.check('[data-testid=ind-gap-day]'); await p.keyboard.press('Escape');
await p.waitForSelector('[data-testid=gap-report]'); await p.waitForFunction(() => !document.querySelector('[data-testid=gap-report]').textContent.includes('loading'), null, { timeout: 30000 });
const gapSym = (await p.locator('[data-testid=gap-report] h5').innerText()).split('·')[1].trim().split(' ')[0];
const gapApi = await p.evaluate(async (s) => (await fetch(`api/terminal/gaps/history?symbol=${s}`)).json(), gapSym);
await p.waitForTimeout(600);
const gapDrawn = await p.evaluate(() => window.__smtChart.gaps());
const gapText = await p.getByTestId('gap-report').innerText();
ok(gapApi.rule === 'gap-v2' && ['OK', 'NOT_AVAILABLE'].includes(gapApi.state) && !/undefined|NaN/.test(gapText), `the gap indicator answers for ${gapSym}: ${gapApi.state} · ${gapApi.note}`);
ok(gapApi.state !== 'OK' ? gapDrawn.open + gapDrawn.filled === 0 && gapText.includes('NOT AVAILABLE')
  : gapDrawn.open + gapDrawn.filled === gapApi.rows.length && (gapApi.rows.length ? (await p.locator('[data-testid=gap-table] tbody tr').count()) === gapApi.rows.length : /no gap (at the opens read|to read)/.test(gapText)),
  `the chart draws every gap the adapter lists, and the table says the rest (${JSON.stringify(gapDrawn)} of ${gapApi.rows?.length ?? 0} rows)`);
if (process.argv[2]) await p.screenshot({ path: process.argv[2] });
ok(errs.length === 0, `no page errors ${JSON.stringify(errs)}`);
await b.close();
console.log(fails ? `${fails} FAIL` : 'studies: all PASS');
process.exit(fails ? 1 : 0);
