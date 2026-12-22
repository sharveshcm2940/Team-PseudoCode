import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  Play,
  CheckCircle,
  ArrowCounterClockwise,
  ArrowLeft,
  Terminal,
  CircleNotch,
  Eye,
  X,
} from '@phosphor-icons/react';
import { curriculumService } from '../services/curriculumService';
import { executionService } from '../services/executionService';
import { tutoringService } from '../services/tutoringService';
import CodeEditor from '../components/workspace/CodeEditor';
import PreviewFrame from '../components/workspace/PreviewFrame';
import ScaffoldingPanel from '../components/workspace/ScaffoldingPanel';
import TestResultsPanel from '../components/workspace/TestResultsPanel';
import Button from '../components/ui/Button';
import StampBadge from '../components/ui/StampBadge';
import Toast from '../components/ui/Toast';
import RichText from '../components/ui/RichText';
import QuestionView from '../components/assessment/QuestionView';

const draftKey = (id) => `wm-draft-${id}`;
function readDraft(id) {
  try {
    return JSON.parse(localStorage.getItem(draftKey(id)) || 'null');
  } catch {
    return null;
  }
}
function writeDraft(id, files) {
  try {
    localStorage.setItem(draftKey(id), JSON.stringify({ files, savedAt: Date.now() }));
    return true;
  } catch {
    return false;
  }
}
function clearDraft(id) {
  try {
    localStorage.removeItem(draftKey(id));
  } catch {
    /* ignore */
  }
}

const LANG_TO_KEY = { html: 'html', css: 'css', javascript: 'js', sql: 'sql' };
const KEY_TO_LANG = { html: 'html', css: 'css', js: 'javascript', sql: 'sql' };

const DEFAULT_HTML = `<main>
  <nav class="navbar"><a href="#">Home</a><a href="#">Courses</a><a href="#">Contact</a></nav>
  <form id="demo-form"><label for="email">Email</label>
    <input id="email" name="email" type="email">
    <button type="submit">Submit</button></form>
  <p id="status" role="status"></p>
</main>`;

function initialFiles(problem) {
  const key = LANG_TO_KEY[problem.language];
  if (!key) return { files: { html: problem.starter_code, css: '', js: '' }, gradedKey: 'html' };
  const files = { html: key === 'html' ? problem.starter_code : DEFAULT_HTML, css: '', js: '', sql: '' };
  if (key !== 'html') files[key] = problem.starter_code;
  return { files, gradedKey: key };
}

export default function WorkspacePage() {
  const { problemId = '1' } = useParams();
  const pid = parseInt(problemId, 10);
  const [problem, setProblem] = useState(null);
  const [files, setFiles] = useState({ html: '', css: '', js: '', sql: '' });
  const [gradedKey, setGradedKey] = useState('html');
  const [activeKey, setActiveKey] = useState('html');
  const [dirty, setDirty] = useState([]);
  const [runKey, setRunKey] = useState(0);
  const [consoleLines, setConsoleLines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [executing, setExecuting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [executionResult, setExecutionResult] = useState(null);
  const [scaffoldLoading, setScaffoldLoading] = useState(false);
  const [activeHint, setActiveHint] = useState(null);
  const [hintError, setHintError] = useState(null);
  const [error, setError] = useState(null);
  const [saveState, setSaveState] = useState('');
  const starterRef = useRef(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      setExecutionResult(null);
      setActiveHint(null);
      try {
        const res = await curriculumService.getProblemDetail(pid);
        if (cancelled) return;
        if (res.success && res.data) {
          setProblem(res.data);
          if (res.data.question) return;
          const init = initialFiles(res.data);
          starterRef.current = init;
          const draft = readDraft(pid);
          const restored =
            draft?.files && ['html', 'css', 'js', 'sql'].every((k) => typeof draft.files[k] === 'string');
          setFiles(restored ? draft.files : init.files);
          setSaveState(restored ? 'Draft restored' : '');
          setGradedKey(init.gradedKey);
          setActiveKey(init.gradedKey);
          setDirty(restored ? [init.gradedKey] : []);
          setRunKey((k) => k + 1);
        } else {
          setError('Activity not found or inactive.');
        }
      } catch (err) {
        if (!cancelled) setError(err.message || 'Failed to load the activity.');
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [pid]);

  useEffect(() => {
    if (!problem || problem.question || dirty.length === 0) return undefined;
    const t = setTimeout(
      () => setSaveState(writeDraft(pid, files) ? 'Draft saved' : 'Could not save draft'),
      800
    );
    return () => clearTimeout(t);
  }, [files, dirty, problem, pid]);

  const handleChange = (key, value) => {
    setFiles((f) => ({ ...f, [key]: value }));
    setDirty((d) => (d.includes(key) ? d : [...d, key]));
  };

  const addConsole = useCallback((line) => setConsoleLines((l) => [...l.slice(-199), line]), []);
  const clearConsole = useCallback(() => setConsoleLines([]), []);

  const payload = () => ({
    problemId: pid,
    code: files[gradedKey],
    language: KEY_TO_LANG[gradedKey],
  });

  const failure = (status, err) => ({
    status,
    is_passed: false,
    test_cases_passed: 0,
    total_test_cases: problem?.sample_test_cases?.length || 0,
    compile_error: err.message || 'Unable to reach the server.',
    client_failure: true,
  });

  const handleRun = async () => {
    setExecuting(true);
    setRunKey((k) => k + 1);
    try {
      const res = await executionService.runCode(payload());
      if (res.success) setExecutionResult(res.data);
    } catch (err) {
      setExecutionResult(failure('Could not run checks', err));
    } finally {
      setExecuting(false);
    }
  };

  const handleSubmit = async () => {
    setSubmitting(true);
    setRunKey((k) => k + 1);
    try {
      const res = await executionService.submitCode(payload());
      if (res.success) {
        setExecutionResult(res.data);
        setDirty([]);
        clearDraft(pid);
        setSaveState('Submitted');
      }
    } catch (err) {
      setExecutionResult(failure('Submission failed', err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRequestHint = async (level) => {
    setScaffoldLoading(true);
    setHintError(null);
    try {
      const res = await tutoringService.requestScaffold({
        problemId: pid,
        currentCode: files[gradedKey],
        requestedLevel: level,
        compilerError: executionResult?.compile_error || null,
        failingTestInput: executionResult?.test_case_results?.find((t) => !t.passed)?.input || null,
      });
      if (res.success) setActiveHint(res.data);
    } catch (err) {
      setHintError(err.message || 'Hint service unavailable. Your work is unaffected.');
    } finally {
      setScaffoldLoading(false);
    }
  };

  const handleReset = () => {
    if (!starterRef.current) return;
    setFiles(starterRef.current.files);
    setDirty([]);
    setExecutionResult(null);
    setActiveHint(null);
    clearDraft(pid);
    setSaveState('');
    setRunKey((k) => k + 1);
  };

  if (loading) {
    return (
      <div className="py-16 flex items-center gap-3 text-sm font-mono text-ink-muted" role="status">
        <Terminal size={18} weight="regular" className="text-ink animate-pulse" aria-hidden="true" />
        <span>Loading Code Lab...</span>
      </div>
    );
  }

  if (error || !problem) {
    return (
      <div className="max-w-lg space-y-4">
        <Toast tone="error" message={error || 'Requested activity not found.'} />
        <Link to="/" className="inline-block">
          <Button variant="secondary" size="sm" icon={ArrowLeft}>
            Back to course
          </Button>
        </Link>
      </div>
    );
  }

  if (problem.question) {
    return (
      <div className="max-w-3xl mx-auto space-y-5">
        <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-medium text-sky-blue hover:underline">
          <ArrowLeft size={16} weight="regular" aria-hidden="true" />
          Back to course
        </Link>
        <QuestionView key={problem.id} problem={problem} />
      </div>
    );
  }

  const busy = executing || submitting;
  const isSql = gradedKey === 'sql';

  return (
    <div className="space-y-7">
      <header className="flex flex-col lg:flex-row lg:items-end justify-between gap-4 pb-5 ink-rule-b">
        <div className="space-y-1.5 min-w-0">
          <Link to="/" className="inline-flex items-center gap-1.5 text-xs font-mono text-sky-blue hover:underline">
            <ArrowLeft size={14} weight="regular" aria-hidden="true" />
            Course syllabus
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-heading text-2xl sm:text-3xl font-bold text-ink">
              {problem.title}
            </h1>
            <StampBadge variant={problem.difficulty === 'Easy' ? 'success' : 'warning'} tilt="right">
              {problem.difficulty}
            </StampBadge>
          </div>
          <p className="font-mono text-xs text-ink-muted tabular-nums">
            Exercise #{problem.id} · {problem.concept_code} · graded: {KEY_TO_LANG[gradedKey]}
            {saveState && ` · ${saveState}`}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <Button variant="ghost" size="sm" onClick={handleReset} disabled={busy} icon={ArrowCounterClockwise}>
            Reset
          </Button>
          {!isSql && (
            <Button variant="secondary" size="sm" onClick={() => setRunKey((k) => k + 1)} disabled={busy} icon={Eye}>
              Refresh preview
            </Button>
          )}
          <Button variant="primary" size="sm" onClick={handleRun} disabled={busy} icon={executing ? CircleNotch : Play}>
            {executing ? 'Checking...' : 'Run checks'}
          </Button>
          <Button variant="highlighter" size="sm" onClick={handleSubmit} disabled={busy} icon={submitting ? CircleNotch : CheckCircle}>
            {submitting ? 'Submitting...' : 'Submit'}
          </Button>
        </div>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Left column: Task slip + Visible checks */}
        <aside className="lg:col-span-3 space-y-5">
          <section className="paper-slip p-4 sm:p-5 space-y-4">
            <div className="flex items-center justify-between pb-2.5 ink-rule-b">
              <p className="font-mono text-[11px] uppercase tracking-wider font-semibold text-ink">
                Task
              </p>
              <StampBadge variant="info" tilt="left">INFO</StampBadge>
            </div>
            <div className="text-sm text-ink leading-relaxed">
              <RichText text={problem.description_md} />
            </div>

            {problem.sample_test_cases?.length > 0 && (
              <div className="pt-3 hairline-t space-y-2.5">
                <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                  Visible checks ({problem.sample_test_cases.length})
                </p>
                <ul className="space-y-2 text-xs text-ink">
                  {problem.sample_test_cases.map((tc, idx) => {
                    const matched =
                      executionResult?.test_case_results?.find((r) => r.test_case_id === tc.id) ??
                      executionResult?.test_case_results?.[idx];
                    const state = matched ? (matched.passed ? 'pass' : 'fail') : 'idle';
                    return (
                      <li key={tc.id} className="flex items-start gap-2.5">
                        <span
                          aria-label={state === 'pass' ? 'Passed' : state === 'fail' ? 'Failed' : 'Not run'}
                          className={`w-[18px] h-[18px] rounded-[4px] border-[1.5px] flex items-center justify-center shrink-0 mt-0.5 transition-colors duration-[var(--duration-fast)] ${
                            state === 'pass'
                              ? 'bg-margin-green-tint border-margin-green'
                              : state === 'fail'
                                ? 'bg-pen-red-tint border-pen-red'
                                : 'bg-paper-card border-ink'
                          }`}
                        >
                          {state === 'pass' && (
                            <svg width="12" height="12" viewBox="0 0 14 14" fill="none" aria-hidden="true">
                              <path
                                d="M2.5 7.5 L5.8 10.6 L11.5 3.6"
                                stroke="var(--color-margin-green-text)"
                                strokeWidth="2.2"
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                className="pen-tick-path"
                              />
                            </svg>
                          )}
                          {state === 'fail' && (
                            <X size={11} weight="bold" className="text-pen-red-text" aria-hidden="true" />
                          )}
                        </span>
                        <span className="leading-snug">
                          {tc.explanation || `${tc.input} → ${tc.expected_output}`}
                        </span>
                      </li>
                    );
                  })}
                </ul>
                <p className="font-hand text-base text-ink-muted leading-snug pt-0.5">
                  extra hidden checks run on submit
                </p>
              </div>
            )}

            {gradedKey !== 'html' && !isSql && (
              <p className="text-xs text-ink-muted bg-paper-muted border-[1.5px] border-hairline rounded-[4px] p-2.5">
                Only the <strong className="text-ink">graded</strong> tab is checked. Other tabs are a scratch scaffold.
              </p>
            )}
          </section>
        </aside>

        {/* Centre column: Monaco editor, Live Preview, Console, Results */}
        <div className="lg:col-span-6 space-y-5 min-w-0">
          <CodeEditor
            files={files}
            activeKey={activeKey}
            onActiveChange={setActiveKey}
            onChange={handleChange}
            gradedKey={gradedKey}
            dirtyKeys={dirty}
            tabs={isSql ? ['sql'] : ['html', 'css', 'js']}
          />

          {!isSql && (
            <PreviewFrame
              files={files}
              runKey={runKey}
              onConsole={addConsole}
              onClearConsole={clearConsole}
            />
          )}

          {!isSql && consoleLines.length > 0 && (
            <div className="paper-slip-muted overflow-hidden">
              <div className="px-4 py-2 hairline-b font-mono text-[11px] uppercase tracking-wider font-semibold text-ink">
                Console output
              </div>
              <pre aria-live="polite" className="p-3.5 text-xs font-mono max-h-36 overflow-auto space-y-0.5">
                {consoleLines.map((l, i) => (
                  <div
                    key={i}
                    className={
                      l.level === 'error'
                        ? 'text-pen-red-text'
                        : l.level === 'warn'
                          ? 'text-ink bg-highlighter/40 px-1 rounded-[2px]'
                          : 'text-ink-muted'
                    }
                  >
                    [{l.level}] {l.text}
                  </div>
                ))}
              </pre>
            </div>
          )}

          <TestResultsPanel result={executionResult} running={executing} submitting={submitting} />
        </div>

        {/* Right column: Adaptive Tutor hint ladder */}
        <aside className="lg:col-span-3 space-y-4">
          <ScaffoldingPanel
            onRequestHint={handleRequestHint}
            loading={scaffoldLoading}
            activeHint={activeHint}
          />
          {hintError && <Toast tone="warning" message={hintError} />}
        </aside>
      </div>
    </div>
  );
}
