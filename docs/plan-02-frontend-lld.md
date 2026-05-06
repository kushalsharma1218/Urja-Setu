# Plan 02: Frontend Low-Level Design (LLD)
## React + Vite + Deck.gl + Recharts

---

## 1. DESIGN SYSTEM

### 1.1 Color Palette (Dark Theme — Premium Look)

```css
/* frontend/src/index.css — Design Tokens */
:root {
  /* Base */
  --bg-primary: #0a0f1e;          /* Deep navy */
  --bg-secondary: #111827;        /* Card backgrounds */
  --bg-tertiary: #1a2235;         /* Elevated surfaces */
  --bg-glass: rgba(17, 24, 39, 0.7);
  
  /* Text */
  --text-primary: #f1f5f9;
  --text-secondary: #94a3b8;
  --text-muted: #64748b;
  
  /* Accent — Cyan/Teal energy theme */
  --accent-primary: #06b6d4;      /* Cyan-500 */
  --accent-secondary: #0ea5e9;    /* Sky-500 */
  --accent-glow: rgba(6, 182, 212, 0.15);
  
  /* Status */
  --status-critical: #ef4444;
  --status-high: #f97316;
  --status-medium: #eab308;
  --status-normal: #22c55e;
  
  /* Risk heatmap gradient */
  --risk-low: #22c55e;
  --risk-medium: #eab308;
  --risk-high: #f97316;
  --risk-critical: #ef4444;
  
  /* Borders & Shadows */
  --border-color: rgba(148, 163, 184, 0.1);
  --shadow-card: 0 4px 20px rgba(0, 0, 0, 0.3);
  --shadow-glow: 0 0 20px var(--accent-glow);
  
  /* Spacing */
  --space-xs: 4px;
  --space-sm: 8px;
  --space-md: 16px;
  --space-lg: 24px;
  --space-xl: 32px;
  --space-2xl: 48px;
  
  /* Typography */
  --font-family: 'Inter', -apple-system, sans-serif;
  --font-mono: 'JetBrains Mono', monospace;
  --font-size-xs: 0.75rem;
  --font-size-sm: 0.875rem;
  --font-size-base: 1rem;
  --font-size-lg: 1.125rem;
  --font-size-xl: 1.25rem;
  --font-size-2xl: 1.5rem;
  --font-size-3xl: 2rem;
  
  /* Border Radius */
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 16px;
  --radius-full: 9999px;
  
  /* Transitions */
  --transition-fast: 150ms ease;
  --transition-normal: 250ms ease;
  --transition-slow: 400ms cubic-bezier(0.4, 0, 0.2, 1);
}
```

### 1.2 Global Styles

```css
/* Reset + Base */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: var(--font-family);
  background: var(--bg-primary);
  color: var(--text-primary);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

/* Card Component */
.card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  box-shadow: var(--shadow-card);
  transition: transform var(--transition-normal), box-shadow var(--transition-normal);
}
.card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-glow);
}

/* Glassmorphism variant */
.card-glass {
  background: var(--bg-glass);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

/* Stat Card */
.stat-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}
.stat-card__label { color: var(--text-secondary); font-size: var(--font-size-sm); }
.stat-card__value { font-size: var(--font-size-3xl); font-weight: 700; }
.stat-card__delta { font-size: var(--font-size-sm); }
.stat-card__delta--up { color: var(--status-critical); }
.stat-card__delta--down { color: var(--status-normal); }

/* Severity Badge */
.badge { padding: 2px 10px; border-radius: var(--radius-full); font-size: var(--font-size-xs); font-weight: 600; text-transform: uppercase; }
.badge--critical { background: rgba(239,68,68,0.15); color: var(--status-critical); }
.badge--high { background: rgba(249,115,22,0.15); color: var(--status-high); }
.badge--medium { background: rgba(234,179,8,0.15); color: var(--status-medium); }
.badge--normal { background: rgba(34,197,94,0.15); color: var(--status-normal); }
```

### 1.3 Typography (Google Fonts)

```html
<!-- In index.html <head> -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
```

---

## 2. COMPONENT HIERARCHY

```
App
├── Layout
│   ├── Sidebar (navigation)
│   └── Header (search + notifications bell)
│
├── Pages (React Router)
│   ├── /dashboard → Dashboard
│   │   ├── KPIRow (4× StatCard)
│   │   ├── BengaluruMap (Deck.gl HexagonLayer)
│   │   ├── RecentAlerts (AlertCard list)
│   │   └── ForecastMiniChart (Recharts AreaChart)
│   │
│   ├── /forecasting → Forecasting
│   │   ├── ZoneSelector (dropdown)
│   │   ├── ForecastChart (Recharts ComposedChart: area + line)
│   │   ├── AttentionWeights (bar chart of variable importance)
│   │   └── AccuracyMetrics (MAPE, RMSE cards)
│   │
│   ├── /anomalies → Anomalies
│   │   ├── FilterBar (severity, status, zone dropdowns)
│   │   ├── AnomalyTable (sortable, paginated)
│   │   └── AnomalyDetail (slide-out panel)
│   │       ├── ScoreBreakdown (3-model scores)
│   │       ├── MeterTimeSeries (actual vs peer avg)
│   │       ├── ExplanationPanel (human-readable reasons)
│   │       └── ActionButtons (generate brief, mark resolved)
│   │
│   ├── /zones/:id → ZoneDetail
│   │   ├── ZoneHeader (name, risk badge, stats)
│   │   ├── TransformerList (table with load %)
│   │   ├── ZoneForecastChart
│   │   └── ZoneAlertList
│   │
│   └── /meters/:id → MeterDetail
│       ├── MeterHeader (number, type, transformer)
│       ├── ConsumptionChart (15-min data + peer comparison)
│       ├── AnomalyHistory (timeline)
│       └── RevenueLossCard
```

---

## 3. PAGE DESIGNS (Wireframes)

### 3.1 Dashboard Page — The "Wow" Page

```
┌─────────────────────────────────────────────────────────────────┐
│  [SIDEBAR]  │              URJA-SETU DASHBOARD                  │
│             │                                                    │
│  📊 Dashboard│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐│
│  📈 Forecast │  │  1,000  │ │   47    │ │  ₹1.42  │ │  94.2%  ││
│  🔴 Anomalies│  │ Meters  │ │ Active  │ │  Cr Est │ │ Forecast││
│  🗺 Zones    │  │ Active  │ │ Alerts  │ │  Loss   │ │ Accuracy││
│             │  └─────────┘ └─────────┘ └─────────┘ └─────────┘│
│             │                                                    │
│             │  ┌─────────────────────┐ ┌──────────────────────┐ │
│             │  │                     │ │  RECENT ALERTS       │ │
│             │  │   BENGALURU MAP     │ │                      │ │
│             │  │   (Deck.gl Heatmap) │ │  🔴 BLR-KRM-001234  │ │
│             │  │                     │ │     Score: 0.91      │ │
│             │  │   Zone risk colors: │ │     Bypass suspected │ │
│             │  │   🟢🟡🟠🔴          │ │                      │ │
│             │  │                     │ │  🟠 BLR-HSR-005678  │ │
│             │  │   Click zone →      │ │     Score: 0.78      │ │
│             │  │   drill down        │ │     Load mismatch    │ │
│             │  └─────────────────────┘ └──────────────────────┘ │
│             │                                                    │
│             │  ┌────────────────────────────────────────────────┐│
│             │  │  DEMAND FORECAST (Next 24h)                   ││
│             │  │  ───── Predicted  ─ ─ ─ Actual  ░░ Confidence ││
│             │  │  📈 Area chart with bands                      ││
│             │  └────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Anomalies Page

```
┌─────────────────────────────────────────────────────────────────┐
│  ANOMALY DETECTION                                               │
│                                                                   │
│  [Severity ▾] [Status ▾] [Zone ▾]  [Search meter...]           │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │ METER         │ ZONE      │ SCORE │ TYPE    │ STATUS │ TIME │ │
│  │───────────────│───────────│───────│─────────│────────│──────│ │
│  │ BLR-KRM-001  │ Koramangala│ 0.91 │ bypass  │ 🔴 open│ 2h  │ │
│  │ BLR-HSR-056  │ HSR Layout│ 0.78 │ tamper  │ 🟡 rev │ 5h  │ │
│  │ BLR-BTM-123  │ BTM Layout│ 0.72 │ drift   │ 🔴 open│ 1d  │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  Click row → Slide-out detail panel:                             │
│  ┌──────────────────────────────────┐                            │
│  │  ANOMALY DETAIL: BLR-KRM-001    │                            │
│  │                                   │                            │
│  │  Composite Score: ████████░ 0.91  │                            │
│  │  ├─ IF:     ████████ 0.88        │                            │
│  │  ├─ LSTM:   █████████ 0.92       │                            │
│  │  └─ E.Bal:  █████████░ 0.94      │                            │
│  │                                   │                            │
│  │  📊 [Consumption vs Peer Chart]  │                            │
│  │                                   │                            │
│  │  WHY FLAGGED:                    │                            │
│  │  • 67% below peer group avg     │                            │
│  │  • Pattern diverges since Jan 15 │                            │
│  │  • T-4521: 18.3% energy gap     │                            │
│  │                                   │                            │
│  │  [Generate Brief] [Mark Resolved]│                            │
│  └──────────────────────────────────┘                            │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4. KEY COMPONENT IMPLEMENTATIONS

### 4.1 Bengaluru Heatmap (Deck.gl)

```jsx
// frontend/src/components/Map/BengaluruMap.jsx

import { DeckGL } from '@deck.gl/react';
import { HexagonLayer } from '@deck.gl/aggregation-layers';
import { Map } from 'react-map-gl/maplibre';

const BENGALURU_CENTER = { latitude: 12.9716, longitude: 77.5946 };

const RISK_COLOR_RANGE = [
  [34, 197, 94],    // green — normal
  [234, 179, 8],    // yellow — watch
  [249, 115, 22],   // orange — high
  [239, 68, 68],    // red — critical
];

export default function BengaluruMap({ zoneData, onZoneClick }) {
  const layers = [
    new HexagonLayer({
      id: 'zone-risk-heatmap',
      data: zoneData,                // [{lat, lng, risk_score, alerts}, ...]
      getPosition: d => [d.lng, d.lat],
      getElevationWeight: d => d.risk_score,
      getColorWeight: d => d.risk_score,
      colorRange: RISK_COLOR_RANGE,
      elevationScale: 500,
      radius: 800,                   // 800m hexagons
      extruded: true,                // 3D effect
      pickable: true,
      opacity: 0.8,
      onClick: (info) => onZoneClick(info.object),
    }),
  ];

  return (
    <div className="map-container" style={{ height: '500px', borderRadius: 'var(--radius-lg)', overflow: 'hidden' }}>
      <DeckGL
        initialViewState={{
          ...BENGALURU_CENTER,
          zoom: 11,
          pitch: 45,
          bearing: 0,
        }}
        controller={true}
        layers={layers}
      >
        <Map
          mapStyle="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"
        />
      </DeckGL>
    </div>
  );
}
```

> [!TIP]
> We use **MapLibre GL** (free, open-source) instead of Mapbox to avoid API key requirements in the demo.

### 4.2 Forecast Chart (Recharts)

```jsx
// frontend/src/components/Charts/ForecastChart.jsx

import { ComposedChart, Area, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

export default function ForecastChart({ data }) {
  // data: [{ time, predicted, actual, lower, upper }]
  return (
    <div className="card">
      <h3 style={{ marginBottom: 'var(--space-md)' }}>24-Hour Demand Forecast</h3>
      <ResponsiveContainer width="100%" height={350}>
        <ComposedChart data={data}>
          {/* Confidence band */}
          <Area
            dataKey="upper"
            stroke="none"
            fill="var(--accent-primary)"
            fillOpacity={0.1}
          />
          <Area
            dataKey="lower"
            stroke="none"
            fill="var(--bg-primary)"
            fillOpacity={1}
          />
          
          {/* Predicted line */}
          <Line
            dataKey="predicted"
            stroke="var(--accent-primary)"
            strokeWidth={2}
            dot={false}
            strokeDasharray="8 4"
            name="Predicted"
          />
          
          {/* Actual line */}
          <Line
            dataKey="actual"
            stroke="var(--status-normal)"
            strokeWidth={2}
            dot={false}
            name="Actual"
          />
          
          <XAxis dataKey="time" stroke="var(--text-muted)" tick={{ fontSize: 12 }} />
          <YAxis stroke="var(--text-muted)" tick={{ fontSize: 12 }} unit=" kWh" />
          <Tooltip
            contentStyle={{
              background: 'var(--bg-tertiary)',
              border: '1px solid var(--border-color)',
              borderRadius: 'var(--radius-md)',
              color: 'var(--text-primary)',
            }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
```

### 4.3 Anomaly Score Breakdown

```jsx
// frontend/src/components/Cards/ScoreBreakdown.jsx

export default function ScoreBreakdown({ scores }) {
  const models = [
    { name: 'Isolation Forest', key: 'isolation_forest', color: '#06b6d4' },
    { name: 'LSTM Autoencoder', key: 'lstm_ae', color: '#8b5cf6' },
    { name: 'Energy Balance', key: 'energy_balance', color: '#f59e0b' },
  ];

  return (
    <div className="score-breakdown">
      <div className="composite-score">
        <span className="label">Composite Score</span>
        <span className="value" style={{ color: getScoreColor(scores.composite) }}>
          {scores.composite.toFixed(2)}
        </span>
        <div className="score-bar">
          <div
            className="score-bar__fill"
            style={{
              width: `${scores.composite * 100}%`,
              background: `linear-gradient(90deg, var(--status-normal), ${getScoreColor(scores.composite)})`,
            }}
          />
        </div>
      </div>
      
      {models.map(m => (
        <div key={m.key} className="model-score">
          <span className="model-name">{m.name}</span>
          <div className="score-bar" style={{ '--bar-color': m.color }}>
            <div
              className="score-bar__fill"
              style={{ width: `${scores[m.key] * 100}%`, background: m.color }}
            />
          </div>
          <span className="score-value">{scores[m.key]?.toFixed(2)}</span>
        </div>
      ))}
    </div>
  );
}

function getScoreColor(score) {
  if (score >= 0.85) return 'var(--status-critical)';
  if (score >= 0.70) return 'var(--status-high)';
  if (score >= 0.60) return 'var(--status-medium)';
  return 'var(--status-normal)';
}
```

---

## 5. API INTEGRATION LAYER

### 5.1 API Client

```javascript
// frontend/src/utils/api.js
import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

// Request/response interceptors for error handling
api.interceptors.response.use(
  (res) => res.data,
  (err) => {
    console.error('API Error:', err.response?.data || err.message);
    throw err;
  }
);

export default api;
```

### 5.2 React Query Hooks

```javascript
// frontend/src/hooks/useApi.js
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../utils/api';

// Dashboard
export function useDashboardSummary() {
  return useQuery({
    queryKey: ['dashboard', 'summary'],
    queryFn: () => api.get('/dashboard/summary'),
    refetchInterval: 30000, // Auto-refresh every 30s
  });
}

export function useZoneRiskMap() {
  return useQuery({
    queryKey: ['dashboard', 'zone-risk-map'],
    queryFn: () => api.get('/dashboard/zone-risk-map'),
    refetchInterval: 60000,
  });
}

// Anomalies
export function useAnomalies(filters) {
  return useQuery({
    queryKey: ['anomalies', filters],
    queryFn: () => api.get('/anomalies', { params: filters }),
  });
}

// Forecasts
export function useZoneForecast(zoneId, horizon = '24h') {
  return useQuery({
    queryKey: ['forecast', zoneId, horizon],
    queryFn: () => api.get(`/forecasts/zone/${zoneId}`, { params: { horizon } }),
    enabled: !!zoneId,
  });
}

// Mutations
export function useUpdateAlertStatus() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ alertId, data }) => api.patch(`/anomalies/${alertId}/feedback`, data),
    onSuccess: () => queryClient.invalidateQueries(['anomalies']),
  });
}

export function useGenerateBrief() {
  return useMutation({
    mutationFn: (alertId) => api.post(`/anomalies/${alertId}/generate-brief`),
  });
}
```

---

## 6. ROUTING

```jsx
// frontend/src/App.jsx
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Layout from './components/Layout/Layout';
import Dashboard from './pages/Dashboard';
import Forecasting from './pages/Forecasting';
import Anomalies from './pages/Anomalies';
import ZoneDetail from './pages/ZoneDetail';
import MeterDetail from './pages/MeterDetail';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 30000, retry: 2 },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/forecasting" element={<Forecasting />} />
            <Route path="/anomalies" element={<Anomalies />} />
            <Route path="/zones/:zoneId" element={<ZoneDetail />} />
            <Route path="/meters/:meterId" element={<MeterDetail />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
```

---

## 7. ANIMATIONS & MICRO-INTERACTIONS

```css
/* Pulse animation for critical alerts */
@keyframes pulse-critical {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.4); }
  50% { box-shadow: 0 0 0 8px rgba(239, 68, 68, 0); }
}
.alert-card--critical { animation: pulse-critical 2s infinite; }

/* Score bar fill animation */
@keyframes fill-bar {
  from { width: 0; }
}
.score-bar__fill { animation: fill-bar 0.8s var(--transition-slow); }

/* Number count-up effect via CSS counters + JS */
.stat-card__value {
  transition: all var(--transition-slow);
}

/* Fade-in for cards on page load */
@keyframes fade-up {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
.card { animation: fade-up 0.5s ease forwards; }
.card:nth-child(2) { animation-delay: 0.1s; }
.card:nth-child(3) { animation-delay: 0.2s; }
.card:nth-child(4) { animation-delay: 0.3s; }

/* Sidebar nav hover effect */
.nav-item {
  position: relative;
  transition: color var(--transition-fast);
}
.nav-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
  background: var(--accent-primary);
  transform: scaleY(0);
  transition: transform var(--transition-normal);
}
.nav-item:hover::before,
.nav-item--active::before { transform: scaleY(1); }
```

---

## 8. RESPONSIVE LAYOUT

```css
/* Dashboard grid */
.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--space-lg);
}

.dashboard-main {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: var(--space-lg);
  margin-top: var(--space-lg);
}

/* Layout */
.app-layout {
  display: grid;
  grid-template-columns: 260px 1fr;
  min-height: 100vh;
}

.main-content {
  padding: var(--space-xl);
  overflow-y: auto;
  max-height: 100vh;
}

/* Responsive breakpoints */
@media (max-width: 1200px) {
  .dashboard-grid { grid-template-columns: repeat(2, 1fr); }
  .dashboard-main { grid-template-columns: 1fr; }
}

@media (max-width: 768px) {
  .app-layout { grid-template-columns: 1fr; }
  .sidebar { display: none; } /* Collapse to hamburger */
  .dashboard-grid { grid-template-columns: 1fr; }
}
```

---

## 9. PACKAGE.JSON DEPENDENCIES

```json
{
  "name": "urja-setu-frontend",
  "private": true,
  "version": "1.0.0",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "react-router-dom": "^7.0.0",
    "@tanstack/react-query": "^5.60.0",
    "axios": "^1.7.0",
    "@deck.gl/core": "^9.1.0",
    "@deck.gl/layers": "^9.1.0",
    "@deck.gl/aggregation-layers": "^9.1.0",
    "@deck.gl/react": "^9.1.0",
    "react-map-gl": "^7.1.0",
    "maplibre-gl": "^4.7.0",
    "recharts": "^2.12.0",
    "lucide-react": "^0.460.0"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.3.0",
    "vite": "^6.0.0",
    "eslint": "^9.0.0"
  }
}
```
