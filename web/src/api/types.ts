// Mirrors adapter/signalmesh_terminal/contract.py. Keep in sync by hand; the
// parity script (scripts/verify_parity.py) checks the adapter against the engine.
// CLOSED = the engine said LIVE and SignalMesh's own market clock says the market is closed (platform 5.214): never printed as live
export type FreshState = 'LIVE' | 'STALE' | 'UNKNOWN' | 'INVALID' | 'CLOSED';
export interface MarketStatus { open?: boolean; kind?: string; why?: string; next_open_utc?: string; reopens_in_min?: number; reopens_in?: string }

export interface Freshness { state: FreshState; age_min: number | null; limit_min: number | null; detail: string }
export interface Provenance { provider: string; source: string; engine_as_of: string | null; adapter_as_of: string; read_only: boolean }

export interface BarRef {
  price: number | null; tf: string; bar_open_ts: string | null; bar_close_ts: string | null;
  since_open_min: number | null; since_close_min: number | null; freshness: Freshness;
  source: string; source_kind: 'mt5_reporter' | 'bridge' | 'fixture' | 'unstated' | 'other'; source_warning: string;
}
export interface PriceContract {
  rule: string; tick: { state: string; price: number | null; note: string };
  last_closed_1m: BarRef | null; engine_reference: BarRef | null;
  drift: { state?: string; snapshot_price?: number; current_price?: number; drift_atr?: number; delta?: number; latest_bar_ts?: string; latest_bar_tf?: string; reason?: string; rule?: string };
}
export interface SideState { side: 'BUY' | 'SELL'; state: 'READY' | 'WAIT' | 'INVALID'; reason: string; lane: string }
export interface ExpiredPlan { signal: SignalRef; levels: Level[]; note: string }

export interface Candle { time: number; open: number; high: number; low: number; close: number; volume: number | null; spread: number | null; source: string }
export interface CandleSeries {
  symbol: string; tf: string; count: number; closed_only: boolean; candles: Candle[]; freshness: Freshness; freshness_basis: string; newest_bar: string;
  last_bar: BarRef | null; provenance: Provenance; platform_label: string; source_kind: string; source_warning: string; decimals: number;
  usual_break?: UsualBreak | null;
}
/** usual-break-v1 (adapter breaks.py): does this instrument usually have no bar in this quarter-hour? UNKNOWN silences nothing. */
export interface UsualBreak { rule: string; state: 'USUAL_BREAK' | 'NOT_A_BREAK' | 'UNKNOWN'; slot_utc: string | null; days_read: number; days_without_bar: number; days_needed: number; why: string }

export interface Level { key: string; label: string; kind: 'entry' | 'sl' | 'tp'; value: number; stale: boolean; origin: string; sender?: string }

// signal-sender-v1 — who sent a signal row, from its own `system` field and nothing else; `brain` is true only for system v18
export interface SignalSender { system: string; name: string; brain: boolean; note: string }
export interface SignalRef {
  sender?: SignalSender; rr_tp1?: number | null;
  signal_id: string; system: string; symbol: string; tf: string; direction: string;
  entry: number | null; sl: number | null; tp1: number | null; tp2: number | null; rr: number | null;
  grade: string; status: string; confidence: number | null; council_approve: number | null; council_total: number | null;
  created_at: string | null; age_h: number | null; stale: boolean; bucket: 'ACTIVE' | 'PENDING' | 'EXPIRED' | 'REJECTED' | 'OTHER'; reason: string;
  market_structure: string; pine: Record<string, string | number | boolean>;
}

// was GET /api/v1/market/desk read for this answer — NOT_READ (a timeout, a refusal, an error) is a fact about the read, never "no setup"
export interface DeskRead { state: 'OK' | 'NOT_READ' | string; provider_state: string; error: string; timeout_s: number | null; note: string }
export interface LaneState {
  engine: string; decision: string; reasons: string[]; structure: string | null; confirmation_text: string; confirmation_status: string;
  stage: string; entry: number | null; sl: number | null; tp1: number | null; tp2: number | null; rr1: number | null; validity: string;
}

export interface LiveBar { time: number; open: number; high: number; low: number; close: number; forming: boolean }
// forming-bar-v1 — display only; never part of CandleSeries.candles
export interface LiveBars { symbol: string; tf: string; state: string; source: 'bridge' | 'closed_1m' | 'none'; bars: LiveBar[]; bid: number | null; ask: number | null; spread: number | null; age_s: number | null; error: string; rule: string; as_of: string; decimals: number; bridge_state?: string }
// desk-evidence-v1 — the platform's own evidence on GET /api/v1/market/desk (5.202 / 5.203), reshaped only. PAPER.
export interface EvidenceVerdict { rule?: string; verdict?: string; icon?: string; tone?: string; why?: string; ok?: boolean | null; n?: number; floor?: number; expectancy_r?: number | null; sd_r?: number | null; lo_r?: number | null; hi_r?: number | null; level_pct?: number }
export interface LaneHistory { rule?: string; engine?: string; symbol?: string; key?: string; level?: string; backed_off?: boolean; symbol_n?: number; n?: number; expectancy?: number | null; expectancy_r?: number | null; sd?: number | null; wins?: number; losses?: number; verdict?: string; population?: string; authority?: string;
  state?: string; cells_age_s?: number | null }   // platform 5.206: FRESH | STALE | RECOMPUTING | COMPUTING | COLD | FAILED — absent on an older platform
export interface StaleContext { rule?: string; word?: string; note?: string; of?: string; tf?: string; limit_min?: number; open_age_min?: number; clock?: string; in_break_now?: boolean; gate?: string }
export interface VerdictBoardRow { engine: string; label: string; tf: string; key: string; structure: string; direction: string; current: boolean; n: number | null; symbol_n: number | null; backed_off: boolean | null; level: string;
  expectancy_r: number | null; sd: number | null; wins: number | null; losses: number | null; lo_r: number | null; hi_r: number | null; v1: EvidenceVerdict | null; v2: EvidenceVerdict | null; change: string; change_why: string; cells_state?: string | null; cells_age_s?: number | null; plans?: PlansCell | null; plans_line?: string }
export interface VerdictBoard { state: 'OK' | 'FAULT' | 'NOT_AVAILABLE'; note: string; rule: string; terminal_rule: string; symbol: string; rows: VerdictBoardRow[]; summary: Record<string, number> | null; rules: Record<string, string> | null; cells_ready?: boolean | null; cells_note?: string; plans?: { rule?: string; cells_rule?: string; days_floor?: number; positive?: number; negative?: number; cannot_separate?: number; unknown?: number; note?: string } | null; is_not: string; authority: string; fault: string; paper: boolean }
export interface PlansCell { rule?: string; cells_rule?: string; n?: number; bars_n?: number; days?: number; days_floor?: number; expectancy_r?: number | null; state?: string; level?: string; backed_off?: boolean;
  verdict?: EvidenceVerdict & { held_by?: string } }
export interface EntryState { state?: 'PAST' | 'AHEAD' | 'UNKNOWN' | 'NOT_APPLICABLE' | string; beyond_stop?: boolean | null; r_if_filled?: number | null; note?: string; price?: number | null; entry?: number | null; rule?: string }
export interface LaneCard { entry_state?: EntryState | null; own_history_plans?: PlansCell | null; own_history_plans_line?: string; verdict_plans?: (EvidenceVerdict & { held_by?: string }) | null; plans_line?: string; structure?: string | null; stale_context?: StaleContext | null; own_history?: LaneHistory | null; lab_history_applies?: boolean | null; verdict_v1?: EvidenceVerdict | null; verdict_v2?: EvidenceVerdict | null; measured_detail?: string; measured_population?: string; label: string; engine: string; tf: string; decision: string; order_type: string | null; entry: number | null; sl: number | null; tp1: number | null; tp2: number | null; rr1: number | null; reasons: string[]; verdict: string; paper: boolean }
export interface BrainPlan { state: 'LIVE' | 'STALE' | 'NEVER_POSTED'; signal: SignalRef | null; note: string; rule: string; sender?: SignalSender; brain?: boolean }

export interface DecisionView {
  symbol: string; decimals: number; provenance: Provenance; session: string; exchanges: { name: string; state: string; holiday_note?: string }[];
  engine_status: string; summary: 'READY' | 'WAIT' | 'INVALIDATED' | 'UNKNOWN'; summary_label?: string; plan_code?: string | null; plan_reason?: string; plan_since?: string | null; plan_since_basis?: string | null; next_plan_at?: string | null; next_plan_note?: string; color: string; order_type: string | null;
  entry: number | null; sl: number | null; tp1: number | null; tp2: number | null; rr1: number | null; rr2: number | null;
  grade: string | null; score: number | null; reason: string; why: string[]; conflicts: string[]; lifecycle: string | null; distance_atr: number | null;
  gates: { gate: string; ok: boolean; detail: string; first_block?: boolean }[];
  bias: string | null; structure: string | null; regime: string | null; atr: number | null; last_close: number | null; last_bar_ts: string | null;
  tradeability: number | null; session_change_pct: number | null; levels_ladder: { name?: string; value?: number; tf?: string; lookback?: number; source?: string }[];
  recent_high: number | null; recent_low: number | null; session_high: number | null; session_low: number | null;
  news_risk: string; news_events: { title: string; impact: string; in_min: number }[]; news_state: Record<string, unknown>;
  macro: Record<string, { trend: string | null; state: string }>; freshness: Record<string, Freshness>; exposure: Record<string, unknown>;
  drift: Record<string, unknown>; signal: SignalRef | null; levels: Level[]; levels_rule: string; expired_plan: ExpiredPlan | null;
  lane: LaneState; desk_read?: DeskRead; lanes: LaneCard[]; verdict_board?: VerdictBoard; brain_plan: BrainPlan; invalidation: string[]; price: PriceContract; sides: Record<'BUY' | 'SELL', SideState>; side_rule: string;
}

export interface MarketWatchRow {
  feed_state?: string; feed_note?: string; market_status?: MarketStatus | null; retired?: { since: string; reason: string } | null;
  symbol: string; decimals: number; price: number | null; price_kind: string; price_ts: string | null; bar_close_ts: string | null; price_tf: string;
  age_min: number | null; since_close_min: number | null; freshness: Freshness; source: string; source_kind: string; source_warning: string;
  change_pct: number | null; change_basis: string; bias: string | null;
  engine_status: string; summary: string; summary_label?: string; plan_code?: string | null; plan_reason?: string; plan_since?: string | null; direction: string | null; lane_decision: string; error: string; category?: string;
}

// gap-v2 — the open after a BREAK in trading against the close before it, from closed 15m bars (display only; not a signal).
// word: GAP UP | GAP DOWN | FLAT | NO BREAK (a market that trades without a break has no open to gap at) | NOT AVAILABLE.
// confirmed: false in the first hour after the open, and for a gap filled inside it — bid bars: a wide opening spread alone looks like a gap.
export interface GapRow {
  symbol: string; state: 'OK' | 'NOT_AVAILABLE'; word: string; note: string; current: boolean; rule: string;
  gap?: number; gap_pct?: number; gap_atr?: number; open?: number; open_bar_utc?: string; prior_close?: number; prior_close_at_utc?: string;
  break_min?: number; bars_since_open?: number; confirm_bars?: number; confirmed?: boolean | null; filled?: boolean | null; filled_at_utc?: string | null; filled_early?: boolean | null; to_fill?: number | null;
  open_t?: number; prior_close_t?: number; filled_t?: number | null;      // epoch seconds of the bars — what the chart indicator draws from
}

export interface TradeRow {
  id: number; symbol: string; direction: string; lots: number; entry: number | null; exit: number | null; sl: number | null; tp: number | null;
  status: string; profit: number | null; session: string; open_time: string | null; close_time: string | null;
  signal_id?: string | null; account_masked?: string | null; ticket?: string | null; sender?: TradeSender | null;
}

// account-contract-v1 — broker-reported values; null = the reporter did not send it (NOT AVAILABLE)
export interface AccountView {
  id: string; platform: 'MT5' | 'CTRADER'; environment: 'DEMO' | 'LIVE' | 'UNKNOWN'; broker: string | null; server: string | null;
  login_masked: string | null; currency: string | null; leverage: number | null; connection: 'ONLINE' | 'OFFLINE' | 'UNKNOWN' | 'INACTIVE';   // INACTIVE = SignalMesh's status: taken out of use by its owner — not a heartbeat word
  last_heartbeat: string | null; last_update: string | null; balance: number | null; equity: number | null; floating_pnl: number | null;
  used_margin: number | null; free_margin: number | null; margin_level: number | null; combined: boolean; accounts_in_total: number;
  online_in_total: number | null; source: string; field_sources: Record<string, string>; notes: string[];
  // account-snapshot-v1: the reporter's heartbeat and the balance / equity snapshot are two times with two labels
  connection_basis?: string; snapshot_at?: string | null; snapshot_basis?: 'FIELD' | 'SAME_HEARTBEAT' | 'NOT_SENT'; snapshot_note?: string;
}
export interface Accounts { as_of: string; read_at?: string; mode: 'PER_ACCOUNT' | 'PORTFOLIO_TOTAL'; note: string; rule: string; snapshot_rule?: string; accounts: AccountView[]; disconnected: AccountView[]; supported_types: string[]; default: string | null }
// who sent a trade, in SignalMesh's own words (its ticket join); null = the trade row names no sender
export interface TradeSender { sensor_system?: string; route?: string; engine?: string; rule?: string }
export interface BrokerRow { sender?: TradeSender | null; ticket: string | number | null; symbol: string | null; direction: string | null; order_type: string | null; lots: number | null; entry: number | null; sl: number | null; tp: number | null; profit: number | null; time: string | null; signal_id: string | null }
// position-source-v1 — one of the FOUR kinds (broker-confirmed positions / orders, SignalMesh journal positions / orders).
// `count` is null whenever the kind is not known: a missing broker figure is NOT AVAILABLE, never 0.
export interface PositionSet { state: 'REPORTED' | 'NOT_AVAILABLE' | 'OK' | 'NOT_ATTRIBUTABLE' | 'ERROR'; count: number | null; rows: BrokerRow[]; source: string; note: string; as_of?: string | null; proof?: string }
export interface AccountDetail {
  as_of: string; read_at?: string; mode: string; note: string; rule: string; account: AccountView | null;
  position_rule?: string; broker_positions?: PositionSet; broker_orders?: PositionSet; journal_positions?: PositionSet; journal_orders?: PositionSet;
  positions_kind?: 'BROKER_REPORTED' | 'SIGNALMESH_JOURNAL'; orders_kind?: 'BROKER_REPORTED' | 'SIGNALMESH_JOURNAL';
  positions: BrokerRow[]; positions_source?: string; orders: BrokerRow[]; orders_source?: string; closed: TradeRow[]; closed_source?: string;
  counts?: { positions: number; orders: number; closed: number }; journal_error?: string; kind?: string; disconnected?: AccountView[];
}

export interface Sourced { value: string | number | boolean; source: string }
export interface LifecycleStage { key: string; label: string; state: 'DONE' | 'NOT_DONE' | 'NOT_RECORDED' | 'REPORTED' | 'REJECTED' | 'UNKNOWN'; detail: string; source: string; at: string | null }
export interface SignalDetail {
  as_of: string; signal: SignalRef; headline: string; is_broker_execution: boolean; origin: Record<string, Sourced>;
  validation: { structure: Sourced & { sensor_words: Record<string, string | number | boolean>; sensor_source: string }; news: Sourced; council: Sourced; brain_reason: Sourced };
  invalidation: string[]; lifecycle: LifecycleStage[];
  execution: { status: string; is_broker_execution: boolean; broker_source: Sourced; account: Sourced; execution_price: Sourced; exit_price: Sourced; lots: Sourced; profit: Sourced;
    journal_row: number | null; link_rule: string; link_note: string; adapters: ExecutionMode[] };
  sensor_payload: Record<string, string | number | boolean>; fields_seen: { signal: string[]; raw_payload: string[] }; rule: string;
}

export interface ExecutionMode { mode: 'MANUAL' | 'MT5' | 'CTRADER'; label: string; state: 'AVAILABLE' | 'DISABLED' | 'NOT_CONFIGURED'; note: string; platform?: string; account_types?: string[]; can_place?: boolean }

export interface BuildIdentity {
  name: string; version: string; label: string; commit: string; build: number | null; shallow: boolean; dirty: boolean; commit_time: string | null;
  built_at: string | null; started_at: string; environment: 'PRODUCTION' | 'STAGING' | 'LOCAL'; data: string; source: string;
}
export interface Release { version: string; date: string; changes: string[]; fixed: string[]; outstanding: string[] }

export interface Health {
  build?: BuildIdentity;
  adapter: { version: string; as_of: string; env: string; poll_s: number; cache: Record<string, number>; auth: string; login_url?: string };
  provider: { name: string; is_fixture: boolean; configured: boolean; url: string | null };
  upstream: { reachable: boolean; ok?: boolean; http?: number; schema?: string; error?: string; state?: string };
  execution: { enabled: boolean; phase: string; can_place: boolean; modes: ExecutionMode[]; gates?: import('../components/Readiness').Gate[]; readiness?: import('../components/Readiness').ExecReadiness };
  symbols: string[]; default_symbol: string; timeframes: string[];
}

export interface Ticket {
  mode: string; available: boolean; sent_to_broker: boolean; note: string; text?: string; symbol?: string; order_type?: string;
  entry?: number; sl?: number; tp1?: number | null; tp2?: number | null; rr1?: number | null; signal_id?: string;
}

export interface Coverage { as_of: string; symbol: string; timeframes: { tf: string; stored: boolean; last_ts: string | null; state: string; error?: string }[]; note: string }

export interface Instrument { symbol: string; category: string; decimals: number; available: boolean; timeframes: string[]; coverage: Coverage['timeframes']; origins: string[]; pinned: boolean }
export interface Instruments { as_of: string; watch: string[]; pinned: string[]; source: string; instruments: Instrument[] }

/** stress-box-v1 (adapter stress.py): SignalMesh's Stress Monitor word per instrument (platform 5.268). Every value is the platform's. */
export interface StressIndicator { key: string; name: string | null; state: string; word: string | null; value: number | null; unit: string | null; as_of: string | null; age_days: number | null; pct: number | null; n: number | null; history_from: string | null; source: string | null; added: boolean | null; why: string | null; freshness?: string | null; descriptive?: boolean | null }
export interface StressRow {
  symbol: string; state: 'ANSWERED' | 'NO_ANSWER'; word: 'NORMAL' | 'ELEVATED' | 'CRITICAL' | 'UNKNOWN' | null; display: string; text: string; coverage: string | null; driver: string | null;
  as_of: string | null; module: string | null; module_label: string | null; stored_as: string | null; why: string; basis?: string | null; measured?: number | null; of?: number | null; indicators: StressIndicator[]; descriptive?: StressIndicator[]; blind: { key: string; state: string; why: string }[];
}
export interface StressData { rule: string; state: 'ANSWERED' | 'NO_ANSWER' | 'OFF'; why: string; asked_at: string | null; ask_every_s: number; authority: string; platform_rule: string | null; platform_computed_at: string | null; platform_coverage: string | null; assets: StressRow[] }

/** radar-strip-v1 (adapter radar.py): SignalMesh's Asset Radar (early-move-v1, platform 5.289). Every value is the platform's. */
export type RadarState = 'EARLY WATCH' | 'PREPARING' | 'BREAKOUT WATCH' | 'MOVING';
export interface RadarEvidence { key: string; label: string; on: boolean | null; text: string }
export interface RadarRow { symbol: string; state: RadarState; direction: 'UP' | 'DOWN' | null; direction_note: string; n_on: number | null; summary: string; change_pct: number | null; price: number | null; group: string | null; bar_ts: string | null; since: string | null; evidence: RadarEvidence[] }
export interface RadarFeedRow { ts: string | null; symbol: string; from: string | null; to: string | null; price: number | null; n_on: number | null; direction: string | null; summary: string | null; telegram: boolean | null; capped: boolean | null }
export interface RadarData { rule: string; state: 'ANSWERED' | 'NO_ANSWER' | 'OFF'; why: string; asked_at: string | null; ask_every_s: number; authority: string; platform_rule: string | null; radar_state: string | null; platform_as_of: string | null; platform_age_s: number | null; rows: RadarRow[]; feed: RadarFeedRow[]; measured: number | null; not_measured: number | null; closed?: number | null; left_out: number }

/** macro-box-v1 (adapter macro_readings.py): SignalMesh's macro readings (macro-readings-v1, platform 5.271), untouched. */
export interface MacroBias { state: 'LIVE' | 'STALE' | 'NEVER_POSTED' | 'NO_ROW' | string; trend: string | null; stamp: string | null; age_h: number | null; limit_h: number | null; why: string; clock?: string }
export interface MacroOfficial { series: string; name: string; unit: string; source: string; state: 'MEASURED' | 'STALE' | 'NO_DATA' | string; value: number | null; as_of: string | null; previous: number | null; previous_as_of: string | null; change: number | null; age_days: number | null; limit_days: number | null; freshness: string | null; meaning: string; why: string }
export interface MacroOwnBars { tf: string; state: 'LIVE' | 'STALE' | 'NONE' | string; newest_bar: string | null; age_min: number | null; limit_min: number | null; source: string | null; why: string }
/** platform 5.281, the US10Y row only: the 10-year NOTE's PRICE (symbol UST10Y). It moves OPPOSITE to the yield and is never the yield. */
export interface MacroNotePrice { symbol: string; meaning: string; bars: MacroOwnBars }
export interface MacroRow { symbol: string; bias: MacroBias; official: MacroOfficial | null; own_bars: MacroOwnBars; witness: { word: 'AGREE' | 'DISAGREE' | 'NOT_COMPARED' | string; why: string }; note_price?: MacroNotePrice | null }
export interface MacroReadingsData { rule: string; state: 'ANSWERED' | 'NO_ANSWER'; why: string; asked_at: string | null; ask_every_s: number; platform_rule: string | null; platform_as_of: string | null; authority: string; bias_live: number | null; bias_of: number | null; rows: MacroRow[] }
