// "NO NEW BAR" — said in words on the chart (8 Dec 2026). Asked by the platform window on 8 Dec 2026: for 106 minutes
// the newest bar was up to an hour and a half old (the MT5 terminal that feeds SignalMesh had lost its broker) and
// the chart showed only a small pill and an age number. Freshness Law: stale data must never look like a current
// reading. The sentence states the FACT (how old the newest bar is). It names no cause: the terminal cannot see one.
import type { BarRef, UsualBreak } from './api/types';
import { fmtAge, fmtHM } from './util';

export const STALE_BARS = 2;       // the chart's newest bar closed more than this many of its own bars ago …
export const STALE_1M_MIN = 10;    // … or the instrument's newest 1-minute bar closed more than this many minutes ago
const TF_MIN: Record<string, number> = { '1m': 1, '5m': 5, '15m': 15, '30m': 30, '1h': 60, '4h': 240, '1d': 1440 };

type ChartBar = { since_close_min?: number | null; bar_close_ts?: string | null } | null | undefined;

/** null = nothing to say. A market SignalMesh's clock calls closed is not stale: its pill already reads CLOSED.
 *  Nor is an instrument inside its OWN usual break (9 Dec 2026, asked by Shyam with SILVER at 22:10 UTC): SignalMesh's clock knows the
 *  week only, so the nightly hour read "open". Only USUAL_BREAK silences the sentence — UNKNOWN and a missing answer never do. */
export function staleSentence(symbol: string, tf: string, chartBar: ChartBar, chartState: string | null | undefined, oneMin: BarRef | null | undefined, usualBreak?: UsualBreak | null): string | null {
  const closed = (s: string | null | undefined) => (s || '').toUpperCase() === 'CLOSED';
  if (closed(chartState) || closed(oneMin?.freshness?.state)) return null;
  if (usualBreak?.state === 'USUAL_BREAK') return null;
  const a = chartBar?.since_close_min, b = oneMin?.since_close_min;
  const chartOld = typeof a === 'number' && a > Math.max(STALE_BARS * (TF_MIN[tf] ?? 15), STALE_1M_MIN);
  const minuteOld = typeof b === 'number' && b > STALE_1M_MIN;
  if (!chartOld && !minuteOld) return null;
  const [age, ts, which] = minuteOld ? [b as number, oneMin?.bar_close_ts, '1-minute'] : [a as number, chartBar?.bar_close_ts, tf];
  return `NO NEW BAR for ${fmtAge(age)} — ${symbol}'s newest ${which} bar closed ${ts ? fmtHM(ts) + ' UTC' : 'at an unknown time'}. `
    + 'What this chart shows is that bar, not a current price.';
}
