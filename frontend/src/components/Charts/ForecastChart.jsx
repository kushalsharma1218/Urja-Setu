import {
  ComposedChart, Area, Line, XAxis, YAxis,
  Tooltip, ResponsiveContainer, CartesianGrid, Legend,
} from 'recharts';

const TOOLTIP_STYLE = {
  background:   'var(--bg-tertiary)',
  border:       '1px solid var(--border-color)',
  borderRadius: 'var(--radius-md)',
  color:        'var(--text-primary)',
  fontSize:     '12px',
};

export default function ForecastChart({ data = [], height = 320 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
        <defs>
          <linearGradient id="confGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%"  stopColor="var(--accent-primary)" stopOpacity={0.25} />
            <stop offset="95%" stopColor="var(--accent-primary)" stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="rgba(148,163,184,0.06)" strokeDasharray="4 4" />
        <XAxis
          dataKey="time"
          stroke="var(--text-muted)"
          tick={{ fontSize: 11, fill: 'var(--text-muted)' }}
          tickLine={false}
        />
        <YAxis
          stroke="var(--text-muted)"
          tick={{ fontSize: 11, fill: 'var(--text-muted)' }}
          tickLine={false}
          axisLine={false}
          unit=" kWh"
          width={70}
        />
        <Tooltip contentStyle={TOOLTIP_STYLE} labelStyle={{ color: 'var(--text-secondary)' }} />
        <Legend
          wrapperStyle={{ fontSize: '12px', color: 'var(--text-muted)' }}
          iconType="circle"
          iconSize={8}
        />

        {/* Confidence band */}
        <Area
          dataKey="upper"
          stroke="none"
          fill="url(#confGrad)"
          name="Confidence Band"
          legendType="none"
        />
        <Area
          dataKey="lower"
          stroke="none"
          fill="var(--bg-primary)"
          fillOpacity={1}
          legendType="none"
        />

        {/* Lines */}
        <Line
          dataKey="predicted_kwh"
          stroke="var(--accent-primary)"
          strokeWidth={2}
          dot={false}
          strokeDasharray="6 3"
          name="Predicted"
        />
        <Line
          dataKey="actual_kwh"
          stroke="var(--status-normal)"
          strokeWidth={2}
          dot={false}
          name="Actual"
        />
      </ComposedChart>
    </ResponsiveContainer>
  );
}
