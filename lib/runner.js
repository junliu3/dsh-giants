/**
 * Spawns `python -m giants.cli ...` with the bundled engine directory on PYTHONPATH.
 * The engine is stdlib-only, so any Python 3.9+ works; no venv, no bootstrap.
 */
import { execFile } from 'node:child_process';

import { PYTHON_DIR } from './config.js';

const MAX_BUFFER = 16 * 1024 * 1024;

export class EngineError extends Error {
  constructor(message, { code = 'ENGINE_FAILED', hint = '', detail = '' } = {}) {
    super(message);
    this.name = 'EngineError';
    this.code = code;
    this.hint = hint;
    this.detail = detail;
  }
}

function candidates(cfg) {
  if (cfg.pythonPath) return [{ cmd: cfg.pythonPath, pre: [] }];
  if (process.platform === 'win32') {
    return [
      { cmd: 'python', pre: [] },
      { cmd: 'py', pre: ['-3'] },
      { cmd: 'python3', pre: [] },
    ];
  }
  return [
    { cmd: 'python3', pre: [] },
    { cmd: 'python', pre: [] },
  ];
}

let cachedPython = null;

function execOnce(cmd, args, { input, timeoutMs, env }) {
  return new Promise((resolve) => {
    const child = execFile(
      cmd,
      args,
      {
        cwd: PYTHON_DIR,
        env,
        timeout: timeoutMs,
        maxBuffer: MAX_BUFFER,
        windowsHide: true,
        encoding: 'utf8',
      },
      (error, stdout, stderr) => {
        resolve({ error, stdout: stdout || '', stderr: stderr || '' });
      },
    );
    if (input != null) {
      // The child may exit before reading stdin (bad args, unknown command);
      // an EPIPE here must not become an unhandled error.
      child.stdin.on('error', () => {});
      child.stdin.end(String(input), 'utf8');
    }
  });
}

/**
 * Run one engine subcommand. Resolves with { stdout, stderr, code } for any
 * completed process (callers decide whether a non-zero exit is fatal), and
 * throws EngineError only when no interpreter could be spawned or the timeout hit.
 */
export async function runEngine(cfg, argv, { input = null, timeoutMs = 30000 } = {}) {
  const all = candidates(cfg);
  let order = all;
  if (!cfg.pythonPath && cachedPython) {
    order = [cachedPython, ...all.filter((c) => c.cmd !== cachedPython.cmd || c.pre.join(' ') !== cachedPython.pre.join(' '))];
  }

  for (const cand of order) {
    const args = [...cand.pre, '-m', 'giants.cli', ...argv];
    const { error, stdout, stderr } = await execOnce(cand.cmd, args, {
      input,
      timeoutMs,
      env: cfg.env,
    });

    if (error && error.code === 'ENOENT') continue;
    if (!cfg.pythonPath) cachedPython = cand;

    if (error && error.killed) {
      throw new EngineError(`引擎执行超时（${Math.round(timeoutMs / 1000)}s）`, {
        code: 'ENGINE_TIMEOUT',
        hint: '减少查询词，或用 sources 参数只查 2–3 个数据源后重试',
      });
    }
    const code = typeof error?.code === 'number' ? error.code : error ? 1 : 0;
    return { stdout, stderr, code };
  }

  throw new EngineError(
    `找不到可用的 Python（试过：${all.map((c) => c.cmd).join(', ')}）`,
    {
      code: 'PYTHON_MISSING',
      hint: '安装 Python 3.9+ 并加入 PATH，或在 cordis.patch.yml 里把 pythonPath 设为 python.exe 的完整路径',
    },
  );
}

export function formatEngineError(error, stdout = '', stderr = '') {
  if (error instanceof EngineError) {
    return `${error.message}${error.hint ? `\n建议：${error.hint}` : ''}`;
  }
  const detail = (stderr || stdout || error?.message || String(error)).trim();
  return `引擎执行失败：${detail.slice(-600)}`;
}
