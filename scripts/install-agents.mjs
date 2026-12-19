#!/usr/bin/env node
/**
 * Install Shoulders of Giants into Claude Code and/or Codex CLI (skills + MCP).
 * User-level only; touches no project folders.
 *
 *   node scripts/install-agents.mjs                 # skills + MCP for both agents
 *   node scripts/install-agents.mjs --skills-only   # copy skill folders only
 *   node scripts/install-agents.mjs --claude        # only Claude Code
 *   node scripts/install-agents.mjs --codex         # only Codex
 *   node scripts/install-agents.mjs --python <exe>  # interpreter recorded in MCP config
 *   node scripts/install-agents.mjs --dry-run
 *
 * What it writes:
 *   ~/.claude/skills/shoulders-of-giants/          (Claude Code personal skill)
 *   ~/.agents/skills/shoulders-of-giants/          (Codex personal skill)
 *   claude mcp add --scope user shoulders-of-giants -- python <skill>/scripts/mcp_server.py
 *   codex mcp add shoulders-of-giants -- python <skill>/scripts/mcp_server.py
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

import { buildSkill } from './build-skill.mjs';

const argv = process.argv.slice(2);
const has = (name) => argv.includes(name);
const opt = (name, fallback = '') => {
  const i = argv.indexOf(name);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : fallback;
};

const onlyClaude = has('--claude') && !has('--codex');
const onlyCodex = has('--codex') && !has('--claude');
const wantClaude = has('--claude') || !onlyCodex;
const wantCodex = has('--codex') || !onlyClaude;
const skillsOnly = has('--skills-only');
const dryRun = has('--dry-run');
const pythonCmd = opt('--python', process.env.GIANTS_PYTHON || 'python');

const SERVER = 'shoulders-of-giants';
const home = os.homedir();
const claudeSkillDir = path.join(home, '.claude', 'skills', SERVER);
const codexSkillDir = path.join(home, '.agents', 'skills', SERVER);

const quote = (s) => (/[\s"]/.test(String(s)) ? `"${String(s).replaceAll('"', '\\"')}"` : String(s));

// Manual recursive copy: fs.cpSync can fail with EIO on Windows profile dirs
// (observed on ~/.agents/skills), while plain mkdir + copyFile works.
function copyDir(src, dst) {
  fs.mkdirSync(dst, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const from = path.join(src, entry.name);
    const to = path.join(dst, entry.name);
    if (entry.isDirectory()) copyDir(from, to);
    else fs.copyFileSync(from, to);
  }
}

function copySkill(src, dst) {
  if (dryRun) {
    console.log(`[dry-run] copy skill -> ${dst}`);
    return;
  }
  try {
    fs.rmSync(dst, { recursive: true, force: true });
  } catch {
    // a leftover folder is fine: files are overwritten below
  }
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  copyDir(src, dst);
  console.log(`skill -> ${dst}`);
}

function run(cmd, args, { quiet = false } = {}) {
  const isWin = process.platform === 'win32';
  const printable = [cmd, ...args].map(quote).join(' ');
  if (dryRun) {
    console.log(`[dry-run] ${printable}`);
    return { ok: true, out: '' };
  }
  try {
    // Windows needs a shell to resolve npm's .cmd shims; POSIX gets raw argv.
    const out = execFileSync(cmd, isWin ? args.map(quote) : args, {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
      shell: isWin,
      windowsHide: true,
    });
    if (!quiet) console.log(`$ ${printable}`);
    return { ok: true, out: String(out || '') };
  } catch (error) {
    return { ok: false, out: `${error.stdout || ''}${error.stderr || ''}${error.message || ''}` };
  }
}

function registerMcp(label, removeArgs, addArgs, manualEntry) {
  console.log(`\nMCP (${label})`);
  run(removeArgs[0], removeArgs.slice(1), { quiet: true }); // replace our own entry if present
  const res = run(addArgs[0], addArgs.slice(1));
  if (!res.ok) {
    const tail = res.out.trim().split('\n').slice(-1)[0] || 'command failed';
    console.log(`  ! automatic registration failed (${tail})`);
    console.log(`  add this entry manually:\n${manualEntry.replace(/^/gm, '    ')}`);
  }
}

const { outDir, files } = buildSkill();
console.log(`built ${outDir} (${files.length} files)`);

if (wantClaude) copySkill(outDir, claudeSkillDir);
if (wantCodex) copySkill(outDir, codexSkillDir);

if (!skillsOnly) {
  if (wantClaude) {
    const server = path.join(claudeSkillDir, 'scripts', 'mcp_server.py');
    registerMcp(
      'Claude Code',
      ['claude', 'mcp', 'remove', SERVER, '--scope', 'user'],
      ['claude', 'mcp', 'add', '--scope', 'user', SERVER, '--', pythonCmd, server],
      `claude mcp add --scope user ${SERVER} -- ${quote(pythonCmd)} ${quote(server)}`,
    );
  }
  if (wantCodex) {
    const server = path.join(codexSkillDir, 'scripts', 'mcp_server.py');
    registerMcp(
      'Codex',
      ['codex', 'mcp', 'remove', SERVER],
      ['codex', 'mcp', 'add', SERVER, '--', pythonCmd, server],
      `# ~/.codex/config.toml\n[mcp_servers.${SERVER}]\ncommand = "${pythonCmd}"\nargs = ["${server.replaceAll('\\', '/')}"]`,
    );
  }
}

console.log('\nDone. Restart Claude Code / Codex, then:');
console.log('  Claude Code : /shoulders-of-giants   (or just describe the idea)');
console.log('  Codex       : $shoulders-of-giants  (or just describe the idea)');
console.log('  MCP tools   : giants_search, giants_playbook, giants_save_report, giants_library, giants_doctor');
