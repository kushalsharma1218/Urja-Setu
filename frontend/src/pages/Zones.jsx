import { useNavigate } from 'react-router-dom';
import { MapPin, AlertTriangle, Activity } from 'lucide-react';
import { useZoneRiskMap, useZones } from '../hooks/useApi';
import SeverityBadge from '../components/Cards/SeverityBadge';
import BengaluruMap from '../components/Map/BengaluruMap';

export default function Zones() {
  const navigate = useNavigate();
  const { data: zoneRisk, isLoading } = useZoneRiskMap();
  const { data: zones } = useZones();
  const riskMap = new Map((zoneRisk?.zones ?? []).map((zone) => [zone.id, zone]));
  const rows = (zones ?? []).map((zone) => ({
    ...zone,
    active_alerts: riskMap.get(zone.id)?.active_alerts ?? 0,
    total_meters: riskMap.get(zone.id)?.total_meters ?? 0,
    load_pct: riskMap.get(zone.id)?.load_pct ?? 0,
  }));

  return (
    <div>
      <div className="page-header">
        <h1 className="page-header__title">Zone Explorer</h1>
        <p className="page-header__subtitle">Browse Bengaluru feeder zones, risk posture, and drill down into hotspots.</p>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden', marginBottom: 'var(--space-lg)' }}>
        <div style={{ padding: 'var(--space-md) var(--space-lg)', borderBottom: '1px solid var(--border-color)' }}>
          <div className="section-title">Risk Map</div>
        </div>
        <BengaluruMap zones={zoneRisk?.zones ?? []} onZoneClick={(zone) => navigate(`/zones/${zone.id}`)} />
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: 'var(--space-md) var(--space-lg)', borderBottom: '1px solid var(--border-color)' }}>
          <div className="section-title">Zone Summary</div>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Zone</th>
                <th>Risk</th>
                <th>Level</th>
                <th>Alerts</th>
                <th>Meters</th>
                <th>Load</th>
              </tr>
            </thead>
            <tbody>
              {isLoading ? (
                <tr>
                  <td colSpan={6} style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)' }}>Loading zones…</td>
                </tr>
              ) : rows.map((zone) => (
                <tr key={zone.id} onClick={() => navigate(`/zones/${zone.id}`)}>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <MapPin size={14} color="var(--accent-primary)" />
                      <span style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{zone.name}</span>
                    </div>
                  </td>
                  <td style={{ fontWeight: 700 }}>{Number(zone.risk_score ?? 0).toFixed(2)}</td>
                  <td><SeverityBadge severity={zone.risk_level} /></td>
                  <td>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                      <AlertTriangle size={12} />
                      {zone.active_alerts}
                    </span>
                  </td>
                  <td>
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                      <Activity size={12} />
                      {zone.total_meters}
                    </span>
                  </td>
                  <td>{Number(zone.load_pct ?? 0).toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
