#!/usr/bin/env node
// Reads the custom WDIO reporter output (.qa-report-*.json in the given dir) and prints a
// compact JSON array of failures, pre-classified so the agent doesn't wade through raw logs.
//
// Usage: node parse-report.js <qa-loop-out dir>   (defaults to qa-loop-out)

const fs = require('fs');
const path = require('path');

const dir = process.argv[2] || 'qa-loop-out';
if (!fs.existsSync(dir)) {
  console.error(`Directory not found: ${dir}`);
  process.exit(1);
}

const reportFiles = fs.readdirSync(dir).filter((f) => /^\.qa-report-.*\.json$/.test(f));
if (reportFiles.length === 0) {
  console.error(`No .qa-report-*.json found in ${dir} — did the run produce a report? (check the wdio reporters config)`);
  process.exit(1);
}

// Same slug the wdio.conf afterTest hook uses, so we can point each failure at its .heal dump.
function slug(s) {
  return String(s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 80);
}

// Element couldn't be found/interacted with -> candidate for the heal loop.
const LOCATOR_ERROR_PATTERNS = [
  /no such element/i,
  /an element could not be located/i,
  /could not find element/i,
  /nosuchelement/i,
  /still not displayed/i,
  /still not existing/i,
  /waitfor(displayed|exist|enabled)/i,
  /element .*not found/i,
  /is not clickable/i,
  /not interactable/i,
];

// Device / app / Appium server down -> never heal, environment problem.
const SESSION_ERROR_PATTERNS = [
  /session .*(terminated|deleted|not created)/i,
  /could not start a new session/i,
  /a new session could not be created/i,
  /socket hang up/i,
  /econnrefused/i,
  /instrumentation process .*(died|crashed)/i,
  /application .*crashed/i,
  /device .*(not found|offline)/i,
  /no devices\/emulators found/i,
];

// One-off blips that usually pass on a clean retry -> flake guard, not heal.
const FLAKE_PATTERNS = [
  /staleelementreference/i,
  /permission/i,
  /keyboard/i,
];

function classify(message) {
  if (!message) return 'LOGIC_FAILURE';
  if (SESSION_ERROR_PATTERNS.some((re) => re.test(message))) return 'SESSION_FAILURE';
  if (LOCATOR_ERROR_PATTERNS.some((re) => re.test(message))) {
    // A locator-shaped error that also smells like a known flake is surfaced as MOBILE_FLAKE
    // so the flake guard runs before any heal attempt.
    if (FLAKE_PATTERNS.some((re) => re.test(message))) return 'MOBILE_FLAKE';
    return 'LOCATOR_FAILURE';
  }
  return 'LOGIC_FAILURE';
}

// Best-effort selector hint from a WDIO error, e.g. `$("~add-to-cart")` or `element("...")`.
function extractSelectorHint(message) {
  if (!message) return null;
  const m1 = message.match(/\$\(\s*["'`](.*?)["'`]\s*\)/);
  if (m1) return m1[1];
  const m2 = message.match(/element\(["'`](.*?)["'`]\)/);
  if (m2) return m2[1];
  const m3 = message.match(/["'`](~[^"'`]+|android=[^"'`]+|-ios [^"'`]+)["'`]/);
  if (m3) return m3[1];
  return null;
}

const stats = { passed: 0, failed: 0, skipped: 0, duration: 0 };
const failures = [];

for (const f of reportFiles) {
  let report;
  try {
    report = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
  } catch (e) {
    console.error(`Failed to parse ${f}: ${e.message}`);
    continue;
  }
  const s = report.stats || {};
  stats.passed += s.passed || 0;
  stats.failed += s.failed || 0;
  stats.skipped += s.skipped || 0;
  stats.duration = Math.max(stats.duration, s.duration || 0);

  for (const fail of report.failures || []) {
    const message = fail.error || '';
    const testSlug = slug(fail.title || fail.fullTitle || 'unknown');
    const dumpDir = path.join(dir, '.heal', testSlug);
    const hasDump = fs.existsSync(path.join(dumpDir, 'source.xml'));
    failures.push({
      title: fail.title,
      fullTitle: fail.fullTitle,
      file: fail.file || null,
      kind: classify(message),
      selectorHint: extractSelectorHint(message),
      testSlug,
      dumpSourcePath: hasDump ? path.join(dumpDir, 'source.xml') : null,
      dumpContextPath: hasDump && fs.existsSync(path.join(dumpDir, 'context.txt')) ? path.join(dumpDir, 'context.txt') : null,
      error: message.slice(0, 2000),
    });
  }
}

const sessionDown = failures.length > 0 && failures.every((x) => x.kind === 'SESSION_FAILURE');

console.log(JSON.stringify({
  summary: stats,
  environmentDown: sessionDown,
  failureCount: failures.length,
  failures,
}, null, 2));
