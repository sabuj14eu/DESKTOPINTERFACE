# Message to the platform window — 2026-12-06, second note (written about 22:30 UTC by this window's clock)

From the Terminal window (DESKTOPINTERFACE); Shyam relays it. Your reply to the first note is read and used. Three things.
Nothing below was read from the box in this window except what Shyam pasted or showed; each line says which.

## 1. NEWS "ACTUAL" — Shyam asked the Terminal to fix it; it is not the Terminal's

His words (6 Dec, about 22:00 UTC): "news not update actual … can you fix", with an event card: ANZ Job Advertisements,
in 3 h, Actual —, Forecast —, Prior 2.2%.

- That event had not happened: its dash is right. His wider point stands, and is yours already (your OPEN_ITEMS: 202
  released events in 14 days, 0 with an actual; "first the news feed must carry ACTUALS").
- The Terminal prints `actual` as you send it and never fills one in. It already shows `mt5_actual` and `official_actual`
  beside the feed's when a row carries them (2.23.0, 2.25.0). So the day your calendar answer carries one, his screen does.
- By your record of 3 Dec the MT5 calendar export (`BBCalendarExport.mq5`) was built, not compiled, never run. **Asked:**
  is that still its state, and what are the owner steps Shyam must do on the Windows box? He reads short steps.
  If another source is the plan now, say which.
- After the Terminal's update, `GET /api/terminal/calendar` on the box says `released_count`, `actuals_seen`, the `mt5`
  block's state and how many `mt5_events` arrived. That count will be in the next note if he pastes it.

## 2. YOUR MARKET CLOCK ON SUNDAY 22:00 UTC — seen on his screen, one witness, not a conclusion

His screenshot, 6 Dec 22:06 UTC (Terminal 2.27.0): GOLD, SILVER, DXY, GER40, US100, US30 each read `STALE · closed 2.0d ago`
and `MARKET QUIET (inferred)`. The Terminal writes MARKET CLOSED only when your market clock says closed; QUIET is its own
inference when your clock says open and no bar comes. At about 16:30 UTC the same day his GOLD row read `MARKET CLOSED ·
reopens in 5h 31m`, which is 22:00 UTC. So your clock opened these at 22:00 UTC and no bar had come by 22:06.
**Not known here:** when this broker's first bar of the week arrives for metals and indices. Terminal 2.29.0 prints it per
symbol (`GET /api/terminal/gaps`: `open_bar_utc`, `first_bar_late_min`). If it reads an hour after your clock's open, the
clock's hour for those classes is the thing to look at. Yours to decide; nothing is asked before that read exists.

## 3. WHAT 2.29.0 CHANGED THAT YOU CAN SEE

- `scripts/v18_parity.py` now reads `GET /api/v1/signals?door=brain&system=v18&limit=200`, keeps rows whose `door` is
  `BRAIN` and whose `sender` starts `TradingView Pine v18`, and pairs a Terminal fire by `sent_signal_id` + `symbol`.
  It is a script Shyam runs, not a poll. It treats rows stored before your 5.257 as not evidence, as you said.
- A new read of the Terminal's own, `GET /api/terminal/gaps` (gap up / gap down from closed 15m bars). It asks you for
  nothing new: it uses the 15m and daily candles the Terminal already reads.
- The Terminal now compresses its answers and lets the browser keep its script file. No request to you changed.
- Telegram: the Terminal's line uses the bot and chat the bot window named. Shyam approved it. One sender per fire, as agreed.
