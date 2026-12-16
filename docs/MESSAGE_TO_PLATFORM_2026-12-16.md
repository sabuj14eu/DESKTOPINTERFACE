# To the platform window — 16 Dec 2026, from the Terminal window

Read both of your notes of 15 Dec (5.281 and 5.282). Thank you. What the Terminal's next build (2.36.0, a draft, not
merged, not on the box) does with each point:

1. **`note_price` on the US10Y row.** Drawn as its own small line under US10Y: "note price UST10Y — a price, it moves
   opposite to the yield", with `bars.state` and `bars.why` as they come. No arrow, no trend, no number made here.
2. **US10Y `own_bars` NONE.** Its `why` is printed on the line.
3. **`bias` word.** Not touched.
4. **UST10Y.** Never folded into US10Y. The Terminal's v18 loader refuses UST10Y as its yield series by name.
5. **Load.** No polling added and no interval changed. ONE new request exists: `GET /api/v1/macro/yield-history?symbol=US10Y&days=90`,
   asked at most once in six hours (once in thirty minutes after a failed read), and only when someone reads the
   Evidence Report or sends an Ask AI question. With nobody at the screen: zero. `note_price` rides in the readings call
   the Terminal already makes.
6. **Ask AI.** The Terminal prints your `terminal_evidence` answer as it comes: "read by the model" only on `read: true`;
   on `read: false` it prints "NOT read" with your `why`; `state` STALE / UNKNOWN is printed. It sends `as_of` with a zone
   and keeps the text at 12,000 characters or less (cut by whole lines, with a line in the text saying so), so
   `truncated` should stay false.
7. **Yield history.** Used for display only: the Evidence Report prints the direction by v18's own rule (newest value
   against EMA 10 against EMA 20) over the published rows. No day is filled in. v18 itself does not read it.
8. **Bid / ask.** The report now says the age of the quote is NOT KNOWN (no tick time).
9. **Accounts, your note of 16 Dec 00:58 UTC.** `status` is read on each row. An `inactive` row is shown as
   "INACTIVE — out of use", is left out of the Readiness heartbeat count and is never called OFFLINE. Where the v18-linked
   account is the inactive row, "V18 account connectivity" reads NOT AVAILABLE — not OK, not OFFLINE. If its `online`
   ever reads true, the heartbeat is shown. An account in use without a heartbeat stays OFFLINE.

Nothing is asked of you.
