// PROTOTYPE — throwaway. Serves the surveyor prototype app locally and, for Ask / Research,
// calls the local Claude Code CLI (`claude -p`) from an empty scratch folder.
// Run:  node server.mjs      then open http://localhost:4317
import { createServer } from 'node:http';
import { readFile, mkdir } from 'node:fs/promises';
import { spawn, execFileSync } from 'node:child_process';
import { join, extname, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';

const ROOT = dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.PORT || 4317);
const SCRATCH = join(tmpdir(), 'surveyor-prototype-empty-folder'); // the "empty folder" the command runs in
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' };

let hasClaude = false;
try { execFileSync('claude', ['--version'], { stdio: 'ignore' }); hasClaude = true; } catch {}

function runClaude(prompt, { research }) {
  return new Promise((resolve) => {
    const args = ['-p', prompt, '--output-format', 'json', '--model', 'sonnet'];
    if (research) args.push('--allowedTools', 'WebSearch', 'WebFetch');
    const child = spawn('claude', args, { cwd: SCRATCH, stdio: ['ignore', 'pipe', 'pipe'] });
    let out = '', err = '';
    const timer = setTimeout(() => child.kill('SIGTERM'), 180000);
    child.stdout.on('data', (d) => (out += d));
    child.stderr.on('data', (d) => (err += d));
    child.on('close', (code) => {
      clearTimeout(timer);
      try {
        const j = JSON.parse(out);
        const u = j.usage || {};
        resolve({ ok: !j.is_error, text: j.result || '', costUsd: j.total_cost_usd || 0,
          tokens: (u.input_tokens || 0) + (u.output_tokens || 0) + (u.cache_read_input_tokens || 0) + (u.cache_creation_input_tokens || 0),
          ms: j.duration_ms || 0 });
      } catch {
        resolve({ ok: false, text: `claude exited ${code}. ${err.slice(0, 400)}` });
      }
    });
  });
}

const server = createServer(async (req, res) => {
  if (req.url === '/api/health') {
    res.writeHead(200, { 'content-type': 'application/json' });
    return res.end(JSON.stringify({ live: hasClaude }));
  }
  if (req.url === '/api/claude' && req.method === 'POST') {
    let body = '';
    for await (const c of req) body += c;
    let q;
    try { q = JSON.parse(body); } catch { res.writeHead(400); return res.end('bad json'); }
    if (!hasClaude) { res.writeHead(503); return res.end(JSON.stringify({ ok: false, text: 'claude CLI not found' })); }
    const prompt = [
      'You are surveyor, a planning assistant, helping plan a brand-new project in an empty folder:',
      '"an enterprise todo app". Nothing is built yet.',
      `The decision ticket being discussed: ${q.ticket || '(none)'}`,
      q.context ? `Context: ${q.context}` : '',
      q.kind === 'research'
        ? `Research this, citing sources (URLs) you actually read. Do not argue for any option; report facts. Topic: ${q.question}`
        : `Answer this question in under 180 words, plainly: ${q.question}`,
    ].filter(Boolean).join('\n');
    const r = await runClaude(prompt, { research: q.kind === 'research' });
    res.writeHead(200, { 'content-type': 'application/json' });
    return res.end(JSON.stringify(r));
  }
  const path = req.url === '/' ? '/index.html' : decodeURIComponent(req.url.split('?')[0]);
  if (path.includes('..')) { res.writeHead(400); return res.end(); }
  try {
    const data = await readFile(join(ROOT, path));
    res.writeHead(200, { 'content-type': TYPES[extname(path)] || 'application/octet-stream' });
    res.end(data);
  } catch { res.writeHead(404); res.end('not found'); }
});

await mkdir(SCRATCH, { recursive: true });
server.listen(PORT, '127.0.0.1', () => {
  console.log(`surveyor prototype: http://localhost:${PORT}  (live Ask/Research: ${hasClaude ? 'on, via claude -p' : 'off, claude not found'})`);
});
