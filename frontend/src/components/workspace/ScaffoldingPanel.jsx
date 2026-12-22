import React, { useState } from 'react';
import { CaretDown, CircleNotch, Lightbulb } from '@phosphor-icons/react';
import StampBadge from '../ui/StampBadge';

const LADDER = [
  { level: 1, label: 'Point to the idea' },
  { level: 2, label: 'Give a small nudge' },
  { level: 3, label: 'Walk through the steps' },
  { level: 4, label: 'Show a starter outline' },
];

export default function ScaffoldingPanel({ onRequestHint, loading = false, activeHint = null }) {
  const [selectedTier, setSelectedTier] = useState(null);

  const handleSelect = (level) => {
    setSelectedTier(level);
    onRequestHint(level);
  };

  return (
    <section className="space-y-3" aria-labelledby="hint-ladder-h">
      <div className="flex items-center justify-between gap-2 pb-2 ink-rule-b">
        <div className="flex items-center gap-2">
          <Lightbulb size={18} weight="regular" className="text-ink shrink-0" aria-hidden="true" />
          <h3 id="hint-ladder-h" className="font-heading text-base font-bold text-ink">
            Hint ladder
          </h3>
        </div>
        <StampBadge variant="primary" tilt="right">TUTOR</StampBadge>
      </div>

      <p className="font-hand text-[19px] font-semibold text-ink-muted leading-snug">
        stuck? take one rung at a time
      </p>

      <ol className="space-y-2.5">
        {LADDER.map((step) => {
          const isSelected = selectedTier === step.level;
          const matchesHint = activeHint && Number(activeHint.level) === step.level;

          return (
            <li
              key={step.level}
              className={`overflow-hidden transition-colors duration-[var(--duration-fast)] ${
                isSelected ? 'paper-slip' : 'paper-slip-muted'
              }`}
            >
              <button
                type="button"
                onClick={() => handleSelect(step.level)}
                disabled={loading}
                aria-expanded={isSelected}
                className="w-full px-3.5 py-2.5 text-left flex items-center gap-2.5 cursor-pointer disabled:opacity-60 hover:bg-paper-card/70 transition-colors duration-[var(--duration-fast)]"
              >
                <span
                  aria-hidden="true"
                  className={`w-6 h-6 rounded-[4px] border-[1.5px] border-ink text-xs font-heading font-bold flex items-center justify-center shrink-0 tabular-nums ${
                    isSelected ? 'bg-highlighter text-ink' : 'bg-paper-card text-ink'
                  }`}
                >
                  {step.level}
                </span>
                <span className="flex-1 min-w-0 text-sm font-semibold text-ink truncate">
                  {step.label}
                </span>
                <CaretDown
                  size={14}
                  weight="regular"
                  className={`text-ink-muted shrink-0 transition-transform duration-[var(--duration-fast)] ${
                    isSelected ? 'rotate-180 text-ink' : ''
                  }`}
                  aria-hidden="true"
                />
              </button>

              {isSelected && (
                <div className="px-3.5 pb-3.5 pt-2.5 hairline-t bg-paper-card space-y-2.5 page-enter">
                  {loading ? (
                    <div className="flex items-center gap-2 text-xs text-ink-muted">
                      <CircleNotch size={14} weight="regular" className="animate-spin text-ink" aria-hidden="true" />
                      <span>Writing tier {step.level}...</span>
                    </div>
                  ) : matchesHint ? (
                    <>
                      <p className="text-xs text-ink whitespace-pre-line leading-relaxed">
                        {activeHint.hint_text}
                      </p>
                      {activeHint.code_snippet && (
                        <pre className="p-2.5 rounded-[4px] bg-editor-bg border-[1.5px] border-ink text-editor-ink font-mono text-[11px] overflow-x-auto leading-relaxed">
                          <code>{activeHint.code_snippet}</code>
                        </pre>
                      )}
                      <p className="pt-2 hairline-t font-mono text-[10px] text-ink-muted">
                        {activeHint.is_llm_generated
                          ? 'AI-generated hint · not a grade'
                          : 'Built-in tutoring guide'}
                      </p>
                    </>
                  ) : (
                    <p className="text-xs text-ink-muted">Click again to load this hint.</p>
                  )}
                </div>
              )}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
