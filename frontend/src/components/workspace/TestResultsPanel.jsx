import React, { useState } from 'react';
import { Check, X, CaretDown, Warning, CircleNotch } from '@phosphor-icons/react';
import StampBadge from '../ui/StampBadge';

export default function TestResultsPanel({
  result,
  running = false,
  submitting = false,
}) {
  const [openRows, setOpenRows] = useState({ 0: true });
  const toggleRow = (idx) => setOpenRows((prev) => ({ ...prev, [idx]: !prev[idx] }));

  if (running || submitting) {
    return (
      <section className="paper-slip-muted p-5 flex items-center gap-3 text-sm font-medium text-ink">
        <CircleNotch size={18} weight="regular" className="animate-spin shrink-0" aria-hidden="true" />
        <span>{submitting ? 'Submitting and grading your checks...' : 'Running your checks...'}</span>
      </section>
    );
  }

  if (!result) {
    return (
      <section className="paper-slip-muted p-5 space-y-1">
        <h3 className="font-heading text-base font-bold text-ink">Check results</h3>
        <p className="text-sm text-ink-muted">
          Click <strong className="font-semibold text-ink">Run checks</strong> to test visible cases, or{' '}
          <strong className="font-semibold text-ink">Submit</strong> to grade all checks and update your progress.
        </p>
      </section>
    );
  }

  const testCases = result.test_case_results || [];
  const passed = result.test_cases_passed ?? testCases.filter((t) => t.passed).length;
  const total = result.total_test_cases ?? testCases.length;
  const allPassed = Boolean(result.is_passed);

  const headline =
    total > 0
      ? allPassed && passed === total
        ? `All ${total} checks passing`
        : `${passed} of ${total} checks passing`
      : result.status;

  return (
    <section aria-label="Check results" className="paper-slip overflow-hidden">
      <div className="px-5 py-4 bg-paper-muted ink-rule-b flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5">
          <div className="flex flex-wrap items-center gap-2.5">
            <h3 className="font-heading text-lg font-bold text-ink">{headline}</h3>
            <StampBadge variant={allPassed ? 'success' : 'danger'} tilt={allPassed ? 'left' : 'right'}>
              {allPassed ? 'PASSED' : 'WRONG'}
            </StampBadge>
          </div>
          <p className="font-mono text-xs text-ink-muted tabular-nums">
            {result.status}
            {result.execution_time_ms !== undefined && ` · ${result.execution_time_ms} ms`}
          </p>
        </div>

        {result.bkt_updated_mastery !== null && result.bkt_updated_mastery !== undefined && (
          <div className="font-mono text-xs text-ink tabular-nums px-2.5 py-1 rounded-[4px] border-[1.5px] border-ink bg-paper-card">
            Mastery est. <strong>{(result.bkt_updated_mastery * 100).toFixed(0)}%</strong>
          </div>
        )}
      </div>

      {result.triggered_intervention && (
        <div className="px-5 py-3 ink-rule-b bg-highlighter/40 flex items-start gap-2.5 text-sm text-ink">
          <Warning size={18} weight="regular" className="shrink-0 mt-0.5" aria-hidden="true" />
          <div>
            <p className="font-semibold">
              Try hint step{' '}
              {result.triggered_intervention.recommended_tier ?? result.triggered_intervention.tier}{' '}
              ({result.triggered_intervention.strategy})
            </p>
            <p className="text-xs text-ink-muted mt-0.5 leading-relaxed">
              {result.triggered_intervention.rationale}
            </p>
          </div>
        </div>
      )}

      {testCases.length > 0 && (
        <ul className="divide-y divide-hairline">
          {testCases.map((tc, idx) => {
            const isOpen = Boolean(openRows[idx]);
            const pass = Boolean(tc.passed);
            return (
              <li key={tc.test_case_id || idx}>
                <button
                  type="button"
                  onClick={() => toggleRow(idx)}
                  aria-expanded={isOpen}
                  className="w-full px-5 py-3 flex items-center gap-3 text-left hover:bg-paper-muted/70 transition-colors duration-[var(--duration-fast)] cursor-pointer"
                >
                  {pass ? (
                    <span className="w-5 h-5 rounded-[4px] bg-margin-green-tint border-[1.5px] border-margin-green flex items-center justify-center shrink-0">
                      <Check size={12} weight="bold" className="text-margin-green-text" aria-label="Passed" />
                    </span>
                  ) : (
                    <span className="w-5 h-5 rounded-[4px] bg-pen-red-tint border-[1.5px] border-pen-red flex items-center justify-center shrink-0">
                      <X size={12} weight="bold" className="text-pen-red-text" aria-label="Failed" />
                    </span>
                  )}
                  <span className="flex-1 text-sm font-medium text-ink truncate">
                    Check {idx + 1}
                    {tc.input && (
                      <span className="font-mono text-xs font-normal text-ink-muted ml-2">
                        {tc.input}
                      </span>
                    )}
                  </span>
                  <StampBadge variant={pass ? 'success' : 'danger'} tilt="none">
                    {pass ? 'PASS' : 'FAIL'}
                  </StampBadge>
                  <CaretDown
                    size={16}
                    weight="regular"
                    className={`text-ink-muted transition-transform duration-[var(--duration-fast)] ${
                      isOpen ? 'rotate-180' : ''
                    }`}
                    aria-hidden="true"
                  />
                </button>

                {isOpen && (
                  <div className="px-5 pb-4 pl-13 font-mono text-xs page-enter">
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 pt-3 hairline-t">
                      <div>
                        <span className="block font-sans text-[11px] font-semibold uppercase tracking-wider text-ink-muted mb-1">
                          Input
                        </span>
                        <div className="p-2.5 rounded-[4px] bg-paper-muted border-[1.5px] border-hairline text-ink break-words">
                          {tc.input || '<empty>'}
                        </div>
                      </div>
                      <div>
                        <span className="block font-sans text-[11px] font-semibold uppercase tracking-wider text-ink-muted mb-1">
                          Expected
                        </span>
                        <div className="p-2.5 rounded-[4px] bg-paper-muted border-[1.5px] border-margin-green text-margin-green-text break-words">
                          {tc.expected_output}
                        </div>
                      </div>
                      <div>
                        <span className="block font-sans text-[11px] font-semibold uppercase tracking-wider text-ink-muted mb-1">
                          Actual
                        </span>
                        <div
                          className={`p-2.5 rounded-[4px] bg-paper-muted border-[1.5px] break-words ${
                            pass
                              ? 'border-margin-green text-margin-green-text'
                              : 'border-pen-red text-pen-red-text'
                          }`}
                        >
                          {tc.actual_output !== null && tc.actual_output !== undefined
                            ? tc.actual_output.trim() || '<empty>'
                            : '<no output>'}
                        </div>
                      </div>
                    </div>
                    {tc.error && (
                      <pre className="mt-2.5 p-2.5 rounded-[4px] bg-pen-red-tint border-[1.5px] border-pen-red text-pen-red-text whitespace-pre-wrap overflow-x-auto">
                        {tc.error}
                      </pre>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {(result.compile_error || result.runtime_error) && (
        <div className="px-5 py-4 ink-rule-t bg-pen-red-tint/60 space-y-2">
          {result.compile_error && (
            <div>
              <p className="font-mono text-[11px] uppercase tracking-wider font-semibold text-pen-red-text mb-1">
                Validation error
              </p>
              <pre className="p-3 rounded-[4px] bg-paper-card border-[1.5px] border-pen-red text-pen-red-text font-mono text-xs whitespace-pre-wrap overflow-x-auto">
                {result.compile_error}
              </pre>
            </div>
          )}
          {result.runtime_error && (
            <div>
              <p className="font-mono text-[11px] uppercase tracking-wider font-semibold text-pen-red-text mb-1">
                Runtime error
              </p>
              <pre className="p-3 rounded-[4px] bg-paper-card border-[1.5px] border-pen-red text-pen-red-text font-mono text-xs whitespace-pre-wrap overflow-x-auto">
                {result.runtime_error}
              </pre>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
