import React, { useState, useEffect, useCallback } from 'react';
import { DownloadSimple, Users, LockSimple } from '@phosphor-icons/react';
import { facultyService, getFacultyKey, setFacultyKey } from '../services/facultyService';
import Button from '../components/ui/Button';
import PageHeader from '../components/ui/PageHeader';
import StampBadge from '../components/ui/StampBadge';
import Toast from '../components/ui/Toast';
import PenCheckbox from '../components/ui/PenCheckbox';

const pct = (v) => (v === null || v === undefined ? '–' : `${Math.round(v * 100)}%`);

export default function FacultyPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [keyInput, setKeyInput] = useState(getFacultyKey());
  const [selected, setSelected] = useState(null);
  const [report, setReport] = useState(null);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [activities, setActivities] = useState([]);
  const [limit, setLimit] = useState('');
  const [notice, setNotice] = useState(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const res = await facultyService.overview();
      setData(res.data);
      const [acts, qs] = await Promise.all([
        facultyService.listActivities(),
        facultyService.getQuizSettings(),
      ]);
      setActivities(acts.data);
      setLimit(String(qs.data.time_limit_minutes));
    } catch (e) {
      setData(null);
      setError(
        e.status === 403
          ? 'Access denied. Enter the faculty key.'
          : e.message || 'Unable to load the overview.'
      );
    }
  }, []);
  useEffect(() => {
    load();
  }, [load]);

  const openStudent = async (row) => {
    setSelected(row);
    setReport(null);
    try {
      setReport((await facultyService.studentReport(row.learner_id)).data);
    } catch (e) {
      setError(e.message);
    }
  };

  const saveLimit = async () => {
    setBusy(true);
    setNotice(null);
    try {
      await facultyService.setQuizSettings(Number(limit));
      setNotice('Time limit saved. Applies to quizzes started from now on.');
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const toggleCheck = async (activity, checkId) => {
    const hidden = new Set(activity.checks.filter((c) => c.hidden).map((c) => c.id));
    if (hidden.has(checkId)) hidden.delete(checkId);
    else hidden.add(checkId);
    setBusy(true);
    try {
      await facultyService.setVisibility(activity.id, [...hidden]);
      setActivities((await facultyService.listActivities()).data);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const review = async (ruleCode, decision) => {
    setBusy(true);
    try {
      await facultyService.review(selected.learner_id, {
        ruleCode,
        decision,
        note: note || null,
      });
      setNote('');
      setReport((await facultyService.studentReport(selected.learner_id)).data);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-9">
      <PageHeader
        icon={Users}
        title="Instructor gradebook"
        meta="Faculty oversight · findings are inferences, not verdicts"
        description="Class patterns, individual dossiers, review of automated findings, and assessment controls."
        actions={
          <Button
            variant="secondary"
            size="sm"
            icon={DownloadSimple}
            disabled={!data}
            onClick={() => facultyService.downloadCsv().catch((e) => setError(e.message))}
          >
            Export CSV
          </Button>
        }
      />

      <form
        className="paper-slip p-5 max-w-md space-y-3.5"
        onSubmit={(e) => {
          e.preventDefault();
          setFacultyKey(keyInput);
          load();
        }}
      >
        <div className="flex items-center justify-between gap-2 pb-2.5 ink-rule-b">
          <div className="flex items-center gap-2">
            <LockSimple size={18} weight="regular" className="text-ink shrink-0" aria-hidden="true" />
            <span className="font-heading text-base font-bold text-ink">Faculty access</span>
          </div>
          <StampBadge variant="primary" tilt="right">FACULTY</StampBadge>
        </div>

        <div className="flex flex-wrap items-end gap-2.5">
          <label className="flex-1 min-w-[200px] text-xs font-medium text-ink space-y-1">
            <span>Faculty key (kept for this tab only)</span>
            <input
              type="password"
              value={keyInput}
              onChange={(e) => setKeyInput(e.target.value)}
              autoComplete="off"
              className="block w-full px-3 py-1.5 text-sm bg-paper-card"
            />
          </label>
          <Button type="submit" size="sm" variant="primary">
            Unlock
          </Button>
        </div>
      </form>

      {error && <Toast tone="error" message={error} onDismiss={() => setError(null)} />}

      {data && (
        <>
          <section aria-labelledby="gaps-h" className="paper-slip overflow-hidden">
            <div className="px-5 py-3 bg-paper-muted ink-rule-b flex items-center justify-between">
              <h2 id="gaps-h" className="font-heading text-lg font-bold text-ink">
                Recurring gaps
              </h2>
              <StampBadge variant="warning" tilt="right">CLASS</StampBadge>
            </div>
            {data.recurring_gaps.length === 0 ? (
              <p className="p-5 text-sm text-ink-muted">No recurring error patterns yet.</p>
            ) : (
              <ul className="divide-y divide-hairline">
                {data.recurring_gaps.map((g) => (
                  <li key={g.rule_code} className="px-5 py-3 flex flex-wrap items-center justify-between gap-3">
                    <span className="font-medium text-sm text-ink">{g.name}</span>
                    <div className="flex items-center gap-2 shrink-0 tabular-nums">
                      <StampBadge variant="info" tilt="none">
                        {g.learners_affected} learner{g.learners_affected === 1 ? '' : 's'}
                      </StampBadge>
                      <StampBadge variant="danger" tilt="right">
                        {g.total_occurrences}×
                      </StampBadge>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section aria-labelledby="topics-h" className="paper-slip overflow-hidden">
            <div className="px-5 py-3 bg-paper-muted ink-rule-b">
              <h2 id="topics-h" className="font-heading text-lg font-bold text-ink">
                Topics by estimated mastery
              </h2>
            </div>
            {data.topics.length === 0 ? (
              <p className="p-5 text-sm text-ink-muted">No attempts yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="font-mono text-[11px] uppercase tracking-wider text-ink-muted ink-rule-b bg-paper/60">
                    <tr>
                      <th className="py-2.5 px-4 font-semibold">Topic</th>
                      <th className="py-2.5 px-4 font-semibold text-right">Learners</th>
                      <th className="py-2.5 px-4 font-semibold text-right">Avg. mastery</th>
                      <th className="py-2.5 px-4 font-semibold text-right">Need attention</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-hairline">
                    {data.topics.map((t) => (
                      <tr key={t.topic_code} className="hover:bg-paper-muted/50">
                        <td className="py-2 px-4 font-medium text-ink">{t.topic_name}</td>
                        <td className="py-2 px-4 font-mono text-xs tabular-nums text-right">{t.learners_attempted}</td>
                        <td className="py-2 px-4 font-mono text-xs tabular-nums text-right font-semibold">{pct(t.avg_estimated_mastery)}</td>
                        <td className="py-2 px-4 font-mono text-xs tabular-nums text-right">{t.learners_needing_attention}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section aria-labelledby="students-h" className="paper-slip overflow-hidden">
            <div className="px-5 py-3 bg-paper-muted ink-rule-b">
              <h2 id="students-h" className="font-heading text-lg font-bold text-ink">
                Learners ({data.learner_count})
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="font-mono text-[11px] uppercase tracking-wider text-ink-muted ink-rule-b bg-paper/60">
                  <tr>
                    <th className="py-2 px-4 font-semibold">Student</th>
                    <th className="py-2 px-4 font-semibold text-right">Attempts</th>
                    <th className="py-2 px-4 font-semibold text-right">Avg. mastery</th>
                    <th className="py-2 px-4 font-semibold text-right">Need attention</th>
                    <th className="py-2 px-4 font-semibold text-right">Possible misc.</th>
                    <th className="py-2 px-4" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-hairline">
                  {data.students.map((s) => (
                    <tr key={s.learner_id} className="hover:bg-paper-muted/50">
                      <td className="py-2 px-4 font-mono text-xs font-semibold text-ink">{s.student_id}</td>
                      <td className="py-2 px-4 font-mono text-xs tabular-nums text-right">{s.attempts}</td>
                      <td className="py-2 px-4 font-mono text-xs tabular-nums text-right font-semibold">{pct(s.avg_estimated_mastery)}</td>
                      <td className="py-2 px-4 font-mono text-xs tabular-nums text-right">{s.needs_attention_topics}</td>
                      <td className="py-2 px-4 font-mono text-xs tabular-nums text-right">{s.possible_misconceptions}</td>
                      <td className="py-2 px-4 text-right">
                        <button
                          type="button"
                          className="text-xs font-semibold text-sky-blue hover:underline cursor-pointer"
                          onClick={() => openStudent(s)}
                        >
                          Open report
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      {selected && (
        <section aria-labelledby="stu-h" className="paper-slip p-6 space-y-5">
          <div className="flex items-center justify-between pb-3 ink-rule-b">
            <h2 id="stu-h" className="font-heading text-xl font-bold text-ink">
              Report for {selected.student_id}
            </h2>
            <StampBadge variant="info" tilt="right">DOSSIER</StampBadge>
          </div>
          {!report ? (
            <p role="status" className="text-sm font-mono text-ink-muted">Loading...</p>
          ) : (
            <>
              <p className="font-mono text-xs text-ink-muted tabular-nums">
                {report.attempt_count} attempt(s) · score {report.assessment_score ?? '–'}% · {report.diagnostic_version}
              </p>
              {report.errors.length === 0 && <p className="text-sm text-ink-muted">No error patterns detected.</p>}
              <div className="divide-y divide-hairline hairline-t">
                {report.errors.map((e) => (
                  <div key={e.rule_code} className="py-3.5 space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <strong className="font-heading text-base font-bold text-ink">{e.name}</strong>
                      <StampBadge variant="neutral" tilt="none">
                        {e.diagnosis_state.replaceAll('_', ' ')}
                      </StampBadge>
                      {e.faculty_review && (
                        <StampBadge variant={e.faculty_review === 'CONFIRMED' ? 'danger' : 'info'} tilt="right">
                          {e.faculty_review}
                        </StampBadge>
                      )}
                    </div>
                    <p className="font-mono text-xs text-ink-muted tabular-nums">
                      Evidence: attempts #{e.supporting_attempt_ids.join(', #')}.
                      {e.faculty_note && ` Note: ${e.faculty_note}`}
                    </p>
                    <div className="flex flex-wrap gap-2">
                      <Button size="sm" variant="highlighter" disabled={busy} onClick={() => review(e.rule_code, 'CONFIRMED')}>
                        Confirm
                      </Button>
                      <Button size="sm" variant="ghost" disabled={busy} onClick={() => review(e.rule_code, 'DISMISSED')}>
                        Dismiss
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
              <label className="block text-sm font-medium text-ink space-y-1">
                Optional note for the next decision
                <input
                  value={note}
                  maxLength={500}
                  onChange={(e) => setNote(e.target.value)}
                  className="block w-full px-3 py-1.5 text-sm bg-paper-card"
                />
              </label>
            </>
          )}
        </section>
      )}

      {data && (
        <section aria-labelledby="cfg-h" className="paper-slip p-6 space-y-6">
          <div className="pb-3 ink-rule-b flex items-center justify-between">
            <h2 id="cfg-h" className="font-heading text-xl font-bold text-ink">
              Assessment settings
            </h2>
            <StampBadge variant="neutral" tilt="left">CONFIG</StampBadge>
          </div>

          <div className="flex flex-wrap items-end gap-3 text-sm pb-5 hairline-b">
            <label className="space-y-1 font-medium text-ink">
              Quick Check time limit (minutes)
              <input
                type="number"
                min={1}
                max={180}
                value={limit}
                onChange={(e) => setLimit(e.target.value)}
                className="block w-28 px-3 py-1.5 font-mono text-sm tabular-nums bg-paper-card"
              />
            </label>
            <Button size="sm" variant="primary" disabled={busy || !limit} onClick={saveLimit}>
              Save
            </Button>
            {notice && <Toast tone="success" message={notice} />}
          </div>

          <div className="space-y-4">
            <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Checks shown to learners (untick to hide)
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {activities.map((a) => (
                <fieldset
                  key={a.id}
                  className="border-[1.5px] border-ink rounded-[var(--radius-card)] p-4 bg-paper/60 space-y-2.5"
                >
                  <legend className="px-1.5 font-heading text-sm font-bold text-ink">
                    {a.title}
                  </legend>
                  <div className="space-y-2">
                    {a.checks.map((c) => (
                      <PenCheckbox
                        key={c.id}
                        checked={!c.hidden}
                        disabled={busy}
                        onChange={() => toggleCheck(a, c.id)}
                        label={c.description}
                      />
                    ))}
                  </div>
                </fieldset>
              ))}
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
