import React, { useState, useEffect, useCallback } from 'react';
import { AlertCircle, Download, Users } from 'lucide-react';
import { facultyService, getFacultyKey, setFacultyKey } from '../services/facultyService';
import Badge from '../components/ui/Badge';
import Button from '../components/ui/Button';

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
      const [acts, qs] = await Promise.all([facultyService.listActivities(), facultyService.getQuizSettings()]);
      setActivities(acts.data);
      setLimit(String(qs.data.time_limit_minutes));
    } catch (e) {
      setData(null);
      setError(e.status === 403 ? 'Access denied. Enter the faculty key.' : e.message || 'Unable to load the overview.');
    }
  }, []);
  useEffect(() => { load(); }, [load]);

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
      setNotice('Time limit saved. It applies to quizzes started from now on.');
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
      await facultyService.review(selected.learner_id, { ruleCode, decision, note: note || null });
      setNote('');
      setReport((await facultyService.studentReport(selected.learner_id)).data);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2"><Users className="w-5 h-5 text-indigo-700" />Faculty view</h1>
          <p className="text-xs text-slate-600 mt-1">Class patterns, individual reports and review of automated findings. Findings are inferences, not verdicts.</p>
        </div>
        <Button variant="outline" size="sm" icon={Download} disabled={!data} onClick={() => facultyService.downloadCsv().catch((e) => setError(e.message))}>Export CSV</Button>
      </div>

      <form
        className="flex flex-wrap items-end gap-2 text-xs"
        onSubmit={(e) => { e.preventDefault(); setFacultyKey(keyInput); load(); }}
      >
        <label className="space-y-1">Faculty key (kept for this tab only)
          <input type="password" value={keyInput} onChange={(e) => setKeyInput(e.target.value)} autoComplete="off" className="block border border-slate-300 rounded px-2 py-1.5" />
        </label>
        <Button type="submit" size="sm" variant="secondary">Unlock</Button>
      </form>

      {error && (
        <div role="alert" className="flex items-center gap-2 text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded-lg p-3"><AlertCircle className="w-4 h-4" />{error}</div>
      )}

      {data && (
        <>
          <section aria-labelledby="gaps-h" className="space-y-2">
            <h2 id="gaps-h" className="text-sm font-bold text-slate-800">Recurring gaps across the class</h2>
            {data.recurring_gaps.length === 0 ? <p className="text-xs text-slate-500">No recurring error patterns yet.</p> : (
              <ul className="space-y-1.5">
                {data.recurring_gaps.map((g) => (
                  <li key={g.rule_code} className="bg-white border border-slate-200 rounded-lg p-3 text-xs flex justify-between gap-2">
                    <span><strong>{g.name}</strong></span><span className="text-slate-500">{g.learners_affected} learner(s) • {g.total_occurrences} occurrence(s)</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section aria-labelledby="topics-h" className="space-y-2">
            <h2 id="topics-h" className="text-sm font-bold text-slate-800">Topics (lowest estimated mastery first)</h2>
            {data.topics.length === 0 ? <p className="text-xs text-slate-500">No attempts yet.</p> : (
              <div className="overflow-x-auto"><table className="w-full text-xs text-left">
                <thead className="text-2xs uppercase text-slate-500 border-b"><tr><th className="py-2">Topic</th><th>Learners</th><th>Avg. estimated mastery</th><th>Need attention</th></tr></thead>
                <tbody>{data.topics.map((t) => (
                  <tr key={t.topic_code} className="border-b border-slate-100"><td className="py-2 font-medium">{t.topic_name}</td><td>{t.learners_attempted}</td><td>{pct(t.avg_estimated_mastery)}</td><td>{t.learners_needing_attention}</td></tr>
                ))}</tbody>
              </table></div>
            )}
          </section>

          <section aria-labelledby="students-h" className="space-y-2">
            <h2 id="students-h" className="text-sm font-bold text-slate-800">Learners ({data.learner_count})</h2>
            <div className="overflow-x-auto"><table className="w-full text-xs text-left">
              <thead className="text-2xs uppercase text-slate-500 border-b"><tr><th className="py-2">Student</th><th>Attempts</th><th>Avg. est. mastery</th><th>Need attention</th><th>Possible misconceptions</th><th /></tr></thead>
              <tbody>{data.students.map((s) => (
                <tr key={s.learner_id} className="border-b border-slate-100">
                  <td className="py-2 font-mono">{s.student_id}</td><td>{s.attempts}</td><td>{pct(s.avg_estimated_mastery)}</td><td>{s.needs_attention_topics}</td><td>{s.possible_misconceptions}</td>
                  <td><button className="text-indigo-700 font-medium" onClick={() => openStudent(s)}>Open report</button></td>
                </tr>
              ))}</tbody>
            </table></div>
          </section>
        </>
      )}

      {data && (
        <section aria-labelledby="cfg-h" className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
          <h2 id="cfg-h" className="text-sm font-bold text-slate-800">Assessment settings</h2>
          <div className="flex flex-wrap items-end gap-2 text-xs">
            <label className="space-y-1">Quick Check time limit (minutes)
              <input type="number" min={1} max={180} value={limit} onChange={(e) => setLimit(e.target.value)} className="block w-28 border border-slate-300 rounded px-2 py-1.5" />
            </label>
            <Button size="sm" variant="secondary" disabled={busy || !limit} onClick={saveLimit}>Save</Button>
            {notice && <span role="status" className="text-emerald-700">{notice}</span>}
          </div>
          <div className="space-y-3">
            <h3 className="text-xs font-semibold text-slate-700">Checks shown to learners (untick to hide)</h3>
            {activities.map((a) => (
              <fieldset key={a.id} className="border border-slate-200 rounded-lg p-3">
                <legend className="px-1 text-xs font-medium text-slate-800">{a.title}</legend>
                <div className="flex flex-wrap gap-x-4 gap-y-1">
                  {a.checks.map((c) => (
                    <label key={c.id} className="flex items-center gap-1.5 text-2xs text-slate-600">
                      <input type="checkbox" checked={!c.hidden} disabled={busy} onChange={() => toggleCheck(a, c.id)} />
                      {c.description}
                    </label>
                  ))}
                </div>
              </fieldset>
            ))}
          </div>
        </section>
      )}

      {selected && (
        <section aria-labelledby="stu-h" className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
          <h2 id="stu-h" className="text-sm font-bold text-slate-800">Report for {selected.student_id}</h2>
          {!report ? <p role="status" className="text-xs text-slate-500">Loading...</p> : (
            <>
              <p className="text-xs text-slate-600">{report.attempt_count} attempt(s) • score {report.assessment_score ?? '–'}% • {report.diagnostic_version}</p>
              {report.errors.length === 0 && <p className="text-xs text-slate-500">No error patterns detected.</p>}
              {report.errors.map((e) => (
                <div key={e.rule_code} className="border border-slate-200 rounded-lg p-3 space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <strong className="text-xs">{e.name}</strong><Badge size="sm">{e.diagnosis_state.replaceAll('_', ' ').toLowerCase()}</Badge>
                    {e.faculty_review && <Badge size="sm" variant={e.faculty_review === 'CONFIRMED' ? 'danger' : 'neutral'}>{e.faculty_review.toLowerCase()} by faculty</Badge>}
                  </div>
                  <p className="text-2xs text-slate-500">Evidence: attempts #{e.supporting_attempt_ids.join(', #')}.{e.faculty_note && ` Note: ${e.faculty_note}`}</p>
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" variant="outline" disabled={busy} onClick={() => review(e.rule_code, 'CONFIRMED')}>Confirm</Button>
                    <Button size="sm" variant="ghost" disabled={busy} onClick={() => review(e.rule_code, 'DISMISSED')}>Dismiss</Button>
                  </div>
                </div>
              ))}
              <label className="block text-2xs text-slate-500">Optional note for the next decision
                <input value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} className="block w-full border border-slate-300 rounded px-2 py-1 text-xs mt-1" />
              </label>
            </>
          )}
        </section>
      )}
    </div>
  );
}
