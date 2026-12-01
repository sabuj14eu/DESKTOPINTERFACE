// position-source-v1 — the words the screen prints for the FOUR kinds, so the status bar, the tabs, their badges and the
// Account tab can never disagree: broker-confirmed open positions · broker-confirmed pending orders · SignalMesh journal
// positions · SignalMesh journal orders. A broker figure exists only when the adapter says REPORTED (the account row itself
// carried the list); otherwise the broker line is NOT AVAILABLE — never 0, because zero is a claim.
import type { AccountDetail, PositionSet } from './api/types';

export type Kind = 'position' | 'order';
export const NO_BROKER: Record<Kind, string> = {
  position: 'NOT AVAILABLE — SignalMesh sends no broker-confirmed positions',
  order: 'NOT AVAILABLE — SignalMesh sends no broker-confirmed pending orders',
};
export const brokerSet = (d: AccountDetail | null | undefined, k: Kind): PositionSet | undefined => (k === 'position' ? d?.broker_positions : d?.broker_orders);
export const journalSet = (d: AccountDetail | null | undefined, k: Kind): PositionSet | undefined => (k === 'position' ? d?.journal_positions : d?.journal_orders);
export const brokerReported = (s: PositionSet | undefined) => !!s && s.state === 'REPORTED' && s.count != null;
/** the broker-confirmed figure, or the NOT AVAILABLE sentence — never a number the broker's own report did not produce */
export const brokerWord = (s: PositionSet | undefined, k: Kind) => (brokerReported(s) ? String(s!.count) : s?.note || NO_BROKER[k]);
export const brokerShort = (s: PositionSet | undefined) => (brokerReported(s) ? String(s!.count) : 'NOT AVAILABLE');
/** the SignalMesh-journal figure; unknown (journal unreadable, or rows not attributable to this account) is said, not zeroed */
export const journalWord = (s: PositionSet | undefined) => (!s ? 'NOT AVAILABLE' : s.count != null ? String(s.count)
  : s.state === 'ERROR' ? 'NOT AVAILABLE — the SignalMesh journal could not be read' : 'NOT AVAILABLE — journal rows cannot be attributed to this account');
export const journalShort = (s: PositionSet | undefined) => (s && s.count != null ? String(s.count) : 'n/a');
