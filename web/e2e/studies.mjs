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
await p.goto(BASE + '/'); await p.waitForSelector('[data-testid=chart-indicators]');
await p.click('[data-testid=chart-indicators]');
const ids = ['st-fib', 'st-avwap', 'st-wolfe', 'st-elliott', 'st-vp', 'st-swing', 'st-zigzag', 'st-s-trend', 'st-s-asia', 'st-s-break', 'st-s-range'];
const legend = await p.$$eval('[data-testid=plan-legend] b', (els) => els.map((e) => [e.textContent.replace('┅', '').trim(), getComputedStyle(e).color]));
ok(JSON.stringify(legend) === JSON.stringify([['entry', 'rgb(241, 245, 249)'], ['stop loss', 'rgb(248, 113, 113)'], ['take profit', 'rgb(74, 222, 128)']]), `the menu shows the three level colours ${JSON.stringify(legend)}`);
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
const short = { 'Fib ext': 'st-fib', Wolfe: 'st-wolfe', Elliott: 'st-elliott', 'Swing setups': 'st-swing', ZigZag: 'st-zigzag', 'S1 Trend pullback': 'st-s-trend', 'S2 Asia sweep': 'st-s-asia', 'S3 Break-retest': 'st-s-break', 'S4 Range revert': 'st-s-range' };
const menuColor = Object.fromEntries(menu.filter((m) => m[0]).map((m) => [m[0].replace('ind-', ''), rgb(m[1])]));
const tags = paint.map((x, i) => ({ ...x, i })).filter((x) => x.k === 'text' && short[x.text]);
const seen = [...new Set(tags.map((x) => x.text))];
// which studies have something to tag depends on the fixture's bars, and those move with the clock: at least one tag, never a fixed number
ok(seen.length >= 1, `study tags are painted before the labels (${seen.join(', ')})`);
ok(tags.every((t) => rgb(t.color) === '11,18,32' && rgb(paint[t.i - 1].color) === menuColor[short[t.text]]), 'each tag is the study\'s name on the study\'s own colour (the one in the menu)');
if (process.argv[2]) await p.screenshot({ path: process.argv[2] });
ok(errs.length === 0, `no page errors ${JSON.stringify(errs)}`);
await b.close();
console.log(fails ? `${fails} FAIL` : 'studies: all PASS');
process.exit(fails ? 1 : 0);
