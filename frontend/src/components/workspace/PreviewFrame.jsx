import React, { useEffect, useMemo, useRef, useState } from 'react';

const VIEWPORTS = {
  mobile: { label: 'Mobile', width: 375 },
  tablet: { label: 'Tablet', width: 768 },
  desktop: { label: 'Desktop', width: '100%' },
};

const CONSOLE_BRIDGE = `
(function () {
  function send(level, args) {
    try {
      parent.postMessage({ __preview: true, level: level, text: args.map(function (a) {
        try { return typeof a === 'string' ? a : JSON.stringify(a); } catch (e) { return String(a); }
      }).join(' ') }, '*');
    } catch (e) {}
  }
  ['log', 'info', 'warn', 'error'].forEach(function (l) {
    var orig = console[l];
    console[l] = function () { send(l, Array.prototype.slice.call(arguments)); orig && orig.apply(console, arguments); };
  });
  window.addEventListener('error', function (e) { send('error', [e.message + (e.lineno ? ' (line ' + e.lineno + ')' : '')]); });
  window.addEventListener('unhandledrejection', function (e) { send('error', ['Unhandled promise rejection: ' + (e.reason && e.reason.message || e.reason)]); });
})();`;

/** Builds an inert srcdoc. index.html may be a full document or a body fragment. */
export function buildSrcDoc({ html, css, js }) {
  let bodyHtml = html;
  let headStyles = '';
  try {
    const doc = new DOMParser().parseFromString(html, 'text/html'); // inert: scripts do not run
    bodyHtml = doc.body.innerHTML;
    headStyles = Array.from(doc.head.querySelectorAll('style')).map((s) => s.textContent).join('\n');
  } catch {
    /* fall back to raw html */
  }
  const safeJs = js.replace(/<\/script/gi, '<\\/script');
  return `<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; font-src data:">
<style>body{font-family:system-ui,sans-serif;margin:12px}${headStyles}\n${css}</style></head>
<body>${bodyHtml}
<script>${CONSOLE_BRIDGE}</script>
<script>${safeJs}</script></body></html>`;
}

export default function PreviewFrame({ files, runKey, onConsole, onClearConsole }) {
  const iframeRef = useRef(null);
  const [viewport, setViewport] = useState('desktop');
  const srcDoc = useMemo(
    () => buildSrcDoc(files),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [runKey]
  );

  useEffect(() => {
    onClearConsole?.();
  }, [runKey]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    function handler(e) {
      if (e.source !== iframeRef.current?.contentWindow) return;
      if (!e.data || e.data.__preview !== true) return;
      onConsole?.({ level: String(e.data.level), text: String(e.data.text).slice(0, 2000) });
    }
    window.addEventListener('message', handler);
    return () => window.removeEventListener('message', handler);
  }, [onConsole]);

  const w = VIEWPORTS[viewport].width;
  return (
    <div className="paper-slip overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2.5 bg-paper-muted ink-rule-b">
        <span className="font-mono text-[11px] uppercase tracking-wider text-ink font-semibold">
          Live Preview
        </span>
        <div
          role="group"
          aria-label="Viewport size"
          className="inline-flex rounded-[4px] border-[1.5px] border-ink overflow-hidden divide-x-[1.5px] divide-ink bg-paper-card"
        >
          {Object.entries(VIEWPORTS).map(([key, v]) => {
            const active = viewport === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setViewport(key)}
                aria-pressed={active}
                className={`text-xs font-medium px-2.5 py-1 transition-colors duration-[var(--duration-fast)] cursor-pointer ${
                  active ? 'bg-highlighter text-ink' : 'bg-paper-card text-ink-muted hover:text-ink hover:bg-paper-muted'
                }`}
              >
                {v.label}
              </button>
            );
          })}
        </div>
      </div>
      <div className="bg-paper p-4 overflow-auto">
        <iframe
          ref={iframeRef}
          title="Student project preview"
          sandbox="allow-scripts"
          srcDoc={srcDoc}
          style={{ width: w, maxWidth: '100%', height: 280 }}
          className="mx-auto block bg-paper-card border-[1.5px] border-ink rounded-[4px]"
        />
      </div>
    </div>
  );
}
