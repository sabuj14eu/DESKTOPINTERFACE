# SignalMesh Terminal — release history

The newest release is first. Its number is the one in `VERSION`; a test fails if the two differ
(`adapter/tests/test_build_identity.py`). The terminal shows this number together with the build number,
git commit, environment and deployment time, all read from the build itself — see "Version identification"
in `README.md`. The same history is shown inside the terminal: click the version in the toolbar.

## 2.42.0 — 2026-12-22

Shyam, 22 Dec, with a picture of the chart with every indicator on: "entry should write waiting, tp1 write reach so i can understand it
is live", "check how to make this window make better view when i open all indicators togeter", "give agent check terminal all
Indicators is really working", "after done make guard so should not make any mistake", "please do not delete anything".

### Changes
- **A study plan's TP1 line says whether it was reached** (`plan-live-v1`): `· ✓ REACHED` when the plan's own status says TP1 was hit,
  `· not reached yet` when the plan is entered, nothing while it waits. The word is read from the plan's status (the adapter's score of
  closed bars — the same words the entry line and the journal print), never from the live price: a price above TP1 is not "reached"
  for a plan whose entry never filled. The entry line already said WAITING / ENTERED. A swing setup's bare status `OPEN` is spelled out
  on the chart as "ENTERED at its bar close · open" (it enters at the close of the bar that made it).
- **SignalMesh's own Entry line says WAITING or PRICE IS PAST IT** (`ladder-live-v1`). The platform's word is used when a desk lane
  carries the same entry (`entry_state`: AHEAD / PAST); otherwise, for the plan's own LIMIT entry, the last closed 1m price is compared
  with the entry, as the trade card beside the chart already does. It never says "filled": a price is not a broker fact.
- **"tidy labels" (on by default; a switch in the chart toolbar)** (`label-desk-v1`). Each drawing layer used to keep its own list of
  labels, so layers printed over each other and over SignalMesh's own line titles at the right edge. Now there is one list:
  SignalMesh's titles take their room first; a study label on a level line slides along its line to a free place; a plan's entry / SL /
  TP label is never left out (it tries the rows beside its line first); any other label with no room is left out of that picture.
  **No line, zone, level or word is removed** — only where a label stands, or whether it is printed in this picture. Switched off,
  every layer draws exactly as before.
- **Every chart switch was checked in a real browser, on fixture data** (an agent, read-only, on 2.41.2: 419 on/off measurements over
  GOLD M15 and H1, BTC H1 and M5, SILVER D1, plus every timeframe with everything on). Result: every switch that the fixture has a
  case for draws; every switch leaves a pixel-identical chart when turned off; 0 console errors, 0 page errors, 0 failed requests, no
  `undefined` / `NaN` text; 100 s of refreshing with everything on: no duplicate, no flicker, no growth. Strategies 1 to 4, 5 v2, 6
  and 7 and a live Wolfe drew only on the repo's own trigger series (the fixture market holds no open case for them).
- **Three faults that check found are fixed here:**
  - **A dark veil with a border lay over the left of the candles, in the default view too.** `.chart-body > div { inset: 0 }` outranked
    the structure badge's own rule and stretched it to the chart's full height (and the stale-candle banner the same way). Both are
    back to their own place. A browser check now measures the badge.
  - **v18 labels were cut at the chart's edges** ("Midnight Open …" began 74 px left of the pane). A label whose point is inside the
    pane is now kept whole inside it.
  - **"history" did nothing unless "signals" was ticked, and did not say so.** It is greyed while "signals" is off.

### Outstanding issues
- **On the box since 22 Dec 2026 23:48 UTC** (his T16 paste: build `2.42.0 ae89d33`, 4470 checks, 0 FAIL). With his own eyes on his screen: NOT SEEN yet.
- **With everything on, the chart keeps 166 px of a 990 px window** (the check's measure at 1920x990: toolbars, the Smart Money bar and
  the legend take the height; the studies panel covers the left 46 % of the pane). "tidy labels" does not change that. Full screen
  gives 812 px. What would help most, in order: fold the legend and the Smart Money notes to one line; start the studies panel folded
  or dock it beside the chart. NOT built: it changes the layout he knows, his decision.
- **Found by the check, NOT fixed:** a red console line every 30 s when v18 is on and the timeframe has no stored bars (the adapter
  answers 404; the page shows its message correctly); with "history" on, a signal's word changes from ACTIVE to its status
  ("approved"); one React "unique key" warning from the Decision panel in a development build only; in one of two 100 s runs 314
  pixels changed with no label or count changed — which line: NOT KNOWN.
- **NOT SEEN by that check:** real prices and plans, his own screen, a bar closing with everything on, US indices (no candles in the
  fixture), forecast fade scenarios, the stale banner on screen.
- **SignalMesh's own TP1 / TP2 / SL lines carry no "reached" word.** The platform sends no such fact for its plan, and the terminal
  does not invent one. It would be a platform change (a new read-only field); NOT built, his decision.
- **The tidy rule was seen on fixture data only** (a picture with every study and Smart Money layer on, before and after). On his
  screen: NOT SEEN. The Pine tables and Pine labels (v18.12 drawing) are not part of the label list: they are drawn as the Pine draws
  them and can still cover a label.
- **Every Smart Money S/R and liquidity label still ends with "can change later"** (a rule of 2026-11): with 20 of them on screen it
  is the largest block of repeated text. Shortening it to a mark with the sentence kept in the toolbar is his decision; NOT done.

## 2.41.2 — 2026-12-22

Three things from Shyam's pastes of 22 Dec (T11, T12) and his words: "i did not get any massage Strategy 7 and Asset radder do not
understand weekend or market closed maybe", then "1m it will veryhard so maybe 5 min better so think sir".

### Changes
- **Strategy 7 sends its Telegram message on 5m only.** It is still drawn and recorded on 1m and 5m. Why no message came: the recorder
  passes about once a minute, and a message may be late by ONE BAR at most ("a stale signal is not sent late"). On the box on 22 Dec two
  1m calls were made; one was seen 109 seconds after its bar closed (LIVE, too old) and one 95 seconds after (already one bar behind:
  BACKFILL). Neither could be sent, and no 1m call ever could have been. **That was a fault of 2.41.0's design, not of Telegram.** The
  one-bar limit is NOT moved: on 5m the same delay is inside one bar. New setting `SMT_TELEGRAM_SWEEP_IFVG_TIMEFRAMES` (default `5m`;
  `1m+5m`, or empty for every timeframe); a list in `SMT_TELEGRAM_JOURNAL_TIMEFRAMES` that names `sweep-ifvg` wins.
- **Asset Radar row: "N market closed".** Platform 5.292 no longer reads a market that is closed for the weekend (it showed Friday's
  stage until Sunday night) and counts those markets apart; the row prints SignalMesh's own count beside "not measured", and the two
  never overlap. With an older platform nothing is said. The terminal decides for no market whether it is open.
- **The acceptance check and the cells sentence:** the words are compared word for word with the age taken out; the age may differ by
  one minute between two reads, never by two (`scripts/parity_note.py`). Why, and whose fault the 6 FAIL were: last bullet below.

### Outstanding issues
- **NOT on the box.**
- **Messages from Strategy 7 may be rare.** On 21 and 22 Dec the 5m chart made NO call on any of the three indices (each sweep's leg
  left no unmitigated gap of 0.2 ATR in 20 bars); the two calls of 22 Dec were both on 1m. Two calls is luck, not a result.
- **A 1m call is recorded LIVE or BACKFILL by the accident of when the recorder passed.** The journal keeps them apart as always; on 1m
  that split says little. Not changed.
- **Holidays:** the platform's weekend rule knows no holiday; on 25 Dec the closed markets will read "not measured", not "market closed".
- **The 6 FAIL of the 2.41.1 update were a true finding about the PLATFORM, and the check was also too strict by one minute.** The
  sentence "history cells computed N min ago …" reached the terminal word for word; N differed by 1 to 2 minutes in both directions
  because the platform's web workers each held their own copy of the cells (its app and sweeper ran different versions since 19 Dec,
  and its sweeper never refreshed the cells on purpose — fixed in platform 5.292). The check now compares the words with the age taken
  out, and the age apart: one minute may tick between two reads; two or more stays a FAIL (`scripts/parity_note.py`, tested). **Until
  the platform runs 5.292 with app and sweeper restarted together, this check can still FAIL, and it should.**

## 2.41.1 — 2026-12-19

"Each study at a glance" at the top of the Forecast Journal. Shyam, 19 Dec: "give one command so i can see performance each time for
indicator. just need summary", then "or add this forecast Journal top so no need everytime code". A page change only: no new route, no
new calculation on the server, nothing recorded differently.

### Changes
- **Forecast Journal, top: one row per study, method version and record kind (LIVE / BACKFILL)** — finished (n), TP1 hit, TP2 hit,
  SL before TP1, average R, total R, open, never entered, and the sample word (LUCK under 20 · SMALL SAMPLE · JUDGEABLE from 100).
  The rows are the counts of `/api/terminal/journal`'s own `stats` added up in the page; a rate is recomputed from the summed counts,
  never an average of percentages. LIVE rows first. The per-symbol table below it is unchanged.
- **This is the one place a rate pools symbols — on his word, and it says so.** HANDOFF rule 2.5 ("a hit rate is … never pooled
  across symbols") stood without exception until today. The table's own line reads: every symbol and timeframe together, a first look,
  not a verdict; symbols that move together are not separate samples; judge by the table below. LIVE is still never mixed with
  BACKFILL, a changed method version still has its own row, and no rate is shown without its n.
- The same summary as a read-only block for the box: T9 in `docs/BLOCKS_2026-12-17_RADAR.md`.

### Outstanding issues
- **NOT on the box (merged 20 Dec 00:01 UTC, `f2b247f`). The page NOT seen on the box's real journal;** seen here in a browser on
  the fixture journal only. The command form (T9) ran on the box on 19 Dec 23:56 UTC and printed 36 rows.
- **A pooled n looks bigger than it is.** US100, US30 and US500 are one risk; 60 finished across the three are not 60 independent
  results. The word LUCK / SMALL SAMPLE / JUDGEABLE on a summary row is counted on the pooled n and is therefore generous.
- **2.41.0 on the box (his pastes, 19 Dec between 23:16 and 23:43 UTC):** T7 started the update from `eb8bc13` to `127c5fa`; T8's
  part 3 shows the recorder running `sweep-ifvg` (18 modules) and `sweep-ifvg-v1` served for US100 1m / 5m, US30 1m, US500 1m, with
  three plans drawn from Friday's bars (US100 1m: 1, US500 1m: 2; BACKFILL by construction, the market is closed). **T8's parts 1 and
  2 were not in the paste: how the acceptance run ended (the trade 521 check) is NOT SEEN.**

## 2.41.0 — 2026-12-19

Strategy 7, "Sweep + iFVG (US indices)", and the acceptance run's one FAIL of 17 Dec. Shyam, 19 Dec: "add Strategy 7 — Sweep + iFVG
(US indices) — to the SignalMesh Terminal", with the rule written out; and, of the FAIL, "Can you solve this ?". DISPLAY ONLY and
recorded in the Forecast Journal: no order, an input to nothing. Every level is a HYPOTHETICAL ANALYSIS LEVEL. NOT PROVEN.

### Changes
- **A NEW study, `sweep-ifvg-v1`, BESIDE the others** (`strategies.py`). `asia-sweep-v1`, `us-index-open-v1`, `smc-ob-v1` and `smc-ob-v2`
  are not changed and are not read by it. US100, US30 and US500 only, closed 1m and 5m bars, New York clock per bar (summer / winter
  time followed, never a fixed offset).
- **The rule**, every number fixed before any result was seen (`SWP_*`):
  resting levels = confirmed swing highs / lows (external 5, internal 2), equal highs / lows (within 0.1 ATR), the previous day's
  high / low, ONH / ONL · a SWEEP = a bar trades beyond a level by 0.1 ATR(14) and closes back (a close beyond is a BREAK: no
  setup); valid for 10 bars · the FVG = the gap of the leg into the sweep (at least 0.2 ATR, completed within 20 bars before the
  sweep bar, not mitigated) · the TRIGGER = a bar closes beyond that gap's far edge with a body of at least 50% · entry = that
  close · SL = the far edge of the iFVG plus 0.1 ATR, NOT beyond the sweep extreme · TP1 = the nearer of the nearest resting level
  on the other side and 50% of the dealing range · TP2 = the next resting level, else 2R · no call under 1.3R · made between
  09:30 and 11:00 New York, expires 16:00 New York, at most 2 calls per index per day (on each timeframe), one per sweep.
- **Recorded with each call, no score out of 100:** the type of level swept, the sweep depth in ATR, bars from sweep to inversion,
  the gap's size in ATR, the inversion bar's body, RR to TP1, the 1h trend (agree / against) and the other two indices' state.
  The trend and the other indices are RECORDED, never a condition. Confidence is UNKNOWN until 20 have finished.
- **The report says, for each New York session, what happened** ("swept the swing high … then a bar closed beyond the level — a
  break, no setup", "TP1 was 0.52R away — under 1.3R, no call", "CALL SELL at …").
- **In the indicator menu:** "Strategy 7 — Sweep + iFVG (US100 / US30 / US500, NY 09:30-11:00)", off by default, under the
  "US indices" heading beside Strategy 6. It draws on a 1m or 5m chart of one of the three indices; anywhere else it says so.
- **Telegram:** one message for each LIVE call, like the US index study, on its own switch `SMT_TELEGRAM_SWEEP_IFVG` (default on).
  Two lines of its own (the level swept and the gap; the 1h trend and the other indices) and the day's US news line.
- **The acceptance FAIL of 17 Dec (`trade 521.profit: engine=83.47 terminal=87.04`) was the CHECK, not the Terminal.** The trades
  list was the one list compared with a single read on each side; an open trade's profit moves between two reads. The check now
  reads the engine, the Terminal, and the engine again after the Terminal's cache: an OPEN trade's profit passes when the Terminal's
  figure lies between the two engine reads; every other field, and every CLOSED trade, must still match exactly
  (`scripts/verify_parity.py`; tried four ways in the dry run, where a closed trade whose profit moves still FAILS).
- `verify_parity.py` and the workspace check name the new module in their four lists of recorded studies.

### Where the rule differs from the text, or adds to it
- Shyam's text names the window for the bar that MAKES the call. Here the SWEEP bar must lie in 09:30-11:00 New York too.
- A level counts once: the first bar that trades beyond it decides (a sweep, or gone). A newer sweep on the same side replaces the
  one being followed. A close beyond the swept level before the inversion ends the setup.
- The context it reads is the index's own 15m, 1h and daily bars (15m for ONH / ONL and to know whether yesterday's high / low was
  already taken). The previous day's level is used only when the stored 15m bars show no bar beyond it since that day closed.
- TP2 is TP1 itself when TP1 already lies beyond 2R and no level lies beyond it.
- Two calls a day are counted per timeframe: the 1m and the 5m series are read separately. One move can therefore give a 1m and a
  5m call; with three indices that move together these are ONE risk, not several.

### Load toward SignalMesh
- About 6 more candle requests a minute while the recorder runs (the 1m and 5m series of the three indices, once a minute each,
  where stored). The other series it reads (15m, 1h, daily) are read already. To be told to the platform window.

### Outstanding issues
- **NOT on the box. NOT seen in a browser:** proven by tests on made-up bars only (18 tests of the rule; the chart test draws its
  levels from the adapter's own payload). The fixture stores no index, so the acceptance screenshots do not show it.
- **1m and 5m bars are stored for US100, US30 and US500** (witnessed in Shyam's paste of block T6, box clock 19 Dec 22:52 UTC:
  each of the three lists 1m, 5m, 15m, 30m, 1h, 4h, 1d). So the study runs on both. A timeframe that is not stored would give no
  call there; no bar is built from another timeframe. There are no 30s bars at all (the screenshots were 30s and 1m).
- **Seen in that paste, cause NOT KNOWN:** US500's newest 1m bar was 21:54 UTC on 18 Dec (state STALE) while US100 and US30 had
  21:59 (CLOSED). A missing 1m bar inside the 09:30-11:00 window ends the sweep being followed (the rule never bridges a hole).
- The rule is the Terminal's own reading of two chosen screenshots (NQ1!, 18 Dec) from an account that promotes a code, and of a
  video this session could not watch: selection bias, NOT PROVEN. Nothing was tuned on data.
- score-v1 scores the whole position: no partial close, no stop to breakeven. Spread and commission are not in the result.
- US holidays are not known to the Terminal: on a holiday "09:30 New York" is only a clock time.
- The acceptance fix is NOT witnessed on the box: the next update's own run is the witness.
- Later, not in this release (his point 8): after about 100 LIVE calls, decide whether an MT5 EA is justified.

## 2.40.1 — 2026-12-17

The Asset Radar row can be read. Shyam, 17 Dec, looking at 2.40.0 on the box: "this slider text very hard to read" and "sir all
show red color". Both were true: the changes slid through a gap of about 120 px beside twelve assets, and every MOVING asset
was red whichever way it moved. DISPLAY ONLY, as before; the Terminal still computes nothing for this row.

### Changes
- **Nothing slides.** The last change stands still at the right end of the row, whole: "change 1/8 19:49 BNB EARLY WATCH →
  PREPARING". The next one is shown after 6 seconds; it waits while the mouse is on it; with "reduce motion" it does not step.
  A new change is shown first, at once. Every change, with its evidence words, is in the hover text.
- **A colour says one thing.** The FRAME of an asset is its stage: blue EARLY WATCH · yellow PREPARING · orange BREAKOUT WATCH ·
  grey MOVING (already underway — the least early row). GREEN and RED are the direction only: the arrow SignalMesh measured and
  the sign of the number. No measured direction: no arrow and no such colour. The arrow and the +/- say the same without colour.
- The assets scroll sideways in their own box, so the last change beside them is never covered and never cut.
- The row's text is 11.5 px (was 10.5). The row is still one line (25 px in the test build; the acceptance limit is 26).
- The order of the assets is SignalMesh's, as before. **From platform 5.290 SignalMesh lists the stages BEFORE a move first**
  (BREAKOUT WATCH, PREPARING, EARLY WATCH, then MOVING); until 5.290 is on the box the row keeps the 5.289 order (MOVING first).
  The test fixture is in the 5.290 order.

### Load toward SignalMesh
- Unchanged: one request a minute at most for the radar. Stepping through the changes asks nothing.

### Outstanding issues
- NOT seen on the box: looked at in the test build only (two widths, screenshots), with test data shaped like his paste.
- On a screen narrower than about 1100 px few assets fit beside the last change; they scroll sideways.
- Whether MOVING is called too easily (12 of 15 rows on 17 Dec) is the PLATFORM's threshold question; nothing here changes it.

## 2.40.0 — 2026-12-17

The Asset Radar row in the toolbar. Shyam, 17 Dec: "show on toolbar area because maybe i only see silver chart but dot asset move
10%". The PLATFORM makes the engine (`early-move-v1`, platform 5.289); the Terminal draws the row and computes nothing.
DISPLAY ONLY: attention, not a signal, an input to no rule. **It shows NO ANSWER until platform 5.289 is on the box.**

### Changes
- **A third row of the toolbar, "ASSET RADAR"** (`radar-strip-v1`, adapter `radar.py`, `GET /api/terminal/early-move`): the
  assets SignalMesh lists as attention, in its order, each with its state word (EARLY WATCH, PREPARING, BREAKOUT WATCH, MOVING),
  an arrow only when SignalMesh measured a direction, and the change over the last 96 closed 15m bars. A click opens that
  asset's chart. The hover text lists the six kinds of evidence as SignalMesh sent them. MOVING says the move is already underway.
- **The last state changes slide across the right end of the row** (they stop under the pointer, and do not move at all when
  the system asks for reduced motion). The full list is in the hover text.
- A radar SignalMesh calls STALE, COLD or anything but LIVE lists nothing and prints that word. A failed read, or a platform
  without the route, reads "ASSET RADAR: NO ANSWER". Assets SignalMesh could not measure are a count ("not measured"), never quiet.
- In the full-screen chart the same list sits inside the tools row, without the sliding changes, so the chart keeps its height.
- Switch: `SMT_RADAR` (on by default; false = no row and SignalMesh is not asked).

### Load toward SignalMesh (told to the platform in this release, as agreed on 9 Dec)
- ONE more request a minute at most (`/api/v1/market/early-move`), for every browser together, a failure included. The
  platform serves it from its own snapshot. Nothing else changed; no interval was made faster.

### Outstanding issues
- NOT seen against the real feed: only test data here. The row can be judged on the box only after platform 5.289 is there.
- The radar's thresholds are the platform's hand-set constants and are not validated; the row says so on hover.
- Telegram for the radar is the PLATFORM's (its event `early_move`), not the Terminal's: the Terminal sends nothing for it.
- On a phone the row scrolls sideways with the other toolbar rows; it was looked at in the test build only.

## 2.39.1 — 2026-12-17

One acceptance check corrected. 2.39.0 is on the box and running (Shyam's paste, 17 Dec 11:16 UTC: 0 restarts, no error in the
log, Telegram ON with Strategy 5 v2 as a sender, ONH / ONL answering live); its acceptance run reported 4444 checks, 1 FAIL.
Nothing the Terminal shows, records or sends is changed by this release.

### Fixed bugs
- **The acceptance check "Elliott wave-3 setup reads TRIGGERED" failed on GOLD 4h, and the check was wrong, not the Terminal.**
  The rule since the setup was built: the setup triggers on the first bar that closes beyond the wave-1 end while the count is
  alive, and a count is alive only from the bar that made it. On the box a bar had closed beyond the wave-1 end after point 2
  but before the count was made, and price came back; the Terminal read "NO SETUP YET", as the rule says. The check asked for
  TRIGGERED after any close since point 2. It now checks both directions, each against the bars it is about. Witnessed with a
  read-only block on the box (17 Dec 11:30 UTC) before anything was changed; the same case is now a unit test.

### Changes
- None on screen. The corrected check runs in the update's acceptance step and in this repository's dry run of it.

### Outstanding issues
- A reader may find it strange that a count whose wave-1 end was already closed through still "needs a close beyond" it. That is
  the Elliott rule as versioned and recorded; it is not changed in place. A different rule would be a new version, on Shyam's word.

## 2.39.0 — 2026-12-17

Two things Shyam asked for on 17 Dec, with a reviewer's words in hand: "touching an order block is NOT a SELL signal. We need
rejection and confirmation", and "ONH/ONL: ?we have?" — then: "if you build send telegram massage and show on chart otherwise
i will not see". Both are DISPLAY ONLY: no order path, an input to no rule. `smc-ob-v1` is not edited — a new rule is a new version.

### Changes
- **Strategy 5 v2, `smc-ob-v2` (module `smc-ob-confirm`): the same order block, entered only after a rejection and a
  confirmation.** A touch alone is never an entry. In order: (1) price trades into the block; (2) a rejection candle forms in
  it — it closes away from the block and its wick on the block's side is at least 35% of its range; (3) within 2 bars a bar
  CLOSES beyond that candle's far end. Only then is there an entry, at that close. A bar that closes beyond the block's far
  edge first ends the setup. SL = the invalidation level (the block's far edge, or the extreme since the touch when that is
  farther) plus 0.5 ATR. TP1 = 1.6 times the risk. TP2 = 127.2% of the leg when that lies beyond TP1, else 2.5 times the risk.
- **Every block is accounted for, not only the entries.** The report lists, for each order block read in the stored bars:
  entered, or why not — price never came back, touched with no rejection candle, a rejection that was not confirmed, the
  block broken, and "(missed)" when price reached the broken level with no confirmed entry.
- **Recorded beside v1** in the Forecast Journal (15m and 1h), so the two can be compared on the same blocks.
- **Telegram:** v2 sends on the same timeframes as v1 (1h; GOLD and SILVER also 15m), with its own switch
  (`SMT_TELEGRAM_SMC_CONFIRM`, on). The message says "after rejection + confirmation". The freshness rule is unchanged: only
  a plan recorded for the first time, LIVE, whose bar closed at most one bar (at most 30 minutes) ago.
- **ONH / ONL (`overnight-v1`): the overnight high and low, on the chart and in the report.** The session is 16:00 New York
  (US cash close) to 09:30 New York (US cash open) of the next weekday, summer and winter time followed; every time is shown
  in UTC. From closed 15m bars only. The high is a solid line and the low a dashed one, each with its name and price. While
  the session runs the range reads NOT COMPLETE and both labels say "so far". Afterwards a wick beyond a level reads SWEPT
  and a close beyond it reads BROKEN, with the bar's time (a level wicked first and closed through later reads BROKEN). Its
  label is never dropped when other studies' labels are in the way: it slides along its own line. No 15m bars for the session: NOT AVAILABLE, never a level from
  other bars. The Asian high / low keep their own name and are not touched.
- No new polling. On a 15m chart ONH / ONL is calculated from the chart's own bars. On another timeframe it reads the 15m
  bars at most once per instrument per 15 minutes, through the same cache the 15m chart uses, and only while a chart is open.

### Fixed bugs
- **The update's "screenshots / chart checks" step failed once on the box** (17 Dec, 2.38.1): the Forecast Journal panel took
  longer than 30 s right after the restart; the same step run alone then passed. That one wait now has the 90 s the other
  panels of the same file have. Nothing was wrong with the Terminal itself.

### Outstanding issues
- **`smc-ob-v2` is NOT PROVEN.** Its numbers (35% wick, 2 bars, 1.6R, 2.5R) are this window's reading of Shyam's rule, fixed
  before any result. Nothing may be tuned in place; a change is `-v3`. Judge nothing before 20 finished plans, about 100 to decide.
- v2 enters later than v1's limit, at a worse price. Fewer entries is not better entries: only the journal can say.
- Rejected and missed setups are listed from the stored bars each time; only entries are written to the journal.
- The journal shows win rate and average R per plan. Profit factor and maximum drawdown are not shown yet, and no spread or
  commission is taken off: the Terminal has no cost figure. Both need Shyam's word (which cost to assume).
- ONH / ONL sends no Telegram message and is recorded nowhere: it is a level. US holidays are not known to it.
- Both new studies are OFF until ticked once in the indicator list (Pattern studies).
- Not built from the reviewer's list, because they are not the Terminal's: excluding a stale DXY from entry scoring (the
  Terminal's strategies read no DXY; that scoring is v18's and the platform desk's), the calendar's missing actuals (the
  platform's feed; the report already says they are not sent), and the bridge's tick time (the bridge sends none; the report says so).

## 2.38.1 — 2026-12-17

A finished idea no longer reads like a signal. Shyam, 17 Dec, with a Smart Money card on screen that said "▼ SELL" in large
letters while the price stood 184 above its stop loss: "this is important … if they did not update then it make me
confuse". DISPLAY ONLY: no level, no rule, no status and no Telegram message is changed.

### Fixed bugs
- **A card whose answer is "Do nothing" said it only in its last line.** The head showed the idea's direction ("▼ SELL")
  as large as on a live idea. The head now reads **■ DO NOTHING** first, and the direction steps back to a small label
  ("SELL idea") with no arrow. The head and the last line are made from the same one fact, so they cannot disagree.
  This is the one shared card, so it holds everywhere an idea is shown: every study, the v18 card, the Fibonacci plan,
  SignalMesh's plan, the desk lanes, the limit checklist and the AI plan.

### Changes
- **"NO OPEN PLAN NOW" above a study's last plan when that plan is over** (Fibonacci plan, Wolfe wave, swing setup, ZigZag
  pullback and the six strategies). The line says the study is alive: it names the newest closed bar the study has read,
  with the data's own freshness word, and says no newer plan was made. The old plan stays below it, faded, and in the table.
- The chart is unchanged: it already draws no finished plan (6 Dec 2026).
- Telegram is unchanged, and was read again for this release: a message goes out only for a plan recorded for the first
  time, recorded LIVE, whose bar closed at most one bar of its own timeframe (at most 30 minutes) ago. An old or finished
  idea is never sent.

### Outstanding issues
- The card on Shyam's screen was not seen whole: the paste ended above its last line. With his numbers the card's own
  logic gives "Do nothing" in every case; which of the two reasons his screen showed is not known.

## 2.38.0 — 2026-12-17

Ask AI, after platform 5.285 / 5.286. Shyam, 16 Dec, with the platform window's two notes: "so update all problem sir …
after finish merge and give update command". Everything here is DISPLAY ONLY: no order path, an input to no rule, and the
Terminal still sends nothing to SignalMesh but the question itself.

### Changes
- **SignalMesh's arithmetic beside every AI plan ("THE MATH").** The platform now computes, from the plan's own levels and
  its closed candles, the risk, the reward and R of each target, whether the levels are in order, which target price
  meets first, the entry's distance in ATR at the plan's birth and now, whether the entry was touched, and how many bars
  closed since. The card shows it under the plan, named as the platform's, so a difference from what the model wrote
  can be seen. A value the platform could not compute is shown as "not known" with its reason. The Terminal adds no
  number of its own to it.
- **The plan card says where the plan stands in SignalMesh's own words** (for example "WAITING — entry not touched
  yet …") instead of "this card cannot say". It still gives no instruction to trade an unvalidated plan.
- **"NOT COMPLETE" on an answer the answer limit cut**, and the prompt version beside the model's name.
- **Compare (new tab in Ask AI): AI plans beside SignalMesh's own lane plans**, in the platform's one cell shape
  (plans, waiting, resolved, filled, fill %, TP1, SL, held, n, TP1 %, average R, evidence word), by entry depth, for the
  instrument on screen or for all. The platform's law, its list of how the two are scored differently, and its own
  verdict are shown with it. Under 20 finished plans on either side the verdict is CANNOT SEPARATE. The Terminal names
  no winner. It is read when the tab is opened, never polled; when the platform says its lane half is still being
  computed the table says NOT KNOWN YET (not zero) and asks once more after six seconds, then stops.
- **"Draw on chart" on an AI plan of the instrument on screen.** Its entry, stop and targets become thin dashed lines
  named "AI …" with the words "not validated", apart from SignalMesh's own solid Entry / SL / TP. "Remove from chart"
  takes them away. Lines only: nothing is placed, nothing reads them, and nothing is sent anywhere. A plan of another
  instrument has no such button.
- **The report's zones and structure go with a question as numbers too** (`chart.terminal_zones`, `terminal-zones-v1`):
  every standing order block and unfilled gap on 4h / 1h / 15m with its top, bottom, direction, state and the close of
  the bar that confirmed it, and each timeframe's structure with the time, kind and level of its last change. This is
  the platform's offer of 16 Dec: with numbers it can check a plan's stop and first target by arithmetic (Shyam's review
  found a stop called clear of a 1h order block it sat inside, and a gap's bottom called its top). The numbers are the
  ones the Smart Money study already holds; the report's text is unchanged. A platform build that does not read the key
  ignores it.

### Fixed bugs
- **The AI plan card said "Price now: not known" although the Terminal knew the price.** It now shows the header's own
  price (the last closed 1-minute bar) with its time, or says why it is not known. A plan of another instrument says so
  and borrows no price.
- The Ask AI panel no longer breaks when SignalMesh's history answer has no list of turns.

### Outstanding issues
- Not witnessed on the box: one real question under platform 5.286, the math on a real plan, and the compare table with
  real rows. The Terminal's side was checked against made-up rows in the platform's shape (read from its code at
  5.286), in tests and in a real browser.
- The platform does not read `chart.terminal_zones` yet; its check of a stop against the zones is the platform's next
  step and Shyam's decision.
- The Terminal sets no time limit of its own on a question; if a proxy in front of SignalMesh gives up before the
  platform's 120 seconds, that is the shorter limit.
- No call of `us-index-open-v1` recorded yet. On the box each index-day in the loaded bars now says why (16 Dec: mostly
  the 1h trend against the breakout, or not clear) — the rule is strict, the bars are complete; five days judge nothing.

## 2.37.1 — 2026-12-16

Three faults of 2.37.0, found on the box the same evening. No rule is changed: `us-index-open-v1` makes exactly the calls
it made before.

### Fixed bugs
- **The update of 2.37.0 reported "acceptance: 1 FAIL".** The product was not at fault: the acceptance check that names the
  modules the journal may record (`scripts/verify_parity.py`) kept its own list, and the new `us-index-open` was not in
  it. The same list is held in three more places (one more in that file, two in `web/e2e/workspace.mjs`); all four now
  name it. Why no test caught it: those box-side checks are not part of `scripts/check.sh`. A test now reads the four
  lists and fails when a strategy module is missing from any of them. A dry run of the whole box acceptance already
  existed (`scripts/dryrun.sh`) and reproduces this exact FAIL; it was not run before 2.37.0. It is now a step of
  `scripts/check.sh`, so it cannot be left out again.
- **"I did not see usa indicator on indicator list" (Shyam).** The entry was there, as the last line of the long
  "Pattern studies" list — and the list's box ran past the bottom of the window, so its end could not be seen. The
  indicators list now ends inside the window whatever its height and scrolls inside itself, and the study has its own
  heading, "US indices — US100 · US30 · US500", right after Smart Money. Checked in a browser at two window heights.

### Changes
- **The US index study says why.** On the box it answered "NONE · no call in the loaded bars" for all three indices, which
  explains nothing. It now gives one sentence for each New York session in the loaded bars: the two opening bars not
  stored; too few 1h or daily bars; no close outside the range; a close outside that was not strong; the 1h trend not
  with the breakout; no retest that held; a close back inside; another index on the other side, inside its range, or
  not stored (unknown is not agreement); not enough room before yesterday's extreme — or the call. The last five
  sessions are listed under the chart and the last three are in the study's note. A sentence is written from the same
  stored bars the rule reads; nothing is estimated.

### Outstanding issues
- No call of `us-index-open-v1` has been recorded yet and no Telegram message of it has been delivered; whether that is
  the rule being strict or something missing in the stored bars is exactly what the new sentences will show on the box.
- Ask AI: the model is stored, and the provider answers HTTP 401 — it refuses the stored key. That is settled between
  SignalMesh and the provider; the Terminal never sees the key. A real model reading the Evidence Report is still not
  witnessed.
- GitHub's check on the merge commit of 2.37.0 is red at "docker image builds" only (Docker Hub refused GitHub's runner,
  429); every test in that run passed and the box built the image itself.

## 2.37.0 — 2026-12-16

A separate study for the three US indices, with its own Telegram message. Shyam, 16 Dec: "can you make seperate best
indicator only USA100, 30 and 500 similer smc but special for this and send sms in telegram", then "Yes" to the first
sketch with a pasted idea list ("only idea sir … you can make better combination") and "SMC keep separately".

### Changes
- **Strategy 6 — US index open (`us-index-open-v1`), for US100, US30 and US500 only, on closed 15m bars.** The Smart Money
  studies are not touched and not read by it. One rule set, written down before any result was seen:
  - the opening range is 09:30-10:00 New York (US summer and winter time followed);
  - the 1h trend is read at 10:00: the last two swing highs AND lows both rise and the close is above the mean of 50
    closes (mirror for SELL); structure and mean disagreeing means no call;
  - a breakout is a 15m bar that CLOSES outside the range (0.1 ATR beyond it, body at least half of the bar), on the side
    of the first close outside; a wick is not a breakout;
  - a later bar must come back to the broken edge (within 0.25 ATR), close beyond it in the breakout's direction and not
    more than 1 ATR away; a close back inside the range ends the day;
  - at that bar at least one other index has closed beyond ITS OWN range on the same side and none on the other side; an
    index whose bar is not stored is UNKNOWN, and unknown is not agreement;
  - entry at that close; SL beyond the far side of the range; TP1 = 1R (never less); TP2 = the previous day's high / low
    when it lies 1.5R-3R away, else 2R; no call when that level lies before 1R;
  - made by 12:30 New York, expires at 16:00 New York, at most one call per index per day.
  It is in the chart's study menu ("S6 US index"), recorded in the Forecast Journal like every other study, and DISPLAY
  ONLY: no order, an input to nothing.
- **Telegram:** each LIVE call sends one message (`SMT_TELEGRAM_INDEX_OPEN`, default on — its own switch, so a module list
  written in `.env` need not change). Besides the usual lines it names the New York range it broke with how many of the
  three indices agree, and the day's high-impact US events from SignalMesh's calendar.
- **What was NOT taken from the idea list, and why:**
  - *news as a condition* — the stored bars carry no calendar history, so a news rule could not be tested on them and the
    history would not be the same rule as the live one. The message names the events instead; a calendar that is not
    fresh reads NOT AVAILABLE, never "no news";
  - *a quality score out of 100* — this system's hand-weighted scores have measured anti-predictive. Every part is a
    condition, and the parts (2 or 3 agreeing, body, distance, range size, bars to the retest) are recorded with each call
    so the journal can show later which of them matter;
  - *0.5 % risk* — position size is not the terminal's to set. What it says: the three indices move together, so their
    agreement is not independent evidence and three calls are one risk, not three.
- **No new request to SignalMesh for the study:** it reads the 15m, 1h and daily series the recorder loads anyway. The
  news line reads the calendar answer the News table already reads, once per message (at most three a day).

### Fixed bugs
- **Ask AI, "Add a model": a refusal from SignalMesh was printed as a bare number** ("SignalMesh answered 422"). It now
  prints SignalMesh's own reason and the field it is about. While the answer is awaited the button says so instead of
  only turning grey, and when the key box holds far more characters than a provider key has (over 300), a line says how
  many and to paste the key one time. The warning never shows the key and does not block the button.

### Outstanding issues
- **us-index-open-v1 is NOT PROVEN.** Nothing was tuned on data and there is no result yet. At most one call per index
  per day means the Evidence Law's 20 finished calls take weeks and the ~100 to judge take months. "More powerful than
  Smart Money" is a question only the journal can answer; "no robust edge" is a possible answer.
- The recorder holds 500 bars of 15m (about five trading days), so the history it can backfill is a handful of calls.
- A call needs the other two indices' bar of the same quarter-hour; when one arrives more than a bar late the call is
  recorded as BACKFILL and no message is sent (a stale signal is not sent late).
- Not witnessed on the real feed: the first recorded call and the first delivered message.
- "Add a model" could not be made to refuse a click here (desktop and phone, a normal and a 7,000-character key): the
  cause of the click that did nothing on Shyam's screen is not known. The two candidates the form now speaks about are
  a wait for SignalMesh's answer and a key box holding much more than one key.

## 2.36.1 — 2026-12-16

One correction, found on the first read of 2.36.0 against the real feed.

### Fixed bugs
- **The Evidence Report's text for Ask AI was longer than SignalMesh keeps.** On the real feed it was about 12,800 characters
  for gold and 13,200 for silver against a limit of 12,000, so its last lines (the open plans of section 20) were cut —
  with a line in the text saying so, but cut. The short text is now written to fit: short times (month-day
  hour:minute, UTC), rows of one label on one line with each value's own time, and the NOT AVAILABLE rows of a section
  on one line that names each. No row is left out and no number is changed; on test data it is about 17 % shorter. The
  cut by whole lines stays as the last resort. The full text for the adviser (the copy button) is unchanged.

### Changes
- None.

### Outstanding issues
- How long the short text is on the real feed after this correction is not witnessed (expected about 10,600 to 11,000).
- A real model reading the report is still not witnessed: no model key is stored on the box.

## 2.36.0 — 2026-12-15

Why v18 says WAIT, BUY or SELL, in words; the Evidence Report goes with every Ask AI question; two wrong lines corrected.
Shyam, 15 Dec: "All problem you have permission to fix", "Most importent this all information Ask AI can read", "Add a
clear explanation of why every signal is WAIT, BUY or SELL". Display only: no rule of v18.12 or v18.13 is changed, nothing
new is recorded and nothing is sent.

### Fixed bugs
- **The Evidence Report said "current spread NO SOURCE" without asking the live bridge.** False whenever the bridge sends a
  bid and an ask. It now reads the bridge's quote: `ask − bid` with both prices, state AS SENT, or NOT AVAILABLE with the
  bridge's own state. A stale quote is not a current spread. (`evidence-report-v2`.)
- **An account taken out of use was shown as OFFLINE.** SignalMesh's `status` on an account row is active / inactive /
  error — whether its owner keeps it in use, not a heartbeat (platform notes, 16 Dec). An INACTIVE row now reads
  "INACTIVE — out of use": it is left out of the Readiness heartbeat count and is never called OFFLINE; its old balance
  carries the date of its last heartbeat. Where the v18 account is the inactive one, "V18 account connectivity" reads
  NOT AVAILABLE — not OK and not OFFLINE — because an account that reports under another SignalMesh user cannot be seen
  from this route. A heartbeat that does arrive wins. An account in use without a heartbeat is OFFLINE as before.
  The `status` word is also no longer turned into ONLINE / OFFLINE on a row without a heartbeat field (never seen on screen).
- **Chart Read's engine row always said "regime unknown".** It read a key SignalMesh does not send. It now reads the
  plan's own word, where the Decision panel reads it; with no word sent it still says unknown.

### Changes
- **"Why wait, buy or sell"** in the v18 card and on the Evidence Report (`v18-explain-v1`, `v18/explain.py`,
  `why` on `GET /api/terminal/v18/latest`). For the last closed 15m bar and for each of SMART SCALP buy / sell and
  PULLBACK buy / sell: FIRED or WAIT, the score part by part against the number needed, and every gate of the alert with
  its numbers — session, dominance, R:R, grade, zone touched, **not chasing** (how far price is from the recent low or
  high, in ATR, against the limit), entry trigger, cooldown, whitelist, DXY shock, news. A WAIT names the gates that
  failed. A value the engine did not hold reads NOT AVAILABLE and is never counted as passed. A test replays bars and
  holds the explanation equal to the engine's own fires.
- **Ask AI gets the Evidence Report with every question.** Its priced levels (key levels, nearest order blocks and gaps,
  equilibrium — at most 40, the chart's own levels first, each named "report: …") go as levels. Its text goes as
  `chart.terminal_evidence`, which SignalMesh reads from platform 5.282. The line under each answer prints SignalMesh's
  own word: "read by the model" only when it says so, "NOT read" with its reason when it says so, and the report's age
  (LIVE / STALE) as the platform judged it. A text too long for SignalMesh is cut by whole lines, keeps its closing
  block, and says in the text itself that it was cut.
- **The nominal 10-year yield on the Evidence Report**: the platform's official daily value with its date and freshness,
  its 4-week change, and **its direction by the rule v18 uses for its yield term** (`yield-trend-v1`: newest value against
  EMA 10 against EMA 20) worked on the official daily history (platform 5.282, `GET /api/v1/macro/yield-history`).
  Published values only — a weekend or a holiday is not filled in; under 40 values it reads NOT AVAILABLE; a stale series
  has no direction. One request at most every six hours, and only when a report is read. **v18 does not read it.**
- **Macro readings, platform 5.281:** under US10Y a small line "note price UST10Y" with its bars state and the platform's
  reason — the 10-year NOTE's price, which moves opposite to the yield: no arrow, no trend, never shown as the yield.
  US10Y's own bars now read NONE with the platform's reason on the line.
- **A note price can never be read as the yield:** if the v18 yield name is ever pointed at UST10Y the loader refuses it
  and the yield term reads N/A.
- **A study of the v18 fires by condition** (`v18-fire-study-v1`, `GET /api/terminal/v18/study`): PULLBACK and SMART SCALP,
  v18.12 and v18.13, LIVE and BACKFILL apart, cut by side, with or against the trend, higher-timeframe alignment, session,
  zone, RSI, DXY, grade, score and instrument — with n in every cell, LUCK under 20, CANNOT SEPARATE where a cell is too
  small, and v18.12 against v18.13 on the identical symbol, timeframe, bar and direction. It names no winner.

### Outstanding issues
- **A real model reading the report is not witnessed.** The platform witnessed its reader on the box, but no enabled model
  with a stored key existed there (15 Dec 23:56 UTC), so every answer so far says "NOT read".
- **The 10-year yield inside v18 still reads N/A.** The US10Y instrument is retired on SignalMesh, so the Terminal's v18
  has no yield bars (TradingView's Pine has its own). The official daily history now exists and its direction is on the
  Evidence Report, but v18 does not read it: an official value is a day behind and is not TradingView's series, so feeding
  it into the engine is a NEW engine variant recorded beside the old ones — it needs Shyam's word.
- The age of the live bid / ask is not known: the bridge sends no tick time. The report says so.
- The fire study records no volume condition (the alert does not carry one): it reads NOT RECORDED.
- Not seen against the real feed yet; built and tested on test data.

## 2.35.0 — 2026-12-15

The adviser's twenty questions for gold and silver, on one tab. Shyam, 15 Dec: "terminal side need to update below
information chart read box and smc indicator need to more intelligent with this record". Display only; no study and no rule
is changed, nothing is recorded and nothing is sent.

### Fixed bugs
- None.

### Changes
- **A new tab, "Evidence Report"** (`evidence-report-v1`; `evidence_report.py`, `GET /api/terminal/evidence-report?symbol=`).
  It gathers what Chart Read, Smart Money, the key levels, the calendar, the macro readings and the open study plans
  already say, in the adviser's twenty sections: structure on W / D / 4h / 1h / 15m, BOS and CHoCH, the swing labels, the
  day's, week's and Asia's levels, liquidity and sweeps, inducement, order blocks, gaps, premium / discount, RSI and MACD,
  ATR, the spread of the last closed bar, tick volume, news, the dollar and the real 10-year yield, the regime word,
  scenarios and the open plans. Every row carries its own state — CONFIRMED, POTENTIAL, MEASURED, AS SENT, HYPOTHETICAL,
  STALE, UNKNOWN, NOT AVAILABLE or NO SOURCE — its timeframe, its time and where it comes from.
- **One "copy" button** puts the whole report on the clipboard as plain text, to paste to the adviser.
- **What it does not hold, said on the tab:** a score (the adviser's weights are, in its own words, not a validated model),
  a third target (no study makes one) and a live spread (only closed bars carry a spread). Stale bars, a stale dollar
  reading or a calendar that did not answer read STALE or UNKNOWN — never a direction and never "low risk".

### Outstanding issues
- The plans in section 20 are the existing studies' own plans, HYPOTHETICAL, performance NOT PROVEN. The report is not a
  signal and nothing may derive a decision from it.
- The calendar's "actual" is empty on SignalMesh; a released event reads "actual NOT SENT".
- Chart Read's own regime line reads the regime word in the wrong place of SignalMesh's answer and always says unknown.
  Found while building this tab; the Evidence Report reads the right place. Not corrected — needs Shyam's word.
- Not seen against the real feed yet; built and tested on test data.

## 2.34.0 — 2026-12-15

Stability. Shyam, 15 Dec: "we do not want more develop now. we want system performance and stability" and "automatic server
clean old data so can system run along". Nothing new is drawn; no study and no rule is changed.

### Fixed bugs
- **The "Macro scorecard" line on News & Events printed no number before "USD rows".** SignalMesh sends `usd_rows` as the
  count itself; the line read it as a list of rows. Found by the platform window reading the code (10 Dec); old, on the
  feed since 14 Oct. The line now prints the count SignalMesh sent, and `NOT STATED` when it sends none — never 0.

### Changes
- **The container's log has a ceiling** (`docker-compose.yml`): three files of 20 MB, the oldest dropped by Docker.
  Before, every line was kept for ever.
- **Old picture sets are removed by themselves** (`scripts/screenshots.sh`): the newest 10 sets stay
  (`SCREENSHOT_SETS_KEEP`). The step still reports the browser script's own result.
- **Memory, a trial and a second number.** After six days without a restart the process held far more memory than at its
  start while its cache stayed flat. Two things, neither a proven cure: the image sets `MALLOC_ARENA_MAX=2` (the adapter
  answers on a pool of threads, and the allocator keeps freed pages per thread), and `/health`'s memory block carries
  `python_blocks` — Python's own count of blocks in use. Rising blocks with rising memory = objects are kept; flat blocks
  with rising memory = freed space not handed back. Two readings hours apart decide; the 2 GiB ceiling stays.
- **A journal order or position row says how old its time is** ("· 118 d old" beside "Placed (UTC)"). A row that still
  reads "pending" months after it was placed is SignalMesh's journal word, not the broker's; the age is printed, no
  threshold is applied and nothing is hidden.

### Outstanding issues
- The memory verdict is open until two readings on the box, hours apart, with this release.
- Docker's own build cache and unused images on the box are shared with SignalMesh's stack and are not touched here.
- The forecast journal and the v18 fire record grow and are never cleaned: they are the evidence. They are small.

## 2.33.0 — 2026-12-10

Three asks of 9 Dec. Shyam, with the stress line of his chart: "menu bar for next update". Shyam, pasting the plan-state
card of the Decision panel (PLAN NO PLAN · Execution NOT READY · BUY plan INVALID · SELL plan INVALID): "this never work".
The platform window, 15:36 UTC: platform 5.271 is on its box — "asked by Shyam: draw the macro readings".

### Fixed bugs
- None.

### Changes
- **The stress box is in the top menu bar, short: `STRESS ELEVATED 1/3 · 1 d old`.** The word, the coverage as measured /
  total (the platform's own count), the age of the oldest reading. Hover: SignalMesh's full sentence
  (`ELEVATED (1 of 3 indicators measured) · as of 2026-12-08`), then everything the box said before. It no longer takes
  a line of its own under the chart's toolbar. UNKNOWN still says "not measured"; a failed read still says
  `STRESS: NO ANSWER`. An answer without the count prints the full sentence as before.
- **Macro readings in the Decision panel's "News · macro" card** (`macro_readings.py` macro-box-v1, `MacroReadings.tsx`,
  `/api/terminal/macro-readings`): for DXY, US10Y and VIX one line each, three parts kept apart — the bot's **bias**, the
  **official daily value** and SignalMesh's **own 15m bars** — exactly as the platform sends them (macro-readings-v1).
  The platform's five drawing rules, tested one by one: the parts are never merged into one word; an official value is
  printed as value + unit + "as of <date>" + FRESH / AGING / STALE under the label "FRED daily", never coloured as a
  trend, no arrow; a STALE or NO DATA official prints its state and reason, no number without its date; the bias state
  is printed as it is (STALE has no trend, NO ROW, NEVER POSTED — never neutral, never left out); DISAGREE is printed
  beside the trend in the warning colour. One read of SignalMesh in two minutes. A failed read says
  `MACRO READINGS: NO ANSWER` and shows the snapshot's own bias words under it, as before this release.
- **Short Decision panel, no plan ready: the plan-state card is two lines** — `PLAN NO PLAN` and its `Why`. The planner's
  note, the "Next plan" sentence, the execution line, the engine words and the two idle BUY / SELL cards are behind
  `detail`. With a READY plan nothing is hidden. Nothing was removed from the data.

### Outstanding issues
- **Why that card "never works": it is empty, not broken.** A SignalMesh plan exists only while the brain's latest
  approved signal for the symbol is standing (12 hours); with no such signal it reads NO PLAN every day. "Execution NOT
  READY — gates NOT BUILT" is by design: the terminal places no order. Whether the card should stay at all is Shyam's
  decision; it is only shortened here.
- The macro readings and the stress box are built from the platform's own code (5.271 and 5.270, read on 9 Dec) and
  fixtures in that shape. What they print against the real SignalMesh is owed to the platform after the update.
- The Market Watch row of US10Y still reads RETIRED with no number. The platform offered its official daily value for
  that row ("FRED daily, not a price feed"); not done — the same value is now in the macro readings with its date.
- The memory verdict (2.30.2) and how the updates of 8 and 9 Dec ended are still not witnessed: no Block 2 paste has
  come back since 8 Dec 17:47 UTC.

## 2.32.0 — 2026-12-09

The Stress Monitor box. Shyam's decision of 8 Dec: the platform makes the engine (stress-monitor-v1, platform 5.268,
`GET /api/v1/market/stress` — on the platform's box since 9 Dec, its note of 11:35 UTC), the terminal draws the small box
per instrument. Shyam, 9 Dec: "turn it on but not merge because platform maybe give more update".

### Fixed bugs
- None in this release. (2.31.1 below is carried by the same update.)

### Changes
- **A small box on the chart, in the line under the toolbar: `STRESS ELEVATED (1 of 3 indicators measured) · as of
  2026-12-07 (2 d old)`.** Every word, sentence, coverage, date and indicator is SignalMesh's, untouched (`stress.py`
  stress-box-v1, `StressBox.tsx`); the terminal computes only the age in whole days from the date. The four rules the
  platform wrote, kept and tested one by one:
  a. UNKNOWN is not NORMAL — grey, dashed, with the words "not measured"; never blank, never green.
  b. The coverage is printed with the word — `display` exactly as sent.
  c. The date is printed. Nothing blinks or sounds: it is daily data, not an intraday alarm.
  d. No answer is not a word — a failed call, a 404, a name missing from the answer, or a word this terminal does not
     know reads `STRESS: NO ANSWER`. The last word is not kept once a read has failed; nothing falls back to NORMAL.
- Hover the box: SignalMesh's sentence, the module, the indicator that decided the word (SILVER reads the METALS word,
  which gold's volatility alone can decide), every indicator with its value, rank, date and source, the ones not
  measured and why, and when SignalMesh was read.
- One request to SignalMesh for all instruments, at most once in 5 minutes, a failed one included; none when no terminal
  page is open. `/api/terminal/stress`.
- **A named asset lists only its own indicators** (platform 5.270, read on 9 Dec): GOLD and SILVER each read their own
  word, so SILVER's box does not list gold's volatility. A descriptive reading (the gold / silver ratio) is shown apart
  as "gives no word"; an AGING reading says so beside its date. An older answer without the key lists still reads.
- **Market Watch, short view: `SOURCE UNSTATED` beside a symbol is now `SRC ?`** — Shyam, 9 Dec: "keep this word small
  because make wide market watch". The full words and the reason are the hover text. BRIDGE, FIXTURE and NOT MT5 are as
  they were; the detail view and the chart still print the full word.
- `SMT_STRESS` (`.env`): ON by default by Shyam's word. `false` = no box and SignalMesh is not asked.
- **Display only.** Nothing in the terminal reads the word: not the plans, not the journal, not Telegram.

### Outstanding issues
- **Not seen against the real SignalMesh.** The box is built from the platform's own code (`services/stress_monitor.py`
  at 5.270, read on 9 Dec) and a fixture in that shape with invented values. The first words on the box (GOLD, EURUSD, BTC, US100)
  are owed to the platform after the update, to compare with its page `/stress`.
- The date on the box is the OLDEST reading behind the word (the platform's rule): oil's can be a week old while the
  word is still given. The hover text says so.
- One-minute bars are missing on the platform for 8 Dec 09:53–09:57 UTC (28 series) and 9 Dec 03:25–04:21 UTC until its
  repair (not before 12 Dec). The terminal draws what is stored: a hole stays a hole, nothing is filled or joined.
- The box sits in the line under the toolbar, which a narrow or full-screen chart hides. It is not in the Market Watch.
- The terminal's names are sent as they are (GOLD, US100, BTC …). A name the platform maps to no module reads UNKNOWN.

## 2.31.1 — 2026-12-09

Two things. Shyam, 8 Dec, with a picture of the chart's banner "NO NEW BAR for 11m — SILVER's newest 1-minute bar closed
21:59 UTC" taken at about 22:10 UTC: "please remove this because market close or weekend". And the platform window, the same
evening: "since when do you ask candles about 5 a second; how many requests do you hold in flight to us at once" — the
terminal had no number to answer with, and reading its own code for one found two faults.

### Fixed bugs
- **The NO NEW BAR banner spoke during an instrument's own nightly break.** SignalMesh's market clock knows the week only
  (Friday 22:00 to Sunday 22:00 UTC), so silver's shut hour (22:00–23:00 UTC) read "open" and the banner appeared every
  night. New display rule `usual-break-v1` (`breaks.py`): from the instrument's own stored 15m bars — when this same
  quarter-hour has no bar on each of the last 3 trading days, it is the instrument's USUAL BREAK and the banner is silent.
  One day with a bar there = NOT A BREAK. Fewer than 3 readable days = UNKNOWN, and UNKNOWN silences nothing. The pill and
  the age number beside the chart are unchanged. Known limits, on purpose: a feed that fails at the same quarter-hour three
  trading days running would look like a break; after a clock change the hour is learned three days late.
- **A slow SignalMesh was asked MORE often, not less** (`cache.py`, in the code since the first version). An entry's
  lifetime ran from the moment the read STARTED. An answer that took longer than its own lifetime (1.5 s for the forming
  bar, 5 s and 10 s for the bars under it, 15 s by default) was stored already expired, so the next caller asked again at
  once. It now runs from the moment the answer ARRIVED. Replayed in `test_cache.py`.
- **Several callers of one expired key each asked SignalMesh.** Now one asks and the others take that answer, or that
  error (`shared` in the cache numbers). No caller waits longer than 30 s for another's read, and a thread never waits for
  itself (`wait_timeouts` should stay 0).
- **The login check had the same timing fault** (`auth.py`): a failed check is remembered 5 s, counted from before the
  check — with SignalMesh slow or down it was never remembered, and every request of the browser checked again.

### Changes
- **The terminal counts what it asks of SignalMesh** (`providers/meter.py`): requests a second over the last minute and the
  last five, by route; in flight now and the most there were; answers slower than 5 s; requests with no answer. Read it in
  `/api/terminal/health` → `adapter.upstream_requests`. It measures; it limits nothing.
- `/api/terminal/candles` carries `usual_break` (rule, state, the quarter-hour, days read, days without a bar, why).

### Outstanding issues
- **Whether these faults are what the platform saw on 8 Dec is NOT KNOWN.** They are real and replayed in tests; the box
  has not been measured. After the update, read `adapter.upstream_requests` twice and send the numbers to the platform.
- What the code asks in a steady state, read not measured: the instrument list probes every symbol on 7 timeframes every
  5 minutes, 8 at a time (about 250–280 requests in a burst); the journal recorder reads each watched symbol's 15m bars
  once in 55 s and its 1h and 4h bars once in 290 s; the v18 recorder re-reads its chart bars every 2 minutes. Making the
  5-minute probe rarer would be a changed threshold — it needs Shyam's word and is not done.
- The Stress Monitor box followed in the next release, above.
- Still open from 2.31.0: the memory verdict needs a second reading of the box some hours after the first.

## 2.31.0 — 2026-12-08

Asked by Shyam on 8 Dec: "i want more message even 15m Smart Money special gold, silver" · "this Smart money should understand
day top, bottom, when first move asset when sleep asset so think and write also with trade plan" · "remove extra text - WATCH
ONLY - NOT TRADED, Terminal smc-ob-v1 · a study's plan, performance NOT PROVEN" · "make asset name bold" · "add that information
possible % move" · and, correcting his first "asset sleep no need send message": "system should trade all time similar like v18
but … when small TP or when big TP, not should sleep".

### Fixed bugs
- Two test fixtures named the NRTR EAs' account "DEMO account". That account is live, so the word is removed. The Terminal's own code never wrote it: on the screen a sender's name is printed as SignalMesh sends it.

### Changes

Telegram, rule `telegram-notice-v2` (`telegram.py`). What is sent and when is unchanged except where said.

- **The message is shorter and the asset name is bold.** The first line `WATCH ONLY - NOT TRADED` and the last line
  `Terminal … · a study's plan, performance NOT PROVEN` are gone, by Shyam's decision for his own chat. The facts are
  unchanged: a message is a notice about a paper record, never a trade, and no plan here is proven.
- **Percent on every level**: SL, TP1 and TP2 carry their distance from the entry (from the middle of a zone) in percent.
- **A DAY line** from the terminal's own daily forecast (`daily-forecast-v1`, the ADR top / bottom study): the day's state
  in that study's own words — `FRESH (quiet)`, `MOVING UP`, `MOVING DOWN`, `NEAR FULL`, `DONE - sleep` — how much of a
  normal day's range is used, and the room left to the day's forecast top (a BUY) or bottom (a SELL) in percent.
- **An AIM line**: `TP2 (big)` when the plan goes with a moving day; `TP1 (small)` when the day is quiet, late, full, or
  the plan goes against the day's move; plus `TP1 is beyond the day top / bottom` when it is. WORDS ONLY — the plan's
  entry, SL and targets are the strategy's own and are not changed.
- **A quiet asset still gets its message.** Nothing is held back because an asset "sleeps"; the line says so instead.
- **GOLD and SILVER also send the Smart Money plan on 15m** (`SMT_TELEGRAM_JOURNAL_SYMBOL_TIMEFRAMES`, default
  `smc-ob:GOLD:15m,smc-ob:SILVER:15m`: timeframes added for named instruments). Every other instrument: 1h, as before.
- When the daily forecast cannot be read the line says `Day: NOT AVAILABLE` and there is no AIM line. The message is
  still sent.
- `/api/terminal/system` → Telegram status: `journal_symbol_timeframes`, `format`, `day_context`; `head` is gone.

The Decision panel, asked the same day: "lot extra message … better remove extra message because terminal is show and faster …
what expire should not show here".

- **The Decision panel is SHORT by default.** Every trade card keeps: side, price now, ENTRY, STOP LOSS, TAKE PROFIT 1 and 2
  with their distances, and the one line "What to do". Hidden in short: the "if it goes wrong / right" sentences, the
  repeated "detailed rows", and all but the first line of the NOT PROVEN box (the words NOT PROVEN stay visible).
- **A `detail` button** at the top of the panel brings every sentence and row back. The choice is remembered in the browser.
- **Finished and expired ideas are left out in short.** A v18 fire that is finished or too old is not drawn; one line says
  how many are not shown and of which kind. An expired plan in the plan card reads `NO CURRENT PLAN`. Nothing is deleted:
  `detail` shows them, and the Forecast Journal keeps every row.

### Outstanding issues

- **The AIM line is the terminal's own wording, not a tested rule.** Whether "with the day's move → TP2" pays has never
  been measured. It reads the day's state at the moment the message is written.
- **The spread is not in the data**, so the message cannot say when a small target is about the size of the spread. The
  percent beside each level is there to be judged by eye.
- Not one v2 message has reached a real chat. Telegram's HTML mode is new here: tested against the request body, not
  against Telegram itself. `scripts/telegram_test.sh` proves the bold line on the box.
- More messages: 15m for GOLD and SILVER adds to the daily count. ZigZag still sends on 15m, 1h and 4h.
- The short panel hides by style, on the Decision panel only. The same cards in the chart's study tables, the Limit
  Checklist and Ask AI are unchanged. A pending idea ("Do nothing. Not yet: waiting to be approved") is NOT hidden: it is
  not finished. The desk lanes' paper plans are not hidden either.
- The short panel was checked in a browser on test data only; on the box it shows after a hard refresh.

## 2.30.2 — 2026-12-08

The terminal's own memory leak, found and measured on the box by the platform window (note of 8 Dec, 14:30 and 14:55 UTC),
and three smaller things from the same note. Asked through Shyam.

### Fixed bugs

- **The terminal's process grew about 0.35 GiB an hour until it was killed** (3.0 GiB on 7 Dec, 4.5 GiB on 8 Dec; the same
  slope before and after each restart). Cause, read in the code and replayed in a test: the cache (`cache.py`) stopped
  SERVING an expired entry but never REMOVED it, and five kinds of entry carry the newest bar's time in their key
  (`smc:`, `studies:`, `swing:`, `zigzag:`, `strategies:`), so every closed bar made keys that were never asked for again
  and never left. Measured here on test data: about 490 KiB for one symbol and timeframe at each closed bar. In service
  since those keys were introduced; not seen in testing because no test ran for hours.
- **A stale chart did not say so in words.** During the platform's outage of 8 Dec (the MT5 terminal that feeds SignalMesh
  lost its broker for 20 and for 106 minutes) the chart showed a small pill and "closed 1.5h ago", nothing more.
- **An old, finished idea stood first in the trading panel and read as "now".** For SILVER the v18 card showed a SMART
  SCALP of 1 Dec — BACKFILL, finished, 6.7 days old — with "Do nothing" inside the card but nothing above it.

### Changes

- `cache.py`: an expired entry is removed (on a write, at most every 5 seconds). A ceiling of 4,000 entries drops the
  entries nearest their end if the store is ever full of live ones — the box held about 700; reaching the ceiling is a
  fault to read, counted in `cap_removed`. Replay test: one new key a minute for a week — the old cache ends with
  10,080 entries, the new one never holds more than 11.
- `GET /api/terminal/health` and `/system` → `adapter.cache` adds `live`, `expired_removed`, `cap_removed`, `max_entries`;
  new `adapter.memory` = the process's own `rss_mib` and `peak_rss_mib` read from the kernel (`NOT AVAILABLE`, never a
  number, where it cannot be read). The fix is judged by these two read hours apart: flat `entries` and flat memory.
- `docker-compose.yml`: `mem_limit: 2g` for the terminal's container. Until now it had none, so a leak here was paid by
  the whole box. At 2 GiB Docker stops and restarts this container alone.
- **NO NEW BAR on the chart** (`staleness.ts`): an amber line across the chart, in words, when the instrument's newest
  1-minute bar closed more than 10 minutes ago, or the chart's own newest bar closed more than two of its bars ago
  (never under 10 minutes) — unless SignalMesh's market clock says the market is closed. It states the fact and the
  bar's time; it names no cause.
- **NO CURRENT IDEA** above the v18 card's fires when every fire shown is finished or too old.

### Outstanding issues

- **Whether the cache was the whole leak is NOT KNOWN until it is measured on the box.** Read `adapter.cache.entries` and
  `adapter.memory.rss_mib` twice, hours apart. Flat entries and flat memory = fixed. Flat entries and rising memory =
  another store grows too (the recorder's series, the notifier, the journal reads) and the search goes on.
- Memory already taken may not be given back to the system by Python at once: after the update the number should
  level off, not necessarily fall.
- 2 GiB, 4,000 entries, 10 minutes and two bars are numbers chosen here, not measured ones. They are Shyam's to change.
- NO NEW BAR has been seen on built values only (unit tests); a real outage has not been watched with it. A thin
  instrument with no trade for ten minutes on an open market will show the line too — that is the fact, said plainly.
- A cached answer is still keyed by the newest bar's time and lives up to 10 minutes: a bar that SignalMesh rewrites
  under the same bar time (as it did after the outage) can be shown in its old form for that long, then not again.
- From the same note, answered not built: whether SILVER's newest idea is truly the newest (the recorder's counts grew
  from 45 to 51 LIVE between 6 and 8 Dec, so it has not stopped; the read-only block prints SILVER's newest fires).

## 2.30.1 — 2026-12-07

Found on the box paste after the 2.30.0 update (7 Dec, about 12:05 UTC). No change to the terminal itself: one script.

### Fixed bugs

- **The acceptance step could fail without saying why.** `scripts/acceptance.sh` passed the checker's output straight
  through a filter that keeps only FAIL / NOTE / totals lines. When the checker STOPPED EARLY (an exception, a timeout)
  the step failed and the reason was filtered away. Seen on the box: the 2.29.1 update ended "these steps reported a
  failure: acceptance" and its log holds not one FAIL line and no totals line. What stopped it that day is lost with
  the filtered lines and is NOT KNOWN; the same step passed at 2.30.0 (4,426 checks, 0 FAIL, four gates PASS).

### Changes

- `scripts/acceptance.sh` keeps the whole output, prints the same filtered lines as before, and treats a run as
  complete only when its totals line (`N checks, M FAIL`) was printed. Without it: one line
  `FAIL acceptance STOPPED EARLY (exit N)` and the checker's last 15 lines, so the reason is in the update log.
  Tested with a stand-in for the container on three cases: all pass, one FAIL, stopped early.

### Outstanding issues

- **The 2.30.0 update on the box ended "these steps reported a failure: screenshots / chart checks"** (the log's end
  shows a Node.js crash line; the error text above it was not pasted). The same script passes here on test data at
  2.30.0 and 2.30.1 (31 screenshots, every UI line PASS), and passed on the box at 2.29.1 forty-five minutes earlier.
  The cause is NOT KNOWN: a fault that only real data shows, or the page being slow while the new recorder was filling
  its first rows. The terminal runs; acceptance passed (4,426 checks, 0 FAIL). The next update runs the step again.
- Not run on the box. The checker's last lines are code lines and error text; the key travels in a request header and
  is not part of them.
- **`smc-ob-v1`, first real read (7 Dec, 2.30.0 on the box):** 31 symbols have a plan; 233 BACKFILL rows and 2 LIVE.
  Nothing can be said about results. Some 15m plans are smaller than a normal spread (entry to SL of about two pips on
  an FX cross): the rule has no smallest size. Not changed — a size condition is a new rule and a new version.
- **A plan found late is not sent.** The first LIVE 1h Smart Money plan was recorded about 50 minutes after its bar
  closed (the update was running) and Telegram counted one fire as too old. That is the 30-minute rule working; which
  fire it was has not been witnessed.

## 2.30.0 — 2026-12-07

Asked by Shyam on 6 and 7 Dec: "One Smart Money switch also send telegram message" · "15m and 1h: display SL, TP, entry and
message 1H only … I entry only 1H" · of the long paragraphs under Pattern studies in the Indicators list: "remove this and
write method, look how other indicators wrote and show. Save space for indicator list".

### Changes

- **One Smart Money switch.** Indicators list → Smart Money → `Smart Money — all parts + plan (entry, SL, TP)`. One tick
  turns on S/R, FVG, liquidity, CHoCH, order blocks, BOS and the Smart Money plan below; one tick turns all seven off. The
  box shows a dash when only some are on. Inducement keeps its own switch in the SMC bar. Each part keeps its own switch.
- **Strategy 5 — Smart Money order block (BOS pullback)**, method `smc-ob-v1`, journal module `smc-ob` (`strategies.py`).
  A plan with entry, SL and TP, drawn and recorded like the other four strategies, on **15m and 1h**. The rule, exactly:
  - swings are the Smart Money study's external swings (strength 5);
  - a bar CLOSES beyond the newest unbroken swing AND the break before it went the same way (a BOS, with the structure).
    A CHoCH — the first break against the structure — makes no plan;
  - **entry: a LIMIT zone = the order block**, low to high: the last opposite candle within 10 bars before the origin of
    the leg that broke the swing. A block that already gave a plan gives no second one;
  - **SL = the block's far edge, 0.5 ATR(14) beyond it**;
  - **TP1 = the broken swing level**; **TP2 = 127.2% of the leg, measured from its origin**;
  - no plan when TP1 is less than 1R away from the middle of the zone;
  - the plan lives 60 bars; everything is read from the 300 closed bars before the break only, so the same bar gives the
    same plan whatever window is loaded (audited: prefixes and sliding 500-bar windows, 0 disagreements on built series).
- **Telegram: Smart Money sends on 1h only.** `SMT_TELEGRAM_JOURNAL_MODULES` now defaults to `zigzag-pullback,smc-ob`;
  the new `SMT_TELEGRAM_JOURNAL_TIMEFRAMES` (default `smc-ob:1h`) limits a module to the timeframes named. The 15m plan
  is drawn and recorded, not sent. A typo in that setting narrows (sends nothing for that module), never widens. The
  line reads `Smart Money · BUY LIMIT at the order block`, under `WATCH ONLY - NOT TRADED` as every line does.
  ZigZag is not changed: it still sends on 15m, 1h and 4h.
- **Indicators list shorter.** Under Pattern studies the list now holds the study names, `finished plans too (faded)` and
  `ⓘ method`. The paragraphs that stood there (plan-line colours, "valid only", what the studies are) moved into the
  `ⓘ method` window, first block "On the chart" — the same place the other indicators keep their method. No sentence was
  dropped. The Smart Money switch's note is in its hover text.
- `/api/terminal/system` → Telegram status carries `journal_timeframes`. `scripts/verify_parity.py` (the box's acceptance)
  knows the new module.

### Outstanding issues

NOT TESTED / not known — read before trusting a Smart Money plan.

- **`smc-ob-v1` has not seen one real bar.** Tested on built series and the fixture only. How many plans it makes on the
  box, and whether they look like what a trader calls an order-block entry, is for the first real read.
- **Performance NOT PROVEN.** No result exists. One week is under 20 finished plans per symbol for a 1h rule — luck by
  the Evidence Law (n<20 luck, about 100 to judge). A week shows whether the recorder works, not which strategy wins.
- **Every number in the rule is the Terminal's own choice, not a measured and not a published one**: 10 bars, 0.5 ATR,
  127.2%, 1R, 60 bars, 300 bars. They are Shyam's to change — a change is a NEW version (`smc-ob-v2`), never an edit.
- **Not conditions of the rule**: FVG, liquidity sweep and inducement are drawn by the Smart Money studies but the plan
  does not ask for them. The block is not required to be untouched between its candle and the break. This BOS is the
  Smart Money study's, not the v18 indicator's.
- **Whether the box's `.env` sets `SMT_TELEGRAM_JOURNAL_MODULES` itself is not known.** If it does, the new default does
  not apply and Smart Money sends nothing until `smc-ob` is added there. The read-only block after the update prints it.
- **The 2.29.1 update on the box ended with "acceptance" reported as failed; the FAIL lines have not been seen**, so the
  cause is not known. The box runs 2.29.1 (witnessed).
- **gap-v2 on real bars (first read, 7 Dec): no coloured FX tag any more, but the opening spread is still in the
  numbers** — far more "gap down" than "gap up" across instruments, and several FX pairs "filled" just after the first
  hour. Four bars was one bar short at this week's open. Nothing was changed: the two numbers are Shyam's, and the exact
  answer needs the per-bar spread asked of the platform. The gap plan (`gap-fill-v1`) still waits.

## 2.29.1 — 2026-12-06

A correction of 2.29.0's gap rule, found on the first read of real bars (Shyam's paste after the update, about 22:55 UTC).
Shyam, the same evening: "please do not make any false and error code".

### Fixed bugs

What was false in 2.29.0. `gap-v1` compared the open of the broker day's first 15m bar with the close before it. On real bars, at the week's open:

- **every FX pair read GAP DOWN at once**, pairs with opposite legs included, and most altcoins too. Markets do not do
  that; a spread does. The stored bars are BID prices: when the spread is wide (the week's first minutes, the daily
  rollover) the bid alone sits lower than the last close, and gap-v1 called it a gap. The `▼ gap` tags were not market gaps.
- **a day boundary is not an open.** Crypto trades through the broker's midnight, and for a share the boundary can fall
  inside the session — gap-v1 read a "day open" where there was none.

Tested before 2.29.0 only on built series and the fixture, which have no spread and no rollover. The release note said so
under NOT TESTED; the tag was on his screen all the same.

### Changes

Rule `gap-v2` (`gaps.py`); the same two routes, the same switch, the same place on the screen.

- **A gap needs a BREAK in trading**: 45 minutes or more with no 15m bar. The open is the first closed bar after the break;
  the prior close is the close of the last bar before it. A market that trades without a break reads **NO BREAK** and has
  no gap: crypto, and FX from the week's open to its close. No day boundary and no daily bar is used any more, so no
  broker clock is assumed.
- **NOT CONFIRMED for the first hour** (four closed 15m bars after the open). In that hour the watch tag is grey with a
  question mark — `▼ gap? 0.05%` — and the chart line is grey: `GAP DOWN? … · not confirmed (2 of 4 bars)`.
- **A gap that fills inside that first hour is never confirmed.** It gets no tag on the Market Watch; in the indicator's
  table it reads `FILLED … · in the first hour — never confirmed`. This is what a wide opening spread on bid bars looks like.
- **Coloured only when confirmed**: four bars closed and price has not traded back to the prior close (`▲ gap 0.33%`
  green / `▼ gap 0.33%` red), or filled later than the first hour (grey `▲ gap filled`).
- A gap is "current" while its open is less than a day old; the indicator lists the newest 12 opens the stored bars hold.
- The answer carries `confirmed`, `bars_since_open`, `confirm_bars`, `filled_early`; `first_bar_late`, `day_start_utc`,
  `boundary_from_utc`, `bars_today` are gone with the day boundary. `GET /api/terminal/gaps` no longer reads daily bars.

### Not changed

Everything else of 2.29.0. No request to SignalMesh changed. Nothing is recorded; a gap is still a fact about the open,
not a signal and not a direction.

### Outstanding issues

NOT TESTED / not known — read before trusting a tag.

- **gap-v2 on real bars: not seen.** Tested on built series (weekend gap, the first hour, a fill inside the first hour, a
  later fill, flat, no break, one / two / three missing bars, too few bars, 20 sessions) and the fixture. The first read on
  the box is the read-only block that goes with this release.
- **The spread itself is still not known.** The bars carry none. A confirmed gap of a few points can still be part spread
  when a spread stays wide for more than an hour (thin markets). Exact needs the bar's spread from SignalMesh — asked of
  the platform window (`MESSAGE_TO_PLATFORM_2026-12-06_B.md` §4).
- **One hour and 45 minutes are chosen numbers, not measured ones.** How long this broker's opening spread lasts per
  instrument has not been measured.
- **Metals, indices and oil have a daily break of about an hour**, so they get a gap read every day at the rollover; it
  starts NOT CONFIRMED like any other. Whether those daily reads are useful or noise is for the real read to show.

## 2.29.0 — 2026-12-06

Asked by Shyam on 6 Dec, after 2.28.0 merged: "show somewhere gap up or gap down" · "you have approval set env for telegram
message send" · "try to make terminal faster" · "news not update actual" · "all answers you have so update".

### Changes

- **GAP UP / GAP DOWN on the Market Watch** (`gaps.py`, rule `gap-v1`, `GET /api/terminal/gaps`). Under a symbol's change:
  `▲ gap 0.33%` or `▼ gap 0.33%` when TODAY opened away from the close before it; grey `▲ gap filled` once price has traded
  back to that close. The tag adds no width to the row (checked in a browser: the Plan column ends where it ended without the tag). Hover the change cell for the sentence: both prices, both bar times in UTC, the length of the break,
  the size in a normal 15m bar's range, and OPEN (how far from the prior close) or FILLED (when).
  - The day's open = the open of the day's first closed 15m bar; the prior close = the close of the last closed 15m bar
    before that day. One series, closed bars only.
  - The day boundary is the BROKER's, read from the newest closed daily bar. It is never assumed to be UTC midnight; with no
    daily bar, or one more than 5 days older than the 15m bars, the answer is NOT AVAILABLE.
  - Under 0.25 of a normal 15m bar's range it is FLAT and prints no tag. A gap of a day that is over prints no tag either.
    No tag therefore means flat, not today's, or not known — the hover text says which.
  - A fact about what price HAS done at the open. Not a signal, not a direction, an input to nothing; nothing is recorded.
- **Gap up / gap down as a chart indicator** (Shyam, later the same evening: "one more indicator same as other for gap up
  and down"). Indicators menu → Gaps. It draws every gap of the days the stored 15m bars hold (about five), on any chart
  timeframe: a dashed line at the PRIOR CLOSE — the level that fills the gap, green for a gap up, red for a gap down — a
  thin grey line at the open, and a short bar joining the two. An OPEN gap runs to the right edge. A FILLED gap leaves the
  chart, as every finished plan does since 2.28.0 ("finished plans too" keeps it, faded, ending at the bar that filled it),
  and stays in the table under the chart with the time it was filled. A gap can be filled days later: FILLED is looked for
  on every closed bar since the open. `GET /api/terminal/gaps/history?symbol=`. Not recorded, not journalled: it is a fact
  about the open, with no entry, stop or target, and nothing to score.
- **Telegram: the two values can be copied on the box without being typed or shown** (`scripts/telegram_env.sh`). It copies a
  bot token and a chat id from another `.env` on the same box into the terminal's own. It prints counts and "set / empty /
  absent", never a value; stops with nothing changed unless each key stands in the source exactly once with the right shape;
  stops if the terminal already holds a different value (`--replace`); copies `.env` to `.env.bak-telegram-<UTC time>` first;
  then recreates the container and sends ONE `TEST - NOT A SIGNAL` line. `--check` only reads. `.env.*` is now git-ignored.
- **Faster, with no number changed.**
  - The script and style files under `/assets/` (about 650 KB; their names carry a hash of their content) were sent with
    `no-store` and downloaded again on every page load. They are now kept by the browser. `index.html` and every data
    answer stay `no-store`, so a new release is still picked up at the next load.
  - Answers over 1 KB are gzip-compressed for a browser that asks: 1000 candles go from about 200 KB to about 40 KB, every
    poll. The bytes after decompression are the same.
  - `scripts/speed.sh` times the fifteen routes the screen polls (first read, then two cached reads, size and compressed
    size), read-only, from inside the container — so the next speed change is made on a measured route, not a guess.
- **`scripts/v18_parity.py` pairs by the sender's id AND the symbol** (`scripts/parity.sh` runs it on the box). It reads
  `?door=brain&system=v18` and keeps only rows SignalMesh names `TradingView Pine v18` (it prints which rule kept them; on an
  older SignalMesh: `system v18` without `SC-` ids, marked weaker). An id is never paired across symbols; a pair found by
  time instead of id says both ids. Before this the id alone decided, over every sender's rows: those counts were not usable.

### News "Actual" — nothing changed here, and why

The terminal prints the calendar's `actual` as SignalMesh sends it and never fills one in. The feed behind it has carried no
actual (SignalMesh's own count on the box, 2 Dec: 202 released events, 0 with an actual). The terminal already shows a second
source beside it when SignalMesh sends one (`mt5_actual`, `official_actual`). The source that would carry actuals — the MT5
calendar export — is the platform's and, by its record of 3 Dec, was built but not compiled or run on the Windows box. That is
written to the platform window (`docs/MESSAGE_TO_PLATFORM_2026-12-06_B.md`). An event that has not happened yet (the one
Shyam pasted was three hours ahead) has no actual anywhere: its dash is right.

### Not changed

No study, no engine, no recorder, no stored row. The Telegram sender itself (what is sent, when, to whom) is 2.28.0's.

### NOT TESTED

- **Telegram to a real chat: still not one line from this window.** `telegram_env.sh` was run on made-up values without
  docker (the guard, the backup, the silence); its restart and test-line steps run on the box for the first time.
- **The gap lines on a real gap**: the fixture market has none. The drawing was rendered once in a browser on made-up rows
  placed on the fixture's bars and looked at (open gap to the right edge, filled gap faded, table, watch tags); the repeatable
  check covers the watch tags on made-up rows and that the chart draws exactly the rows the adapter lists (none, on the fixture).
- **gap-v1 on real bars**: tested on built series (weekend gap, fill, flat, late first bar, 24/7 market, wrong boundary) and
  the fixture. Whether the broker's first 15m bar of a day is the true open is not knowable from stored bars — the answer
  says the bar time and the break. On the two days a year the broker's clock changes, the boundary is an hour off that day.
- **Speed on the box**: measured here on the fixture only. Whether the proxy in front already compressed or cached is not
  known; `scripts/speed.sh` after the update is the first real measurement.
- **The parity script against real Pine rows**: its pairing is unit-tested; it has not been run on the box.

## 2.28.0 — 2026-12-06

### Changes

- **Market watch is short** (Shyam: "too much text … need short"). A row is one line — bias mark, symbol, price, change,
  plan and side. A price that is not live is grey and carries one short word under it (`CLOSED · opens 5h 31m`, `QUIET`,
  `STALE 42m`, `NO NEW BARS`, `FEED STALE` …): never a bare number. Every sentence the old row printed is the hover text
  of its cell, and the `detail` button in the title brings the old rows back (remembered in the browser).
- **A study's plan leaves the chart when it is over** (Shyam: "show until valid, if not valid then disappear"). Target,
  stop, expired, invalidated, entry already passed: no faded lines and no small result mark any more. Nothing is deleted —
  every finished plan stays in the study's table and in the Forecast Journal, losers like winners. The indicators menu
  has "finished plans too (faded)" for the old picture.
- **Telegram notices from the Terminal** (Shyam: "telegram message from V18 indicator and zigzag buy sell"). One line
  for a NEW, LIVE v18.12 PULLBACK / SMART SCALP fire and for a ZigZag BUY / SELL LIMIT plan, starting
  `WATCH ONLY - NOT TRADED`. **OFF until the box's `.env` holds a bot token and a chat id.** Not sent on a real
  Telegram chat from this window: NOT TESTED against Telegram itself.

**Market watch — short view (display only)**

- `web/src/components/MarketWatch.tsx`: SHORT is the default; `detail` (button `watch-density`, `localStorage smt.watch.detail`)
  renders the 2.27.0 row unchanged. `shortState(row)` picks the one word: the terminal's `feed_state` first (MARKET CLOSED →
  `CLOSED · opens <reopens_in>`, MARKET QUIET → `QUIET`, NO NEW BARS, RETIRED: grey; any other word that is not LIVE: red),
  else SignalMesh's freshness word with the bar's age when it is not LIVE / FRESH. Live and fresh = no word.
- Bias: ▲ bullish, ▼ bearish, – neutral, **? when it is not known** (UNKNOWN is not a direction). A source that is not the
  MT5 reporter is named beside the symbol (BRIDGE / NOT MT5 / FIXTURE / SOURCE UNSTATED); the MT5 reporter is the hover text.
- The plan reason (2.27.0) is the Plan cell's hover text in SHORT, written out in DETAIL, and still printed as "Why" on
  the symbol page. No adapter change, no key added or removed.
- Tests: `web/src/__tests__/marketWatchShort.test.tsx` (5); `planStateReason.test.tsx` now reads the DETAIL view.

**Valid only — finished plans leave the chart (display only)**

- `web/src/patterns.ts`: `buildPatternShapes(on, data, { finished })`. The chart passes `finished: false` unless the menu box
  `st-finished` is ticked (`localStorage smt.studies.finished`). With it off: Fibonacci plan result marks, a plan whose entry
  had passed, an INVALIDATED Fibonacci set, a finished Wolfe wave, finished swing-setup marks, finished ZigZag plan marks and
  finished marks of the four strategies are not drawn. Open plans, the ZigZag line and pivots, Elliott, anchored VWAP and the
  volume profile are drawn exactly as before (a test compares shape for shape).
- The function's own default is the old picture, so every existing test is unchanged. The recorder, the journal and every
  study's rules are untouched: a plan is over by the adapter's own `done`, never by a rule of the screen.
- Tests: `web/src/__tests__/validOnly.test.tsx` (14).
- NOT COVERED: the SMC overlays and the v18 indicator's own drawings have no "plan is over" state and are unchanged.

**Telegram notices (telegram-notice-v1)**

- New module `adapter/signalmesh_terminal/telegram.py`. The two recorders tell it about a row they have just written for the
  FIRST time (`on_new` callbacks in `recorder.run_once` and `v18/service.record_pass`); a listener's failure is logged and
  never changes a pass. `v18/`, `journal.py` and `brokers/` still hold no network code (their tests are unchanged).
- **Sent:** v18 PULLBACK and SMART_SCALP of ONE population (`SMT_TELEGRAM_V18_POPULATION`, default `v18.12`; v18.13 fires on
  the same bars, so two populations would be two messages for one fire) and Forecast Journal modules named in
  `SMT_TELEGRAM_JOURNAL_MODULES` (default `zigzag-pullback`).
- **Never sent:** BACKFILL; a fire whose bar closed more than one bar of its timeframe ago, or more than 30 minutes ago
  (counted TOO_OLD — a stale signal is not a current opportunity); a row the store already held (a restart cannot send a
  fire twice); more than 50 waiting lines (counted, never flooded).
- **One line per fire:** the key is sender + population / module + signal id + symbol + timeframe. One Pine id on two symbols
  is two lines; the same fire twice is one.
- **The line:** `WATCH ONLY - NOT TRADED` · what fired · symbol, timeframe, grade, RR · Entry / SL · TP1 / TP2 (the fire's own
  values, reformatted, never recalculated) · `bar closed HH:MM UTC · sent N min after` · the id and the engine.
- **DELIVERED = Telegram answered ok with a message id.** Anything else is FAILED with Telegram's reason; a wrong token or
  chat (400 / 401 / 403 / 404) is not repeated, a network fault is retried twice inside the fire's window.
- **Secrets:** `SMT_TELEGRAM_BOT_TOKEN` and `SMT_TELEGRAM_CHAT_ID` live in the box's `.env` only. Neither is logged, returned
  by a route, or left in an error text (scrubbed; a test feeds both through an exception). `urllib` is used on purpose: it
  writes no request line to a log.
- **Seen on screen:** Toolbox → System Health → Telegram (state, what is switched on, delivered / failed / too old, the
  newest lines with Telegram's message id), from `GET /api/terminal/system` → `telegram`. Counts restart with the adapter.
- **Prove it on the box:** `scripts/telegram_test.sh` sends one line that says `TEST - NOT A SIGNAL` and prints Telegram's verdict.
- The v18 screens said "nothing is sent"; they now say "no order is sent" and name the Telegram line.
- Tests: `adapter/tests/test_telegram.py` (19).

### Outstanding issues

- Not one line has been sent to a real Telegram chat from this window. Whether the terminal's container can reach
  `api.telegram.org` on the box is NOT KNOWN until `scripts/telegram_test.sh` is run there.
- A line that could not be delivered inside its window is dropped and counted; it is not kept across a restart of the adapter.
- The Terminal's v18 port is not proven equal to TradingView (`scripts/v18_parity.py`): a line can come for a fire the Pine
  did not send, and the Pine can fire where the port does not. The line says "V18 indicator … Terminal v18.12" for that reason.
- ZigZag's record is small; its line says "performance NOT PROVEN".
- Platform notes of 6 Dec still open on this side (none built here): `?door=brain` in place of `?system=v18`
  (`routes.py` `_v18_accounts`), the brain's last three rows under PLAN WAIT, the two-entry scoring of recorded fires,
  and three joins by signal id alone (see `docs/MESSAGE_TO_PLATFORM_2026-12-06.md`).

## 2.27.0 — 2026-12-03

### Changes

- **The Plan column says why.** The adapter used to show the engine's `NO TRADE` as INVALIDATED, so "no plan was
  ever possible" and "a plan's stop was touched" looked the same. With platform 5.252 the pill reads NO PLAN or
  REJECTED with a short reason; INVALIDATED is kept for a touched stop. On an older platform nothing changes.
- **A plan the price has already passed says so** instead of "wait for the price to come down".

**Fragment — Plan column says what it means (3 Dec 2026)**

Cause: the adapter's `SUMMARY` maps the engine's `NO TRADE` to the word INVALIDATED (normalize.py). For symbols with no bias, a stale or
neutral bias, a rejected brain signal, stale candles or a news window that read as "the plan died". Only a touched stop is invalidated.

Changed (display only):
- adapter: reads the platform's new `decision.plan_state_*` keys (append-only, may be absent on an older platform). New fields on
  MarketWatchRow and DecisionView: `summary_label`, `plan_code`, `plan_reason`, `plan_since` (+ `plan_since_basis`, `next_plan_at`,
  `next_plan_note` on DecisionView). `summary` is UNCHANGED (still the contract Literal; tests pin it). `summary_label` is NO PLAN /
  REJECTED when the engine said NO TRADE with a stated cause that is not a touched stop; otherwise the old word. Without the keys the
  old word stays and `plan_reason` is the engine's own `reason`. The terminal's READY-on-dead-price guard now says why (TERMINAL_GUARD).
- LaneCard carries the platform's `entry_state` (verbatim subset).
- UI: market watch prints the label plus a short reason; the symbol page prints "Why" and "Next plan" under the plan state.
- SimpleTradeCard: new optional `orderType` / `entryState`. If entry_state is PAST, or the order is a LIMIT and the price is already on
  the fill side, the sentence says the price has already passed the entry, a limit would fill at once, not a pullback, do nothing.
  Cards without that information keep every old sentence.

## 2.26.0 — 2026-12-03

### Changes

- **The calendar's Actual from MT5** (needs platform 5.250 and the Windows push tool; until the first push the
  old sentence "not sent by this calendar feed" stays). The MT5 export has NOT been compiled or run yet; how many
  events match is NOT KNOWN.

**MT5 calendar actuals on the economic-events card and table (display only)**

The calendar feed never sends the released Actual. The platform now stores the MT5 terminal's own calendar values
(platform fragment `calendar_actuals.md`: `POST /api/v1/calendar/mt5-actuals`, MQL5 service + push tool) and adds NEW keys to
`GET /api/v1/news/calendar`: per event `mt5_actual`, top level `mt5` (push state) and `mt5_events` (values it could not match
with certainty).

- Adapter (`routes.calendar`): passes `mt5` (dict or None) and `mt5_events` (list of dicts, [] if absent) on; `mt5_actual` rides on the
  event rows already (unknown keys pass through). Malformed keys are dropped. `actual_coverage` is still counted from the FEED's own
  actuals only. Nothing is written, still GET only.
- Screen (`web/src/events.ts`): `figure()` precedence for a missing feed value = MT5 (labelled `(MT5)`, age in the card and the title) ->
  official series figure `(FRED)` -> the old dash and sentence. The feed's own string always wins. MT5's absent value is "—", never zero;
  an MT5 actual for a future event is ignored. Unit PERCENT -> `%`, multiplier THOUSAND/MILLION/BILLION/TRILLION -> K/M/B/T.
- Table: one line when the MT5 push is NEVER / STALE (> 30 min) or rows were held back for an unverified clock; a "From MT5 only"
  section lists MT5 values the platform did not match, under MT5's own event name (24 h back, 7 days ahead).
- Old platform / no MT5 keys: nothing changes; the old sentence "— (not sent by this calendar feed)" stays.
- No version bump here. Tests: `adapter/tests/test_calendar.py` (3 new), `web/src/__tests__/eventMt5.test.tsx` (14).
- NOT DONE: MT5-only values are not drawn as chart marks; the fixture provider carries no MT5 keys, so the e2e run does not
  exercise this path; DATA_CONTRACT.md not edited (this fragment is the text for it).

## 2.25.0 — 2026-12-03

### Changes

- **Known-answer tests for the v18 port** (`adapter/tests/test_v18_known_answers.py`, 22 cases). Each builds a small
  bar series by hand, derives from the quoted Pine lines what must happen on which bar, and only then runs the port:
  pivot confirmation, trend from pivots, CHoCH, BOS, PULLBACK arm and fire, one SMART SCALP BUY with every level, score,
  grade and veto worked by hand, and eight SMART SCALP gates closed one at a time (master switch, session filter, score
  threshold, minimum R:R, grade, chase guard, whitelist, news block), plus the entry trigger, the unknown-chart rule and
  the DXY squelch. **The port passed all of them. Port corrected: none.** This is agreement with the Pine TEXT on
  hand-built series; it is not a parity claim against TradingView.
- **Four Pine properties pinned by test, behaviour unchanged:** the trend is set by the last pivot alone; BOS has no
  trend condition and gates nothing; a PULLBACK can arm and fire on the same bar; `lastChoch` never expires in the v1
  veto while the payload's `choch` forgets after 10 bars.
- **Added key `armed_and_fired_same_bar`** (true / false) in the parsed payload of every v18.12 / v18.13 PULLBACK fire,
  passed through by `GET /api/terminal/v18/latest`. Append-only; the `alert` string is unchanged (golden hashes
  unchanged). The v18 card prints "This signal was armed and fired on the same bar." when it is true.
- **SMC liquidity and S/R say they can change.** Their chart labels end with "can change later"; the SMC toolbar shows
  a sentence while either is on; the method text and `rule` string say it. Previous day / week / session levels are not
  marked (they come from closed bars).
- **Two BOS definitions are told apart.** The SMC study's BOS / CHoCH labels start with "SMC"; the v18 drawing's start
  with "v18" (added at draw time, the engine's text is unchanged); the toolbar says whose definition its buttons are.

### Fixed bugs

- None in the engine. Display only: liquidity and S/R overlays were drawn with no sign that they are regrouped on every
  pass, and two different "BOS" could be on one chart with identical wording.

### Outstanding issues

- Not covered by a known-answer test: SMART SCALP score dominance, same-direction cooldown, max entry distance, zone
  freshness window and the whole SELL side; PULLBACK SELL side, its death paths (expiry, gap-through, trend flip),
  cooldown and hourly cap. Pivot ties were avoided on purpose (TradingView's tie rule is not in the Pine text).
  RSI / ATR / EMA arithmetic is TradingView's built-in, not derived from the script; the series are built so the values
  are obvious by hand.
- Fire rows recorded before this release have no `armed_and_fired_same_bar`; the card says nothing for them. No backfill
  was done.
- Verifying the port against real TradingView fires is still open. Nothing here is evidence of parity.

## 2.24.0 — 2026-12-02

### Changes
- **One simple card wherever a trade idea is shown** (Shyam, 2 Dec: "show ENTRY, STOP LOSS and TAKE PROFIT so simply that a five-year-old understands … nothing false"). What was wrong: every place printed the same three prices its own way — "SL", "TP1", "R:R 0.73 / 1.32", four small numbers in a row — with no word on how far the price is, what is lost, what is won, or what to do; and an expired or unproven idea looked exactly like a fresh, tested one unless the small print was read. Now one component (`web/src/components/SimpleTradeCard.tsx`, one block in `styles.css`) is used in all of them:
  - three big rows, the word always printed and one colour each: **ENTRY** blue, **STOP LOSS** red, **TAKE PROFIT** green ("TAKE PROFIT 1" / "TAKE PROFIT 2" when there are two). Each row: the price, and how far it is from the price now, in price and in percent, "above the price now" / "below the price now". BUY / SELL is a full word on a neutral light chip with an arrow, never one of the three colours;
  - "If it goes wrong you lose: …", "If it goes right you win: …" (entry to stop, entry to target, in price and as a percent of the entry) and "You can win 2.0 times what you risk";
  - one sentence: "Wait for the price to come down to 4,120.50, then buy. Get out at 4,105.00 if it goes wrong. Take your win at 4,150.00."
- **Where it is**: the daily forecast scenario; the Fibonacci plan; Wolfe wave; Elliott count; swing setups; ZigZag pullback; the four strategies (trend pullback, Asia sweep, break and retest, range reversion); the v18 card (each fire of each engine); SignalMesh's latest plan card; SignalMesh's current levels; each desk lane that has a plan; the limit checklist's plan; the AI plan card. A study that lists several plans shows the card for the plan the chart draws (the newest one not finished, else the newest) and keeps its whole table under it. **Every technical row, warning and freshness label that was there is still there**, under the card, headed "THE DETAILED ROWS".
- **Nothing is calculated that a decision uses.** The card reads the levels it is given and changes none; the only arithmetic is subtraction and division of the prices printed on it. No engine, level, gate, status or rounding was touched (the adapter has no change in this release).
  - A level that was not sent reads **"not given"** — nothing is put in its place. The Elliott count sends an invalidation price and two targets but no entry price: its ENTRY row says "not given" and the card says "Do nothing yet. No entry price is given."
  - **The price now** is the header's price — the last closed 1-minute bar of the instrument — and is used only while its own freshness word is LIVE. Otherwise every distance reads **"price now not known"**, never a number. The limit checklist uses its own price and only when it is a fresh 1-minute close.
  - A zone entry (ZigZag, the strategies) is shown as the zone, "4,262.46 to 4,268.96"; no middle price is made up. What is lost and won is then given for both edges of the zone.
  - **Money is never shown**: no idea in the terminal carries a lot size or an account value, and the card says so ("Shown in price, not in money").
  - **"Do nothing."** replaces the instruction whenever the data itself says the idea is over: a study plan the journal's scorer calls expired, invalidated or finished; a study made from a bar that is not LIVE; a v18 fire on a market that is not live, or finished in the journal, or older than the 12 hours a v18 fire lives in the journal (48 bars of 15m, `v18/service.py`); a SignalMesh plan that is STALE, expired, rejected or still pending; SignalMesh levels whose plan state is not READY (the manual ticket's own rule); a limit checklist whose word is not CHECKLIST HOLDS, or a closed market; an AI plan that was refused or is finished. Also when the price now is already on the wrong side of the stop loss, or the prices are not in the right order for the side.
  - An idea entered at its bar's close (swing setup, Wolfe, daily forecast scenario, a v18 SMART SCALP) or one the record calls entered reads "This idea has already started at … Do not jump in late."
  - **"NOT PROVEN"** is printed on the card from what the data carries: a journalled study counts its own LIVE finished rows in the Forecast Journal ("0 finished so far. Under 20 is luck; about 100 are needed to judge" — never the word "proven", whatever the count); a plan the journal does not record says it will never be tested; a v18 fire says the copy has not been checked against TradingView (`parity_proven` false), and v18.13 that no TradingView script runs it; a desk lane says it is a paper plan; the limit checklist says it was never tested against results; the AI plan says it is not validated (SignalMesh's own label).
- `web/e2e/simple-trade-card.mjs` checks the card in a real browser on the fixture adapter and, with `OUT=`, saves the pictures in `docs/screenshots/simple-trade-card-*.png` (LOCAL · TEST FIXTURES in the toolbar — not a market).

### Fixed bugs
- None.

### Outstanding issues
- **SignalMesh's own plan rows carry no proof status**, so the latest plan card and the current levels print no "not proven" sentence — and none that says proven. Everything is DEMO; a status field would have to come from SignalMesh.
- The daily forecast payload has no freshness word of its own; its card uses the header's price as the only witness and says "Do nothing" when that price is not live.
- The AI plan's outcome words WAITING and OPEN are SignalMesh's and are not defined in this repository, so that card gives no instruction from them ("This card cannot say whether the idea has started").
- **Not changed, on purpose**: tables that list many rows (Forecast Journal, Active / Pending Signals, Trade History, positions and orders, the v18.12 | v18.13 fire lists, the Outlook track record), the Pine's own five v18 tables (printed as the engine sends them), the signal information drawer, the manual ticket text (the adapter's), the one-line desk lane candidate of the Pending tab, and the chart's lines — a study's entry line is still white and SignalMesh's take-profit lines still violet (2.20.0, pinned by `e2e/studies.mjs`); only the card uses blue / red / green. Shyam's to decide.
- The card is tall: with several studies on, the report on the chart scrolls. The fold button (▾) is unchanged.
- Not seen on the box, and not seen with production data: only unit tests and the fixture adapter in a local browser.

## 2.23.0 — 2026-12-02

### Changes
- **Official "Actual" figures for US events** (Shyam, 2 Dec: "news come but actual did not update"). With SignalMesh 5.244 a released event can carry `official_actual`: the platform's macro engine's reading of the official series for that exact release (US indicators it tracks only). When the feed sent no actual, the card and the table print it with its source in brackets, for example `165K (FRED)`; the tooltip says it is not the feed's figure and names the series. The feed's own actual, when there is one, always wins and is never marked. The table explains the bracket in one line, only when a row uses it.
- Events of other currencies are unchanged: no official source exists for them here, and the dash still says so.

### Fixed bugs
- **An event mark could sit on top of a v18 table's fold button** and take its click (both layers had the same stacking order; found by the browser test at an hour when a fixture event fell under the pivot table). The v18 tables are now above the marks.
- A v18.13 test asserted a key that the fixture writes only in some hours of the day (the fixture's bars move with the clock). It now accepts both shapes.

### Outstanding issues
- Needs SignalMesh 5.244; against an older platform nothing changes.
- The figure is computed from the series (a month-on-month % from an index), so its last digit can differ from the headline number.
- Not seen on the box yet: whether every US row the engine holds lines up with its calendar row is first shown after the update.

## 2.22.0 — 2026-12-02

### Changes
- **The Fibonacci study shows an entry / SL / TP plan** (Shyam, 2 Dec: "Fib indicators do not show entry, sl, tp"). Rule `fib-plan-v1`, made at the close of the bar that confirms pivot C of an A-B-C, in the direction of the A→B leg: **entry a STOP order at B** (the continuation is confirmed when price trades back through the end of the first leg), **stop loss at C** (the study's own invalidation level — before the fill a close beyond C cancels the plan, after it a touch of C is the stop), **TP1 the 1.0 extension, TP2 the 1.618 extension** — levels the study already drew. The entry must be reached within 60 bars (the ZigZag plan's horizon, imported, not a new number). A plan whose entry price had already traded when C was confirmed is shown faded as "ENTRY ALREADY PASSED — not recorded". Lines use the common scheme (white entry, red stop, green targets) with the "Fib ext" tag; older plans are one faded mark with their outcome; the study table lists the plans with R:R and status. Recorded in the Forecast Journal as its own module `fib-plan` on 15m, 1h and 4h, scored by score-v1. **Unproven: judged only on its own recorded live rows; under 20 is luck, about 100 to judge.** The rule is the lead's reading of the request — Shyam's to change.
  - The plan is built on a window-independent pick: the study's own A-B-C list can differ in its OLDEST pivot between loaded windows (4 of 6,524 sets on seeded series), so a plan is recorded only when its three pivots lie after the list's first entry; 0 disagreements on sliding 500-bar windows. The Fibonacci extension levels themselves are unchanged.
  - Known limit (score-v1's, not changed): a bar that opens entirely beyond B without trading at it does not count as a fill; a real stop order would fill at the gap.
- **The economic-event card says when the calendar feed never sends "Actual".** The adapter counts the released events in a read and how many carry an actual value; when at least five are released and none has one, a released event's Actual reads "— (not sent by this calendar feed)" and the table says so in one line. Otherwise the wording is unchanged; a future event still reads "not yet released". Nothing is filled in from elsewhere.

### Fixed bugs
- None.

### Outstanding issues
- Real "Actual" values need a calendar source that publishes them; the platform's calendar is fed by the bot side's hourly fetch of a weekly public file. Whether that file ever carries an actual is not yet witnessed on the box (the count in SignalMesh's `economic_events` decides).
- `recorded.fib` in the studies payload now reads true (the plan is recorded; the levels remain context only).
- The acceptance script's new fib-plan checks ran here only in the dry run (0 FAIL); the box's `scripts/update.sh --history` is their first run on real candles.

## 2.21.0 — 2026-12-01

### Changes
- **Economic events on the chart, TradingView style** (Shyam, 1 Dec). Round marks just above the time axis at each event's time — the currency's flag, or a count when several share a place — stronger for high impact, dimmed once released, future events included. Hover or tap a mark for a card: date and time (UTC), title, impact as three bars, Actual / Forecast / Prior exactly as the feed's strings, "in 2 h" / "released 3 h ago", and "See all economic events", which opens News & Events. A toolbar switch "events" (on by default) with filters: all impacts / high only, all currencies / this symbol only. News & Events gains the same list as a table (last 24 h, next 7 days). The data is SignalMesh's stored calendar (`/api/v1/news/calendar`, platform 5.236), read through one cached route (180 s). "—" is UNKNOWN, never zero; a calendar that is STALE, EMPTY or UNKNOWN says so and never reads "no events".
- **Brother Sniper v18.13 — the corrected engine, beside the v18.12 port.** The Pine's logic problems (docs/V18.md) are corrected in a NEW version that keeps its own separate record; the v18.12 port is unchanged, byte for byte with no correction switched on (pinned by hashes). Corrections, each switchable alone: the NY trap detector (rebuilt from its intent — it was dead for three reasons, and the literal one-line repair still never fires; it fills a display field and gates nothing); US100 and OIL recognised (US100 fires; OIL stays silent until Oil is switched on, as in the Pine's whitelist); the DXY squelch on the bar's own time; `trend_age` UNKNOWN until an H1 flip is seen (nothing gates on it); the whitelist matches the instrument, not part of a name. The late PULLBACK alert is a DESIGN change and is a separate population, off by default (`v18.13+pb_fill`: the alert goes out when the level arms, as a resting limit that the Pine's own death paths cancel). SMART_SCALP's score and grade are kept on every row and not changed. New journal modules `v1813-pullback` / `v1813-smart-scalp`; the fire record keeps v18.13 in its own table; the collect route's default answer is byte-identical. About 150 ms more per instrument per 15m bar; no extra reads of SignalMesh. **Nothing is sent anywhere.**
- **The v18 fires in the Decision panel, without switching the indicator on** (Shyam, 1 Dec). A card under the plan card shows the newest PULLBACK and SMART SCALP fire the terminal recorded for the symbol on screen — direction, entry, SL, TP1, TP2, R:R, grade, bar time, age, LIVE / BACKFILL, its score — for v18.12 and v18.13 as two labelled blocks, never merged. It says what it is: "Terminal's recalculated Pine fire — not a TradingView alert, not a SignalMesh or council decision, nothing is sent." No button.
- **The road to switching the Pine alerts off is written, not built** (docs/V18.md): parity of the port with TradingView's real fires; v18.13's own live record against v18.12's; only then a sender to the brain's webhook, through the council, with the bot side's agreement and a kill switch; both in parallel before the Pine alerts go off.

### Fixed bugs
- A test added in 2.20.0 counted how many clock-dependent fixture series drew a study and failed at random minutes; it now asserts only what holds at every minute.

### Outstanding issues
- v18.13 is UNPROVEN: its measurements here are on synthetic series and show the mechanism only. It is judged on its own LIVE rows (under 20 is luck, about 100 to judge). The NY trap rule is a reading of intent and is Shyam's to confirm or change.
- A v18.13 fire carries `pine_ver` "18.13" (the logic version; no Pine file has it) with `engine` and `fixes` appended.
- Port vs Pine: on HISTORY the port does not reproduce the Pine's load-time DXY squelch (item 4), so state carried from history can differ from a reloaded TradingView chart; `scripts/v18_parity.py` should expect it.
- Event marks: a future mark is placed by counting bars forward, so beyond a weekend it sits further right until bars arrive (the card says so); flags come from the currency (the feed sends no country) and show as two letters where the system has no flag glyphs; times are UTC only; the chart reads 7 days back and ahead. Not yet seen against the real platform's calendar — the box is the witness.
- "It was more than 70 % at first" cannot be confirmed or refuted from this repository (docs/V18.md says what could).

## 2.20.0 — 2026-12-01

### Changes
- **Entry / SL / TP of every study in one colour scheme** (Shyam, 1 Dec: "same colour combination"). In Wolfe, Swing setups, ZigZag and Strategies 1-4 the entry line is white, the stop loss red, the take profit green — the same in every study; dashed and thinner than SignalMesh's own plan lines, ending at the plan's expiry and labelled "hypothetical". Which study drew a line is said by a small tag at the start of its label, in the study's own colour (the one beside its name in the indicators menu). Elliott's invalidation is red and its targets green; Fibonacci's extension levels are green targets and its close-beyond-C line red.
- **All eleven studies checked, with a repeatable test.** Each study is run through the real studies route on every fixture series, on awkward series (gaps, no tick volume, flat, too short) and on a series built to trigger it; every key the chart reads is checked against what the adapter sends; the same payloads are drawn by the chart code. Result: all eleven compute and draw. Two rule limits are now SAID where they used to read "no setup": Strategy 2 does not apply above 1h bars, and Strategy 4 cannot fire on a market with no 24-hour gap (crypto) because its weekly VWAP anchor is found from that gap.
- **Wolfe wave: measured, and what the measurement says.** It detects and it draws; the trouble is its rules. It needs five consecutive strength-10 pivots, so it is rarely there (no pattern at all in 44 % of sliding 500-bar windows on a seeded 1h market; the box measured 44 of 93), and its entry is ALWAYS exactly 10 bars after point 5 (the pivot-confirmation lag), by when about a third to a half of the move to TP1 is gone. A pattern whose price was already past the target or the stop when point 5 was confirmed is now labelled so on the chart and in the table ("not recorded"), with the lag printed; the Forecast Journal already refused those. **The Wolfe v1 rules are unchanged** (its recorded history stays comparable). A Wolfe v2 was prototyped and NOT built: with the ZigZag line it found five times fewer wedges and its pivots were not window-independent (a repaint). Its recommended design is in `docs/HANDOFF.md`; it needs Shyam's go-ahead and about 100 live rows before it can be judged.
- **Account freshness (Shyam's point 1).** Two separately labelled times everywhere an account is shown: "Reporter's last heartbeat" and "Last balance / equity snapshot from the broker", the second with its source. SignalMesh stores balance, equity and the heartbeat time in one request, so today the snapshot time is the heartbeat time and the screen says exactly that; where SignalMesh sends none it reads "NOT SENT BY SIGNALMESH". "ONLINE" is now "REPORTER HEARTBEAT ONLINE" — a heartbeat inside SignalMesh's window, not a broker connection test.
- **Broker-confirmed versus SignalMesh journal (point 2).** Four kinds, never merged: broker-confirmed open positions, broker-confirmed pending orders, SignalMesh journal positions, SignalMesh journal orders. A broker figure is shown only when SignalMesh's account row carries the broker's own list; otherwise the broker lines read "NOT AVAILABLE — SignalMesh sends no broker-confirmed positions" (never 0). Journal counts and tables sit under "SIGNALMESH JOURNAL · NOT BROKER-CONFIRMED"; Trade History is named as the journal.
- **Macro READY is not execution READY (point 4).** System Health: "Macro engine: READY (analysis data only — not an execution state)" with "Execution: NOT READY — gates NOT BUILT (6 of 6)" directly above it. The decision card's big word is "PLAN READY" under "SignalMesh plan state · not execution readiness", with the execution line in the same card; the planner's own condition pills are labelled as plan conditions, not execution gates.
- **Execution gates pinned NOT BUILT (point 5).** `place()` is unchanged. Sixteen tests pin the refusal, the gate list by name, `can_place` false and the 403 of the place route, so none can flip silently. The gate list is shown in System Health and in the ticket window, with no "passed" rendering.
- **Readiness summary in System Health**, each row computed from a fact and able to improve only when the fact does: Account heartbeat — PARTIAL · Broker position reconciliation — NOT VERIFIED · V18 account connectivity — WARNING / UNKNOWN / HEARTBEAT ONLINE · Execution safety gates — NOT READY · Live trading readiness — NOT READY.
- SignalMesh's new plan status INVALIDATED (platform 5.240: a plan whose stop was touched) is shown as INVALIDATED.

### Fixed bugs
- **The plan-line colours released in 2.19.0 did not work.** The study colour was handed to the painter as a hex string where it expects "r,g,b", so the browser ignored it: every study's entry / SL / TP line was drawn in whatever colour had been painted just before it, and its label text was dark on a dark box. The 2.19.0 test compared the value with itself and could not see it. Found by the all-studies check; a new browser test (`web/e2e/studies.mjs`) reads back what the canvas was really asked to paint.
- The toolbox splitter assumed a 24 px status bar; the status bar can be two lines now and is measured.

### Outstanding issues
- The code names SIX execution gates; Shyam's note says five. All six read NOT BUILT; none was changed. His word on the count is needed.
- For points 1 and 2 to be facts and not labels, SignalMesh would have to send: `account_snapshot_at` on its accounts route, and the broker's own position / order set with the account heartbeat. Listed in `docs/PLATFORM_READ_ROUTES.md`.
- The Signal information window and the Active Signals column still say "Broker execution" for a journal row.
- Wolfe v2 and a Strategy 4 that works on 24/7 markets are new rule versions: not built, each needs approval.
- Nothing in this release was checked on real candles here; on the box `scripts/update.sh --history` is the witness.

## 2.19.0 — 2026-12-01

### Changes
- **Ask AI — the AI chart window, in the terminal** (Shyam, 1 Dec: "this ai page should work in terminal window"). The right panel has two tabs now: **Decision** (unchanged) and **✦ Ask AI**; on a phone it is the new **Ask AI** button in the bottom bar. Three views:
  - **Chat** — type anything about the chart on screen, or press a ready question; the conversation is remembered (New chat starts another). Every answer is labelled **"AI opinion - not a signal"** with the model and the time of the data it read.
  - **Models** — add any model with your own API key from the provider's site (Anthropic, OpenAI, Gemini, DeepSeek, xAI, Groq, Mistral, OpenRouter, or a custom OpenAI-compatible address), test it, switch it on or off, set its calls a day, replace its key, delete it.
  - **Scorecard** — every entry / SL / TP the models gave, scored by SignalMesh on its closed candles, per model, never pooled, with n and the Evidence word in every cell.
- **No picture is sent.** With each question the terminal sends the symbol, the timeframe, the loaded range and the levels drawn on the chart; SignalMesh adds the numbers from its own store (closed candles of this timeframe, 1h and 4h; ATR, structure, validated bias, news), each with its freshness.
- **An entry / SL / TP is an "AI plan - not validated, not a signal"**, shown as a card. When the candles, bias or news are not live, SignalMesh refuses it and the card says REFUSED and why; it is never scored.
- **The terminal holds no key.** The doors are SignalMesh's own (`/ai/*`, platform **5.238**), called on the same origin because the terminal is served at `/terminal/` under SignalMesh; the browser sends the SignalMesh login itself. A key typed in Models goes straight to SignalMesh, which stores it encrypted and never sends it back, not even in part. The adapter is not involved and stays GET-only.
- **Nothing here can trade.** No button places, stages or copies an order; no other part of the terminal reads an answer.
- **Every study draws its entry / SL / TP in its own colour** (Shyam, 1 Dec: "different indicator should show entry, sl, tp with different colour so easy to understand"). Wolfe, Swing setups, ZigZag and Strategies 1-4 each use the colour shown beside their name in the indicators menu and the legend, for all of their plan lines; the line style says which level: entry solid and thicker, TP long dashes, SL dots. Until now all of them were green / red by direction, so two studies on one chart could not be told apart. Strategy 4 gets an orange of its own (it shared the Swing setups' pink). Display only: no level, rule or recorded row changes. SignalMesh's own Entry / SL / TP lines are unchanged.
- Tests: `web/src/__tests__/askAi.test.tsx` (5); plan colours in `strategies.test.tsx` (1).
- **Checked in a real browser before release** (platform 5.238 and this terminal on one address, signed in; the provider's reply simulated, everything else the real code): no model → add one; a wrong key reads "the provider answered HTTP 401", a good key "OK"; the key is nowhere in the page or the browser's storage; a question is answered from 151 lines of chart data; an entry / SL / TP becomes a recorded plan card and a scorecard row; the conversation survives a reload; the phone layout has no sideways scroll. That check found the Models view too wide for the side panel (a table) — it is now one card per model.

### Fixed bugs
- None.

### Outstanding issues
- Needs SignalMesh **5.238** on the box. Before it the panel says "SignalMesh has no AI window yet".
- Opened by SignalMesh to admin and full-access accounts only; a standard account sees SignalMesh's refusal.
- The chart is sent as numbers only; a picture of the chart is not built.

## 2.18.1 — 2026-11-29

### Changes
- None in the terminal itself.

### Fixed bugs
- Acceptance on the box (2.18.0) reported 2 FAIL: `verify_parity.py` keeps its own list of the journal modules allowed to record, and 2.18.0 added `v18-pullback` and `v18-smart-scalp` to the recorder without adding them to that list (the tests and the e2e list were updated; this script was missed). Data and engine were fine: GATE 1 2,410 checks 0 FAIL, engine parity 1,575 checks 0 FAIL, GATE 3 0 FAIL, history check all OK. Both lists now name the two v18 modules.

### Outstanding issues
- Unchanged from 2.18.0. The next-window list is in `docs/V18.md` § "Next window".

## 2.18.0 — 2026-11-28

### Changes
- **Brother Sniper ULTIMATE v18.12 in the chart's indicators menu** (new "Brother Sniper" section, off by default). The TradingView indicator `BrotherSniperULTIMATE_v18_FINAL_v6.pine`, rule for rule, recalculated by the terminal on SignalMesh's closed bars, so it keeps working when TradingView is closed. Method, data and limits: `docs/V18.md`.
- On the chart: the Pine's labels (CHoCH, BOS, liquidity sweeps, inducement, order blocks, scalp, MICRO / SWING, PDH / PDL, weekly, NWOG, ORG, midnight, pivots), its lines and boxes (S/R, FVG, order blocks, liquidity zones, swing box, Smart Scalp entry / SL / TP lines), EMA 20 / 50 and the 50 % midline, trend bar colours, session and premium / discount backgrounds, swing and Smart Scalp triangles.
- **The five tables** — Main dashboard, Structural Brain, Smart Scalp, Manual Monitor, Pivot — where the Pine's position inputs put them, as of the last closed bar. Each can be **folded** to its header or **minimised** into the v18 bar; fold all / open all / hide all; the choice is remembered in the browser. They start folded.
- **Signals recorded like the Pine's alerts**: every closed-bar PULLBACK and SMART_SCALP fire is written once to the terminal's own append-only file with the Pine's alert string, field for field and in the Pine's order (append-only contract). LIVE and BACKFILL are told apart.
- **Collect them**: `GET /api/terminal/v18/signals`. Nothing is pushed anywhere.
- **Automatic performance record** (Shyam: "automatic, every asset with live candles, check performance after a week"): new Forecast Journal modules `v18-pullback` and `v18-smart-scalp` record every fire of every LIVE instrument on 15m and score it from later closed bars; hit rates with sample size in Toolbox → Forecast Journal. The v18 fire record (alert strings, collect route) is on by default too; a failure in it can never stop the journal recorder.
- **Freshness Law in the port**: an instrument whose candles SignalMesh calls STALE, or whose newest bar is more than 2 bars old, records nothing; a macro series that stopped arriving (US10Y, since 2026-08-27) reads N/A instead of its last old value.
- `ⓘ data & parity` on the chart: where every series comes from, its coverage, and every known place the result can differ from TradingView.
- `scripts/v18_parity.py`: compares the terminal's fires with the fires the real Pine sent to SignalMesh, field by field.
- The terminal now writes two files of its own (the forecast journal and the v18 fire record); the read-only test names both and requires both to refuse edits and deletions. `scripts/journal_backup.sh` also copies the v18 file.

### Fixed bugs
- None (new feature).

### Outstanding issues
- **Parity with TradingView is NOT proven yet.** Tested on synthetic and fixture data only. `scripts/v18_parity.py` must run on the box against real fires; under 20 compared fires is luck, about 100 to judge.
- Candles are SignalMesh's MT5 bars, and DXY / US10Y / OIL are SignalMesh's series, not TradingView's — levels and fires can differ at the edge.
- The DXY squelch is evaluated only over the newest 1000 stored 1m DXY bars; older bars read N/A.
- SignalMesh's US10Y has not been fed since 2026-08-27, so the yield part of the macro score reads N/A (the Pine would read TVC:US10Y). The grade can therefore differ from the Pine's on metals, BTC, JPY and indices.
- The first week's journal rows: fires already in the stored bars at the first pass are BACKFILL; judge on LIVE rows only.
- `US100` and `OIL` are not names the Pine recognises: without `SMT_V18_TICKERS` (e.g. `US100=NAS100`) they show UNKNOWN and never fire — the Pine's own rule, but it depends on what the real TradingView chart's ticker is.
- Lot sizes removed on Shyam's instruction (SignalMesh holds them). No payload field changes.
- SignalMesh 5.235 copies the fires with the new read-only collect key (`SMT_V18_COLLECT_KEY`, opens only `GET /api/terminal/v18/signals`). The key must be generated once on the box and written to both `.env` files.
- Independent audit before release (two reviewers, no blocker): warm-up fires never stored; a stopped 1h/4h/1d feed reads N/A (the chart is the second witness); the Pine's dead NY-trap branch copied as dead; reads once per bar close and failed reads remembered; bad `SMT_V18_INPUTS` refused with a reason; `na` written as the Pine writes it. Details in `docs/V18.md`.

## 2.17.0 — 2026-11-28

The four strategies Shyam pasted and approved ("make name and try to make this"), built overnight at his request ("make that 4 then merge"). One release for four, at his request; each is its OWN study with its own method version, journal module and hit rates — never pooled.

### Changes
- **Strategy 1 — `trend-pullback-v1`** (indicators menu "S1 Trend pullback"; journal 1h / 4h): zigzag-v2 leg with the structure + daily EMA50 above (below) EMA200 + a level the leg broke within 0.5 ATR of the 61.8% retracement. BUY / SELL LIMIT just beyond 61.8% (+0.1 ATR buffer), SL = the leg's start ∓ 0.5 ATR, TP1 = the leg's end, TP2 = 127.2%.
- **Strategy 2 — `asia-sweep-v1`** ("S2 Asia sweep"; journal 15m / 1h): Asian range 00:00–06:00 UTC, skipped if wider than 1.2 × daily ATR(14); a 07:00–10:00 UTC bar wicks beyond it by 0.2 ATR and closes back inside; LIMIT at the sweep candle's 50%; SL 0.3 ATR beyond the wick; TP1 = the opposite side of the range; TP2 = previous day high / low (else 2R). One per day.
- **Strategy 3 — `break-retest-v1`** ("S3 Break-retest"; journal 1h / 4h): a swing level touched at least twice, closed through with a body over 60% and RSI 55–72 (28–45 for shorts); LIMIT at the level; SL 1 ATR beyond; TP1 1.5R; TP2 the next swing beyond (else 2.5R).
- **Strategy 4 — `range-revert-v1`** ("S4 Range revert"; journal 1h): 4h ADX(14) under 22; a bar pierces the ∓2 SD band of the weekly anchored VWAP with RSI under 30 (over 70); the next bar closes back inside; entry at that close; SL 0.75 ATR beyond the wick; TP1 = the VWAP; TP2 = the opposite 1 SD band.
- **Window-independent indicators:** ATR, RSI and ADX are simple-mean forms, so a setup never depends on where the loaded bars start (the zigzag-v1 lesson). Every setup uses at most 100 bars of history, fewer than the 150-bar warm-up, so the recorder's sliding window always holds it.
- Each report prints **what differs from the pasted text** (e.g. "demand zone" not modelled, 4h S/R overlap not checked, spread buffer = 0.1 ATR).
- The recorder now reads the same bars with MT5 tick volume (`pattern_studies.bars_from`), so the chart and the journal weight range-revert's VWAP identically.
- Tests: `tests/market.py` — a realistic synthetic market (weekends, UTC sessions, 1h / 4h / 1d aggregated) because the older seeded series have no sessions and no weekends and the strategies never fired on them. Prefix and sliding-window audits: 0 disagreements on every study; `scripts/history_check.py` runs them on recorded Gold / Silver with their 1d / 4h files.

### Outstanding issues
- **score-v1 scores the LEVELS, not the text's order management:** no pending-order expiry (3 / 6 / 2 bars), no "cancel if TP1 trades first", no 50% close with the stop to breakeven. Those need a new score version (score-v2-partial) — never an edit of score-v1.
- Performance of all four: UNKNOWN until 20 finished; judge from about 100 LIVE per symbol / timeframe. The first pass records BACKFILL rows for the loaded bars; never judge from BACKFILL alone.

## 2.16.1 — 2026-11-28

### Changes
- ZigZag is now method `zigzag-v2` (window-independent pivots, append-only pivot log). Same labels, same pullback plan rules, same chart.

### Fixed bugs
- **ZigZag v1 depended on where the loaded bars started — so it could repaint.** Found by the box's recorded-history check after 2.16.0 (`update.sh --history`: FAIL). zigzag-v1 followed legs from the first loaded bar, so two different 500-bar windows of the same instrument could draw different pivots and make different plans; the recorder reads a sliding window, so it could record a plan the chart later no longer showed. A stress run on 96 seeded series found 3 such series; the first test series happened to converge, which is why every check before the box passed. *A check that has only met seeded data proves the seed* — the third time in this repository.
- **zigzag-v2:** a high is a pivot when it is the highest of the 10 bars before it and price then falls 2 x ATR(14) below it before trading above it (a low is the mirror). Each pivot depends only on the bars around it. Plans come from an append-only pivot log, so a pivot later replaced by a more extreme one keeps the plan it made. 80 seeded series, prefixes and sliding windows: 0 disagreements (40 of them now in the unit tests).
- New method version: zigzag-v1 rows already in the journal stay under `zigzag-v1` and are never pooled with v2.

## 2.16.0 — 2026-11-28

ZigZag with HH / HL / LH / LL, and a "best entry" pullback plan with entry zone, SL and TP — on the chart and in the Forecast Journal. Asked by Shyam after 2.15.0 was deployed: "Make ZigZag show HH, HL, LH, LL, every entry sl tp, also display best long entry because market do not respect now long entry" (backlog I-1).

### Changes
- **New study `zigzag-v1`** (`adapter/signalmesh_terminal/zigzag.py`), in the indicators menu as **ZigZag**. A leg's extreme becomes a pivot on the first closed bar that has reversed 2 x ATR(14) from it, at least 5 bars after the previous pivot. ATR is a plain 14-bar mean, so the line does not depend on where the loaded window starts.
- **No repaint:** each pivot carries its confirming bar; the chart prints the lag beside the label ("HH +6" = confirmed 6 bars later). The live last leg is dashed and labelled "unconfirmed — can move".
- **Best entry = a pullback, not a chase (terminal's own rule):** after a confirmed HH whose leg started at a HL, a BUY LIMIT zone at 50–61.8% of that leg; SL = the HL − 0.5 ATR; TP1 = the HH; TP2 = 1.272 × the leg. SELL LIMIT is the mirror after a LL from a LH. No plan against the structure; no plan when the confirming bar already closed beyond the zone. Horizon 60 bars. Why: the system's validated trigger is a pullback (n=640, PF 1.30–1.45 out of sample) and counter-trend entries are its #1 loss driver.
- **Recorded in the Forecast Journal** (module `zigzag-pullback`, 15m / 1h / 4h) as ZONE entries: entered only if a later bar touches the zone; a close below the SL first = INVALIDATED (never entered). The chart's status is score-v1 on the loaded bars.
- Prefix audit and a **sliding 500-bar window audit** (the recorder's own view) in tests, `scripts/history_check.py` and `scripts/verify_parity.py`.

### Wolfe v1 diagnosis (read-only, run on the box 2026-11-28 with `scripts/wolfe_diagnose.py`)
- 136 journal rows (63 LIVE, 73 BACKFILL), every symbol / timeframe group under 20 → LUCK per group.
- LIVE, 60 finished: TP1 reached in 27 (45%), SL before TP1 in 31 (52%). BACKFILL, 72 finished: TP1 30 (42%), SL first 39 (54%).
- Replay: 71 detections in 2,159 five-pivot windows (3.3%); 44 of 93 series had none in 500 bars; entry is ALWAYS 10 bars after point 5.
- Verdict: mainly (b) detects but loses more than it wins, with (c) late entry as the likely mechanism; not (a) and not (d). Wolfe is unchanged; a Wolfe v2 is to be built on this ZigZag.

### Outstanding issues
- Performance of zigzag plans and swing setups: UNKNOWN until about 100 finished LIVE forecasts per symbol / timeframe.
- Everything listed under 2.7.1 to 2.15.0 still applies.

## 2.15.0 — 2026-11-28

Swing setups: a candle pattern on a confirmed swing, with a hypothetical entry, stop and targets — on the chart and in the Forecast Journal. Asked by Shyam, who showed a TradingView "Swing Highs/Lows & Candle Patterns" script and asked for "entry, sl, tp", shown and recorded ("Display and journal", approved 2026-11-28).

### Changes
- **New study `swing-setups-v1`** (`adapter/signalmesh_terminal/swingsetups.py`), in the indicators menu as **Swing setups**. BUY when a confirmed swing low's bar is a hammer, an inverted hammer or a bullish engulfing; SELL when a confirmed swing high's bar is a hanging man, a shooting star or a bearish engulfing. Swing strength 5.
- **Made on the bar that CONFIRMS the swing, 5 bars after it — never drawn back on the swing bar.** The script it was shown from draws its label on the pivot bar 21 bars after the fact; that is hindsight and is not copied.
- **Levels (terminal's own rule):** entry = close of the confirming bar; SL = the swing extreme ∓ 0.5 ATR(14); TP1 = 1R; TP2 = the newest confirmed opposite swing when it is beyond TP1, else 2R; horizon 50 bars. Every level is a HYPOTHETICAL ANALYSIS LEVEL.
- **Recorded in the Forecast Journal** (module `swing-setup`, 15m / 1h / 4h) by the server-side recorder, scored by score-v1. The chart's status for each setup IS score-v1 on the loaded bars, so the screen and the journal cannot disagree. Confidence reads UNKNOWN until 20 have finished.
- **With / against the structure is in the name** ("SWING BUY at HL" vs "SWING BUY at LL"): counter-trend entries are the system's #1 documented loss driver, so the journal keeps them apart. Nothing is filtered.
- **Bug not copied:** the shown script's bearish engulfing was an exact copy of its bullish one. Here it is the real mirror (tested).
- `/studies` gains a `swing` key (append-only; pattern-studies-v1 and chart-read-v1 are unchanged). `scripts/history_check.py` adds a swing-setups prefix audit on recorded bars.

### Outstanding issues
- Wolfe v1 "did not work": the read-only diagnosis (`scripts/wolfe_diagnose.py`, not yet run on the box) decides between too few detections, losing, too late, or a drawing fault. Nothing in Wolfe has changed.
- Performance of swing setups is UNKNOWN: judge from about 100 finished LIVE forecasts per symbol / timeframe, never from BACKFILL alone.
- Everything listed under 2.7.1 to 2.14.1 still applies.

## 2.14.1 — 2026-11-26

After the first 2.14.0 run on production: 4302 checks, 14 FAIL. All three release gates passed; the 14 were in the per-instrument comparison. **What the screen showed was right in every one of them** — the prices, the levels and the plans were the engine's own. The fault was in how the terminal labelled a level for its own check.

### Fixed bugs
- **13 of the 14: "chart levels signal … · NRTR EA exists in engine".** 2.14.0 wrote the sender's name inside a level's `origin` field. The box's check reads the signal id out of that field by exact match, so it looked for a signal called "… · NRTR EA" and found none. The levels themselves were the engine's. `origin` is back to its exact form; the sender's name has a field of its own (`sender`) and is still printed beside the level.
- **The same change had silently switched off another check** ("expired plan is not drawn as a current level"), which compares `origin` the same way. It is working again. It printed no FAIL — which is the worse kind of fault.
- **The 14th: SOL "market-watch change" 1.08 against 1.18.** Not established, most likely timing: the run re-reads an instrument once when a value differs, and on SOL that one re-read was already spent on the fault above ("1 value differed on the first read", then two FAIL lines). The next run shows whether it repeats.

### Changes
- **`scripts/dryrun.sh` — the box's whole acceptance run, here, before a release goes to the box.** A stand-in engine made from the test fixtures and the adapter in its real mode; test data only. 2.14.0's fault passed every unit test because the acceptance script itself had never been run before the box ran it. It now is: 838 checks, 0 FAIL on this release, including the line that failed.

### Outstanding issues
- **During that run every instrument read FEED STALE (30) and US10Y read RETIRED**, with the last 1m bar ending 21:59 UTC. It was the daily break hour for most markets; whether the crypto instruments should have gone on is the bot side's to say. The terminal showed it as it was.
- **The sender cards were seen on production for the first time**: four cards (Pine v18, the MT5 EA sensor, the NRTR EAs on a demo and on a REAL account). Of the newest 200 signals, 195 were the NRTR EA's, 3 v7's and 2 the brain's — so the plan card is the EA's nearly all the time, now under the EA's name.
- Everything listed under 2.7.1 to 2.14.0 still applies.

## 2.14.0 — 2026-11-25

Whose plan it is, whose win rate it is, and a checklist that measured from an old price. Asked by Shyam and by SignalMesh's note of the same evening.

### Changes
- **Every plan carries its sender's name. Nothing is removed and nothing gets quieter.** The plan card on the Decision panel still shows the newest plan of every sender, as it always did. It now reads "Latest plan · NRTR EA" or "Latest plan · MT5 EA sensor" when the plan is an EA's, and "Latest brain plan" only when the plan's own `system` is `v18`. A line under the direction says who sent it. The signal tables have a Sender column, and the chart's Entry / SL / TP lines name the sender of the signal they come from.
- **No council word beside an EA's plan.** An EA posts its own plans; the council does not judge them. The signal information no longer says "approved by the brain council" for such a row: that stage reads NOT RECORDED, with the sender's name.
- **Reward ÷ risk to the first target** is printed on the plan card, from the row's own entry, stop and TP1.
- **Performance tab: SignalMesh's sender cards replace the single win rate** (Shyam's yes). One card per sender, one line per signal type or plan kind. Every line has its own n, its Evidence word, SignalMesh's interval, the PLANNED reward ÷ risk and the PLANNED break-even, and SignalMesh's own sentence. The terminal adds no rate, no total, no rank and no colour. On an EA's card a "win" is the EA's own word (price reached the first target) and the card says it is not the money a position made. The account's money figures stay above, named "every sender together".
- **RETIRED in the Market Watch**, with SignalMesh's own date, when SignalMesh sends its retirement record (its 5.232). Until that is on the box, a retired instrument keeps reading NO NEW BARS.

### Fixed bugs
- **The Limit Checklist measured from a price up to four hours old and called it "Price now".** It used the close of the last finished 4h bar. On 25 November SILVER read "Price now 39.858" with the market at 41.351 — above the checklist's own stop — and the tab still showed a sell limit below the market. The price is now the close of the newest closed 1m bar (the number in the header), so the bounce, the entry zone, the distance in R and the targets follow the market every minute. The trend, swings, averages and pivots are still read on closed daily and 4h bars. Without a 1m bar the tab says "Last 4h close — no newer price".
- **The plan printed as the brain's was an EA's most of the time.** SignalMesh's signal list holds every sender's rows; the terminal took the newest and called it the brain plan. The plan is the same one; its name is now right.

### Outstanding issues
- **Accounts: Shyam's rule is written down, not built.** A user who has added no account may see the demo account; a user who has added one sees only their own. The terminal cannot tell who is looking: it reads everything with one key. It needs a route from SignalMesh that answers for the visitor's own login. Asked in `docs/MESSAGE_TO_PLATFORM_2026-11-25_B.md`. Until then every approved user sees the key owner's accounts, as before.
- **The sender cards need SignalMesh 5.233 on the box.** On an older build the tab reads "NOT AVAILABLE on this platform build" — and no win rate at all.
- **Not in this release, next in order:** the 60-second cache for the desk, and the long-term position card per asset. Both are approved in SignalMesh's note of 25 November.
- **Seen on test data only**: the sender names, the cards and the checklist's new price. The names depend on `system` being exactly `v18`, `NQ-EA` or `mt5` on real rows; any other word is printed as sent.
- Everything listed under 2.7.1 to 2.13.3 still applies.

## 2.13.3 — 2026-11-25

Two places where the screen made a sentence out of silence, and candles that were too small to read. One was found while answering SignalMesh's question about a slow route; the other two Shyam saw himself: US10Y, and his Pine chart beside the terminal's.

### Changes
- **Candles are drawn wider: about 12 px each, as TradingView opens a chart.** They were 7 px, so the same screen held nearly twice as many bars, each too thin to read. Applies when a chart opens, on every symbol or timeframe switch and on "latest". The zoom buttons and the mouse wheel still change it.
- **The price scale fits the candles.** With the Daily forecast study on, the scale used to stretch until both forecast lines were on the screen; when a line was far from price, the candles became a thin band in the middle. Now a far line is off the screen until you drag the price axis, as on TradingView; its price is in the forecast report. A new "fit lines" tick box beside "volume" brings the old behaviour back.
- **A new word in the Market Watch: NO NEW BARS.** When an instrument's newest bar is more than 7 days old, the row reads "NO NEW BARS · old price, not live". Seven days is the terminal's own rule: longer than any weekend or holiday, far shorter than a series that has stopped. The tooltip gives the number of days and the date of the last bar.
- **The line under a Market Watch price no longer makes the list wide.** "MARKET QUIET (inferred) · last price, not live" and the MARKET CLOSED line now wrap inside their column. Measured in the test build: the list was 476 px wide with the quiet line, and is 371 px now — the same as with no such line.
- **The box's check reads both.** Acceptance checks that a row older than 7 days reads NO NEW BARS and no other row does, and prints how the terminal's own desk reads ended (OK or NOT READ) for every instrument.

### Fixed bugs
- **US10Y read "MARKET QUIET" every day. It is not quiet: nothing sends it.** SignalMesh retired US10Y on 27 August 2026 (the broker's contract ended with no successor), so its last bar is from that day and the engine calls it STALE — correctly. The terminal then guessed "the market is on a break", because other instruments were live. On a weekend it would have said "MARKET CLOSED · reopens in …" for it. Both are wrong for a series that has been silent for three months, and both are gone for it.
- **A desk that could not be read was shown as a desk that found nothing.** When SignalMesh's desk answer did not arrive (the terminal waits 20 seconds), the chart's foot line read "no actionable structure → NO SETUP", the Validation line read "NO SETUP" and the Desk lanes box read "the desk returned no lanes". Those are sentences about the market, made from a read that failed. They now read "the desk could not be read from SignalMesh — nothing is said about the market → NOT AVAILABLE" and "NOT READ", with the read's own failure word. The engine's verdict, levels and BUY / SELL states beside them come from another read and are unchanged — a test compares them one by one.

### Outstanding issues
- **The wider candles were seen on test bars only**, not on a real market. The zoom you choose is not remembered when you switch symbol: every switch opens at 12 px again.
- **The terminal cannot say RETIRED.** SignalMesh records a retirement in its own engineering file; its read API does not send it. Until it does, the terminal can only say how long a series has been silent. Asked of the platform window in `docs/MESSAGE_TO_PLATFORM_2026-11-25.md`.
- **US10Y stays in the list.** Hiding it is possible once SignalMesh sends the retirement, on Shyam's word.
- **The Market Watch is still a little wider than its panel at the default width** (371 px in a 300 px panel in the test build): the BUY / SELL column is reached by dragging the border or scrolling. It was so before this release; not changed here.
- **While the desk is slow the Decision panel refreshes slowly**, because it waits for the desk before it shows the engine's verdict (up to 20 seconds per refresh). Not changed here: SignalMesh asked that no timeout be moved until it has measured its own repair.
- **NOT READ has not been seen on production.** It is produced and tested with a test adapter; the box's check prints whether any desk read failed during its run.
- Everything listed under 2.7.1 to 2.13.2 still applies.

## 2.13.2 — 2026-11-22

After the first 2.13.1 run on production: 4296 checks, 2 FAIL, both in the new Limit Checklist check (DOT and OIL). Everything else passed; the terminal itself was running normally.

### Changes
- **The terminal's own series check now also covers short series.** It used to say "too few bars" before it looked for doubled bars, so VIX and ANT were not checked. It now looks for doubled bars first.
- **A trade's sender named only by its route is shown as "route …"** instead of "not stated". SignalMesh now sends a sender on trades, and some rows carry a route with no sensor or engine.

### Fixed bugs
- **The two FAIL lines were a fault in the new acceptance check, not in what the screen shows.** The check required TP1 to be below the price now (for a sell). On DOT and OIL price was sitting on a support, so "just above the support" was a little over the current price. That is still a target once the limit above has filled. The check now measures from the entry, as the checklist does.
- **A target that is not beyond the entry can no longer read as a normal target:** step 5 then reads FAIL with the reason. It did not happen in that run; the study now refuses it by rule.

### Outstanding issues
- **US10Y reads SERIES FAULT in the terminal's own check** (about a hundred places with two daily bars in one slot). SignalMesh already says US10Y holds two instruments under one name; this is the same fact seen independently. Every other daily and 4h series read clean in the newest 1000 daily and 500 4h bars.
- Everything listed under 2.7.1 to 2.13.1 still applies.

## 2.13.1 — 2026-11-22

### Changes
- **The box's check now runs the Limit Checklist on every instrument.** It was built in 2.13.0 and had only met test data. Acceptance now reads it for all instruments on real bars and checks its own arithmetic: seven steps, the limit inside its zone, the stop beyond it, the targets on the right side of price, the reward equal to distance over risk, and never "CHECKLIST HOLDS" beside a step that does not hold.
- **The terminal's own series check, printed once per run.** SignalMesh and the bot side asked for an independent witness of the candle repair. The checklist refuses any daily or 4h series with two bars in one slot, by its own rule (not SignalMesh's). Acceptance now prints which instruments it refuses, or "no daily or 4h series faults".

### Fixed bugs
- None.

### Outstanding issues
- **The terminal's series check reads the newest 1000 daily and 500 4h bars only**, not the whole stored history, and not 1h or smaller timeframes. It can confirm the recent part of a repair, not all of it.
- GOLD 4h now reaches back to 1998 (it began in 2004). No terminal study counts bars from the first one — each reads the newest bars — so nothing here moved.
- Everything listed under 2.7.1 to 2.13.0 still applies.

## 2.13.0 — 2026-11-22

A new study Shyam asked for: his seven-step checklist for a pending limit order, shown for the instrument on the chart. "Show only, also this is not a trade signal."

### Changes
- **A new tab in the Toolbox: "Limit Checklist".** It runs the seven steps on the stored closed daily and 4h bars and prints one line per step: PASS (the step holds), WAIT (not yet), FAIL (the checklist says skip), or BY HAND for the two steps a person applies. It works for a pending sell limit in a downtrend and, mirrored, a buy limit in an uptrend.
  1. **Trend (daily):** price against the 50, 100 and 200-day averages, and the last daily swing high and low. A mixed picture reads NO TRADE and nothing else is calculated.
  2. **Bounce (4h):** how far price has come back against the trend, against the checklist's 3–8%.
  3. **Entry zone:** where two or more different kinds of level overlap — a swing high, a broken support, the 50 or 100-day average, a round number, a pivot. The limit is the middle of the zone and must be at least 1R from price.
  4. **Stop:** beyond the furthest level of the zone plus 0.4%. If an average or another level sits just past it, the stop is moved beyond that too, and the line says which — the lesson of 62,000 under the average at 62,102.
  5. **Targets:** TP1 just before the nearest support, TP2 just before the next. Under 1:2 on TP2 the step reads FAIL: skip the trade.
  6. **Size:** the risk per unit and the 1% rule. Lots are NOT AVAILABLE: the terminal does not know the broker's contract size.
  7. **Cancel conditions:** the two rules, with the stop price in them.
- **The levels it gives are shown as numbers** — entry, stop, TP1, TP2, the reward of each — every one labelled a HYPOTHETICAL ANALYSIS LEVEL.
- **Three more averages for the chart:** EMA 20, EMA 100 and EMA 200 join SMA 20 and EMA 50 in the indicators menu. To see the same "day" averages the checklist uses, switch the chart to D1.
- **It is a display, not a signal.** Nothing in the tab can be pressed. It is not recorded in the Forecast Journal, is not SignalMesh engine output, changes no decision and places no order.
- **It refuses rather than guesses:** fewer than 200 daily bars (ANT, for weeks) or a daily series with two bars on one day reads NOT AVAILABLE or SERIES FAULT, with the reason. On a closed market it says MARKET CLOSED above the last stored picture.

### Fixed bugs
- None.

### Outstanding issues
- **It was not tested against results.** It is the checklist made visible. Whether trades taken this way win is not known here, and the tab says so.
- **The 3–8% bounce was written for crypto-sized moves.** A currency pair may never reach it, so step 2 will often read WAIT there. That is the checklist's own number, not changed.
- **Some choices are the terminal's and can be argued with:** levels "overlap" within one 4h ATR; the buffer is 0.4% (the checklist says 0.3–0.5%); "just above" a support is a tenth of a 4h ATR; a round number is the next multiple of one tenth of the price's power of ten (60,143 → 61,000). They are listed under "how each step is read".
- **Nothing is drawn on the chart for it yet** (zone, entry, stop, targets): numbers only.
- **A daily or 4h series with two bars in one slot reads SERIES FAULT here**, by the terminal's own check. (Corrected 22 November: this line first said GOLD, SILVER and others still read it. SignalMesh reports that it repaired their daily and 4h series on 22 November and that no daily series faults now. The terminal's own check on the box has not confirmed that yet.)
- The averages on the chart are computed from the candles loaded (500 by default), so the 200 line starts 200 bars in.
- Not yet seen on production data.
- Everything listed under 2.7.1 to 2.12.1 still applies.

## 2.12.1 — 2026-11-21

The bot side armed a new v7 engine on the demo account: sensor LANELIVE, engine `lane-live-v3`. It asked that the terminal names the sender on its trades.

### Changes
- **A "Sender" column** in Trade History, Open Positions and Pending Orders. It prints the sensor and its engine — for example **LANELIVE · lane-live-v3** — exactly as SignalMesh names them on the trade row.
- **Today the column reads "not stated" for every v7 trade, the new engine included.** SignalMesh's trade rows carry no sender yet, for any v7 engine. SignalMesh offered to add one (`sender`, from its ticket join); the terminal is built for exactly that shape, so the names appear by themselves the day SignalMesh sends them, with no further terminal release.
- **Nothing is guessed.** The terminal does not name a sender from a comment, a signal id, the account or the symbol.
- Acceptance checks that every sender on screen is SignalMesh's own word, and prints how many trades each sender has.

### Fixed bugs
- None.

### Outstanding issues
- **The sender names depend on SignalMesh.** Until it adds `sender` to `GET /api/v1/trades`, the column says "not stated". That is Shyam's decision on the platform side.
- The new engine's trades are NOT the paper lanes' trades: it enters at market after the touching bar closes. The terminal does not show the two side by side, and must say so if it ever does.
- The terminal prints no engine state (armed, paused, registered): no field it reads says it.
- Everything listed under 2.7.1 to 2.12.0 still applies.

## 2.12.0 — 2026-11-21

Follows platform 5.214 and 5.215. Two things: the terminal no longer says LIVE on a closed market, and the lanes' history is shown counted by plans. Nothing is calculated here; every word is SignalMesh's.

### Changes
- **Never LIVE on a closed market.** On Saturday 21 November the terminal showed US100, US30, VIX and DXY as LIVE. The reason: SignalMesh's freshness word for their newest bar was LIVE (it is the newest bar there can be), the terminal copies that word, and no read route said the market was closed. SignalMesh now sends its own market clock with every market answer, and the terminal uses it: when the clock says closed, the instrument reads **CLOSED** and **MARKET CLOSED · reopens in 26h 45m · last price, not live**, with SignalMesh's reason. This holds everywhere the word appears: Market Watch, the chart header, the decision panel's bar freshness, the coverage table, Data Sources and the studies.
- **No forming bar on a closed market.** The chart draws no live or forming bar while SignalMesh says the market is closed; it reads "NO LIVE BAR · MARKET_CLOSED".
- **A closed market cannot be READY.** A decision on a closed market is shown as not ready, by the same rule that already held for stale data.
- **The clock only takes LIVE away; it never gives it.** Inside an open market the bar's own age still decides. MARKET QUIET (inferred) stays for what the clock does not know: the daily break and holidays.
- **Lane history counted by plans, shown first.** The old count took every bar, so one plan held across many bars counted many times, and the verdict words were too confident. SignalMesh now sends the same history counted once per plan. Each lane shows SignalMesh's own sentence first, for example "by plans: UNKNOWN ? — 31 plan(s) on 9 day(s), standing for 412 bar(s)". The old line stays beside it, labelled **by bars (an upper bound)**. The box "Evidence verdict — V1 beside V2" shows the plan counts and SignalMesh's note first, each row's plan sentence, and labels the old columns "by bars".
- **"Not enough days" is said, not hidden.** When there are enough plans but they were born on fewer than 20 days, SignalMesh's verdict is UNKNOWN with its reason; the terminal prints that reason.
- **Acceptance** checks, for every instrument, that the market clock on the terminal is SignalMesh's own and that nothing on a closed market reads LIVE or READY, and compares every plan count, verdict and sentence with SignalMesh's.

### Fixed bugs
- **LIVE shown on a closed market** (seen by Shyam on 21 November: US100, US30, VIX, DXY). Fixed as described above.

### Outstanding issues
- **SignalMesh's clock is the approximate week** (Friday 22:00 UTC to Sunday 22:00 UTC; crypto always open). It does not know the daily metals break or a holiday. In those hours the terminal still infers MARKET QUIET from the feed.
- **Candles of four weeks a year are stored one hour late on 1h and smaller timeframes** (the broker's clock follows New York); SignalMesh has no repair plan for those yet. The terminal corrects nothing and removes no bar by itself. Trade times are right. (Corrected 22 November: SignalMesh reports the daily and 4h series repaired on 21 and 22 November, GOLD, SILVER, DXY and VIX included; what it says is left are 22 single 4h bars from 2003 (GOLD) and 2011–12 (BTC), which nothing recent reads. US10Y still holds two instruments under one name.)
- With a platform older than 5.214 none of the new words appear and the terminal reads as 2.11.1 did.
- Everything listed under 2.7.1 to 2.11.1 still applies.

## 2.11.1 — 2026-11-21

### Changes
- **A button "Outlook" in the top bar**, beside Market Watch, Decision and Toolbox. It opens the Toolbox at the bottom on the Market Outlook tab; the Call Ledger and Turning Point tabs are beside it. Shyam did not find the three new tabs of 2.11.0: they are inside the Toolbox, and his Toolbox was hidden.
- **Ready for the platform's account fields (platform 5.213, reporter 1.12.0).** When SignalMesh starts sending used margin, margin level and the account type, the terminal shows them without another release: DEMO or LIVE instead of "DEMO/LIVE UNKNOWN", and the two margin figures instead of NOT AVAILABLE. No code changed for this; a test now proves it, including that the broker's number 0 (demo) is read as a value and an empty field stays NOT AVAILABLE.

### Fixed bugs
- None.

### Outstanding issues
- Until platform 5.213 and reporter 1.12.0 are both running, the account line still reads DEMO/LIVE UNKNOWN and margin NOT AVAILABLE. That is correct: nothing is guessed.
- **Stored bar and trade times can be one hour late for about four weeks a year** (last: 25 October to 1 November 2026), because the broker's clock follows New York. SignalMesh will repair its history; the terminal shows what SignalMesh stores and corrects nothing by itself.
- **The lanes' history counts (n) and the V2 verdict word are too confident**: SignalMesh counts one result per bar. The terminal keeps showing what SignalMesh sends, with its rule name; a corrected count will arrive from SignalMesh as a new rule.
- The phone layout has no Outlook button; the three tabs are under "Trade" there.
- Everything listed under 2.7.1 to 2.11.0 still applies.

## 2.11.0 — 2026-11-20

Three SignalMesh pages can now be read inside the terminal: **Market Outlook**, the **Call Ledger** and the **Turning Point** record (platform 5.210 opened a read route for each). They are three new tabs in the Toolbox at the bottom. The terminal shows what SignalMesh sends and calculates none of it. The job came from the platform window's prompt (`docs/NEXT_WINDOW_PROMPTS.md` §E in Sniper-System), on Shyam's go. Each tab opens with one plain sentence from SignalMesh and a short "In plain words" box, explains each special word once, and shows real prices.

### Changes
- **Market Outlook tab — three questions about the instrument on the chart, from its closed daily candles.** 1 "Where has price been heading?" — UP so far, DOWN so far, or NO CLEAR TREND, with the reason. 2 "At which level does it get interesting?" — the nearest measured levels, each with its price, its name, the daily bar it comes from and how far away it is. 3 "What would prove this wrong?" — the daily close that would break the reading. Under them: every measured level above and below price, and one row for every core asset.
- **It says what price HAS done, never what it will do.** There is no arrow, no percentage of likelihood and no certainty word. SignalMesh tested on these candles whether patterns predict the next move, and none did; the tab says so beside question one.
- **"How often has the daily trend continued?"** — a small box with the system's own counted record: the verdict in SignalMesh's words, the counts for all assets and for this one, and the call that is open on this instrument now with its two prices.
- **Call Ledger tab — the system's own calls.** Nobody types these: when an asset's daily trend reads UP or DOWN, SignalMesh writes down one call by itself, and the candles score it later. The tab shows the scoreboard and every call: asset, direction, start price, target, invalidation, when it was written, when it expires, the outcome and the result in R. A finished call whose outcome SignalMesh has not stored on its row yet says "not stored yet".
- **Turning Point tab — the score of an old exam, not today's price.** The overall word (for example NO ROBUST EDGE), why there is no forecast card with each step marked ✓ or ✗, and one box per tested cell: what the model said, how often it came true, how often that happens anyway, and the real prices its question was about.
- **UNKNOWN is not a direction.** UNKNOWN, NO CLEAR TREND and SERIES FAULT are printed as what they are, in a neutral colour, with SignalMesh's reason. When a daily series is broken (two daily bars on one date) the tab says SERIES FAULT and reads nothing from it.
- **UNPROVEN stays UNPROVEN.** Counts and the share that continued are printed without green or red, in all three tabs. A handful of results is not a trend.
- **Nothing trades on this.** No button, order ticket or alert is wired to any of the three tabs, and nothing in them reaches the decision panel or the Forecast Journal.
- **NOT BUILT, never an empty panel.** If a SignalMesh build does not have one of the three routes, the tab says NOT BUILT and names the route.
- **Every figure has its date.** Each level names its daily bar; the reading names the bar it was made on; each tab's last line gives the time SignalMesh made the read and the time the terminal fetched it.
- **Acceptance compares all three with SignalMesh, field by field**: for every instrument the whole Market Outlook reading, its levels, the overview rows and the counted record; every Call Ledger row and the scoreboard; the Turning Point overall word, its gate and every cell. It prints how many instruments read UP, DOWN, NO CLEAR TREND or UNKNOWN, which carry a SERIES FAULT, and whether any finished call is not stored yet.

### Fixed bugs
- None.

### Outstanding issues
- **Not yet seen on production data.** On test data the three tabs were checked in a browser on a desktop and a phone screen, and the comparison script was run against a local copy of SignalMesh 5.211 with seeded candles (896 checks, 0 FAIL). The box has not run it.
- **A week of calls is not a verdict.** Both distances of a call are equal, so about half continue by chance. The scoreboard reads UNPROVEN until 20 calls have finished, and it is right to.
- **US100, US30, EURUSD and USDJPY read SERIES FAULT on SignalMesh on 2026-11-20** (doubled daily bars). That is SignalMesh's correct answer until its candle repair, not a terminal fault; those assets also get no call.
- **The Turning Point tab does not list the hundreds of stored test rows** behind each cell; SignalMesh's own `/turning-points` page does.
- **The plain-words boxes are the terminal's own sentences.** They explain; every number, state, level and verdict beside them is SignalMesh's. Where the tab is laid out (three Toolbox tabs) was the terminal window's choice and is easy to move.
- Market Outlook and the Call Ledger are re-read every minute, the Turning Point record every five minutes; a new daily bar or a new call can be up to a minute old on screen.
- Everything listed under 2.7.1 to 2.10.0 still applies.

## 2.10.0 — 2026-11-20

The platform changed three things the terminal mirrors or prints (platform 5.206 and 5.211). This release follows them. Nothing new is calculated; every word and number is still the platform's. The job came from the platform window's prompt (`docs/NEXT_WINDOW_PROMPTS.md` §F in Sniper-System), on Shyam's go.

### Changes
- **Apple (AAPL) and Anthropic (ANT) are in the instrument list, beside NVDA**, in the group "stocks", with two decimals — copied from the platform's own two tables (`market_time.SINGLE_STOCKS`, `precision.SYMBOL_DECIMALS`). Until the bot side's reporter sends their first bars they read UNAVAILABLE: SignalMesh stores no candle for them yet. That is a measurement, not a fault. They are listed — in Market Watch, under the line "show … instruments without stored candles" — not hidden, and nothing is drawn for them. The names are AAPL and ANT only; no broker spelling (AAPL.NAS, AAPL.NAS-24) is ever added.
- **"NOT LOADED YET" is not "no history".** The platform now works out the lanes' history numbers in the background. For up to a minute after a platform restart they are empty, and the platform says so. The terminal now says so too: a lane's line reads "own history: NOT LOADED YET" with the platform's own sentence — never "n=0" — and the box "Evidence verdict — V1 beside V2" prints the platform's note in the warning colour, above its rows and while it is still folded. Each row then reads "UNDER THE FLOOR — history cells COMPUTING: NOT LOADED YET", so nobody reads an empty minute as a lane without history. When the cells are loaded the note is printed quietly ("history cells computed 4 min ago …").
- **The rule name is the platform's, whichever it sends.** The lane-history rule is `lane-history-v2` since platform 5.211 (it was v1). The terminal no longer carries either name of its own: it prints the string in the payload, and the acceptance check labels its comparison with it.
- **A small cell explains itself.** In v2 a single stock (NVDA, AAPL, ANT) is never pooled with other assets, so its history can be very small without being "answered from all symbols". The lane's line now prints the platform's own sentence whenever the cell holds fewer than 20 results — for example "n=3, under 20; a single stock is never pooled with other assets" — not only when the platform borrowed from all symbols.
- **Acceptance compares the new fields with the platform**, field by field, for every instrument: each lane's history cell with its rule and state, the board's ready flag and its note word for word, and each row's cell state. It also checks that AAPL and ANT are in the list as stocks with two decimals, and prints whether each is AVAILABLE or UNAVAILABLE.

### Fixed bugs
- None.

### Outstanding issues
- **AAPL and ANT cannot be seen on a chart until bars arrive.** When this was written the bot side had sent none. After they arrive the two instruments become drawable without a terminal release (the instrument list is re-read every five minutes).
- **ANT began trading on 2026-11-04.** Its 4h and daily lanes will read WAIT with NO_HISTORY for weeks. The terminal prints the platform's own reason. Nothing is padded and nothing is borrowed from another instrument.
- **The "not loaded yet" state lasts about a minute after a platform restart**, so the acceptance run will usually not meet it on production; it then lists it under NOT TESTED. The shape is covered by tests on test data only.
- The cells' age (`cells_age_s`) is carried but not compared in acceptance: it grows between the platform's read and the terminal's.
- With a platform older than 5.206 the new keys are absent and the terminal reads exactly as 2.9.0 did.
- Everything listed under 2.7.1 to 2.9.0 still applies.

## 2.9.0 — 2026-11-19

### Changes
- **Chart read: one switch in the indicators menu** ("Chart read — structure table and labels"), off by default and remembered. Shyam asked for what his TradingView indicator shows him — the swing labels on the candles and the information table — on the terminal's own chart, without a new signal. It is a READ of closed bars: not a signal, not recorded in the Forecast Journal, never an input to SignalMesh, no order.
- **On the chart**: HH / HL / LH / LL on confirmed swings, and ▼ REJ / ▲ REJ / ▼ ENG / ▲ ENG on rejection and engulfing candles. Only the newest are drawn, so the chart stays readable.
- **The table**, in the order of his indicator's: weekly, daily, 4H and 1H trend with the newest break of structure; swing structure; last confirmed break; nearest resistance and support; momentum (RSI, MACD); volatility (ATR against its own average); price zone (premium / discount); volume against its average; the engine's own bias; SELL and BUY conditions; fair value gaps, order blocks, liquidity and inducement; the day forecast and ADR status; the newest signal SignalMesh holds for the symbol.
- **Each row names its source.** Structure rows are read from the existing Smart Money study, the day rows from the existing daily forecast, the bias from the SignalMesh engine word for word. Only momentum, volatility, volume, price zone, the labels and the condition count are calculated by the chart read itself. Hover a row for how it was read.
- **Conditions, six per side**: rejection, engulfing, lower high / higher low, BOS, CHoCH, EMA20 against EMA50. Each is CONFIRMED, WAITING, FAILED or NOT APPLICABLE with its reason and its bar. BOS, CHoCH and rejection weigh 3, engulfing and the swing 2, the moving averages 1. The table shows "SELL 3/6 · weight 6/14"; it is a count of conditions on closed bars, never an instruction to trade.
- **NOT AVAILABLE where it is not known**: a timeframe SignalMesh does not store, and TradingView's strategy-tester numbers (trades, win rate, average R), which do not exist outside TradingView and are not imitated.
- When the data is not live the table says "DATA STALE" above everything.
- Acceptance looks up every label in the engine's own bars and checks the rows that repeat another study against that study. `scripts/update.sh --history` checks on the recorded Gold and Silver bars that no label is ever restated. Two box screenshots per metal.

### Fixed bugs
- None.

### Outstanding issues
- **The values will not always equal TradingView's.** The Pine script runs on TradingView's bars and day boundary; the chart read uses SignalMesh's stored broker bars and the terminal's own definitions, given in the method panel. It is not a port of the Metal Hunter script: Pine's trade models (NY trap, reversal origin), its 9-factor score and its macro / intermarket rows are not reproduced.
- **The definitions are the terminal's own** and can be argued with: a rejection is a wick at least twice the body, closing in the far 40% of the range, at the extreme of the last 10 bars, at least 0.6 ATR tall. They are constants in `chartread.py`, not yet settings on screen.
- Not seen on production data. Verified on GOLD and SILVER fixtures only; it draws on every instrument, unverified.
- A condition count is not evidence. Nothing here is measured against outcomes, because nothing is recorded.
- Everything listed under 2.7.1 to 2.8.1 still applies.

## 2.8.1 — 2026-11-19

After the first 2.8.0 run on production: 3066 checks, 7 FAIL, all seven on one instrument (US100). The new desk evidence compared equal on all 29 instruments.

### Changes
- None beyond the fix.

### Fixed bugs
- **The decision panel could show the engine's verdict and bar up to a minute old.** Market Watch keeps each instrument's engine snapshot for 60 seconds, and stored it under the same key the decision panel reads with a 15-second lifetime, so the panel was handed the list's older copy. Seen on US100: the engine's newest 15m bar was 01:30, the terminal still showed 01:15 with that bar's close, ATR and VWAP distance, after the acceptance script had already waited out the 15 seconds. The values were the engine's own from up to a minute earlier, not invented ones. Market Watch now has its own copy; the selected instrument's panel is at most 15 seconds old, as it always said.
- Acceptance waited 15 seconds before its second read although the market-watch row it also compares is kept for 60; it now waits out the longest cache. The gate table counted a re-read instrument's first read as well (it printed 14 FAIL beside a total of 7).

### Outstanding issues
- Everything listed under 2.7.1 to 2.8.0 still applies.

## 2.8.0 — 2026-11-19

The platform's Trade Desk gained evidence the terminal did not show (platform 5.202 and 5.203). This release shows it. Everything is read from `GET /api/v1/market/desk`, which the terminal already read; the terminal calculates none of it. Asked for by Shyam through the platform window's prompt (`docs/NEXT_WINDOW_PROMPTS.md` §C in Sniper-System).

### Changes
- **Desk lanes: a word beside DATA_STALE.** When the platform says why a stale lane is silent — SCHEDULED BREAK, NOT A BREAK or BREAK UNKNOWN — that word is printed beside the reason, with the platform's note in the tooltip. The lane is still WAIT; a break word never makes a lane fresh.
- **Desk lanes: the lane's own history.** A lane that holds a setup gets one line under its levels, for example "own history: n=47 · +0.118R · CANNOT SEPARATE ? · v1 POSITIVE ✓": the number of resolved paper fills of that lane's own engine, their expectancy, and the platform's two evidence verdicts. When the platform answered from all symbols because this symbol's own cell was under 20, the line says so. A lane with no setup shows no line; n = 0 reads UNKNOWN (n=0).
- **The comparison lab's number is never shown as a lane's history.** The older `history` value belongs to another engine unless the platform says it applies to the lane; the terminal does not carry it.
- **A new box, "Evidence verdict — V1 beside V2"**, under the Desk lanes, labelled PAPER and folded until opened. Eight rows from the platform's verdict board — the four lanes × the two setup classes — with n, expectancy, the 90% interval, V2's word, V1's word and what V2 changes (SAME WORD, TICK WITHDRAWN, CROSS WITHDRAWN, DIFFERENT WORD, UNDER THE FLOOR). The row that is a lane's live setup is marked. The summary line, and the platform's own "what this is NOT" and authority sentences, are printed word for word.
- **Three named states for the box**: the board; FAULT with the platform's own fault when it could not be built; NOT AVAILABLE on a platform build that does not send it.
- **Acceptance compares it with the platform field by field**, for every instrument: each lane's own history, break word, both verdict words, and every verdict-board cell, summary and sentence. A lane's decision is checked to be the platform's own, whatever its break word.

### Fixed bugs
- None.

### Outstanding issues
- **This is PAPER research evidence**: a hypothesis generator, never a signal, never an input to a decision, never an executable plan. The box compares two WORDS on the same numbers. It does not say which rule performs better.
- Not yet seen on production data. On the box, by eye: the rows must match "Evidence verdict — V1 beside V2" on the platform's own `/desk?symbol=` page for the same symbol.
- The break word is the platform's, learned from the instrument's own bars. Market Watch still writes "MARKET QUIET (inferred)": the terminal still has no trading calendar of its own, and the two are not merged.
- Everything listed under 2.7.1 to 2.7.3 still applies.

## 2.7.3 — 2026-11-12

After the first complete 2.7.2 run on production: acceptance 2159 checks, 0 FAIL, all three gates PASS, restore rehearsal all OK, six chart checks PASS — and two steps that reported a failure. Both are fixed here. No new study, no new feature.

### Changes
- None beyond the two fixes.

### Fixed bugs
- **A Wolfe wave's apex and expiry TIMES could change after it was detected** (history check on recorded bars: FAIL on Gold 1h, 4h, 1d and Silver 1d — every series that held a Wolfe pattern). The apex and the expiry are bar counts; their clock times were estimated while the bars did not exist yet and read from the real bars later, and a daily break or a weekend lies between the two. Entry, stop, targets, the point prices and the status were never affected, and the journal's levels and outcomes were not affected. The times are now estimates fixed on the detecting bar and never restated; the lines to the apex use prices calculated by the adapter. The seeded test series had no breaks, so the tests could not see this: a test on a series with daily breaks is added.
- **The screenshot run stopped after the second picture on production** ("Timeout … waiting for navigation until networkidle"). A terminal on live data polls all the time, so its network is never idle. The script now waits for the page itself. The six chart checks had already run and passed; the pictures per Gold / Silver timeframe and the Elliott status check had not.

### Outstanding issues
- The asset ranking and the daily forecast do not mark a row whose instrument is not LIVE (seen on production: DXY, MARKET QUIET, ranked "DONE - sleep" from its last stored bars). The row is not a signal and scores 0, but it should say its data is old. Not changed in this release.
- Everything listed under 2.7.1 and 2.7.2 still applies.

## 2.7.2 — 2026-11-11

After the first 2.7.1 acceptance run on production (2149 checks, 1 FAIL): the script fault behind that FAIL, and the last verification items Shyam asked for before approving the current scope. No new study, no new feature.

### Changes
- **Stale-data guard.** The decision is the engine's own word and is never upgraded. It is now downgraded in one case: the engine says READY while its candles are not LIVE (or the instrument cannot be read). Then the panel and Market Watch show INVALIDATED, both sides INVALID, with the line "TERMINAL GUARD". The engine's word stays visible beside it. On production the engine already answered NO TRADE on stale candles; the guard covers the case where it would not.
- **A dead upstream is named.** When SignalMesh cannot be read at all, Market Watch says DISCONNECTED with the reason, where it used to show an empty list reading "discovering instruments…". When every instrument is silent it says FEED STALE.
- **Journal audit** in the Forecast Journal data and in acceptance: totals counted by the database over the whole store — LIVE and BACKFILL, finished, never entered, open, by method and timeframe — and three integrity counts (an outcome mark without a forecast, a mark recorded twice, a forecast id twice) that must all be zero.
- **Disconnected and feed-stale are tested by simulation** (`adapter/tests/test_data_states.py`): the test provider answers as a stale or a dead SignalMesh would while the engine is made to say READY. Nothing is shown READY, no decision and no study is served for an unreadable instrument, the recorder records nothing new, execution stays disabled. The production MT5 feed is not touched.

### Fixed bugs
- Acceptance reported `signal ids identical` FAIL on 2.7.1: one id only in the engine's list (a signal created seconds earlier) and one only in the terminal's (the oldest of the 200, pushed off the engine's list by the new one). The terminal was showing the engine's own list from a few seconds before. The script now reads both sides again after the cache lifetime when the lists differ, as it already did for a status that moves, and prints only the ids that are on one side.
- `scripts/update.sh` stopped at the first step that reported a failure, so the one acceptance FAIL on 2.7.1 kept the restore rehearsal, the chart checks and the history check from running at all. Every step now runs, and the last lines say which reported a failure.
- The candle-coverage note said a 15m bar was "NOT stored" while that bar was simply still forming. It now tells a forming bar from a finished bar that has not been sent.

### Outstanding issues
- **What the first production run showed about the missing candle:** Gold and Silver have no stored bars from 22:00 to 23:00 UTC on each of the last three days (the daily break), and the last 15m bar before the break (21:45) reached the engine only after the market reopened at 23:00. During the break the chart therefore ends at 21:30 while the 1m price is from 21:58. Why the reporter sends that bar late is a SignalMesh-side question; the terminal draws what the engine holds.
- Everything listed under 2.7.1 still applies.

## 2.7.1 — 2026-11-11

Verification release after Shyam's review of 2.7.0 on production. No new study, no new feature: fixes, clearer words, and tests.

### Changes
- **Elliott: three separate lines instead of one word.** PIVOTS (confirmed = final), COUNT (PARTIAL until five waves have printed and all four impulse rules have passed, then COMPLETE), TRADE SETUP (none, triggered, or recorded). A partial count is never called confirmed.
- **Elliott in the Forecast Journal records trade setups only** (method `elliott-setups-v2`): a wave-3 setup on the bar that TRIGGERS it — the first close beyond the wave-1 end while the 1-2 count is alive — and a finished five-wave impulse. A 1-2 count that has not triggered, the wave-4 pullback and the wave-5 "do not add late" stage are not setups and are not recorded.
- **A changed method never shares a hit rate with the one it replaced.** Hit rates are now grouped by method version as well. The Elliott rows 2.7.0 recorded (stages, including untriggered ones) stay in the journal — it is append-only — under their own method name, apart from the new ones.
- **The pattern report says when its data is not live**: a red line "DATA STALE — the newest closed bar ended …; this is the last known picture, not a live market".
- **Market Watch says why a price is not live**: MARKET QUIET (this instrument is silent while the same feed is delivering others: closed or on its daily break — inferred, the terminal has no trading calendar), FEED STALE (nothing is updating: the collector or its connection), DISCONNECTED (the read failed). The engine's own freshness word is unchanged beside it.
- **Acceptance checks GOLD and SILVER on 15m, 1h, 4h and 1d** for all five studies, checks the Wolfe / Elliott journal rows, and ends with a RELEASE GATES table: PASS / FAIL per gate and a NOT TESTED list. An untested thing is listed, never counted as a pass.

- **Acceptance prints a matrix**: GOLD and SILVER × M15, H1, H4, D1 × the five studies, each PASS, FAIL or NOT TESTED; a candle-coverage note (where the engine's 1m and 15m bars stop, and any gaps); and the evidence for the US500 fix.
- **`scripts/journal_restore_test.sh`: a restore rehearsal.** It takes a backup, opens the newest and the oldest kept backup file exactly as the terminal would open a restored journal, and checks that every backed-up row is in the live journal unchanged and that edits and deletions are refused. The live journal is only read. `scripts/update.sh` runs it after acceptance.
- **`scripts/screenshots.sh` also tests the chart on the running terminal**: crosshair, zoom, scroll, "latest", full screen and Escape, each PASS or FAIL in the output and in `manifest.txt`; and it takes one picture per GOLD / SILVER timeframe with the five studies on.
- Market Watch writes "MARKET QUIET (inferred)". The terminal never writes MARKET CLOSED: it has no trading calendar.

### Fixed bugs
- 2.7.0 showed "BEAR WAVE 3 setup · CONFIRMED" beside "1 of 4 impulse checks passed" (GOLD 15m). "Confirmed" there meant only "price closed beyond the wave-1 end"; it read as a confirmed Elliott count, which it was not.
- 2.7.0 recorded Elliott stages in the journal on the bar the stage appeared, whether or not the setup had triggered, and recorded the wave-5 stage that the study itself labels "do not add late".

### Outstanding issues
- **MARKET CLOSED is inferred, not known.** SignalMesh gives the terminal no trading hours. Telling a closed market from a failed collector with certainty needs the platform to expose each instrument's session hours — a SignalMesh change, not made here. DELAYED is not a separate state.
- **No Wolfe or Elliott forecast has yet been recorded LIVE and scored to its end on production.** The rows so far are BACKFILL. This needs time to pass.
- Pattern studies are checked on GOLD and SILVER only. They draw on every instrument, but no other instrument's calculation has been verified.
- Layout persistence and panel hide / show are tested by the automated browser run on test data only; zoom, scroll, crosshair and full screen are now also tested on the running terminal by `scripts/screenshots.sh`.

## 2.7.0 — 2026-11-11

### Changes
- **Five pattern studies in the chart's "indicators" menu**, under "Pattern studies" (steps 3, 4 and 5 of the forecasting plan in one release, on Shyam's word). Each is its own ON/OFF switch, off by default, remembered in the workspace. Each draws on the chart and has its own table in the report on the chart.
- **Fibonacci extension**: the last three confirmed swings are A, B, C; target levels 0.618, 1, 1.272, 1.618, 2 and 2.618 of A-B from C. The table says which levels are reached and which is next; the set reads INVALIDATED when a bar closes beyond C.
- **Anchored VWAP**: three lines — from the highest confirmed swing high, from the lowest confirmed swing low, and from the start of the broker day. The table gives each VWAP, its one-deviation band, and whether price is above or below it and by how much.
- **Wolfe wave**: the five-point wedge with points 1 to 5, lines 1-3, 2-4 and the 1-4 target line to the EPA; entry, SL, TP1, TP2, R:R and expiry in the table. Rules and thresholds start from the Metal Hunter V15 Pine script. Added by the terminal: a wedge with only four points reads **DEVELOPING — not confirmed**, shows where point 5 has to print, and carries no entry, stop or target.
- **Elliott wave**: the impulse count on confirmed pivots, stage by stage (wave 3 setup, wave 4 pullback, wave 5 running, five waves done), with invalidation and two targets. Rules start from the MH15 PLUS Pine script. Added by the terminal: an **alternative count** in the other direction when the same rules allow one, wave ratios, and A / B / C labels after a finished five. No valid count reads **UNKNOWN**.
- **Volume profile**: activity by price over the loaded bars, drawn as bars on the right of the chart, with POC, value area high and low, and high / low activity nodes. It is **MT5 tick volume, not traded volume**, and says so on the chart and in the table.
- **Wolfe and Elliott are recorded in the Forecast Journal** (Shyam, before the merge): every CONFIRMED Wolfe wave and every VALID Elliott stage that names an entry, a stop and two targets is recorded by the terminal's own recorder at each closed bar, on 15m, 1h and 4h, for every instrument — whether or not anyone is looking at the chart. Recorded: direction, entry, SL, TP1, TP2, invalidation, timeframe, the bar and time it was made, expiry. The scorer then marks the outcome from closed bars. Same journal, same rules: append-only, nothing edited, no lookahead. Elliott stages recorded: wave 3 setup, wave 5 running, five waves done (a trade against the impulse). 
- **Never recorded as a forecast**: a developing Wolfe (four points), an unknown, failed or alternative Elliott count, the Elliott wave-4 "wait for the pullback" stage (it names no entry), a setup whose entry is not between its stop and first target, and Fibonacci extension, anchored VWAP and the volume profile — those three stay context tools with no hit rate.
- **Result in R** in the Forecast Journal: a new R column per forecast and an average R per module / symbol / timeframe. TP2 reached = its R:R, TP1 reached = its R:R, stop first = −1R; expired or never entered = not measured. It is calculated from the recorded events when the page is read; nothing already recorded is changed.
- The Wolfe and Elliott tables on the chart show their record for that symbol and timeframe; confidence reads UNKNOWN until 20 forecasts are finished.
- **`scripts/update.sh`: the update checks first.** It compares what `git pull` fetched with what the running terminal was built from. Nothing new = it says so and stops in a second, with no rebuild, no restart and no ten-minute acceptance. The update line is now `git pull && scripts/update.sh`.
- Method panel (ⓘ patterns): how each study is calculated, from which closed bars, when, and what is Pine's and what is the terminal's own.
- Acceptance looks up every pivot the studies use in the engine's own closed candles and redoes the anchored VWAP and volume sums from them.
- `scripts/export_history.sh` also runs the no-lookahead check of the five studies and of the two journal modules on the recorded Gold and Silver bars. It is needed once after a release that changes a study, not on every update: `scripts/update.sh --history`.

### Fixed bugs
- A unit test of the daily forecast failed between 22:00 and 22:15 UTC, the first quarter-hour of the test data's broker day, when no bar of the new day has closed. The study was right to say NOT AVAILABLE; the test now expects exactly that in that window.
- Acceptance reported `instrument US500 1m availability: engine=True terminal=False` once on 2.5.1, right after a restart (it did not show on the 2.6.0 run: 2044 checks, 0 FAIL). Cause found in the code: when one read of SignalMesh failed or timed out while the instrument list was being built, that timeframe was listed as "not stored" and the whole list was kept for 5 minutes. A failed read is not "no candles": the list now says it is incomplete (`complete`, `failed_reads` in `/api/terminal/instruments`), is kept for 15 seconds only, and the next read asks SignalMesh again for just the missing parts. Acceptance waits for the complete list. Not yet confirmed on the box that this was the cause of that one FAIL.

### Outstanding issues
- **Not yet seen on production data.** Checked on test data and seeded series only.
- **The first Wolfe and Elliott rows will be BACKFILL.** On its first pass the recorder reads the stored bars and records the setups already in them; they are labelled BACKFILL and their hit rate is shown apart from LIVE, as for the daily forecast. Setups made in the first 120 loaded bars are not recorded (the walk has not settled there).
- **Elliott's entry and horizon are the terminal's own rule** (Pine names neither): entry at the close of the bar that made the stage, horizon twice the bars the count has taken. The journal will show whether they are any good.
- **R is a simple measure**: the first target counts as banked, and a forecast that expires after entry has no R because the scorer records no exit price at expiry.
- The recorder now also reads 1h and 4h bars of every instrument, every five minutes — about 60 more read-only requests to SignalMesh per five minutes.
- **A pattern is an interpretation.** Pivots are confirmed 5 (Fibonacci, VWAP anchors), 8 (Elliott) or 10 (Wolfe) bars late; the newest pivot can be replaced by a more extreme one, which makes a new entry and never edits an old one.
- **Volume is tick volume.** Anchored VWAP and the volume profile show activity, not traded size; on instruments without tick volume they read NOT AVAILABLE.
- The studies use the chart's own timeframe and the 500 newest closed bars; a separate analysis timeframe per study, bullish-only / bearish-only filters and history of finished patterns on the chart are not built.
- Elliott's alternative count is a second reading of the same pivots, not a ranked probability. Wave extensions are shown as ratios only.
- GitHub's automatic check did not start on any commit since 2.6.0's feature commit; the full check passed in the development sandbox.

## 2.6.0 — 2026-11-11

### Changes
- **Forecasting studies in the chart's "indicators" menu** (step 2 of the forecasting plan). Click *indicators*: the list now has a "Forecasting studies" section. Each entry is its own ON/OFF switch, off by default, remembered in the workspace.
- **Daily forecast — top / bottom (ADR)**: two dashed lines on the chart, today's projected top and bottom, ported from the Metal Hunter V15 Pine script. ADR is the mean range of the last 14 completed days; top = today's low + ADR, bottom = today's high − ADR, snapped to a nearby 4h swing or the previous day's high / low. Options: top + bottom, top only, bottom only, and history (the finished days' lines).
- **Asset ranking table — room left today**: every instrument SignalMesh stores, ranked like the MH15 PLUS rotation ladder: rank, asset, ADR used %, day move in % of ADR, state (FRESH / MOVING UP / MOVING DOWN / NEAR FULL / DONE), what to do, score, and a GO TRADE line naming the asset with most room. Click a row to open that chart.
- **A read-only report on the chart**, like an indicator's table: forecast top and bottom with how they were derived, ADR, used %, status, room left, confidence, and outlooks for the day, week, month and 3 months (6 months reads UNKNOWN: not enough stored history). It folds away; the lines stay.
- **A measurable scenario**: when the day's range first reaches ADR on a closed 15m bar, the report shows one fade scenario with entry, SL, TP1, TP2, R:R, invalidation and horizon, each labelled HYPOTHETICAL ANALYSIS LEVEL, and it is recorded in the Forecast Journal and scored. This is the first study that writes to the journal.
- **Method panel** (ⓘ method): how each value is calculated, from which closed bars, and when.
- Confidence reads UNKNOWN until the journal holds 20 scored forecasts for that symbol; then the measured hit rate with its sample size.
- The price axis makes room for the two forecast lines while the study is on.
- Acceptance recomputes ADR and today's high / low from the engine's own closed candles and compares them with the study.

### Fixed bugs
- Acceptance reported 28 FAIL on 2.5.1 (ETH, LTC, SOL, XRP: `market.last_bar_ts engine=20:00 terminal=19:45` and the values measured on that bar). Cause: a 15m bar closed between the script's read of the engine and its read of the terminal, which reuses one upstream answer for 15 seconds. The terminal was showing the engine's own values from seconds earlier, not wrong ones. The script now reads a symbol that differs a second time, both sides, after the cache lifetime, and fails only if the difference survives (the same rule 2.2.1 introduced for signals).
- The indicators menu now closes with Esc.

### Outstanding issues
- **Not yet seen on production data.** Checked on test data and seeded series only; the recorded Gold / Silver check runs on the box with `scripts/export_history.sh`.
- **The day is the broker's (the stored daily bars open about 22:00 UTC), not TradingView's 17:00 New York day.** ADR, "today" and the previous day can differ from the Pine script by those hours.
- **Found in the Pine script:** its "top done" and "bottom done" tests are the same condition, so its "TOP IN" and "BOTTOM IN" texts can never appear — it always says "BOTH SIDES DONE". The terminal keeps Pine's status and adds which extreme completed the range. The Pine file is unchanged.
- **The fade scenario's stop and targets are the terminal's own rule** (Pine names none): stop a quarter ADR beyond the day's extreme, targets a quarter and a half ADR back, expiry at the end of the broker day. They exist so the statement can be measured; they are not advice.
- Pine's event mode (hand-set event clock) is not ported: a full day reads DONE, never EXPANSION.
- The ranking is not a forecast and is not journalled. Sessions use fixed New York hours.
- On the two days a year the broker's day start shifts by an hour, a day's scenario may be recorded a second time as BACKFILL.
- The first pass after deployment records the scenarios of the days already in the stored 15m bars as BACKFILL; LIVE records start with the next full day.
- Fibonacci extensions, anchored VWAP, Wolfe wave, Elliott wave and volume profile are steps 3 to 5.

## 2.5.1 — 2026-11-11

### Changes
- `scripts/export_history.sh` now only writes the Gold and Silver candle files into the git-ignored `history-export/` folder on the box, runs the scorer's no-lookahead check on those real bars inside the terminal container, and prints a short summary to paste back. The files never leave the box.
- New rule, enforced by a test: the box scripts never use git, never contact GitHub and never ask for a password, token or key. The box only pulls.
- New rule, enforced by a test: no production data (candle history, journal, backups) is ever committed — this repository is public. The recorded-history check therefore runs on the box, not in the repository's test suite.

### Fixed bugs
- 2.5.0's export script tried to send the exported files to GitHub from the box and asked for a GitHub password. It was cancelled before anything was sent; nothing was committed or pushed. That step is removed.

### Outstanding issues
- The journal is empty on production until the first forecasting study is released (step 2); every hit rate and confidence reads UNKNOWN.
- The export and its on-box check have not been run on the box yet.
- Unchanged from 2.5.0 otherwise.

## 2.5.0 — 2026-11-11

### Changes
- **Forecast Journal** — a new Toolbox tab and the terminal's first own store. Every forecast a terminal study makes is recorded once, at the closed bar it was made on, with its entry zone, stop-loss, TP1, TP2, invalidation and expiry already fixed. The record is append-only: the database itself refuses every edit and every deletion.
- **Scoring from closed candles only** (score-v1): each forecast is later marked TP1 hit, TP2 hit, SL hit, invalidated or expired, with the bar that decided it. A bar that touches both the stop and a target is scored as the stop.
- **Hit rates with the sample size**, separate per module, symbol and timeframe (Gold and Silver are never pooled): under 20 finished forecasts is labelled LUCK, 20–99 SMALL SAMPLE, 100 or more JUDGEABLE. Forecasts recorded live and forecasts calculated later from stored bars (BACKFILL) are counted apart.
- **Recording happens on the server** at every closed bar, for every instrument, whether or not its chart is open — losses exactly like wins.
- The journal is one file on the terminal container's own Docker volume. It is not SignalMesh's database and nothing is written to SignalMesh. It survives every redeploy and is copied to `backups/` on the box before each one (`scripts/journal_backup.sh`, run by `scripts/setup.sh`).
- `scripts/export_history.sh`: a read-only export of closed Gold and Silver candles (M15, H1, H4, D1) for the tests, with account numbers removed.
- `docs/FORECASTING_PLAN.md`: the plan for the forecasting studies and the decisions taken.

### Fixed bugs
- None.

### Outstanding issues
- **The journal is empty on production and stays empty until the first forecasting study is released (step 2).** No study records yet, so every hit rate and every confidence reads UNKNOWN. The scorer has been checked on test data only.
- The scorer's no-lookahead test has run on seeded series only. Its run on recorded Gold and Silver history waits for `scripts/export_history.sh` to be run on the box.
- Backups stay on the box; copying them elsewhere is manual.
- If the terminal is stopped for longer than SignalMesh's stored history of a timeframe reaches back, an open forecast from before the gap cannot be scored and stays open, labelled as not covered.
- Unchanged from 2.4.0: Smart Money Concepts not adjustable; DEMO / LIVE, used margin and margin level wait for platform change B.

## 2.4.0 — 2026-11-11

### Changes
- **Smart Money Concepts overlays on the chart**, each with its own ON/OFF switch and its own analysis timeframe (M5, M15, M30, H1, H4, D1, W1 — the chart's own or a higher one): Support & Resistance, Fair Value Gaps, Break of Structure, Change of Character, Order Blocks, Liquidity (buy-side / sell-side, equal highs and lows, previous day, week and session extremes, sweeps), Inducement.
- Toolbar "SMART MONEY CONCEPTS": show all, hide all, reset, bullish only / bearish only, history (resolved structures), zone opacity, and a method panel listing how each overlay is calculated, from which closed bars, and when. Choices are remembered.
- Every overlay carries its timeframe label and its state: FVG fresh / partly mitigated / mitigated; order block fresh / tested / invalidated with strength in ATR; liquidity unswept / swept (wick) / broken (close); BOS and CHoCH confirmed, with the next unconfirmed level dotted; internal structure marked `i`.
- These are the terminal's own display-only studies (smc-v1), calculated from SignalMesh's stored closed candles. They are not SignalMesh engine output and not the Pine sensor's structure, and they change no recommendation, entry, stop-loss, take-profit, confidence, order or statistic.

### Fixed bugs
- None.

### Outstanding issues
- Not yet seen on production data; the overlays have been checked on test data and seeded random series only.
- Weekly structures are built from closed daily bars (SignalMesh stores no weekly bars). A timeframe SignalMesh does not store for a symbol shows no overlay and says so.
- Swing detection uses fixed lengths (external 5 bars, internal 2); they are not adjustable yet.
- S/R zones and equal-high / equal-low grouping are re-clustered at each bar close from confirmed swings; the swings, breaks, gaps and blocks themselves do not repaint (tested).
- DEMO / LIVE, used margin and margin level still wait for platform change B.

## 2.3.0 — 2026-11-11

### Changes
- **The chart now moves between bar closes.** The bar that is still forming is drawn after the newest closed bar and refreshed every 2 seconds, with a live price in the toolbar. Source 1: SignalMesh's own live chart feed (the bot box bridge behind `/chart/candles.json`, forming bar plus bid/ask), read with your own SignalMesh login. Source 2, when that feed is not LIVE: the forming bar is built from stored closed 1m bars and moves once a minute. The chart header says which source is in use, or why there is none.
- The forming bar is display only: a lighter-coloured bar, switchable with the "live bar" box, never part of the closed series, the indicators, the decision, the levels or acceptance.

### Fixed bugs
- None beyond 2.2.1.

### Outstanding issues
- Not yet seen in production: whether the live bridge answers LIVE on the box, and how it compares with MT5 side by side.
- With the bridge the bar updates every 2 seconds, not tick by tick; without it, once a minute. MT5's own tick speed needs a streaming quote feed, which SignalMesh does not have.
- No live bar through the operator key (acceptance runs without a browser login, so it reports NO_SESSION for the live feed).
- Separate accounts and signal-to-trade links wait for platform 5.201; DEMO / LIVE, used margin and margin level wait for platform change B.

## 2.2.1 — 2026-11-11

### Changes
- Signal information understands the statuses `closed` and `cancelled` (SignalMesh's own words): a closed signal reads "SignalMesh reports CLOSED — no broker trade is linked", with stages C and E marked REPORTED BY SIGNALMESH, never as a broker fact.

### Fixed bugs
- Acceptance reported 2 FAIL on the 2.2.0 deployment (`signal ….status: engine='closed' terminal='executed'`). Cause: two signals changed status between the script's read of the engine and its read of the terminal, which reuses one upstream answer for 15 seconds. The terminal was showing the engine's value from seconds earlier, not a wrong one. The script now re-reads both sides after the cache lifetime when a signal differs and fails only if the difference survives.

### Outstanding issues
- Unchanged from 2.2.0.

## 2.2.0 — 2026-11-11

### Changes
- Decision panel: **Latest brain plan** — the same plan the SignalMesh /brain-view page shows (newest pending / approved / executed signal for the symbol): direction, grade, Entry, SL, TP1, TP2, signal id, origin, timeframe, age, LIVE or STALE. Click the id for the full signal information.
- Decision panel: **Desk lanes** — Scalp, Intraday, Session and Swing from the SignalMesh /desk page, reduced to the plan: order type and Entry / SL / TP1 / TP2, or what blocks the lane. Marked PAPER.

### Fixed bugs
- None.

### Outstanding issues
- The brain plan's age is counted from when SignalMesh stored the signal; the /brain-view page counts from the sensor's own fire time, which the read API does not return, so the two ages can differ.
- Separate accounts and signal-to-trade links wait for platform change A; DEMO / LIVE, used margin and margin level wait for platform change B.
- Balance, equity, positions and orders have not been compared with the MT5 terminal by a person.

## 2.1.1 — 2026-11-11

### Changes
- Narrow desktop windows: the side panels give way so the chart keeps its room, and the structure badge and legend step aside when the chart is narrow.
- Production verification of 2.1.0 recorded (see `docs/HANDOFF.md` §4): deployed as build 33, commit 096b715; acceptance 2025 checks, 0 FAIL; screenshots taken on the box.

### Fixed bugs
- The account menu marked both "MT5 Demo" and "MT5 Live" as connected when SignalMesh does not say which an account is. Neither is marked now, and the menu says the type is unknown.

### Outstanding issues
- Production confirmed: SignalMesh has no per-account read route (404), and two MT5 accounts report, so the terminal shows one COMBINED total. Separate accounts need platform change A.
- Production confirmed: trade rows carry no ticket, account or signal id, so no signal can be tied to its broker trade. Needs platform change A.
- DEMO / LIVE, used margin and margin level are not stored by SignalMesh: NOT AVAILABLE until platform change B is approved.
- Balance, equity, positions and orders have not been compared with the MT5 terminal by a person (and cannot be, per account, while the total is combined).

## 2.1.0 — 2026-11-11

### Changes
- Version identification in the toolbar and status bar: `SIGNALMESH TERMINAL | V2.1.0`, build number, git commit, environment (PRODUCTION / STAGING / LOCAL), data kind, build time and deployment time. Click it for the full build details and this history.
- The build identity is computed from the git checkout while the image is built; nothing is typed by hand. The browser bundle carries its own copy and warns if it differs from the server's.
- `scripts/screenshots.sh`: takes the standard screenshot set from the running terminal itself (desktop, full-screen chart, Account Information, Active Signals, Trade History). Every screenshot shows the version, commit, environment and data kind in the toolbar.
- Lifecycle wording: B1 is the engine council's approval; B2 is your own order approval.
- `docs/PLATFORM_READ_ROUTES.md`: what SignalMesh 5.200 stores and what its read API returns, with the proposed read-only platform change.

### Fixed bugs
- Open positions and pending orders are asked for by status, so an old position that is still open cannot fall off the newest-200 journal list.

### Outstanding issues
- Carried into 2.1.1 (deployed and verified in production on 2026-11-11, build 33, commit 096b715).
- SignalMesh 5.200 has no per-account read route: the terminal shows the portfolio total (COMBINED when several accounts report). Needs platform change A.
- DEMO / LIVE, used margin and margin level are not stored by SignalMesh: NOT AVAILABLE until platform change B is approved.
- A signal cannot be tied to its broker trade until `GET /api/v1/trades` returns the signal id (platform change A).
- Balance, equity, positions and orders have not been compared with the MT5 terminal by a person.

## 2.0.0 — 2026-11-10

### Changes
- Flexible workspace: Market Watch, Decision panel and Toolbox hide, show and resize; full-screen chart; layout saved in the browser; Reset layout.
- MT5-style look: M1…D1 buttons, Toolbox tabs along the bottom edge, status bar.
- Phone layout with a bottom navigation bar.
- Chart: scale and scroll controls, fit all, 300/500/1000 bars, UTC bar timestamps, clickable signal markers, indicator slot (two moving averages, off by default).
- Signal information: origin field by field, validation, invalidation, five lifecycle stages.
- Account selector, Account Information, Open Positions, Pending Orders.
- Ten Toolbox tabs; SignalMesh recommendations kept apart from broker records.
- Execution adapters for MT5 and cTrader prepared and disabled.

### Fixed bugs
- None (first V2 release).

### Outstanding issues
- Never deployed on its own; superseded by 2.1.0.

## 1.0.0 — 2026-11-10

### Changes
- First terminal: read-only adapter, Market Watch, chart, SignalMesh decision panel, seven bottom tabs, automatic instrument discovery, same login as SignalMesh, acceptance script.

### Fixed bugs
- See `docs/HANDOFF.md` §5 (the laws each cost a user-visible fault).

### Outstanding issues
- Fixed-width dashboard layout; no signal origin view; no account panel; no version shown.
