import React, { useState } from 'react';

function formatNum(val) {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  return Number(val).toLocaleString('fr-FR', { maximumFractionDigits: 2 });
}

export default function SeriesChart({
  title,
  history = [],
  forecasts = [],
  unit = '',
  height = 280,
}) {
  const [hovered, setHovered] = useState(null);

  const validHistory = history.filter(
    (pt) => pt.value !== null && pt.value !== undefined && !Number.isNaN(pt.value)
  );
  const combined = [
    ...validHistory.map((pt) => ({ ...pt, kind: 'history' })),
    ...forecasts.map((pt) => ({ ...pt, kind: 'forecast' })),
  ];

  if (combined.length === 0) {
    return <div className="empty-state">Aucune donnée numérique à tracer.</div>;
  }

  const width = 820;
  const padL = 72;
  const padR = 24;
  const padT = 20;
  const padB = 42;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const vals = combined.map((p) => p.value);
  let minV = Math.min(...vals);
  let maxV = Math.max(...vals);
  if (minV === maxV) {
    minV = minV * 0.9;
    maxV = maxV * 1.1 || 1;
  }
  const margin = (maxV - minV) * 0.08;
  minV -= margin;
  maxV += margin;

  const xAt = (idx) => {
    if (combined.length === 1) return padL + plotW / 2;
    return padL + (idx / (combined.length - 1)) * plotW;
  };
  const yAt = (v) => padT + ((maxV - v) / (maxV - minV)) * plotH;

  const historyPts = combined
    .map((pt, i) => (pt.kind === 'history' ? `${xAt(i)},${yAt(pt.value)}` : null))
    .filter(Boolean);

  const lastHistIdx = validHistory.length - 1;
  const forecastStartPts =
    forecasts.length > 0 && lastHistIdx >= 0
      ? [`${xAt(lastHistIdx)},${yAt(validHistory[lastHistIdx].value)}`]
      : [];
  const forecastPts = [
    ...forecastStartPts,
    ...combined
      .map((pt, i) => (pt.kind === 'forecast' ? `${xAt(i)},${yAt(pt.value)}` : null))
      .filter(Boolean),
  ];

  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => {
    const val = minV + t * (maxV - minV);
    return { val, y: yAt(val) };
  });

  const xStep = Math.max(1, Math.ceil(combined.length / 8));

  return (
    <div className="chart-wrapper">
      {title && (
        <div className="chart-header">
          <span className="chart-title">{title}</span>
          {unit && <span className="chart-unit">{unit}</span>}
        </div>
      )}

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="chart-svg"
        role="img"
        aria-label={title || 'Graphique temporel'}
      >
        {yTicks.map((tk, idx) => (
          <g key={idx}>
            <line
              x1={padL}
              x2={width - padR}
              y1={tk.y}
              y2={tk.y}
              stroke="#e2e8f0"
              strokeDasharray="3 3"
            />
            <text x={padL - 8} y={tk.y + 4} textAnchor="end" className="chart-axis-text">
              {formatNum(tk.val)}
            </text>
          </g>
        ))}

        {combined.map((pt, i) => {
          if (i % xStep !== 0 && i !== combined.length - 1) return null;
          return (
            <text
              key={`xl-${i}`}
              x={xAt(i)}
              y={height - 12}
              textAnchor="middle"
              className="chart-axis-text"
            >
              {pt.label}
            </text>
          );
        })}

        {historyPts.length > 1 && (
          <polyline
            fill="none"
            stroke="#0f766e"
            strokeWidth="2.5"
            points={historyPts.join(' ')}
          />
        )}

        {forecastPts.length > 1 && (
          <polyline
            fill="none"
            stroke="#d97706"
            strokeWidth="2.5"
            strokeDasharray="6 4"
            points={forecastPts.join(' ')}
          />
        )}

        {combined.map((pt, i) => (
          <circle
            key={`pt-${i}`}
            cx={xAt(i)}
            cy={yAt(pt.value)}
            r={hovered === i ? 5.5 : pt.kind === 'forecast' ? 4.5 : 3}
            fill={pt.kind === 'forecast' ? '#d97706' : '#0f766e'}
            stroke="#ffffff"
            strokeWidth="1.5"
            onMouseEnter={() => setHovered(i)}
            onMouseLeave={() => setHovered(null)}
            style={{ cursor: 'pointer' }}
          />
        ))}
      </svg>

      <div className="chart-footer">
        <div className="chart-legend">
          <span className="legend-item">
            <span className="legend-dot history" /> Historique observé
          </span>
          {forecasts.length > 0 && (
            <span className="legend-item">
              <span className="legend-dot forecast" /> Prévision MLflow
            </span>
          )}
        </div>
        <div className="chart-hover-readout">
          {hovered !== null && combined[hovered] ? (
            <span>
              <strong>{combined[hovered].label}</strong> : {formatNum(combined[hovered].value)}{' '}
              {unit}
              {combined[hovered].meta ? ` (${combined[hovered].meta})` : ''}
            </span>
          ) : (
            <span>Survolez un point pour afficher la valeur exacte</span>
          )}
        </div>
      </div>
    </div>
  );
}
