import fs from 'node:fs';
import path from 'node:path';

import { ensureDirs } from './config.js';
import { EngineError, formatEngineError, runEngine } from './runner.js';

const OUTPUT_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  properties: {
    text: { type: 'string' },
    ok: { type: 'boolean' },
    data: { type: 'object', additionalProperties: true },
  },
  required: ['text', 'ok'],
};

const renderText = (_args, value) => [{ type: 'text', text: String(value?.text ?? '') }];

const REPORT_ID_RE = /^[a-z0-9][a-z0-9-]{1,64}$/;
const RESULT_CHAR_CAP = 14000;
const DOC_CHAR_CAP = 18000;

const PLAYBOOK_FILES = {
  overview: ['SKILL.md'],
  queries: [path.join('references', 'query-recipes.md')],
  platforms: [path.join('references', 'platform-playbook.md')],
  report: [path.join('references', 'report-template.md')],
};
PLAYBOOK_FILES.all = [
  ...PLAYBOOK_FILES.overview,
  ...PLAYBOOK_FILES.queries,
  ...PLAYBOOK_FILES.platforms,
  ...PLAYBOOK_FILES.report,
];

function clip(text, cap, note) {
  const body = String(text ?? '');
  if (body.length <= cap) return body;
  return `${body.slice(0, cap)}\n\n…（已截断，完整内容见 ${note}）`;
}

function clamp(value, lo, hi) {
  return Math.min(hi, Math.max(lo, value));
}

function pad(n) {
  return String(n).padStart(2, '0');
}

function newRunId() {
  const d = new Date();
  const stamp = `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}-${pad(d.getHours())}${pad(d.getMinutes())}${pad(d.getSeconds())}`;
  const rand = Math.random().toString(36).slice(2, 6);
  return `run-${stamp}-${rand}`;
}

function parseJsonOutput(stdout, stderr) {
  try {
    return JSON.parse(String(stdout).trim());
  } catch {
    const detail = (stderr || stdout || '').trim().slice(-400);
    throw new EngineError('引擎返回的结果不是合法 JSON', {
      code: 'BAD_OUTPUT',
      detail,
      hint: '运行 giants_doctor 检查环境；若仍失败，附上这段输出反馈',
    });
  }
}

function errorText(error, stdout = '', stderr = '') {
  const head = formatEngineError(error, stdout, stderr);
  return error?.detail ? `${head}\n${error.detail}` : head;
}

export function createTools({ cfg, log = () => {} }) {
  return [
    {
      name: 'giants_doctor',
      description:
        '检查「站在巨人的肩膀上 / Shoulders of Giants」先例检索插件的运行环境：Python、检索引擎、报告库写权限、GitHub token，以及默认联网探测 GitHub / Hacker News / Bilibili 是否可达。用户问「这个插件能不能用 / 怎么没结果 / 报错了」时先调用它。',
      parameters: {
        type: 'object',
        additionalProperties: false,
        properties: {
          probe: { type: 'boolean', default: true, description: '是否联网探测数据源可达性（默认 true）' },
        },
      },
      timeoutMs: 30000,
      output: { schema: OUTPUT_SCHEMA, render: renderText },
      async execute(args = {}) {
        const probe = args.probe !== false;
        try {
          const argv = ['doctor', '--json', ...(probe ? ['--probe'] : [])];
          const { stdout, stderr } = await runEngine(cfg, argv, { timeoutMs: 25000 });
          const report = parseJsonOutput(stdout, stderr);
          const lines = [`环境自检：${report.ok ? '全部通过' : '存在未通过项'}`];
          for (const check of report.checks || []) {
            lines.push(`  ${check.ok ? 'OK  ' : 'FAIL'} ${check.name}  ${check.detail}`);
            if (!check.ok && check.fix) lines.push(`       -> ${check.fix}`);
          }
          lines.push(`报告库 ${report.paths?.dataDir || cfg.dataDir}`);
          return { ok: Boolean(report.ok), text: lines.join('\n'), data: report };
        } catch (error) {
          return {
            ok: false,
            text: `自检执行失败：${errorText(error)}`,
            data: { error: error?.message || String(error), code: error?.code || '' },
          };
        }
      },
    },

    {
      name: 'giants_search',
      description:
        '先例检索主工具：给定一个「我想做一个 X」的想法，并行搜索 GitHub、Hacker News、Reddit、Bilibili、Hugging Face、npm、Hackaday、V2EX 八个公开数据源，返回带热度/活跃时间/许可的 Markdown 摘要，并把原始 JSON/MD 存进报告库。建议先用 `giants_playbook` 取查询词配方，把 4–8 个中英查询词按重要性放进 queries；不传 queries 时按 idea 自动扩词（效果较弱）。单源失败只体现在 source_status 里，不会中断整体。',
      parameters: {
        type: 'object',
        additionalProperties: false,
        properties: {
          idea: { type: 'string', description: '一句话想法，如「帮人用 AI 记单词的小程序」' },
          queries: {
            type: 'array',
            items: { type: 'string' },
            description: '搜索词（建议 4–8 个，中英都要，靠前的优先；GitHub 只用前 4 个）',
          },
          profile: {
            type: 'string',
            enum: ['software', 'ai', 'hardware', 'content', 'business', 'all'],
            description: '数据源组合：software（默认）/ ai / hardware / content / business / all',
          },
          sources: {
            type: 'array',
            items: { type: 'string', enum: ['github', 'hn', 'reddit', 'huggingface', 'npm', 'hackaday', 'bilibili', 'v2ex'] },
            description: '可选，手动指定数据源（优先于 profile，适合本地网络不通某些源时）',
          },
          limit: { type: 'number', description: '每个数据源最多保留多少条，默认 8，范围 1–15' },
          timeoutSec: { type: 'number', description: '单次请求超时秒数，默认 20，范围 5–45' },
        },
        required: ['idea'],
      },
      timeoutMs: 150000,
      output: { schema: OUTPUT_SCHEMA, render: renderText },
      async execute(args = {}) {
        const idea = String(args.idea || '').trim();
        if (!idea) throw new Error('idea 不能为空');
        const queries = Array.isArray(args.queries)
          ? args.queries.map((q) => String(q).trim()).filter(Boolean)
          : [];
        const profile = String(args.profile || cfg.defaultProfile || 'software');
        const limit = clamp(Math.round(Number(args.limit) || cfg.defaultLimit), 1, 15);
        const timeoutSec = clamp(Math.round(Number(args.timeoutSec) || cfg.timeoutSec), 5, 45);

        ensureDirs(cfg);
        const runId = newRunId();
        const runDir = path.join(cfg.runsDir, runId);
        fs.mkdirSync(runDir, { recursive: true });
        const rawJson = path.join(runDir, 'giants_raw.json');
        const rawMd = path.join(runDir, 'giants_raw.md');

        const argv = [
          'search',
          '--idea', idea,
          '--profile', profile,
          '--limit', String(limit),
          '--timeout', String(timeoutSec),
          '--out', rawJson,
          '--md', rawMd,
          '--quiet',
          '--json',
        ];
        for (const q of queries) argv.push('-q', q);
        if (Array.isArray(args.sources) && args.sources.length) {
          argv.push('--sources', args.sources.map((s) => String(s).trim()).filter(Boolean).join(','));
        }

        log(`search ${runId} profile=${profile} limit=${limit} queries=${queries.length || 'auto'}`);
        let out;
        try {
          out = await runEngine(cfg, argv, { timeoutMs: cfg.searchTimeoutMs });
        } catch (error) {
          return { ok: false, text: `检索失败：${errorText(error)}`, data: { runId } };
        }
        if (out.code !== 0) {
          return {
            ok: false,
            text: `检索失败：${errorText(new Error('engine exit'), out.stdout, out.stderr)}`,
            data: { runId, code: out.code },
          };
        }

        let result;
        try {
          result = parseJsonOutput(out.stdout, out.stderr);
        } catch (error) {
          return { ok: false, text: `检索失败：${errorText(error)}`, data: { runId } };
        }

        const status = result.meta?.source_status || {};
        const anyOk = Object.values(status).some((s) => s && s.status !== 'error');
        let text = fs.existsSync(rawMd) ? fs.readFileSync(rawMd, 'utf8') : '';
        if (!anyOk) text = `⚠ 本轮所有数据源都失败了，不要据此判断「没人做过」。\n${text}`;
        text = clip(text, RESULT_CHAR_CAP, rawMd);

        return {
          ok: anyOk,
          text,
          data: {
            runId,
            rawJson,
            rawMd,
            idea,
            profile,
            meta: result.meta,
            total: Array.isArray(result.items) ? result.items.length : 0,
          },
        };
      },
    },

    {
      name: 'giants_playbook',
      description:
        '读取「站在巨人的肩膀上」方法论手册：overview=6 步工作流与五档判定；queries=六类扩词配方与平台黑话；platforms=各平台检索入口、site: 语法、按点子类型选战场；report=报告模板；all=全部。在用户说「我想做一个 X，先看看有没有人做过」时先取 queries（及 platforms），再调 giants_search。',
      parameters: {
        type: 'object',
        additionalProperties: false,
        properties: {
          section: {
            type: 'string',
            enum: ['overview', 'queries', 'platforms', 'report', 'all'],
            default: 'overview',
            description: '要读取的章节，默认 overview',
          },
        },
      },
      timeoutMs: 10000,
      output: { schema: OUTPUT_SCHEMA, render: renderText },
      async execute(args = {}) {
        const section = PLAYBOOK_FILES[args.section] ? args.section : 'overview';
        const files = PLAYBOOK_FILES[section];
        const parts = [];
        const missing = [];
        for (const rel of files) {
          const file = path.join(cfg.skillDir, rel);
          if (!fs.existsSync(file)) {
            missing.push(file);
            continue;
          }
          parts.push(fs.readFileSync(file, 'utf8').trim());
        }
        if (!parts.length) {
          return {
            ok: false,
            text: `找不到手册文件：${missing.join(', ')}（请确认安装目录里包含 skill/ 文件夹）`,
            data: { section, missing },
          };
        }
        const joined = parts.join('\n\n---\n\n');
        const text = clip(joined, DOC_CHAR_CAP, missing.length ? files.join(', ') : path.join(cfg.skillDir, String(files[0])));
        return {
          ok: true,
          text,
          data: { section, files: files.map((f) => path.join(cfg.skillDir, f)), chars: joined.length },
        };
      },
    },

    {
      name: 'giants_save_report',
      description:
        '把一份「巨人报告」Markdown 存进报告库（reports/<日期>-<slug>/report.md + meta.json），返回编号与路径。先按 giants_playbook(report) 的模板写好完整报告正文，再调用本工具；保存后用编号还能被 giants_library 读回。',
      parameters: {
        type: 'object',
        additionalProperties: false,
        properties: {
          idea: { type: 'string', description: '报告对应的想法（一句话）' },
          markdown: { type: 'string', description: '完整报告正文（Markdown，至少 80 字，建议按模板 0–8 节）' },
          slug: { type: 'string', description: '可选，英文短名（小写字母、数字、短横线），用来生成报告编号' },
        },
        required: ['idea', 'markdown'],
      },
      timeoutMs: 25000,
      output: { schema: OUTPUT_SCHEMA, render: renderText },
      async execute(args = {}) {
        const idea = String(args.idea || '').trim();
        const markdown = String(args.markdown || '');
        if (!idea) return { ok: false, text: 'idea 不能为空' };
        if (markdown.trim().length < 80) {
          return { ok: false, text: '报告内容太短（至少 80 字）。请按 giants_playbook(report) 的模板补全后再保存。' };
        }
        const argv = ['save-report', '--idea', idea];
        const slug = String(args.slug || '').trim();
        if (slug) argv.push('--slug', slug);
        try {
          const out = await runEngine(cfg, argv, { input: markdown, timeoutMs: 20000 });
          const res = parseJsonOutput(out.stdout, out.stderr);
          if (!res.ok) return { ok: false, text: `保存失败：${res.error || '未知原因'}`, data: res };
          const text = [
            '报告已保存',
            `编号 ${res.id}`,
            `文件 ${res.path}`,
            `${res.chars} 字｜${res.created_at}`,
          ].join('\n');
          return { ok: true, text, data: res };
        } catch (error) {
          return { ok: false, text: `保存失败：${errorText(error)}`, data: { error: error?.message || String(error) } };
        }
      },
    },

    {
      name: 'giants_library',
      description:
        '浏览已保存的巨人报告库。action=list 列出报告（可按关键词筛选）；action=read 读回某份报告正文（参数 reportId）。用户问「之前查过哪些点子 / 把上次那份报告发我看看」时使用。',
      parameters: {
        type: 'object',
        additionalProperties: false,
        properties: {
          action: { type: 'string', enum: ['list', 'read'], default: 'list' },
          keyword: { type: 'string', description: 'list 时的想法/编号关键词' },
          limit: { type: 'number', default: 20, description: 'list 返回条数，默认 20' },
          reportId: { type: 'string', description: 'read 时的报告编号（如 20261218-ai-video-clipper）' },
        },
        required: ['action'],
      },
      timeoutMs: 15000,
      output: { schema: OUTPUT_SCHEMA, render: renderText },
      async execute(args = {}) {
        const action = args.action || 'list';
        if (action === 'read') {
          const id = String(args.reportId || '').trim();
          if (!REPORT_ID_RE.test(id)) {
            return { ok: false, text: 'reportId 不合法（只允许小写字母、数字和短横线）' };
          }
          const dir = path.join(cfg.reportsDir, id);
          const file = path.join(dir, 'report.md');
          if (!fs.existsSync(file)) return { ok: false, text: `找不到报告 ${id}（报告库 ${cfg.reportsDir}）` };
          let meta = {};
          try {
            meta = JSON.parse(fs.readFileSync(path.join(dir, 'meta.json'), 'utf8'));
          } catch {
            meta = {};
          }
          const body = fs.readFileSync(file, 'utf8');
          const head = `报告 ${id}｜${meta.idea || ''}｜${meta.created_at || ''}`;
          return {
            ok: true,
            text: `${head}\n\n${clip(body, RESULT_CHAR_CAP, file)}`,
            data: { id, ...meta, path: file },
          };
        }

        const limit = clamp(Math.round(Number(args.limit) || 20), 1, 100);
        const keyword = String(args.keyword || '').trim().toLowerCase();
        let names = [];
        try {
          names = fs.readdirSync(cfg.reportsDir, { withFileTypes: true })
            .filter((entry) => entry.isDirectory() && REPORT_ID_RE.test(entry.name))
            .map((entry) => entry.name);
        } catch {
          return { ok: true, text: `报告库还是空的：${cfg.reportsDir}`, data: { items: [] } };
        }
        const items = [];
        for (const id of names) {
          let meta = {};
          try {
            meta = JSON.parse(fs.readFileSync(path.join(cfg.reportsDir, id, 'meta.json'), 'utf8'));
          } catch {
            meta = {};
          }
          const idea = meta.idea || id;
          if (keyword && !idea.toLowerCase().includes(keyword) && !id.toLowerCase().includes(keyword)) continue;
          items.push({ id, idea, chars: meta.chars || 0, createdAt: meta.created_at || '' });
        }
        items.sort((a, b) => String(b.createdAt).localeCompare(String(a.createdAt)));
        const page = items.slice(0, limit);
        if (!page.length) {
          return { ok: true, text: `没有匹配的报告（报告库 ${cfg.reportsDir}）`, data: { items: [] } };
        }
        const lines = [`报告库共 ${items.length} 份，显示前 ${page.length} 份：`];
        for (const item of page) {
          lines.push(`- ${item.id}｜${item.idea}｜${item.chars} 字｜${item.createdAt || '未知时间'}`);
        }
        return { ok: true, text: lines.join('\n'), data: { items: page, total: items.length, root: cfg.reportsDir } };
      },
    },
  ];
}
