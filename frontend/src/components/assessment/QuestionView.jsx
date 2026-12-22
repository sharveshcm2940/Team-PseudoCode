import React, { useState } from 'react';
import { CheckCircle, CircleNotch } from '@phosphor-icons/react';
import { assessmentService } from '../../services/assessmentService';
import Button from '../ui/Button';
import StampBadge from '../ui/StampBadge';
import Toast from '../ui/Toast';
import Rich from '../ui/RichText';
import { currentLearnerId } from '../../services/authStore';

const FORMAT_LABEL = {
  mcq: 'Multiple choice',
  multi_select: 'Select all',
  output_prediction: 'Predict output',
  debugging: 'Find the bug',
  scenario: 'Scenario',
};

/**
 * One question. Grading happens on the server; this component never sees the answer key.
 */
export default function QuestionView({
  problem,
  onResult,
  learnerId = currentLearnerId(),
  sessionId = null,
  onError,
  embedded = false,
}) {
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
    <article className={embedded ? 'space-y-6' : 'paper-slip p-6 sm:p-8 space-y-6'}>
      <header className="space-y-3 pb-4 hairline-b">
        <div className="flex flex-wrap items-center gap-2">
          <StampBadge variant="primary" tilt="left">{FORMAT_LABEL[q.format]}</StampBadge>
          <StampBadge variant="neutral" tilt="right">{problem.difficulty}</StampBadge>
        </div>
        <h2 className="font-heading text-[24px] font-bold text-ink leading-tight">
          {problem.title}
        </h2>
        <div className="text-base text-ink leading-relaxed pt-0.5">
          <Rich text={problem.description_md} />
        </div>
      </header>

      {q.format === 'output_prediction' ? (
        <label className="block text-sm font-medium text-ink space-y-1.5">
          Your answer
          <input
            value={text}
            onChange={(e) => !result && setText(e.target.value)}
            maxLength={200}
            disabled={Boolean(result)}
            className="block w-full max-w-md border-[1.5px] border-ink rounded-[var(--radius-card)] px-3.5 py-2.5 text-[15px] font-mono bg-paper-card"
          />
        </label>
      ) : (
        <fieldset
          className="border-[1.5px] border-ink rounded-[var(--radius-card)] divide-y divide-hairline overflow-hidden bg-paper-card"
          disabled={Boolean(result)}
        >
          <legend className="sr-only">Answer options</legend>
          {q.options.map((o) => {
            const on = selected.includes(o.id);
            return (
              <label
                key={o.id}
                className={`group flex items-start gap-3.5 px-4 py-3.5 text-base transition-colors duration-[var(--duration-fast)] has-[:focus-visible]:outline-2 has-[:focus-visible]:-outline-offset-2 has-[:focus-visible]:outline-sky-blue ${
                  on
                    ? 'bg-highlighter text-ink font-medium ring-1 ring-inset ring-ink'
                    : 'bg-paper-card hover:bg-paper-muted text-ink'
                } ${result ? 'cursor-default' : 'cursor-pointer'}`}
              >
                <input
                  type={q.multi ? 'checkbox' : 'radio'}
                  name={`q-${problem.id}`}
                  checked={on}
                  onChange={() => toggle(o.id)}
                  className="sr-only"
                />
                <span
                  aria-hidden="true"
                  className={`mt-1 shrink-0 w-[18px] h-[18px] border-[1.5px] border-ink flex items-center justify-center ${
                    q.multi ? 'rounded-[3px]' : 'rounded-full'
                  } ${on ? 'bg-ink' : 'bg-paper-card'}`}
                >
                  {on &&
                    (q.multi ? (
                      <svg width="12" height="12" viewBox="0 0 14 14" fill="none">
                        <path
                          d="M2.5 7.5 L5.8 10.6 L11.5 3.6"
                          stroke="var(--color-highlighter)"
                          strokeWidth="2.2"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          className="pen-tick-path"
                        />
                      </svg>
                    ) : (
                      <span className="w-2 h-2 rounded-full bg-highlighter" />
                    ))}
                </span>
                <span className="leading-[1.5] flex-1">
                  <Rich text={o.text} />
                </span>
              </label>
            );
          })}
        </fieldset>
      )}

      {error && <Toast tone="error" message={error} />}

      {!result && (
        <Button
          variant="highlighter"
          onClick={submit}
          disabled={!canSubmit || submitting}
          icon={submitting ? CircleNotch : CheckCircle}
        >
          {submitting ? 'Checking...' : 'Check answer'}
        </Button>
      )}

      {result && (
        <div
          role="status"
          className={`p-5 rounded-[var(--radius-card)] border-[1.5px] shadow-[var(--shadow-slip-sm)] space-y-2.5 page-enter ${
            result.is_correct
              ? 'border-margin-green bg-margin-green-tint'
              : 'border-pen-red bg-pen-red-tint'
          }`}
        >
          <div className="flex flex-wrap items-center gap-2.5">
            {result.is_correct ? (
              <span className="w-6 h-6 rounded-[4px] bg-paper-card border-[1.5px] border-margin-green flex items-center justify-center shrink-0">
                <svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true">
                  <path
                    d="M2.5 7.5 L5.8 10.6 L11.5 3.6"
                    stroke="var(--color-margin-green-text)"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="pen-tick-path"
                  />
                </svg>
              </span>
            ) : (
              <span className="w-6 h-6 rounded-[4px] bg-paper-card border-[1.5px] border-pen-red flex items-center justify-center shrink-0">
                <svg width="13" height="13" viewBox="0 0 14 14" fill="none" aria-hidden="true">
                  <path
                    d="M3 3 L11 11"
                    stroke="var(--color-pen-red-text)"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    className="pen-tick-path"
                  />
                  <path
                    d="M11 3 L3 11"
                    stroke="var(--color-pen-red-text)"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    className="pen-tick-path"
                  />
                </svg>
              </span>
            )}
            <p
              className={`font-heading text-lg font-bold ${
                result.is_correct ? 'text-margin-green-text' : 'text-pen-red-text'
              }`}
            >
              {result.is_correct
                ? 'Correct'
                : result.score > 0
                  ? `Partly right (${result.score}%)`
                  : 'Not quite'}
            </p>
            <StampBadge variant={result.is_correct ? 'success' : 'danger'} tilt="right">
              {result.is_correct ? 'PASSED' : 'WRONG'}
            </StampBadge>
          </div>
          <p className="text-base text-ink leading-relaxed">
            <Rich text={result.explanation} />
          </p>
          <p className="font-mono text-xs text-ink-muted tabular-nums pt-1">
            Estimated mastery for this topic: {(result.estimated_mastery * 100).toFixed(0)}% (an estimate, not a grade).
          </p>
          {!result.is_correct && !onResult && (
            <div className="pt-1">
              <Button size="sm" variant="secondary" onClick={retry}>
                Try again
              </Button>
            </div>
          )}
        </div>
      )}
    </article>
  );
}
