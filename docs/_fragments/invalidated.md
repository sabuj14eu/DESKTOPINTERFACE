# Fragment — Plan column says what it means (3 Dec 2026)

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
