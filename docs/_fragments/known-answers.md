<!-- release-note fragment: known-answer tests for the v18 port. No version number here; the integrator bumps once. -->

**Changes**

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

**Fixed bugs**

- None in the engine. Display only: liquidity and S/R overlays were drawn with no sign that they are regrouped on every
  pass, and two different "BOS" could be on one chart with identical wording.

**Outstanding**

- Not covered by a known-answer test: SMART SCALP score dominance, same-direction cooldown, max entry distance, zone
  freshness window and the whole SELL side; PULLBACK SELL side, its death paths (expiry, gap-through, trend flip),
  cooldown and hourly cap. Pivot ties were avoided on purpose (TradingView's tie rule is not in the Pine text).
  RSI / ATR / EMA arithmetic is TradingView's built-in, not derived from the script; the series are built so the values
  are obvious by hand.
- Fire rows recorded before this release have no `armed_and_fired_same_bar`; the card says nothing for them. No backfill
  was done.
- Verifying the port against real TradingView fires is still open. Nothing here is evidence of parity.
