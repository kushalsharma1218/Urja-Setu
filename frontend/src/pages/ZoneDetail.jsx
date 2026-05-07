import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, MapPin, AlertTriangle, Activity } from 'lucide-react';
import { useState } from 'react';
import { useZone, useAnomalies, useZoneForecast } from '../hooks/useApi';
import SeverityBadge from '../components/Cards/SeverityBadge';
import ForecastChart from '../components/Charts/ForecastChart';
import StatCard      from '../components/Cards/StatCard';
import AnomalyDetail from '../components/Anomalies/AnomalyDetail';

export default function ZoneDetail() {
  const { zoneId } = useParams();
  const navigate   = useNavigate();
  const [selected, setSelected] = useState(null);

  const { data: zone,     isLoading: zLoading } = useZone(zoneId);
  const { data: forecast, isLoading: fLoading } = useZoneForecast(zoneId, '24h');
  const { data: alertsData }                    = useAnomalies({ zone_id: zoneId, status: 'open' });

  const alerts    = alertsData?.alerts ?? alertsData ?? [];
  const detailForecast = zone?.forecast_points ?? [];
  const chartData = (detailForecast.length > 0 ? detailForecast : forecast?.forecasts ?? []).map(p => ({
    time:          new Date(p.target_time).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }),
    predicted_kwh: p.predicted_kwh,
    actual_kwh:    p.actual_kwh ?? null,
    upper:         p.upper_bound,
    lower:         p.lower_bound,
  }));

  const riskScore = zone?.risk_score ?? 0;
  const riskLabel = riskScore >= 0.8 ? 'critical' : riskScore >= 0.6 ? 'high' : riskScore >= 0.4 ? 'medium' : 'normal';

  if (zLoading) {
    return (
      <div>
        <div className="skeleton" style={{ height: 40, width: 300, marginBottom: 24 }} />
        <div className="kpi-grid">
          {[1,2,3,4].map(i => <div key={i} className="card skeleton" style={{ height: 120 }} />)}
        </div>
      </div>
    );
  }

  if (!zone) {
    return (
      <div style={{ textAlign: 'center', padding: '80px', color: 'var(--text-muted)' }}>
        Zone not found.
        <br />
        <button className="btn btn--secondary" style={{ marginTop: 16 }} onClick={() => navigate('/')}>
          Back to Dashboard
        </button>
      </div>
    );
  }

  return (
    <div>
      <button className="btn btn--secondary btn--sm" onClick={() => navigate(-1)} style={{ marginBottom: 'var(--space-md)' }}>
        <ArrowLeft size={14} /> Back
      </button>

      <div className="page-header" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-md)' }}>
        <div style={{
          width: 48, height: 48, borderRadius: 'var(--radius-md)',
          background: 'var(--accent-glow)', display: 'flex',
          alignItems: 'center', justifyContent: 'center', color: 'var(--accent-primary)',
          flexShrink: 0,
        }}>
          <MapPin size={24} />
        </div>
        <div>
          <h1 className="page-header__title">{zone.name}</h1>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4 }}>
            <SeverityBadge severity={riskLabel} />
            <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
              Risk Score: {riskScore.toFixed(3)}
            </span>
          </div>
        </div>
      </div>

      {/* KPIs */}
      <div className="kpi-grid" style={{ marginBottom: 'var(--space-lg)' }}>
        <StatCard label="Total Meters"   value={(zone.total_meters ?? 0).toLocaleString('en-IN')} icon={Activity}      accentColor="var(--accent-primary)"  delay={0}   />
        <StatCard label="Active Alerts"  value={zone.active_alerts ?? 0}                          icon={AlertTriangle}  accentColor="var(--status-critical)" delay={60}  />
        <StatCard label="Risk Score"     value={riskScore.toFixed(3)}                           icon={MapPin}         accentColor="var(--status-high)"     delay={120} />
        <StatCard label="Transformers"   value={zone.transformer_count ?? '—'}                  icon={Activity}       accentColor="var(--status-normal)"   delay={180} />
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: 'var(--space-lg)', marginBottom: 'var(--space-lg)' }}>
        <div className="card">
          <div className="section-title" style={{ marginBottom: 'var(--space-md)' }}>24-Hour Demand Forecast</div>
          {fLoading ? (
            <div className="skeleton" style={{ height: 240, borderRadius: 'var(--radius-md)' }} />
          ) : chartData.length > 0 ? (
            <ForecastChart data={chartData} height={240} />
          ) : (
            <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
              No forecast data available.
            </div>
          )}
        </div>

        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{ padding: 'var(--space-md) var(--space-lg)', borderBottom: '1px solid var(--border-color)' }}>
            <div className="section-title">Transformers</div>
          </div>
          <div style={{ overflowY: 'auto', maxHeight: 280 }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th><th>Load</th><th>Meters</th><th>Alerts</th>
                </tr>
              </thead>
              <tbody>
                {(zone.transformers ?? []).map((t) => (
                  <tr key={t.id}>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--font-size-xs)', color: 'var(--accent-primary)' }}>{t.code}</td>
                    <td>{Number(t.current_load_pct).toFixed(1)}%</td>
                    <td>{t.meter_count}</td>
                    <td>{t.active_alerts}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Open Alerts */}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: 'var(--space-md) var(--space-lg)', borderBottom: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div className="section-title">Open Alerts</div>
          <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>{alerts.length} total</span>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Meter</th><th>Type</th><th>Score</th><th>Severity</th><th>Detected</th>
              </tr>
            </thead>
            <tbody>
              {alerts.length === 0 ? (
                <tr>
                  <td colSpan={5} style={{ textAlign: 'center', padding: '32px', color: 'var(--text-muted)' }}>
                    No open alerts in this zone ✅
                  </td>
                </tr>
              ) : alerts.map(a => (
                <tr key={a.id} onClick={() => setSelected(a)}>
                  <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-primary)', fontSize: 'var(--font-size-xs)' }}>{a.meter_number}</td>
                  <td style={{ textTransform: 'capitalize', color: 'var(--text-secondary)' }}>{a.anomaly_type?.replace(/_/g, ' ')}</td>
                  <td style={{ fontWeight: 700, color: a.composite_score >= 0.8 ? 'var(--status-critical)' : 'var(--status-high)' }}>{a.composite_score?.toFixed(3)}</td>
                  <td><SeverityBadge severity={a.severity} /></td>
                  <td style={{ color: 'var(--text-muted)', fontSize: 'var(--font-size-xs)' }}>
                    {new Date(a.detected_at).toLocaleString('en-IN', { dateStyle: 'short', timeStyle: 'short' })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {selected && <AnomalyDetail anomaly={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}
