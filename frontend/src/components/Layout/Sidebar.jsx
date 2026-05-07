import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard, AlertTriangle, TrendingUp,
  MapPin, Zap, Activity
} from 'lucide-react';
import useLiveStream from '../../hooks/useLiveStream';

const NAV_ITEMS = [
  { to: '/dashboard',   label: 'Dashboard',   icon: LayoutDashboard },
  { to: '/anomalies',   label: 'Anomalies',   icon: AlertTriangle },
  { to: '/forecasting', label: 'Forecasting', icon: TrendingUp },
];

export default function Sidebar() {
  const { connected } = useLiveStream();

  return (
    <aside className="sidebar">
      {/* Logo */}
      <div className="sidebar__logo">
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '4px' }}>
          <div style={{
            width: 36, height: 36, borderRadius: '10px',
            background: 'linear-gradient(135deg, #06b6d4, #0ea5e9)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            flexShrink: 0,
          }}>
            <Zap size={20} color="#fff" />
          </div>
          <div>
            <div className="sidebar__logo-title">Urja-Setu</div>
            <div className="sidebar__logo-sub">Grid Intelligence</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="sidebar__nav">
        <div className="nav-section-label">Main Menu</div>
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
          >
            <Icon size={18} className="nav-item__icon" />
            {label}
          </NavLink>
        ))}

        <div className="nav-section-label" style={{ marginTop: '16px' }}>Grid</div>
        <NavLink to="/zones/1" className="nav-item">
          <MapPin size={18} className="nav-item__icon" />
          Zone Explorer
        </NavLink>
      </nav>

      {/* Footer */}
      <div className="sidebar__footer">
        <div className="live-indicator">
          <div className={`live-dot`} style={{
            background: connected ? 'var(--status-normal)' : 'var(--status-high)'
          }} />
          <Activity size={12} />
          <span>{connected ? 'Live stream active' : 'Reconnecting…'}</span>
        </div>
        <div style={{
          fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)',
          marginTop: '8px', paddingTop: '8px',
          borderTop: '1px solid var(--border-color)',
        }}>
          BESCOM · AI for Bharat 2026
        </div>
      </div>
    </aside>
  );
}
