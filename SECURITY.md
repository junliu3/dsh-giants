# Security Policy

## Scope

`dsh-giants` runs locally. It spawns a bundled Python engine that reads public
websites and writes Markdown/JSON into your DSH data directory. It has no server,
no telemetry, and no third-party runtime dependencies.

## What it sends

- Search keywords and the idea text go to the queried public endpoints (GitHub API,
  HN Algolia, pullpush.io, Bilibili search page, Hugging Face, npm registry,
  Hackaday, sov2ex) — plus whatever your DSH model sends through its own web-search
  tool when it follows the playbook.
- Nothing is sent anywhere else. `GITHUB_TOKEN`, if configured, is only sent to
  `api.github.com` as a bearer token.

## Report a vulnerability

Open a private security advisory on GitHub
(Repository → Security → Advisories → New draft advisory) rather than a public issue.

Please include: affected version, reproduction steps, and what an attacker could read
or overwrite. Relevant areas: path handling of `reportId` / `slug` (must not escape
the report folder), command construction in `lib/runner.js` (no shell), and HTML/JSON
parsing of untrusted responses.

## Handling your data

- Everything the plugin stores lives under `~/.dsh/data/giants/` (or `dataDir`, or
  `GIANTS_DATA_DIR`). Delete that folder to remove runs and reports.
- Report Markdown can quote untrusted pages; treat it as data, not instructions.
