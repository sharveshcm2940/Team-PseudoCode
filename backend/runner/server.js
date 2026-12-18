'use strict';
// Minimal HTTP wrapper: GET /health, POST /execute. Each execution runs in a fresh, permission-restricted
// Node child process with an empty environment and a hard timeout.
const http = require('http');
const path = require('path');
const { spawn } = require('child_process');

const PORT = parseInt(process.env.RUNNER_PORT || '8100', 10);
const HOST = process.env.RUNNER_HOST || '127.0.0.1';
const API_KEY = process.env.WEB_RUNNER_API_KEY || '';
const MAX_BODY = 200 * 1024;
const MAX_CONCURRENT = 4;
let running = 0;

function run(payload, timeoutMs) {
  return new Promise((resolve) => {
    const worker = path.join(__dirname, 'worker.js');
    const child = spawn(process.execPath, [
      '--permission', `--allow-fs-read=${__dirname}`, '--max-old-space-size=96', worker,
    ], { env: {}, stdio: ['pipe', 'pipe', 'pipe'] });
    let out = '', err = '', killed = false;
    const timer = setTimeout(() => { killed = true; child.kill('SIGKILL'); }, timeoutMs);
    child.stdout.on('data', (d) => { if (out.length < 100000) out += d; });
    child.stderr.on('data', (d) => { if (err.length < 4000) err += d; });
    child.on('close', () => {
      clearTimeout(timer);
      if (killed) return resolve({ status: 'Time Limit Exceeded', is_passed: false, stdout: '', stderr: `Execution exceeded ${timeoutMs / 1000}s.`, compile_output: '', execution_time_ms: timeoutMs, error_type: 'TIME_LIMIT_EXCEEDED' });
      try { resolve(JSON.parse(out)); } catch { resolve({ status: 'Runtime Error', is_passed: false, stdout: '', stderr: (err || 'runner crashed').slice(0, 500), compile_output: '', execution_time_ms: 0, error_type: 'RUNTIME_ERROR' }); }
    });
    child.stdin.end(JSON.stringify(payload));
  });
}

const send = (res, code, obj) => { res.writeHead(code, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(obj)); };

http.createServer((req, res) => {
  if (req.method === 'GET' && req.url === '/health') return send(res, 200, { status: 'ok', runtime: process.version });
  if (req.method !== 'POST' || req.url !== '/execute') return send(res, 404, { error: 'not found' });
  if (API_KEY && req.headers['authorization'] !== `Bearer ${API_KEY}` && req.headers['x-api-key'] !== API_KEY) return send(res, 401, { error: 'unauthorized' });
  let body = '', tooBig = false;
  req.on('data', (d) => { body += d; if (body.length > MAX_BODY) { tooBig = true; req.destroy(); } });
  req.on('end', async () => {
    if (tooBig) return;
    let payload;
    try { payload = JSON.parse(body); } catch { return send(res, 400, { error: 'invalid json' }); }
    if (!['javascript', 'js', 'web', 'sql'].includes(String(payload.language || '').toLowerCase())) {
      return send(res, 200, { status: 'Unsupported Language', is_passed: false, stdout: '', stderr: `Runner supports JavaScript, DOM and SQL only (got '${payload.language}').`, compile_output: '', execution_time_ms: 0, error_type: 'UNSUPPORTED_LANGUAGE' });
    }
    if (running >= MAX_CONCURRENT) return send(res, 429, { error: 'runner busy' });
    running++;
    try {
      const timeout = Math.min(Math.max(Number(payload.timeout_seconds) || 5, 1), 10) * 1000;
      send(res, 200, await run(payload, timeout));
    } finally { running--; }
  });
}).listen(PORT, HOST, () => console.log(`web-runner listening on http://${HOST}:${PORT}`));
