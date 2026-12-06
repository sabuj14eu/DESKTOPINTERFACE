import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { Ticket } from '../api/types';
import { type ExecReadiness, ExecutionLine, type Gate, GateList } from './Readiness';

export default function TicketModal({ symbol, onClose }: { symbol: string; onClose: () => void }) {
  const [t, setT] = useState<Ticket | null>(null);
  const [err, setErr] = useState('');
  const [ex, setEx] = useState<{ gates: Gate[]; readiness?: ExecReadiness } | null>(null);
  useEffect(() => { api.ticket(symbol, 'MANUAL').then(setT).catch((e) => setErr(String(e.message || e))); }, [symbol]);
  useEffect(() => { api.executionModes().then(setEx).catch(() => setEx(null)); }, []);
  return (
    <div className="modal-bg" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h3 style={{ margin: '0 0 8px' }}>Manual order ticket · {symbol}</h3>
        {err && <div className="bad">{err}</div>}
        {t && (t.available ? <>
          <pre className="ticket">{t.text}</pre>
          <div className="warn" style={{ fontSize: 11 }}>{t.note}</div>
          <button className="on" style={{ marginTop: 8 }} onClick={() => { void navigator.clipboard?.writeText(t.text || ''); }}>Copy</button>
        </> : <div className="warn">{t.note}</div>)}
        <div style={{ marginTop: 10, fontSize: 11 }} data-testid="ticket-execution">
          <ExecutionLine r={ex?.readiness} testid="ticket-execution-line" />
          <div className="dim">This ticket is text to place by hand. The terminal sends no order; every gate below must be built and independently tested before any button here can place an order:</div>
          <GateList gates={ex?.gates} testid="ticket-gates" />
        </div>
        <div style={{ marginTop: 10, display: 'flex', gap: 6 }}>
          <button disabled title="Phase 6">Place via MT5 (disabled)</button>
          <button disabled title="Phase 6">Place via cTrader (disabled)</button>
          <span style={{ flex: 1 }} /><button onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
}
