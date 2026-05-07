import { useNavigate } from 'react-router-dom';
import { Activity, AlertTriangle, TrendingUp, IndianRupee, RefreshCw } from 'lucide-react';
import StatCard      from '../components/Cards/StatCard';
import BengaluruMap  from '../components/Map/BengaluruMap';
import ForecastChart from '../components/Charts/ForecastChart';
import LiveFeed      from '../components/Live/LiveFeed';
import SeverityBadge from '../components/Cards/SeverityBadge';
import { useDashboardSummary, useZoneRiskMap, useAllZoneForecasts, useAnomalies } from '../hooks/useApi';

export default function Dashboard() {
  const { data: summary, isLoading: sumLoading, refetch } = useDashboardSummary();
  const { data: zoneRisk, isLoading: mapLoading }         = useZoneRiskMap();
  const { data: allForecasts }                            = useAllZoneForecasts();
  const { data: alertsData }                              = useAnomalies({ status: 'open', limit: 6 });

  const navigate = useNavigate();

  // Zone risk map data — response is { zones: ZoneRiskItem[] }
  const zones = zoneRisk?.zones ?? [];

  // Recent alerts for the sidebar card
  const recentAlerts = alertsData?.alerts ?? [];

  // Build forecast chart from first zone's points
  const forecastChartData = (() => {
    const snap = allForecasts?.[0];
    if (!snap?.points?.length) return [];
    return snap.points.map(p => ({
      time:          new Date(p.time).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }),
      predicted_kwh: p.predicted_kwh,
      actual_kwh:    null,          // future points have no actual
      upper:         p.upper_bound,
      lower:         p.lower_bound,
    }));
  })();

  // Flat summary fields (no kpis wrapper)
  const estLossLakhs = summary?.estimated_loss_lakhs ?? 0;
  const estLossDisplay = estLossLakhs >= 100
    ? `₹${(estLossLakhs / 100).toFixed(2)} Cr`
    : `₹${estLossLakhs.toFixed(1)} L`;

  return (
    <div>
      {/* Header */}
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h1 className="page-header__title">Grid Intelligence Dashboard</h1>
          <p className="page-header__subtitle">BESCOM smart meter overview · Bengaluru, Karnataka</p>
        </div>
        <button className="btn btn--secondary btn--sm" onClick={() => refetch()} style={{ marginTop: 4 }}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {/* KPI Cards */}
      <div className="kpi-grid">
        <StatCard
          label="Active Meters"
          value={sumLoading ? '…' : (summary?.total_meters ?? 0).toLocaleString('en-IN')}
          icon={Activity}
          delta={2.1}
          deltaLabel="vs last month"
          accentColor="var(--accent-primary)"
          delay={0}
        />
        <StatCard
          label="Active Alerts"
          value={sumLoading ? '…' : summary?.active_alerts ?? 0}
          icon={AlertTriangle}
          delta={summary?.active_alerts > 40 ? 8.3 : -4.2}
          deltaLabel="this week"
          accentColor="var(--status-critical)"
          color={(summary?.active_alerts ?? 0) > 40 ? 'var(--status-critical)' : undefined}
          delay={80}
        />
        <StatCard
          label="Est. Revenue Loss"
          value={sumLoading ? '…' : estLossDisplay}
          icon={IndianRupee}
          delta={12.5}
          deltaLabel="this quarter"
          accentColor="var(--status-medium)"
          color="var(--status-medium)"
          delay={160}
        />
        <StatCard
          label="Forecast Accuracy"
          value={sumLoading ? '…' : `${(summary?.forecast_accuracy_pct ?? 94.2).toFixed(1)}%`}
          icon={TrendingUp}
          delta={-1.1}
          deltaLabel="MAPE change"
          accentColor="var(--status-normal)"
          color="var(--status-normal)"
          delay={240}
        />
      </div>

      {/* Main grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: 'var(--space-lg)', marginBottom: 'var(--space-lg)' }}>

        {/* Map */}
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{ padding: 'var(--space-md) var(--space-lg)', borderBottom: '1px solid var(--border-color)' }}>
            <div className="section-title">Bengaluru Zone Risk Heatmap</div>
            <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginTop: 2 }}>
              {zones.length} zones · Click a zone to drill down
            </div>
          </div>
          {mapLoading ? (
            <div className="skeleton" style={{ height: 480 }} />
          ) : (
            <BengaluruMap zones={zones} onZoneClick={z => navigate(`/zones/${z.id}`)} />
          )}
        </div>

        {/* Right column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-lg)' }}>
          {/* Critical Alerts */}
          <div className="card" style={{ padding: 'var(--space-md)' }}>
            <div className="section-header">
              <div className="card__title" style={{ marginBottom: 0 }}>
                <AlertTriangle size={14} /> Critical Alerts
              </div>
              <button className="btn btn--sm btn--secondary" onClick={() => navigate('/anomalies')}>
                View all
              </button>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-sm)', marginTop: 'var(--space-sm)' }}>
              {recentAlerts.length === 0 ? (
                <div style={{ color: 'var(--text-muted)', fontSize: 'var(--font-size-xs)', textAlign: 'center', padding: 'var(--space-md)' }}>
                  {sumLoading ? 'Loading…' : 'No active alerts'}
                </div>
              ) : recentAlerts.map(alert => (
                <div
                  key={alert.id}
                  onClick={() => navigate('/anomalies')}
                  style={{
                    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                    padding: '10px var(--space-md)', borderRadius: 'var(--radius-md)',
                    background: 'var(--bg-tertiary)', cursor: 'pointer',
                    transition: 'background var(--transition-fast)',
                  }}
                  onMouseEnter={e => e.currentTarget.style.background = 'rgba(6,182,212,0.08)'}
                  onMouseLeave={e => e.currentTarget.style.background = 'var(--bg-tertiary)'}
                  className={alert.severity === 'critical' ? 'alert-card--critical' : ''}
                >
                  <div>
                    <div style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--font-size-xs)', color: 'var(--accent-primary)' }}>
                      {alert.meter_number}
                    </div>
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: 2 }}>
                      {alert.zone_name} · {alert.anomaly_type?.replace(/_/g, ' ')}
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <SeverityBadge severity={alert.severity} />
                    <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginTop: 3 }}>
                      {alert.composite_score?.toFixed(2)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Live Feed */}
          <LiveFeed />
        </div>
      </div>

      {/* Forecast Strip */}
      {forecastChartData.length > 0 && (
        <div className="card">
          <div className="section-header">
            <div className="section-title">Demand Forecast — Next 24 Hours</div>
            <button className="btn btn--sm btn--secondary" onClick={() => navigate('/forecasting')}>
              Full forecast
            </button>
          </div>
          <ForecastChart data={forecastChartData} height={240} />
        </div>
      )}
    </div>
  );
}
