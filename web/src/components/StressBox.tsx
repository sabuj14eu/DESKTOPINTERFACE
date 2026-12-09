// The small Stress Monitor box of one instrument (stress-box-v1, 9 Dec 2026). Shyam's decision of 8 Dec: the platform makes the
// engine (stress-monitor-v1), the terminal draws the box. The contract the platform wrote, kept here line by line:
//   a. UNKNOWN is not NORMAL — its own grey look and the words "not measured"; never blank, never green.
//   b. The coverage is printed WITH the word — `display` as SignalMesh sent it ("NORMAL (1 of 2 indicators measured)").
//   c. The date is printed — daily data, a day or more old. Nothing blinks, nothing sounds: this is not an intraday alarm.
//   d. No answer is not a word — a failed call, or a name the answer does not hold, reads STRESS: NO ANSWER. The last word
//      is never kept on screen once a read has failed, and nothing falls back to NORMAL.
// DISPLAY ONLY: nothing in the terminal reads it for a decision. One read for all instruments; asked again every 5 minutes.
import { api } from '../api/client';
import type { StressData, StressRow } from '../api/types';
import { fmtHM, usePoll } from '../util';

export const STRESS_POLL_MS = 300000;
export const STRESS_NO_ANSWER = 'STRESS: NO ANSWER';

/** Whole days from the reading's date to today (UTC). null when the date is missing or not a date. */
export function stressAgeDays(asOf: string | null | undefined, now: number = Date.now()): number | null {
  if (!asOf || !/^\d{4}-\d{2}-\d{2}/.test(asOf)) return null;
  const d = Date.parse(asOf.slice(0, 10) + 'T00:00:00Z');
  if (Number.isNaN(d)) return null;
  const today = new Date(now);
  return Math.floor((Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate()) - d) / 86400000);
}

const tone = (r: StressRow) => (r.word === 'CRITICAL' ? 'critical' : r.word === 'ELEVATED' ? 'elevated' : r.word === 'NORMAL' ? 'normal' : 'unknown');

const reading = (i: StressRow['indicators'][number]) =>
  `value ${i.value}${i.unit ? ' ' + i.unit : ''} · ${i.pct != null ? i.pct + 'th percentile of ' + i.n + ' days' : 'no rank'} · ${i.as_of ?? 'no date'}${i.freshness && i.freshness !== 'FRESH' ? ' (' + i.freshness + ')' : ''} · ${i.source ?? 'source not stated'}${i.added ? ' · added by the platform from stored prices' : ''}`;

function tip(r: StressRow, d: StressData): string {
  const own = r.basis === 'own' ? ` · ${r.symbol}'s own word` : r.basis === 'shared' ? ' · the word of the module\'s shared indicators' : '';
  const lines = [r.text, `${r.module_label || r.module || 'no stress module'}${own}${r.driver ? ` · decided by ${r.driver}` : ''}${r.stored_as && r.stored_as !== r.symbol ? ` · SignalMesh name ${r.stored_as}` : ''}`];
  if (r.why) lines.push(r.why);
  for (const i of r.indicators) {
    lines.push(i.state === 'MEASURED' ? `• ${i.key}: ${i.word} · ${reading(i)}` : `• ${i.key}: not measured (${i.state}) — ${i.why || 'no reason sent'}`);
  }
  for (const i of r.descriptive ?? []) lines.push(`• ${i.key}: descriptive, gives no word · ${reading(i)}`);
  if (r.as_of) lines.push(`The date on the box is the OLDEST reading behind the word (${r.as_of}).`);
  lines.push(`Daily data, not live${d.asked_at ? ` · read from SignalMesh ${fmtHM(d.asked_at)} UTC` : ''} · asked every ${Math.round(d.ask_every_s / 60)} min`);
  lines.push('Display only — not a signal, not a gate.');
  return lines.filter(Boolean).join('\n');
}

/** `compact` (the menu bar, 10 Dec 2026 — Shyam: "menu bar"): the word with its coverage as "1/3" and the age; the platform's full
 *  `display` and the date are the first line of the hover text. Without the platform's own count the full `display` is printed. */
export function StressBoxView({ symbol, data, error, compact = false }: { symbol: string; data: StressData | null; error: string; compact?: boolean }) {
  if (!error && (!data || data.state === 'OFF')) return null;                    // switched off (or not read yet): no box
  const row = !error && data && data.state === 'ANSWERED' ? data.assets.find((a) => a.symbol === symbol) : undefined;
  if (!row || row.state !== 'ANSWERED' || !row.word) {
    const why = error ? `the terminal could not read its own stress route: ${error}` : row?.why || data?.why || `SignalMesh's answer holds no entry for ${symbol}`;
    return <span className="stress-box noanswer" data-testid="stress-box" data-word="NO_ANSWER" title={why}>{STRESS_NO_ANSWER}</span>;
  }
  const age = stressAgeDays(row.as_of);
  const counted = typeof row.measured === 'number' && typeof row.of === 'number';
  if (compact && counted) {
    return (
      <span className={`stress-box ${tone(row)}`} data-testid="stress-box" data-word={row.word} data-form="compact"
        title={`${row.display} · as of ${row.as_of ?? 'no date'}\n${tip(row, data as StressData)}`}>
        <b>STRESS</b> {row.word} {row.measured}/{row.of}{row.word === 'UNKNOWN' ? ' · not measured' : ''}
        <span className="stress-date" data-testid="stress-date"> · {row.as_of ? (age != null ? `${age} d old` : row.as_of) : 'no date'}</span>
      </span>
    );
  }
  return (
    <span className={`stress-box ${tone(row)}`} data-testid="stress-box" data-word={row.word} data-form="full" title={tip(row, data as StressData)}>
      <b>STRESS</b> {row.display}{row.word === 'UNKNOWN' ? ' · not measured' : ''}
      <span className="stress-date" data-testid="stress-date"> · {row.as_of ? `as of ${row.as_of}${age != null ? ` (${age} d old)` : ''}` : 'no date'}</span>
    </span>
  );
}

export default function StressBox({ symbol, compact = false }: { symbol: string; compact?: boolean }) {
  const { data, error } = usePoll<StressData>(() => api.stress(), STRESS_POLL_MS, []);
  return <StressBoxView symbol={symbol} data={data} error={error} compact={compact} />;
}
