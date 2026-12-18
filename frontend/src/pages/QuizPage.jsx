import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, ListChecks, Timer } from 'lucide-react';
import { curriculumService } from '../services/curriculumService';
import { assessmentService } from '../services/assessmentService';
import QuestionView from '../components/assessment/QuestionView';
import { PageSkeleton } from '../components/ui/Skeleton';
import Button from '../components/ui/Button';

const QUESTION_TYPES = ['mcq', 'multi_select', 'output_prediction', 'debugging', 'scenario'];
const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;

/** Timed quiz: one question at a time. The server owns the clock and rejects late or repeated answers. */
export default function QuizPage() {
  const [items, setItems] = useState([]);
  const [session, setSession] = useState(null);
  const [remaining, setRemaining] = useState(null);
  const [index, setIndex] = useState(0);
  const [detail, setDetail] = useState(null);
  const [results, setResults] = useState({});
  const [answered, setAnswered] = useState(false);
  const [timeUp, setTimeUp] = useState(false);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState(null);
  const endAt = useRef(null);

  useEffect(() => {
    curriculumService.getProblems()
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
      // Resume: skip questions this session already answered.
      const done = new Set(s.answered_activity_ids);
      setItems((all) => [...all.filter((p) => done.has(p.id)), ...all.filter((p) => !done.has(p.id))]);
      setIndex(done.size);
      setResults({});
      if (s.finished) setTimeUp(true);
    } catch (e) {
      setError(e.message || 'Could not start the quiz.');
    } finally {
      setStarting(false);
    }
  };

  // Countdown. The server is still the authority; this only drives the display and ends the UI.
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
    curriculumService.getProblemDetail(current.id)
      .then((r) => !cancelled && setDetail(r.data))
      .catch((e) => !cancelled && setError(e.message || 'Unable to load the question.'));
    return () => { cancelled = true; };
  }, [current?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (loading) return <PageSkeleton label="Loading quiz" cards={0} />;
  if (items.length === 0) return <p className="py-20 text-center text-xs text-slate-500">{error || 'No quiz questions are available yet.'}</p>;

  if (!session) {
    return (
      <div className="max-w-xl mx-auto bg-white rounded-3xl border border-slate-200/80 shadow-lift p-8 space-y-5 text-center mt-6">
        <span className="inline-flex p-3 rounded-2xl bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-100"><ListChecks className="w-7 h-7" aria-hidden="true" /></span>
        <h1 className="text-2xl font-semibold text-slate-900">Quick check</h1>
        <p className="text-sm text-slate-700">{items.length} questions, one at a time. The timer is kept by the server, and each question can be answered once.</p>
        {error && <p role="alert" className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded p-2">{error}</p>}
        <Button size="lg" onClick={start} loading={starting}>{starting ? 'Starting' : 'Start'}</Button>
      </div>
    );
  }

  const finished = timeUp || index >= items.length;
  const correct = Object.values(results).filter(Boolean).length;
  const answeredCount = Math.min(index, items.length);
  const pct = (answeredCount / items.length) * 100;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2"><ListChecks className="w-5 h-5 text-brand-700" />Quick check</h1>
          <div className="flex items-center gap-4 text-xs font-mono text-slate-600">
            <span aria-live="off" className={`flex items-center gap-1 ${remaining < 60 ? 'text-rose-600 font-bold' : ''}`}><Timer className="w-4 h-4" />{fmt(remaining ?? 0)}</span>
            <span>{finished ? answeredCount : index + 1} / {items.length}</span>
          </div>
        </div>
        <div className="h-2 rounded-full bg-slate-200 overflow-hidden" role="progressbar" aria-valuemin={0} aria-valuemax={items.length} aria-valuenow={answeredCount}>
          <div className="h-2 bg-gradient-to-r from-brand-500 to-brand-700 rounded-full transition-all duration-500" style={{ width: `${pct}%` }} />
        </div>
      </div>

      {error && <p role="alert" className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded p-2">{error}</p>}

      {finished ? (
        <div className="bg-white rounded-3xl border border-slate-200/80 shadow-lift p-8 space-y-3 text-center">
          <h2 className="text-base font-bold text-slate-900">{timeUp ? 'Time is up' : 'Finished'}</h2>
          <p className="text-sm text-slate-700">{correct} correct out of {answeredCount} answered{timeUp && answeredCount < items.length ? ` (${items.length - answeredCount} unanswered, not counted as wrong)` : ''}.</p>
          <p className="text-2xs text-slate-500">Your report includes this evidence. Unanswered questions are treated as missing, not as failures.</p>
          <Link to="/report"><Button>View knowledge report</Button></Link>
        </div>
      ) : !detail ? (
        <p role="status" className="py-10 text-center text-xs text-slate-500">Loading question...</p>
      ) : (
        <>
          <QuestionView
            key={detail.id}
            problem={detail}
            sessionId={session.session_id}
            onResult={(r) => { setResults((x) => ({ ...x, [detail.id]: r.is_correct })); setAnswered(true); }}
            onError={(err) => { if (err?.status === 409) setTimeUp(true); }}
          />
          {answered && (
            <div className="flex justify-end">
              <Button
                onClick={() => {
                  if (index + 1 >= items.length) assessmentService.finishSession(session.session_id).catch(() => {});
                  setIndex((i) => i + 1);
                }}
              >
                {index + 1 === items.length ? 'Finish' : 'Next question'}
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
