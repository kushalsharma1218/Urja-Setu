export default function SeverityBadge({ severity }) {
  const s = (severity || '').toLowerCase();
  const classMap = {
    critical: 'badge--critical',
    high:     'badge--high',
    medium:   'badge--medium',
    low:      'badge--normal',
    normal:   'badge--normal',
    watch:    'badge--medium',
    resolved: 'badge--info',
    open:     'badge--critical',
    review:   'badge--medium',
    investigating: 'badge--high',
    false_positive: 'badge--normal',
  };
  return (
    <span className={`badge ${classMap[s] || 'badge--info'}`}>
      {severity}
    </span>
  );
}
