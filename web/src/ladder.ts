// ladder-live-v1 — the word on SignalMesh's own ENTRY line of the chart's ladder (Shyam, 22 Dec 2026: "entry should write waiting …
// so i can understand it is live"). Display only; it changes no plan and no order.
//
// WAITING            the entry is still ahead of the price.
// PRICE IS PAST IT   the price is at or beyond the entry now. This is NOT "filled": whether an order filled is a broker fact
//                    that neither SignalMesh's desk nor this terminal can see from a price.
//
// 1. When one of SignalMesh's desk lanes carries this same entry and says where the price stands (its `entry_state`, the platform's
//    desk.price_vs_entry: AHEAD | PAST), the platform's word is used. Lanes that disagree: nothing is said.
// 2. Otherwise, for the plan's own LIMIT entry only, the terminal makes the same comparison the trade card beside the chart already
//    makes: the last closed 1m price against the entry.
// 3. Anything else — no price, a STOP or market order, a signal's levels — says nothing. Nothing is a truthful answer.
// SignalMesh sends no "TP1 reached" for its own plan, so TP1 / TP2 / SL on this ladder carry no word: a price beyond TP1 is not a
// target reached by a plan that never filled.
import type { LaneCard } from './api/types';

export const LADDER_WAITING = 'WAITING';
export const LADDER_PAST = 'PRICE IS PAST IT';

export function entryWord(entry: number, dec: number, lanes: Pick<LaneCard, 'entry' | 'entry_state'>[] | null | undefined,
  ownLimit: string | null | undefined, now: number | null | undefined): string {
  if (!Number.isFinite(entry)) return '';
  const said = new Set<string>();
  for (const l of lanes ?? []) {
    const st = l.entry_state?.state;
    if (l.entry != null && Number(l.entry).toFixed(dec) === entry.toFixed(dec) && (st === 'AHEAD' || st === 'PAST')) said.add(st);
  }
  if (said.size > 1) return '';
  let state = said.size === 1 ? [...said][0] : '';
  if (!state) {
    const ot = String(ownLimit ?? '').toUpperCase();
    const sell = ot.includes('SELL');
    if (!ot.includes('LIMIT') || (!sell && !ot.includes('BUY')) || now == null || !Number.isFinite(now)) return '';
    state = (sell ? now >= entry : now <= entry) ? 'PAST' : 'AHEAD';
  }
  return ` · ${state === 'AHEAD' ? LADDER_WAITING : LADDER_PAST}`;
}
