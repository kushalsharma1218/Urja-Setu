import { Activity, AlertTriangle, Zap } from 'lucide-react';
import useLiveStream from '../../hooks/useLiveStream';

function timeAgo(ts) {
  const secs = Math.floor((Date.now() - new Date(ts)) / 1000);
  if (secs < 60) return `${secs}s ago`;
  return `${Math.floor(secs / 60)}m ago`;
}

export default function LiveFeed() {
  const { events, connected } = useLiveStream();

  return (
    <div className="card" style={{ padding: 'var(--space-md)' }}>
      <div className="card__title" style={{ justifyContent: 'space-between' }}>
        <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Activity size={14} /> Live Stream
        </span>
        <span style={{
          fontSize: 'var(--font-size-xs)',
          color: connected ? 'var(--status-normal)' : 'var(--status-high)',
          display: 'flex', alignItems: 'center', gap: '4px'
        }}>
          <span style={{
            width: 6, height: 6, borderRadius: '50%',
            background: connected ? 'var(--status-normal)' : 'var(--status-high)',
            display: 'inline-block',
            animation: connected ? 'pulse-dot 2s infinite' : 'none',
          }} />
          {connected ? 'LIVE' : 'RECONNECTING'}
        </span>
      </div>

      <div className="live-feed">
        {events.length === 0 ? (
          <div style={{ color: 'var(--text-muted)', fontSize: 'var(--font-size-xs)', textAlign: 'center', padding: 'var(--space-lg)' }}>
            Waiting for events…
          </div>
        ) : events.map((ev, i) => (
          <div
            key={i}
            className={`live-feed-item live-feed-item--${ev.is_anomaly ? 'anomaly' : 'normal'}`}
          >
            <div style={{ flexShrink: 0 }}>
              {ev.is_anomaly
                ? <AlertTriangle size={14} color="var(--status-critical)" />
                : <Zap size={14} color="var(--status-normal)" />
              }
            </div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{
                fontFamily: 'var(--font-mono)',
                color: ev.is_anomaly ? 'var(--status-critical)' : 'var(--text-primary)',
                overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                fontSize: 'var(--font-size-xs)',
              }}>
                {ev.meter_number}
              </div>
              <div style={{ color: 'var(--text-muted)', fontSize: '10px' }}>
                {ev.zone} · {ev.consumption_kwh} kWh
              </div>
            </div>
            <div style={{ flexShrink: 0, textAlign: 'right' }}>
              {ev.is_anomaly && (
                <div style={{ fontWeight: 700, fontSize: 'var(--font-size-xs)', color: 'var(--status-critical)' }}>
                  {ev.anomaly_score?.toFixed(2)}
                </div>
              )}
              <div style={{ color: 'var(--text-muted)', fontSize: '10px' }}>
                {timeAgo(ev.timestamp)}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
