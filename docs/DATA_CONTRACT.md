# Terminal data contract (`/api/terminal/*`)

All routes are GET except the two execution POSTs, which never reach a broker. No route writes to the forecast journal: only the server-side recorder does.
Every payload carries `as_of` (adapter clock) and, where a price appears,
`provenance` {provider, source, engine_as_of} and `freshness` {state, age_min,
limit_min, detail} exactly as the engine reported them.

| Route | Returns | Source |
|---|---|---|
| `GET /health` | adapter version, provider (name, is_fixture), upstream `/readyz`, execution flags, symbols, timeframes | — |
| `GET /instruments` | DISCOVERED instruments: SignalMesh `DEFAULT_SYMBOLS` (via `/api/v1/news/state`, no filter) ∪ symbols seen in `/api/v1/signals` ∪ the platform's own symbol table (precision + macro constants) ∪ `SMT_SYMBOLS` pins; per instrument: category, decimals, `available`, `timeframes` actually stored (measured via `/api/v1/market/candles`), origins. `watch` = available instruments (pins restrict, never add) | news/state, signals, candles |
| `GET /coverage?symbol` | per timeframe: stored, newest bar, freshness | candles |
| `GET /market-watch` | rows: price (last closed 1m close), ts, age, freshness, change_pct (engine session change), bias, engine_status, summary, direction, lane_decision; portfolio | candles 1m, snapshot, desk, portfolio |
| `GET /candles?symbol&tf&n` | `CandleSeries` {time (epoch s, bar open), o/h/l/c, volume (tick), spread, source}, freshness, closed_only=true | market/candles |
| `GET /live?symbol&tf` | **forming-bar-v1** (display only): `state` (LIVE · FROM_1M · CLOSED_ONLY · STALE · DOWN · NOT_CONFIGURED · NO_SESSION …), `source` (`bridge` \| `closed_1m`), `bars[]` newer than the newest stored closed bar {time, o/h/l/c, forming}, `bid`, `ask`, `spread` (bridge only) | `/chart/candles.json` with the user's session cookie; else candles 1m |
| `GET /smc?symbol&tf` | **smc-v1** display-only studies of one analysis timeframe (5m…1d, 1w): `swings`, `structure` (BOS / CHoCH, external and internal), `pending`, `fvg`, `order_blocks`, `liquidity`, `inducement`, `sr`, each row with `tf`, `time`, `confirmed_at`, `status`, `status_at`; `methodology`, `through_close`, `calculated_at`, `source` | candles (closed) |
| `GET /smc/key-levels?symbol` | previous day / week / session highs and lows with swept state | candles 1d, 1h |
| `GET /forecast/daily?symbol` | **daily-forecast-v1** (terminal study): `state`, `adr`, `day_start`, `day_high`, `day_low`, `top_raw`, `bottom_raw`, `top`, `bottom`, `top_snapped_to`, `top_done`, `completed_by`, `used_pct`, `move_pct`, `status`, `scenarios[]` (hypothetical fade, journalled), `history[]`, `outlooks{}` (UNKNOWN without 14 completed periods), `confidence`, `journal[]` (measured hit rates), `methodology`, `through_close` | candles 1d + 15m (else 1h) + 4h, closed |
| `GET /studies?symbol&tf` | **pattern-studies-v1** (terminal study; the route writes nothing): `state`, `through_bar`, `through_close`, `bars_used`, `atr`, `recorded{}`, `journal[]` (Wolfe / Elliott hit rates and average R for this symbol and timeframe), `methodology`, and `fib{}`, `avwap{}`, `wolfe{}`, `elliott{}`, `vp{}` — see the section below | candles of `tf` (500), closed; 1d (60) for the broker day start |
| `GET /forecast/ranking?symbol` | **rotation-v1** (terminal study): `rows[]` {rank, symbol, used_pct, move_pct, state, action, session_ok, score} for every market-watch instrument, `go_trade`, `go_symbol`, `sessions`, `methodology`. Not a signal, not journalled | the same closed candles |
| `GET /journal?module&symbol&tf&limit` | **journal-v1 / score-v1** — the terminal's own forecast record: `state`, `store` (counts, `append_only`), `recorder` (running, modules, last pass), `stats[]` (per module / symbol / timeframe / origin, with `finished` = sample size and `sample` word), `rows[]` (forecast + `outcomes[]` + `result`), `rules[]`. Reading writes nothing | the terminal's own SQLite file — **not SignalMesh** |
| `GET /decision?symbol` | `DecisionView` — see below | snapshot, desk, signals, news/state |
| `GET /signals?bucket=all\|active\|pending\|history&symbol` | `SignalRef[]` + the bucket rule | signals |
| `GET /signals/{signal_id}` | **signal information**: `origin` (each value with the field it was read from, `UNKNOWN` otherwise), `validation`, `invalidation`, `lifecycle` (six stage rows), `execution`, `is_broker_execution` | signals, trades |
| `GET /trades?status=all\|open\|closed` | `TradeRow[]` (+ `signal_id`, `account_masked`, `ticket` when the journal row carries them) | trades |
| `GET /accounts` | **account-contract-v1**: `accounts` (connected, selectable), `disconnected`, `mode` (`PER_ACCOUNT` \| `PORTFOLIO_TOTAL`), `note`, `default` | `SMT_ACCOUNTS_PATH` (default `/api/v1/accounts`), else portfolio |
| `GET /account?id` | one account: `account`, and the FOUR position kinds each with `state`, `count` (null = not known, never 0), `rows`, `source`: `broker_positions`, `broker_orders`, `journal_positions`, `journal_orders` (**position-source-v1**); `closed`; the older `positions`, `orders`, `counts` keep their meaning (the rows on screen) with `positions_kind` / `orders_kind` naming which kind they are | accounts row, trades |
| `GET /performance` | stats, portfolio, ea_performance (verbatim) | stats, portfolio, ea/performance |
| `GET /news?symbol` | news-state board, facts, macro scorecard summary, events next 12 h | news/state, news/facts, macro/scorecard, snapshot |
| `GET /outlook?symbol` | **outlook-views-v1** — SignalMesh's Market Outlook, reshaped only: `state` (`OK` \| `NOT_BUILT`), `plain`, `read` (the three answers and every level), `overview[]`, `track`, `decimals` | market/outlook |
| `GET /call-ledger` | **outlook-views-v1** — the system's own calls: `state`, `plain`, `definition`, `board`, `rows[]` | ledger/system |
| `GET /turning-points` | **outlook-views-v1** — the Turning Point test record: `state`, `plain`, `overall`, `gate`, `question`, `cells[]` (stored rows never asked for) | turning-points |
| `GET /sources` | per symbol × tf feed freshness, evidence sources, price_source words | candles, sources/evidence |
| `GET /system` | adapter, upstream readiness, portfolio, macro engine state, `macro_reading` (the macro words with what they are ready for), `execution` (+ `gates`, `readiness`), `readiness` (five rows, **readiness-v1**) | readyz, portfolio, macro/engine, accounts, trades, signals?system=v18 |
| `GET /execution/modes` | Manual AVAILABLE · MT5 DISABLED · cTrader NOT_CONFIGURED, each with its account types; the gates (all NOT BUILT); the Phase 6 rules | — |
| `POST /execution/ticket {symbol, mode}` | Mode A: pending-order text when the engine says READY, else `available:false` with the engine's word | snapshot |
| `POST /execution/place` | **always 403** in this phase | — |

## Instruments

Every instrument SignalMesh stores is drawable; the list and the venue are SignalMesh's, the terminal adds none of its own. Discovery probes SignalMesh's own symbol names for stored candles; a name the reporter sends that SignalMesh has no alias for is stored under that raw name and stays invisible here until SignalMesh maps it (its `canonical_symbol` table).

## price-contract-v1 — which price is which

Every price the terminal shows is exactly one of these, labelled, never blended:

| Kind | Where shown | Engine source | Timestamp shown |
|---|---|---|---|
| `tick` | header, "tick: n/a" | none — SignalMesh stores no bid/ask/tick | — |
| `last_closed_1m` | header price, market watch | `/api/v1/market/candles?tf=1m` newest bar `close` | bar open–close span, "closed N ago" |
| `chart_last_bar` | chart header | newest closed bar of the chart's timeframe | bar span, "closed N ago" |
| `engine_reference` | decision panel, chart footer | `snapshot.market.last_close` on `last_bar_ts` (the 15m bar the decision, ATR and structure were measured on) | 15m bar span |
| `drift` | chart footer | desk `ref-drift-v1`: engine_reference vs the newest 1m bar, in ATR | engine's own |

Freshness ages carry their basis: the engine's gate counts **since bar open**
(`bar-clock-v1`, basis `since_open`); the UI also prints **since close**, so a
15m bar 39 min since open is shown as 24 min since close.

## Provenance — the per-candle `source` is the authority

SignalMesh returns a static `price_source` line ("MT5 via mt5_reporter …") on
every market response. The terminal shows it as **platform label** only. The
authority is each candle's own `source` field (`mt5:<login>` from the reporter).
`source_kind` classifies it: `mt5_reporter` · `bridge` · `fixture` · `unstated` ·
`other`, with a `source_warning` for anything that is not the reporter feed.
`/sources` gives a one-line `verdict` ("ALL MT5 REPORTER" or "NOT ALL BROKER DATA — kinds seen: …").

## BUY / SELL side states (`sides`, rule in `side_rule`)

Derived from the engine plan only: READY = plan READY and its order type is this
side · INVALID = plan NO TRADE (both sides), or plan WAIT because this side's own
plan expired or conflicts with bias · WAIT = otherwise. The reason is the engine's.

## Expired plans

A signal past the engine's 12h lifecycle (`planner.SIGNAL_FRESH_H`) is returned
as `expired_plan` (signal + levels + note) and **never** in `levels`. The chart
draws it only when the "expired plan" toggle is on, dotted grey, labelled
"(history)". Trade History → "expired & rejected plans" lists them.

## DecisionView

* `engine_status` — `planner.build_plan` status verbatim: READY / WAIT / NO TRADE.
* `summary` — the three-word display: READY → READY, WAIT → WAIT, NO TRADE → INVALIDATED.
* `order_type, entry, sl, tp1, tp2, rr1, rr2, grade, score, reason, why[], conflicts[], lifecycle, distance_atr, gates[]` — plan verbatim.
* `bias, structure, regime, atr, last_close, last_bar_ts, tradeability, session_change_pct, recent_high/low, session_high/low, levels_ladder` — snapshot market block.
* `news_risk, news_events[], news_state` — snapshot news + news-state-v1 row.
* `macro{}` — gated macro biases with their state.
* `freshness{candles,bias,news,plan}` — unified FreshnessStatus, never upgraded.
* `exposure` — MT5 positions/orders for the symbol (heartbeat truth).
* `signal` — the signal behind the levels (id, system, status, age_h, stale, council, `market_structure`, and `pine`: the sensor's own alert fields verbatim from `Signal.raw_payload` — trend, choch, inducement, sweep, trap_bias, loc_zone, killzone, htf_align, level_src, ny_regime … only the keys it sent).
* `levels[]` — CURRENT chart lines only {key, label, kind, value, stale=false, origin}; `levels_rule` names the selection rule.
* `expired_plan` — the expired signal and its levels, history only.
* `price` — price-contract-v1 block. `sides` — BUY/SELL states. `side_rule` — the rule text.
* `lane` — desk intraday candidate: engine, decision, reasons, confirmation wording (chart._WAIT_CONF), stage.
* `invalidation[]` — the engine's own NO TRADE reason, conflicts, stale plan/candles, and the SL life rule.

## Freshness vocabulary

LIVE (usable) · STALE (exists, too old — INVALID for decisions, never neutral) ·
UNKNOWN (no data, proves nothing) · INVALID (failed validation). Thresholds are the
engine's (`limit_min`); the adapter copies them.

## What the chart draws from SignalMesh, and what it cannot

Drawn, all from engine output: the current plan's Entry / SL / TP1 / TP2; the
expired plan (toggle, history); the structural level ladder with its names and
timeframes (session high/low, recent high/low, 1h/4h highs and lows — closed-bar
facts from `brief.level_ladder`); the engine's 15m structure word (HH/HL · LH/LL ·
MIXED · UNKNOWN) with bias and regime; and the sensor's own words on the latest
signal (Pine's `trend`, `choch`, `inducement`, `sweep`, `trap_bias`, `loc_zone`,
`killzone`, `htf_align` …) with the signal's age.

Not drawn, because SignalMesh does not store them: supply/demand zone boxes,
premium/discount bands, BOS/CHoCH marks at specific bars, previous-day high/low.
The Pine indicator computes those on TradingView and sends only the words above
in its alert. The terminal shows nothing it cannot trace to a stored value.

## account-contract-v1 — broker accounts

Broker truth only. Two sources, in this order:

1. **Per-account route** — `GET {SMT_ACCOUNTS_PATH}` on SignalMesh (default `/api/v1/accounts`): a list (or `{"accounts": [...]}`) with one row per broker account as the MT5 reporter heartbeat describes it. Keys read, MT5's own `account_info()` names first:
   `login` · `company`/`broker` · `server` · `platform` · `trade_mode`/`mode`/`is_demo` · `currency` · `leverage` · `balance` · `equity` · `profit`/`floating_pnl` · `margin`/`used_margin` · `margin_free`/`free_margin` · `margin_level` · `online` · `last_heartbeat`/`last_seen` · `updated_at` · optional `positions[]`, `orders[]` (`ticket, symbol, direction, order_type, lots, entry, sl, tp, profit, open_time`).
2. **Fallback** — the route answers 404: SignalMesh's `/api/v1/portfolio`, which is ONE total over every reporting account (`balance, equity, free_margin, floating_pnl, accounts, online`). With one account it is that account. With several it is a single entry marked `combined: true`, attributed to no account.

Rules: a key the row does not carry is `null` and the UI prints **NOT AVAILABLE**; nothing is derived (used margin is *not* equity − free margin); DEMO / LIVE only from the broker's word (`trade_mode` 0 demo, 2 real), else UNKNOWN; the full account number never reaches the browser (masked `••••1234`, opaque `id`); `field_sources` names the upstream field per value. Only `connection == ONLINE` accounts are selectable. Journal rows are shown under an account only when they carry that account's number, or when there is exactly one account; otherwise nothing is shown rather than mixed.

## account-snapshot-v1 — the reporter's heartbeat and the balance / equity snapshot are two times

`AccountView.last_heartbeat` = when the MT5 reporter last reached SignalMesh. `snapshot_at` = when the balance / equity shown were stored, with `snapshot_basis`:

* `FIELD` — the row names a snapshot time of its own (`account_snapshot_at`, `snapshot_at`, `balance_updated_at`, `updated_at` …). SignalMesh sends none today.
* `SAME_HEARTBEAT` — only on SignalMesh's own `/api/v1/accounts`: its `POST /api/v1/heartbeat/account` writes balance, equity, free margin, floating P/L and the heartbeat time in one request, no other route writes either, and its reporter sends that request only after the broker terminal answered `account_info()`. The heartbeat time is therefore shown as the snapshot time **and named as its source**. It is SignalMesh's receive clock, not the broker's.
* `NOT_SENT` — anything else (the portfolio fallback, another accounts route, no heartbeat time, a row with no figure). The UI prints **NOT SENT BY SIGNALMESH**; no time is guessed.

`connection` ONLINE / OFFLINE is SignalMesh's `online`: the reporter's heartbeat inside SignalMesh's own window. `connection_basis` says so; the UI prints REPORTER HEARTBEAT ONLINE, never a bare ONLINE. It is not a broker connection test.

## position-source-v1 — four kinds, never merged

| Kind | Exists when | Otherwise |
|---|---|---|
| broker-confirmed open positions | the account row itself carries a `positions` list (the reporter's whole set from the broker terminal) → `state REPORTED`, `count` = its length (0 allowed: a reported empty set is the only broker zero) | `state NOT_AVAILABLE`, `count null`, "NOT AVAILABLE — SignalMesh sends no broker-confirmed positions" |
| broker-confirmed pending orders | the same, `orders` list | the same, "… pending orders" |
| SignalMesh journal positions | `/api/v1/trades` rows with status `open` attributed to this account → `state OK`, `count` | `NOT_ATTRIBUTABLE` or `ERROR`, `count null` |
| SignalMesh journal orders | the same, status `pending` | the same |

A journal row is the last status the reporter posted for one ticket. The journal is SignalMesh's record, not the broker's current set: a ticket the broker dropped stays `open` there until something retires it, and an empty list is not a broker statement of "none". So a journal count is never printed under a broker heading, and a missing broker figure is never 0.

## readiness-v1 — READY is always said of something

* **Macro engine** (`macro_reading`): SignalMesh's `/api/v1/macro/engine` `snap_ready` / `snap_state`, printed as "Macro engine: READY (analysis data only — not an execution state) · snapshot FRESH". Never an execution state.
* **Plan state**: `DecisionView.summary` READY / WAIT / INVALIDATED is headed "SignalMesh plan state · not execution readiness".
* **Execution** (`execution.readiness` on `/health`, `/system`, `/execution/modes`): counted from the gate list and `can_place`. `NOT READY` while any gate is NOT BUILT; the best word that exists is `NOT VERIFIED` — there is no execution READY in the code.
* **Readiness summary** (`/system` `readiness.rows`, each with `state`, `detail`, `fact`):

| Row | Words | Driven by |
|---|---|---|
| Account heartbeat | NOT AVAILABLE · WARNING (no account inside the window) · PARTIAL · OK (every account inside the window AND every row names its own snapshot time) | `/api/v1/accounts` `online`, `last_heartbeat`, a snapshot field |
| Broker position reconciliation | NOT VERIFIED (always: no broker set is sent, and the reconciliation gate is NOT BUILT) | a `positions` / `orders` list on the account row; the gate |
| V18 account connectivity | HEARTBEAT ONLINE · WARNING (its account outside the window, or not identifiable while some account is) · UNKNOWN | the account whose `/api/v1/trades` rows are linked to a v18 signal (`/api/v1/signals?system=v18`), then its `online` |
| Execution safety gates | NOT READY while any gate is NOT BUILT | `brokers/base.GATES`, `can_place` |
| Live trading readiness | NOT READY while any row above blocks; never READY | the four rows above |

`tests/test_execution_pins.py` pins the gate names, NOT BUILT everywhere, and the exact `place()` refusal.

## Signal information — the five stages

| Stage | DONE when | Otherwise |
|---|---|---|
| A · generated by SignalMesh | `signal.created_at` exists | UNKNOWN |
| B1 · approved by the brain council | `signal.status` approved / executed | NOT_DONE (pending) · REJECTED |
| B2 · approved by the user | never in this phase — the terminal has no approval function | NOT_RECORDED |
| C · order submitted to the broker | a journal row names this `signal_id` | REPORTED when `signal.status == executed` with no linked row · NOT_RECORDED |
| D · order filled by the broker | the linked row is open/closed with an entry price | UNKNOWN / NOT_RECORDED |
| E · position closed | the linked row is closed | UNKNOWN / NOT_RECORDED |

`origin.originating_engine` is `signal.system` (v18, v7, NQ-EA …); `strategy_name` and `strategy_version` are read from the signal row or its `raw_payload` (`strategy`, `method`, `plan_kind`, `kind` / `strategy_version`, `version`, `script_version`) and are `UNKNOWN` when SignalMesh sent none. `is_broker_execution` is true only with a linked journal row.

## forming-bar-v1 — the bar that is still forming

`/candles` is closed bars only and stays so. `/live` is a separate, display-only answer:

1. **bridge** — SignalMesh's `/chart/candles.json` (its own live chart route: the bot box candle feed with `forming` on the last row and bid/ask), read with the SignalMesh session cookie of the user's own request, redirects not followed. Used only when the reply is the live feed (`feed == "live"`, no `live_state` fallback marker) and its state is LIVE; rows off the timeframe grid or not newer than the stored closed series are dropped.
2. **closed_1m** — otherwise, for 5m…4h: the stored closed 1m bars since the forming bar opened, aggregated (first open, max high, min low, newest close). Built only while the 1m series is LIVE.

Any other state is returned as a word with the reason and no bars. Nothing from `/live` reaches `/candles`, `/decision`, an indicator or `verify_parity.py`.

## smc-v1 — Smart Money Concepts studies (display only)

The terminal's own calculation, in `adapter/signalmesh_terminal/smc.py`, from SignalMesh's stored closed candles. **Not engine output, not the Pine sensor's structure, and an input to nothing.**

* Closed candles only. Every structure has `confirmed_at` = the close of the bar that established it; a swing pivot is confirmed L bars after it (external L=5, internal L=2).
* No lookahead and no repaint of confirmed structures: `tests/test_smc.py` analyses every prefix of a series and requires the same structures as the full analysis, up to that prefix's last close.
* **Liquidity and S/R rows CAN CHANGE after the fact.** They are regrouped on every pass from the newest ATR tolerance, the newest swings and the last close, so a row can move, merge or be renamed; the prefix test above does not cover them and a second test shows that they do change. Their chart labels end with "can change later" and the toolbar says so while either is on. Previous day / week / session levels come from closed bars and are not marked.
* **BOS / CHoCH here are smc-v1's own definition, not the v18 indicator's.** Different levels, different bars. On the chart smc-v1's labels start with "SMC" and the v18 drawing's with "v18".
* A close beyond a swing is a break (BOS, or CHoCH when against the trend so far); a wick beyond with a close back is a liquidity sweep. Never the same event.
* Status moves forward only and names its bar: FVG fresh → partial → mitigated; order block fresh → tested → invalidated; liquidity unswept → swept / broken; inducement potential → swept / broken.
* `sr` clusters and equal-high / equal-low grouping are derived from the confirmed swings at each bar close.
* `1w` = closed ISO weeks aggregated from closed daily bars. Fewer than 30 bars, or a timeframe SignalMesh does not store, is a stated state with no structures.

## journal-v1 / score-v1 — the forecast journal (the terminal's own store)

One SQLite file (`SMT_JOURNAL_PATH`, `/data/journal.sqlite` on the named volume `signalmesh_terminal_journal`), written only by `adapter/signalmesh_terminal/journal.py`. **Not SignalMesh's database; nothing is sent to SignalMesh.** Every level in it is a HYPOTHETICAL ANALYSIS LEVEL of a display-only study.

* **`forecasts`** — one row per forecast, written once: `id` (deterministic from module, symbol, timeframe, forecast bar, direction, pattern — the same forecast found again is not a second row), `symbol`, `timeframe`, `module`, `method_version`, `direction`, `pattern`, `status` (when recorded), `entry_mode` (`at_close` \| `zone`), `entry_low`, `entry_high`, `sl`, `tp1`, `tp2`, `invalidation`, `horizon_bars`, `made_bar` (the closed bar it was made on), `made_price`, `origin` (`LIVE` = recorded at its own bar, `BACKFILL` = `lag_bars` later), `recorded_at`. A forecast missing any level, or with levels out of order, is refused whole.
* **`outcomes`** — result marks, one row each, never changed: `event` (ENTRY · TP1 · TP2 · SL · INVALIDATED · EXPIRED), the deciding `bar`, `price`, `score_version`.
* **Append-only in the database**: triggers abort every UPDATE and DELETE on both tables. There is no write route.
* **score-v1**: closed bars only, and only bars after the forecast's own bar · `zone` entries need a later bar to touch the zone; a close beyond `invalidation` before that is INVALIDATED · after entry a bar touching the stop is SL even if it also touched a target; in the entry bar of a zone a target does not count · TP2 implies TP1 · no final result after `horizon_bars` closed bars is EXPIRED. Scoring a prefix of a series gives exactly the first events of scoring the whole series (`tests/test_journal.py`). Stored marks are never replaced; only later ones are added.
* **Statistics**: per module / symbol / timeframe / origin. `finished` = entered and ended; rate = TP hits ÷ `finished`; `sample` = LUCK (< 20) · SMALL SAMPLE (20–99) · JUDGEABLE (≥ 100). Open and never-entered forecasts are counted beside the rate, not in it.
* **Recorder** (`recorder.py`): one background pass a minute inside the adapter — every registered module on the closed bars of every instrument that stores the module's timeframes, then scoring of every unfinished forecast. With no module and no open forecast a pass asks SignalMesh for nothing. `fixture-demo` exists only beside the fixture provider (refused in production) and is not a study.

## daily-forecast-v1 / rotation-v1 — forecasting studies, step 2 (display only)

The terminal's own calculation in `adapter/signalmesh_terminal/forecast.py`, ported from Shyam's Pine scripts (Metal Hunter V15 §13D, MH15 PLUS §13H). **Not engine output; an input to nothing; no order.** Every entry / stop / target is a HYPOTHETICAL ANALYSIS LEVEL; levels are CALCULATED, horizons are ESTIMATES.

* **ADR** = mean (high − low) of the last 14 completed stored daily bars before the day. **The day is the broker's** (where the stored daily bars start), not TradingView's 17:00 New York day.
* **Today** = closed intraday bars (15m, else 1h) since the day started: `day_start` = last closed daily bar + k × 24 h. Fewer than 15 closed daily bars, no intraday bar in the new day, or daily bars behind the intraday bars → `state: NOT_AVAILABLE` with the reason and no levels.
* `top_raw = day_low + ADR`, `bottom_raw = day_high − ADR`; `top = max(snap(top_raw), day_high)`, `bottom = min(snap(bottom_raw), day_low)`; snap = onto the newest confirmed 4h swing (smc-v1, L=5) or the previous day's high / low when within 0.5 × ATR(14, 4h).
* `top_done` and `bottom_done` are one condition (range ≥ ADR), as in Pine; `completed_by` names the extreme whose bar completed the range.
* **Scenario (terminal's own rule)**: on the first closed 15m bar where the range reaches ADR — fade that extreme from the bar's close; SL = invalidation = extreme ± 0.25 ADR; TP1 / TP2 = 0.25 / 0.5 ADR back; horizon = the bars left in the broker day (at least 4, else no scenario). One per day, recorded by the journal module `daily-forecast` on 15m.
* **Outlooks**: weekly, monthly, 3-month by the same formula on closed ISO weeks / months / quarters built from stored daily bars; fewer than 14 completed periods → UNKNOWN (6-month).
* **Ranking**: `used_pct`, `move_pct`, state and action thresholds 35 / 85 / 100, `score = (room × 0.5 + min(|move|, 60)) × (1 in session, else 0.5)`; GO TRADE = highest score. Sessions in New York time: Asia 19–03, London 03–08, New York 08–17.
* **No lookahead / no repaint**: `audit.daily_forecast_audit` runs the module on every prefix of a series with only the daily bars closed by then, and requires the same forecasts as the full series (`tests/test_forecast.py` on seeded series; `scripts/history_check.py` on recorded history, on the box).
* **Confidence**: `UNKNOWN`; the UI replaces it with the journal's measured hit rate only from 20 finished forecasts for that symbol.

## pattern-studies-v1 — Fibonacci, anchored VWAP, Wolfe, Elliott, volume profile (display only)

`adapter/signalmesh_terminal/studies.py`. One payload per symbol and timeframe from the 500 newest closed bars. The route
writes nothing and there is no write route. Every entry / stop / target is a `HYPOTHETICAL ANALYSIS LEVEL`.

| Key | Content |
|---|---|
| `fib` | `state` OK / NONE; `direction` UP / DOWN; `a`, `b`, `c` (pivot kind, price, bar time); `levels[]` (`ratio`, `price`, `reached`); `status` ACTIVE / INVALIDATED; `invalidation` = C; `next_level`; `log[]` of every set with the bar that made it; since fib-plan-v1 also `plans[]` and `method_version` (section fib-plan-v1 below) |
| `avwap` | `state` OK / NONE / NOT_AVAILABLE (no tick volume); `anchors[]`: `id` swing-high / swing-low / day, `anchor_time`, `value`, `sd`, `upper`, `lower`, `side`, `distance`, `distance_atr`, `points[]` (bar time, VWAP) |
| `wolfe` | `state` OK / DEVELOPING / NONE; `pattern` (five `points`, `entry`, `sl`, `tp1`, `tp2`, `epa`, `rr1`, `rr2`, `apex_time`, `expires_time`, `status`, `status_bar`, `made_bar`); `developing` (four points, `point_5_limit`, no levels); `last_finished`; `log[]` |
| `elliott` | `state` OK / UNKNOWN; `count` and `alternative` (`direction`, `wave` 3-6, `text`, `invalidation`, `break_level`, `target_1`, `target_2`, `ratios`, `points`, `confirmation`); `abc[]`; `log[]` of STAGE / FAILED / ENDED / UNCLEAR events with their bar |
| `vp` | `state` OK / NOT_AVAILABLE; 40 `rows[]` (`low`, `high`, `volume`, `pct_of_max`, `in_value_area`, `poc`); `poc`, `vah`, `val`, `value_area_pct`, `hvn[]`, `lvn[]`, `position`; `volume_kind` = MT5 tick volume |

Rules: a pivot is a bar's own high / low, confirmed L bars later (5 Fibonacci and VWAP anchors, 8 Elliott, 10 Wolfe); each study
is a walk forward over the closed bars; the `log` of the first n bars is the beginning of the `log` of all bars
(`tests/test_studies.py`, `audit.pattern_studies_audit`, and on the box `scripts/history_check.py`). Only a status moves forward.

**What is journalled (journal-v1 rows, modules `wolfe-wave` and `elliott-wave`, timeframes 15m / 1h / 4h).** Recorded by the
server-side recorder at each closed bar, never from the browser: a confirmed Wolfe wave (`pattern` "WOLFE WAVE BULLISH / BEARISH",
entry = close of the detecting bar, `sl`, `tp1`, `tp2`, `invalidation` = `sl`, `horizon_bars` = bars to one pattern length after the
apex) and a valid Elliott stage ("ELLIOTT … WAVE 3 setup", "… WAVE 5 running", "… 5 WAVES DONE — A-B-C"; entry = close of the stage
bar, `sl` = the stage's invalidation, the stage's two targets, `horizon_bars` = twice the bars the count has taken). Not recorded:
a developing Wolfe, an unknown / failed / alternative Elliott count, the wave-4 stage, a setup whose entry is not between stop and
TP1, anything made in the first 120 loaded bars, and nothing at all from anchored VWAP, the volume profile or the Fibonacci
extension LEVELS. (The Fibonacci entry / SL / TP plan is its own method and journal module: `fib-plan-v1` below; `recorded.fib`
is `true` since that method exists.)

**r-v1 — result in R** (`r_multiple` on a journal row, `r_avg` / `r_n` / `r_total` on a hit-rate group; derived from the recorded
events at read time, never stored): TP2 = `rr2`, TP1 without TP2 = `rr1`, SL before any target = −1, expired after entry or never
entered = null.

## swing-setups-v1 — candle pattern on a confirmed swing, with hypothetical levels (display + journal, 2.15.0)

`adapter/signalmesh_terminal/swingsetups.py`, under the key `swing` of `/studies`. The route writes nothing.

| Field | Content |
|---|---|
| `state` | OK / NONE / NOT_AVAILABLE (fewer than 60 bars); `recorded_here` (this timeframe is journalled); `recorded_on` |
| `setups[]` | newest 30: `side` LONG / SHORT, `signal_word` BUY / SELL, `swing` HH / HL / LH / LL, `pattern` (candle), `name`, `with_structure`, `swing_price`, `swing_time` (the pivot bar), `made_bar` (the CONFIRMING bar, `lag_bars` = 5 later), `entry`, `sl`, `tp1`, `tp2`, `tp2_rule` (opposite swing / 2R), `rr2`, `expires_time`, `recordable`, `status` and `events[]` (score-v1 on the loaded bars), `done` |

**Journalled** as module `swing-setup`, method `swing-setups-v1`, on 15m / 1h / 4h: `pattern` = `name`, entry_mode `at_close`, `invalidation` = `sl`,
`horizon_bars` 50, `detail` = swing, swing price / time, candle, with_structure, tp2_rule, lag. Not recorded: anything in the first 120 loaded
bars, a setup whose previous same-kind or opposite swing is more than 100 bars back (a sliding window might not hold it), and a setup whose
stop was already crossed when the swing was confirmed. Prefix audit: `audit.swing_setups_audit`, tests on series with time gaps.

## zigzag-v2 — confirmed swing line, HH / HL / LH / LL, with-structure pullback plan (display + journal, 2.16.0; v2 from 2.16.1)

v2 pivot rule: highest of the 10 bars before it, then a 2 x ATR(14) fall before price trades above it (low: mirror); window-independent. v1 (2.16.0) followed legs from the first loaded bar and is retired; its journal rows stay under `zigzag-v1`.

`adapter/signalmesh_terminal/zigzag.py`, under the key `zigzag` of `/studies`. The route writes nothing.

| Field | Content |
|---|---|
| `pivots[]` | newest 80: `kind` H / L, `label` HH / LH / HL / LL (first of a kind: H / L), `price`, `time` (pivot bar), `confirmed_bar`, `confirmed_at`, `lag_bars` |
| `live_leg` | `from_time`, `from_price`, `to_time`, `to_price`, `direction`, `status` "UNCONFIRMED — can move" |
| `plans[]` | newest 20: `side`, `word` BUY LIMIT / SELL LIMIT, `after` HH / LL, `leg_from`, `leg_to`, `made_bar`, `zone_low`, `zone_high`, `sl`, `tp1`, `tp2`, `rr1_mid`, `rr2_mid`, `status` (score-v1 on the loaded bars), `done`, `expires_time` |
| `structure` | UP (HH + HL) / DOWN (LH + LL) / MIXED / null; `params` {reversal_atr 2, depth 5, zone [0.5, 0.618]} |

**Journalled** as module `zigzag-pullback`, method `zigzag-v2`, on 15m / 1h / 4h: entry_mode `zone` (entry_low / entry_high = the zone), `invalidation` = `sl`,
`horizon_bars` 60. Not recorded: plans in the first 150 loaded bars or before 4 pivots, and plans whose confirming bar closed beyond the zone.

## fib-plan-v1 — the Fibonacci extension study's entry / SL / TP plan (display + journal)

`fibplan.py`. APPENDED to the `fib` block of `GET /studies`; every `pattern-studies-v1` key of that block is unchanged
(`state`, `direction`, `a`, `b`, `c`, `levels[]`, `status`, `invalidation`, `next_level`, `log[]`, `rule`, …).
Terminal's own rule, **unproven — judged only on its own recorded live rows; under 20 is luck, about 100 to judge**.

| Key added to `fib` | Meaning |
|---|---|
| `method_version` | `fib-plan-v1` (the block's levels stay `pattern-studies-v1`, named at the top of the payload) |
| `plans[]` | EVERY plan in the loaded bars, oldest first — also when `fib.state` is `NONE` |
| `plan_module`, `plan_recorded_on`, `plan_recorded_here` | `fib-plan`; `["15m","1h","4h"]`; whether this timeframe is one of them |
| `plan_horizon_bars`, `plan_note` | 60 (zigzag-v2's `HORIZON`, imported, not a new number); the "unproven" sentence above |

One plan: `side` LONG / SHORT, `word` BUY STOP / SELL STOP, `name`, `entry` (= B), `sl` (= C), `tp1` (= C + 1.0 × leg), `tp2`
(= C + 1.618 × leg), `rr1`, `rr2` (from entry B and stop C), `a` / `b` / `c` (`price`, `time`), `leg`, `retrace_pct`, `made_bar`
(the bar that CONFIRMS C, 5 bars after it), `confirmed_at`, `lag_bars`, `close_at_made`, `horizon_bars`, `expires_time`
(= `made_bar` + 60 bars), `passed`, `settled`, `recordable`, `status`, `done`, `events[]` (`event`, `bar`, `price` — score-v1's own
ENTRY / TP1 / TP2 / SL / INVALIDATED / EXPIRED on the loaded bars), `level_label`.

Rule: made at the close of the bar that confirms pivot C when the three newest alternating pivots (strength 5) are an A-B-C with
C strictly between A and B; direction = the A→B leg; one plan per A-B-C. Entry = a STOP order at B, filled by the first later
closed bar whose range holds B. Before the fill a CLOSE beyond C = `INVALIDATED before entry`; after it a touch of C is the stop
(the stop wins a bar that touches both; TP2 implies TP1). Not reached within 60 bars = `EXPIRED — entry never reached`.
`passed` = a bar from C to the confirming bar already traded at or through B: status `ENTRY ALREADY PASSED — not recorded`,
`done` true, never journalled. Other statuses: `WAITING FOR ENTRY`, `ENTERED · open`, `TP1 HIT · open for TP2`, `TP2 HIT`,
`SL HIT`, `TP1 HIT, THEN SL`, `EXPIRED after entry`, `TP1 HIT, THEN EXPIRED`.

Not a function of where the loaded window starts: `settled` is true when A, B and C are pivots the window appended to its
alternating list after the list's first entry (that first entry can differ between windows; everything after it cannot).
`recordable` = `settled` and not `passed`. `studies.fib_extension` itself (the levels on screen) keeps its old behaviour, where
the first set of a window can read an A another window would not; and it may fall back to "the three pivots before" — the plan
never does. Limits: a bar that opens beyond B without trading at it does not fill (score-v1 fills only when a bar's range
holds the entry); a set the study accepts by distance but whose C is not between A and B gets no plan.

**Journalled** as module `fib-plan`, method `fib-plan-v1`, on 15m / 1h / 4h: `pattern` = `name` ("FIB EXT BUY STOP at B · targets
1 / 1.618"), entry_mode `zone` with `entry_low` = `entry_high` = B, `invalidation` = `sl` = C, `horizon_bars` 60, `made_price` =
the confirming bar's close, `detail` {a, b, c, retrace_pct, lag_bars, order, rule}. LIVE and BACKFILL apart, as everywhere.
Audit: `audit.fib_plan_audit` (prefixes and sliding 500-bar windows; `scripts/history_check.py` prints its line).

## desk-evidence-v1 — the platform's lane history, evidence verdicts, break word and verdict board (reshape only, PAPER)

`normalize.lane_cards` and `normalize.verdict_board`, from `GET /api/v1/market/desk` (platform 5.202 / 5.203; cell state since
5.206; `lane-history-v2` since 5.211). The rules are the platform's — its lane-history rule (the name is read from each payload:
`lane-history-v1`, or `lane-history-v2` in which a single stock's cell is never pooled), `evidence-verdict-v1`,
`evidence-verdict-v2`, `stale-context-v1`, `verdict-board-v1` — and so is every number and word. The terminal computes no
interval, verdict, expectancy, break word, cell state or cell age. A key the platform did not send is null / NOT AVAILABLE,
never a default and never a value taken from another key.

| Terminal field (`/decision`) | Platform source | Notes |
|---|---|---|
| `lanes[].own_history` | `desk.lanes[].own_history` | the lane's OWN engine's resolved paper fills; null when the lane holds no BUY / SELL |
| `lanes[].own_history.state`, `.cells_age_s` | the same keys of `desk.lanes[].own_history` (5.206) | FRESH / STALE / RECOMPUTING = loaded; COMPUTING / COLD / FAILED = NOT LOADED YET, shown with the platform's `level` sentence and never as n=0; absent on an older platform |
| `lanes[].own_history.rule`, `.level` | the same keys | the rule name is printed as sent; `level` is printed whenever the cell was backed off OR holds under 20 results |
| `lanes[].verdict_v1`, `verdict_v2`, `measured_detail`, `measured_population` | the `validity.checks[]` entry labelled "Measured history": `verdict`, `verdict_v2`, `detail`, `population` | v2 is null when the cell carries no spread |
| `lanes[].stale_context` | `desk.lanes[].c.stale_context` | a word BESIDE DATA_STALE; the lane's decision and freshness are unchanged |
| `lanes[].lab_history_applies` | `desk.lanes[].history.applies_to_lane` | the old `history` numbers themselves are NOT carried: they are the comparison lab's |
| `verdict_board.state` | key absent → `NOT_AVAILABLE`; `fault` present → `FAULT`; otherwise `OK` | an unreadable desk is also `NOT_AVAILABLE`, with its own note |
| `verdict_board.cells_ready`, `cells_note`; `rows[].cells_state`, `rows[].cells_age_s` | the same keys of `verdict_board` (5.206) | the note is printed word for word above the rows, in the warning colour when `cells_ready` is false; null / "" when the platform did not send them |
| `verdict_board.rows[]`, `summary`, `rules`, `is_not`, `authority`, `fault`, `rule` | `verdict_board.rows[]`, `summary`, `rules`, `not`, `authority`, `fault`, `rule` | `v1_class` / `v2_class` / `change_class` are the platform page's CSS names and are dropped |

`caller_scope` (top level, 5.202) is read and not shown. Unknown top-level keys never fail a check.

## limit-checklist-v1 — a seven-step checklist for a pending limit order (terminal study, display only, not recorded)

**The price the steps measure from (2.14.0):** the close of the newest closed 1m bar — the terminal's header price — when it is not older
than the last 4h close (`plan.price_is_1m` true, `plan.price_basis`, `plan.price_utc`); otherwise the last 4h close, labelled as that.
The structure (trend, swings, averages, pivots, ATR) is read on closed daily and 4h bars only; `plan.h4_close` keeps the 4h close.

`GET /limit-checklist?symbol` (`limitplan.py`), from closed 1d (up to 1000) and 4h (500) bars. `state` OK / NOT_AVAILABLE (under 200 daily or
60 4h bars) / SERIES_FAULT (two bars in one slot); `side` SELL / BUY / null; `verdict` NO TRADE / WAIT / CHECKLIST HOLDS / NOT AVAILABLE with
`verdict_why`; `steps[]` {n, name, status PASS / WAIT / FAIL / MIXED / BY HAND / NOT APPLICABLE / NOT AVAILABLE, text}; `plan` {price,
zone_low, zone_high, zone_levels[], entry, sl, risk_per_unit, entry_distance_r, tp1, tp2, rr1, rr2, tp1_level, tp2_level, atr_4h} — every price a
HYPOTHETICAL ANALYSIS LEVEL; `averages` {ema50, ema100, ema200, daily_close}; `methodology` (every constant and whose it is); `recorded` always
false; `freshness`, `market_status` (the platform's own). Pure: the same closed bars give the same answer. `limitplan.py` imports only
`chartread.ema`, `chartread.swing_labels` and `smc.atr_series`; only `routes.py` imports it — the journal, the recorder, the brokers and
the decision cannot read it (tested). No write route. Not a signal; not tested against outcomes.

## trade sender (2.12.1) — who sent a trade, in SignalMesh's words or not at all

`/trades` rows and `/account` positions, orders and closed rows gain `sender`: `{sensor_system, route, engine, rule}` copied from the
`sender` object of the platform's trade row (offered by the platform on 2026-11-21 from its ticket join, `v7-ticket-join-v1`; not
on `GET /api/v1/trades` when this was written). Absent, `null` or not an object = `null` = "not stated" on screen. The terminal
never names a sender from `comment`, `signal_id`, the account or the symbol. A signal's own sender is unchanged: `origin` on
`/signals/{id}` reads `system`, else `raw_payload.sensor_system` / `engine`, each with the field it came from.

## signal-sender-v1 — whose plan it is (2.14.0)

A signal's sender is its own `system` field as SignalMesh stores it, matched exactly, and nothing else: `v18` → "Pine v18 · council"
(an id beginning `SC-` → "session caller · v18"), `NQ-EA` → "NRTR EA", `mt5` → "MT5 EA sensor", any other word printed as sent, empty →
"sender not stated". Every signal row carries `sender {system, name, brain, note}`; `brain` is true only for `v18`. The plan card
(`brain_plan`) is the newest pending / approved / executed signal of ANY sender — unchanged — and carries `sender` and `brain`; the
word "brain" is printed only when `brain` is true. A row that is not the brain's gets no council word: its council stage reads NOT
RECORDED. `rr_tp1` is the reward ÷ risk to the first target from the row's own `entry`, `sl` and `tp1`, `null` when one is missing or
on the wrong side. The id never names a sender (a `PB-` id under system `mt5` is the EA sensor's).

## sender-cards-v1 — the Performance tab's win rates are SignalMesh's cards (2.14.0)

`/performance` carries `senders`: `GET /api/v1/sources/senders` (SignalMesh's rule `signal-senders-v1`, platform 5.233) handed over as it
is, under a `state`: `OK` · `NOT_BUILT` (404: an older platform) · `NOT_LOADED` (`loaded` is not true: still being counted) · `FAULT`
(SignalMesh's own `fault`) · `NOT_READ` (the terminal's read failed). No state means "no sender has posted". The terminal computes no
rate, total or rank, colours nothing good or bad, and never adds two lines. `planned_be` is printed with the word "planned"; `null` is
UNKNOWN. The pooled `win_rate` of `/api/v1/stats` is no longer printed.

## market-status-v1 — SignalMesh's own market clock (platform 5.214): never LIVE on a closed market

Every `GET /api/v1/market/*` answer carries `market_status` `{open, kind, why, next_open_utc, reopens_in_min, reopens_in}`. The terminal
copies it (`market_status` on a market-watch row and on a candle series) and applies ONE rule, in `normalize._fresh`: the engine's
freshness word `LIVE` on an answer whose `market_status.open` is `false` is shown as `CLOSED`, with the platform's `why` in `detail`.
It only downgrades: an open market makes nothing live, and STALE / UNKNOWN stay the engine's own words. Tested for `false` exactly —
a missing clock, `null` or any other value closes nothing. Where it reaches: `/market-watch` (`freshness.state`, `feed_state`
`MARKET CLOSED` with the platform's reason), `/candles`, `/decision` (`freshness.candles` only — a fresh news calendar on a weekend is
still fresh), `/coverage`, `/sources`, `/studies`, `/chart-read`, `/instruments`, and `/live` (`state` `MARKET_CLOSED`, no forming bar).
READY needs a LIVE bar, so a closed market is never READY. The field that painted LIVE on Saturday 2026-11-21 was `freshness.state` of
`GET /api/v1/market/candles` (and `snapshot.freshness.candles.state`), which the terminal copied verbatim.

**RETIRED (2.14.0):** when a market answer carries `retired {since, reason}` (platform 5.232), the row reads `feed_state` `RETIRED` with
SignalMesh's date and reason as sent — checked before every other state. `null` or an absent key retires nothing; the terminal infers none.

**NO NEW BARS (2.13.3, the terminal's own rule, `routes.NO_NEW_BARS_AFTER_DAYS` = 7):** a market-watch row that is not LIVE and whose newest closed
1m bar is more than 7 days old reads `feed_state` `NO NEW BARS` — checked BEFORE the market clock and before MARKET QUIET, so a series that has
stopped arriving is never called quiet and never promised a reopening. It is a statement about the READ SERIES only: SignalMesh's read API
sends no retirement word, so the terminal does not say RETIRED. The engine's freshness word beside it is unchanged.

**desk_read (2.13.3):** `/decision` carries `desk_read` `{state: OK | NOT_READ, provider_state, error, timeout_s, note}`. NOT_READ means
`GET /api/v1/market/desk` did not answer (timeout, refusal, error): `lane.stage` is then `NOT AVAILABLE`, `lanes` is empty, `price.drift` is empty and
the verdict board is `NOT_AVAILABLE` — never "NO SETUP" and never "the desk returned no lanes". A failed read is not cached; the next refresh asks again.

**Lane history by plans (platform 5.214, appended to desk-evidence-v1):** `lanes[].own_history_plans`, `own_history_plans_line`,
`verdict_plans`, `plans_line`; `verdict_board.plans`; `verdict_board.rows[].plans`, `plans_line` — the platform's `lane-history-v3` on
`lane-cells-v2`, values untouched (`verdict` is an object; `verdict.held_by == "days floor"` means enough plans on too few days).
Shown first; `own_history`, v1 and v2 are unchanged and labelled "by bars (an upper bound)".

## outlook-views-v1 — Market Outlook, the system's own calls, the Turning Point record (reshape only; not a forecast, not a signal)

`outlook.py`, from three platform routes opened in 5.210: `GET /api/v1/market/outlook?symbol=` (`market-scenarios-v1`),
`GET /api/v1/ledger/system` (`system-daily-call-v1`, scored by `analyst-ledger-v1`) and `GET /api/v1/turning-points`
(`turning-point-record-v1`, `rows=0`). Every word, level, state, count, rate and verdict is the platform's. The terminal
calculates no level, state, hit rate, verdict or distance. The only value it adds is `decimals` (how a price is printed, from
`normalize.decimals_for`, the mirror of the platform's precision table). `outlook.py` imports nothing, and only `routes.py`
imports it: the decision panel, the order ticket and the forecast journal cannot read these views (tested).

| Terminal field | Platform source | Notes |
|---|---|---|
| `state` on all three | — | `OK`, or `NOT_BUILT` when the platform answers 404 for the route (with `note` and `route`); any other failure is HTTP 502 / 503, never `NOT_BUILT` |
| `/outlook` `rule`, `plain`, `authority`, `as_of`, `symbol` | the same top-level keys | `plain` is printed first, word for word |
| `/outlook` `read` | `read` | `state` (UP / DOWN / NO CLEAR TREND / UNKNOWN), `structure`, `structure_rule`, `bars`, `bar_ts`, `bar_day`, `bar_age_days`, `close`, `atr`, `heading {word, why}`, `interesting[] {kind, text, level, then}`, `wrong {side, value, text, dist_pct, dist_atr}` or null, `above[]`, `below[]`, `swing_highs`, `swing_lows`, `reason`, `series_fault` — values untouched |
| `/outlook` `overview[]` | `overview[]` | one row per core asset, plus `decimals` |
| `/outlook` `track` | `track` | the system's scoreboard for all assets (`board`), for this one (`here`), the open call (`open`), `atr_mult`, `days`, or `fault` |
| `/call-ledger` `rule`, `scoring_rule`, `analyst`, `as_of`, `definition`, `board`, `authority`, `plain` | the same keys | — |
| `/call-ledger` `rows[]` | `rows[]`, in the platform's order | `id`, `symbol`, `direction`, `ref_price`, `target`, `invalidation`, `recorded_at`, `expires_at`, `daily_bar_close`, `why`, `outcome`, `outcome_at`, `r`, `stored`, plus `decimals`; `p_no_skill` and `late` are not carried |
| `/turning-points` `rule`, `as_of`, `authority`, `plain`, `question`, `config_hash`, row counts, `overall`, `gate`, `words` | the same keys | — |
| `/turning-points` `cells[]` | `cells[]` | `symbol`, `tf`, `model_repo`, `model_revision`, `config_hash`, `readable`, `rows` (a count), `word`, `candidate_words`, `held_words`, `holdout_word`, `holdout_state`, `computed_from`, `computed_to`, `search`, `holdout`, plus `decimals`; each segment: `points`, `independent`, `base`, `words`, the four Brier values, `first_as_of`, `last_as_of`, `example`, `rows_hidden` — the stored rows are never asked for |

Display laws (`web/src/components/OutlookTabs.tsx`, tested in `outlookViews.test.tsx` and `e2e/workspace.mjs`): question one says
what price HAS done — no arrow, no likelihood figure, no certainty word; UNKNOWN, NO CLEAR TREND and SERIES FAULT are neutral and
carry the platform's reason; counts and the share that continued are never green or red; no button, input or link exists in the
three views. Cache: `outlook:{symbol}` and `call-ledger` 60 s, `turning-points` 300 s — keys of their own.

## chart-read-v1 — a read of closed bars: table, labels, condition count (display only, not recorded)

`GET /chart-read?symbol&tf` (`chartread.py`). `rows[]`: `key`, `label`, `value`, `tone`, `source`, `note` — the source is one of
smc-v1, daily-forecast-v1, "SignalMesh engine (verbatim)", "the signal SignalMesh received (verbatim)", chart-read-v1, or
TradingView (always NOT AVAILABLE). `labels[]`: `kind` swing / pattern, `label` (H, L, HH, LH, HL, LL, BEAR / BULL REJECTION,
BEAR / BULL ENGULF), `side`, `price` (the bar's own high or low), `time`, `confirmed_at`, `reason`. `conditions.SELL / .BUY`:
six `conditions[]` (`name`, `weight`, `status` CONFIRMED / WAITING / FAILED / NOT APPLICABLE, `reason`, `bar`), `confirmed`,
`of`, `weight`, `weight_of`, `structural`. `recorded` is always false. A label, once reported, is reported identically by
every later analysis (`tests/test_chartread.py`, `audit.chart_read_audit`). Not a signal; no write route.


## terminal-calendar-v1 — economic events on the chart's time axis and in News & Events (reshape only, display only)

`GET /api/terminal/calendar?symbol=&hours_back=&hours_ahead=` — one read of SignalMesh's `GET /api/v1/news/calendar`
(its rule `news-calendar-v1`, platform 5.236), handed over row for row. Defaults 168 h back and 168 h ahead; both are
clamped to the platform's own cap (336 h). No impact filter is sent upstream: the screen filters.

| Field | Meaning |
|---|---|
| `state` | `OK` · `NOT_BUILT` (the platform answered 404: "this SignalMesh build has no calendar route") · `NOT_READ` (the terminal's read failed, or the answer was not in the news-calendar-v1 shape). Never a 5xx: the chart and the tab print the state word |
| `events[]` | every platform row with every field as sent — `id, title, currency, impact, event_time, epoch, minutes_to, forecast, previous, actual, released, affected_symbols` (unknown keys pass through) — plus **`for_symbol`**: `true` / `false` = the row's `affected_symbols` contains the chart's symbol; `null` when no symbol was asked for. That is the only field the terminal adds |
| `forecast`, `previous`, `actual` | the feed's own strings, verbatim. Never parsed, never converted. `null` is UNKNOWN — not zero; for `actual` before the event's time it means not yet released |
| `calendar` | the platform's fetch clock: `state` (`FRESH` · `STALE` · `EMPTY` · `UNKNOWN`), `age_min`, `max_age_min`, `last_post_at`, `source`. A missing block is `UNKNOWN`, never assumed fresh |
| `calendar_fresh`, `empty_means` | `empty_means` is `NO_EVENTS_IN_WINDOW` only when the calendar is FRESH; otherwise `UNKNOWN`. A screen may say "no events" only for the first |
| `note` | `calendar STALE — list may be incomplete` (with the state word) when not FRESH; empty when FRESH |
| `released_count`, `actuals_seen`, `actual_coverage`, `actual_coverage_rule` | COUNTED from this answer, never assumed: how many events are released (their `epoch` is not after the read; a row with no usable epoch counts only when the platform's own `released` is true), and how many of those carry a non-empty `actual`. `actual_coverage` = `SOME` (`actuals_seen` > 0) · `NONE` (`released_count` ≥ 5 and `actuals_seen` = 0: this feed sent no actual for any released event in the window) · `UNKNOWN` (fewer than 5 released events — too few to say; also every `NOT_BUILT` / `NOT_READ` answer). On `NONE` the card's released Actual reads `— (not sent by this calendar feed)` and the table says it once above the rows; on `SOME` / `UNKNOWN` the wording is unchanged. No value is filled in from elsewhere |
| `maybe_truncated` | the platform returns at most 500 rows, oldest first; `true` when exactly that many came back, so later rows may be missing |
| `minutes_to`, `released` | as of the platform's `as_of`, and the answer is cached — the screen computes "in N h" / "released N h ago" from `epoch` against its own clock |

**Cache.** 180 s for an answer, 60 s for `NOT_BUILT`; a failed read is not kept. The cache key has no symbol —
`for_symbol` is worked out after the cache, so every chart and the News tab share one upstream read.

**What the screen does with it** (`web/src/events.ts`, `components/EventMarks.tsx`, `components/EventsTable.tsx`):

* a round mark just above the chart's time axis on the bar that contains the event's time; an event in a market gap
  sits on the NEXT bar and its card prints the real time; several events on one bar (or closer than a mark's width on
  screen) are one mark with the count;
* a FUTURE event is placed by counting whole bars forward from the last drawn bar (`logicalToCoordinate`, the same
  candle-index rule the pattern studies use). Nothing is added to the chart's series or time scale. **Limit:** the count
  assumes bars continue without a break, so a mark beyond a weekend or a session break sits further right than where
  its bar will finally be drawn; it moves onto its bar as the bars arrive. The card says so;
* the flag is a mapping from the CURRENCY the platform sends (USD EUR GBP JPY CHF CAD AUD NZD CNY); any other currency
  is printed as its code. The platform sends no country;
* impact is the platform's own word (`low` / `medium` / `high`) drawn as 1 / 2 / 3 filled bars; any other word is
  printed as sent with no bar filled;
* it says nothing about market direction and gates nothing.
