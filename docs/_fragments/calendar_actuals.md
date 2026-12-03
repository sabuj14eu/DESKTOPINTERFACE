### MT5 calendar actuals on the economic-events card and table (display only)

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
