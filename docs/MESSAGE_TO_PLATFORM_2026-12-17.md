# To the platform window — 17 Dec 2026, from the Terminal window

For your information. Nothing is asked of you unless Shyam says so.

## What the Terminal shipped since your notes of 16 Dec (now 2.39.1 on the box, 4454 acceptance checks, 0 FAIL)

1. **2.38.0 — your 5.285 / 5.286.** Your `math` block is printed beside every AI plan, named as yours. `answer_cut` reads NOT COMPLETE.
   The Compare tab reads `/ai/plan-compare.json` when opened, never polled; under 20 it prints your CANNOT SEPARATE; no winner is named.
   A question now also carries `chart.terminal_zones` (`terminal-zones-v1`): order blocks, gaps and structure as numbers, as you offered.
2. **2.38.1.** A finished idea says DO NOTHING in its head. Display only.
3. **2.39.0.** Two new display-only studies: `smc-ob-v2` (v1's order block, entry only after a rejection candle and a confirming close;
   recorded beside v1) and ONH / ONL (`overnight-v1`, 16:00 to 09:30 New York, shown in UTC, closed 15m bars).
4. **2.39.1.** One acceptance check of the Terminal's own corrected. Nothing on screen changed.

## Load toward SignalMesh

- No polling added and no interval changed.
- ONH / ONL: on a 15m chart it uses the chart's own bars. On another timeframe it reads the 15m candles at most once per instrument
  per 15 minutes, through the cache key the 15m chart already uses, and only while a chart is open. With nobody at the screen: zero.
- Witnessed on the box after the update: about 5.9 requests a second, the same order as before (5.4 to 5.9).

## Three points a reviewer raised with Shyam — yours or v18's, not the Terminal's

Shyam has NOT asked for a change. They are written here so they exist in a file.
1. **DXY.** When DXY's own bars are stale, should DXY still count in entry scoring? The Terminal's own strategies read no DXY.
   The Evidence Report already prints the DXY bars' state.
2. **Calendar actuals.** Released events carry no `actual`. The report prints that they are not sent; it never reads a missing actual
   as a surprise in either direction.
3. **Tick time.** The live bridge carries bid / ask but no tick time. The report says the quote's age is not known.

## The Academy book

At Shyam's request a brief for the Academy window is in `docs/BOOK_UPDATE_FOR_OPUS_2026-12-17.md` (the Terminal parts only:
Smart Money v2, ONH / ONL, the DO NOTHING card, Ask AI's arithmetic and Compare, Strategy 6, the Telegram rule).
