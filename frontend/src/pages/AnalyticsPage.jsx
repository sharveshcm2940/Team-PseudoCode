import React, { useState, useEffect, useMemo } from 'react';
import { ChartBar } from '@phosphor-icons/react';
import {
  BarChart,
  Bar,
  LabelList,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
} from 'recharts';
import { learnerService } from '../services/learnerService';
import { PageSkeleton } from '../components/ui/Skeleton';
import PageHeader from '../components/ui/PageHeader';
import StampBadge from '../components/ui/StampBadge';
import Toast from '../components/ui/Toast';
import Button from '../components/ui/Button';

const PAGE = 10;

function readToken(name) {
  if (typeof window === 'undefined') return '';
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

export default function AnalyticsPage() {
  const [mastery, setMastery] = useState([]);
  const [history, setHistory] = useState({ items: [], total: 0 });
  const [topicId, setTopicId] = useState('');
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const palette = useMemo(
    () => ({
      ink: readToken('--color-ink'),
      muted: readToken('--color-ink-muted'),
      hairline: readToken('--color-border-hairline'),
      card: readToken('--color-paper-card'),
      paperMuted: readToken('--color-paper-muted'),
      highlighter: readToken('--color-highlighter'),
      green: readToken('--color-margin-green'),
    }),
    []
  );

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await learnerService.getProfile();
        const [m, h] = await Promise.all([
          learnerService.getMastery(),
          learnerService.getAttempts(undefined, { topicId: topicId || null, limit: PAGE, offset }),
        ]);
        if (cancelled) return;
        setMastery(m.data.topics);
        setHistory(h.data);
        setError(null);
      } catch (err) {
        if (!cancelled) setError(err.message || 'Unable to load progress.');
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [topicId, offset]);

  if (loading) return <PageSkeleton label="Loading progress" />;
  if (error) return <Toast tone="error" message={error} />;

  const chartData = mastery
    .filter((t) => t.total_attempts > 0)
    .map((t) => ({
      name: t.topic_name,
      mastery: Math.round(t.estimated_mastery * 100),
      attempts: t.total_attempts,
    }));
  const timeline = [...history.items].reverse().map((a, i) => ({
    n: i + 1,
    score: a.score,
    title: a.activity_title,
  }));
  const hasAttempts = mastery.some((t) => t.total_attempts > 0);

  const tooltipStyle = {
    backgroundColor: 'var(--color-paper-card)',
    border: '1.5px solid var(--color-ink)',
    borderRadius: 'var(--radius-card)',
    color: 'var(--color-ink)',
    boxShadow: 'var(--shadow-slip-sm)',
    fontSize: '13px',
  };

  return (
    <div className="space-y-10">
      <PageHeader
        icon={ChartBar}
        title="Progress"
        meta="Bayesian Knowledge Tracing · working estimates"
        description="Estimated mastery per topic derived from your attempts. Topics you have not practised yet are omitted."
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <section
          aria-labelledby="chart-h"
          className={`${timeline.length > 1 ? 'lg:col-span-7' : 'lg:col-span-12'} paper-slip p-5 space-y-4`}
        >
          <div className="flex items-center justify-between pb-3 ink-rule-b">
            <h2 id="chart-h" className="font-heading text-lg font-bold text-ink">
              Estimated mastery by topic
            </h2>
            <StampBadge variant="primary" tilt="right">P(L)</StampBadge>
          </div>
          {!hasAttempts ? (
            <p className="text-sm text-ink-muted py-6">
              No attempts yet. Topics appear here once you have practised them.
            </p>
          ) : (
            <div className="h-80" role="img" aria-label="Bar chart of estimated mastery per topic">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ left: 0, right: 16, top: 24, bottom: 56 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={palette.hairline} />
                  <XAxis
                    dataKey="name"
                    interval={0}
                    angle={-22}
                    textAnchor="end"
                    tickFormatter={(v) => (v.length > 20 ? `${v.slice(0, 19)}…` : v)}
                    tick={{ fontSize: 11, fill: palette.muted }}
                    tickMargin={6}
                    axisLine={{ stroke: palette.ink, strokeWidth: 1.5 }}
                    tickLine={false}
                    height={64}
                  />
                  <YAxis
                    domain={[0, 100]}
                    unit="%"
                    tick={{ fontSize: 11, fill: palette.muted }}
                    axisLine={{ stroke: palette.ink, strokeWidth: 1.5 }}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    cursor={{ fill: palette.paperMuted }}
                    formatter={(v, n, p) => [`${v}% (${p.payload.attempts} attempts)`, 'Estimated mastery']}
                  />
                  <Bar
                    dataKey="mastery"
                    fill={palette.highlighter}
                    stroke={palette.ink}
                    strokeWidth={1.5}
                    radius={[3, 3, 0, 0]}
                    maxBarSize={54}
                    isAnimationActive={false}
                  >
                    <LabelList
                      dataKey="mastery"
                      position="top"
                      formatter={(v) => `${v}%`}
                      style={{ fill: palette.ink, fontSize: 12, fontWeight: 700 }}
                    />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        {timeline.length > 1 && (
          <section aria-labelledby="tl-h" className="lg:col-span-5 paper-slip p-5 space-y-4">
            <div className="flex items-center justify-between pb-3 ink-rule-b">
              <h2 id="tl-h" className="font-heading text-lg font-bold text-ink">
                Score timeline
              </h2>
              <StampBadge variant="info" tilt="left">HISTORY</StampBadge>
            </div>
            <div className="h-80" role="img" aria-label="Line chart of attempt scores over time">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={timeline} margin={{ left: 0, right: 16, top: 24, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={palette.hairline} />
                  <XAxis
                    dataKey="n"
                    padding={{ left: 18, right: 18 }}
                    tick={{ fontSize: 11, fill: palette.muted }}
                    tickMargin={8}
                    axisLine={{ stroke: palette.ink, strokeWidth: 1.5 }}
                    tickLine={false}
                  />
                  <YAxis
                    domain={[0, 100]}
                    unit="%"
                    tick={{ fontSize: 11, fill: palette.muted }}
                    axisLine={{ stroke: palette.ink, strokeWidth: 1.5 }}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    formatter={(v, n, p) => [`${v}%`, p.payload.title]}
                  />
                  <ReferenceLine
                    y={100}
                    stroke={palette.green}
                    strokeDasharray="5 4"
                    strokeWidth={1.5}
                  />
                  <Line
                    type="linear"
                    dataKey="score"
                    stroke={palette.ink}
                    strokeWidth={2}
                    dot={{ r: 5, fill: palette.highlighter, stroke: palette.ink, strokeWidth: 1.5 }}
                    activeDot={{ r: 6, fill: palette.green, stroke: palette.ink, strokeWidth: 1.5 }}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </section>
        )}
      </div>

      <section aria-labelledby="hist-h" className="paper-slip overflow-hidden">
        <div className="px-5 py-3.5 bg-paper-muted ink-rule-b flex flex-wrap items-center justify-between gap-3">
          <h2 id="hist-h" className="font-heading text-lg font-bold text-ink">
            Attempt history
          </h2>
          <label className="text-xs font-medium text-ink flex items-center gap-2">
            <span>Topic</span>
            <select
              value={topicId}
              onChange={(e) => {
                setOffset(0);
                setTopicId(e.target.value);
              }}
              className="px-3 py-1.5 text-xs font-medium text-ink bg-paper-card border-[1.5px] border-ink rounded-[var(--radius-card)] shadow-[var(--shadow-slip-sm)]"
            >
              <option value="">All topics</option>
              {mastery.map((t) => (
                <option key={t.topic_id} value={t.topic_id}>
                  {t.topic_name}
                </option>
              ))}
            </select>
          </label>
        </div>

        {history.items.length === 0 ? (
          <p className="p-5 text-sm text-ink-muted">No attempts to show.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="font-mono text-[11px] uppercase tracking-wider text-ink-muted hairline-b bg-paper/60">
                <tr>
                  <th className="py-2.5 px-4 font-semibold">Exercise</th>
                  <th className="py-2.5 px-3 font-semibold">Topic</th>
                  <th className="py-2.5 px-3 font-semibold">Result</th>
                  <th className="py-2.5 px-3 font-semibold">Checks</th>
                  <th className="py-2.5 px-4 font-semibold">When</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline">
                {history.items.map((a) => (
                  <tr key={a.attempt_id} className="hover:bg-paper-muted/50 transition-colors">
                    <td className="py-2.5 px-4 font-medium text-ink">{a.activity_title}</td>
                    <td className="py-2.5 px-3 text-ink-muted">{a.topic_name}</td>
                    <td className="py-2.5 px-3">
                      <StampBadge variant={a.is_correct ? 'success' : 'danger'} tilt="none">
                        {a.is_correct ? 'PASSED' : 'NOT YET'} · {a.score}%
                      </StampBadge>
                    </td>
                    <td className="py-2.5 px-3 font-mono text-xs text-ink tabular-nums">
                      {a.tests_passed ?? '–'}/{a.total_tests ?? '–'}
                    </td>
                    <td className="py-2.5 px-4 font-mono text-xs text-ink-muted tabular-nums">
                      {a.completed_at ? new Date(a.completed_at).toLocaleString() : '–'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="px-5 py-3 ink-rule-t bg-paper-muted/60 flex items-center justify-between text-xs text-ink-muted">
          <span className="font-mono tabular-nums">{history.total} attempt(s)</span>
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="secondary"
              disabled={offset === 0}
              onClick={() => setOffset(Math.max(0, offset - PAGE))}
            >
              Previous
            </Button>
            <Button
              size="sm"
              variant="secondary"
              disabled={offset + PAGE >= history.total}
              onClick={() => setOffset(offset + PAGE)}
            >
              Next
            </Button>
          </div>
        </div>
      </section>
    </div>
  );
}
