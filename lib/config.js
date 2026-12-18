import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const PLUGIN_ROOT = path.dirname(HERE);
export const PYTHON_DIR = path.join(PLUGIN_ROOT, 'python');
export const SKILL_DIR = path.join(PLUGIN_ROOT, 'skill');

export const DEFAULTS = {
  dataDir: '',
  pythonPath: '',
  defaultProfile: 'software',
  defaultLimit: 8,
  timeoutSec: 20,
  searchTimeoutMs: 120000,
  githubToken: '',
  verbose: false,
};

function clamp(value, lo, hi) {
  return Math.min(hi, Math.max(lo, value));
}

export function resolveConfig(raw = {}) {
  const merged = { ...DEFAULTS, ...(raw || {}) };
  const dshHome = process.env.DSH_HOME || path.join(os.homedir(), '.dsh');
  const dataDir = path.resolve(
    merged.dataDir || process.env.GIANTS_DATA_DIR || path.join(dshHome, 'data', 'giants'),
  );
  const runsDir = path.join(dataDir, 'runs');
  const reportsDir = path.join(dataDir, 'reports');

  const env = {
    ...process.env,
    // Chinese content + JSON output on Windows need an explicit encoding
    PYTHONUTF8: '1',
    PYTHONIOENCODING: 'utf-8',
    PYTHONPATH: PYTHON_DIR,
    GIANTS_DATA_DIR: dataDir,
  };
  if (merged.githubToken) env.GITHUB_TOKEN = String(merged.githubToken);

  return {
    ...merged,
    dshHome,
    dataDir,
    runsDir,
    reportsDir,
    pythonDir: PYTHON_DIR,
    skillDir: SKILL_DIR,
    pythonPath: merged.pythonPath ? String(merged.pythonPath) : '',
    env,
    defaultLimit: clamp(Number(merged.defaultLimit) || 8, 1, 30),
    timeoutSec: clamp(Number(merged.timeoutSec) || 20, 5, 60),
    searchTimeoutMs: clamp(Number(merged.searchTimeoutMs) || 120000, 20000, 600000),
  };
}

export function ensureDirs(cfg) {
  for (const dir of [cfg.dataDir, cfg.runsDir, cfg.reportsDir]) {
    fs.mkdirSync(dir, { recursive: true });
  }
}

export function describe(cfg) {
  return [
    `插件    ${PLUGIN_ROOT}`,
    `报告库  ${cfg.dataDir}`,
    `Python  ${cfg.pythonPath || '自动探测（python / py -3 / python3）'}`,
    `默认档  ${cfg.defaultProfile} · 每源最多 ${cfg.defaultLimit} 条`,
  ].join('\n');
}
