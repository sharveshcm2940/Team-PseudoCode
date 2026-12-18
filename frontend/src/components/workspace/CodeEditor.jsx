import React from 'react';
import Editor from '@monaco-editor/react';

const FILE_META = {
  html: { name: 'index.html', monaco: 'html' },
  css: { name: 'style.css', monaco: 'css' },
  js: { name: 'script.js', monaco: 'javascript' },
};

/**
 * Multi-file editor. `files` is { html, css, js }. `gradedKey` marks the file that is
 * sent to the backend for validation; the others only feed the live preview.
 */
export default function CodeEditor({
  files,
  activeKey,
  onActiveChange,
  onChange,
  gradedKey,
  dirtyKeys = [],
  height = '420px',
}) {
  const meta = FILE_META[activeKey];
  return (
    <div className="w-full rounded-xl overflow-hidden border border-slate-700 shadow-xl bg-[#1e1e1e] flex flex-col">
      <div role="tablist" aria-label="Project files" className="flex items-center bg-slate-900 border-b border-slate-800 overflow-x-auto">
        {Object.entries(FILE_META).map(([key, m]) => (
          <button
            key={key}
            role="tab"
            aria-selected={activeKey === key}
            onClick={() => onActiveChange(key)}
            className={`px-4 py-2.5 text-xs font-mono whitespace-nowrap border-r border-slate-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 ${
              activeKey === key ? 'bg-[#1e1e1e] text-slate-100' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {m.name}
            {dirtyKeys.includes(key) && <span aria-label="unsaved changes" className="ml-1 text-amber-400">●</span>}
            {gradedKey === key && (
              <span className="ml-2 text-2xs px-1.5 py-0.5 rounded bg-indigo-900/60 text-indigo-200">graded</span>
            )}
          </button>
        ))}
      </div>
      <Editor
        height={height}
        language={meta.monaco}
        path={meta.name}
        value={files[activeKey]}
        onChange={(val) => onChange(activeKey, val || '')}
        theme="vs-dark"
        loading={<div className="flex items-center justify-center h-full bg-[#1e1e1e] text-slate-400 text-xs font-mono">Loading editor...</div>}
        options={{
          minimap: { enabled: false },
          fontSize: 13.5,
          fontFamily: "'JetBrains Mono', 'Fira Code', Menlo, Monaco, Consolas, monospace",
          lineNumbersMinChars: 3,
          scrollBeyondLastLine: false,
          tabSize: 2,
          automaticLayout: true,
          padding: { top: 12, bottom: 12 },
          wordWrap: 'on',
        }}
      />
    </div>
  );
}
