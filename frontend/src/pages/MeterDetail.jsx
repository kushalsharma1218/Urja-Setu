import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Zap, AlertTriangle, IndianRupee, Activity } from 'lucide-react';
import { useState } from 'react';
import { useMeter, useMeterReadings, useAnomalies } from '../hooks/useApi';
import SeverityBadge from '../components/Cards/SeverityBadge';
import StatCard      from '../components/Cards/StatCard';
import AnomalyDetail from '../components/Anomalies/AnomalyDetail';
import {
  LineChart, Line, XAxis, YAxis, Tooltip,
  ResponsiveContainer, CartesianGrid, Legend,
  ReferenceLine,
} from 'recharts';

const TOOLTIP_STYLE = {
  background: 'var(--bg-tertiary)', border: '1px solid var(--border-color)',
  borderRadius: 'var(--radius-md)', color: 'var(--text-primary)', fontSize: '12px',
};

export default function MeterDetail() {
  const { meterId } = useParams();
  const navigate    = useNavigate();
  const [selectedAnomaly, setSelectedAnomaly] = useState(null);
  const [historyHours,    setHistoryHours]    = useState(48);

  const { data: meter,   isLoading: mLoading } = useMeter(meterId);
  const { data: history, isLoading: hLoading } = useMeterReadings(meterId, historyHours);
  const { data: alertsData }                   = useAnomalies({ meter_id: meterId, status: '' });

  const alerts    = alertsData?.alerts ?? alertsData ?? [];
  const readings  = history?.readings  ?? [];
  const peerAvgByTime = new Map((history?.peer_average ?? []).map((point) => [point.time, point.avg_kwh]));

  const chartData = readings.map(r => ({
    time:           new Date(r.time).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }),
    consumption:    r.consumption_kwh,
    peer_avg:       peerAvgByTime.get(r.time) ?? null,
    voltage:        r.voltage,
  }));

  const anomalyTimestamps = alerts
    .filter(a => a.status !== 'resolved')
    .map(a => ({
      time: new Date(a.detected_at).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }),
      value: a.composite_score,
    }));

  if (mLoading) {
    return (
      <div>
        <div className="skeleton" style={{ height: 40, width: 300, marginBottom: 24 }} />
        <div className="kpi-grid">
          {[1,2,3,4].map(i => <div key={i} className="card skeleton" style={{ height: 120 }} />)}
        </div>
      </div>
    );
  }

  if (!meter) {
    return (
      <div style={{ textAlign: 'center', padding: '80px', color: 'var(--text-muted)' }}>
        Meter not found.
        <br />
        <button className="btn btn--secondary" style={{ marginTop: 16 }} onClick={() => navigate(-1)}>
          Go Back
        </button>
      </div>
    );
  }

  const estLoss = meter.estimated_loss_inr ?? 0;

  return (
    <div>
      <button className="btn btn--secondary btn--sm" onClick={() => navigate(-1)} style={{ marginBottom: 'var(--space-md)' }}>
        <ArrowLeft size={14} /> Back
      </button>

      {/* Header */}
      <div className="page-header" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-md)', marginBottom: 'var(--space-lg)' }}>
        <div style={{
          width: 48, height: 48, borderRadius: 'var(--radius-md)',
          background: 'linear-gradient(135deg, rgba(6,182,212,0.2), rgba(14,165,233,0.1))',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: 'var(--accent-primary)', flexShrink: 0,
          border: '1px solid var(--border-accent)',
        }}>
          <Zap size={24} />
        </div>
        <div>
          <h1 className="page-header__title" style={{ fontFamily: 'var(--font-mono)', letterSpacing: 0 }}>
            {meter.meter_number}
          </h1>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4 }}>
            <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
              {meter.consumer_type?.toUpperCase()} · {meter.zone_name} · {meter.tariff_category}
            </span>
            {meter.has_active_alert && <SeverityBadge severity="critical" />}
          </div>
        </div>
      </div>

      {/* KPIs */}
      <div className="kpi-grid" style={{ marginBottom: 'var(--space-lg)' }}>
        <StatCard
          label="Avg Consumption"
          value={meter.avg_consumption_kwh != null ? `${Number(meter.avg_consumption_kwh).toFixed(1)} kWh` : '—'}
          icon={Activity}
          accentColor="var(--accent-primary)"
          delay={0}
        />
        <StatCard
          label="Active Alerts"
          value={meter.active_alert_count ?? alerts.filter(a => a.status === 'open').length}
          icon={AlertTriangle}
          accentColor="var(--status-critical)"
          delay={60}
        />
        <StatCard
          label="Est. Revenue Loss"
          value={estLoss > 0 ? `₹${Number(estLoss).toLocaleString('en-IN')}` : '₹0'}
          icon={IndianRupee}
          accentColor="var(--status-medium)"
          color={estLoss > 0 ? 'var(--status-medium)' : undefined}
          delay={120}
        />
        <StatCard
          label="Transformer"
          value={meter.transformer_code ?? '—'}
          icon={Zap}
          accentColor="var(--status-normal)"
          delay={180}
        />
      </div>

      {/* Consumption Chart */}
      <div className="card" style={{ marginBottom: 'var(--space-lg)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-md)' }}>
          <div className="section-title">Consumption vs Peer Average</div>
          <div style={{ display: 'flex', gap: 4 }}>
            {[24, 48, 168].map(h => (
              <button
                key={h}
                className="btn btn--sm"
                style={{
                  background: historyHours === h ? 'var(--accent-primary)' : 'var(--bg-tertiary)',
                  color: historyHours === h ? '#fff' : 'var(--text-secondary)',
                  border: '1px solid var(--border-color)',
                }}
                onClick={() => setHistoryHours(h)}
              >
                {h === 168 ? '7d' : `${h}h`}
              </button>
            ))}
          </div>
        </div>

        {hLoading ? (
          <div className="skeleton" style={{ height: 280, borderRadius: 'var(--radius-md)' }} />
        ) : chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={chartData} margin={{ top: 4, right: 12, left: -10, bottom: 0 }}>
              <CartesianGrid stroke="rgba(148,163,184,0.06)" strokeDasharray="4 4" />
              <XAxis dataKey="time" tick={{ fontSize: 10, fill: 'var(--text-muted)' }} tickLine={false} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 10, fill: 'var(--text-muted)' }} tickLine={false} axisLine={false} unit=" kWh" width={60} />
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Legend wrapperStyle={{ fontSize: '11px', color: 'var(--text-muted)' }} iconSize={8} />
              {anomalyTimestamps.map((a, i) => (
                <ReferenceLine key={i} x={a.time} stroke="var(--status-critical)" strokeDasharray="3 3" strokeOpacity={0.6} />
              ))}
              <Line dataKey="consumption" stroke="var(--accent-primary)" strokeWidth={2} dot={false} name="This Meter" />
              <Line dataKey="peer_avg"    stroke="var(--text-muted)"     strokeWidth={1.5} strokeDasharray="4 3" dot={false} name="Peer Avg" />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
            No reading history found.
          </div>
        )}
      </div>

      {/* Anomaly History Timeline */}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: 'var(--space-md) var(--space-lg)', borderBottom: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div className="section-title">Anomaly History</div>
          <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>{alerts.length} events</span>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Score</th><th>Type</th><th>Severity</th><th>Status</th><th>Detected</th>
              </tr>
            </thead>
            <tbody>
              {alerts.length === 0 ? (
                <tr>
                  <td colSpan={5} style={{ textAlign: 'center', padding: '32px', color: 'var(--text-muted)' }}>
                    No anomalies recorded for this meter ✅
                  </td>
                </tr>
              ) : alerts.map(a => (
                <tr key={a.id} onClick={() => setSelectedAnomaly(a)}>
                  <td>
                    <span style={{
                      fontWeight: 700,
                      color: a.composite_score >= 0.85
                        ? 'var(--status-critical)'
                        : a.composite_score >= 0.70
                        ? 'var(--status-high)'
                        : 'var(--status-medium)',
                    }}>
                      {a.composite_score?.toFixed(3)}
                    </span>
                  </td>
                  <td style={{ textTransform: 'capitalize', color: 'var(--text-secondary)' }}>
                    {a.anomaly_type?.replace(/_/g, ' ')}
                  </td>
                  <td><SeverityBadge severity={a.severity} /></td>
                  <td><SeverityBadge severity={a.status} /></td>
                  <td style={{ color: 'var(--text-muted)', fontSize: 'var(--font-size-xs)' }}>
                    {new Date(a.detected_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {selectedAnomaly && (
        <AnomalyDetail anomaly={selectedAnomaly} onClose={() => setSelectedAnomaly(null)} />
      )}
    </div>
  );
}
