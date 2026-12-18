import React, { useState, useEffect } from 'react';
import { BarChart2, AlertCircle } from 'lucide-react';
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from 'recharts';
import { learnerService } from '../services/learnerService';
import Badge from '../components/ui/Badge';

const PAGE = 10;

export default function AnalyticsPage() {
  const [mastery, setMastery] = useState([]);
  const [history, setHistory] = useState({ items: [], total: 0 });
  const [topicId, setTopicId] = useState('');
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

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

  if (loading) return <p role="status" className="py-20 text-center text-xs text-slate-500">Loading progress...</p>;
  if (error) {
    return (
      <div role="alert" className="max-w-md mx-auto py-16 text-center space-y-3">
        <AlertCircle className="w-10 h-10 mx-auto text-rose-500" />
        <p className="text-xs text-slate-600">{error}</p>
      </div>
    );
  }

  const chartData = mastery.filter((t) => t.total_attempts > 0).map((t) => ({
    name: t.topic_name,
    mastery: Math.round(t.estimated_mastery * 100),
    attempts: t.total_attempts,
  }));
  const timeline = [...history.items].reverse().map((a, i) => ({ n: i + 1, score: a.score, title: a.activity_title }));
  const hasAttempts = mastery.some((t) => t.total_attempts > 0);

  return (
    <div className="space-y-8">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
        <div className="flex items-center space-x-2">
          <BarChart2 className="w-5 h-5 text-indigo-700" />
          <h1 className="text-xl font-bold text-slate-900">Progress</h1>
        </div>
        <p className="text-xs text-slate-600 mt-1">
          Estimated mastery per topic (Bayesian Knowledge Tracing over your attempts). It is an estimate, not a test score.
          Topics you have not practised are not shown.
        </p>
      </div>

      <section aria-labelledby="chart-h" className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
        <h2 id="chart-h" className="text-sm font-bold text-slate-800">Estimated mastery by topic</h2>
        {!hasAttempts && <p className="text-xs text-slate-500">No attempts yet. Topics appear here once you have practised them.</p>}
        {hasAttempts && <div className="h-80" role="img" aria-label="Bar chart of estimated mastery per topic">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ left: 0, right: 8, bottom: 70 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="name" interval={0} angle={-35} textAnchor="end" tick={{ fontSize: 10 }} height={80} />
              <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 10 }} />
              <Tooltip formatter={(v, n, p) => [`${v}% (${p.payload.attempts} attempts)`, 'Estimated mastery']} />
              <Bar dataKey="mastery" fill="#4338ca" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>}
      </section>

      {timeline.length > 1 && (
        <section aria-labelledby="tl-h" className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
          <h2 id="tl-h" className="text-sm font-bold text-slate-800">Score timeline (this page of attempts, oldest to newest)</h2>
          <div className="h-56" role="img" aria-label="Line chart of attempt scores over time">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={timeline} margin={{ left: 0, right: 8 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="n" tick={{ fontSize: 10 }} />
                <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 10 }} />
                <Tooltip formatter={(v, n, p) => [`${v}%`, p.payload.title]} />
                <Line type="monotone" dataKey="score" stroke="#4338ca" strokeWidth={2} dot />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      <section aria-labelledby="hist-h" className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 id="hist-h" className="text-sm font-bold text-slate-800">Attempt history</h2>
          <label className="text-xs text-slate-600 flex items-center gap-2">
            Topic
            <select
              value={topicId}
              onChange={(e) => { setOffset(0); setTopicId(e.target.value); }}
              className="border border-slate-300 rounded px-2 py-1 text-xs bg-white"
            >
              <option value="">All topics</option>
              {mastery.map((t) => <option key={t.topic_id} value={t.topic_id}>{t.topic_name}</option>)}
            </select>
          </label>
        </div>
        {history.items.length === 0 ? (
          <p className="text-xs text-slate-500">No attempts to show.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="text-2xs uppercase text-slate-500 border-b border-slate-200">
                <tr><th className="py-2 pr-3">Task</th><th className="pr-3">Topic</th><th className="pr-3">Result</th><th className="pr-3">Checks</th><th>When</th></tr>
              </thead>
              <tbody>
                {history.items.map((a) => (
                  <tr key={a.attempt_id} className="border-b border-slate-100">
                    <td className="py-2 pr-3 font-medium text-slate-800">{a.activity_title}</td>
                    <td className="pr-3 text-slate-600">{a.topic_name}</td>
                    <td className="pr-3"><Badge size="sm" variant={a.is_correct ? 'success' : 'warning'}>{a.is_correct ? 'Passed' : 'Not yet'} • {a.score}%</Badge></td>
                    <td className="pr-3 font-mono text-slate-600">{a.tests_passed ?? '–'}/{a.total_tests ?? '–'}</td>
                    <td className="text-slate-500">{a.completed_at ? new Date(a.completed_at).toLocaleString() : '–'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span>{history.total} attempt(s)</span>
          <div className="flex gap-2">
            <button disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))} className="px-2 py-1 border rounded disabled:opacity-40">Previous</button>
            <button disabled={offset + PAGE >= history.total} onClick={() => setOffset(offset + PAGE)} className="px-2 py-1 border rounded disabled:opacity-40">Next</button>
          </div>
        </div>
      </section>
    </div>
  );
}
