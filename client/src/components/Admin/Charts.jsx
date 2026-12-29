import React, { useEffect, useRef, useState } from 'react';
import { Box, Button, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { BORDER, INK, INK_SECONDARY } from '../../theme';

const GRID = BORDER;
const HEIGHT = 220;
const MARGIN = { top: 18, right: 16, bottom: 38, left: 42 };

export const Card = ({ title, children, sx }) => (
  <Box sx={{ backgroundColor: 'white', border: `1px solid ${BORDER}`, borderRadius: '14px', padding: '16px', minWidth: 0, ...sx }}>
    {title && <Typography component="h2" sx={{ fontWeight: 'bold', fontSize: '1rem' }}>{title}</Typography>}
    {children}
  </Box>
);

const Legend = ({ series, line }) => (
  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: '14px', fontSize: '0.8rem', color: INK_SECONDARY, margin: '4px 0' }}>
    {series.map(({ key, name, color }) => (
      <Box key={key} sx={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <Box sx={{ width: 12, height: line ? 2 : 12, borderRadius: line ? 0 : '3px', backgroundColor: color }} />{name}
      </Box>
    ))}
  </Box>
);

const Tooltip = ({ x, y, width, title, rows }) => (
  <Box role="status" sx={{
    position: 'absolute', left: Math.min(Math.max(x, 80), Math.max(width - 80, 80)), top: y, transform: 'translate(-50%, -100%)', pointerEvents: 'none', zIndex: 1,
    backgroundColor: 'white', border: '1px solid #d9c3c8', borderRadius: '6px', padding: '6px 10px', fontSize: '0.8rem', whiteSpace: 'nowrap', textAlign: 'left',
    boxShadow: '0 2px 8px rgba(0,0,0,0.15)'
  }}>
    <Box sx={{ color: INK_SECONDARY }}>{title}</Box>
    {rows.map(({ name, value, color }) => (
      <Box key={name} sx={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        {color && <Box sx={{ width: 10, height: 2, backgroundColor: color }} />}
        <strong>{value}</strong><span style={{ color: INK_SECONDARY }}>{name}</span>
      </Box>
    ))}
  </Box>
);

const useWidth = () => {
  const ref = useRef(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
};

// Clean steps, whole numbers only
const ticksFor = (max) => {
  const power = 10 ** Math.floor(Math.log10(Math.max(max, 1)));
  const step = Math.max(1, [0.2, 0.5, 1, 2].map((f) => f * power).find((s) => max / s <= 5) || power);
  return Array.from({ length: Math.ceil(max / step) + 1 }, (_, i) => i * step);
};

// Title, legend, and the switch between chart and table
export const ChartCard = ({ title, note, series, line, columns, rows, children }) => {
  const [table, setTable] = useState(false);
  return (
    <Card>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
        <Typography component="h2" sx={{ fontWeight: 'bold', fontSize: '1rem' }}>{title}</Typography>
        <Button size="small" onClick={() => setTable(!table)} sx={{ textTransform: 'none', flexShrink: 0, padding: 0 }}>{table ? 'Show chart' : 'Show table'}</Button>
      </Box>
      {note && <Typography variant="body2" sx={{ color: INK_SECONDARY }}>{note}</Typography>}
      {!rows.length && <Typography variant="body2" sx={{ padding: '3rem 0', textAlign: 'center' }}>No data for this filter</Typography>}
      {rows.length > 0 && !table && series.length > 1 && <Legend series={series} line={line} />}
      {rows.length > 0 && (table ? (
        <Box sx={{ maxHeight: 280, overflow: 'auto' }}>
          <Table size="small" stickyHeader>
            <TableHead><TableRow>{columns.map((c) => <TableCell key={c}>{c}</TableCell>)}</TableRow></TableHead>
            <TableBody>{rows.map((row) => <TableRow key={row[0]}>{row.map((cell, i) => <TableCell key={columns[i]}>{cell ?? '–'}</TableCell>)}</TableRow>)}</TableBody>
          </Table>
        </Box>
      ) : children)}
    </Card>
  );
};

/**
 * Columns next to each other (type "bar") or lines (type "line") over the same categories.
 * data: [{ [xKey]: category, [series key]: number or null, ... }]
 */
export const XYChart = ({ type, data, xKey, xLabel, xTitle = (x) => x, series, max, format = (v) => v, detail = () => null }) => {
  const [ref, width] = useWidth();
  const [active, setActive] = useState(null);
  const ticks = ticksFor(max ?? Math.max(1, ...data.flatMap((d) => series.map((s) => d[s.key] ?? 0))));
  const top = ticks[ticks.length - 1];
  const plotWidth = Math.max(width - MARGIN.left - MARGIN.right, 0);
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
  const band = plotWidth / data.length;
  const x = (i) => MARGIN.left + band * (i + 0.5);
  const y = (value) => MARGIN.top + plotHeight * (1 - value / top);
  const barWidth = Math.max(1, Math.min(24, (band * 0.7) / series.length - 2));
  const longest = Math.max(...data.map((d) => String(d[xKey]).length));
  const labelEvery = Math.max(1, Math.ceil((longest * 7 + 10) / Math.max(band, 1)));

  const bar = (value, left) => {
    const h = y(0) - y(value);
    const r = Math.min(4, h, barWidth / 2);
    return `M${left},${y(0)}v${-(h - r)}q0,${-r} ${r},${-r}h${barWidth - 2 * r}q${r},0 ${r},${r}v${h - r}z`;
  };
  // Lines are interrupted where a value is missing
  const path = (key) => data.reduce((d, row, i) => (row[key] == null ? d : `${d}${i > 0 && data[i - 1][key] != null ? 'L' : 'M'}${x(i)},${y(row[key])}`), '');

  return (
    <Box ref={ref} sx={{ position: 'relative' }}>
      {width > 0 && (
        <svg width={width} height={HEIGHT} style={{ display: 'block' }} onPointerLeave={() => setActive(null)}>
          {ticks.map((tick) => (
            <g key={tick}>
              <line x1={MARGIN.left} x2={width - MARGIN.right} y1={y(tick)} y2={y(tick)} stroke={GRID} />
              <text x={MARGIN.left - 8} y={y(tick)} dy="0.32em" textAnchor="end" fontSize="12" fill={INK_SECONDARY}>{tick}</text>
            </g>
          ))}
          {data.map((d, i) => i % labelEvery === 0 && (
            <text key={d[xKey]} x={x(i)} y={HEIGHT - 22} textAnchor="middle" fontSize="12" fill={INK_SECONDARY}>{d[xKey]}</text>
          ))}
          <text x={MARGIN.left + plotWidth / 2} y={HEIGHT - 5} textAnchor="middle" fontSize="12" fill={INK_SECONDARY}>{xLabel}</text>
          {type === 'line' && active !== null && <line x1={x(active)} x2={x(active)} y1={MARGIN.top} y2={y(0)} stroke={INK_SECONDARY} />}
          {type === 'bar' && data.map((d, i) => series.map((s, k) => d[s.key] > 0 && (
            <path key={`${d[xKey]}${s.key}`} fill={s.color} opacity={active === null || active === i ? 1 : 0.55}
              d={bar(d[s.key], x(i) - (series.length * (barWidth + 2) - 2) / 2 + k * (barWidth + 2))} />
          )))}
          {type === 'line' && series.map((s) => (
            <g key={s.key}>
              <path d={path(s.key)} fill="none" stroke={s.color} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
              {data.map((d, i) => d[s.key] != null && <circle key={d[xKey]} cx={x(i)} cy={y(d[s.key])} r="4" fill={s.color} stroke="white" strokeWidth="2" />)}
            </g>
          ))}
          {data.map((d, i) => (
            <rect key={d[xKey]} x={x(i) - band / 2} y={0} width={band} height={HEIGHT} fill="transparent" tabIndex={0} role="img" style={{ outline: 'none' }}
              aria-label={`${xTitle(d[xKey])}: ${series.map((s) => `${s.name} ${d[s.key] == null ? '–' : format(d[s.key])}`).join(', ')}`}
              onPointerMove={() => setActive(i)} onFocus={() => setActive(i)} onBlur={() => setActive(null)} />
          ))}
        </svg>
      )}
      {active !== null && data[active] && (
        <Tooltip x={x(active)} width={width} y={Math.min(...series.map((s) => y(data[active][s.key] ?? 0))) - 8} title={xTitle(data[active][xKey])}
          rows={series.filter((s) => data[active][s.key] != null).map((s) => ({
            name: [s.name, detail(data[active], s.key)].filter(Boolean).join(', '), color: series.length > 1 ? s.color : null, value: format(data[active][s.key]),
          }))} />
      )}
    </Box>
  );
};

/** One horizontal bar per row, split into the parts. rows: [{ key, label, [series key]: number }] */
export const StackedRows = ({ rows, series }) => {
  const [active, setActive] = useState(null);
  const most = Math.max(...rows.map((row) => series.reduce((sum, s) => sum + row[s.key], 0)));
  return (
    <Box sx={{ display: 'grid', gap: '6px', marginTop: '8px' }}>
      {rows.map((row) => {
        const total = series.reduce((sum, s) => sum + row[s.key], 0);
        return (
          <Box key={row.key} tabIndex={0} onPointerEnter={() => setActive(row.key)} onPointerLeave={() => setActive(null)} onFocus={() => setActive(row.key)} onBlur={() => setActive(null)}
            sx={{ position: 'relative', display: 'flex', alignItems: 'center', gap: '10px', outline: 'none' }}>
            {row.label}
            <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', gap: '2px', minWidth: 0 }}>
              {series.filter((s) => row[s.key] > 0).map((s) => (
                <Box key={s.key} sx={{ width: `${(row[s.key] / most) * 88}%`, height: 20, backgroundColor: s.color, '&:last-of-type': { borderRadius: '0 4px 4px 0' } }} />
              ))}
              <Box component="span" sx={{ marginLeft: '6px', fontSize: '0.8rem', color: INK }}>{total}</Box>
            </Box>
            {active === row.key && (
              <Tooltip x={200} width={400} y={0} title={row.key} rows={series.map((s) => ({ name: `${s.name} (${Math.round((row[s.key] / total) * 100)} %)`, value: row[s.key], color: s.color }))} />
            )}
          </Box>
        );
      })}
    </Box>
  );
};
