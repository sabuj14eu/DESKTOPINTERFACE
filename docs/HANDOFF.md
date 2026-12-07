# HANDOFF — the SignalMesh Terminal window (V2 written 2026-11-10; forecasting state added 2026-11-11, platform 5.201)


> **2026-12-07 (about 15:30 UTC) — CLOSED FOR THE WEEK at Shyam's word ("make close for week and make handoff"). THE BOX RUNS 2.30.1 at `7675020` (WITNESSED: his paste — `terminal 2.30.1 7675020`). Deployed branch `claude/vibrant-albattani-kxhfwv`; this note is docs only — if the branch head is ahead of `7675020` by this note, the box needs NO update for it. READ THIS FIRST; the notes below it are the day's history.**
>
> **What works, witnessed on the box (7 Dec, 15:05 UTC).** Telegram ON: 9 delivered, 0 failed, 0 too old since the 2.30.1 restart. **The first two Smart Money lines reached Telegram: `smc-ob` VIX 1h LONG and US500 1h SHORT**; ZigZag lines on 15m and 1h beside them. Smart Money (`smc-ob-v1`) records on 15m and 1h for every instrument by itself — no switch, no open browser — and sends on 1h only. Acceptance at 2.30.0: 4,426 checks, 0 FAIL, four gates PASS.
>
> **NOT KNOWN — the first thing to witness next week, before any other word:**
> 1. **The "screenshots / chart checks" step FAILED in the 2.30.0 update** (`✖ … these steps reported a failure: screenshots / chart checks`, a `Node.js v26.13.0` crash line at the log's end). Its error text has never been seen: both pastes held only the last line. The same script passes here on test data (31 pictures, every UI line PASS) and passed on the box at 2.29.1. Whether it failed again at 2.30.1 is not known. Note the Node version: the throw-away Playwright image is pulled by tag and its Node moved; that is a suspect, not a finding.
> 2. **How the 2.30.1 update ended.** Its last line was not in the paste.
>
> Read-only block for both (hand it over as it is; it changes nothing):
> `cd /srv/signalmesh-terminal && tail -n 5 update-2.30.1.log; echo "--- 2.30.1 error"; grep -n -B 25 "^Node.js v" update-2.30.1.log | head -n 40; echo "--- 2.30.0 error"; grep -n -B 25 "^Node.js v" update-2.30.0.log | head -n 40`
> Ask him to paste ALL of it, from the first line. The key travels in a request header and is not in that text.
>
> **Shyam's plan and the honest answer to it.** "After one week we will take all who win strategy then make brain v6." One week is under 20 finished plans per strategy and symbol for most of them: luck by the Evidence Law (n<20 luck, about 100 to judge). After a week the journal can show which recorders work and the counts, with n beside every number, LIVE rows only, BACKFILL never pooled — it cannot rank strategies. Say it each time. Brain v6 is the bot window's and his; the Terminal supplies numbers, never a decision.
>
> **His decisions this week (do not re-ask):** Smart Money is a PLAN — "15m and 1h: display SL, TP, entry and message 1H only … I entry only 1H". One Smart Money switch. The Indicators list stays short; long text lives in each study's `ⓘ method` window. No false data, no untested code: "please do not make any false and error code".
>
> **Open — each needs his word; change nothing without it:**
> - **ZigZag still sends on 15m, 1h and 4h.** Asked three times whether he wants 1h only; no answer. (`SMT_TELEGRAM_JOURNAL_TIMEFRAMES=smc-ob:1h,zigzag-pullback:1h` would do it — a box `.env` line, his to decide.)
> - **gap-v2 is not clean on real bars**: at the week's open far more "down" than "up" (the opening spread on bid bars), FX "filled" just after the first hour, crypto gapping across a Friday-evening break. 45 minutes and 4 bars are his numbers. Exact needs the per-bar spread asked of the platform (`MESSAGE_TO_PLATFORM_2026-12-06_B.md` §4, repeated 7 Dec). **The gap PLAN `gap-fill-v1` is NOT built and must not be built on gap-v2 as it stands.**
> - **`smc-ob-v1` has no smallest size**: some 15m plans are smaller than a spread. A size condition is a new rule = `smc-ob-v2`, never an edit. Every number of the rule is the Terminal's own choice (RELEASES 2.30.0).
> - Older, unchanged: `/signals/{id}` first-row read and the `linked_trade` / `_v18_accounts` joins by arm; `?door=brain`; the brain's last rows under PLAN WAIT; "gates NOT BUILT" to the System page; two-entry scoring; `scripts/parity.sh` while TradingView still fires (its end date is NOT KNOWN); `/api/terminal/performance` first read 3.85 s (measured, not changed).
>
> **Other windows.** Platform: its note of 7 Dec is answered (`docs/MESSAGE_TO_PLATFORM_2026-12-07.md` — nothing changes here; the Terminal shows no hit-check number). Shyam carries notes between windows by hand; a note not given to him as text has not been sent.
>
> **A test that raced the clock (fixed in this note's pull request, test only).** One CI run of the docs-only handoff commit failed `a forming bar is drawn after the newest closed bar` at 15:30:00 UTC: the browser check read the chart's forming bar, a 15m bar closed, then it read the candles route — equal times. `web/e2e/workspace.mjs` now gives the chart its next poll before judging. The retry path itself has NOT been exercised (it needs a bar close inside the two reads); the normal path passes. Not a product fault; nothing on the box changes.
>
> **How he works.** Short plain lines, no jargon. He runs one guarded block and pastes the result; often only the end of it — ask for the whole paste when the top matters. He said he is short of usage tokens: answer briefly, no repeated questions. Every update block is written only after a live read-only witness (LIVE BEFORE COMMAND) and guards branch, head and a clean tree. Work on `claude/festive-fermi-h2d1w0`, draft pull request into the deployed branch, merge only on his word.
>
> **2026-12-07 (about 14:30 UTC) — 2.30.1 IS MERGED (PR 60) ON SHYAM'S WORD ("Merge and give 2.30.1 final"). NOT ON THE BOX until his paste says so; the update block expects the box at `1c72b68`. OPEN AND NOT EXPLAINED: the 2.30.0 update's "screenshots / chart checks" step FAILED on the box (a Node.js crash line at the log's end; error text not seen). It passes here on test data. The 2.30.1 update runs it again and the read-only block prints the error lines of both logs — READ THEM BEFORE SAYING ANYTHING. Witnessed 14:03 UTC: Telegram delivered 6 ZigZag lines, 0 failed; the one too-old fire WAS the NVDA 1h Smart Money plan (recorded 11:44 for a bar closed 11:00, during the update). No Smart Money line has been sent yet. He asked whether he must switch the indicator on: NO — the recorder runs on the server for every instrument; the switch only draws. He said he has no tokens left: keep answers short. READ THIS FIRST.**
>
> **2026-12-07 (about 12:20 UTC) — THE BOX RUNS 2.30.0 at `1c72b68` (WITNESSED: Shyam's paste — `terminal 2.30.0 1c72b68`; acceptance 4,426 checks 0 FAIL, four gates PASS; journal restore rehearsal all OK). THE UPDATE'S LAST LINE WAS NOT IN THE PASTE (the log ended at the screenshots step when he read it) — asked for `tail` of `update-2.30.0.log`. 2.30.1 (one script, `acceptance.sh`) IS ON THE WORK BRANCH, PR 60 DRAFT, NOT MERGED — needs his word. READ THIS FIRST.**
> **Witnessed in the same paste.** Telegram ON, worker running; `sends for: ['zigzag-pullback', 'smc-ob']`, `timeframe limits: {'smc-ob': ['1h']}` — the box `.env` does NOT override the module list. Counts since the restart: delivered 0, too_old 1, not_live 122, not_selected 113. `smc-ob`: recorder knows it; rows 15m BACKFILL 111, 15m LIVE 1, 1h BACKFILL 122, 1h LIVE 1; 31 symbols. The one LIVE 1h plan (made bar closed 11:00 UTC) was recorded about 50 minutes later, after the update's restart — most likely the one too_old (NOT witnessed: the next block prints Telegram's `recent`). **No Smart Money line has reached his phone yet.** 122 BACKFILL 1h plans over about 200 recordable 1h bars and 31 symbols = roughly 10 to 15 Smart Money lines a trading day once live — an estimate, told to him as one.
> **2.29.1's "acceptance" failure explained as far as the log allows:** its log has no FAIL line and no totals line — the checker stopped early and `acceptance.sh`'s filter threw the reason away. What stopped it is lost. Fixed in 2.30.1 (keeps the output; no totals line = `FAIL acceptance STOPPED EARLY` + the last 15 lines).
> **Seen, not changed (his word needed):** some 15m Smart Money plans are smaller than a spread (an FX cross: about two pips entry to SL). ZigZag still sends on 15m / 1h / 4h — asked twice, no answer.
>
> **2026-12-07 (about 12:00 UTC) — 2.30.0 IS MERGED (PR 59, deployed branch head `1c72b68`) ON SHYAM'S WORD ("Merge and give final command and unsubscribe"). NOT ON THE BOX until his paste says so. The update block handed to him expects the box at `dcb00db` (witnessed 7 Dec) and the pull to land on `1c72b68` — MERGE NOTHING ELSE INTO THE DEPLOYED BRANCH BEFORE HIS PASTE, or that block stops. The read-only block after it prints: version, Telegram `journal_modules` / `journal_timeframes` (if the box `.env` names the modules itself, `smc-ob` is missing there and Smart Money sends nothing), the `smc-ob` journal rows by timeframe and origin with the newest ten, and the FAIL lines of both update logs (2.29.1's acceptance failure is still unexplained). PR 59 is unsubscribed at his request. He did not answer whether ZigZag should send on 1h only — it still sends on 15m / 1h / 4h. READ THIS FIRST.**
>
> **2026-12-07 (about 11:45 UTC) — THE BOX RUNS 2.29.1 at `dcb00db` (WITNESSED: Shyam's paste after the update — `terminal 2.29.1 dcb00db`). ITS UPDATE ENDED "these steps reported a failure: acceptance" — THE FAIL LINES WERE NOT PASTED, THE CAUSE IS NOT KNOWN (ask: a read-only grep of `update-2.29.1.log` for FAIL). 2.30.0 IS BUILT ON THE WORK BRANCH (PR 59, draft), NOT MERGED — IT WAITS FOR HIS WORD ON THE SMART MONEY RULE'S NUMBERS. READ THIS FIRST.**
> **His decisions (7 Dec):** Smart Money = a PLAN, "15m and 1h: display SL, TP, entry and message 1H only … I entry only 1H"; and of the Pattern-studies paragraphs in the Indicators list: "remove this and write method … save space for indicator list". **Built in 2.30.0:** (1) one Smart Money switch = six parts + the plan (`smc.ts` `SMC_TOGETHER`, `SMC_PLAN_ID`); (2) Strategy 5 `smc-ob-v1`, module `smc-ob`, 15m + 1h (`strategies.py` `smc_order_block`; rule and every chosen number in RELEASES 2.30.0); (3) Telegram per-module timeframes (`SMT_TELEGRAM_JOURNAL_TIMEFRAMES`, default `smc-ob:1h`; `telegram.py` `parse_timeframes`); (4) the paragraphs moved into `PatternMethod` "On the chart". The rule's numbers are the Terminal's own choice — I promised to show them to him before it reaches the box: do not merge before his "yes". **ZigZag still sends on 15m / 1h / 4h** — asked him whether he wants 1h only too; not changed.
> **From the same paste.** Telegram: ON, worker running, 1 delivered, 0 failed, 8 not selected. Whether the box `.env` sets `SMT_TELEGRAM_JOURNAL_MODULES` itself is NOT KNOWN (if so `smc-ob` must be added there — the next read-only block prints `journal_modules` and `journal_timeframes`). **gap-v2 first real read:** 31 instruments — GAP DOWN 20, GAP UP 6, FLAT 5. No coloured FX tag, but several FX pairs read "filled" at the 5th bar (the rollover hour kept the spread wide the whole hour — four bars was one short), and crypto is not NO BREAK: the stored bars have a break of 45 minutes or more on Friday evening, and every crypto read GAP DOWN across it. Twenty down against six up is the spread's signature on bid bars. NOTHING CHANGED: 45 min and 4 bars are his numbers; exact needs the platform's per-bar spread (note B §4). `gap-fill-v1` still waits.
> **Platform's note of 7 Dec** (Sniper-System `docs/MESSAGE_TO_TERMINAL_2026-12-07.md`): read; nothing to change here — the Terminal reads no EA time from a payload, shows no hit-check number, and treats `signal_id: null` as "no link". Answer: `docs/MESSAGE_TO_PLATFORM_2026-12-07.md`.
> **"After one week take all who win → brain v6":** one week is under 20 finished plans per strategy and symbol = luck. Say it each time, n beside every number. Brain v6 is the bot window's and his.
>
> **2026-12-07 (about 08:15 UTC) — 2.29.1 IS MERGED (PR 58, deployed branch head `dcb00db`) ON SHYAM'S "yes" (6 Dec, about 23:45 UTC). WHETHER IT IS ON THE BOX IS NOT WITNESSED: the update block and a read-only block (gap-v2 on real bars, Telegram counts) were handed to him; no paste has come back. The update block's guard expects the box at `b9edaca` and the pull to land on `dcb00db` — MERGE NOTHING ELSE INTO THE DEPLOYED BRANCH BEFORE HIS PASTE, or that block stops without a word. READ THIS FIRST.**
> **His words with the yes:** "One Smart Money switch also send telegram message. after one week we will take all who win strategy then make brain v6". (1) **The one Smart Money switch is BUILT on the work branch, not released:** Indicators list → Smart Money, one checkbox for the six parts he named (S/R, FVG, liquidity, CHoCH, order blocks, BOS; inducement keeps its own switch only) — `smc.ts` `SMC_TOGETHER`, `smcTogether`, `smcTogetherState`; full check green. (2) **"also send telegram message" is NOT built and is HIS decision first:** smc-v1 is display only — no entry, SL, TP, nothing recorded — so there is nothing to send and nothing to score. Asked him: a recorded PLAN (a new versioned journal module, as ZigZag is: after a BOS with the trend, LIMIT at the order block, SL behind it, targets — the numbers shown to him before the build), or a NOTICE only (a line on CHoCH / BOS / sweep, cannot be scored), and on which timeframes. No answer yet (the question dialog closed unanswered when the session's worker restarted). (3) **"after one week take all who win":** tell him plainly each time — one week is under 20 finished plans per strategy and symbol for most of them = luck by the Evidence Law; a week can rank nothing, it can only show which recorders work. Brain v6 is the bot window's and his; the Terminal supplies the journal's numbers with n beside each.
>
> **2026-12-06 (about 23:40 UTC) — THE BOX RUNS 2.29.0 at `b9edaca` (WITNESSED: Shyam's paste — `update finished … every step ended without a failure`, `terminal 2.29.0 b9edaca`). TELEGRAM IS ON (witnessed: `telegram_env.sh` wrote both keys, `telegram test: DELIVERED · message_id 9233`, and at 23:06 UTC a REAL line reached his phone — ZigZag BUY LIMIT, GBPJPY 1h, `bar closed 23:00 UTC · sent 6 min after`; he pasted it). No V18 indicator fire line has been seen yet. 2.29.1 IS BUILT ON THE WORK BRANCH, NOT MERGED — IT WAITS FOR HIS WORD. READ THIS FIRST.**
> **Why 2.29.1: gap-v1 was FALSE on real bars.** The first box read showed every FX pair GAP DOWN at the week's open (opposite legs included) and most altcoins too, BTC / ETH flat. The stored bars are BID bars; a wide opening spread lowers the bid and v1 called it a gap; and a broker day boundary is not an open (crypto trades through it; for a share it falls inside the session). `gap-v2` (`gaps.py`): a gap needs a BREAK in trading of 45 minutes or more; NOT CONFIRMED for the first four closed 15m bars (grey `gap?` tag, grey line); a gap that fills inside that hour is never confirmed and gets no tag; a market with no break reads NO BREAK; no daily bar and no day boundary is read. The two numbers (45 min, 4 bars) are CHOSEN, not measured — his to change. NOT SEEN ON REAL BARS: the first read is the read-only block after the update. The spread itself is still unknown (asked of the platform: per-bar spread, `MESSAGE_TO_PLATFORM_2026-12-06_B.md` §4).
> **From the same paste.** (1) **Daily top / bottom (`daily-forecast`, LIVE rows only):** 30 symbols, 213 finished: TP1 first 94 (44%), TP2 44 (21%), stopped before TP1 76 (36%); average about +0.19 R over the 170 rows that carry an R (computed from the per-symbol means as printed — rounded). Every single symbol is under 20 rows = luck (largest 12). About two weeks, correlated instruments. Verdict told to him: the recording works, the result is NOT PROVEN, nothing can be said per symbol; BACKFILL is never pooled with LIVE. (2) **Calendar:** released 103 · with an actual 0 · MT5 block NEVER · MT5 events 0 — the platform's (note B §4). (3) **Speed:** every route fast except `/api/terminal/performance` first read 3.85 s (0.02 s cached) — measured, NOT changed. (4) **Market clock:** metals / indices / oil first bar of the week is the 23:00 UTC bar, the platform's clock opens them 22:00 UTC (note B §2). **The gap PLAN (`gap-fill-v1`) he asked for is NOT built and must not be built on gap-v1**: wait for gap-v2 on real bars, then his "yes" with the rule's numbers. **One Smart Money switch: not built.**
>
> **2026-12-06 (about 22:45 UTC) — 2.29.0 IS MERGED (PR 57, deployed branch head `b9edaca`). NOT ON THE BOX until Shyam's paste says so. ASKED AFTER THE MERGE, NOT BUILT — each needs his word:** (a) **a gap PLAN with entry / SL / TP, recorded, so its performance can be seen** (his words: "gap indicator will show next time trade entry, sl, tp … and record so we can see performance"). Today's gap indicator is a fact about the open with a fill level, no plan, nothing recorded. Proposed to him as a NEW versioned journal module `gap-fill-v1` (after the day's first 15m bar closes: gap up = SELL at that close, gap down = BUY; TP1 half the gap, TP2 the prior close; SL beyond the first bar's extreme; expires at the day's end; LIVE rows only are evidence; unproven). The rule's numbers are his decision — build nothing before his "yes". (b) **"check daily top and down work not false"** — the Daily forecast top / bottom is already journalled (module `daily-forecast`); its measured LIVE numbers were asked from the box in the update's read-only block and were NOT SEEN when this was written. Say nothing about whether it works before reading them. (c) **one switch for the Smart Money parts together** (S/R, FVG, liquidity, CHoCH, order blocks, BOS — today seven switches and a "show all" button in the SMC bar) **and an indicators list that scrolls** (the scroll is in 2.28.0: `.ind-menu` max-height 76vh — it reaches him with this update; check it on his screen). He wrote "in future … think": answered with a recommendation, not built.
>
> **2026-12-06 (about 22:30 UTC) — 2.29.0 BUILT. THE BOX RAN 2.27.0 at `d77b127` WHEN LAST WITNESSED (Shyam's paste, about 21:35 UTC, and his screenshot of 22:06 UTC: `V2.27.0 · build 191 · d77b127`): branch `claude/vibrant-albattani-kxhfwv`, 0 uncommitted tracked files, container healthy, v18.12 fires 45 LIVE + 56 BACKFILL, 5 of 96 ids on two symbols, 0 rows sharing symbol + tf + id. READ THIS FIRST.** 2.28.0 is merged (PR 56) and was NOT on the box at that paste. 2.29.0 adds, all asked by Shyam on 6 Dec: (1) **gap up / gap down** on the Market Watch (`gaps.py`, gap-v1, `/api/terminal/gaps`) and as a chart indicator of its own (Indicators → Gaps, `gapStudy.tsx`, `/api/terminal/gaps/history`; an open gap is drawn until filled, a filled one leaves the chart); (2) **`scripts/telegram_env.sh`** — copies the bot token and chat id from another `.env` on the box into the terminal's, never shown; Shyam APPROVED setting the Telegram env ("you have approval set env for telegram message send"), the bot window named the source (v7's own `.env`, keys `TELEGRAM_TOKEN` / `TELEGRAM_CHAT_ID` — read from code, not from the box: run `--check` first and read the counts back); (3) **speed**: hashed assets cacheable, gzip, `scripts/speed.sh` to measure routes; (4) **parity script fixed** (id AND symbol, brain door's Pine rows; `scripts/parity.sh`). **Answers received 6 Dec:** bot window — the arm is `system` (`v7` / `BSv7`, id `v7-<id>`; brain close rows `v18` with `sender_system`); the EA's single-hyphen SELL id is the meant one; platform — 5.257 gives `/signals` rows `sent_signal_id`, `shared_id`, `door`, `sender`; `/trades.signal_id` joins `/signals.signal_id` (the unique row key); rows before 5.257 are not repaired (do not score them). Shyam said "UI update done" for the platform — NOT WITNESSED here. **News actuals:** not the terminal's to fix — the feed carries none; the MT5 calendar export is the platform's and was not compiled by its 3 Dec record (`docs/MESSAGE_TO_PLATFORM_2026-12-06_B.md`). **Seen on his 22:06 UTC screenshot, not fixed:** GOLD / SILVER / indices read `MARKET QUIET (inferred)` on Sunday 22:06 UTC with the last bar two days old — SignalMesh's market clock seems to open them at 22:00 UTC; when their first bar of the week arrives is now printed by gap-v1 (`open_bar_utc`, `first_bar_late_min`) — read it after the update before saying anything to the platform. **Still open, each needs his word:** `/signals/{id}` first-row read and `linked_trade` / `_v18_accounts` joins (largely answered by 5.257's unique row key — check on the box first); `?door=brain` in `_v18_accounts`; the brain's last rows under PLAN WAIT; "gates NOT BUILT" to the System page; two-entry scoring. **TradingView's end date is NOT KNOWN** (bot window: about 8 Dec; this window's note said about 20 Dec; Shyam has not said) — run `scripts/parity.sh` while it still fires.
>
> **2026-12-06 (about 21:30 UTC) — 2.28.0 BUILT; whether it is on the box is NOT WITNESSED. READ THIS FIRST.** The repository was at 2.27.0 (`d77b127`) when this window opened; nothing here says which version the box runs — ask for a read-only paste (LIVE BEFORE COMMAND) before any update line. Three things, all asked by Shyam on 6 Dec: (1) **Market watch short** — one line a row, a grey price with one word when it is not live, `detail` button for the old rows; (2) **valid only** — a study's finished plan leaves the chart, stays in the table and the journal ("finished plans too" in the indicators menu); (3) **Telegram notices** (`telegram.py`, telegram-notice-v1) — one line for a NEW LIVE v18.12 PULLBACK / SMART SCALP fire and a ZigZag BUY / SELL plan, `WATCH ONLY - NOT TRADED`, OFF until `SMT_TELEGRAM_BOT_TOKEN` and `SMT_TELEGRAM_CHAT_ID` are in the box's `.env` (Shyam types them there; never in chat), proven with `scripts/telegram_test.sh`. **Not one line was sent to a real chat.** The Terminal is the ONE sender of the V18 indicator line; the platform sends the EA's and the brain's (`docs/MESSAGE_TO_PLATFORM_2026-12-06.md`). A note to the bot window asks which key names the arm on a trade row and which EA SELL id spelling is meant (`docs/MESSAGE_TO_BOT_2026-12-06.md`); neither is answered. **Open, none built, each needs Shyam's word:** the platform's notes of 6 Dec A–E (Sniper-System `docs/MESSAGE_TO_TERMINAL_2026-12-06*.md`) — `?door=brain`, three joins by signal id alone (`scripts/v18_parity.py` pairs across symbols and reads 200 unfiltered rows: its counts are not usable as they stand; `/signals/{id}`; `linked_trade` / `_v18_accounts`), the brain's last rows under PLAN WAIT, the two-entry scoring. RELEASES 2.28.0 has the details and the NOT TESTED list. **TRADINGVIEW ENDS IN ABOUT TWO WEEKS (Shyam, 6 Dec: "Terminal should not expire it should stay similar as like tradingview" · "I do not have tradingview subscribers anymore after 2 week").** From about 20 Dec the Terminal is his only chart and its port the only place the V18 indicator runs. **Parity with the Pine can only be measured while TradingView still fires, and `scripts/v18_parity.py` is not usable as it stands — fixing it (arm + id + symbol, `?door=brain&system=v18`, symbol from `raw_payload`) is the most time-critical open item; it needs Shyam's word.** He also asked whether a finished plan should leave the chart; it does by default since 2.28.0 and "finished plans too" in the indicators menu keeps them, as TradingView does.

> **2026-12-02 (late) — 2.24.0 BUILT IN THE WORKING TREE, NOT COMMITTED, NOT ON THE BOX: the simple trade card.** One card (`web/src/components/SimpleTradeCard.tsx`) wherever a trade idea is shown — ENTRY blue, STOP LOSS red, TAKE PROFIT green, distance from the price now, what is lost and won, one sentence, "Do nothing" for an idea that is over, "NOT PROVEN" from the data's own flags. Display only: no engine, level, gate or adapter file changed. What is not covered and why: RELEASES 2.24.0, Outstanding issues. Seen only on the fixture adapter.
>
> **2026-12-02 (20:00 UTC) — 2.23.0 BUILT, NOT ON THE BOX** (official actuals for US events beside the feed's; needs platform 5.244). 2.22.0 IS on the box (Shyam's paste: health reports 2.22.0; its acceptance count line was not seen).
>
> **(earlier note) 2026-12-02 — 2.22.0 BUILT.** 2.21.0 IS on the box (Shyam's paste: update finished, 4366 checks 0 FAIL, history check all OK; the event marks show after a hard refresh — calendar state OK, FRESH, 132-152 events). 2.22.0: the Fibonacci study's entry / SL / TP plan (`fib-plan-v1`: STOP entry at B, SL at C, TP1 1.0 ext, TP2 1.618 ext; own journal module `fib-plan`; the rule is the lead's reading — Shyam's to change) and the event card's "not sent by this calendar feed" for Actual. RELEASES 2.22.0 has the details.
>
> **2026-12-01 (night) — 2.21.0 BUILT, NOT ON THE BOX.** 2.20.0 IS on the box (Shyam's paste: update finished, 4380 checks 0 FAIL, history check all OK). 2.21.0: (1) economic events on the chart, TradingView style (marks on the time axis, card with Actual / Forecast / Prior, News & Events table; SignalMesh's stored calendar); (2) **Brother Sniper v18.13**, the corrected engine as a NEW version beside the unchanged v18.12 port, own record, nothing sent — read `docs/V18.md` (corrections, the gated road to switching the Pine alerts off, the 70 % note); (3) the v18 fires card in the Decision panel (no indicator click needed). Open for Shyam: is the NY-trap rule what he meant; `pb_fill` on or not; Wolfe v2 go-ahead. RELEASES 2.21.0 has the details.
>
> **2026-12-01 (late) — 2.20.0 BUILT, NOT ON THE BOX.** 2.19.0 IS on the box (Shyam's paste 19:30 UTC: update finished, 4379 checks 0 FAIL). 2.20.0: one colour scheme for every study's entry / SL / TP (white / red / green, study tag in the study's colour) — **and it fixes 2.19.0's plan-line colours, which did not paint at all (hex given where r,g,b is expected)**; all eleven studies checked by a repeatable test; Wolfe measured (rare: five strength-10 pivots; entry always 10 bars after point 5) — v1 rules unchanged, **Wolfe v2 designed, NOT built, needs Shyam's go-ahead**: `smc.pivots` at strength 5 for points 1-4 with a simple-mean ATR, the alternating list proven window-independent on sliding windows FIRST, entry on the first close back inside line 1-3 after the turn bar, module `wolfe-wave` / method `wolfe-v2`, a `wolfe_audit` in `audit.py` and `scripts/history_check.py` (the prototype on the ZigZag line found 5× fewer wedges and repainted: 53 of 108 sliding checks disagreed). Also Shyam's five truth points: reporter heartbeat vs broker snapshot time; broker-confirmed vs journal positions; macro READY vs execution READY; six gates pinned NOT BUILT, `place()` untouched; a readiness summary in System Health. RELEASES 2.20.0 has the details. Needs SignalMesh 5.240 for the INVALIDATED word (works without it).
>
> **2026-12-01 — 2.19.0 BUILT, NOT ON THE BOX: Ask AI** (Shyam: "make this ai page … should work in terminal window"). The right panel's second tab; chat, models, scorecard. It calls SignalMesh's own `/ai/*` (platform **5.238**, Sniper-System pull request 147) on the same origin and holds no key. Deploy order: SignalMesh 5.238 first (its runbook AA1 / AA2), then this terminal with the usual detached `scripts/update.sh`. RELEASES 2.19.0 has the details. **The AI reads and explains; it never trades.**
>
> **2026-11-29 ~01:30 UTC — CLOSED FOR THE WEEK: 2.18.1 IS ON THE BOX, acceptance 4,355 checks 0 FAIL, all four gates PASS, history check all OK** (Shyam's paste). SignalMesh 5.235 on the box copies the v18 fires (13 of 13 at 00:56 UTC). Nothing open in this window. The week's job: let v18 record; then judge LIVE rows only (Forecast Journal, SignalMesh `/terminal-signals`, `scripts/v18_parity.py`); Pine alerts stay ON until that comparison is good. Open asks + Pine logic findings: `docs/V18.md` § "Next window" (none approved).
>
> **2026-11-29 ~01:00 UTC — 2.18.0 IS ON THE BOX** (history check all OK; acceptance 2 FAIL = the module list, fixed in 2.18.1, needs `git pull && scripts/update.sh` to land). SignalMesh 5.235 is ON THE BOX and copying (13 of 13). **Read `docs/V18.md` § "Next window" first** — Shyam's open asks (per-asset settings, US100=NAS100) and the Pine logic findings.
>
> **2026-11-28 (late) — 2.18.0, Brother Sniper v18 (read first if you open this repo now).** Shyam asked for the
> TradingView v18.12 Pine as a terminal indicator that records by itself, so the Pine alerts can be retired if it
> proves itself ("cost minimise"). Built on the deployed branch `claude/vibrant-albattani-kxhfwv` (2.17.0) in PR #43.
> What it is, the data, the limits and the audit fixes: **`docs/V18.md`**. Two new local stores of the terminal's
> own (journal modules `v18-pullback` / `v18-smart-scalp`, and `v18_signals.sqlite`); recorder on by default, live
> instruments only. SignalMesh 5.235 (Sniper-System branch `claude/magical-gates-o058sk`) copies the fires with the
> read-only collect key and measures them on `/terminal-signals`. **Parity with TradingView is NOT proven** —
> `scripts/v18_parity.py` on the box, judge LIVE rows only, ~100 to judge. Box setup: one generated key written to
> `SMT_V18_COLLECT_KEY` (terminal .env) and `BB_TERMINAL_KEY` (platform .env), never printed.

## 2026-11-28 (late) — END OF DAY: 2.17.0 ON THE BOX, all checks OK. READ THIS FIRST, then the private box findings
**On the box (witnessed from Shyam's paste):** V2.17.0, commit `fd77297`, branch `claude/vibrant-albattani-kxhfwv`. `update.sh --history`:
4,354 checks 0 FAIL, all four gates PASS, history check all OK — every study (swing setups, zigzag-v2, the four strategies)
0 disagreements on recorded Gold / Silver, prefixes and sliding 500-bar windows.

**Built today, in order:** 2.15.0 swing setups (#37) · 2.16.0 ZigZag (#38) → its repaint found by the box's history check →
2.16.1 zigzag-v2 (#39) · notes (#40) · 2.17.0 the four strategies (#41). Wolfe v1 diagnosed (loses; late entry). Details below
and in `docs/RELEASES.md`.

**Run every long box job DETACHED** (learned today — an SSH drop on Shyam's side killed a half-done update; nothing was lost):
`cd /srv/signalmesh-terminal && git pull && setsid nohup scripts/update.sh --history > update-<version>.log 2>&1 < /dev/null &`
then `tail -f update-<version>.log`; when it says "update finished", ask for `tail -3` of the log and its `FAIL` lines.
The box's clock and logs are **CET (UTC+1)** — convert before any log query.

**SERVER problems found today are NOT written here (this repository is PUBLIC).** They are in the PRIVATE repository
**sabuj14eu/brother-developer · `docs/BOX_FINDINGS_2026-11-28.md`** — read it before touching the server. In short: a
security item, process leaks in programs other than the terminal, and a pending restart; none fixed; each needs Shyam's
explicit go-ahead. The terminal itself is healthy.

## 2026-11-28 (night) — 2.17.0 the four strategies BUILT and MERGED at Shyam's request ("make that 4 then marge and sleep"); NOT on the box
- 2.16.1 is ON THE BOX (Shyam's paste 17:10 UTC: history check all OK, zigzag 0 disagreements on recorded Gold / Silver, 4350 checks 0 FAIL).
- 2.17.0 adds trend-pullback-v1, asia-sweep-v1, break-retest-v1, range-revert-v1 (RELEASES 2.17.0). The "approved, not built" list below is therefore BUILT;
  what remains of it is the score-v2-partial (order management) and Shyam's go-ahead on the box. Next: witness the box, `git pull && scripts/update.sh --history`;
  the new "four strategies" lines of the history check must read OK, 0 disagreements.

## 2026-11-28 (evening) — STATE FOR NEXT WEEK (Fable): what changed today, what is approved, what is open
**Read this first.** Written at Shyam's request ("keep note so next week Fable can see what was updated").

**Releases today (all merged into `claude/vibrant-albattani-kxhfwv`):**
| Release | PR | What | On the box? |
|---|---|---|---|
| 2.15.0 | #37 | `swing-setups-v1`: candle pattern on a confirmed swing (strength 5), entry / SL / TP1 = 1R / TP2, journalled as `swing-setup` | YES (Shyam: "update finished … V2.15.0") |
| 2.16.0 | #38 | `zigzag-v1`: HH/HL/LH/LL + with-structure pullback zone, journalled as `zigzag-pullback` | YES, but its `--history` check FAILED → fixed by 2.16.1 |
| 2.16.1 | #39 | `zigzag-v2`: pivots window-independent (v1 depended on where the 500 loaded bars started = repaint) | **NOT YET — witness the box first (LIVE BEFORE COMMAND), then `git pull && scripts/update.sh --history`; the zigzag line must read OK, 0 disagreements** |

**Verified on the box today:**
- Swing setups on ICMarkets BTC 15m: the 8 newest re-walked by an independent loop against the stored bars — all 8 statuses equal the screen; levels hand-checked.
- **Wolfe v1 diagnosis** (`scripts/wolfe_diagnose.py`): 136 rows. LIVE 60 finished: TP1 reached 45%, SL first 52%; BACKFILL 72: 42% / 54%. 71 detections in 2,159 five-pivot windows; 44 of 93 series none in 500 bars; entry ALWAYS 10 bars after point 5. Verdict: **(b) loses more than it wins, mechanism (c) late entry.** Wolfe v1 unchanged. Every per-symbol group < 20 → LUCK.
- The 2.16.0 history-check FAIL lines themselves were NOT pasted; the cause was reproduced off-box (3 of 96 seeded series). Confirm on the next `--history` run.

**Approved by Shyam 2026-11-28, NOT BUILT — one release each, in this order** (his text: "4 strategies … make name and try to make this"; full rules as he pasted them are in `docs/BACKLOG_INDICATORS_2026-11-28.md` §6):
1. `trend-pullback-v1` — zigzag-v2 pullback + daily EMA50 > EMA200 filter + 61.8% overlapping a broken level. Smallest step (most of it exists).
2. `asia-sweep-v1` — Asian range 00-06 UTC, London sweep 07-10 UTC ≥ 0.2 ATR, 1h close back inside, limit at 50% of the sweep candle, 3-bar expiry.
3. `break-retest-v1` — 4h level tested ≥ 2, breakout body > 60% with RSI filter, limit at the level, 6 x 1h bars.
4. `range-revert-v1` — 4h ADX < 22, ±2 SD anchored-VWAP band + RSI extreme, limit at the rejection close, 2-bar expiry.
All four: display + Forecast Journal (as Shyam decided for swing setups), confidence UNKNOWN until 20 finished, judge from ~100 LIVE. Their "close 50% at TP1 and move SL to breakeven" is NOT what score-v1 measures — needs a NEW score version (score-v2-partial), never an edit of score-v1.

**Open, small:**
- Shyam laughed at "ZigZag SELL vs swing BUY" on BTC: the swing BUY was tagged "against the structure" (BUY at LL). Offered: hide against-structure swing setups on the chart by default (still recorded). Not decided.
- Wolfe v2 on zigzag-v2 pivots with an EARLY entry (the measured fault is the 10-bar lag). Not approved yet.
- Swing setups: 1,707 BACKFILL + 5 LIVE rows on the first pass — judge only from LIVE.

**How Shyam trades manually (asked today):** the terminal sends nothing. Plans are read on screen (Decision panel = SignalMesh's plan; study tables = HYPOTHETICAL levels) and typed into MT5 by hand on a DEMO account. The Decision-panel ticket (MANUAL mode, `brokers/manual.py`) prints levels only when the engine says READY — but audit **TM-12** (HIGH, not fixed, needs Shyam's approval): it can print "place manually" for a plan the screen shows INVALIDATED; check the plan's status line before copying.

## 2026-11-28 — 2.15.0 ON THE BOX (Shyam: "update finished … V2.15.0 … without a failure"); 2.16.0 ZigZag built, not merged
- Wolfe v1 diagnosis done on the box: verdict (b) loses more than wins (LIVE 60 finished: 45% TP1, 52% SL first), with (c) the
  fixed 10-bar entry lag as the likely mechanism. Numbers in RELEASES 2.16.0. Wolfe unchanged; v2 is to be built on zigzag-v1.
- 2.16.0: zigzag-v1 with HH/HL/LH/LL and a with-structure pullback plan (zone entry), journalled as `zigzag-pullback`.

## 2026-11-28 — 2.15.0 built (swing-setups-v1), NOT on the box; Wolfe diagnosis waiting for Shyam's paste
- Swing setups (candle pattern on a confirmed swing, entry / SL / TP, journalled as `swing-setup`) — Shyam approved "display and
  journal". See RELEASES 2.15.0 and DATA_CONTRACT swing-setups-v1. Next approved item: ZigZag (I-1), its own release.
- Wolfe v1 is NOT changed. `scripts/wolfe_diagnose.py` (read-only: journal opened mode=ro, candles GET-only) has to be run on the box
  first; the verdict (a)/(b)/(c)/(d) comes from its output. From the code: entry is always 10 bars after point 5, only one pattern is
  drawn at a time, only 15m/1h/4h are journalled, ~380 of 500 bars are eligible.

## 2026-11-28 — Indicator backlog for Fable (spec only, nothing built)
- `docs/BACKLOG_INDICATORS_2026-11-28.md`: features seen on a third-party terminal, written as display-only studies
  for the **indicator list** and new **Limit Checklist** lines (as `limit-checklist-v2`), plus **ZigZag** and a
  **Wolfe v2** (Shyam: the current Wolfe "did not work" — diagnose from the Forecast Journal first). Ideas only:
  no third-party code (licence note §0). Each item needs Shyam's go-ahead.

## 2026-11-28 — SYSTEM AUDIT 2026-11 written (read-only; nothing fixed; each correction needs Shyam's approval)
- **Canonical:** sabuj14eu/brother-developer · docs/audit_2026-11/ (PR #40) — start with README.md, then 06_MASTER_REPORT.md. Phase files 00-10 + `*.sql` (re-runnable as `audit_ro`). Second review by a different
  model (Sonnet) in `10_SECOND_REVIEW.md`; a Fable pass is possible after 2026-12-01 11:00 UTC.
- **This repo's items** (IDs as in the register; severity after the second review):
- **HIGH TM-12:** the manual ticket prints "place manually" for a plan the terminal itself shows INVALIDATED
  (`routes.py:1036-1054` reads `engine_status`, the guard sets only `summary`).
- **MEDIUM TM-01:** signal markers one bar late on D1 and ~half of H4 (UTC-grid snap vs the 21:00/22:00 broker grid);
  TM-02 previous-week high/low on UTC weeks; TM-04 "● LIVE" price shows no age; UI-T1 "News risk LOW" beside
  "calendar UNKNOWN".
- **Last week's changes:** RC-05 the brain's plan can vanish behind EA plans (newest-200 window across senders; use
  `/api/v1/signals?system=v18`); RC-06 still says every v18 row was "judged by the brain council".
- The terminal also inherits the platform's SE-01 (READY validity) through `engine_status`.
- **Do not "fix" from this list directly:** LIVE BEFORE COMMAND applies; read the register entry (evidence, root
  cause, fix, regression test, risks) and get Shyam's word for that item first.

---

Read `README.md` and `docs/DATA_CONTRACT.md` first. This file says where things ARE, what was learned, and
what is still unproven — not how the code works. The platform's own handoff is
`docs/HANDOFF_PLATFORM_SESSION.md` §15–§16 in `sabuj14eu/Sniper-System`; it names this file.

## 1. What this is, and what it never does

A read-only desktop trading terminal for SignalMesh (the Brother Bot platform), in the manner of cTrader and
MT5 desktop, usable on a phone. It shows what the engine already computed and what the broker already
reported, and adds nothing of its own.

- **GET-only.** `adapter/tests/test_read_only.py`: no write verb in the provider or auth code, nothing imports
  SignalMesh, every broker `place()` refuses.
- **Recalculates nothing.** `normalize.py` reshapes; each display rule is named in the payload.
- **Freshness travels with every number** (LIVE / STALE / UNKNOWN / INVALID, never upgraded). Fixture data is
  refused in production and never labelled live.
- **A signal is not a trade.** SignalMesh recommendations and broker records are in separate tabs, and a
  signal is called an execution only when a broker journal row names its `signal_id`.
- **Broker figures are the broker's**, one account at a time, never summed or derived; missing = NOT AVAILABLE.
- **Execution is DISABLED.** `brokers/{manual,mt5,ctrader}.py` can translate an order intent and nothing
  else; `POST execution/place` is always 403. Gates: `docs/EXECUTION_ROADMAP.md`.
- **Every instrument SignalMesh stores is drawable; the list and the venue are SignalMesh's, the terminal adds
  none of its own.**

## 2. Where it runs

| Thing | Where |
|---|---|
| Repository | `sabuj14eu/DESKTOPINTERFACE` |
| Deployed branch | `claude/vibrant-albattani-kxhfwv` (draft PR #1 to `main`) — the box pulls this |
| Work branch | a `claude/<name>` branch cut from the deployed branch (forecasting window: `claude/keen-keller-bb7pbw`), PRs **into the deployed branch**; a change reaches the box only after its PR is merged AND the update line is run |
| Box checkout | `/srv/signalmesh-terminal` on the SignalMesh Linux box |
| Container | `signalmesh-terminal`, `127.0.0.1:8090`, joined to `brotherbot_default`, **one** uvicorn worker (one cache) |
| Upstream | `SMT_SIGNALMESH_URL=http://app:8000` (read API key `bb_…` in `.env`, never printed) |
| Public URL | `https://app.signalmesh.dev/terminal/` — nginx `location /terminal/` → `127.0.0.1:8090`, inserted by `scripts/setup.sh`; no new DNS |
| Sign-in | `SMT_AUTH=signalmesh`: the SignalMesh session cookie `bb_session` is verified against `/chart/levels.json`; 401 carries `login_url=/login?next=/terminal/` |
| Operator bypass | header `X-Terminal-Key` = the read API key (what `acceptance.sh` uses inside the container) |
| Menu | one TERMINAL group in the dashboard nav (Sniper-System PRs #96/#97) — unchanged by V2 |

Update line (Shyam pastes it AFTER the PR is merged — pasting it before changes nothing; it must end with `0 FAIL`):

    cd /srv/signalmesh-terminal && git pull && scripts/setup.sh && scripts/acceptance.sh && scripts/screenshots.sh

`setup.sh` copies the forecast journal to `backups/` before it rebuilds, and stops if that copy fails.

No new setting is required. `SMT_ACCOUNTS_PATH` defaults to `/api/v1/accounts`; a 404 there is handled.

Which version is running is in the toolbar (`SIGNALMESH TERMINAL | V2.1.0  PRODUCTION  build N · commit`), read from
the build, never typed (`VERSION`, the Dockerfile `meta` stage, `adapter/…/build.py`). Releases: `docs/RELEASES.md`
— add a section and bump `VERSION` in the same commit, or the tests fail. Screenshots of the deployed terminal:

    cd /srv/signalmesh-terminal && scripts/screenshots.sh

(a throw-away Playwright container, read-only; the pictures stay on the box in `screenshots/`). A screenshot
from anywhere else must show LOCAL or TEST FIXTURES in its toolbar — never present one as production.

## 3. What V2 added

| Area | What | Where |
|---|---|---|
| Workspace | hide/show Market Watch, Decision, Toolbox; draggable borders; full-screen chart (`F`/`Esc`); saved in the browser (`smt_workspace_v2`); Reset layout | `web/src/workspace.ts`, `Splitter.tsx`, `App.tsx` |
| Look | MT5 habits: M1…D1 buttons, Toolbox tabs along the bottom edge, status bar with the account figures | `TopBar.tsx`, `StatusBar.tsx`, `styles.css` |
| Phone | one view at a time + bottom bar (Quotes · Chart · Signal · Trade · Account); touch drag and pinch | `App.tsx` (`mobile`), `styles.css` @860px |
| Chart | scale and scroll controls, fit all, 300/500/1000 bars, UTC bar timestamps, clickable signal markers, indicator slot | `ChartPanel.tsx`, `indicators.ts` |
| Signal information | origin field by field, validation, invalidation, the five stages | `adapter/…/transparency.py`, `SignalDetail.tsx`, `GET /signals/{id}` |
| Accounts | selector (connected only), Account Information, Open Positions, Pending Orders | `adapter/…/accounts.py`, `AccountSelector.tsx`, `GET /accounts`, `GET /account` |
| Forecast journal (2.5.0) | the terminal's own append-only SQLite file on the volume `signalmesh_terminal_journal` (`/data/journal.sqlite`); server-side recorder and scorer; Toolbox tab; backup before every rebuild | `adapter/…/journal.py`, `recorder.py`, `GET /journal`, `JournalTab.tsx`, `scripts/journal_backup.sh` |
| Forecasting studies, step 2 (2.6.0) | "indicators" menu → Daily forecast top / bottom (chart lines) and Asset ranking table; on-chart read-only report with scenario, outlooks, method; journal module `daily-forecast` | `adapter/…/forecast.py`, `audit.py`, `GET /forecast/daily`, `/forecast/ranking`, `web/src/forecast.ts`, `StudyReport.tsx`, `ChartPanel.tsx` |
| Execution seam | `OrderIntent` → `MT5Broker.translate()` / `CTraderBroker.translate()`; nothing sends | `adapter/…/brokers/` |

## 4. What is proven, and what is not

Proven in the sandbox (fixture adapter, `scripts/check.sh`): adapter tests, typecheck, build, the write-verb
audit, `e2e/switch.mjs`, and `e2e/workspace.mjs` — acceptance tests 1–5 and 9 in the real UI, 6–8 on the
fixture's two accounts, and the phone layout. Table: `docs/VERIFICATION.md`, "Terminal V2".

**Witnessed in production on 2026-11-11 (2.1.0, build 33, commit 096b715, PRODUCTION DATA):**
acceptance **29 instruments, 2025 checks, 0 FAIL**; `scripts/screenshots.sh` produced the nine pictures on the box;
the toolbar read `V2.1.0 · PRODUCTION · build 33 · 096b715`. The run also printed, from the live engine:
`no per-account route at /api/v1/accounts (HTTP 404)` and `trade rows carry: ticket (ABSENT), account_login
(ABSENT), signal_id (ABSENT)`. The account menu showed **2 MT5 accounts · COMBINED**.

**Still not proven:**

1. **Every later release.** A PR merged is not a release deployed: read the toolbar after the update line.
2. **Per-account data — investigated 2026-11-11, see `docs/PLATFORM_READ_ROUTES.md`.** SignalMesh 5.200 has
   NO `GET /api/v1/accounts`; `/api/v1/portfolio` is a sum over every account. So production shows the
   portfolio total (exact for one account, COMBINED for several). The accounts ARE stored separately
   (`mt5_accounts`), so a read-only route fixes it with no schema change (change A). DEMO/LIVE, used margin and
   margin level are not stored and not sent by the reporter: they need a reporter + schema change (change B,
   needs Shyam's explicit approval). **Platform work, not done here.** The acceptance run prints which case the
   box is in.
3. **Balance and equity against the broker (acceptance 7–8).** The script proves terminal = SignalMesh. Only a
   person can compare the Account Information tab with the MT5 terminal's own Trade tab.
4. **Signal → trade links.** The platform already links trades to signals in its database
   (`trades.signal_id`, attribution-v1) but `GET /api/v1/trades` does not return the ticket, the account or
   the signal id. Until change A adds those keys, every signal reads "no broker order linked". The terminal
   already reads them and needs no change.

## 5. Laws (each one cost a user-visible fault, or prevents one)

- **Per-candle `source` is the authority.** A static "MT5 via mt5_reporter" label once sat over fixture bars.
- **Two clocks, both shown.** Header = last closed 1m bar; chart's last bar = the timeframe's; drift is in the payload.
- **Expired is not current.** A 12h-expired plan lives in `expired_plan` and Trade History, never in `levels`.
- **One worker, one cache.** Two uvicorn workers gave a header that disagreed with the list.
- **A poller has a run id.** Switching symbol — and now account — drops the previous answer (`usePoll`).
- **Discovery probes never poison live keys.** Own cache keys (`disc:`/`cov:`/`src:`).
- **Pins restrict, never add.**
- **Join on the bar timestamp.** Newest-vs-newest fails at the minute edge.
- **Auto-scale on every switch.** `focusLatest` re-enables it; the newest bar sits at ~68 % width.
- **Engine facts and terminal studies are two things, and each is labelled.** The engine's levels, structure word,
  ladder and signal markers are SignalMesh's. Since 2.4.0 the chart can ALSO draw Smart Money Concepts overlays
  (S/R, FVG, BOS, CHoCH, order blocks, liquidity, inducement): the terminal's own display-only studies, asked for by
  Shyam, calculated in `smc.py` from stored closed candles (smc-v1). They are never presented as the engine's or as
  Pine's, and are an input to nothing. Connecting them to the engine needs separate testing and Shyam's explicit approval.
- **2.4 — a study must not look ahead or repaint.** `tests/test_smc.py` analyses every prefix of a series; it caught
  order blocks being re-dated by a later break before the first release. A close breaks, a wick sweeps.
- **2.5 — the journal is the terminal's own file, append-only, and the only thing the terminal writes.** Not SignalMesh's database, no write route, edits and deletions refused by the database. A forecast is recorded once with every level fixed, losses included; results are separate rows naming their bar. Never `docker compose down -v` and never `docker volume rm signalmesh_terminal_journal`: that is the record.
- **2.5.1 — the box only pulls.** `/srv/signalmesh-terminal` has no GitHub credentials and never commits or pushes; every commit and push comes from the development session. No script on the box may use git beyond Shyam's own `git pull`, and none may ask for a password, token or key (2.5.0's export did, and was cancelled).
- **2.5.1 — this repository is PUBLIC: production data never goes into it.** No trades, balances, account numbers, candle history, journal or backup — not as fixtures, not on a side branch. Tests that need real history run on the box (`scripts/export_history.sh` → `history_check.py`) and print a summary; if the files themselves are needed, Shyam copies them with scp and uploads them to the chat, and they are still not committed.
- **2.6 — a forecasting study is ported from Shyam's Pine where Pine has the logic, and says where it differs.** Anything the terminal adds (the fade scenario's stop and targets, the longer outlooks) is labelled as the terminal's own rule. The day is the broker's day. Confidence is UNKNOWN or the journal's measured rate — never a typed number.
- **2.5 — a hit rate is never shown without its sample size**, never pooled across symbols, and LIVE is never mixed with BACKFILL.
- **V2 — never link by resemblance.** Same symbol, price and minute is not evidence that a trade came from a signal.
- **V2 — `approved` is the brain's word, not the user's.** The user-approval stage is NOT RECORDED until the terminal has one.
- **V2 — never split or derive a broker figure.** A total over several accounts stays one COMBINED entry; used
  margin is not equity minus free margin.
- **V2 — the account number stays on the server.** The browser gets a mask and an opaque key.
- **2.3 — the forming bar is display-only.** It comes from `/live` (bridge, else closed 1m bars), is drawn after the
  closed series and never joins it; a dead or stale bridge is a named state, never a quiet fallback that looks live.
- **V2 — an indicator is display-only.** Computed in the browser from the bars shown, off by default, and never
  an input to a decision, a level or a signal (`indicators.ts`).

## 6. Open, and in whose hands

- Merge the V2 PR into the V1 branch, paste the update line, read the acceptance output (Shyam).
- Compare Account Information with MT5 itself (Shyam).
- Platform change A in `docs/PLATFORM_READ_ROUTES.md` (read-only `/accounts`, three keys on `/trades`) — platform window, on Shyam's word.
- Platform change B (reporter sends margin, margin level, trade_mode) — only with Shyam's explicit approval.
- The two-week side-by-side period; nothing about execution before it ends.
- **Forecasting studies (journal and scoring, asset ranking and daily forecast, Fibonacci and anchored VWAP, Wolfe, Elliott and volume profile): the plan, laws and decisions are in `docs/FORECASTING_PLAN.md`. One release per step. Step 1 (journal and scoring) is release 2.5.0, witnessed on production in 2.5.1; step 2 (daily forecast, asset ranking) is release 2.6.0; steps 3–5 are releases 2.7.0 to 2.7.3 as display-only pattern studies; Wolfe and Elliott are journalled, the other three are not (plan §5c). The scope was accepted on production at 2.7.3.**
- More indicators, separate indicator panes, saved chart templates, several charts side by side (terminal window, on request).
- Engine-side swing-points route if Pine-like structure drawing is wanted (platform window, after the comparison period).

## 7. State on 2026-11-19 — 2.9.0 on the box. Read this before the opening prompt

**2026-11-26 — 2.14.0 WAS ON THE BOX: 4302 checks, 14 FAIL (Shyam's paste); 2.14.1 fixes the cause.** All three gates passed. 13 FAILs were "chart levels signal … · NRTR EA exists in engine": 2.14.0 put the sender's name INSIDE `Level.origin`, a field `verify_parity.py` reads by exact match (lines 270, 288, 341) — the screen was right, the label broke the check, and it also silently defeated "expired plan is not drawn as a current level". Fixed by a field of its own (`Level.sender`). The 14th (SOL session change 1.08 / 1.18) is most likely the spent re-read; not established. **Lesson, the fourth time: the acceptance script had never been run before the box ran it.** `scripts/dryrun.sh` now runs all of `verify_parity.py` against a stand-in engine (`scripts/dryrun/fake_engine.py`, fixtures, test data) — run it before every merge that touches a payload field. **A changed meaning of an existing field is a contract break even when every unit test passes: a new fact gets a new field.** Seen on production in that run for the first time: `retired` (US10Y read RETIRED), the four sender cards, the senders of the newest 200 signals (NRTR EA 195, v7 3, brain 2), `/api/v1/accounts` with 2 rows, every desk read OK on 31. Shyam was distressed by the 14 FAIL ("all week i should trade wrong") and is short of tokens: say first, in one line, whether the SCREEN was wrong.

**2026-11-25 (evening) — 2.14.0: whose plan, whose win rate, and the checklist's price. 2.13.3 was merged at 11:27 UTC on Shyam's word (PR #30, `bc458eb`); whether its update line ran was NOT witnessed.** Shyam passed the platform's `MESSAGE_TO_TERMINAL_2026-11-25_C.md` with one instruction: keep "live brain trading", only name each plan's sender. The platform's finding: `/api/v1/signals` returns every sender's rows, so the plan the terminal called the brain's was an EA's most of the time. Built: `signal-sender-v1` (`normalize.signal_sender` — exact match on `system`: `v18` is the brain, `NQ-EA` the NRTR EA, `mt5` the MT5 EA sensor, an `SC-` id under v18 the session caller), a `sender` on every signal row and on the plan card, no council word for a row that is not v18's. **The card still shows the newest plan of every sender — nothing was removed.** Shyam's yes to the sender cards: `sender-cards-v1`, `/performance` carries `senders` (`GET /api/v1/sources/senders`, platform 5.233) and the pooled win rate is gone from the tab. `retired` (platform 5.232) is read: RETIRED with SignalMesh's date. **A fault Shyam found himself:** the Limit Checklist's "Price now" was the last closed 4h close (SILVER 39.858 against a market at 41.351, above the checklist's own stop); it is now the newest closed 1m close. **Shyam's account rule, in his words: "If user do not add account then this account show — ok because demo account. If user add account then only user account should show."** NOT BUILT: the terminal reads everything with one key and cannot tell one visitor from another; the ask for a session route is in `docs/MESSAGE_TO_PLATFORM_2026-11-25_B.md` §5, with the question whether a REAL account sits under the key owner. **Next, in order, not built:** the 60-second desk cache (it changes the acceptance run's 17 s re-read) and the position card per asset — both approved per the platform's `_B` note. **Not witnessed:** anything of 2.14.0 on real rows; which platform version the box runs tonight.

**2026-11-25 — 2.13.3 BUILT, NOT MERGED, NOT ON THE BOX: a desk that was not read, and a series that stopped.** Shyam passed the platform's five notes of 24 November (`docs/MESSAGE_TO_TERMINAL_2026-11-24.md` and `_B` to `_E` in Sniper-System, read on its branch `claude/quirky-shannon-oq04jz`). Their question: does the terminal call `GET /api/v1/evidence/context`? **No — no file here names it.** It calls `GET /api/v1/market/desk` for the ONE selected symbol, every 15 s per open page behind a 15 s cache, with a 20 s timeout (`SMT_SIGNALMESH_TIMEOUT_S`, default; the box's own value was NOT witnessed). Answering "what does the screen show on a timeout" found a fault of ours: `lane_state(None)` printed "no actionable structure → NO SETUP" for a desk that had not answered. Fixed (`desk_read`, `DeskLanesEmpty`). The same day Shyam wrote that US10Y is "all time stale" and its MARKET QUIET line makes the list wide: SignalMesh retired US10Y on 27 August (`engineering.RETIRED_SYMBOLS` in its repository), its read API sends no retirement word, and the terminal guessed a market break. Now NO NEW BARS after 7 days (the terminal's own rule), and the line wraps. The full answer, three facts about how the terminal asks when the desk is slow, and two requests are in `docs/MESSAGE_TO_PLATFORM_2026-11-25.md`. Third, Shyam sent his Pine chart beside the terminal's ("look my pine how draw each candle"): the terminal drew 7 px candles and let the Daily forecast lines stretch the price scale. Now 12 px (`BAR_PX`) and the scale fits the candles; "fit lines" brings the old scale back. **Not changed, on purpose:** no timeout, no cache length, no cadence — the platform asked that none be moved until it has measured. **Witnessed on the box (Shyam's screenshot, 11:21 UTC):** the toolbar read `V2.13.2 PRODUCTION · build 99 · ca06370`, deployed 2026-11-22 16:15 UTC; US10Y read "STALE · closed 89.6d ago · MARKET QUIET (inferred)". **Not witnessed:** the box's `.env` and log; whether any desk read has ever timed out in production; the wider candles on real bars. Checked against the five notes and found nothing to change: no platform document route is read, no bias is printed as "neutral" for an empty word (null reads UNKNOWN), no R is printed for any trade, no time is read out of a signal id, no health report and no platform-built link is shown. Open with Shyam, unchanged: the terminal shows its key owner's accounts to every approved user; whether the Performance tab should quote the platform's sender cards instead of one pooled win rate; a label on charts for the clock-change weeks.

**2026-11-22 15:42 UTC — 2.13.1 IS ON THE BOX (build 97, `4581573`); its acceptance ended 4296 checks, 2 FAIL; 2.13.2 fixes the check.** Shyam's paste of the whole run. Both FAILs were the new limit-checklist check on DOT and OIL ("TP1 lies in the trend's direction from price"): the check measured TP1 against the price now, and price sat on a support, so "just above it" was over the price. The study was coherent (TP1 below the entry); the CHECK was too strict, and so was the unit test that had only met seeded bars. **Lesson, the third time in this repository: a check that has only met seeded data proves the seed.** What the run showed besides: Market Outlook "no series fault" on 31 of 31 by the platform's rule (DOWN 17, UP 6, NO CLEAR TREND 6, UNKNOWN 2); the terminal's OWN check: SERIES FAULT on US10Y daily only (101 places — the platform's known "two instruments under one name"), VIX and ANT unchecked because thin (fixed in 2.13.2: the series check now runs first); limit checklist OK on 28 (CHECKLIST HOLDS 2, WAIT 14, NO TRADE 12); the platform now sends `sender` on trades (AUTOLIVE / auto-live-v1 on 61 of the newest 195, 58 with a sender that names neither sensor nor engine, 76 none); market clock closed for 23, open for 8; journal 1,926 forecasts.

**2026-11-22 15:20 UTC — the last 22 old rows are gone (platform 5.222), and both sides ask for the terminal's own series check.** The platform printed REPAIRED for every 1d and 4h series it holds (BTC 4h and GOLD 4h at about 14:50 UTC); the bot side released its last unfit series. GOLD 4h now starts 1998-04-22: no terminal study counts from the first bar (each reads the newest N), so nothing here moved. 2.13.1 adds the checklist to the box's acceptance and prints the terminal's OWN series check per run — newest 1000 daily and 500 4h bars only, so it witnesses the recent part of the repair and nothing older, and nothing on 1h and below. Open between the other two sides, not ours: VIX_Z6 and DXY_Z6 roll dates (week of 7 Dec), a plan for 1h and below, the Strategy Factory's holdout cut by count.

**2026-11-22 14:10 UTC — the platform says its daily and 4h repair is complete; two lines of our release notes were corrected.** Its own rule on the box at 14:09 UTC: SERIES FAULT on 0 of 32 daily series; 3 read UNKNOWN for too few daily bars (ANT 17, US02Y 55, US10Y 55); 29 read a state; left over are 22 single 4h bars from 2003 (GOLD) and 2011–12 (BTC). Still unrepaired by its own word: every 1h-and-below series, and US10Y holds two instruments. NOT confirmed by the terminal's own check: no update run after the repair has been pasted here — the "outlook views" NOTE of the next run is the confirmation. 2.13.0 was merged on Shyam's word ("always merge and give the update command" is his standing instruction from 22 November); whether he ran its update line was not witnessed.

**2026-11-22 — 2.13.0 BUILT: the Limit Checklist tab and EMA 20 / 100 / 200.** Shyam asked in his own words for "a new indicator for this condition, show only, not a trade signal", with his seven-step checklist for a pending sell limit (flip for a buy), and "draw all EMA". Built as a terminal study (`limitplan.py`, `limit-checklist-v1`, `docs/DATA_CONTRACT.md`): a Toolbox tab with one line per step and the hypothetical levels, nothing to press, not recorded. The terminal's own choices (overlap = one 4h ATR, buffer 0.4%, the round-number step, "just above" = 0.1 ATR) are named in its method text; the 3–8% bounce is his number and will rarely pass on FX. Not drawn on the chart. Tested on seeded up, down and flat series; NOT seen on production. The platform also reported its repair finished except BTC 4h and GOLD 4h (old 2003–2012 rows) and asked which series still read `series_fault` after Market Outlook's next sweep: the update run prints that list.

**2026-11-21 23:36 UTC — 2.12.1 IS ON THE BOX** (build 88, commit `b4733fe`, PRODUCTION DATA; Shyam's paste of the whole run; platform 5.215 or later). 2.12.0 ran before it on his word ("running v2.12.0"); its own output was not pasted.

- **Acceptance on production: 4139 checks, 0 FAIL.** All three gates PASS (gate 1: 2178; gate 2: 138; gate 3: 15; per-instrument parity 1591). Restore rehearsal all OK, seven chart checks PASS.
- **The Saturday LIVE fault is gone on production:** SignalMesh's clock read closed for 23 instruments and open for 8; the terminal showed MARKET CLOSED on those 23 and LIVE on the 8 (crypto). The forming bar read MARKET_CLOSED.
- **Seen on production for the first time:** `/api/v1/accounts` carrying `margin`, `margin_level`, `trade_mode`; every history cell FRESH (248); the platform's Finding E line passing ("The 15m series reaches as far as the closed 1m bars cover"); the Call Ledger with finished calls (6 calls: 4 PENDING, 1 TARGET HIT, 1 INVALIDATED, verdict UNPROVEN, every outcome stored).
- **Trade senders:** 195 of the newest 200 trades read "not stated"; `/api/v1/trades` carries no `sender` key yet. The column waits for the platform.
- **FINDING for the platform window (sent through Shyam): SERIES FAULT moved, it did not shrink.** The twelve repaired instruments read clean (US100, US30, the six majors, LTC, SOL, XRP) and DXY still faults, all as the platform said. But 16 instruments that were CLEAN on 2026-11-20 now read SERIES FAULT on their daily series: GOLD, SILVER, GER40, US500, VIX, EURGBP, EURJPY, GBPJPY, ADA, BNB, BTC, DOT, ETH, OIL, AAPL, NVDA. Market Outlook reads UNKNOWN on 19 of 31 and writes no call for them. Not established here: the cause (the corrected reporter re-sending right-stamp daily bars beside the old ones is the platform's own description of what happened to the thirteen) or the two timestamps of any pair — the terminal sees only the platform's sentence.
- **Seen by eye on production (Shyam's screenshot, BTC M15, 2026-11-21 23:56 UTC):** the Outlook button in the top bar; the Market Outlook tab open in the Toolbox, reading "SERIES FAULT — 7 date(s) carry TWO daily bars in the last 262" for BTC in the neutral colour, with no question answered; the counted record "UNPROVEN — 2 call(s) resolved …", uncoloured; Market Watch rows reading "MARKET CLOSED · reopens in 22h 03m · last price, not live" (GOLD, SILVER) and CLOSED where the engine had said LIVE (DXY, US100, US30, VIX); the account line reading DEMO with margin 1.37 USD and margin level 824,764.23 % (the broker's own number: a very small margin).
- **Market Outlook on a clean series, seen on production (Shyam's paste of the US100 tab, 2026-11-21 23:58 UTC):** DOWN so far, the two "interesting" levels with their bars and distances, "a daily close above 28600.3", the open system call (BEARISH from 25209.9, continues at 24149.5, turned at 26270.3: both distances equal the daily ATR shown, 1060.4), every level above and below, and the nine-row overview.
- **A clue for the platform, from that overview (suggestive, not established):** the faulted weekday instruments each read "5 date(s) carry TWO daily bars" (GOLD, SILVER, NVDA) and the crypto ones "7 date(s)" (BTC, ETH) — exactly one week of trading days for each kind. If those are the newest dates, the twins are being made now and not in the old gap weeks.
- **Still NOT seen on production:** the Call Ledger and Turning Point tabs, the Sender column and the "by plans" lines, by eye or by picture (the screenshot run takes no picture of them); a NOT LOADED YET cell; a board FAULT; MARKET QUIET on a weekday break; a real `sender`.

**2026-11-21 (evening) — 2.12.1: a Sender column, waiting for the platform's field.** The bot side armed `LANELIVE` / `lane-live-v3` on demo account 52834417 and asked for the sender to be named on its trades (platform repo, `docs/MESSAGE_TO_TERMINAL_2026-11-21_H.md`). The platform's own note says its trade rows carry no sender for ANY v7 trade today (`signal_id` null on 0 of 121 linked) and offers `sender {sensor_system, route, engine, rule}` on `GET /api/v1/trades`, on Shyam's word. The terminal names no sender on v7 trades today and never did; a signal's sender comes from the signal row (`system`). 2.12.1 reads the offered shape exactly and prints "not stated" until it arrives. Whether Shyam ran the 2.12.0 update was not witnessed here.

**2026-11-21 — 2.11.1 and 2.12.0 (after six notes from the platform window; platform 5.215 on the box).**

- **2.11.1:** an "Outlook" button in the top bar (Shyam had not found the three tabs: his Toolbox was hidden), and a test that the account fields of platform 5.213 (`margin`, `margin_level`, `trade_mode`; 0 = demo is a value) are read with no code change. Merged on his word; whether he ran its update line was not witnessed here.
- **2.12.0:** `market-status-v1` — never LIVE on a closed market — and the lane history counted by plans, shown first. See `docs/DATA_CONTRACT.md`.
- **Answer owed to the platform window, and given to Shyam to paste:** the field that painted US100, US30, VIX and DXY "live" on Saturday was `freshness.state` of `GET /api/v1/market/candles` (also `snapshot.freshness.candles.state`). It read LIVE while `market_status.open` was false; reproduced on a local copy of platform 5.215 on Saturday 2026-11-21 (GOLD 1m: freshness LIVE, market_status open=false). The terminal copied it. The platform may want its own freshness word to stop saying LIVE on a closed market; until then the terminal downgrades it.
- **Tested:** `scripts/check.sh` green; `scripts/verify_parity.py` against a local copy of platform 5.215 on a real Saturday: 975 checks, 0 FAIL, with three instruments on a closed market and BTC open. NOT tested: the plan counts with real numbers (the local copy's plan cells were not loaded), and anything on the box.
- **Not the terminal's to fix, and left alone on the platform's word:** stored candles of the four gap weeks one hour late; duplicates (never removed here); DXY still SERIES FAULT.

**2026-11-20 23:27 UTC — 2.11.0 IS ON THE BOX.** Pull request #21 (2.10.0 and 2.11.0) was merged on Shyam's word and he ran the update line. Witnessed by his paste of the whole run:

- **The box:** V2.11.0, build 79, commit `912897d`, PRODUCTION, PRODUCTION DATA, deployed 2026-11-20T23:27:45Z. Platform 5.211. Journal backed up before the rebuild (1,848 forecasts) and after (1,852); restore rehearsal all OK.
- **Acceptance on production: 3602 checks, 0 FAIL.** All three release gates PASS (gate 1: 1595 checks; gate 2: 158; gate 3: 15; per-instrument parity 1617). Seven chart-behaviour checks PASS.
- **AAPL and ANT have bars.** Both read AVAILABLE with closed candles on all seven timeframes (the platform prompt had said none were sent yet). 31 instruments are drawable.
- **Desk evidence on production:** compared on 31 instruments, 248 board cells; `lane-history-v2` on 76 lanes; 70 lanes with a v2 verdict; 8 stale lanes with a break word. So a lane holding a setup under v2 and a break word ARE now seen on production. NOT seen: a NOT LOADED YET cell, a board FAULT, a board NOT_AVAILABLE.
- **Outlook views on production:** Market Outlook compared on 31 of 31 instruments (DOWN 9, UP 4, NO CLEAR TREND 3, UNKNOWN 15); Call Ledger 3 calls, all PENDING, verdict "NO RESOLVED CALL YET"; Turning Point NO ROBUST EDGE, 15 cells. These compared the adapter's answers with the platform's. **The three tabs themselves have not been seen on production by eye or by picture:** `e2e/screenshots.mjs` takes no picture of them, and the tab checks in `e2e/workspace.mjs` ran on test data. Owed: Shyam's eye, and three pictures added to the screenshot run.
- **Two platform findings from this run — the platform window's, not the terminal's:**
  1. **SERIES FAULT on 13 instruments, not 4:** DXY, US100, US30, AUDUSD, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY, LTC, SOL, XRP. The platform's notes of 2026-11-20 name four (US100, US30, EURUSD, USDJPY); its overview covers only the core assets, and this run asked every instrument. The terminal shows each as SERIES FAULT and reads nothing from it, which is correct.
  2. **Every history cell read STALE (248 of 248)** at about 23:30 UTC. STALE is a loaded state and the terminal shows the numbers with the platform's note. Shyam's screenshot at 23:48 UTC answers the worry: the note read "history cells computed 10 min ago … refreshed about every 10 minutes", so the refresh IS running. What is left is a question for the platform window, sent to it: whether STALE is the intended word at ten minutes when the refresh interval is also ten.
- **Seen by eye on production (Shyam's screenshot, ANT M15, 23:48 UTC):** AAPL and ANT under STOCKS with two decimals; the lane line "own history: UNKNOWN (n=0) · scalp-v1 × ANT × HH/HL-BUY — n=0, under 20; a single stock is never pooled with other assets"; the platform's cells note above the verdict board. The Toolbox was hidden in that picture, so the three new tabs are still unseen on production.
- **Sent to the other windows on 2026-11-20 (Shyam pastes them):** to the bot side — the ANT 15m chart loads about 100 bars against 500 asked for (was that backfill depth intended?), and the 13 faulted series as the scope of its depth probe; to the platform window — the 13 series faults, the STALE question, and ANT's Swing 4h lane holding a BUY LIMIT (TP1 114.68 against a price of 88.18) although CHANGELOG 5.211 says its 4h lane reads NO_HISTORY for weeks. None of the three is a terminal fault; none was answered when this was written.

**The text below was written before the merge and is kept for what it says about the build and how it was tested.**

**Added 2026-11-20 (late) — 2.10.0 and 2.11.0 BUILT in one pull request (#21).**

- **Witnessed on the box (Shyam's paste, 2026-11-20):** branch `claude/vibrant-albattani-kxhfwv`, head `954bae5`, `VERSION` 2.9.0; platform printing **5.211**. The box is one commit behind the branch (`c6daa1d`, a handoff text only).
- **2.10.0** (platform prompt §F): AAPL and ANT beside NVDA (stocks, two decimals; UNAVAILABLE until the bot side's reporter sends bars — it had sent none); a history cell that is not loaded reads NOT LOADED YET, never n=0, with the platform's `cells_note` above the verdict board; the lane-history rule name is printed from the payload (`lane-history-v2` since 5.211) and a cell under 20 prints the platform's `level` sentence.
- **2.11.0** (platform prompt §E): three Toolbox tabs — **Market Outlook**, **Call Ledger**, **Turning Point** — from the platform's three read routes of 5.210. Reshape only (`outlook.py`, `outlook-views-v1`); the tabs' laws are in `docs/DATA_CONTRACT.md`: HAS BEEN never WILL, UNKNOWN is not a direction, UNPROVEN stays uncoloured, nothing to press, a 404 reads NOT BUILT. Shyam did not choose where the views go; three Toolbox tabs were this window's proposal — ask him by eye after the deploy.
- **How it was tested, and what was not:** `scripts/check.sh` green. `scripts/verify_parity.py` was run against a LOCAL copy of SignalMesh at 5.211 (its own code, seeded candles, a read key): 896 checks, 0 FAIL, all gates PASS. That proves the two sides agree on the platform's real payload shapes. It is NOT production: nothing here has met the box's data. NOT LOADED YET, NOT BUILT, a lane holding a setup under v2 and a stale lane were exercised on test data only.
- **To repeat that local run** (it found nothing, but it is the only test that meets real platform code before a deploy): in a Sniper-System checkout build the test database as `tests/conftest.py` does, seed daily candles with `tests/test_market_outlook_5209._seed`, add an `ApiKey` row, start `uvicorn app.main:app`, start the adapter with `SMT_PROVIDER=signalmesh` pointing at it, and run `verify_parity.py`.
- **After the merge:** the update line, then read the version on screen, then by eye: the three tabs against `https://app.signalmesh.dev/market-outlook?symbol=GOLD`, `/analyst-ledger` and `/turning-points`. Then the platform window's waiting week (its prompt §D): the Call Ledger tab is where the system's calls can be read from the terminal.
- **Small things seen and left alone:** unavailable instruments (AAPL and ANT today) sit behind Market Watch's "show … instruments without stored candles" line, as NVDA-like symbols always have; the terminal still shows nothing of the platform's liquidity tier for a single stock, for NVDA either.

| Thing | State |
|---|---|
| On the box | **2.9.0**, build 74, commit `954bae5`, PRODUCTION DATA, deployed 2026-11-19 10:34 UTC — witnessed by Shyam's screenshot and his paste: "every step ended without a failure", "history check: all OK". Platform (`sabuj14eu/Sniper-System`, branch `claude/quirky-davinci-8wvfxd`, `/srv/brotherbot`) printed **5.203** on 2026-11-19 |
| Release gates (Shyam's, set on 2.7.0) | All three passed on production at 2.7.3, when he declared the then-current scope complete. Each later release ran the same acceptance: 2.8.0 found one fault (fixed in 2.8.1), 2.8.1 and 2.9.0 ended without a failure. The gate table of the 2.9.0 run itself was not pasted — only its last line |
| Studies on the chart | Journalled: daily forecast, Wolfe wave, Elliott setups (`elliott-setups-v2`). Context only: Fibonacci extension, anchored VWAP, volume profile, asset ranking. A read, not a signal and not recorded: **Chart read** (2.9.0). Platform evidence, reshaped only: desk lanes' own history, break word, verdict board (2.8.0) |
| Journal | 1,740 forecasts on 2026-11-19: 1,462 BACKFILL, 278 LIVE; 1,689 finished, 51 open. Elliott rows of 2.7.0's first method (`pattern-studies-v1`) are kept, apart. Every Gold / Silver group still has under 20 finished forecasts: every hit rate reads LUCK |
| Open pull requests of this work | None. #11 to #19 are merged (plus this handoff). (#1 to #3 are older and not this window's) |

**What 2.8.0 to 2.9.0 added (2026-11-19), all deployed:**

- **2.8.0 — the platform's desk evidence** (platform 5.202 / 5.203): a break word beside DATA_STALE, each lane's own history with both evidence verdicts, and the box "Evidence verdict — V1 beside V2". Reshape only (`desk-evidence-v1`); the terminal calculates none of it; PAPER evidence, never a signal. The job came from the platform window's prompt, `docs/NEXT_WINDOW_PROMPTS.md` §C in Sniper-System. On production it compared equal to the platform on all 29 instruments (232 board cells).
- **2.8.1 — a cache key.** The decision panel was served the market watch's 60-second engine snapshot (same key, two lifetimes), so it could lag the engine by a bar at a bar edge (US100, 7 FAIL on the 2.8.0 run). Market watch now has its own key. **Two readers with different lifetimes never share a cache key** — the same law as the discovery probes.
- **2.9.0 — Chart read** (`chartread.py`, chart-read-v1). Shyam asked for what his Metal Hunter indicator shows him on TradingView, "no need to make new signal, just show this on chart with on/off switch". One switch: swing labels (HH / HL / LH / LL), rejection and engulfing candles, and one table that gathers the Smart Money study, the daily forecast, the engine's bias and the newest signal, plus momentum, volatility, price zone, volume and a six-condition count per side with reasons. It is a read: not a signal, not recorded, not a port of the Pine script. He first asked for a "BUY/SELL condition detector" with stages (WATCH → READY → CONFIRMED) and then replaced that with this; the stages were NOT built.

**Small things Shyam has seen and not asked to change:** the study report stays folded if his browser remembered it folded, so a newly ticked study's table is hidden behind the ▸ at the bottom-left of the chart (he missed the Chart read table this way; opening it automatically when a study is ticked was offered, not answered). The candle-pattern thresholds are constants in `chartread.py`, not settings on screen.

**What was fixed after 2.7.0, and why it matters to the next change** (each was found by a check, not by eye):

- 2.7.1 — Elliott said "CONFIRMED" beside "1 of 4 impulse checks": pivots / count / trade setup are three separate lines; only a TRIGGERED wave-3 setup and a finished five are journalled; hit rates are split by method version.
- 2.7.2 — the terminal copied an engine READY even on candles that were not live: it now downgrades (never upgrades) to INVALIDATED. A dead upstream is named DISCONNECTED. Journal audit. `update.sh` runs every check even after one fails.
- 2.7.3 — a Wolfe wave's apex / expiry TIMES moved when the series crossed a daily break: they are bar counts, their clock times are estimates fixed at detection. **The seeded test series had no time gaps, so the tests could not see it; the recorded-history check on the box did.** Any new study needs a test on a series with gaps (`gapped()` in `tests/test_studies.py`).

**Not done, and whose it is:**

- Trading calendar and the late last bar before the daily break: SignalMesh side — written up for the platform window in `docs/PLATFORM_READ_ROUTES.md` §6 and §7. Until then the terminal writes "MARKET QUIET (inferred)" and never "MARKET CLOSED".
- Performance: a separate milestone (Shyam). Leave the terminal running; judge a module only from about 100 finished LIVE forecasts, never from BACKFILL alone.
- The asset ranking and the daily forecast do not mark a row whose instrument is not LIVE (low; not changed on Shyam's "no more changes").
- Chart read is verified on GOLD and SILVER (15m, 1h) only, and its definitions are the terminal's own; where Shyam's Pine has an exact rule he may want it ported — ask which rows matter before porting anything.
- Pattern studies are verified on GOLD and SILVER only. Feed-stale and disconnected are tested by simulation only. Layout persistence is tested on test data only.
- GitHub Actions did not start for about an hour on 2026-11-11 (runs sat queued with no job); it recovered by itself. If it happens again: wait, do not push empty commits.

How Shyam works (each line cost time):

- **He merges by word, and often pastes the update line before the merge.** `scripts/update.sh` now answers that in one second ("NOTHING NEW … the pull request is not merged yet"). Say plainly "reply merge #N". "Agreed", "complete or merge then give me the command" and "fix it and rerun" have been his go-ahead; a pasted terminal output alone has not — ask once, with one click.
- **The box only pulls.** No git beyond his own `git pull`, no credentials, never a password / token / key prompt. Tests enforce it for the box scripts.
- **The repository is public.** No production data in it, ever. Real-history checks run on the box and he pastes the summary.
- **One command block per step**; say how long it takes. The update line is `cd /srv/signalmesh-terminal && git pull && scripts/update.sh` — add `--history` only after a release that changes a study.
- **He wants evidence, not assurance:** PASS / FAIL / NOT TESTED per item, an untested thing never counted as a pass, production evidence told apart from test data. He reads the whole report.
- **"I want a reliable terminal, not a bigger terminal."** No new indicator, redesign or strategy change unless he asks in his own words.
- Token economy: act only when he writes; subscribe to a pull request only while its CI runs.

## 8. Paste this as the first message of a new terminal window

> You are continuing the SIGNALMESH TERMINAL for Shyam: repository `sabuj14eu/DESKTOPINTERFACE` (PUBLIC). Deployed branch `claude/vibrant-albattani-kxhfwv`, on the box at `/srv/signalmesh-terminal`, served at https://app.signalmesh.dev/terminal/. The toolbar says which version runs; a merged pull request is not a deployed release. The scope was declared complete at 2.7.3 after three production gates passed; 2.8.0 to 2.9.0 (desk evidence from the platform, a cache fix, and Chart read) were added on 2026-11-19 at Shyam's request and are deployed. Read, in this order: `docs/HANDOFF.md` (start with §7: the state, what is not done and whose it is, and how Shyam works), `docs/RELEASES.md` (2.7.0 to 2.9.0), `docs/FORECASTING_PLAN.md` (§5c), `docs/DATA_CONTRACT.md` (journal-v1, pattern-studies-v1, r-v1, desk-evidence-v1, outlook-views-v1, chart-read-v1), `docs/PLATFORM_READ_ROUTES.md` (§6, §7: what is asked of the SignalMesh side), then the code you touch. Laws: GET-only toward SignalMesh; nothing in Sniper-System, the MT5 reporter, Telegram or execution changes from this repository; studies are display only, no signal, no order; every entry / SL / TP is a HYPOTHETICAL ANALYSIS LEVEL; closed candles only, no lookahead, no repaint, proven by a prefix audit on seeded series WITH TIME GAPS in the tests and on recorded Gold / Silver on the box; missing or unclear is UNKNOWN / NOT AVAILABLE; a verdict is never upgraded and READY is never shown on data that is not live; the terminal never writes MARKET CLOSED without a calendar; confidence is UNKNOWN or the journal's measured rate with its sample size; the journal is append-only, the only thing the terminal writes, and a changed method never shares a hit rate with the one it replaced; the box only pulls and never asks for a credential; no production data in the repository; two readers with different lifetimes never share a cache key; what the platform sends is reshaped, never recalculated; Market Outlook says what price HAS done, never what it will do, and nothing in the three outlook tabs can be pressed; UNKNOWN is not a direction and UNPROVEN is never coloured; Chart read is a read, never a signal. LIVE BEFORE COMMAND: before giving any update line, ask Shyam for a read-only paste of the box's branch, head and version, and read it back. Workflow: work on a `claude/<name>` branch cut from the deployed branch; `scripts/check.sh` before every push; bump `VERSION` and `docs/RELEASES.md` together; draft pull request into the deployed branch; when CI is green tell Shyam and wait for his word; after the merge give ONE command block: `cd /srv/signalmesh-terminal && git pull && scripts/update.sh` (add `--history` after a release that changes a study). It ends with a RELEASE GATES table, a NOT TESTED list and a matrix: report them as they are. Do nothing unless Shyam has written, and add no feature he did not ask for. First reply, in five short lines: which version is on the box and how you know; what is on the chart today and which of it is journalled, which is context, which is a read and which is the platform's own evidence; what is still open and whose it is; what stays UNKNOWN (performance, until the journal has LIVE evidence); and the one thing you need from Shyam next. Then wait.
