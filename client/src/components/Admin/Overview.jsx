import React from 'react';
import { Box, Typography } from '@mui/material';
import { Card, ChartCard, StackedRows, XYChart } from './Charts';
import { formatDuration, formatNumber, PAGES } from './format';
import { targetUrl } from './api';
import { INK_SECONDARY, RED, RESULT_COLORS, TASK_COLORS } from '../../theme';

const TASKS = [{ key: 'A', name: 'Task A (target dress)', color: TASK_COLORS.A }, { key: 'B', name: 'Task B (own dress)', color: TASK_COLORS.B }];
const RESULTS = [{ key: 'satisfied', name: 'Satisfied', color: RESULT_COLORS.satisfied }, { key: 'skipped', name: 'Skipped', color: RESULT_COLORS.skipped }, { key: 'abandoned', name: 'Abandoned', color: RESULT_COLORS.abandoned }];

const Figure = ({ label, value, detail }) => (
  <Card>
    <Typography variant="body2" sx={{ color: INK_SECONDARY }}>{label}</Typography>
    <Typography sx={{ fontSize: '1.6rem', fontWeight: 600 }}>{value}</Typography>
    <Typography variant="body2" sx={{ color: INK_SECONDARY }}>{detail}</Typography>
  </Card>
);

// Every day between the first and the last one, so that days without sessions are visible
const fillDays = (perDay) => {
  if (!perDay.length) return [];
  const counts = Object.fromEntries(perDay.map((d) => [d.day, d.sessions]));
  const days = [];
  const last = perDay[perDay.length - 1].day;
  for (const date = new Date(`${perDay[0].day}T12:00:00Z`); date.toISOString().slice(0, 10) <= last; date.setUTCDate(date.getUTCDate() + 1)) {
    const day = date.toISOString().slice(0, 10);
    days.push({ day, sessions: counts[day] || 0 });
  }
  return days;
};

const Overview = ({ data }) => {
  const days = fillDays(data.per_day);
  const share = (result) => (data.ended ? `${Math.round(((data.results[result] || 0) / data.ended) * 100)} %` : '–');
  const ended = (result) => `${data.results[result] || 0} of ${data.ended} ended tasks`;
  const used = (rows) => TASKS.filter((t) => rows.some((r) => r[t.key]));
  const ratings = data.rating_per_iteration;
  const until = data.iterations_until_satisfied;

  return (
    <Box sx={{ display: 'grid', gap: '16px' }}>
      <Typography variant="body2">Sessions marked as &quot;test&quot; or &quot;exclude&quot; and tasks without any rating are not counted.</Typography>
      <Box sx={{ display: 'grid', gap: '16px', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))' }}>
        <Figure label="Sessions" value={data.sessions} detail={Object.entries(data.pages).map(([page, n]) => `${PAGES[page] || page}: ${n}`).join(', ')} />
        <Figure label="Satisfied" value={share('satisfied')} detail={ended('satisfied')} />
        <Figure label="Skipped" value={share('skipped')} detail={ended('skipped')} />
        <Figure label="Abandoned" value={share('abandoned')} detail={ended('abandoned')} />
        <Figure label="Iterations until satisfied" value={formatNumber(data.median_iterations, data.median_iterations % 1 ? 1 : 0)} detail="Median per task" />
        <Figure label="Duration" value={formatDuration(data.median_duration_ms)} detail="Median per task" />
        <Figure label="Decision time" value={formatDuration(data.median_decision_ms)} detail="Median per image" />
      </Box>

      <Box sx={{ display: 'grid', gap: '16px', gridTemplateColumns: { xs: 'minmax(0, 1fr)', md: 'repeat(2, minmax(0, 1fr))' } }}>
        <ChartCard title="Sessions per day" series={[{ key: 'sessions' }]} columns={['Day', 'Sessions']} rows={days.map((d) => [d.day, d.sessions])}>
          <XYChart type="bar" data={days} xKey="day" xLabel="Day" series={[{ key: 'sessions', name: 'sessions', color: RED }]} />
        </ChartCard>

        <ChartCard title="Mean rating per iteration" note="Later iterations contain only the tasks that went on that long." line series={used(ratings)}
          columns={['Iteration', 'Task A', 'Tasks A', 'Task B', 'Tasks B']} rows={ratings.map((r) => [r.iteration, r.A?.toFixed(1), r.nA, r.B?.toFixed(1), r.nB])}>
          <XYChart type="line" data={ratings} xKey="iteration" xLabel="Iteration" xTitle={(i) => `Iteration ${i}`} max={100} series={used(ratings)}
            format={(v) => v.toFixed(1)} detail={(row, key) => `${row[`n${key}`]} tasks`} />
        </ChartCard>

        <ChartCard title="Iterations until satisfied" note="Number of tasks" series={used(until)} columns={['Iterations', 'Task A', 'Task B']} rows={until.map((r) => [r.iterations, r.A, r.B])}>
          <XYChart type="bar" data={until} xKey="iterations" xLabel="Iterations" xTitle={(i) => `${i} iteration${i === 1 ? '' : 's'}`} series={used(until)} />
        </ChartCard>

        <ChartCard title="Results per target dress" note="Number of tasks, hardest dress first" series={RESULTS} columns={['Target', 'Satisfied', 'Skipped', 'Abandoned']}
          rows={data.targets.map((t) => [t.target, t.satisfied, t.skipped, t.abandoned])}>
          <StackedRows series={RESULTS} rows={data.targets.map((t) => ({ ...t, key: t.target, label: <img src={targetUrl(t.target)} alt={t.target} width={44} height={44} style={{ objectFit: 'cover', borderRadius: 4 }} /> }))} />
        </ChartCard>
      </Box>
    </Box>
  );
};

export default Overview;
