import { Box, Stack, Typography } from '@mui/material';
import { useState } from 'react';

import type { AnalyticsPoint } from '../api/backend.types';
import { compactNumber, formatValue } from '../utils/format';

const chartColors = ['#229ED9', '#ef6c00', '#00897b', '#7e57c2', '#d64545', '#546e7a'];

export interface ChartSeries {
  label: string;
  points: AnalyticsPoint[];
  color?: string;
}

interface SimpleLineChartProps {
  series: ChartSeries[];
  height?: number;
  valueLabel?: string;
}

export function SimpleLineChart({ series, height = 280, valueLabel }: SimpleLineChartProps) {
  const [hovered, setHovered] = useState<{
    key: string;
    label: string;
    year: number;
    value: number;
    x: number;
    y: number;
  } | null>(null);
  const visibleSeries = series.filter((item) => item.points.length > 0);
  const years = [...new Set(visibleSeries.flatMap((item) => item.points.map((point) => point.year)))].sort();
  const values = visibleSeries.flatMap((item) => item.points.map((point) => point.value));

  if (!visibleSeries.length || !years.length || !values.length) {
    return <Typography color="text.secondary" sx={{ py: 6, textAlign: 'center' }}>No values are available for this selection.</Typography>;
  }

  const width = 760;
  const padding = { top: 20, right: 20, bottom: 42, left: 68 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const rawMin = Math.min(...values);
  const rawMax = Math.max(...values);
  const minimum = rawMin >= 0 ? 0 : rawMin;
  const maximum = rawMax === minimum ? minimum + 1 : rawMax;
  const x = (year: number) =>
    padding.left + (years.length === 1 ? plotWidth / 2 : (years.indexOf(year) / (years.length - 1)) * plotWidth);
  const y = (value: number) => padding.top + plotHeight - ((value - minimum) / (maximum - minimum)) * plotHeight;
  const ticks = Array.from({ length: 5 }, (_, index) => minimum + ((maximum - minimum) * index) / 4);
  const exactValue = hovered
    ? formatValue(hovered.value, valueLabel, { compact: false })
    : '';
  const tooltipWidth = Math.min(250, Math.max(150, exactValue.length * 7.2 + 24));
  const tooltipX = hovered
    ? Math.min(width - tooltipWidth - 4, Math.max(4, hovered.x - tooltipWidth / 2))
    : 0;
  const tooltipY = hovered ? Math.max(4, hovered.y - 58) : 0;

  return (
    <Box>
      <Box sx={{ width: '100%', overflowX: 'auto' }}>
        <Box
          component="svg"
          role="img"
          aria-label={`Trend chart${valueLabel ? ` for ${valueLabel}` : ''}`}
          viewBox={`0 0 ${width} ${height}`}
          sx={{ display: 'block', width: '100%', minWidth: 560, height: 'auto' }}
        >
          {ticks.map((tick) => (
            <g key={tick}>
              <line x1={padding.left} x2={width - padding.right} y1={y(tick)} y2={y(tick)} stroke="#dce8ef" strokeWidth="1" />
              <text x={padding.left - 10} y={y(tick) + 4} textAnchor="end" fill="#60717d" fontSize="11">{compactNumber(tick)}</text>
            </g>
          ))}
          {years.map((year) => (
            <text key={year} x={x(year)} y={height - 14} textAnchor="middle" fill="#60717d" fontSize="12">{year}</text>
          ))}
          {visibleSeries.map((item, index) => {
            const color = item.color ?? chartColors[index % chartColors.length];
            const ordered = [...item.points].sort((first, second) => first.year - second.year);
            const path = ordered.map((point, pointIndex) => `${pointIndex ? 'L' : 'M'} ${x(point.year)} ${y(point.value)}`).join(' ');
            return (
              <g key={item.label}>
                <path d={path} fill="none" stroke={color} strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
                {ordered.map((point) => (
                  <circle
                    key={`${item.label}-${point.year}`}
                    cx={x(point.year)}
                    cy={y(point.value)}
                    r={hovered?.key === `${item.label}-${point.year}` ? 6 : 4}
                    fill="#fff"
                    stroke={color}
                    strokeWidth="2.5"
                    tabIndex={0}
                    style={{ cursor: 'crosshair', outline: 'none' }}
                    onMouseEnter={() => setHovered({
                      key: `${item.label}-${point.year}`,
                      label: item.label,
                      year: point.year,
                      value: point.value,
                      x: x(point.year),
                      y: y(point.value),
                    })}
                    onMouseLeave={() => setHovered(null)}
                    onFocus={() => setHovered({
                      key: `${item.label}-${point.year}`,
                      label: item.label,
                      year: point.year,
                      value: point.value,
                      x: x(point.year),
                      y: y(point.value),
                    })}
                    onBlur={() => setHovered(null)}
                    aria-label={`${item.label}, ${point.year}, ${formatValue(point.value, valueLabel, { compact: false })}`}
                  />
                ))}
              </g>
            );
          })}
          {hovered ? (
            <g pointerEvents="none" transform={`translate(${tooltipX} ${tooltipY})`}>
              <rect
                width={tooltipWidth}
                height="48"
                rx="3"
                fill="#17212b"
                stroke="#ffffff"
                strokeWidth="1"
              />
              <text x="12" y="18" fill="#c8d5dc" fontSize="11">
                {hovered.label} · {hovered.year}
              </text>
              <text x="12" y="36" fill="#ffffff" fontSize="13" fontWeight="700">
                {exactValue}
              </text>
            </g>
          ) : null}
        </Box>
      </Box>
      <Stack direction="row" spacing={2} useFlexGap sx={{ flexWrap: 'wrap', mt: 1.5 }}>
        {visibleSeries.map((item, index) => (
          <Stack key={item.label} direction="row" spacing={0.75} sx={{ alignItems: 'center' }}>
            <Box sx={{ width: 10, height: 10, borderRadius: '50%', bgcolor: item.color ?? chartColors[index % chartColors.length] }} />
            <Typography variant="caption" color="text.secondary">{item.label}</Typography>
          </Stack>
        ))}
      </Stack>
    </Box>
  );
}
