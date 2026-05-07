import { useState } from 'react';
import { X, FileText, CheckCircle, AlertCircle, ExternalLink } from 'lucide-react';
import ScoreBreakdown from '../Cards/ScoreBreakdown';
import SeverityBadge from '../Cards/SeverityBadge';
import { useGenerateBrief, useUpdateAlertStatus } from '../../hooks/useApi';
import {
  LineChart, Line, XAxis, YAxis, Tooltip,
  ResponsiveContainer, CartesianGrid, Legend,
} from 'recharts';
import { useNavigate } from 'react-router-dom';

const TOOLTIP_STYLE = {
  background: 'var(--bg-tertiary)', border: '1px solid var(--border-color)',
  borderRadius: 'var(--radius-md)', color: 'var(--text-primary)', fontSize: '12px',
};

/* explanation is a dict: { summary, factors: [{model, score, reason}] } */
function ExplanationBlock({ explanation }) {
  if (!explanation) return null;
  const summary = explanation.summary ?? '';
  const factors = explanation.factors ?? [];
  return (
    <div>
      {summary && (
        <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginBottom: 'var(--space-sm)', lineHeight: 1.6 }}>
          {summary}
        </p>
      )}
      {factors.length > 0 && (
        <ul style={{ paddingLeft: '16px', display: 'flex', flexDirection: 'column', gap: '5px' }}>
          {factors.map((f, i) => (
            <li key={i} style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', lineHeight: 1.5 }}>
              <span style={{ color: 'var(--text-secondary)', fontWeight: 600 }}>{f.model}:</span> {f.reason}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function AnomalyDetail({ anomaly, onClose }) {
  const navigate     = useNavigate();
  const generateBrief = useGenerateBrief();
  const updateStatus  = useUpdateAlertStatus();
  const [briefMsg, setBriefMsg] = useState(null);

  if (!anomaly) return null;

  /* Map API field names → ScoreBreakdown expected keys */
  const scores = {
    isolation_forest_score: anomaly.score_isolation_forest ?? 0,
    lstm_ae_score:          anomaly.score_lstm_ae          ?? 0,
    energy_balance_score:   anomaly.score_energy_balance   ?? 0,
  };

  async function handleGenerateBrief() {
    try {
      setBriefMsg(null);
      await generateBrief.mutateAsync(anomaly.id);
      setBriefMsg('✅ Inspection brief generated.');
    } catch {
      setBriefMsg('❌ Brief generation failed.');
    }
  }

  async function handleResolve() {
    try {
      await updateStatus.mutateAsync({ alertId: anomaly.id, status: 'resolved' });
      onClose();
    } catch {}
  }

  return (
    <>
      <div className="detail-panel-overlay" onClick={onClose} />
      <div className="detail-panel">

        {/* Header */}
        <div className="detail-panel__header">
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
              <span style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--font-size-sm)', color: 'var(--accent-primary)' }}>
                {anomaly.meter_number}
              </span>
              <SeverityBadge severity={anomaly.severity} />
            </div>
            <h2 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 700, color: 'var(--text-primary)' }}>
              Anomaly Detail
            </h2>
            <p style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginTop: 2 }}>
              {anomaly.zone_name} · {anomaly.anomaly_type?.replace(/_/g, ' ')}
            </p>
          </div>
          <button className="detail-panel__close" onClick={onClose}><X size={20} /></button>
        </div>

        {/* Body */}
        <div className="detail-panel__body">

          {/* Score Breakdown */}
          <div className="card" style={{ padding: 'var(--space-md)' }}>
            <div className="card__title"><AlertCircle size={14} />Score Breakdown</div>
            <ScoreBreakdown composite={anomaly.composite_score} scores={scores} />
          </div>

          {/* Explanation */}
          {anomaly.explanation && (
            <div className="card" style={{ padding: 'var(--space-md)' }}>
              <div className="card__title">Why Flagged</div>
              <ExplanationBlock explanation={anomaly.explanation} />
            </div>
          )}

          {/* Mini chart if history present */}
          {anomaly.history?.length > 0 && (
            <div className="card" style={{ padding: 'var(--space-md)' }}>
              <div className="card__title">Consumption vs Peer Average</div>
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={anomaly.history} margin={{ top: 4, right: 4, left: -20, bottom: 0 }}>
                  <CartesianGrid stroke="rgba(148,163,184,0.05)" strokeDasharray="4 4" />
                  <XAxis dataKey="time" tick={{ fontSize: 10, fill: 'var(--text-muted)' }} tickLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: 'var(--text-muted)' }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Legend wrapperStyle={{ fontSize: '11px' }} iconSize={8} />
                  <Line dataKey="consumption_kwh" stroke="var(--accent-primary)" strokeWidth={2} dot={false} name="Meter" />
                  <Line dataKey="peer_avg_kwh" stroke="var(--text-muted)" strokeWidth={1.5} strokeDasharray="4 3" dot={false} name="Peer Avg" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Meta */}
          <div className="card" style={{ padding: 'var(--space-md)' }}>
            <div className="card__title">Details</div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              {[
                { label: 'Detected',  value: new Date(anomaly.detected_at).toLocaleString('en-IN') },
                { label: 'Status',    value: <SeverityBadge severity={anomaly.status} /> },
                { label: 'Type',      value: anomaly.anomaly_type?.replace(/_/g, ' ') },
                { label: 'Est. Loss', value: anomaly.estimated_loss_rupees
                    ? `₹${Number(anomaly.estimated_loss_rupees).toLocaleString('en-IN')}`
                    : '—' },
              ].map(({ label, value }) => (
                <div key={label}>
                  <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginBottom: 2 }}>{label}</div>
                  <div style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-primary)', fontWeight: 500 }}>{value}</div>
                </div>
              ))}
            </div>
          </div>

          {briefMsg && (
            <div style={{ padding: '10px 14px', borderRadius: 'var(--radius-md)', background: 'var(--bg-tertiary)', border: '1px solid var(--border-color)', fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)' }}>
              {briefMsg}
            </div>
          )}

          {/* Actions */}
          <div style={{ display: 'flex', gap: 'var(--space-sm)', flexWrap: 'wrap', marginTop: 'auto', paddingBottom: 'var(--space-md)' }}>
            <button className="btn btn--primary" onClick={handleGenerateBrief} disabled={generateBrief.isPending}>
              <FileText size={14} />
              {generateBrief.isPending ? 'Generating…' : 'Generate Brief'}
            </button>
            <button className="btn btn--secondary" onClick={() => navigate(`/meters/${anomaly.meter_id}`)}>
              <ExternalLink size={14} />Meter Detail
            </button>
            {anomaly.status !== 'resolved' && (
              <button className="btn btn--danger" onClick={handleResolve} disabled={updateStatus.isPending}>
                <CheckCircle size={14} />Mark Resolved
              </button>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
