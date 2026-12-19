#!/usr/bin/env node
/**
 * Build a self-contained cross-agent skill folder:
 *
 *   dist/shoulders-of-giants/
 *   ├── SKILL.md                 (frontmatter + the 6-step method)
 *   ├── references/              (query recipes, platform playbook, report template)
 *   └── scripts/
 *       ├── giants_search.py     CLI entry (python skill/scripts/giants_search.py ...)
 *       ├── mcp_server.py        MCP stdio entry (for Claude Code / Codex / any MCP client)
 *       └── giants/              bundled engine (same code as python/giants, stdlib only)
 *
 * Drop the folder into ~/.claude/skills/ or ~/.agents/skills/ — it needs nothing
 * from this repository afterwards (only Python 3.9+).
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
export const DIST_DIR = path.join(ROOT, 'dist');
export const SKILL_OUT = path.join(DIST_DIR, 'shoulders-of-giants');

function copyFile(from, to) {
  fs.mkdirSync(path.dirname(to), { recursive: true });
  fs.copyFileSync(from, to);
}

function copyTree(from, to, filter = () => true) {
  for (const entry of fs.readdirSync(from, { withFileTypes: true })) {
    const src = path.join(from, entry.name);
    const dst = path.join(to, entry.name);
    if (entry.isDirectory()) {
      if (!filter(src, entry.name, true)) continue;
      copyTree(src, dst, filter);
    } else if (filter(src, entry.name, false)) {
      copyFile(src, dst);
    }
  }
}

export function buildSkill() {
  fs.rmSync(SKILL_OUT, { recursive: true, force: true });
  fs.mkdirSync(SKILL_OUT, { recursive: true });

  copyFile(path.join(ROOT, 'skill', 'SKILL.md'), path.join(SKILL_OUT, 'SKILL.md'));
  copyTree(path.join(ROOT, 'skill', 'references'), path.join(SKILL_OUT, 'references'));

  copyFile(path.join(ROOT, 'skill', 'scripts', 'giants_search.py'), path.join(SKILL_OUT, 'scripts', 'giants_search.py'));
  copyFile(path.join(ROOT, 'scripts', 'mcp_server.py'), path.join(SKILL_OUT, 'scripts', 'mcp_server.py'));
  copyTree(
    path.join(ROOT, 'python', 'giants'),
    path.join(SKILL_OUT, 'scripts', 'giants'),
    (src, name, isDir) => (isDir ? name !== '__pycache__' : name.endsWith('.py')),
  );

  const pkg = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
  const skillMd = fs.readFileSync(path.join(SKILL_OUT, 'SKILL.md'), 'utf8').replace(/\r\n/g, '\n');
  const fm = skillMd.match(/^---\n([\s\S]*?)\n---\n/);
  if (!fm || !/^name:\s*shoulders-of-giants\s*$/m.test(fm[1])) {
    throw new Error('skill/SKILL.md frontmatter is missing `name: shoulders-of-giants`');
  }
  const desc = fm[1].match(/^description:\s*(.+)$/m);
  if (!desc || !desc[1].trim()) throw new Error('skill/SKILL.md frontmatter is missing `description`');
  if (desc[1].length > 500) {
    throw new Error(`skill/SKILL.md description is ${desc[1].length} chars; Codex requires <= 500`);
  }
  fs.writeFileSync(
    path.join(SKILL_OUT, 'VERSION'),
    `${pkg.version}\n`,
    'utf8',
  );

  const files = [];
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(p);
      else files.push(path.relative(SKILL_OUT, p).replaceAll('\\', '/'));
    }
  };
  walk(SKILL_OUT);
  return { outDir: SKILL_OUT, files };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { outDir, files } = buildSkill();
  console.log(`skill built: ${outDir} (${files.length} files)`);
  for (const f of files) console.log('  ' + f);
}
