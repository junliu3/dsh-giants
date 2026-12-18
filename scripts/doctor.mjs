#!/usr/bin/env node
/**
 * Environment check without DSH:
 *
 *   npm run doctor        # Python, engine, library write access + network probe
 */
import { resolveConfig } from '../lib/config.js';
import { runEngine } from '../lib/runner.js';

const cfg = resolveConfig({});
try {
  const out = await runEngine(cfg, ['doctor', '--probe', '--json'], { timeoutMs: 25000 });
  let report;
  try {
    report = JSON.parse(out.stdout.trim());
  } catch {
    console.error(`doctor failed: ${(out.stderr || out.stdout || '').trim().slice(-400)}`);
    process.exit(1);
  }
  console.log(`giants doctor — ${report.ok ? 'all checks passed' : 'problems found'} (python ${report.python})`);
  for (const check of report.checks || []) {
    console.log(`  ${check.ok ? 'OK  ' : 'FAIL'} ${String(check.name).padEnd(22)} ${check.detail}`);
    if (!check.ok && check.fix) console.log(`       -> ${check.fix}`);
  }
  console.log(`  library root: ${report.paths?.dataDir || cfg.dataDir}`);
  process.exit(report.ok ? 0 : 1);
} catch (error) {
  console.error(`doctor failed: ${error.message}${error.hint ? `\n-> ${error.hint}` : ''}`);
  process.exit(1);
}
