'use strict';
// One-shot worker: runs ONE student submission against ONE test case, prints a JSON result.
// Started by server.js with `--permission` (no fs writes, no child processes, no workers/addons),
// an empty environment, and a hard kill timeout. Not a substitute for container isolation in production.
const { JSDOM } = require('jsdom');
const Module = require('module');

// Block network/process modules for anything loaded after jsdom is ready (e.g. via sandbox escapes).
const BLOCKED = new Set(['net', 'tls', 'http', 'https', 'http2', 'dgram', 'dns', 'child_process', 'cluster', 'worker_threads', 'fs', 'fs/promises', 'vm', 'inspector', 'repl']);
const origLoad = Module._load;
Module._load = function (request, ...rest) {
  if (BLOCKED.has(request.replace(/^node:/, ''))) throw new Error('module blocked in sandbox');
  return origLoad.call(this, request, ...rest);
};
process.binding = () => { throw new Error('blocked'); };

const DEFAULT_PAGE = `<!doctype html><html><body>
<div id="status-banner"></div>
<form id="signup-form"><input id="email" name="email" type="email"></form>
<p id="email-error"></p>
</body></html>`;

// SQL tasks: `input` is the seed script (CREATE/INSERT), `source_code` the student's single SELECT.
// Rows are rendered as cells joined by '|' and rows joined by newlines. If the query has no ORDER BY
// the row order is ignored.
function sanitizeSqlForCheck(sql) {
  return sql
    // Replace comments with spaces
    .replace(/--[^\n]*/g, ' ')
    .replace(/\/\*[\s\S]*?\*\//g, ' ')
    // Replace string literals and quoted identifiers so words like 'deleted' or "update" don't false-positive
    .replace(/'(?:''|[^'])*'/g, ' ')
    .replace(/"(?:""|[^"])*"/g, ' ')
    .replace(/`(?:``|[^`])*`/g, ' ')
    .replace(/\[[^\]]*\]/g, ' ');
}

function runSql({ source_code, input, expected_output }, base, t0) {
  const q = String(source_code).trim().replace(/;\s*$/, '');
  const sanitized = sanitizeSqlForCheck(q).trim();
  const fail = (status, msg, type) => done({ ...base, status, is_passed: false, compile_output: type === 'VALIDATION_ERROR' ? msg : '', stderr: msg, error_type: type, execution_time_ms: Date.now() - t0 });
  if (
    !/^(select|with)\b/i.test(sanitized) ||
    sanitized.includes(';') ||
    /\b(attach|detach|pragma|load_extension|vacuum|insert|update|delete|drop|create|alter)\b/i.test(sanitized) ||
    /\breplace\s+into\b/i.test(sanitized)
  ) {
    return fail('Validation Error', 'Write a single read-only SELECT statement (no ;, PRAGMA, ATTACH or data changes).', 'VALIDATION_ERROR');
  }
  let rows;
  try {
    const { DatabaseSync } = require('node:sqlite');
    const db = new DatabaseSync(':memory:');
    db.exec(String(input));
    db.exec('PRAGMA query_only = ON');
    rows = db.prepare(q).all();
  } catch (e) {
    return fail('Validation Error', `SQL error: ${e.message}`, 'VALIDATION_ERROR');
  }
  let lines = rows.map((r) => Object.values(r).map((v) => (v === null ? 'NULL' : String(v))).join('|'));
  const want = String(expected_output).split('\n').filter((l) => l !== '' || String(expected_output) !== '');
  if (!/\border\s+by\b/i.test(q)) { lines = [...lines].sort(); want.sort(); }
  const observed = lines.join('\n');
  const ok = observed === want.join('\n');
  done({ ...base, status: ok ? 'Accepted' : 'Wrong Answer', is_passed: ok, stdout: observed, error_type: ok ? null : 'WRONG_ANSWER', execution_time_ms: Date.now() - t0 });
}

function done(obj) {
  process.stdout.write(JSON.stringify(obj));
  process.exit(0);
}

let chunks = '';
process.stdin.on('data', (d) => (chunks += d));
process.stdin.on('end', () => {
  const t0 = Date.now();
  let req;
  try { req = JSON.parse(chunks); } catch { return done({ status: 'Submission Rejected', is_passed: false, stderr: 'bad request', error_type: 'SUBMISSION_REJECTED' }); }
  const { source_code = '', input = '', expected_output = '', language = 'javascript' } = req;
  const base = { stdout: '', stderr: '', compile_output: '' };
  if (String(language).toLowerCase() === 'sql') return runSql(req, base, t0);

  const dom = new JSDOM(DEFAULT_PAGE, { runScripts: 'outside-only', pretendToBeVisual: false });
  const win = dom.window;
  delete win.XMLHttpRequest; delete win.WebSocket; delete win.fetch; delete win.EventSource;
  const logs = [];
  win.console.log = (...a) => logs.push(a.map(String).join(' '));

  // 1) Load the student's code. A syntax error is a validation problem, not a runtime one.
  try {
    new Function(source_code); // syntax check only (never called)
  } catch (e) {
    return done({ ...base, status: 'Validation Error', is_passed: false, compile_output: `SyntaxError: ${e.message}`, stderr: `SyntaxError: ${e.message}`, error_type: 'VALIDATION_ERROR', execution_time_ms: Date.now() - t0 });
  }
  try {
    win.eval(source_code);
  } catch (e) {
    return done({ ...base, status: 'Runtime Error', is_passed: false, stderr: `${e.name}: ${e.message}`, error_type: 'RUNTIME_ERROR', execution_time_ms: Date.now() - t0 });
  }

  // 2) Token-style checks (identifier-only input, e.g. "strict_equality") are static source checks.
  const isToken = /^[A-Za-z_][A-Za-z0-9_]*$/.test(input.trim()) && typeof win[input.trim()] === 'undefined';
  if (isToken) {
    const ok = expected_output ? source_code.includes(expected_output) : true;
    return done({ ...base, status: ok ? 'Accepted' : 'Wrong Answer', is_passed: ok, stdout: ok ? `Found '${expected_output}'` : `Missing '${expected_output}'`, error_type: ok ? null : 'WRONG_ANSWER', execution_time_ms: Date.now() - t0 });
  }

  // 3) Evaluate the test expression against the student's definitions and the default DOM.
  let observed;
  try {
    const value = win.eval(input);
    observed = typeof value === 'undefined'
      ? win.document.body.textContent.replace(/\s+/g, ' ').trim()  // DOM tasks: compare the page text
      : String(value);
  } catch (e) {
    return done({ ...base, status: 'Runtime Error', is_passed: false, stderr: `${e.name}: ${e.message}`, error_type: 'RUNTIME_ERROR', execution_time_ms: Date.now() - t0 });
  }
  const ok = observed === String(expected_output).trim();
  done({ ...base, status: ok ? 'Accepted' : 'Wrong Answer', is_passed: ok, stdout: observed, error_type: ok ? null : 'WRONG_ANSWER', execution_time_ms: Date.now() - t0 });
});
