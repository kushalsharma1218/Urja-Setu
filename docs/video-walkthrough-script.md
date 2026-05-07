# Urja-Setu Video Walkthrough Script

This script is written for a **4.5 to 5 minute demo video** for Urja-Setu.

It is designed to:

- sound natural while speaking
- match the current application flow in this repository
- avoid overclaiming beyond what the product currently implements
- give you a strong hackathon-style narrative

Use this as your speaking script while screen recording the product.

---

## Recording Setup

- Resolution: `1920x1080`
- Format: full-screen browser plus clear voiceover
- Recommended tools: OBS Studio, Loom, or Screen Studio
- Keep these tabs ready before recording:
  - `http://localhost:5173/dashboard`
  - `http://localhost:5173/anomalies`
  - `http://localhost:5173/forecasting`
  - `http://localhost:5173/zones`
  - `http://localhost:8000/docs`

Before recording:

- run `docker compose up --build`
- let the app fully load
- keep the dashboard, anomalies page, and forecast page pre-opened
- avoid recording long loading states
- zoom browser to `100%` or `110%`

---

## 5-Minute Script

| Time | Screen Action | Voiceover |
|---|---|---|
| `0:00 - 0:25` | Show title slide or app home dashboard | "Electricity theft and unnoticed grid losses create a major financial and operational challenge for utilities. Urja-Setu is our smart meter intelligence platform built for BESCOM-style operations. It helps detect suspicious consumption patterns, forecast demand, estimate revenue leakage, and generate inspection-ready briefs for field teams." |
| `0:25 - 0:45` | Show architecture diagram from README or docs, then switch back to app | "At a high level, Urja-Setu has a React frontend, a FastAPI backend, a PostgreSQL data layer, and an ML intelligence layer. The platform can work with trained artifacts, but it also supports heuristic fallback scoring so the full demo remains operational end to end." |
| `0:45 - 1:20` | Open dashboard and slowly move across KPI cards, map, live feed, and charts | "This is the operational dashboard. It gives a quick view of overall meter activity, alerts, estimated risk, and zone-level visibility. The Bengaluru zone map helps operators immediately spot hotspots, while the dashboard also surfaces recent anomaly activity and forecasting context in one place." |
| `1:20 - 1:50` | Click into the Zone Explorer or a specific zone from the map | "From the dashboard, the operator can drill into a risky zone. Here we can inspect zone-level risk, active alerts, transformer stress, and forecast points. This makes the system useful not only for identifying suspicious meters, but also for understanding how those patterns cluster geographically." |
| `1:50 - 2:40` | Open Anomalies page, click one alert, open detail drawer | "Now we move to the anomaly workflow. Urja-Setu ranks suspicious meters and lets the operator inspect each case in detail. For every alert, we show a composite score built from multiple signals, including Isolation Forest, LSTM Autoencoder behavior, and an energy-balance style signal. The goal is to avoid a black-box alert and instead provide an explainable case for action." |
| `2:40 - 3:10` | Focus on explanation panel, score breakdown, peer/history chart | "The detail view explains why the meter was flagged. We compare current behavior against peer patterns, show supporting model signals, and give the reviewer context before taking action. This is important because field teams need evidence, not just an alert label." |
| `3:10 - 3:40` | Click generate brief on anomaly detail | "Once a case looks meaningful, the operator can generate an inspection brief. This automatically prepares a structured summary with meter context, anomaly evidence, revenue loss estimate, and a field-oriented action path. That reduces manual effort and helps convert analytics into operational follow-through." |
| `3:40 - 4:05` | Show Forecasting page and move across chart/zone selector | "Urja-Setu also supports demand forecasting. On the forecasting page, teams can inspect zone-wise predicted demand, compare expected and actual trends, and use the output for planning. This makes the platform useful not only for fraud detection, but also for proactive grid management." |
| `4:05 - 4:25` | Show Meter Detail or Zone Detail page | "At the meter and zone drill-down level, the application brings together metadata, history, peer context, and operational signals. This helps analysts move from high-level risk to a very concrete asset-level investigation workflow." |
| `4:25 - 4:50` | Show README or docs section mentioning synthetic data and ML workspace | "Right now the platform runs on BESCOM-aligned synthetic operational data for a complete end-to-end demo, and the repository also includes an ML workspace for offline training and artifact generation. We can additionally integrate public benchmark datasets, such as Kaggle data, for stronger model validation and evaluation." |
| `4:50 - 5:00` | Return to dashboard or title slide | "Urja-Setu transforms smart meter data into explainable intelligence, actionable alerts, and faster recovery workflows. Built for BESCOM-style operations, and extensible to utilities across India." |

---

## Shorter, More Confident Version

Use this version if you want the speech to sound tighter and more pitch-like.

### Opening

"Utilities collect huge volumes of smart meter data, but converting that data into operational action is still difficult. Urja-Setu solves that problem by combining anomaly detection, forecasting, revenue loss estimation, and inspection brief generation in one platform."

### Dashboard

"This dashboard is the command center. Operators can immediately see zone-level risk, anomaly activity, and forecasting context, then drill into the exact area that needs attention."

### Anomalies

"Each alert is explainable. Instead of a black-box flag, Urja-Setu shows a composite score backed by multiple model signals, peer comparison, and local historical context."

### Brief Generation

"Once an alert is validated, the platform generates an inspection brief automatically. That helps reduce manual analysis time and makes field action much faster."

### Forecasting

"Beyond theft detection, the same platform supports demand forecasting and planning, making it useful for both revenue protection and grid operations."

### Close

"Urja-Setu turns raw meter readings into decisions utilities can act on. It is not just a dashboard, but an intelligence workflow for smarter grid operations."

---

## Presenter Notes

### What to emphasize

- explainability over black-box AI
- zone-level and meter-level drill-down
- revenue protection angle
- practical utility workflow
- ready-to-run full-stack implementation

### What not to overclaim

- do not claim live BESCOM production integration unless you have actually added it
- do not claim a Kaggle dataset is already integrated unless you wire it in first
- do not quote exact KPI numbers unless the current running app visibly shows them

### Safe phrasing

Use phrases like:

- "BESCOM-style operations"
- "Bengaluru-inspired operational model"
- "public benchmark datasets can be integrated"
- "supports trained artifacts with runtime fallback behavior"

Avoid phrases like:

- "already deployed in BESCOM"
- "uses live government utility data"
- "fully production-ready nationwide platform"

---

## Suggested Screen Order

1. Dashboard
2. Zone Explorer
3. Anomalies list
4. Anomaly detail
5. Generate brief
6. Forecasting page
7. Meter or zone detail
8. Architecture / README closing shot

---

## If You Want a Kaggle Mention in the Video

Use this line near the end:

"For the end-to-end demo, we use BESCOM-aligned synthetic operational data, and we are extending the pipeline to support public benchmark datasets from Kaggle for stronger real-world validation."

That keeps the story strong without making a false claim.
