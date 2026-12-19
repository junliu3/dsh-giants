#!/usr/bin/env node
/**
 * Manifest sanity check — runs in CI, no dependencies.
 *
 * Verifies that package.json, cordis.patch.yml, the tool table and the bundled
 * skill files agree, so a rename can never ship half-done.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { resolveConfig } from '../lib/config.js';
import { createTools } from '../lib/tools.js';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const errors = [];

const pkg = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
const patch = fs.readFileSync(path.join(ROOT, 'cordis.patch.yml'), 'utf8');

const patchId = patch.match(/-\s+id:\s*([A-Za-z0-9._-]+)/)?.[1];
const patchName = patch.match(/name:\s*([A-Za-z0-9._-]+)/)?.[1];

if (patchId !== pkg.name) {
  errors.push(`cordis.patch.yml id "${patchId}" != package.json name "${pkg.name}"`);
}
if (patchName !== pkg.name) {
  errors.push(`cordis.patch.yml name "${patchName}" != package.json name "${pkg.name}"`);
}
if (!fs.existsSync(path.join(ROOT, pkg.main))) {
  errors.push(`package.json main "${pkg.main}" does not exist`);
}
if (!pkg.dsh?.bundle?.patch) {
  errors.push('package.json is missing dsh.bundle.patch');
}
if (!fs.existsSync(path.join(ROOT, pkg.dsh.bundle.patch))) {
  errors.push(`bundle patch "${pkg.dsh.bundle.patch}" does not exist`);
}
for (const required of ['SKILL.md', 'references/query-recipes.md', 'references/platform-playbook.md', 'references/report-template.md']) {
  if (!fs.existsSync(path.join(ROOT, 'skill', required))) {
    errors.push(`skill/${required} is missing`);
  }
}
for (const required of ['scripts/mcp_server.py', 'scripts/build-skill.mjs', 'scripts/install-agents.mjs', 'python/giants/mcp_server.py']) {
  if (!fs.existsSync(path.join(ROOT, required))) {
    errors.push(`${required} is missing`);
  }
}
const skillMd = fs.readFileSync(path.join(ROOT, 'skill', 'SKILL.md'), 'utf8').replace(/\r\n/g, '\n');
const frontmatter = skillMd.match(/^---\n([\s\S]*?)\n---\n/);
if (!frontmatter || !/^name:\s*shoulders-of-giants\s*$/m.test(frontmatter[1])) {
  errors.push('skill/SKILL.md frontmatter must declare name: shoulders-of-giants');
} else {
  const desc = frontmatter[1].match(/^description:\s*(.+)$/m);
  if (!desc) errors.push('skill/SKILL.md frontmatter is missing description');
  else if (desc[1].length > 500) errors.push(`skill/SKILL.md description is ${desc[1].length} chars (max 500 for Codex)`);
}

// Never execute anything here: createTools only builds objects.
const cfg = resolveConfig({});
const tools = createTools({ cfg, log: () => {} });
const names = tools.map((tool) => tool.name);

if (tools.length === 0) {
  errors.push('no tools registered');
}
if (new Set(names).size !== names.length) {
  errors.push(`duplicate tool names: ${names.join(', ')}`);
}
for (const tool of tools) {
  if (!/^giants_[a-z][a-z0-9_]*$/.test(tool.name)) {
    errors.push(`tool name "${tool.name}" is not giants_snake_case`);
  }
  if (typeof tool.description !== 'string' || tool.description.length < 20) {
    errors.push(`tool "${tool.name}" has a missing or too short description`);
  }
  if (tool.parameters?.type !== 'object') {
    errors.push(`tool "${tool.name}" parameters must be a JSON object schema`);
  }
  if (typeof tool.execute !== 'function') {
    errors.push(`tool "${tool.name}" has no execute()`);
  }
  if (typeof tool.output?.render !== 'function') {
    errors.push(`tool "${tool.name}" has no output.render`);
  }
  if (!(Number(tool.timeoutMs) >= 1000)) {
    errors.push(`tool "${tool.name}" has no sane timeoutMs`);
  }
}

if (errors.length) {
  console.error('manifest check failed:');
  for (const error of errors) console.error(`  - ${error}`);
  process.exit(1);
}

console.log(`manifest OK — ${pkg.name}@${pkg.version}, ${tools.length} tools: ${names.join(', ')}`);
