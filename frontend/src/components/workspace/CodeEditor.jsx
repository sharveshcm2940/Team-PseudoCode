import React from 'react';
import Editor from '@monaco-editor/react';

// Reads editor colours from tokens.css so zero hex literals live in this component.
const defineTheme = (monaco) => {
  const cs = getComputedStyle(document.documentElement);
  const v = (name, fallback) => cs.getPropertyValue(name).trim().replace(/^#/, '') || fallback;
  const bg = v('--color-editor-bg');
  const fg = v('--color-editor-ink');
  const bar = v('--color-editor-bar');
  const muted = v('--color-editor-muted');
  const hl = v('--color-highlighter');
  const green = v('--color-margin-green');
  const red = v('--color-pen-red');
  const sky = v('--color-sky-blue');

  monaco.editor.defineTheme('campus-ink', {
    base: 'vs-dark',
    inherit: true,
    rules: [
      { token: '', foreground: fg, background: bg },
      { token: 'comment', foreground: green, fontStyle: 'italic' },
      { token: 'keyword', foreground: hl },
      { token: 'tag', foreground: hl },
      { token: 'string', foreground: green },
      { token: 'attribute.name', foreground: sky },
      { token: 'attribute.value', foreground: green },
      { token: 'number', foreground: red },
      { token: 'delimiter.html', foreground: muted },
    ],
    colors: {
      'editor.background': `#${bg}`,
      'editor.foreground': `#${fg}`,
      'editor.lineHighlightBackground': `#${bar}`,
      'editorLineNumber.foreground': `#${muted}`,
      'editorLineNumber.activeForeground': `#${hl}`,
      'editorCursor.foreground': `#${hl}`,
    },
  });
};

const FILE_META = {
  html: { name: 'index.html', monaco: 'html' },
  css: { name: 'style.css', monaco: 'css' },
  js: { name: 'script.js', monaco: 'javascript' },
  sql: { name: 'query.sql', monaco: 'sql' },
};

export default function CodeEditor({
  files,
  activeKey,
  onActiveChange,
  onChange,
  gradedKey,
  dirtyKeys = [],
  tabs = ['html', 'css', 'js'],
  height = '440px',
}) {
  const meta = FILE_META[activeKey];
  return (
    <div className="w-full rounded-[var(--radius-card)] overflow-hidden border-[1.5px] border-ink shadow-[var(--shadow-slip)] bg-editor-bg flex flex-col">
      <div
        role="tablist"
        aria-label="Project files"
        className="flex items-end gap-1.5 px-3 pt-2.5 bg-editor-bar border-b-[1.5px] border-editor-border overflow-x-auto"
      >
        {tabs
          .map((key) => [key, FILE_META[key]])
          .map(([key, m]) => {
            const active = activeKey === key;
            return (
              <button
                key={key}
                role="tab"
                aria-selected={active}
                onClick={() => onActiveChange(key)}
                className={`inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-mono whitespace-nowrap rounded-t-[7px] border-x-[1.5px] border-t-[1.5px] transition-colors duration-[var(--duration-fast)] cursor-pointer ${
                  active
                    ? 'bg-editor-bg text-highlighter border-editor-border -mb-[1.5px] pb-[9.5px] font-semibold'
                    : 'bg-editor-bar/60 text-editor-muted border-transparent hover:text-editor-ink hover:bg-editor-bg/40'
                }`}
              >
                <span>{m.name}</span>
                {dirtyKeys.includes(key) && (
                  <span aria-label="unsaved changes" className="text-highlighter">
                    *
                  </span>
                )}
                {gradedKey === key && (
                  <span
                    className="ml-0.5 text-[9.5px] uppercase tracking-[0.08em] px-1.5 py-[2px] rounded-[3px] bg-highlighter text-ink border border-ink font-semibold leading-none"
                    style={{ transform: 'rotate(-1.5deg)' }}
                  >
                    graded
                  </span>
                )}
              </button>
            );
          })}
      </div>
      <Editor
        height={height}
        language={meta.monaco}
        path={meta.name}
        value={files[activeKey]}
        onChange={(val) => onChange(activeKey, val || '')}
        theme="campus-ink"
        beforeMount={defineTheme}
        loading={
          <div className="flex items-center justify-center h-full bg-editor-bg text-editor-muted text-xs font-mono">
            Opening editor...
          </div>
        }
        options={{
          minimap: { enabled: false },
          fontSize: 13.5,
          fontFamily: "'JetBrains Mono Variable', Menlo, Monaco, Consolas, monospace",
          lineNumbersMinChars: 3,
          scrollBeyondLastLine: false,
          tabSize: 2,
          automaticLayout: true,
          padding: { top: 14, bottom: 14 },
          wordWrap: 'on',
        }}
      />
    </div>
  );
}
