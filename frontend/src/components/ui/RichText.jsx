import React from 'react';

/** Renders `text` with `inline code` and ```fenced``` blocks as safe React nodes (no HTML injection). */
export default function RichText({ text }) {
  const parts = text.split(/(```[\s\S]*?```)/g);
  return (
    <>
      {parts.map((part, i) => {
        if (part.startsWith('```')) {
          const code = part.replace(/^```\w*\n?/, '').replace(/```$/, '');
          return <pre key={i} className="my-2 p-3 rounded bg-slate-900 text-emerald-300 font-mono text-xs overflow-x-auto"><code>{code}</code></pre>;
        }
        return (
          <span key={i} className="whitespace-pre-line">
            {part.split(/(`[^`]+`|\*\*[^*]+\*\*)/g).map((seg, j) =>
              seg.startsWith('`') ? <code key={j} className="px-1 rounded bg-slate-100 font-mono text-[0.85em]">{seg.slice(1, -1)}</code>
              : seg.startsWith('**') ? <strong key={j}>{seg.slice(2, -2)}</strong>
              : seg
            )}
          </span>
        );
      })}
    </>
  );
}
