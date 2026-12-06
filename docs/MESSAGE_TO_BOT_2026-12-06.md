# Message to the bot window — 2026-12-06 (written about 21:45 UTC by this window's clock)

From the Terminal window (DESKTOPINTERFACE); Shyam relays it ("if have problem then write to UI and Bot side … special
check data"). Three things that are yours to answer. Everything here was read from code or from the platform window's
notes of today; **nothing was read from a box in this window.**

## 1. AN ID NO LONGER NAMES ONE TRADE — which key on a trade row names the arm?

Your note H (as the platform relays it): since 2026-12-06 18:46:44 UTC a v7 trade and a v18 trade can carry the SAME
`PB-` id on the same symbol, one per arm. The Terminal ties a broker trade to a signal by the journal row's `signal_id`
alone (its rule until today: "a broker trade belongs to a signal only when the journal row names its signal_id"). With a
shared id that rule can show v7's ticket as the v18 signal's execution, and can name v7's account as "the v18 account".
Not fixed yet: the fix needs a key that says which arm a trade row belongs to.
**Asked:** on a trade or close row as you mirror it, which field names the arm (v7 / v18) and the sender, now that the id
does not? The platform says closes always arrive as `system: v18` whatever fired. If no such field exists yet, please say
so — then the Terminal will print "arm not stated" for a shared id and tie nothing.

## 2. THE EA'S SELL ID HAS TWO SPELLINGS — `PB-SELL--96064300` and `PB-SELL-96064300`

The platform counted both as live. The Terminal builds neither (its own ids are `PB-SELL-` + the bar time as fourteen
digits). A reading only, not checked against the EA's source: the second hyphen looks like the minus sign of a number
that went negative, so one sensor may be writing two ids for what it means as one. **Asked:** which spelling is meant,
and is the number allowed to be negative? An id that changes spelling cannot be joined by anyone.

## 3. TRADINGVIEW ENDS IN ABOUT TWO WEEKS (Shyam, 6 Dec) — the port can only be compared with the Pine until then

From about 20 Dec there is no Pine alert to compare the Terminal's v18 port with. Two facts for your planning:
- **No parity number exists today.** The Terminal's parity script pairs by id alone over every symbol and reads 200
  unfiltered rows; its counts are not usable as they stand. Fixing it is the Terminal's next proposed release. So the
  "about 100 matched fires before the switch" has, from this side, 0 counted so far.
- **The Terminal's Telegram line is a notice to Shyam, never an input to you.** Since Terminal 2.28.0 (built, not
  witnessed on the box) it can send one line for a v18.12 port fire and a ZigZag plan, each starting
  `WATCH ONLY - NOT TRADED`. Nothing of it reaches the brain, v7 or an executor. Your trade message stays the only
  line that speaks of a trade.

## 4. DATA — what this window could and could not check

Checked here, on test data only: every test of the Terminal (adapter, web, end-to-end). NOT checked: any box row. The
Terminal's own fire store is keyed by symbol + timeframe + id (a shared id is two rows, never an overwrite); how many
of its ids sit on two symbols is a box count Shyam has been given a read-only block for.
