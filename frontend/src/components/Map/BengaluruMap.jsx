import { useMemo } from 'react';
import DeckGL from '@deck.gl/react';
import { ScatterplotLayer } from '@deck.gl/layers';
import { HeatmapLayer } from '@deck.gl/aggregation-layers';
import { Map } from 'react-map-gl/maplibre';
import 'maplibre-gl/dist/maplibre-gl.css';

const BENGALURU_VIEW = {
  latitude:  12.9716,
  longitude: 77.5946,
  zoom: 11,
  pitch: 40,
  bearing: 0,
};

const MAP_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';

function riskToColor(riskScore) {
  if (riskScore >= 0.8) return [239, 68,  68,  220]; // critical – red
  if (riskScore >= 0.6) return [249, 115, 22,  200]; // high – orange
  if (riskScore >= 0.4) return [234, 179, 8,   180]; // medium – yellow
  return                       [34,  197, 94,  160]; // normal – green
}

export default function BengaluruMap({ zones = [], onZoneClick }) {
  const scatterData = useMemo(() =>
    zones.filter(z => z.center?.[0] && z.center?.[1]).map(z => ({
      ...z,
      coordinates: [z.center[1], z.center[0]], // [lng, lat] for deck.gl
    })),
    [zones]
  );

  const layers = [
    // Heatmap of risk density
    new HeatmapLayer({
      id: 'risk-heatmap',
      data: scatterData,
      getPosition: d => d.coordinates,
      getWeight:   d => d.risk_score ?? 0,
      radiusPixels: 60,
      intensity: 1,
      threshold: 0.05,
      colorRange: [
        [34,  197, 94],
        [234, 179, 8],
        [249, 115, 22],
        [239, 68,  68],
      ],
    }),
    // Zone dots (clickable)
    new ScatterplotLayer({
      id: 'zone-dots',
      data: scatterData,
      getPosition:    d => d.coordinates,
      getFillColor:   d => riskToColor(d.risk_score ?? 0),
      getLineColor:   [255, 255, 255, 60],
      getRadius:      1200,
      radiusMinPixels: 8,
      radiusMaxPixels: 30,
      lineWidthMinPixels: 1,
      stroked: true,
      pickable: true,
      onClick: ({ object }) => object && onZoneClick?.(object),
      updateTriggers: { getFillColor: zones },
    }),
  ];

  return (
    <div className="map-container" style={{ height: '480px', position: 'relative' }}>
      <DeckGL
        initialViewState={BENGALURU_VIEW}
        controller={true}
        layers={layers}
        getTooltip={({ object }) =>
          object && {
            html: `
              <div style="
                background: #1a2235;
                border: 1px solid rgba(148,163,184,0.15);
                border-radius: 8px;
                padding: 10px 14px;
                font-family: Inter, sans-serif;
                font-size: 12px;
                color: #f1f5f9;
                line-height: 1.6;
              ">
                <div style="font-weight:700;font-size:14px;margin-bottom:4px">${object.name}</div>
                <div style="color:#94a3b8">Risk Score: <span style="color:${object.risk_score >= 0.7 ? '#ef4444' : '#22c55e'};font-weight:600">${(object.risk_score ?? 0).toFixed(2)}</span></div>
                <div style="color:#94a3b8">Active Alerts: <span style="color:#f1f5f9">${object.active_alerts ?? 0}</span></div>
              </div>
            `,
            style: { background: 'transparent', border: 'none' },
          }
        }
      >
        <Map mapStyle={MAP_STYLE} />
      </DeckGL>

      {/* Legend */}
      <div style={{
        position: 'absolute', bottom: 16, left: 16,
        background: 'rgba(17,24,39,0.85)', backdropFilter: 'blur(8px)',
        border: '1px solid rgba(148,163,184,0.15)',
        borderRadius: '10px', padding: '10px 14px',
        fontSize: '11px', color: 'var(--text-secondary)',
      }}>
        <div style={{ fontWeight: 600, marginBottom: 6, color: 'var(--text-primary)' }}>Risk Level</div>
        {[
          { color: '#ef4444', label: 'Critical (≥0.8)' },
          { color: '#f97316', label: 'High (≥0.6)' },
          { color: '#eab308', label: 'Medium (≥0.4)' },
          { color: '#22c55e', label: 'Normal' },
        ].map(({ color, label }) => (
          <div key={label} style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 3 }}>
            <div style={{ width: 10, height: 10, borderRadius: '50%', background: color }} />
            {label}
          </div>
        ))}
      </div>

      {/* Empty state */}
      {zones.length === 0 && (
        <div style={{
          position: 'absolute', inset: 0, display: 'flex',
          alignItems: 'center', justifyContent: 'center',
          color: 'var(--text-muted)', fontSize: 'var(--font-size-sm)',
        }}>
          Loading zone data…
        </div>
      )}
    </div>
  );
}
