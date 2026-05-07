import { useState } from 'react';
import { X, FileText, CheckCircle, AlertCircle, ExternalLink } from 'lucide-react';
import ScoreBreakdown from '../Cards/ScoreBreakdown';
import SeverityBadge from '../Cards/SeverityBadge';
import { useAnomalyDetail, useGenerateBrief, useUpdateAlertStatus } from '../../hooks/useApi';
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
  const { data: detail } = useAnomalyDetail(anomaly?.id);
  const [briefMsg, setBriefMsg] = useState(null);
  const [briefUrl, setBriefUrl] = useState(null);

  if (!anomaly) return null;
  const resolvedAnomaly = detail ?? anomaly;

  /* Map API field names → ScoreBreakdown expected keys */
  const scores = {
    isolation_forest_score: resolvedAnomaly.score_isolation_forest ?? 0,
    lstm_ae_score:          resolvedAnomaly.score_lstm_ae ?? 0,
    energy_balance_score:   resolvedAnomaly.score_energy_balance ?? 0,
  };

  async function handleGenerateBrief() {
    try {
      setBriefMsg(null);
      setBriefUrl(null);
      const brief = await generateBrief.mutateAsync(resolvedAnomaly.id);
      if (brief?.pdf_url) {
        const baseUrl = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/api$/, '');
        setBriefUrl(`${baseUrl}${brief.pdf_url}`);
      }
      setBriefMsg('✅ Inspection brief generated.');
    } catch {
      setBriefMsg('❌ Brief generation failed.');
    }
  }

  async function handleResolve() {
    try {
      await updateStatus.mutateAsync({ alertId: resolvedAnomaly.id, status: 'resolved' });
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
                {resolvedAnomaly.meter_number}
              </span>
              <SeverityBadge severity={resolvedAnomaly.severity} />
            </div>
            <h2 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 700, color: 'var(--text-primary)' }}>
              Anomaly Detail
            </h2>
            <p style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginTop: 2 }}>
              {resolvedAnomaly.zone_name} · {resolvedAnomaly.anomaly_type?.replace(/_/g, ' ')}
            </p>
          </div>
          <button className="detail-panel__close" onClick={onClose}><X size={20} /></button>
        </div>

        {/* Body */}
        <div className="detail-panel__body">

          {/* Score Breakdown */}
          <div className="card" style={{ padding: 'var(--space-md)' }}>
            <div className="card__title"><AlertCircle size={14} />Score Breakdown</div>
            <ScoreBreakdown composite={resolvedAnomaly.composite_score} scores={scores} />
          </div>

          {/* Explanation */}
          {resolvedAnomaly.explanation && (
            <div className="card" style={{ padding: 'var(--space-md)' }}>
              <div className="card__title">Why Flagged</div>
              <ExplanationBlock explanation={resolvedAnomaly.explanation} />
            </div>
          )}

          {/* Mini chart if history present */}
          {resolvedAnomaly.history?.length > 0 && (
            <div className="card" style={{ padding: 'var(--space-md)' }}>
              <div className="card__title">Consumption vs Peer Average</div>
              <ResponsiveContainer width="100%" height={200}>
                <LineChart
                  data={resolvedAnomaly.history.map((point) => ({
                    time: new Date(point.time).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }),
                    consumption_kwh: point.consumption_kwh,
                    peer_average_kwh: point.peer_average_kwh,
                  }))}
                  margin={{ top: 4, right: 4, left: -20, bottom: 0 }}
                >
                  <CartesianGrid stroke="rgba(148,163,184,0.05)" strokeDasharray="4 4" />
                  <XAxis dataKey="time" tick={{ fontSize: 10, fill: 'var(--text-muted)' }} tickLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: 'var(--text-muted)' }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Legend wrapperStyle={{ fontSize: '11px' }} iconSize={8} />
                  <Line dataKey="consumption_kwh" stroke="var(--accent-primary)" strokeWidth={2} dot={false} name="Meter" />
                  <Line dataKey="peer_average_kwh" stroke="var(--text-muted)" strokeWidth={1.5} strokeDasharray="4 3" dot={false} name="Peer Avg" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Meta */}
          <div className="card" style={{ padding: 'var(--space-md)' }}>
            <div className="card__title">Details</div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              {[
                { label: 'Detected',  value: new Date(resolvedAnomaly.detected_at).toLocaleString('en-IN') },
                { label: 'Status',    value: <SeverityBadge severity={resolvedAnomaly.status} /> },
                { label: 'Type',      value: resolvedAnomaly.anomaly_type?.replace(/_/g, ' ') },
                { label: 'Est. Loss', value: resolvedAnomaly.estimated_loss_rupees
                    ? `₹${Number(resolvedAnomaly.estimated_loss_rupees).toLocaleString('en-IN')}`
                    : '—' },
                { label: 'Briefs',    value: resolvedAnomaly.brief_count ?? 0 },
              ].map(({ label, value }) => (
                <div key={label}>
                  <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginBottom: 2 }}>{label}</div>
                  <div style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-primary)', fontWeight: 500 }}>{value}</div>
                </div>
              ))}
            </div>
            {resolvedAnomaly.revenue_estimate && (
              <div style={{ marginTop: 'var(--space-md)', display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '10px' }}>
                <div>
                  <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginBottom: 2 }}>Peer Daily Avg</div>
                  <div style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-primary)' }}>
                    {resolvedAnomaly.revenue_estimate.peer_avg_kwh_per_day} kWh
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginBottom: 2 }}>Daily Gap</div>
                  <div style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-primary)' }}>
                    {resolvedAnomaly.revenue_estimate.gap_kwh_per_day} kWh
                  </div>
                </div>
              </div>
            )}
          </div>

          {briefMsg && (
            <div style={{ padding: '10px 14px', borderRadius: 'var(--radius-md)', background: 'var(--bg-tertiary)', border: '1px solid var(--border-color)', fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)' }}>
              {briefMsg}
              {briefUrl && (
                <>
                  {' '}
                  <a href={briefUrl} target="_blank" rel="noreferrer" style={{ color: 'var(--accent-primary)' }}>
                    Open PDF
                  </a>
                </>
              )}
            </div>
          )}

          {/* Actions */}
          <div style={{ display: 'flex', gap: 'var(--space-sm)', flexWrap: 'wrap', marginTop: 'auto', paddingBottom: 'var(--space-md)' }}>
            <button className="btn btn--primary" onClick={handleGenerateBrief} disabled={generateBrief.isPending}>
              <FileText size={14} />
              {generateBrief.isPending ? 'Generating…' : 'Generate Brief'}
            </button>
            <button className="btn btn--secondary" onClick={() => navigate(`/meters/${resolvedAnomaly.meter_id}`)}>
              <ExternalLink size={14} />Meter Detail
            </button>
            {resolvedAnomaly.status !== 'resolved' && (
              <button className="btn btn--danger" onClick={handleResolve} disabled={updateStatus.isPending}>
                <CheckCircle size={14} />Mark Resolved
              </button>
            )}
            {resolvedAnomaly.status !== 'false_positive' && (
              <button
                className="btn btn--secondary"
                onClick={() => updateStatus.mutateAsync({ alertId: resolvedAnomaly.id, status: 'false_positive', notes: 'Marked as false positive from review panel.' }).then(onClose)}
                disabled={updateStatus.isPending}
              >
                False Positive
              </button>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
