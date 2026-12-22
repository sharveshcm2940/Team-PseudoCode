import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { Timer, ListChecks } from '@phosphor-icons/react';
import { curriculumService } from '../services/curriculumService';
import { assessmentService } from '../services/assessmentService';
import QuestionView from '../components/assessment/QuestionView';
import { PageSkeleton } from '../components/ui/Skeleton';
import Button from '../components/ui/Button';
import StampBadge from '../components/ui/StampBadge';
import Toast from '../components/ui/Toast';
import { HighlighterMark } from '../components/ui/Doodles';

const QUESTION_TYPES = ['mcq', 'multi_select', 'output_prediction', 'debugging', 'scenario'];
const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
const TICKET_SHELL =
  'bg-paper-card border-[1.5px] border-ink border-l-[6px] border-l-pen-red rounded-[var(--radius-card)] shadow-[var(--shadow-slip)]';

export default function QuizPage() {
  const [items, setItems] = useState([]);
  const [session, setSession] = useState(null);
  const [remaining, setRemaining] = useState(null);
  const [index, setIndex] = useState(0);
  const [detail, setDetail] = useState(null);
  const [results, setResults] = useState({});
  const [baseCorrect, setBaseCorrect] = useState(0);
  const [answered, setAnswered] = useState(false);
  const [timeUp, setTimeUp] = useState(false);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState(null);
  const endAt = useRef(null);

  useEffect(() => {
    curriculumService
      .getProblems()
      .then((r) => setItems(r.data.filter((p) => QUESTION_TYPES.includes(p.activity_type))))
      .catch((e) => setError(e.message || 'Unable to load questions.'))
      .finally(() => setLoading(false));
  }, []);

  const start = async () => {
    setStarting(true);
    setError(null);
    try {
      const res = await assessmentService.startSession();
      const s = res.data;
      endAt.current = Date.now() + s.seconds_remaining * 1000;
      setSession(s);
      setRemaining(s.seconds_remaining);
      const done = new Set(s.answered_activity_ids);
      setItems((all) => [...all.filter((p) => done.has(p.id)), ...all.filter((p) => !done.has(p.id))]);
      setIndex(done.size);
      setBaseCorrect(s.correct_count || 0);
      setResults({});
      if (s.finished) setTimeUp(true);
    } catch (e) {
      setError(e.message || 'Could not start the quiz.');
    } finally {
      setStarting(false);
    }
  };

  useEffect(() => {
    if (!session || timeUp) return undefined;
    const t = setInterval(() => {
      const left = Math.max(0, Math.round((endAt.current - Date.now()) / 1000));
      setRemaining(left);
      if (left === 0) {
        setTimeUp(true);
        assessmentService.finishSession(session.session_id).catch(() => {});
      }
    }, 500);
    return () => clearInterval(t);
  }, [session, timeUp]);

  const current = session && !timeUp ? items[index] : null;
  useEffect(() => {
    if (!current) return undefined;
    let cancelled = false;
    setDetail(null);
    setAnswered(false);
    curriculumService
      .getProblemDetail(current.id)
      .then((r) => !cancelled && setDetail(r.data))
      .catch((e) => !cancelled && setError(e.message || 'Unable to load the question.'));
    return () => {
      cancelled = true;
    };
  }, [current?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (loading) {
    return (
      <div className="max-w-[680px] mx-auto">
        <PageSkeleton label="Loading quiz" cards={0} />
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="max-w-[680px] mx-auto py-10">
        <Toast tone="info" message={error || 'No quiz questions are available yet.'} />
      </div>
    );
  }

  if (!session) {
    return (
      <div className="max-w-[680px] mx-auto py-6">
        <div className={`${TICKET_SHELL} p-7 sm:p-8 space-y-6`}>
          <div className="space-y-2 pb-5 ink-rule-b">
            <div className="flex items-center gap-2">
              <ListChecks size={20} weight="regular" className="text-ink" aria-hidden="true" />
              <StampBadge variant="primary" tilt="left">TIMED</StampBadge>
            </div>
            <h1 className="font-heading text-3xl sm:text-4xl font-bold text-ink">
              <HighlighterMark>Quick check</HighlighterMark>
            </h1>
            <p className="text-base text-ink-muted leading-relaxed">
              {items.length} questions, one at a time. The timer is kept on the server, and each question accepts one answer.
            </p>
          </div>

          <dl className="divide-y divide-hairline text-sm">
            <div className="py-2.5 flex justify-between gap-4">
              <dt className="text-ink-muted">Formats</dt>
              <dd className="font-mono text-xs text-ink">MCQ · Multi · Output · Debug · Scenario</dd>
            </div>
            <div className="py-2.5 flex justify-between gap-4">
              <dt className="text-ink-muted">Unanswered items</dt>
              <dd className="font-mono text-xs text-ink">Missing, not wrong</dd>
            </div>
            <div className="py-2.5 flex justify-between gap-4">
              <dt className="text-ink-muted">Grading</dt>
              <dd className="font-mono text-xs text-ink">Server-side</dd>
            </div>
          </dl>

          {error && <Toast tone="error" message={error} />}

          <Button variant="highlighter" size="lg" onClick={start} loading={starting}>
            {starting ? 'Starting...' : 'Start'}
          </Button>
        </div>
      </div>
    );
  }

  const finished = timeUp || index >= items.length;
  const correct = baseCorrect + Object.values(results).filter(Boolean).length;
  const answeredCount = Math.min(index, items.length);
  const currentNumber = finished ? answeredCount : index + 1;
  const pct = (currentNumber / items.length) * 100;
  const lowTime = remaining !== null && remaining < 120;

  return (
    <div className="max-w-[680px] mx-auto py-3">
      <div className={`${TICKET_SHELL} overflow-hidden`}>
        {/* Printed exam sheet header row */}
        <header className="px-6 sm:px-8 py-5 bg-paper-muted ink-rule-b space-y-3.5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h1 className="font-heading text-2xl font-bold text-ink leading-none">
              Quick check
            </h1>
            <div className="flex items-center gap-2">
              {lowTime && <StampBadge variant="danger" tilt="left">DUE</StampBadge>}
              <span
                aria-live="off"
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[4px] border-[1.5px] font-mono text-xs font-semibold tabular-nums ${
                  lowTime
                    ? 'bg-pen-red-tint border-pen-red text-pen-red-text'
                    : 'bg-paper-card border-ink text-ink'
                }`}
              >
                <Timer size={14} weight="regular" aria-hidden="true" />
                {fmt(remaining ?? 0)}
              </span>
            </div>
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between font-mono text-xs text-ink tabular-nums">
              <span className="font-semibold">
                {finished
                  ? `${answeredCount} / ${items.length} answered`
                  : `Question ${currentNumber} / ${items.length}`}
              </span>
              <span className="text-ink-muted">{Math.round(pct)}%</span>
            </div>
            <div
              className="h-[6px] w-full bg-paper-card border-[1.5px] border-ink rounded-[2px] overflow-hidden"
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={items.length}
              aria-valuenow={answeredCount}
            >
              <div
                className="h-full bg-highlighter transition-all duration-[var(--duration-normal)] ease-out"
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>
        </header>

        <div className="p-6 sm:p-8 space-y-5">
          {error && <Toast tone="error" message={error} />}

          {finished ? (
            <div className="space-y-4">
              <StampBadge variant="success" tilt="right">DONE</StampBadge>
              <h2 className="font-heading text-3xl font-bold text-ink">
                {timeUp ? 'Time is up' : 'Quick check complete'}
              </h2>
              <p className="text-base text-ink-muted tabular-nums">
                {correct} correct out of {answeredCount} answered
                {timeUp && answeredCount < items.length
                  ? ` (${items.length - answeredCount} unanswered, not counted as wrong)`
                  : ''}
                .
              </p>
              <Link to="/report" className="inline-block pt-1">
                <Button variant="highlighter">View knowledge report</Button>
              </Link>
            </div>
          ) : !detail ? (
            <p role="status" className="py-10 font-mono text-xs text-ink-muted">
              Loading question...
            </p>
          ) : (
            <div className="space-y-5">
              <QuestionView
                key={detail.id}
                problem={detail}
                sessionId={session.session_id}
                embedded
                onResult={(r) => {
                  setResults((x) => ({ ...x, [detail.id]: r.is_correct }));
                  setAnswered(true);
                }}
                onError={(err) => {
                  if (err?.status === 409) setTimeUp(true);
                }}
              />
              {answered && (
                <div className="flex justify-end pt-2 hairline-t">
                  <Button
                    variant="primary"
                    onClick={() => {
                      if (index + 1 >= items.length) {
                        assessmentService.finishSession(session.session_id).catch(() => {});
                      }
                      setIndex((i) => i + 1);
                    }}
                  >
                    {index + 1 === items.length ? 'Finish' : 'Next question'}
                  </Button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
