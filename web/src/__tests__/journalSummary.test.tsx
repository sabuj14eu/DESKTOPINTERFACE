import { describe, expect, it } from 'vitest';
import { sampleWord, studySummary, type JournalStat } from '../components/JournalTab';

// "Each study at a glance" (Forecast Journal, top): counts are added per study / method version / record kind, and
// nothing else is merged: a new method version, and BACKFILL beside LIVE, each keep their own row.
const row = (o: Partial<JournalStat>): JournalStat => ({
  module: 'sweep-ifvg', method_version: 'sweep-ifvg-v1', symbol: 'US100', timeframe: '1m', origin: 'LIVE', recorded: 0, open: 0, never_entered: 0, finished: 0,
  tp1: 0, tp2: 0, sl_before_tp1: 0, expired_entered: 0, tp1_rate_pct: null, tp2_rate_pct: null, r_avg: null, r_n: 0, r_total: 0, sample: '', judgeable: false, ...o,
});

describe('journal summary per study', () => {
  const stats = [
    row({ symbol: 'US100', timeframe: '1m', recorded: 5, open: 1, finished: 4, tp1: 3, tp2: 1, sl_before_tp1: 1, r_n: 4, r_total: 2.5 }),
    row({ symbol: 'US100', timeframe: '5m', recorded: 2, never_entered: 1, finished: 1, sl_before_tp1: 1, r_n: 1, r_total: -1 }),
    row({ symbol: 'US500', timeframe: '1m', recorded: 3, finished: 3, tp1: 1, r_n: 2, r_total: 0.3 }),
    row({ symbol: 'US30', origin: 'BACKFILL', recorded: 9, finished: 9, tp1: 9, tp2: 9, r_n: 9, r_total: 18 }),
    row({ module: 'asia-sweep', method_version: 'asia-sweep-v1', symbol: 'GOLD', timeframe: '15m', recorded: 1, open: 1 }),
    row({ method_version: 'sweep-ifvg-v2', symbol: 'US100', recorded: 1, finished: 1, tp1: 1, r_n: 1, r_total: 1.4 }),
  ];
  const out = studySummary(stats);

  it('adds the counts of one study, version and record kind, and counts its symbols once each', () => {
    const live = out.find((t) => t.method_version === 'sweep-ifvg-v1' && t.origin === 'LIVE')!;
    expect(live).toMatchObject({ symbols: 2, recorded: 10, open: 1, never_entered: 1, finished: 8, tp1: 4, tp2: 1, sl_before_tp1: 2, r_n: 7 });
    expect(live.r_total).toBeCloseTo(1.8, 6);
  });

  it('never mixes BACKFILL into LIVE, nor one method version into another', () => {
    expect(out).toHaveLength(4);
    expect(out.find((t) => t.method_version === 'sweep-ifvg-v1' && t.origin === 'BACKFILL')).toMatchObject({ finished: 9, tp1: 9, symbols: 1 });
    expect(out.find((t) => t.method_version === 'sweep-ifvg-v2')).toMatchObject({ finished: 1, tp1: 1 });
  });

  it('lists LIVE rows first and loses no forecast', () => {
    expect(out.map((t) => t.origin)).toEqual(['LIVE', 'LIVE', 'LIVE', 'BACKFILL']);
    expect(out.reduce((n, t) => n + t.recorded, 0)).toBe(stats.reduce((n, g) => n + g.recorded, 0));
    expect(studySummary([])).toEqual([]);
  });

  it('words the sample as the journal does', () => {
    expect(sampleWord(0, 20, 100)).toBe('NO FINISHED FORECASTS');
    expect(sampleWord(19, 20, 100)).toBe('LUCK — n=19, under 20');
    expect(sampleWord(20, 20, 100)).toBe('SMALL SAMPLE — n=20, about 100 to judge');
    expect(sampleWord(100, 20, 100)).toBe('JUDGEABLE — n=100');
  });
});
