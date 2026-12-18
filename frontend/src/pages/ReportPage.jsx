import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, FileSearch, Info } from 'lucide-react';
import { learnerService } from '../services/learnerService';
import Badge from '../components/ui/Badge';
import ProgressBar from '../components/ui/ProgressBar';

const STATE = {
  STRONG: { label: 'Demonstrated', variant: 'success', note: 'Repeated independent success. Not a permanent label.' },
  DEVELOPING: { label: 'Developing', variant: 'primary', note: 'Some evidence, but inconsistent or incomplete.' },
  NEEDS_ATTENTION: { label: 'Needs attention', variant: 'warning', note: 'Repeated failures on this topic.' },
  INSUFFICIENT_EVIDENCE: { label: 'Insufficient evidence', variant: 'neutral', note: 'Not enough attempts to say.' },
};
const ERR_STATE = {
  POSSIBLE_MISCONCEPTION: { label: 'Possible misconception', variant: 'danger' },
  RECURRING_ERROR: { label: 'Recurring error', variant: 'warning' },
  ONE_OFF_ERROR: { label: 'One-off error', variant: 'neutral' },
};
const REASSESS = { PENDING: 'Reassessment pending', IMPROVED: 'Improved on latest attempt', PERSISTENT: 'Still present on latest attempt' };
const TREND = { UP: '↑ improving', DOWN: '↓ declining', FLAT: '→ flat', NONE: '' };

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

  if (loading) return <p role="status" className="py-20 text-center text-xs text-slate-500">Generating report...</p>;
  if (error || !report) {
    return (
      <div role="alert" className="max-w-md mx-auto py-16 text-center space-y-3">
        <AlertCircle className="w-10 h-10 mx-auto text-rose-500" />
        <h2 className="text-base font-bold text-slate-800">Report unavailable</h2>
        <p className="text-xs text-slate-600">{error}</p>
        <p className="text-2xs text-slate-500">This is a system error, not a result about your work.</p>
      </div>
    );
  }

  if (report.attempt_count === 0) {
    return (
      <div className="max-w-md mx-auto py-16 text-center space-y-3">
        <FileSearch className="w-10 h-10 mx-auto text-slate-500" />
        <h2 className="text-base font-bold text-slate-800">No evidence yet</h2>
        <p className="text-xs text-slate-600">Submit at least one task in the Code Lab and the report will appear here.</p>
        <Link to="/workspace/1" className="text-xs font-medium text-indigo-700">Open the Code Lab</Link>
      </div>
    );
  }

  const evidenced = report.concepts.filter((c) => c.evidence_count > 0);
  const untouched = report.concepts.filter((c) => c.evidence_count === 0);
  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Knowledge-gap report</h1>
          <p className="text-2xs text-slate-500 font-mono">
            Generated {new Date(report.generated_at).toLocaleString()} • {report.diagnostic_version} • {report.attempt_count} attempt(s)
          </p>
        </div>
        <div className="p-4 rounded-xl border border-slate-200 bg-white text-right">
          <p className="text-2xs font-semibold text-slate-500 uppercase tracking-wider">Assessment score</p>
          <p className="text-2xl font-bold text-slate-900">{report.assessment_score}%</p>
          <p className="text-2xs text-slate-500">Mean of latest score per task. Separate from mastery.</p>
        </div>
      </div>

      <p className="flex items-start gap-2 text-2xs text-slate-600 bg-slate-50 border border-slate-200 rounded-lg p-3">
        <Info className="w-4 h-4 shrink-0 text-slate-500" />
        Findings are inferences from your attempts and the failed checks listed as evidence. A failed check is a fact; a
        “possible misconception” is a hypothesis that needs confirming on reassessment.
      </p>

      <section aria-labelledby="concepts-h" className="space-y-3">
        <h2 id="concepts-h" className="text-sm font-bold text-slate-800">Concept findings</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {evidenced.map((c) => {
            const s = STATE[c.diagnosis_state];
            return (
              <div key={c.topic_id} className="bg-white rounded-xl border border-slate-200 p-5 space-y-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold text-slate-900">{c.topic_name}</h3>
                    <p className="text-2xs text-slate-500">{c.module_title}</p>
                  </div>
                  <Badge variant={s.variant} size="sm">{s.label}</Badge>
                </div>
                {c.evidence_count > 0 ? (
                  <ProgressBar value={c.estimated_mastery * 100} label="Estimated mastery" />
                ) : null}
                <p className="text-2xs text-slate-500">
                  {s.note} Evidence: {c.evidence_count} attempt(s){c.supporting_attempt_ids.length > 0 && ` (#${c.supporting_attempt_ids.join(', #')})`}.
                  {' '}{TREND[c.trend]}
                </p>
                {c.change !== 'NONE' && (
                  <p className="text-2xs text-slate-600">
                    First attempt {c.first_score}% → latest {c.latest_score}% ({c.change === 'IMPROVED' ? 'improved' : c.change === 'DECLINED' ? 'declined' : 'unchanged'}).
                  </p>
                )}
                {c.recommended_priority && <Badge variant="warning" size="sm">Reassess: focused practice</Badge>}
              </div>
            );
          })}
        </div>
        {untouched.length > 0 && (
          <details className="text-xs text-slate-600">
            <summary className="cursor-pointer font-medium">Not enough evidence yet ({untouched.length} topics)</summary>
            <ul className="mt-2 grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-1">
              {untouched.map((c) => (
                <li key={c.topic_id}>{c.topic_name} <span className="text-slate-500">· {c.module_title}</span></li>
              ))}
            </ul>
          </details>
        )}
      </section>

      <section aria-labelledby="errors-h" className="space-y-3">
        <h2 id="errors-h" className="text-sm font-bold text-slate-800">Recurring errors and possible misconceptions</h2>
        {report.errors.length === 0 ? (
          <p className="text-xs text-slate-500">No error patterns detected in the evidence so far.</p>
        ) : (
          <div className="space-y-3">
            {report.errors.map((e) => {
              const s = ERR_STATE[e.diagnosis_state];
              return (
                <div key={e.rule_code} className={`rounded-xl border p-5 space-y-2 ${e.diagnosis_state === 'POSSIBLE_MISCONCEPTION' ? 'border-rose-200 bg-rose-50/40' : 'border-slate-200 bg-white'}`}>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm font-semibold text-slate-900">{e.name}</h3>
                    <Badge variant={s.variant} size="sm">{s.label}</Badge>
                    <Badge size="sm">Confidence: {e.confidence}</Badge>
                    {e.faculty_review && <Badge size="sm" variant={e.faculty_review === 'CONFIRMED' ? 'danger' : 'neutral'}>{e.faculty_review === 'CONFIRMED' ? 'Confirmed by faculty' : 'Reviewed by faculty: not a concern'}</Badge>}
                  </div>
                  <p className="text-xs text-slate-700">{e.explanation}</p>
                  <p className="text-xs text-slate-600"><strong>Suggested remedy:</strong> {e.suggested_remedy}</p>
                  <p className="text-2xs text-slate-500">
                    Evidence: attempts #{e.supporting_attempt_ids.join(', #')} across {e.distinct_activities} task(s). {REASSESS[e.reassessment_status]}.
                    {e.diagnosis_state === 'POSSIBLE_MISCONCEPTION' && !e.faculty_review && ' Confirm with a reassessment.'}
                    {e.faculty_note && ` Faculty note: ${e.faculty_note}`}
                  </p>
                </div>
              );
            })}
          </div>
        )}
      </section>

      <section aria-labelledby="next-h" className="space-y-3">
        <h2 id="next-h" className="text-sm font-bold text-slate-800">Next diagnostic priority</h2>
        {report.next_priorities.length === 0 ? (
          <p className="text-xs text-slate-500">
            {evidenced.length} topic(s) have evidence; none currently need a focused reassessment.
          </p>
        ) : (
          <ul className="space-y-2">
            {report.next_priorities.map((p) => (
              <li key={p.topic_code} className="bg-white rounded-lg border border-slate-200 p-3 text-xs">
                <strong>{p.topic_name}</strong> — {p.priority === 'CONFIRM_MISCONCEPTION' ? 'confirm possible misconception' : 'focused reassessment'}. {p.reason}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
