import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { EvidenceReportView, type EvidenceReport } from '../components/EvidenceReportTab';

afterEach(cleanup);
// evidence-report-v2 on screen: every row shows how sure it is, where it comes from and when; the report can be copied as text;
// and the wall says it is not a signal. The rows themselves are made (and tested) in the adapter — nothing is worked out here.
const rep: EvidenceReport = {
  symbol: 'GOLD', rule: 'evidence-report-v2: …', method_version: 'evidence-report-v2', kind: 'TERMINAL READ', as_of: '2026-12-15T20:00:00+00:00', decimals: 2,
  freshness: { state: 'LIVE', age_min: 4, note: '' }, states: {}, not_included: ['a score', 'TP3'], text: 'EVIDENCE REPORT — GOLD — read …\n1. Market structure',
  sections: [
    { n: 2, title: 'Last confirmed BOS and CHoCH', rows: [
      { label: '15m BOS', value: 'BOS DOWN through 4239.88', state: 'CONFIRMED', tf: '15m', at: '2026-12-15T18:30:00+00:00', source: 'smc-v1', note: 'a bar CLOSED beyond the swing' }] },
    { n: 7, title: 'Liquidity sweeps — confirmed and potential', rows: [
      { label: '1h potential', value: 'buy-side 4290.00 NOT TAKEN', state: 'POTENTIAL', tf: '1h', at: '2026-12-14T10:00:00+00:00', source: 'smc-v1', note: 'a possibility only' }] },
    { n: 20, title: 'Entry, SL, TP1, TP2 and TP3', rows: [
      { label: 'TP3', value: 'NO SOURCE', state: 'NO SOURCE', tf: null, at: null, source: '—', note: 'no study of the terminal makes a third target; none is invented' }] },
  ],
};

describe('Evidence report', () => {
  it('says it is not a signal, and shows each row with its state, its time and its source', () => {
    render(<EvidenceReportView d={rep} />);
    expect(screen.getByTestId('evidence-report').textContent).toContain('NOT A SIGNAL');
    const bos = screen.getByText('BOS DOWN through 4239.88').closest('tr')!;
    expect(bos.getAttribute('data-state')).toBe('CONFIRMED');
    expect(bos.textContent).toContain('2026-12-15 18:30 UTC');
    expect(bos.textContent).toContain('smc-v1');
    expect(screen.getByText('buy-side 4290.00 NOT TAKEN').closest('tr')!.getAttribute('data-state')).toBe('POTENTIAL');
    // a row without a time shows a dash, never an invented time
    const tp3 = screen.getByTestId('er-section-20').querySelector('tr')!;
    expect(tp3.getAttribute('data-state')).toBe('NO SOURCE');
    expect(tp3.querySelector('.er-when')!.textContent!.startsWith('—')).toBe(true);
    expect(screen.getByTestId('er-freshness').textContent).toBe('LIVE');
    expect(screen.getByTestId('er-not-included').textContent).toContain('a score; TP3');
  });

  it('a confirmed row and a possible row do not look the same', () => {
    render(<EvidenceReportView d={rep} />);
    const cls = (t: string) => screen.getByText(t).closest('tr')!.querySelector('.er-state')!.className;
    expect(cls('BOS DOWN through 4239.88')).toContain('good');
    expect(cls('buy-side 4290.00 NOT TAKEN')).toContain('warn');
    expect(cls('BOS DOWN through 4239.88')).not.toBe(cls('buy-side 4290.00 NOT TAKEN'));
  });

  it('copies the adapter\'s own text, unchanged', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });
    render(<EvidenceReportView d={rep} />);
    fireEvent.click(screen.getByTestId('er-copy'));
    expect(writeText).toHaveBeenCalledWith(rep.text);
    await waitFor(() => expect(screen.getByTestId('er-copied').textContent).toBe('copied'));
    expect(screen.getByTestId('er-text').textContent).toBe(rep.text);
  });

  it('says so when the copy is refused', async () => {
    Object.assign(navigator, { clipboard: { writeText: vi.fn().mockRejectedValue(new Error('denied')) } });
    render(<EvidenceReportView d={rep} />);
    fireEvent.click(screen.getByTestId('er-copy'));
    await waitFor(() => expect(screen.getByTestId('er-copied').textContent).toContain('copy failed'));
  });

  it('passes the v18 explanation on in the adapter\'s own words, and says NOT AVAILABLE when there is none', () => {
    const { unmount } = render(<EvidenceReportView d={{ ...rep, v18_why: { state: 'OK', tf: '15m', through_bar_utc: '2026-12-15T21:00:00+00:00', note: '',
      lines: ['SMART SCALP SELL: WAIT — missing: score at least 6 (score 5 of 10)', 'PULLBACK BUY: WAIT — no level is armed'] } }} />);
    const card = screen.getByTestId('er-v18-why');
    expect(card.getAttribute('data-state')).toBe('OK');
    expect(card.textContent).toContain('15m bar 21:00 UTC');
    expect(card.textContent).toContain('SMART SCALP SELL: WAIT — missing: score at least 6 (score 5 of 10)');
    expect(card.textContent).toContain('not TradingView');
    unmount();
    render(<EvidenceReportView d={{ ...rep, v18_why: { state: 'NOT_AVAILABLE', note: 'the v18 calculation could not read its bars' } }} />);
    expect(screen.getByTestId('er-v18-why').textContent).toContain('NOT AVAILABLE — the v18 calculation could not read its bars');
  });
});
