import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { BookOpen, Terminal, Target, Activity, AlertCircle, ChevronRight } from 'lucide-react';
import { curriculumService } from '../services/curriculumService';
import { learnerService } from '../services/learnerService';
import StatCard from '../components/ui/StatCard';
import ProgressBar from '../components/ui/ProgressBar';
import Badge from '../components/ui/Badge';

export default function DashboardPage() {
  const [course, setCourse] = useState(null);
  const [mastery, setMastery] = useState({});
  const [problems, setProblems] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await learnerService.getProfile(); // ensures the learner record exists
        const [c, m, p] = await Promise.all([
          curriculumService.getCourseTopics(),
          learnerService.getMastery(),
          curriculumService.getProblems(),
        ]);
        if (cancelled) return;
        setCourse(c.data);
        setMastery(Object.fromEntries(m.data.topics.map((t) => [t.topic_code, t])));
        setProblems(Object.fromEntries(p.data.map((a) => [a.id, a])));
      } catch (err) {
        if (!cancelled) setError(err.message || 'Unable to reach the backend.');
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) return <p role="status" className="py-20 text-center text-xs text-slate-500">Loading course...</p>;
  if (error || !course) {
    return (
      <div role="alert" className="max-w-md mx-auto py-16 text-center space-y-3">
        <AlertCircle className="w-10 h-10 mx-auto text-rose-500" />
        <h2 className="text-base font-bold text-slate-800">Could not load the course</h2>
        <p className="text-xs text-slate-600">{error}</p>
        <p className="text-2xs text-slate-500">Check that the backend is running on the configured API URL.</p>
      </div>
    );
  }

  const modules = [];
  for (const t of course.topics) {
    let m = modules.find((x) => x.number === t.module_number);
    if (!m) modules.push((m = { number: t.module_number, title: t.module_title, topics: [] }));
    m.topics.push(t);
  }
  const attempted = Object.values(mastery).filter((m) => m.total_attempts > 0);
  const totalAttempts = attempted.reduce((n, m) => n + m.total_attempts, 0);
  const avgEstimate = attempted.length
    ? (attempted.reduce((n, m) => n + m.estimated_mastery, 0) / attempted.length) * 100
    : null;
  const activityCount = course.topics.reduce((n, t) => n + t.activity_ids.length, 0);

  return (
    <div className="space-y-8">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 md:p-8 shadow-xs space-y-2">
        <div className="inline-flex items-center space-x-2 px-2.5 py-1 rounded-md bg-indigo-50 text-indigo-700 text-xs font-semibold border border-indigo-100">
          <BookOpen className="w-3.5 h-3.5" /><span>{course.course_id}</span>
        </div>
        <h1 className="text-2xl font-bold text-slate-900">{course.course_name}</h1>
        <p className="text-sm text-slate-600 max-w-2xl">
          Pick a topic, complete the practical tasks, and review where the evidence shows gaps.
          Mastery figures are estimates based on your attempts, not grades.
        </p>
        <Link to="/quiz" className="inline-block text-xs font-medium text-indigo-700 hover:text-indigo-900">Take the quick check →</Link>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Topics" value={course.topics.length} subtitle={`${modules.length} modules`} icon={BookOpen} />
        <StatCard title="Activities" value={activityCount} subtitle="Practical tasks available" icon={Terminal} />
        <StatCard title="Attempts" value={totalAttempts} subtitle={`${attempted.length} topic(s) practised`} icon={Activity} />
        <StatCard
          title="Avg. estimated mastery"
          value={avgEstimate === null ? '—' : `${avgEstimate.toFixed(0)}%`}
          subtitle={avgEstimate === null ? 'No attempts yet' : 'Across practised topics'}
          icon={Target}
        />
      </div>

      <div className="space-y-6">
        {modules.map((m) => (
          <section key={m.number} aria-labelledby={`mod-${m.number}`} className="space-y-3">
            <h2 id={`mod-${m.number}`} className="text-sm font-bold text-slate-800">{m.title}</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {m.topics.map((t) => {
                const ms = mastery[t.code];
                const pct = ms ? ms.estimated_mastery * 100 : 0;
                return (
                  <div key={t.id} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 shadow-2xs">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="text-sm font-semibold text-slate-900">{t.name}</h3>
                        <p className="text-2xs text-slate-500 mt-0.5">{(t.description || '').replaceAll('_', ' ')}</p>
                      </div>
                      <Badge size="sm">{t.difficulty_level}</Badge>
                    </div>
                    {ms && ms.total_attempts > 0 ? (
                      <ProgressBar value={pct} label={`Estimated mastery (${ms.total_attempts} attempt${ms.total_attempts === 1 ? '' : 's'})`} />
                    ) : (
                      <p className="text-2xs text-slate-500">Not enough evidence yet — no attempts.</p>
                    )}
                    {t.prerequisite_codes.length > 0 && (
                      <p className="text-2xs text-slate-500">Builds on: {t.prerequisite_codes.join(', ')}</p>
                    )}
                    <div className="flex flex-wrap gap-2">
                      {t.activity_ids.length === 0 && <span className="text-2xs text-slate-500">No activities configured yet.</span>}
                      {t.activity_ids.map((id) => (
                        <Link
                          key={id}
                          to={`/workspace/${id}`}
                          className="inline-flex items-center text-xs font-medium text-indigo-700 hover:text-indigo-900"
                        >
                          {problems[id]?.title || `Activity ${id}`}{problems[id] && problems[id].activity_type !== 'coding_exercise' && <span className="ml-1 text-2xs text-slate-500">(question)</span>}<ChevronRight className="w-3.5 h-3.5" />
                        </Link>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
