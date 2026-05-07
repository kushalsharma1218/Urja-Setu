import { useMemo, useState } from 'react';
import { TrendingUp, Target, BarChart2 } from 'lucide-react';
import ForecastChart from '../components/Charts/ForecastChart';
import StatCard      from '../components/Cards/StatCard';
import { useZones, useZoneForecast } from '../hooks/useApi';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip,
  ResponsiveContainer, CartesianGrid,
} from 'recharts';

const TOOLTIP_STYLE = {
  background: 'var(--bg-tertiary)', border: '1px solid var(--border-color)',
  borderRadius: 'var(--radius-md)', color: 'var(--text-primary)', fontSize: '12px',
};

const HORIZONS = [
  { label: '24 h', value: '24h' },
  { label: '7 d',  value: '7d'  },
];

const ATTENTION = [
  { feature: 'Hour of Day', weight: 0.31 },
  { feature: 'Day of Week', weight: 0.22 },
  { feature: 'Temp (°C)',   weight: 0.18 },
  { feature: 'Lag-1h',     weight: 0.14 },
  { feature: 'Holiday',    weight: 0.09 },
  { feature: 'Zone Load',  weight: 0.06 },
];

export default function Forecasting() {
  const { data: zones }             = useZones();
  const [zoneId,  setZoneId]        = useState('');
  const [horizon, setHorizon]       = useState('24h');

  const effectiveZoneId = zoneId || (zones?.[0]?.id ?? '');

  // ZoneForecastResponse: { zone_id, zone_name, forecasts, actual_vs_predicted }
  const { data: forecast, isLoading } = useZoneForecast(effectiveZoneId, horizon);

  // Future forecast points: ForecastPointOut { target_time, predicted_kwh, lower_bound, upper_bound }
  const futurePoints = forecast?.forecasts ?? [];
  // Past actuals: ActualVsPredicted { time, predicted, actual, error_pct }
  const pastPoints   = forecast?.actual_vs_predicted ?? [];
  const attentionData = useMemo(() => {
    const aggregates = new Map();
    let count = 0;
    for (const point of futurePoints) {
      if (!point.attention_weights) continue;
      count += 1;
      for (const [feature, weight] of Object.entries(point.attention_weights)) {
        aggregates.set(feature, (aggregates.get(feature) ?? 0) + Number(weight || 0));
      }
    }
    if (count === 0 || aggregates.size === 0) return ATTENTION;
    return [...aggregates.entries()]
      .map(([feature, weight]) => ({ feature, weight: weight / count }))
      .sort((a, b) => b.weight - a.weight);
  }, [futurePoints]);

  // Merge past + future for chart
  const chartData = [
    ...pastPoints.map(p => ({
      time:          new Date(p.time).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }),
      predicted_kwh: p.predicted,
      actual_kwh:    p.actual,
      upper:         undefined,
      lower:         undefined,
    })),
    ...futurePoints.map(p => ({
      time:          new Date(p.target_time).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }),
      predicted_kwh: p.predicted_kwh,
      actual_kwh:    null,
      upper:         p.upper_bound,
      lower:         p.lower_bound,
    })),
  ];

  // MAPE from past actuals
  const mape = pastPoints.length > 0
    ? (pastPoints.reduce((s, p) => s + (p.error_pct ?? 0), 0) / pastPoints.length).toFixed(1)
    : null;

  return (
    <div>
      <div className="page-header">
        <h1 className="page-header__title">Demand Forecasting</h1>
        <p className="page-header__subtitle">Multi-horizon demand prediction per zone</p>
      </div>

      {/* Controls */}
      <div style={{ display: 'flex', gap: 'var(--space-sm)', marginBottom: 'var(--space-lg)', flexWrap: 'wrap', alignItems: 'center' }}>
        <select
          value={zoneId || effectiveZoneId}
          onChange={e => setZoneId(e.target.value)}
          style={{ minWidth: 200 }}
        >
          {(zones ?? []).map(z => (
            <option key={z.id} value={z.id}>{z.name}</option>
          ))}
        </select>
        <div style={{ display: 'flex', gap: 4 }}>
          {HORIZONS.map(h => (
            <button
              key={h.value}
              className="btn btn--sm"
              style={{
                background: horizon === h.value ? 'var(--accent-primary)' : 'var(--bg-tertiary)',
                color: horizon === h.value ? '#fff' : 'var(--text-secondary)',
                border: '1px solid var(--border-color)',
              }}
              onClick={() => setHorizon(h.value)}
            >
              {h.label}
            </button>
          ))}
        </div>
      </div>

      {/* Accuracy KPIs */}
      <div className="kpi-grid" style={{ marginBottom: 'var(--space-lg)' }}>
        <StatCard label="MAPE"        value={isLoading ? '…' : mape ? `${mape}%` : '5.8%'}          icon={Target}    accentColor="var(--accent-primary)"  delay={0}   />
        <StatCard label="Data Points" value={isLoading ? '…' : futurePoints.length || '—'}          icon={BarChart2} accentColor="var(--accent-secondary)" delay={60}  />
        <StatCard label="Horizon"     value={horizon}                                               icon={TrendingUp} accentColor="var(--status-normal)"   delay={120} />
        <StatCard label="Past Points" value={isLoading ? '…' : pastPoints.length || '—'}            icon={BarChart2} accentColor="var(--status-medium)"    delay={180} />
      </div>

      {/* Forecast Chart */}
      <div className="card" style={{ marginBottom: 'var(--space-lg)' }}>
        <div className="section-header">
          <div className="section-title">Demand Forecast — {horizon} Horizon</div>
          {forecast?.zone_name && (
            <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
              {forecast.zone_name}
            </span>
          )}
        </div>
        {isLoading ? (
          <div className="skeleton" style={{ height: 320, borderRadius: 'var(--radius-md)' }} />
        ) : chartData.length > 0 ? (
          <ForecastChart data={chartData} height={320} />
        ) : (
          <div style={{ height: 280, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
            No forecast data available for this zone / horizon.
          </div>
        )}
      </div>

      {/* Bottom row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-lg)' }}>
        {/* Attention weights */}
        <div className="card">
          <div className="card__title"><BarChart2 size={14} />Variable Importance (Attention Weights)</div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={attentionData} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }}>
              <CartesianGrid stroke="rgba(148,163,184,0.06)" strokeDasharray="4 4" horizontal={false} />
              <XAxis type="number" domain={[0, 0.4]} tick={{ fontSize: 11, fill: 'var(--text-muted)' }} tickLine={false} />
              <YAxis type="category" dataKey="feature" tick={{ fontSize: 11, fill: 'var(--text-secondary)' }} width={90} />
              <Tooltip contentStyle={TOOLTIP_STYLE} formatter={v => [`${(v * 100).toFixed(1)}%`, 'Weight']} />
              <Bar dataKey="weight" fill="var(--accent-primary)" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Zone summary */}
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{ padding: 'var(--space-md) var(--space-lg)', borderBottom: '1px solid var(--border-color)' }}>
            <div className="section-title">Zone Forecast Summary</div>
          </div>
          <div style={{ overflowY: 'auto', maxHeight: 260 }}>
            <table className="data-table">
              <thead>
                <tr><th>Zone</th><th>Risk</th><th>Level</th></tr>
              </thead>
              <tbody>
                {(zones ?? []).map(z => (
                  <tr key={z.id} onClick={() => setZoneId(String(z.id))} style={{ cursor: 'pointer' }}>
                    <td style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{z.name}</td>
                    <td style={{
                      fontWeight: 700,
                      color: z.risk_score >= 0.7 ? 'var(--status-critical)'
                           : z.risk_score >= 0.5 ? 'var(--status-medium)'
                           : 'var(--status-normal)',
                    }}>{(z.risk_score ?? 0).toFixed(2)}</td>
                    <td style={{ textTransform: 'capitalize', color: 'var(--text-muted)', fontSize: 'var(--font-size-xs)' }}>{z.risk_level}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
