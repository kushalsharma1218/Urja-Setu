export default function SeverityBadge({ severity }) {
  const s = (severity || '').toLowerCase();
  const classMap = {
    critical: 'badge--critical',
    high:     'badge--high',
    medium:   'badge--medium',
    low:      'badge--normal',
    normal:   'badge--normal',
    resolved: 'badge--info',
    open:     'badge--critical',
    review:   'badge--medium',
  };
  return (
    <span className={`badge ${classMap[s] || 'badge--info'}`}>
      {severity}
    </span>
  );
}
