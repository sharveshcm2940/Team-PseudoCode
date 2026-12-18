import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Play, CheckCircle, RotateCcw, ArrowLeft, Terminal, AlertCircle, RefreshCw, Eye } from 'lucide-react';
import { curriculumService } from '../services/curriculumService';
import { executionService } from '../services/executionService';
import { tutoringService } from '../services/tutoringService';
import CodeEditor from '../components/workspace/CodeEditor';
import PreviewFrame from '../components/workspace/PreviewFrame';
import ScaffoldingPanel from '../components/workspace/ScaffoldingPanel';
import TestResultsPanel from '../components/workspace/TestResultsPanel';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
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

// Preview scaffolding used only for files the activity does not grade.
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
          if (res.data.question) return; // question items have no editor
          const init = initialFiles(res.data);
          starterRef.current = init;
          const draft = readDraft(pid);
          const restored = draft?.files && ['html', 'css', 'js', 'sql'].every((k) => typeof draft.files[k] === 'string');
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

  // Autosave drafts locally (debounced). This is a browser-only convenience, not a submission.
  useEffect(() => {
    if (!problem || problem.question || dirty.length === 0) return undefined;
    const t = setTimeout(() => setSaveState(writeDraft(pid, files) ? 'Draft saved' : 'Could not save draft'), 800);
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
      <div className="py-20 text-center text-xs text-slate-500 space-y-2" role="status">
        <Terminal className="w-8 h-8 mx-auto text-slate-500 animate-pulse" />
        <p>Loading Code Lab...</p>
      </div>
    );
  }

  if (error || !problem) {
    return (
      <div className="max-w-md mx-auto py-16 text-center space-y-4" role="alert">
        <AlertCircle className="w-10 h-10 mx-auto text-rose-500" />
        <h2 className="text-base font-bold text-slate-800">Code Lab unavailable</h2>
        <p className="text-xs text-slate-600">{error || 'Requested activity not found.'}</p>
        <Link to="/"><Button variant="outline" size="sm" icon={ArrowLeft}>Back to course</Button></Link>
      </div>
    );
  }

  if (problem.question) {
    return (
      <div className="max-w-3xl mx-auto space-y-4">
        <Link to="/" className="inline-flex items-center text-xs text-slate-500 hover:text-slate-800"><ArrowLeft className="w-4 h-4 mr-1" />Back to course</Link>
        <QuestionView key={problem.id} problem={problem} />
      </div>
    );
  }

  const busy = executing || submitting;
  const isSql = gradedKey === 'sql';
  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-4 border-b border-slate-200">
        <div className="flex items-center space-x-3">
          <Link to="/" aria-label="Back to course" className="text-slate-500 hover:text-slate-700 p-1.5 rounded-lg hover:bg-slate-100">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-lg font-bold text-slate-900">{problem.title}</h1>
              <Badge variant={problem.difficulty === 'Easy' ? 'success' : 'warning'}>{problem.difficulty}</Badge>
              <span className="text-2xs px-2 py-0.5 rounded bg-slate-100 text-slate-600 font-mono">{problem.concept_code}</span>
            </div>
            <p className="text-2xs text-slate-500 font-mono mt-0.5">
              Activity #{problem.id} • Graded file: {KEY_TO_LANG[gradedKey]}{saveState && ` • ${saveState}`}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" onClick={handleReset} disabled={busy} icon={RotateCcw}>Reset</Button>
          {!isSql && <Button variant="outline" size="sm" onClick={() => setRunKey((k) => k + 1)} disabled={busy} icon={Eye}>Refresh preview</Button>}
          <Button variant="secondary" size="sm" onClick={handleRun} disabled={busy} icon={executing ? RefreshCw : Play}>
            {executing ? 'Running...' : 'Run checks'}
          </Button>
          <Button variant="primary" size="sm" onClick={handleSubmit} disabled={busy} icon={submitting ? RefreshCw : CheckCircle}>
            {submitting ? 'Submitting...' : 'Submit'}
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-5 space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4 shadow-xs">
            <h2 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Task</h2>
            <div className="text-xs text-slate-700 leading-relaxed"><RichText text={problem.description_md} /></div>
            {problem.sample_test_cases?.length > 0 && (
              <div className="pt-4 border-t border-slate-100 space-y-2.5">
                <span className="text-2xs font-bold text-slate-500 uppercase tracking-wider block">
                  Visible checks ({problem.sample_test_cases.length})
                </span>
                <ul className="space-y-1.5 text-2xs">
                  {problem.sample_test_cases.map((tc) => (
                    <li key={tc.id} className="p-2 rounded bg-slate-50 border border-slate-200">
                      {tc.explanation || `${tc.input} → ${tc.expected_output}`}
                    </li>
                  ))}
                </ul>
                <p className="text-2xs text-slate-500">Additional hidden checks may run on submit.</p>
              </div>
            )}
            {gradedKey !== 'html' && !isSql && (
              <p className="text-2xs text-slate-500 bg-slate-50 border border-slate-200 rounded p-2">
                Only the <strong>graded</strong> tab is checked. The other tabs are a preview scaffold you can edit.
              </p>
            )}
          </div>
          <ScaffoldingPanel onRequestHint={handleRequestHint} loading={scaffoldLoading} activeHint={activeHint} />
          {hintError && <p role="alert" className="text-2xs text-amber-700 bg-amber-50 border border-amber-200 rounded p-2">{hintError}</p>}
        </div>

        <div className="lg:col-span-7 space-y-6 min-w-0">
          <CodeEditor
            files={files}
            activeKey={activeKey}
            onActiveChange={setActiveKey}
            onChange={handleChange}
            gradedKey={gradedKey}
            dirtyKeys={dirty}
            tabs={isSql ? ['sql'] : ['html', 'css', 'js']}
          />
          {!isSql && <PreviewFrame files={files} runKey={runKey} onConsole={addConsole} onClearConsole={clearConsole} />}
          {!isSql && <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
            <div className="px-4 py-2 border-b border-slate-100 bg-slate-50 text-xs font-bold text-slate-500 uppercase tracking-wider">Console</div>
            <pre aria-live="polite" className="p-3 text-2xs font-mono max-h-40 overflow-auto space-y-0.5">
              {consoleLines.length === 0 ? (
                <span className="text-slate-500">No console output.</span>
              ) : (
                consoleLines.map((l, i) => (
                  <div key={i} className={l.level === 'error' ? 'text-rose-600' : l.level === 'warn' ? 'text-amber-600' : 'text-slate-700'}>
                    [{l.level}] {l.text}
                  </div>
                ))
              )}
            </pre>
          </div>}
          <TestResultsPanel result={executionResult} running={executing} submitting={submitting} />
        </div>
      </div>
    </div>
  );
}
