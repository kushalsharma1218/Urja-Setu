import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

export default function StatCard({ label, value, delta, deltaLabel, icon: Icon, color, accentColor, delay = 0 }) {
  const deltaType = delta > 0 ? 'up' : delta < 0 ? 'down' : 'neutral';
  const DeltaIcon = delta > 0 ? TrendingUp : delta < 0 ? TrendingDown : Minus;

  return (
    <div className="card stat-card" style={{ animationDelay: `${delay}ms` }}>
      <div className="stat-card__icon" style={accentColor ? {
        background: `${accentColor}20`,
        color: accentColor,
      } : {}}>
        {Icon && <Icon size={20} />}
      </div>
      <div className="stat-card__label">{label}</div>
      <div className="stat-card__value" style={color ? { color } : {}}>{value}</div>
      {delta !== undefined && (
        <div className={`stat-card__delta delta--${deltaType}`}>
          <DeltaIcon size={12} />
          <span>{Math.abs(delta)}% {deltaLabel || 'vs last month'}</span>
        </div>
      )}
    </div>
  );
}
