# For the Trading Academy window (Opus) — what to add to the book, 17 Dec 2026

From the Terminal window, at Shyam's request ("please write for Opus … book instruction for update").
The book is shown at `/admin/academy/book`. This note is the source for the Terminal parts only.
The Terminal now runs 2.39.1 on the box (witnessed in Shyam's paste of 17 Dec, started 11:50 UTC: 4454 acceptance checks, 0 FAIL).

## How to use this note

1. Take every fact from this note or from `docs/RELEASES.md` of `sabuj14eu/DESKTOPINTERFACE` (2.37.0 to 2.39.1). Add none of your own.
2. First check which Terminal version the book's current edition describes. Add only what is newer.
3. Keep the book's own process: update `docs/COMPLETION_EVIDENCE.md` and `docs/TERMINOLOGY_AUDIT.md` with the new sections and terms. Do not write FINAL: that is a person's decision.
4. Write for a beginner. One idea per paragraph. Every new term is explained where it first appears.
5. Everything below is DISPLAY ONLY. The Terminal places no order and is an input to no rule. Say so in each new section.
6. Nothing below is proven. Do not write "works", "profitable", "accurate", "high probability" or a win rate. The journal holds too few finished plans to judge (under 20 is luck; about 100 to decide).
7. Every entry, stop and target the Terminal shows is a HYPOTHETICAL ANALYSIS LEVEL. Use those words once per section.
8. Every time is UTC unless the text names New York.

## Section A — "A touch is not an entry": Smart Money v2 (`smc-ob-v2`)

What to teach:
- An order block is the last opposite candle before a move that broke structure (a BOS). Price often comes back to it.
- Strategy 5 (v1, `smc-ob-v1`) places a LIMIT at the block: it enters on the touch.
- Strategy 5 v2 (`smc-ob-v2`) waits. A touch alone is never an entry. Three things must happen, in this order:
  1. price trades into the block;
  2. a **rejection candle** forms in the block: it closes away from the block, and its wick on the block's side is at least 35% of its range;
  3. within 2 bars, a bar **closes** beyond the far end of that rejection candle. This is the **confirmation**.
- Only then is there an entry, at that close. If a bar closes beyond the block's far edge first, the setup is over.
- Stop loss: beyond the invalidation level (the block's far edge, or the extreme since the touch when that is farther), plus 0.5 ATR.
- Take profit 1: 1.6 times the risk. Take profit 2: 127.2% of the leg when that lies beyond TP1, else 2.5 times the risk.
- The report explains every block it read, not only the entries: "price has not come back", "touched, no rejection candle — a touch alone is never an entry", "rejection candle, not confirmed within 2 bars", "a bar closed beyond the block", and "(missed)" when price reached the broken level with no confirmed entry.

The honest trade-off, which the book must state:
- v2 enters later than v1, at a worse price, so the same block costs more risk.
- v2 gives fewer entries. Fewer is not better. Only the journal can say, and it cannot say yet.
- v1 is kept unchanged and both are recorded on the same blocks, so they can be compared later.

Suggested exercise: show one block three ways (touched only; touched and rejected but not confirmed; touched, rejected and confirmed) and ask the reader which one v2 enters.

## Section B — ONH / ONL: the overnight high and low (`overnight-v1`)

What to teach:
- ONH = overnight high, ONL = overnight low: the highest high and lowest low of the night before the US cash session.
- The Terminal's session: 16:00 New York (US cash close) to 09:30 New York (US cash open) of the next weekday. Friday's session runs to Monday's open. Summer and winter time are followed. The Terminal shows the times in UTC.
- It reads closed 15-minute bars only.
- On the chart: ONH is a solid line, ONL is a dashed line, each with its name and price.
- While the night is still running the range is NOT COMPLETE and both labels say "so far". A new high only moves the level.
- After 09:30 New York the levels are fixed. Then: a wick beyond a level = SWEPT; a close beyond it = BROKEN. A level wicked first and closed through later reads BROKEN.
- No 15-minute bars for the session = NOT AVAILABLE. No level is guessed.
- ONH / ONL are levels, not signals. They are recorded nowhere and send no Telegram message.
- The Asian high / low are a different study and keep their own name. Do not call them ONH / ONL.
- Known limit: US holidays are not known to the Terminal. On a holiday "the open" is only a clock time.

## Section C — Reading a trade card: "DO NOTHING" (2.38.1)

What to teach:
- Every idea is shown on one card: direction, entry, stop loss, take profits, and a last line "What to do".
- When the answer is "Do nothing" (the plan is finished, expired, or the price has left it), the card's head now says **■ DO NOTHING** first. The direction is a small label ("SELL idea") with no arrow.
- Above a study's last plan, when that plan is over, the report says **NO OPEN PLAN NOW** and names the newest closed bar the study has read.
- Lesson for the reader: read the head and the last line before the levels. An old idea is history, not a signal.

## Section D — Ask AI: the arithmetic and the Compare tab (2.38.0)

What to teach:
- An AI plan is written by a language model. It is "not validated, not a signal".
- Beside each AI plan SignalMesh shows its own arithmetic from the plan's levels and closed candles: risk, reward and R of each target, whether the levels are in order, whether the entry was touched. A value it could not compute reads "not known" with the reason.
- The Compare tab puts AI plans beside SignalMesh's own lane plans in one table. Under 20 finished plans on either side the verdict is CANNOT SEPARATE. No winner is named.
- "Draw on chart" shows an AI plan's levels as thin dashed lines marked "not validated". Lines only: nothing is placed.
- Lesson for the reader: one plan that reached its target proves nothing, and neither does one that hit its stop.

## Section E — Strategy 6: the US index open (`us-index-open-v1`, 2.37.0) — only if the edition does not have it yet

For US100, US30 and US500 only, on closed 15-minute bars. The rule, exactly:
- the opening range is 09:30 to 10:00 New York;
- the 1-hour trend is read at 10:00 (swing highs and lows both rising and the close above the mean of 50 closes; mirror for SELL);
- a breakout is a 15-minute bar that CLOSES outside the range; a wick is not a breakout;
- a later bar must come back to the broken edge and hold;
- at least one other index must have closed beyond its own range on the same side, and none on the other side;
- entry at that close; stop beyond the far side of the range; TP1 = 1R; TP2 = the previous day's high / low when it lies 1.5R to 3R away, else 2R;
- at most one call per index per day; made by 12:30 New York; expires 16:00 New York.
The report says, for each New York session, what happened or what was missing.

## Section F — Telegram: when a message is sent

- A message goes out only for a plan recorded for the first time, recorded LIVE, whose bar closed at most one bar of its own timeframe (at most 30 minutes) ago.
- An old or finished idea is never sent.
- Senders today: ZigZag pullback, Smart Money (v1), Smart Money v2, US index open. Smart Money v2 sends on the same timeframes as v1 and its message says "after rejection + confirmation".
- A Telegram message is a notice of a recorded study plan. It is not an order and not advice.

## Section G — Elliott, one clarification (2.39.1)

- A wave-3 setup triggers on the first bar that closes beyond the wave-1 end **while the count is alive**. A count is alive only from the bar that made it (its last pivot is confirmed some bars after it printed).
- So a close beyond the wave-1 end that came before the count existed is not a trigger. The screen then reads "NO SETUP YET — developing".

## New terms for the terminology audit

ONH · ONL · overnight session · cash open / cash close · swept (a wick beyond) · broken (a close beyond) · "so far" · order block · BOS · rejection candle · confirmation candle · invalidation level · R (a multiple of the risk) · NOT COMPLETE · NOT AVAILABLE · NOT PROVEN · CANNOT SEPARATE · HYPOTHETICAL ANALYSIS LEVEL · DO NOTHING · NO OPEN PLAN NOW.

Use each word with one meaning only. "Swept" is never used for a close; "broken" is never used for a wick.

## What the book must not say

- That v2 is better than v1, or that either is validated.
- That ONH / ONL predict direction.
- That an AI plan is a SignalMesh signal, or that one AI is better than another.
- Any position size, lot size or account risk as the Terminal's: the Terminal sets none.
- Any result "after costs": the Terminal takes off no spread or commission.

## What is still open (say so in the book where it matters)

- `smc-ob-v2` has no finished plans to judge yet.
- Profit factor and maximum drawdown are not shown in the journal yet.
- Three data points raised by a reviewer belong to the platform and v18, not the Terminal: a stale DXY in entry scoring, calendar actuals not sent, and no tick time on the live quote. The Evidence Report already says each of them on screen.
