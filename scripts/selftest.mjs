#!/usr/bin/env node
/**
 * Self-test that does not need DSH running: call the real plugin code with a
 * fake ctx.
 *
 *   node scripts/selftest.mjs            # tool registration + doctor + playbook + report library
 *   node scripts/selftest.mjs --online   # also run one live search against real sources (slow)
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const argv = process.argv.slice(2);
const online = argv.includes('--online');

// Keep the self-test out of the real library.
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-giants-selftest-'));
process.env.GIANTS_DATA_DIR = tmp;

const { apply } = await import('../lib/index.js');

const registered = [];
let cleanup = null;
const ctx = {
  logger: { debug: () => {} },
  tools: {
    register(tool) {
      registered.push(tool);
      return () => {};
    },
  },
  effect(factory) {
    cleanup = factory();
  },
};

const api = apply(ctx, { defaultLimit: 3 });
const byName = (name) => registered.find((tool) => tool.name === name);

const failures = [];
function check(label, ok, detail = '') {
  const line = `  ${ok ? 'OK  ' : 'FAIL'} ${label}${detail ? `  ${detail}` : ''}`;
  console.log(line);
  if (!ok) failures.push(label);
}

console.log(`registered ${registered.length} tools: ${registered.map((t) => t.name).join(', ')}`);
check('5 tools registered', registered.length === 5);
check('library root follows GIANTS_DATA_DIR', api.cfg.dataDir === path.resolve(tmp), api.cfg.dataDir);

// 1. doctor (offline: no network probe)
const doctor = await byName('giants_doctor').execute({ probe: false }, {});
check('doctor (offline) passes', doctor.ok === true, doctor.ok ? '' : doctor.text.split('\n').filter((l) => l.includes('FAIL')).join(' '));

// 2. playbook sections
const queriesDoc = await byName('giants_playbook').execute({ section: 'queries' }, {});
check('playbook/queries loads', queriesDoc.ok === true && queriesDoc.text.includes('六类词法'));
const reportDoc = await byName('giants_playbook').execute({ section: 'report' }, {});
check('playbook/report loads template', reportDoc.ok === true && reportDoc.text.includes('Idea Brief'));

// 3. save-report validation + round trip
const shortRes = await byName('giants_save_report').execute({ idea: 'x', markdown: '# 太短' }, {});
check('save_report rejects too-short markdown', shortRes.ok === false);

const sample = [
  '# 巨人报告：自测想法',
  '',
  '> 判定：④ 差异化自研 ｜ 置信度：中',
  '',
  '## 0. Idea Brief',
  '测试用报告正文：先复用，再差异化，最后才自研。',
  '',
  '## 1. 结论先行',
  '- 省下的功：直接 fork 现成开源底座。',
].join('\n');
const saved = await byName('giants_save_report').execute({ idea: '自测想法：自动喂猫器', markdown: sample, slug: 'selftest-cat' }, {});
check('save_report writes report', saved.ok === true && Boolean(saved.data?.id), saved.ok ? saved.data.id : saved.text);
check('report.md exists on disk', saved.ok && fs.existsSync(path.join(api.cfg.reportsDir, saved.data.id, 'report.md')));

// 4. library list + read
const listed = await byName('giants_library').execute({ action: 'list', keyword: '喂猫器' }, {});
check('library lists saved report', listed.ok === true && (listed.data.items || []).some((item) => item.id === saved.data.id));
const readBack = await byName('giants_library').execute({ action: 'read', reportId: saved.data?.id || 'missing' }, {});
check('library reads report body', readBack.ok === true && readBack.text.includes('自测想法'));
const badRead = await byName('giants_library').execute({ action: 'read', reportId: '../../etc' }, {});
check('library rejects bad report id', badRead.ok === false);

// 5. optional live search
if (online) {
  const started = Date.now();
  const search = await byName('giants_search').execute(
    {
      idea: '用 AI 帮人记单词的小程序',
      queries: ['AI 背单词', 'AI vocabulary app', 'Anki alternative'],
      profile: 'software',
      limit: 3,
    },
    {},
  );
  const meta = search.data?.meta;
  check('live search returns results', search.ok === true && Boolean(meta?.source_status), `${((Date.now() - started) / 1000).toFixed(1)}s`);
  if (meta?.source_status) {
    const summary = Object.entries(meta.source_status).map(([k, v]) => `${k}:${v.status}:${v.count}`).join(' ');
    console.log(`       source_status -> ${summary}`);
  }
  check('raw json saved', Boolean(search.data?.rawJson) && fs.existsSync(search.data.rawJson));
  check('raw markdown saved', Boolean(search.data?.rawMd) && fs.existsSync(search.data.rawMd));
}

cleanup?.();
fs.rmSync(tmp, { recursive: true, force: true });

console.log(failures.length ? `\n${failures.length} check(s) failed` : '\nselftest passed');
process.exit(failures.length ? 1 : 0);
