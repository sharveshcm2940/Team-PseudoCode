import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { FileText, FileMagnifyingGlass, Printer } from '@phosphor-icons/react';
import { learnerService } from '../services/learnerService';
import { PageSkeleton } from '../components/ui/Skeleton';
import EmptyState from '../components/ui/EmptyState';
import Button from '../components/ui/Button';
import StampBadge from '../components/ui/StampBadge';
import Toast from '../components/ui/Toast';
import ProgressBar from '../components/ui/ProgressBar';
import CountUp from '../components/ui/CountUp';
import { HandCircle, HighlighterMark } from '../components/ui/Doodles';

const STATE = {
  STRONG: { label: 'DONE', variant: 'success', note: 'Repeated independent success. Not a permanent label.' },
  DEVELOPING: { label: 'DEVELOPING', variant: 'info', note: 'Some evidence, though inconsistent or still incomplete.' },
  NEEDS_ATTENTION: { label: 'NEEDS ATTENTION', variant: 'danger', note: 'Repeated failures recorded on this topic.' },
  INSUFFICIENT_EVIDENCE: { label: 'INSUFFICIENT EVIDENCE', variant: 'neutral', note: 'Not enough attempts yet to draw a conclusion.' },
};

const ERR_STATE = {
  POSSIBLE_MISCONCEPTION: { label: 'POSSIBLE MISCONCEPTION', variant: 'danger' },
  RECURRING_ERROR: { label: 'RECURRING ERROR', variant: 'danger' },
  ONE_OFF_ERROR: { label: 'ONE-OFF ERROR', variant: 'danger' },
};

const REASSESS = {
  PENDING: 'Reassessment pending',
  IMPROVED: 'Improved on latest attempt',
  PERSISTENT: 'Still present on latest attempt',
};

const TREND = { UP: 'improving', DOWN: 'declining', FLAT: 'steady', NONE: '' };

export default function ReportPage() {
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await learnerService.getProfile();
        const res = await learnerService.getReport();
        if (!cancelled) setReport(res.data);
      } catch (err) {
        if (!cancelled) setError(err.message || 'Unable to generate the report.');
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) return <PageSkeleton label="Loading report" />;
  if (error || !report) {
    return (
      <Toast
        tone="error"
        message={`Report unavailable: ${error || 'This is a system error, not a result about your work.'}`}
      />
    );
  }

  if (report.attempt_count === 0) {
    return (
      <div className="max-w-lg pt-4">
        <EmptyState
          icon={FileMagnifyingGlass}
          title="No evidence yet"
          action={
            <Link to="/workspace/1">
              <Button variant="highlighter" size="sm">Open the Code Lab</Button>
            </Link>
          }
        >
          Submit at least one exercise in the Code Lab and your feedback sheet will appear here.
        </EmptyState>
      </div>
    );
  }

  const evidenced = report.concepts.filter((c) => c.evidence_count > 0);
  const untouched = report.concepts.filter((c) => c.evidence_count === 0);

  return (
    <div className="max-w-[900px] space-y-10">
      {/* Pinned report card header */}
      <header className="relative paper-slip p-6 sm:p-8 flex flex-col sm:flex-row sm:items-center justify-between gap-6">
        <span
          aria-hidden="true"
          className="print-hide absolute -top-2.5 left-1/2 -translate-x-1/2 w-20 h-4 bg-highlighter/75 border-[1.5px] border-ink rounded-[2px]"
          style={{ transform: 'translateX(-50%) rotate(-1.5deg)' }}
        />

        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center gap-3">
            <p className="font-mono text-xs text-ink-muted tabular-nums">
              {new Date(report.generated_at).toLocaleDateString()} · {report.attempt_count} attempt(s) · {report.diagnostic_version}
            </p>
            <Button
              variant="secondary"
              size="sm"
              icon={Printer}
              onClick={() => window.print()}
              className="print-hide"
            >
              Print
            </Button>
          </div>

          <div className="flex items-center gap-2.5">
            <FileText size={24} weight="regular" className="text-ink shrink-0" aria-hidden="true" />
            <h1 className="font-heading text-3xl sm:text-4xl font-bold text-ink">
              Feedback report
            </h1>
          </div>

          <p className="text-sm text-ink-muted max-w-md leading-relaxed">
            Findings are drawn strictly from your attempts. A failed check is a fact; a &ldquo;possible misconception&rdquo; is a hypothesis until reassessment confirms it.
          </p>
        </div>

        <div className="sm:text-right shrink-0 space-y-2.5">
          <p className="font-heading text-6xl font-bold text-ink tabular-nums leading-none">
            <HandCircle>
              <CountUp value={Math.round(report.assessment_score ?? 0)} suffix="%" />
            </HandCircle>
          </p>
          <p className="text-xs text-ink-muted max-w-[210px] sm:ml-auto leading-snug">
            Average of latest score per task. Separate from mastery.
          </p>
        </div>
      </header>

      {/* Concept findings as slips */}
      <section aria-labelledby="concepts-h" className="space-y-4">
        <h2 id="concepts-h" className="font-heading text-2xl font-bold text-ink pb-2 ink-rule-b">
          Concept findings
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {evidenced.map((c) => {
            const s = STATE[c.diagnosis_state] || STATE.INSUFFICIENT_EVIDENCE;
            return (
              <article key={c.topic_id} className="paper-slip p-5 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="font-heading text-lg font-bold text-ink leading-snug">
                      {c.topic_name}
                    </h3>
                    <p className="font-mono text-[11px] text-ink-muted">{c.module_title}</p>
                  </div>
                  <StampBadge variant={s.variant} tilt="right" className="shrink-0">
                    {s.label}
                  </StampBadge>
                </div>

                <ProgressBar value={c.estimated_mastery * 100} label="Estimated mastery" height="h-[6px]" />

                <p className="text-sm text-ink-muted leading-relaxed">
                  {s.note} Evidence: {c.evidence_count} attempt{c.evidence_count === 1 ? '' : 's'}
                  {c.supporting_attempt_ids.length > 0 && ` (#${c.supporting_attempt_ids.join(', #')})`}
                  {TREND[c.trend] ? ` · ${TREND[c.trend]}` : ''}.
                  {c.change !== 'NONE' && (
                    <> {c.first_score}% → {c.latest_score}% ({c.change.toLowerCase()}).</>
                  )}
                </p>

                {c.recommended_priority && (
                  <StampBadge variant="danger" tilt="left">REASSESS</StampBadge>
                )}
              </article>
            );
          })}
        </div>

        {untouched.length > 0 && (
          <details className="paper-slip-muted px-5 py-3 text-sm text-ink-muted">
            <summary className="cursor-pointer font-semibold text-ink">
              Not started yet ({untouched.length} topics)
            </summary>
            <ul className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-x-8 gap-y-1.5 text-sm">
              {untouched.map((c) => (
                <li key={c.topic_id}>
                  <span className="text-ink">{c.topic_name}</span>{' '}
                  <span className="text-xs">· {c.module_title}</span>
                </li>
              ))}
            </ul>
          </details>
        )}
      </section>

      {/* Recurring errors and possible misconceptions */}
      <section aria-labelledby="errors-h" className="space-y-4">
        <div className="flex flex-wrap items-baseline justify-between gap-3 pb-2 ink-rule-b">
          <h2 id="errors-h" className="font-heading text-2xl font-bold text-ink">
            Recurring errors and possible misconceptions
          </h2>
          <span className="font-hand text-xl font-semibold text-pen-red-text leading-none">
            a hypothesis, not a verdict
          </span>
        </div>

        {report.errors.length === 0 ? (
          <p className="text-sm text-ink-muted">No error patterns detected in the evidence so far.</p>
        ) : (
          <div className="space-y-4">
            {report.errors.map((e) => {
              const s = ERR_STATE[e.diagnosis_state] || ERR_STATE.ONE_OFF_ERROR;
              return (
                <article key={e.rule_code} className="paper-slip p-5 space-y-3.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-heading text-lg font-bold text-ink">{e.name}</h3>
                    <StampBadge variant={s.variant} tilt="left">{s.label}</StampBadge>
                    <StampBadge variant="neutral" tilt="none">CONF: {e.confidence}</StampBadge>
                    {e.faculty_review && (
                      <StampBadge variant={e.faculty_review === 'CONFIRMED' ? 'danger' : 'info'} tilt="right">
                        {e.faculty_review === 'CONFIRMED' ? 'CONFIRMED' : 'DISMISSED'}
                      </StampBadge>
                    )}
                  </div>

                  <p className="text-[15px] text-ink leading-relaxed">{e.explanation}</p>

                  <div className="paper-slip-muted p-4 space-y-1.5">
                    <p className="font-heading text-sm font-bold text-ink">
                      <HighlighterMark>Suggested remedy</HighlighterMark>
                    </p>
                    <p className="text-sm text-ink leading-relaxed">{e.suggested_remedy}</p>
                  </div>

                  <p className="font-mono text-xs text-ink-muted tabular-nums">
                    Evidence: attempts #{e.supporting_attempt_ids.join(', #')} across {e.distinct_activities} task(s). {REASSESS[e.reassessment_status]}.
                    {e.faculty_note && ` Faculty note: ${e.faculty_note}`}
                  </p>
                </article>
              );
            })}
          </div>
        )}
      </section>

      {/* Next focus */}
      <section aria-labelledby="next-h" className="space-y-3">
        <h2 id="next-h" className="font-heading text-2xl font-bold text-ink pb-2 ink-rule-b">
          Where to focus next
        </h2>
        {report.next_priorities.length === 0 ? (
          <p className="text-sm text-ink-muted">
            {evidenced.length} topic(s) have evidence so far; none currently require a focused reassessment.
          </p>
        ) : (
          <ol className="paper-slip divide-y divide-hairline">
            {report.next_priorities.map((p, i) => (
              <li key={p.topic_code} className="p-4 flex items-baseline gap-4 text-sm">
                <span className="font-heading font-bold text-ink tabular-nums px-1.5 py-0.5 bg-highlighter border border-ink rounded-[3px] text-xs shrink-0">
                  {String(i + 1).padStart(2, '0')}
                </span>
                <div>
                  <strong className="font-semibold text-ink">{p.topic_name}</strong>{' '}
                  <span className="text-ink-muted">
                    — {p.priority === 'CONFIRM_MISCONCEPTION' ? 'confirm possible misconception' : 'focused reassessment'}.{' '}
                    {p.reason}
                  </span>
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}
