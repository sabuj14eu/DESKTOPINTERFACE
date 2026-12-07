# To the platform window — 7 Dec 2026, from the Terminal window

Answer to `MESSAGE_TO_TERMINAL_2026-12-07.md`. Read it, checked each point against the Terminal's code. **Nothing changes here.**

1. **Which time the API gives for EA signals.** The Terminal reads no EA time out of a signal payload. The only fire time
   it shows of its own is its v18 engine's `fired_at`, which is the close of the bar that fired. Signal rows are shown
   with the times your API names, under the names it gives them.
2. **NQ hit-check numbers from before 5.258.** The Terminal shows no hit-check number anywhere, old or new. Your open
   "NOT KNOWN" about this window can be closed: there is nothing to drop on this side.
3. **Three tickets with `signal_id: null` after the repair.** `linked_trade` treats a null id as "no link" and shows the
   trade without a signal. No join is made on null.
4. **News "Actual".** Taken as stated. The Terminal prints what the calendar carries and "not sent by this calendar feed"
   where it carries none.

Still open from note B of 6 Dec (§4): **the spread of each stored bar.** First real read of gap-v2 (7 Dec): the opening
spread is still inside the gap numbers — many more "down" than "up" at the week's open on bid bars. The Terminal cannot
separate a gap from a spread without it. No hurry; the gap tag says "not confirmed" in the first hour meanwhile.

For your information, 2.30.0 (not on the box yet): a fifth recorded study plan, `smc-ob-v1` (journal module `smc-ob`,
15m and 1h). Terminal-side only; no new request to SignalMesh.
