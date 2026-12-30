#!/usr/bin/env node
/**
 * Generic headless Chromium CDP smoke checker for Course of Temptation mods.
 *
 * Injects one or more built mod .zip files into an unmodified
 * CourseOfTemptation-ModLoader-*.html via window.modDataValueZipList,
 * waits for SugarCube 2 to finish booting, and checks:
 *   - zero uncaught Runtime.exceptionThrown errors,
 *   - every --expect-mod name is present in window.modUtils.getModListName(),
 *   - every --assert JS expression evaluates truthy,
 *   - optional PNG screenshot capture.
 *
 * Zero npm dependencies (uses Node 22+ built-in WebSocket and fetch).
 *
 * Example:
 *   node cot_smoke_check.mjs \
 *     --zip WhoIsHere-1.0.0.mod.zip \
 *     --zip mods/CoT-PRNG_Cheat/dist/CoT-PRNG_Cheat-v1.0.0.zip \
 *     --expect-mod WhoIsHere \
 *     --expect-mod "CoT PRNG Cheat" \
 *     --assert "Boolean(window.COTPrngCheat)"
 */

import { spawn, spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, readdir, readFile, rm, writeFile } from 'node:fs/promises';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';

function requireArg(argv, i, flag) {
  if (i + 1 >= argv.length) {
    console.error(`Missing value for ${flag}`);
    process.exit(2);
  }
  return argv[i + 1];
}

function parseArgs(argv) {
  const opts = {
    game: null,
    zips: [],
    expectMods: [],
    asserts: [],
    screenshot: null,
    chromium: process.env.CHROMIUM || null,
    timeoutMs: 90000,
    width: 1280,
    height: 900,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--game') opts.game = requireArg(argv, i++, a);
    else if (a === '--zip') opts.zips.push(requireArg(argv, i++, a));
    else if (a === '--expect-mod') opts.expectMods.push(requireArg(argv, i++, a));
    else if (a === '--assert') opts.asserts.push(requireArg(argv, i++, a));
    else if (a === '--screenshot') opts.screenshot = requireArg(argv, i++, a);
    else if (a === '--chromium') opts.chromium = requireArg(argv, i++, a);
    else if (a === '--timeout') {
      const raw = requireArg(argv, i++, a);
      const val = Number(raw);
      if (!Number.isFinite(val) || val <= 0) {
        console.error(`Invalid --timeout value: ${raw}`);
        process.exit(2);
      }
      opts.timeoutMs = val;
    } else if (a === '-h' || a === '--help') {
      console.log('Usage: node cot_smoke_check.mjs [--game <html_path>] [--zip <mod.zip>]... [--expect-mod <name>]... [--assert <js>]... [--screenshot <png>] [--chromium <bin>] [--timeout <ms>]');
      process.exit(0);
    } else {
      console.error('Unknown argument:', a);
      process.exit(2);
    }
  }
  return opts;
}

function detectChromium(explicit) {
  if (explicit) return explicit;
  const candidates = process.platform === 'win32'
    ? ['chromium', 'chrome', 'msedge', 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe']
    : process.platform === 'darwin'
      ? ['chromium', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium']
      : ['chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable'];
  for (const bin of candidates) {
    const res = spawnSync(bin, ['--version'], { stdio: 'ignore' });
    if (!res.error && res.status === 0) return bin;
  }
  return 'chromium';
}

async function findGameHtml(explicitPath) {
  if (explicitPath) {
    if (!existsSync(explicitPath)) throw new Error(`Game HTML not found: ${explicitPath}`);
    return path.resolve(explicitPath);
  }
  let dir = process.cwd();
  for (let depth = 0; depth < 5; depth++) {
    const entries = await readdir(dir);
    const matches = entries.filter((f) => /^CourseOfTemptation-ModLoader-.*\.html$/i.test(f)).sort();
    if (matches.length) return path.join(dir, matches[matches.length - 1]);
    const parent = path.dirname(dir);
    if (parent === dir) break;
    dir = parent;
  }
  throw new Error('Could not find CourseOfTemptation-ModLoader-*.html; pass --game <path>');
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const opts = parseArgs(process.argv.slice(2));
const chromiumBin = detectChromium(opts.chromium);
const gameFile = await findGameHtml(opts.game);
const htmlBuf = await readFile(gameFile);
const zipB64List = [];
for (const zp of opts.zips) {
  if (!existsSync(zp)) throw new Error(`Mod zip not found: ${zp}`);
  zipB64List.push((await readFile(zp)).toString('base64'));
}

const server = http.createServer((req, res) => {
  const url = decodeURIComponent((req.url || '/').split('?')[0]);
  if (url === '/favicon.ico') {
    res.writeHead(204);
    res.end();
    return;
  }
  if (url === '/modList.json') {
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
    res.end('[]');
    return;
  }
  if (url === '/' || url.endsWith('.html')) {
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    res.end(htmlBuf);
    return;
  }
  res.writeHead(404, { 'Content-Type': 'text/plain' });
  res.end('not found');
});
await new Promise((resolve, reject) => {
  server.once('error', reject);
  server.listen(0, '127.0.0.1', resolve);
});
const httpPort = server.address().port;
const profile = path.join(os.tmpdir(), `cot-smoke-profile-${process.pid}-${Date.now()}`);
await mkdir(profile, { recursive: true });

// Use --remote-debugging-port=0 so Chromium always picks a guaranteed-free ephemeral port.
const chrome = spawn(chromiumBin, [
  '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
  '--remote-debugging-port=0',
  `--user-data-dir=${profile}`,
  `--window-size=${opts.width},${opts.height}`,
  'about:blank',
], { stdio: ['ignore', 'pipe', 'pipe'] });

let chromeErr = '';
let chromeSpawnErr = null;
let chromeExited = false;
let cdpPort = null;
chrome.stderr.on('data', (d) => {
  const chunk = d.toString();
  chromeErr += chunk;
  if (cdpPort === null) {
    const m = chromeErr.match(/DevTools listening on ws:\/\/(?:127\.0\.0\.1|localhost|\[::1\]):(\d+)\//);
    if (m) cdpPort = Number(m[1]);
  }
});
chrome.on('error', (e) => { chromeSpawnErr = e; });
chrome.on('exit', () => { chromeExited = true; });

let ws = null;
let nextId = 0;
const pending = new Map();
const pageErrors = [];
const consoleErrors = [];
const checks = [];

function rejectAllPending(reason) {
  for (const [, p] of pending) p.reject(reason);
  pending.clear();
}

function check(label, ok, detail) {
  checks.push({ label, ok: Boolean(ok) });
  console.log((ok ? '  ok   ' : '  FAIL ') + label + (!ok && detail !== undefined ? ` :: ${typeof detail === 'string' ? detail : JSON.stringify(detail)}` : ''));
}

let send = null;
let cleaned = false;
async function cleanup(code) {
  if (cleaned) return;
  cleaned = true;
  try { if (ws && send && ws.readyState === WebSocket.OPEN) await Promise.race([send('Browser.close'), sleep(1000)]); } catch {}
  try { ws?.close(); } catch {}
  try { if (!chromeExited) chrome.kill('SIGKILL'); } catch {}
  await new Promise((r) => server.close(r));
  try { await rm(profile, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); } catch {}
  process.exit(code);
}

process.on('SIGINT', () => { void cleanup(130); });
process.on('SIGTERM', () => { void cleanup(143); });

try {
  let cdpReady = false;
  for (let i = 0; i < 120; i++) {
    if (chromeSpawnErr) throw chromeSpawnErr;
    if (chromeExited) throw new Error('Chromium exited early. stderr: ' + chromeErr.slice(-1000));
    if (cdpPort !== null) {
      try {
        const r = await fetch(`http://127.0.0.1:${cdpPort}/json/version`);
        if (r.ok) { cdpReady = true; break; }
      } catch {}
    }
    await sleep(150);
  }
  if (!cdpReady) throw new Error('CDP failed to start. stderr: ' + chromeErr.slice(-1000));

  const targets = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json();
  const page = targets.find((t) => t.type === 'page');
  if (!page) throw new Error('No page target available');

  ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  ws.onclose = () => rejectAllPending(new Error('CDP WebSocket closed unexpectedly'));
  ws.onerror = (e) => rejectAllPending(new Error(`CDP WebSocket error: ${e?.message || 'unknown'}`));
  ws.onmessage = (evt) => {
    const msg = JSON.parse(evt.data);
    if (msg.id) {
      const p = pending.get(msg.id);
      if (p) {
        pending.delete(msg.id);
        msg.error ? p.reject(new Error(JSON.stringify(msg.error))) : p.resolve(msg.result);
      }
      return;
    }
    if (msg.method === 'Runtime.exceptionThrown') {
      const d = msg.params.exceptionDetails;
      pageErrors.push((d.exception && (d.exception.description || d.exception.value)) || d.text);
    }
    if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') {
      consoleErrors.push(msg.params.args.map((a) => a.value || a.description || a.type).join(' '));
    }
  };

  send = (method, params = {}) => new Promise((resolve, reject) => {
    if (!ws || ws.readyState !== WebSocket.OPEN) {
      reject(new Error('CDP WebSocket is not open'));
      return;
    }
    const id = ++nextId;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });

  const evaluate = async (expression) => {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true, userGesture: true });
    if (r.exceptionDetails) throw new Error('Evaluate error: ' + JSON.stringify(r.exceptionDetails).slice(0, 1500));
    return r.result.value;
  };

  await send('Runtime.enable');
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: opts.width, height: opts.height, deviceScaleFactor: 1, mobile: false });

  if (zipB64List.length > 0) {
    const inject = '(' + function (b64List) {
      var value = [];
      Object.defineProperty(window, 'modDataValueZipList', {
        configurable: true,
        get: function () { return value; },
        set: function (v) {
          value = Array.isArray(v) ? v.slice() : [];
          for (var i = 0; i < b64List.length; i++) value.push(b64List[i]);
        },
      });
    }.toString() + ')(' + JSON.stringify(zipB64List) + ');';
    await send('Page.addScriptToEvaluateOnNewDocument', { source: inject });
  }

  console.log(`Game HTML: ${gameFile}`);
  console.log(`Injected zips: ${opts.zips.length ? opts.zips.join(', ') : '(none)'}`);
  await send('Page.navigate', { url: `http://127.0.0.1:${httpPort}/game.html` });

  const start = Date.now();
  let ready = false;
  while (Date.now() - start < opts.timeoutMs) {
    try {
      if (await evaluate("document.readyState === 'complete' && !!document.querySelector('#passages .passage')")) {
        ready = true;
        break;
      }
    } catch {}
    await sleep(300);
  }
  check('Game booted and rendered #passages .passage', ready);
  if (!ready) throw new Error(`Timed out after ${opts.timeoutMs}ms`);
  await sleep(1000);

  const loadedMods = JSON.parse(await evaluate('JSON.stringify(window.modUtils ? window.modUtils.getModListName() : [])'));
  check('window.modUtils.getModListName() returned mods', loadedMods.length > 0, loadedMods);
  for (const name of opts.expectMods) {
    check(`Mod loaded: ${name}`, loadedMods.includes(name), loadedMods);
  }

  for (const expr of opts.asserts) {
    const cleanedExpr = expr.trim().replace(/;+\s*$/, '');
    if (!cleanedExpr) {
      check('Assert (empty expression)', false, 'empty --assert expression');
      continue;
    }
    const val = await evaluate(`(async () => Boolean(await (\n${cleanedExpr}\n)))()`);
    check(`Assert: ${expr}`, val === true);
  }

  if (opts.screenshot) {
    await mkdir(path.dirname(path.resolve(opts.screenshot)), { recursive: true });
    const shot = await send('Page.captureScreenshot', { format: 'png', fromSurface: true });
    await writeFile(opts.screenshot, Buffer.from(shot.data, 'base64'));
    console.log(`  screenshot -> ${opts.screenshot}`);
  }

  // Only ignore missing static resource HTTP 404s from the local single-file harness (not JS/mod errors).
  const realConsoleErrors = consoleErrors.filter((l) => !/Failed to load resource:.*404/i.test(l));
  check('Zero uncaught page exceptions', pageErrors.length === 0, pageErrors.slice(0, 5));
  check('Zero unexpected console.error logs', realConsoleErrors.length === 0, realConsoleErrors.slice(0, 5));
} catch (err) {
  console.error('\nERROR:', err && (err.stack || err.message) || err);
  if (pageErrors.length) console.error('PAGE_ERRORS:', pageErrors.slice(0, 5));
  await cleanup(1);
}

const failed = checks.filter((c) => !c.ok);
console.log(`\n${failed.length === 0 ? 'ALL PASSED' : `${failed.length} FAILED`} (${checks.length} checks)`);
await cleanup(failed.length === 0 ? 0 : 1);
