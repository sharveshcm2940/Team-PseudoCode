import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { BookOpen, Terminal, Target, Activity, AlertCircle, ChevronRight, ArrowRight, ListChecks, FileQuestion, Code2 } from 'lucide-react';
import { curriculumService } from '../services/curriculumService';
import { learnerService } from '../services/learnerService';
import StatCard from '../components/ui/StatCard';
import ProgressBar from '../components/ui/ProgressBar';
import Badge from '../components/ui/Badge';
import Button from '../components/ui/Button';
import { PageSkeleton } from '../components/ui/Skeleton';
import { useAuth } from '../components/auth/AuthContext';

export default function DashboardPage() {
  const { user } = useAuth();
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

  if (loading) return <PageSkeleton label="Loading course" />;
  if (error || !course) {
    return (
      <div role="alert" className="max-w-md mx-auto py-16 text-center space-y-3">
        <AlertCircle className="w-10 h-10 mx-auto text-rose-500" aria-hidden="true" />
        <h2 className="text-base font-semibold text-slate-800">Could not load the course</h2>
        <p className="text-sm text-slate-600">{error}</p>
        <p className="text-xs text-slate-500">Check that the backend is running on the configured API URL.</p>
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
  const avgEstimate = attempted.length ? (attempted.reduce((n, m) => n + m.estimated_mastery, 0) / attempted.length) * 100 : null;
  const activityCount = course.topics.reduce((n, t) => n + t.activity_ids.length, 0);

  // Suggest the next step: the first topic with tasks that has no evidence yet, otherwise the weakest practised topic.
  const withTasks = course.topics.filter((t) => t.activity_ids.length > 0);
  const fresh = withTasks.find((t) => !(mastery[t.code]?.total_attempts > 0));
  const weakest = [...withTasks].sort((a, b) => (mastery[a.code]?.estimated_mastery ?? 1) - (mastery[b.code]?.estimated_mastery ?? 1))[0];
  const next = fresh || weakest;
  const nextActivity = next && problems[next.activity_ids[0]];
  const firstName = (user?.fullName || '').split(' ')[0];

  return (
    <div className="space-y-10">
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-700 via-brand-800 to-slate-900 text-white p-7 md:p-10 shadow-lift">
        <div aria-hidden="true" className="absolute -right-16 -top-16 w-72 h-72 rounded-full bg-brand-400/20 blur-3xl" />
        <div className="relative grid md:grid-cols-[1fr_auto] gap-8 items-end">
          <div className="space-y-3 max-w-2xl">
            <p className="text-xs font-medium text-brand-200">{firstName ? `Hi ${firstName}, welcome back` : 'Welcome'}</p>
            <h1 className="text-3xl md:text-4xl font-semibold tracking-tight">{course.course_name}</h1>
            <p className="text-sm md:text-base text-brand-100 leading-relaxed">
              Work through the practical tasks, then check where the evidence shows gaps. Mastery figures are estimates from your attempts, not grades.
            </p>
          </div>
          {next && (
            <div className="rounded-2xl bg-white/10 ring-1 ring-white/20 backdrop-blur p-5 space-y-3 md:w-72">
              <p className="text-2xs font-semibold uppercase tracking-wider text-brand-200">{fresh ? 'Start here' : 'Worth another look'}</p>
              <p className="text-sm font-semibold leading-snug">{next.name}</p>
              <Link to={`/workspace/${next.activity_ids[0]}`} className="inline-flex items-center gap-2 rounded-lg bg-white text-brand-800 text-xs font-semibold px-4 py-2 hover:bg-brand-50 transition-colors">
                {nextActivity?.title || 'Open task'} <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
              </Link>
            </div>
          )}
        </div>
      </section>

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

      <div className="space-y-10">
        {modules.map((m) => (
          <section key={m.number} aria-labelledby={`mod-${m.number}`} className="space-y-4">
            <div className="flex items-baseline gap-3">
              <span className="text-2xs font-semibold uppercase tracking-wider text-brand-700">Module {m.number}</span>
              <h2 id={`mod-${m.number}`} className="text-lg font-semibold text-slate-900">{m.title.replace(/^Module \d+:\s*/, '')}</h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-start">
              {m.topics.map((t) => {
                const ms = mastery[t.code];
                const pct = ms ? ms.estimated_mastery * 100 : 0;
                const practised = ms && ms.total_attempts > 0;
                return (
                  <article key={t.id} className="bg-white rounded-2xl border border-slate-200/80 p-5 space-y-4 shadow-card transition-all duration-200 hover:shadow-lift hover:-translate-y-0.5">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <h3 className="text-sm font-semibold text-slate-900">{t.name}</h3>
                        <p className="text-xs text-slate-600 mt-1 leading-relaxed">{(t.description || '').replaceAll('_', ' ')}</p>
                      </div>
                      <Badge size="sm" variant={t.difficulty_level === 'Beginner' || t.difficulty_level === 'Easy' ? 'success' : t.difficulty_level === 'Advanced' || t.difficulty_level === 'Hard' ? 'danger' : 'warning'}>{t.difficulty_level}</Badge>
                    </div>
                    {practised ? (
                      <ProgressBar value={pct} label={`Estimated mastery · ${ms.total_attempts} attempt${ms.total_attempts === 1 ? '' : 's'}`} />
                    ) : (
                      <p className="text-xs text-slate-500 flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-slate-300" />Not enough evidence yet — no attempts</p>
                    )}
                    {t.prerequisite_codes.length > 0 && <p className="text-2xs text-slate-500">Builds on: {t.prerequisite_codes.join(', ').replaceAll('_', ' ')}</p>}
                    {t.activity_ids.length === 0 && <p className="text-2xs font-medium text-slate-500 pt-1 border-t border-slate-100">Tasks for this topic are coming soon.</p>}
                    <div className={`flex flex-col gap-1.5 ${t.activity_ids.length ? 'pt-1' : ''}`}>
                      
                      {t.activity_ids.map((id) => {
                        const a = problems[id];
                        const isCode = !a || a.activity_type === 'coding_exercise';
                        const Icon = isCode ? Code2 : FileQuestion;
                        return (
                          <Link key={id} to={`/workspace/${id}`} className="group flex items-center gap-2.5 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-800 hover:border-brand-300 hover:bg-brand-50/60 transition-colors">
                            <Icon className="w-4 h-4 text-brand-700 shrink-0" aria-hidden="true" />
                            <span className="flex-1 truncate">{a?.title || `Activity ${id}`}</span>
                            {!isCode && <span className="text-2xs text-slate-500">question</span>}
                            <ChevronRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-brand-700 group-hover:translate-x-0.5 transition-all" aria-hidden="true" />
                          </Link>
                        );
                      })}
                    </div>
                  </article>
                );
              })}
            </div>
          </section>
        ))}
      </div>

      <div className="flex items-center justify-between gap-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-card">
        <div className="flex items-center gap-3">
          <span className="p-2 rounded-xl bg-brand-50 text-brand-700"><ListChecks className="w-5 h-5" aria-hidden="true" /></span>
          <div>
            <p className="text-sm font-semibold text-slate-900">Ready for a timed quick check?</p>
            <p className="text-xs text-slate-600">Short questions across the topics, scored on the server.</p>
          </div>
        </div>
        <Link to="/quiz"><Button size="sm">Start quick check</Button></Link>
      </div>
    </div>
  );
}
