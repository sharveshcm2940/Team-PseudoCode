import React from 'react';

/** Renders `text` with `inline code` and ```fenced``` blocks as safe React nodes (no HTML injection). */
export default function RichText({ text }) {
  const parts = text.split(/(```[\s\S]*?```)/g);
  return (
    <>
      {parts.map((part, i) => {
        if (part.startsWith('```')) {
          const code = part.replace(/^```\w*\n?/, '').replace(/```$/, '');
          return (
            <pre
              key={i}
              className="my-3 p-4 rounded-[var(--radius-card)] bg-editor-bg border-[1.5px] border-ink text-editor-ink font-mono text-[13px] leading-relaxed overflow-x-auto"
            >
              <code>{code}</code>
            </pre>
          );
        }
        return (
          <span key={i} className="whitespace-pre-line">
            {part.split(/(`[^`]+`|\*\*[^*]+\*\*)/g).map((seg, j) =>
              seg.startsWith('`') ? (
                <code
                  key={j}
                  className="px-1.5 py-0.5 rounded-[4px] bg-paper-muted border border-hairline font-mono text-[0.84em] text-ink break-words"
                >
                  {seg.slice(1, -1)}
                </code>
              ) : seg.startsWith('**') ? (
                <strong key={j} className="font-semibold text-ink">
                  {seg.slice(2, -2)}
                </strong>
              ) : (
                seg
              )
            )}
          </span>
        );
      })}
    </>
  );
}
