import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, CaretRight, ListChecks } from '@phosphor-icons/react';
import { curriculumService } from '../services/curriculumService';
import { learnerService } from '../services/learnerService';
import StatCard from '../components/ui/StatCard';
import StampBadge from '../components/ui/StampBadge';
import Button from '../components/ui/Button';
import PenCheckbox from '../components/ui/PenCheckbox';
import Toast from '../components/ui/Toast';
import { PageSkeleton } from '../components/ui/Skeleton';
import {
  BookStackDoodle,
  NotebookDoodle,
  PencilDoodle,
  CoffeeCupDoodle,
  HighlighterMark,
} from '../components/ui/Doodles';
import { useAuth } from '../components/auth/AuthContext';

function getGreeting() {
  const hour = new Date().getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 18) return 'Good afternoon';
  return 'Good evening';
}

function formatLevel(level) {
  if (!level) return 'BEGINNER';
  return String(level).toUpperCase();
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [course, setCourse] = useState(null);
  const [mastery, setMastery] = useState({});
  const [problems, setProblems] = useState({});
  const [checkedTasks, setCheckedTasks] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await learnerService.getProfile();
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
      <Toast
        tone="error"
        message={`Could not load the course: ${error || 'Check that the backend is running.'}`}
      />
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
    ? Math.round((attempted.reduce((n, m) => n + m.estimated_mastery, 0) / attempted.length) * 100)
    : null;
  const activityCount = course.topics.reduce((n, t) => n + t.activity_ids.length, 0);

  const withTasks = course.topics.filter((t) => t.activity_ids.length > 0);
  const fresh = withTasks.find((t) => !(mastery[t.code]?.total_attempts > 0));
  const weakest = [...withTasks].sort(
    (a, b) => (mastery[a.code]?.estimated_mastery ?? 1) - (mastery[b.code]?.estimated_mastery ?? 1)
  )[0];
  const next = fresh || weakest;
  const nextActivity = next && problems[next.activity_ids[0]];
  const firstName = (user?.fullName || '').trim().split(/\s+/)[0] || 'learner';

  const toggleCheck = (id) =>
    setCheckedTasks((prev) => ({ ...prev, [id]: !prev[id] }));

  return (
    <div className="space-y-12">
      {/* Greeting + torn-ticket "Start here" slip */}
      <section className="space-y-6">
        <div className="space-y-1.5">
          <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
            Contents · {course.course_name}
          </p>
          <h1 className="font-heading text-3xl sm:text-4xl font-bold text-ink leading-[1.12] max-w-2xl">
            {getGreeting()}, {firstName}.{' '}
            <HighlighterMark>Let&apos;s finish today&apos;s practice.</HighlighterMark>
          </h1>
        </div>

        {next && (
          <div className="bg-paper-card border-[1.5px] border-ink border-l-[6px] border-l-pen-red rounded-[var(--radius-card)] shadow-[var(--shadow-slip)] p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-5">
            <div className="space-y-1.5 min-w-0">
              <div className="flex items-center gap-2.5 flex-wrap">
                <StampBadge variant="danger" tilt="left">START HERE</StampBadge>
                <span className="font-mono text-xs text-ink-muted">
                  {fresh ? 'Next unstarted activity' : 'Recommended review'}
                </span>
              </div>
              <p className="font-heading text-xl sm:text-2xl font-bold text-ink leading-snug">
                {nextActivity?.title || next.name}
              </p>
              <p className="text-sm text-ink-muted">
                Topic: <span className="text-ink font-medium">{next.name}</span>
              </p>
            </div>

            <div className="sm:border-l-[1.5px] sm:border-dashed sm:border-hairline sm:pl-6 shrink-0">
              <Link to={`/workspace/${next.activity_ids[0]}`}>
                <Button variant="highlighter" size="lg">
                  <span className="inline-flex items-center gap-1.5">
                    Open task
                    <ArrowRight size={16} weight="regular" aria-hidden="true" />
                  </span>
                </Button>
              </Link>
            </div>
          </div>
        )}
      </section>

      {/* 4 KPI slips with count-up numbers + small doodles */}
      <section aria-label="Course overview statistics" className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Topics"
          value={course.topics.length}
          subtitle={`Across ${modules.length} modules`}
          doodle={<BookStackDoodle size={34} />}
        />
        <StatCard
          title="Activities"
          value={activityCount}
          subtitle="Labs & quick checks"
          doodle={<NotebookDoodle size={32} />}
        />
        <StatCard
          title="Attempts"
          value={totalAttempts}
          subtitle={`${attempted.length} topic(s) practised`}
          doodle={<PencilDoodle size={32} />}
        />
        <StatCard
          title="Avg. estimated mastery"
          value={avgEstimate === null ? '—' : avgEstimate}
          suffix="%"
          subtitle={avgEstimate === null ? 'No attempts yet' : 'Across practised topics'}
          doodle={<CoffeeCupDoodle size={32} />}
        />
      </section>

      {/* 12 modules as notebook contents sections */}
      <div className="space-y-12">
        {modules.map((m) => (
          <section key={m.number} aria-labelledby={`mod-${m.number}`} className="space-y-4">
            <div className="flex items-baseline justify-between gap-4 pb-2.5 ink-rule-b">
              <div className="flex items-baseline gap-3 min-w-0">
                <span className="font-heading text-3xl font-bold text-ink tabular-nums leading-none shrink-0">
                  {String(m.number).padStart(2, '0')}
                </span>
                <h2 id={`mod-${m.number}`} className="font-heading text-xl sm:text-2xl font-bold text-ink leading-snug">
                  {m.title.replace(/^Module \d+:\s*/, '')}
                </h2>
              </div>
              <span className="font-mono text-xs text-ink-muted shrink-0 tabular-nums">
                {m.topics.length} topic{m.topics.length === 1 ? '' : 's'}
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 items-start">
              {m.topics.map((t) => {
                const ms = mastery[t.code];
                const pct = ms ? Math.min(100, Math.max(0, ms.estimated_mastery * 100)) : 0;
                const practised = Boolean(ms && ms.total_attempts > 0);
                const levelText = formatLevel(t.difficulty_level);
                const levelVariant = /intermediate|advanced/i.test(t.difficulty_level || '')
                  ? 'info'
                  : 'neutral';

                return (
                  <article
                    key={t.id}
                    className={`flex flex-col overflow-hidden ${
                      practised ? 'paper-slip' : 'paper-slip-muted'
                    }`}
                  >
                    {/* Header strip: highlighter yellow for in-progress topics, quiet hairline for untouched */}
                    <div
                      className={`px-4 py-2.5 flex items-center justify-between gap-2 ${
                        practised ? 'bg-highlighter ink-rule-b' : 'hairline-b'
                      }`}
                    >
                      <StampBadge variant={levelVariant} tilt="left">
                        {levelText}
                      </StampBadge>
                      {practised ? (
                        <span className="font-mono text-[11px] font-semibold text-ink uppercase tracking-wider">
                          In progress
                        </span>
                      ) : (
                        <span className="font-hand text-[17px] font-semibold text-ink-muted leading-none">
                          No attempts yet
                        </span>
                      )}
                    </div>

                    <div className="p-4 flex-1 flex flex-col gap-3.5">
                      <div className="space-y-1">
                        <h3 className="font-heading text-lg font-bold text-ink leading-snug">
                          {t.name}
                        </h3>
                        {t.prerequisite_codes.length > 0 && (
                          <p className="text-xs text-ink-muted leading-snug">
                            Builds on: {t.prerequisite_codes.join(', ').replaceAll('_', ' ')}
                          </p>
                        )}
                      </div>

                      {/* 6px ink-outlined mastery bar with highlighter fill */}
                      <div className="space-y-1">
                        <div className="flex items-center justify-between font-mono text-[11px] text-ink-muted tabular-nums">
                          <span>Estimated mastery</span>
                          <span className="font-semibold text-ink">
                            {practised ? `${pct.toFixed(0)}%` : '0%'}
                          </span>
                        </div>
                        <div
                          role="progressbar"
                          aria-valuenow={practised ? Math.round(pct) : 0}
                          aria-valuemin={0}
                          aria-valuemax={100}
                          aria-label={`${t.name} estimated mastery`}
                          className="h-[6px] w-full bg-paper-card border-[1.5px] border-ink rounded-[2px] overflow-hidden"
                        >
                          <div
                            className="h-full bg-highlighter transition-all duration-[var(--duration-normal)] ease-out"
                            style={{ width: `${practised ? pct : 0}%` }}
                          />
                        </div>
                      </div>

                      {/* Activities list with PenCheckbox, task title, and "code" / "question" label */}
                      {t.activity_ids.length > 0 ? (
                        <ul className="mt-auto pt-2.5 hairline-t space-y-2">
                          {t.activity_ids.map((id) => {
                            const a = problems[id];
                            const isCode = !a || a.activity_type === 'coding_exercise';
                            return (
                              <li key={id} className="flex items-start gap-2.5">
                                <PenCheckbox
                                  id={`task-check-${id}`}
                                  checked={Boolean(checkedTasks[id])}
                                  onChange={() => toggleCheck(id)}
                                  aria-label={`Mark ${a?.title || `Activity ${id}`} as reviewed`}
                                  className="mt-0.5"
                                />
                                <Link
                                  to={`/workspace/${id}`}
                                  className="group flex-1 min-w-0 flex items-start justify-between gap-2 text-sm text-ink hover:text-sky-blue transition-colors duration-[var(--duration-fast)]"
                                >
                                  <span className="font-medium leading-snug group-hover:underline">
                                    {a?.title || `Activity ${id}`}
                                  </span>
                                  <span className="font-mono text-[10px] uppercase tracking-wider text-ink-muted shrink-0 pt-0.5 inline-flex items-center gap-0.5">
                                    {isCode ? 'code' : 'question'}
                                    <CaretRight size={11} weight="regular" aria-hidden="true" />
                                  </span>
                                </Link>
                              </li>
                            );
                          })}
                        </ul>
                      ) : (
                        <p className="mt-auto pt-2.5 hairline-t font-hand text-base text-ink-muted leading-none">
                          tasks coming soon
                        </p>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          </section>
        ))}
      </div>

      {/* Closing quick-check banner */}
      <section className="paper-slip-muted p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <ListChecks size={22} weight="regular" className="text-ink mt-0.5 shrink-0" aria-hidden="true" />
          <div>
            <p className="font-heading text-lg font-bold text-ink">Ready for a timed quick check?</p>
            <p className="text-sm text-ink-muted">
              Short conceptual questions across the syllabus, timed and scored on the server.
            </p>
          </div>
        </div>
        <Link to="/quiz" className="shrink-0">
          <Button variant="primary" size="md">Start quick check</Button>
        </Link>
      </section>
    </div>
  );
}
