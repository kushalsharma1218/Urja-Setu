function getScoreColor(score) {
  if (score >= 0.85) return 'var(--status-critical)';
  if (score >= 0.70) return 'var(--status-high)';
  if (score >= 0.55) return 'var(--status-medium)';
  return 'var(--status-normal)';
}

const MODELS = [
  { key: 'isolation_forest_score', label: 'Isolation Forest', color: '#06b6d4' },
  { key: 'lstm_ae_score',          label: 'LSTM Autoencoder',  color: '#8b5cf6' },
  { key: 'energy_balance_score',   label: 'Energy Balance',    color: '#f59e0b' },
];

export default function ScoreBreakdown({ composite, scores = {} }) {
  const compositeScore = composite ?? 0;
  const scoreColor = getScoreColor(compositeScore);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
      {/* Composite */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
          <span style={{ fontSize: 'var(--font-size-sm)', fontWeight: 600, color: 'var(--text-secondary)' }}>
            Composite Score
          </span>
          <span style={{ fontSize: 'var(--font-size-xl)', fontWeight: 800, color: scoreColor }}>
            {compositeScore.toFixed(3)}
          </span>
        </div>
        <div className="score-bar" style={{ height: '10px' }}>
          <div
            className="score-bar__fill"
            style={{
              width: `${compositeScore * 100}%`,
              background: `linear-gradient(90deg, #22c55e, ${scoreColor})`,
            }}
          />
        </div>
      </div>

      {/* Per-model */}
      {MODELS.map(({ key, label, color }) => {
        const val = scores[key] ?? 0;
        return (
          <div key={key}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '5px', alignItems: 'center' }}>
              <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <span style={{ width: 8, height: 8, borderRadius: '50%', background: color, display: 'inline-block' }} />
                {label}
              </span>
              <span style={{ fontSize: 'var(--font-size-sm)', fontWeight: 600, color, fontVariantNumeric: 'tabular-nums' }}>
                {val.toFixed(3)}
              </span>
            </div>
            <div className="score-bar">
              <div
                className="score-bar__fill"
                style={{ width: `${val * 100}%`, background: color }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
