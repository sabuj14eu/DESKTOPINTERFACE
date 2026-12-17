import type { BarRef, EntryState } from '../api/types';

// THE SIMPLE TRADE CARD (Shyam, 2 Dec: "show ENTRY, STOP LOSS and TAKE PROFIT so simply that a five-year-old understands").
// ONE card for every place a trade idea with levels is shown: every study, the v18 card, the Fibonacci plan, SignalMesh's
// plan, the desk lanes, the limit checklist, the AI plan. Three big rows — ENTRY (blue), STOP LOSS (red), TAKE PROFIT (green)
// — each with its price and how far it is from the price now; what is lost and what is won; one sentence saying what to do.
//
// DISPLAY ONLY. It reads the levels it is given and changes none of them. The only arithmetic is subtraction and division of
// the numbers already on the card (a distance, a percent, a ratio), each printed beside the prices it was made from.
//   - a level that was not sent reads "not given" — nothing is put in its place;
//   - a price now that is unknown or not LIVE reads "price now not known" — never a number;
//   - money is never shown: no idea in this terminal carries a lot size or an account value, and none is invented;
//   - an idea that is finished, cancelled or too old reads "Do nothing." instead of an instruction — and says so AT THE TOP:
//     the head reads "DO NOTHING" and the direction becomes a small "SELL idea" (Shyam, 17 Dec 2026: a big SELL above a
//     finished idea read like a signal). The head and the sentence come from the same one fact, so they cannot disagree;
//   - an idea that is not proven says so, in one plain sentence built from what the data itself carries.
export type TradeSide = 'BUY' | 'SELL';
/** The price now, and whether it may be used. `known` is false when no price was read OR when it is not LIVE. */
export interface PriceNow { price: number | null; known: boolean; basis: string }
/** wait = the entry has not been reached · started = the record says it was entered · no = nothing to do (why says it) */
export interface TradeLife { stage: 'wait' | 'started' | 'no'; why?: string }
export interface SimpleTrade {
  side: TradeSide | null;
  /** one price, a zone [low, high] when the study gives a zone, or null when no entry was sent */
  entry: number | [number, number] | null;
  stop: number | null;
  /** one or two targets; a null is a target that was not sent */
  targets: (number | null)[];
  dec: number;
  now?: PriceNow | null;
  life?: TradeLife;
  /** the plain sentence saying the idea is not proven; null = the data says nothing about proof (see the release note) */
  unproven?: string | null;
  /** the order type the plan carries (e.g. "SELL LIMIT"), and the platform's own price-vs-entry word for it (desk.price_vs_entry).
   *  Both optional: without them the card behaves exactly as before. */
  orderType?: string | null;
  entryState?: EntryState | null;
}

export const NOT_GIVEN = 'not given';
export const NOW_UNKNOWN = 'price now not known';
export const UNPROVEN = 'This plan is not proven yet.';
export const TOO_OLD = 'This idea is too old.';

/** 4120.5 → "4,120.50" — the level itself, only written with thousands commas */
export const plainPrice = (v: number, dec: number) => v.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
const pctOf = (part: number, whole: number) => (whole ? `${(Math.abs(part / whole) * 100).toFixed(2)}%` : '');
const times = (r: number) => r.toFixed(1);
export const sideOf = (word: string | null | undefined): TradeSide | null => {
  const u = (word || '').toUpperCase();
  return /BUY|LONG|BULL/.test(u) ? 'BUY' : /SELL|SHORT|BEAR/.test(u) ? 'SELL' : null;
};

/** The header's price (the last closed 1-minute bar of the instrument) — usable only while its own freshness word is LIVE. */
export function priceNowOf(bar: BarRef | null | undefined): PriceNow {
  if (!bar || bar.price == null) return { price: null, known: false, basis: 'no price was read' };
  const st = bar.freshness?.state;
  if (st !== 'LIVE') return { price: bar.price, known: false, basis: `the last price read is not live (${st ?? 'UNKNOWN'})` };
  const at = bar.bar_close_ts ? new Date(bar.bar_close_ts) : null;
  return { price: bar.price, known: true, basis: `last closed ${bar.tf === '1m' ? '1-minute' : bar.tf} bar${at && !Number.isNaN(at.getTime()) ? `, ${at.toISOString().slice(11, 16)} UTC` : ''}` };
}

/** A study's own status words without the short forms: "TP1 HIT, THEN SL" → "take profit 1 hit, then stop loss". */
export const plainStatus = (s: string) => s.replace(/\bTP ?1\b/g, 'take profit 1').replace(/\bTP ?2\b/g, 'take profit 2').replace(/\bTP\b/g, 'take profit').replace(/\bSL\b/g, 'stop loss').toLowerCase();

/** From a study's own status word and its `done` flag (the journal's scorer on the loaded bars). Nothing is judged here. */
export function lifeOfStatus(status: string | null | undefined, done: boolean): TradeLife {
  const s = status || ''; const said = s ? ` The record says: ${plainStatus(s)}.` : '';
  if (done) {
    if (/EXPIRED|NEVER ENTERED|ALREADY PASSED/i.test(s) && !/HIT/i.test(s)) return { stage: 'no', why: `${TOO_OLD}${said}` };
    if (/INVALIDATED|SUPERSEDED|NOT VALID|CANCEL/i.test(s)) return { stage: 'no', why: `This idea was cancelled.${said}` };
    return { stage: 'no', why: `This idea is finished.${said}` };
  }
  if (/NOT VALID/i.test(s)) return { stage: 'no', why: `This idea is not valid.${said}` };
  return /WAITING/i.test(s) ? { stage: 'wait' } : { stage: 'started' };
}
/** A study is made from the newest CLOSED bar; when the engine's own word for that bar is not LIVE the idea is old. */
export const staleLife = (state: string | null | undefined, life: TradeLife): TradeLife =>
  (state && state !== 'LIVE' ? { stage: 'no', why: `${TOO_OLD} The market data is not live (${state}).` } : life);

/** The "not proven" sentence of a journalled study, from its own Forecast Journal counts. LIVE rows only: a BACKFILL row
 *  was calculated afterwards. Under 20 is luck, about 100 to judge (the journal's own sample rule). Never says "proven". */
export function unprovenFromJournal(groups: { origin: string; finished: number }[] | null | undefined, recordedHere = true): string {
  if (!recordedHere) return `${UNPROVEN} It is not recorded on this timeframe, so it has not been tested on any real trade here.`;
  const n = (groups ?? []).filter((g) => g.origin === 'LIVE').reduce((a, g) => a + (g.finished || 0), 0);
  if (n < 20) return `${UNPROVEN} It has not been tested on enough real trades: ${n} finished so far. Under 20 is luck; about 100 are needed to judge.`;
  if (n < 100) return `${UNPROVEN} ${n} finished trades are recorded; about 100 are needed to judge.`;
  return `This plan is a study, not a proven rule. ${n} finished trades are recorded: read the record below before you trust it.`;
}

export interface TradeRow { key: 'entry' | 'stop' | 'target'; word: string; price: string; given: boolean; distance: string; where: 'above' | 'below' | 'at' | 'inside' | null }
export interface TradeModel { side: TradeSide | null; rows: TradeRow[]; nowLine: string; lose: string; win: string; ratio: string; sentence: string;
  /** true when the sentence says "Do nothing": the head of the card then says it too */
  nothing: boolean; unproven: string | null; inOrder: boolean; loss: number | [number, number] | null; wins: (number | [number, number] | null)[] }

const isZone = (e: SimpleTrade['entry']): e is [number, number] => Array.isArray(e);
/** Everything the card prints, as plain data — so a test can read the arithmetic without a browser. */
export function tradeModel(t: SimpleTrade): TradeModel {
  const { dec } = t; const now = t.now && t.now.known && t.now.price != null ? t.now.price : null;
  const tick = 10 ** -dec / 2;
  const P = (v: number) => plainPrice(v, dec);
  const lo = isZone(t.entry) ? Math.min(...t.entry) : t.entry, hi = isZone(t.entry) ? Math.max(...t.entry) : t.entry;
  const zone = lo != null && hi != null && P(lo) !== P(hi);
  const dist = (v: number | null): Pick<TradeRow, 'distance' | 'where'> => {
    if (v == null) return { distance: '', where: null };
    if (now == null) return { distance: NOW_UNKNOWN, where: null };
    const d = v - now;
    if (Math.abs(d) < tick) return { distance: 'at the price now', where: 'at' };
    return { distance: `${P(Math.abs(d))} (${pctOf(d, now)}) ${d > 0 ? 'above' : 'below'} the price now`, where: d > 0 ? 'above' : 'below' };
  };
  const entryDist = (): Pick<TradeRow, 'distance' | 'where'> => {
    if (lo == null || hi == null) return { distance: '', where: null };
    if (!zone) return dist(lo);
    if (now == null) return { distance: NOW_UNKNOWN, where: null };
    if (now >= lo && now <= hi) return { distance: 'the price now is inside this zone', where: 'inside' };
    return dist(now > hi ? hi : lo);                      // the nearer edge of the zone
  };
  const two = t.targets.length > 1;
  const rows: TradeRow[] = [
    { key: 'entry', word: 'ENTRY', given: lo != null, price: lo == null || hi == null ? NOT_GIVEN : zone ? `${P(lo)} to ${P(hi)}` : P(lo), ...entryDist() },
    { key: 'stop', word: 'STOP LOSS', given: t.stop != null, price: t.stop == null ? NOT_GIVEN : P(t.stop), ...dist(t.stop) },
    ...(t.targets.length ? t.targets : [null]).map((v, i): TradeRow => ({ key: 'target', word: two ? `TAKE PROFIT ${i + 1}` : 'TAKE PROFIT', given: v != null, price: v == null ? NOT_GIVEN : P(v), ...dist(v) })),
  ];
  const nowLine = now != null ? `Price now: ${P(now)} (${t.now!.basis})` : `Price now: not known${t.now?.basis ? ` (${t.now.basis})` : ''}`;

  // entry → stop and entry → target, from the prices above. A zone gives two distances: from each edge of the zone.
  const gap = (v: number | null): number | [number, number] | null => (v == null || lo == null || hi == null ? null : zone ? [Math.min(Math.abs(lo - v), Math.abs(hi - v)), Math.max(Math.abs(lo - v), Math.abs(hi - v))] : Math.abs(lo - v));
  const ref = (edgeGap: number, v: number) => (Math.abs(Math.abs(lo! - v) - edgeGap) < 1e-12 ? lo! : hi!);     // which edge of the zone that distance was measured from
  const say = (g: number | [number, number], v: number, at = '') => (Array.isArray(g)
    ? `between ${P(g[0])} and ${P(g[1])} in price (${pctOf(g[0], ref(g[0], v))} to ${pctOf(g[1], ref(g[1], v))} of the entry price)${at}, depending on where in the zone you get in`
    : `${P(g)} in price (${pctOf(g, lo!)} of the entry price)${at}`);
  const loss = gap(t.stop); const wins = t.targets.map(gap);
  const order = (() => {                                                     // BUY: stop under the entry, targets over it; SELL the other way
    if (!t.side || lo == null || hi == null) return true;
    const up = t.side === 'BUY';
    if (t.stop != null && (up ? t.stop >= lo : t.stop <= hi)) return false;
    return t.targets.every((v) => v == null || (up ? v > hi : v < lo));
  })();
  const lose = loss == null ? `If it goes wrong you lose: not known, because ${lo == null ? 'the entry' : 'the stop loss'} is ${NOT_GIVEN}.` : `If it goes wrong you lose: ${say(loss, t.stop!)}.`;
  const winBits = wins.map((w, i) => (w == null ? null : say(w, t.targets[i]!, two ? ` at take profit ${i + 1}` : ''))).filter(Boolean);
  const win = winBits.length ? `If it goes right you win: ${winBits.join(', or ')}.` : `If it goes right you win: not known, because ${lo == null ? 'the entry' : 'the take profit'} is ${NOT_GIVEN}.`;
  // the ratio, in words. For a zone the two ends are the two edges of the zone (the far edge from the stop loses most and wins least).
  const ratioOf = (w: number | [number, number] | null): string | null => {
    if (w == null || loss == null) return null;
    if (Array.isArray(w) && Array.isArray(loss)) return loss[1] > 0 && loss[0] > 0 ? `between ${times(w[0] / loss[1])} and ${times(w[1] / loss[0])}` : null;
    if (!Array.isArray(w) && !Array.isArray(loss)) return loss > 0 ? times(w / loss) : null;
    return null;
  };
  const rs = wins.map(ratioOf);
  const ratio = !order ? '' : rs.every((r) => r == null) ? '' : two
    ? `You can win ${rs.map((r, i) => (r == null ? null : `${r} times what you risk at take profit ${i + 1}`)).filter(Boolean).join(', or ')}.`
    : `You can win ${rs[0]} times what you risk.`;

  const act = t.side === 'BUY' ? 'buy' : 'sell';
  const out = t.stop != null ? `Get out at ${P(t.stop)} if it goes wrong.` : 'No stop loss is given, so nothing says where to get out if it goes wrong.';
  const got = t.targets.filter((v): v is number => v != null);
  const take = got.length === 0 ? 'No take profit is given.' : got.length === 1 ? `Take your win at ${P(got[0])}.` : `Take your win at ${P(got[0])} (take profit 1) or ${P(got[1])} (take profit 2).`;
  let sentence: string;
  const life = t.life ?? { stage: 'wait' as const };
  if (life.stage === 'no') sentence = `Do nothing. ${life.why ?? TOO_OLD}`;
  else if (!t.side) sentence = 'Do nothing. The direction (buy or sell) is not given.';
  else if (lo == null || hi == null) sentence = 'Do nothing yet. No entry price is given.';
  else if (!order) sentence = `Do nothing. These prices are not in the right order for a ${t.side}: read the detailed rows below.`;
  else if (now != null && t.stop != null && (t.side === 'BUY' ? now <= t.stop : now >= t.stop)) sentence = 'Do nothing. The price now is already on the wrong side of the stop loss.';
  else if (life.stage === 'started') sentence = `This idea has already started at ${zone ? `${P(lo)} to ${P(hi)}` : P(lo)}. Do not jump in late. If you are in it: ${out.charAt(0).toLowerCase()}${out.slice(1)} ${take}`;
  else {
    const how = zone
      ? (now == null ? `Wait for the price to reach the zone from ${P(lo)} to ${P(hi)}, then ${act}.` : now >= lo && now <= hi ? `The price is inside the entry zone now (${P(lo)} to ${P(hi)}): ${act}.`
        : `Wait for the price to ${now > hi ? 'come down' : 'go up'} into the zone from ${P(lo)} to ${P(hi)}, then ${act}.`)
      : (now == null ? `Wait for the price to reach ${P(lo)}, then ${act}.` : Math.abs(now - lo) < tick ? `The price is at the entry now (${P(lo)}): ${act}.`
        : `Wait for the price to ${now > lo ? 'come down' : 'go up'} to ${P(lo)}, then ${act}.`);
    sentence = `${how} ${out} ${take}`;
    // A LIMIT whose entry the price has already passed would fill at once: it is not a pullback any more.
    const lim = /LIMIT/i.test(t.orderType ?? '');
    const past = t.entryState?.state === 'PAST' || (lim && now != null && (t.side === 'SELL' ? now >= lo : now <= hi));
    if (past && (lim || t.entryState?.state === 'PAST') && t.entryState?.state !== 'AHEAD') {
      const beyond = t.entryState?.beyond_stop ? ' The price is also already beyond the stop loss.' : '';
      const r = t.entryState?.r_if_filled;
      sentence = `Do nothing. The price has already passed the entry ${zone ? `zone (${P(lo)} to ${P(hi)})` : P(lo)}${now != null ? `: it is ${P(now)} now` : ''}. A ${(t.orderType || `${t.side} LIMIT`).toLowerCase()} placed now would fill at once. This is not a pullback any more: do not place it.${beyond}${r != null ? ` Had it filled at the entry it would be ${Math.abs(r).toFixed(2)} times what you risk ${r >= 0 ? 'in profit' : 'in loss'} now.` : ''}`;
    }
  }
  return { side: t.side, rows, nowLine, lose, win, ratio, sentence, nothing: sentence.startsWith('Do nothing'), unproven: t.unproven ?? null, inOrder: order, loss, wins };
}

/** The card. `title` names whose idea it is; `testid` lets a test find this one card. */
export default function SimpleTradeCard({ title, testid, ...t }: SimpleTrade & { title?: string; testid?: string }) {
  const m = tradeModel(t);
  const stage = t.life?.stage ?? 'wait';
  return (
    <div className={`stc stc-${stage}`} data-testid={testid ?? 'simple-trade'} data-stage={stage} data-side={m.side ?? 'NONE'} data-act={m.nothing ? 'none' : 'act'}>
      <div className="stc-head">
        {m.nothing ? <span className="stc-act" data-testid="stc-act">■ DO NOTHING</span> : null}
        <span className="stc-side" data-testid="stc-side">{m.nothing && m.side ? `${m.side} idea` : m.side === 'BUY' ? '▲ BUY' : m.side === 'SELL' ? '▼ SELL' : 'BUY or SELL: not given'}</span>
        {title ? <span className="stc-title">{title}</span> : null}
        <span className="stc-now" data-testid="stc-now">{m.nowLine}</span>
      </div>
      {m.rows.map((r, i) => (
        <div key={r.key + i} className={`stc-row stc-${r.key}`} data-testid={`stc-${r.key}${r.key === 'target' ? `-${i - 2}` : ''}`}>
          <span className="stc-word">{r.word}</span>
          <span className={`stc-price${r.given ? '' : ' stc-na'}`}>{r.price}</span>
          {r.distance ? <span className="stc-dist">{r.distance}</span> : null}
        </div>))}
      <div className="stc-money">
        <div className="stc-lose" data-testid="stc-lose">{m.lose}</div>
        <div className="stc-win" data-testid="stc-win">{m.win}</div>
        {m.ratio ? <div className="stc-ratio" data-testid="stc-ratio">{m.ratio}</div> : null}
        <div className="stc-note">Shown in price, not in money: this idea carries no trade size.</div>
      </div>
      <div className="stc-do" data-testid="stc-do"><b>What to do:</b> {m.sentence}</div>
      {m.unproven ? <div className="stc-unproven" data-testid="stc-unproven"><b>⚠ NOT PROVEN.</b> {m.unproven}</div> : null}
    </div>
  );
}
