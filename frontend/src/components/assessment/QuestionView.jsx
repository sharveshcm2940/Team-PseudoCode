import React, { useState } from 'react';
import { CheckCircle2, XCircle, RefreshCw } from 'lucide-react';
import { assessmentService } from '../../services/assessmentService';
import Button from '../ui/Button';
import Rich from '../ui/RichText';
import { currentLearnerId } from '../../services/authStore';
import Badge from '../ui/Badge';

const FORMAT_LABEL = {
  mcq: 'Multiple choice',
  multi_select: 'Select all that apply',
  output_prediction: 'Predict the output',
  debugging: 'Find the bug',
  scenario: 'Scenario',
};


/**
 * One question. Grading happens on the server; this component never sees the answer key.
 * `onResult(result)` fires after a graded submission so a parent (e.g. the quiz) can advance.
 */
export default function QuestionView({ problem, onResult, learnerId = currentLearnerId(), sessionId = null, onError }) {
  const q = problem.question;
  const [selected, setSelected] = useState([]);
  const [text, setText] = useState('');
  const [result, setResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const toggle = (id) => {
    if (result) return;
    setSelected((s) => (q.multi ? (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]) : [id]));
  };

  const canSubmit = q.format === 'output_prediction' ? text.trim().length > 0 : selected.length > 0;

  const submit = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const res = await assessmentService.answer({
        learnerId,
        problemId: problem.id,
        selected,
        text: q.format === 'output_prediction' ? text : null,
        sessionId,
      });
      setResult(res.data);
      onResult?.(res.data);
    } catch (err) {
      setError(err.message || 'Could not submit. This is not counted against you; please try again.');
      onError?.(err);
    } finally {
      setSubmitting(false);
    }
  };

  const retry = () => {
    setResult(null);
    setSelected([]);
    setText('');
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-5 shadow-xs">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-base font-bold text-slate-900">{problem.title}</h2>
        <Badge size="sm" variant="primary">{FORMAT_LABEL[q.format]}</Badge>
        <Badge size="sm">{problem.difficulty}</Badge>
      </div>
      <div className="text-sm text-slate-800 leading-relaxed"><Rich text={problem.description_md} /></div>

      {q.format === 'output_prediction' ? (
        <label className="block text-xs text-slate-600 space-y-1">
          Your answer
          <input
            value={text}
            onChange={(e) => !result && setText(e.target.value)}
            maxLength={200}
            disabled={Boolean(result)}
            className="block w-full max-w-sm border border-slate-300 rounded-lg px-3 py-2 text-sm font-mono"
          />
        </label>
      ) : (
        <fieldset className="space-y-2" disabled={Boolean(result)}>
          <legend className="sr-only">Answer options</legend>
          {q.options.map((o) => {
            const on = selected.includes(o.id);
            return (
              <label
                key={o.id}
                className={`flex items-start gap-3 p-3 rounded-lg border cursor-pointer text-sm ${on ? 'border-indigo-500 bg-indigo-50' : 'border-slate-200 hover:bg-slate-50'}`}
              >
                <input
                  type={q.multi ? 'checkbox' : 'radio'}
                  name={`q-${problem.id}`}
                  checked={on}
                  onChange={() => toggle(o.id)}
                  className="mt-1"
                />
                <span><Rich text={o.text} /></span>
              </label>
            );
          })}
        </fieldset>
      )}

      {error && <p role="alert" className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded p-2">{error}</p>}

      {!result && (
        <Button onClick={submit} disabled={!canSubmit || submitting} icon={submitting ? RefreshCw : CheckCircle2}>
          {submitting ? 'Checking...' : 'Check answer'}
        </Button>
      )}

      {result && (
        <div role="status" className={`rounded-lg border p-4 space-y-2 ${result.is_correct ? 'border-emerald-200 bg-emerald-50' : 'border-amber-200 bg-amber-50'}`}>
          <p className="flex items-center gap-2 text-sm font-semibold">
            {result.is_correct ? <CheckCircle2 className="w-4 h-4 text-emerald-600" /> : <XCircle className="w-4 h-4 text-amber-600" />}
            {result.is_correct ? 'Correct' : result.score > 0 ? `Partly right (${result.score}%)` : 'Not quite'}
          </p>
          <p className="text-xs text-slate-700"><Rich text={result.explanation} /></p>
          <p className="text-2xs text-slate-500">Estimated mastery for this topic: {(result.estimated_mastery * 100).toFixed(0)}% (an estimate, not a grade).</p>
          {!result.is_correct && !onResult && <Button size="sm" variant="outline" onClick={retry}>Try again</Button>}
        </div>
      )}
    </div>
  );
}
