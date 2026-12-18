#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shoulders of Giants — multi-source prior-art search engine (stdlib only).

Direct public, no-auth sources searched in parallel:
  github, hn, reddit (pullpush mirror), bilibili, huggingface, npm, hackaday, v2ex

Every source is isolated: a timeout / 403 / parse failure lands in
meta.source_status and never aborts the run. Optional env: GITHUB_TOKEN.
"""
import concurrent.futures as cf
import datetime as dt
import html as html_lib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
DEFAULT_TIMEOUT = 20

ALL_SOURCES = ["github", "hn", "reddit", "huggingface", "npm", "hackaday", "bilibili", "v2ex"]

PROFILES = {
    "software": ["github", "hn", "reddit", "npm", "v2ex", "bilibili"],
    "ai": ["github", "hn", "reddit", "huggingface", "npm", "bilibili", "v2ex"],
    "hardware": ["github", "hn", "reddit", "hackaday", "bilibili", "v2ex"],
    "content": ["bilibili", "v2ex", "hn", "reddit"],
    "business": ["hn", "reddit", "github", "v2ex"],
    "all": ALL_SOURCES,
}

# How many of the given queries each source actually spends a request on.
SOURCE_QUERY_CAP = {
    "github": 4,       # unauthenticated search API: 10 req/min
    "reddit": 3,       # pullpush archive is slow and occasionally resets
    "npm": 5,
    "huggingface": 5,
    "hn": 6,
    "bilibili": 6,
    "hackaday": 5,
    "v2ex": 6,
}
SOURCE_TIMEOUT = {"reddit": 32, "bilibili": 25, "github": 20}

SOURCE_LABEL = {
    "github": "GitHub",
    "hn": "Hacker News",
    "reddit": "Reddit",
    "huggingface": "Hugging Face",
    "npm": "npm",
    "hackaday": "Hackaday",
    "bilibili": "Bilibili",
    "v2ex": "V2EX",
}

STOPWORDS = {
    "app", "apps", "the", "for", "and", "with", "tool", "tools", "best", "open",
    "source", "free", "online", "based", "using", "make", "how", "your", "you",
    "from", "that", "this", "alternative", "alternatives", "software", "website",
}


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def fetch(url, timeout=DEFAULT_TIMEOUT, headers=None):
    req_headers = {
        "User-Agent": UA,
        "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "ignore")


def clean(text, limit=None):
    if not text:
        return ""
    text = html_lib.unescape(re.sub(r"<[^>]+>", " ", str(text)))
    text = re.sub(r"\s+", " ", text).strip()
    if limit and len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def make_item(source, title, url, author="", summary="", created="", updated="",
              metrics=None, extra=None):
    return {
        "source": source,
        "title": clean(title),
        "url": url,
        "author": clean(author),
        "summary": clean(summary, 260),
        "created": (created or "")[:10],
        "updated": (updated or "")[:10],
        "metrics": metrics or {},
        "extra": extra or {},
    }


def num(v):
    return v if isinstance(v, (int, float)) else 0


def cn_count(text):
    """'2.1万' -> 21000, '1.2亿' -> 120000000, '345' -> 345."""
    if not text:
        return 0
    m = re.search(r"([\d.]+)\s*([万亿wWkK]?)", text.replace(",", ""))
    if not m:
        return 0
    try:
        v = float(m.group(1))
    except ValueError:
        return 0
    unit = m.group(2)
    if unit == "万" or unit in ("w", "W"):
        v *= 10_000
    elif unit == "亿":
        v *= 100_000_000
    elif unit in ("k", "K"):
        v *= 1_000
    return int(v)


def query_tokens(query):
    """ASCII words (>=3 chars) + CJK bigrams, used for a light relevance guard."""
    toks = set()
    for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-]+", query or ""):
        lw = w.lower().strip("-")
        if len(lw) >= 3 and lw not in STOPWORDS:
            toks.add(lw)
    for run in re.findall(r"[\u4e00-\u9fff]{2,}", query or ""):
        for i in range(len(run) - 1):
            toks.add(run[i : i + 2])
    return toks


def relevance_filter(rows, haystack_fn, query):
    """Drop fuzzy-search noise (popular-but-unrelated repos/packages); keep originals if nothing matches."""
    toks = query_tokens(query)
    if not toks or not rows:
        return rows
    kept = [r for r in rows if any(t in haystack_fn(r).lower() for t in toks)]
    return kept or rows


# --------------------------------------------------------------------------- #
# per-source searchers: search_xxx(query, limit, timeout) -> [item]
# --------------------------------------------------------------------------- #
def search_github(query, limit, timeout):
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    q = urllib.parse.quote(query)
    url = (
        f"https://api.github.com/search/repositories?q={q}"
        f"&sort=stars&order=desc&per_page={min(max(limit, 1), 30)}"
    )
    try:
        data = json.loads(fetch(url, timeout, headers))
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise RuntimeError("GitHub 限流或拒绝访问 (HTTP %s)，可设 GITHUB_TOKEN 或稍后重试" % e.code)
        raise
    out = []
    for r in data.get("items", []):
        lic = (r.get("license") or {}).get("spdx_id") or ""
        if lic == "NOASSERTION":
            lic = ""
        metrics = {"stars": num(r.get("stargazers_count")), "forks": num(r.get("forks_count"))}
        if r.get("language"):
            metrics["lang"] = r["language"]
        if lic:
            metrics["license"] = lic
        extra = {
            "full_name": r.get("full_name", ""),
            "topics": r.get("topics", [])[:8],
            "archived": bool(r.get("archived")),
            "open_issues": num(r.get("open_issues_count")),
            "homepage": r.get("homepage") or "",
        }
        out.append(
            make_item(
                "github",
                r.get("full_name", ""),
                r.get("html_url", ""),
                author=(r.get("owner") or {}).get("login", ""),
                summary=r.get("description") or "",
                created=r.get("created_at") or "",
                updated=r.get("pushed_at") or "",
                metrics=metrics,
                extra=extra,
            )
        )
    return relevance_filter(
        out,
        lambda it: " ".join([it["title"], it["summary"], " ".join(it["extra"].get("topics", []))]),
        query,
    )


def search_hn(query, limit, timeout):
    url = (
        "https://hn.algolia.com/api/v1/search?query=%s&tags=story&hitsPerPage=%d"
        % (urllib.parse.quote(query), min(max(limit, 1), 30))
    )
    data = json.loads(fetch(url, timeout))
    out = []
    for h in data.get("hits", []):
        title = h.get("title") or h.get("story_title") or ""
        if not title:
            continue
        oid = h.get("objectID", "")
        link = h.get("url") or f"https://news.ycombinator.com/item?id={oid}"
        out.append(
            make_item(
                "hn",
                title,
                link,
                author=h.get("author", ""),
                summary=(h.get("story_text") or "")[:200],
                created=h.get("created_at") or "",
                metrics={
                    "points": num(h.get("points")),
                    "comments": num(h.get("num_comments")),
                },
                extra={"hn_discuss": f"https://news.ycombinator.com/item?id={oid}"},
            )
        )
    return out


def search_reddit(query, limit, timeout):
    # Reddit's own search JSON is blocked on many networks; pullpush.io mirrors
    # public submissions and needs no auth.
    url = (
        "https://api.pullpush.io/reddit/search/submission/?q=%s&size=%d&sort_type=score&sort=desc"
        % (urllib.parse.quote(query), min(max(limit, 1), 25))
    )
    data = json.loads(fetch(url, timeout))
    out = []
    for r in data.get("data", []):
        permalink = r.get("permalink") or ""
        link = ("https://www.reddit.com" + permalink) if permalink.startswith("/") else (
            permalink or r.get("full_link") or ""
        )
        if not link:
            continue
        created = ""
        ts = r.get("created_utc")
        if isinstance(ts, (int, float)):
            created = dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")
        out.append(
            make_item(
                "reddit",
                r.get("title", ""),
                link,
                author=r.get("author", ""),
                summary=(r.get("selftext") or "")[:220],
                created=created,
                metrics={
                    "score": num(r.get("score")),
                    "comments": num(r.get("num_comments")),
                    "subreddit": r.get("subreddit", ""),
                },
                extra={"discuss": link},
            )
        )
    return out


def search_bilibili(query, limit, timeout):
    url = "https://search.bilibili.com/all?keyword=" + urllib.parse.quote(query)
    page = fetch(url, timeout)
    out, seen, prev_end = [], set(), 0
    # each video card carries an <h3 class="bili-video-card__info--tit" title="...">
    # layout order inside one grid cell: cover + stats mask -> title -> author/date.
    # So the stats between the previous title and this title belong to this card.
    for m in re.finditer(r'bili-video-card__info--tit"\s+title="([^"]+)"', page):
        title = html_lib.unescape(m.group(1))
        stats_chunk = page[prev_end:m.end()]
        prev_end = m.end()
        tail = page[m.end(): m.end() + 2000]
        head = page[max(0, m.start() - 2500):m.start()]
        bv = re.findall(r"BV[0-9A-Za-z]{10}", head) or re.findall(r"BV[0-9A-Za-z]{10}", tail)
        if not bv:
            continue
        bvid = bv[-1]
        if bvid in seen:
            continue
        seen.add(bvid)
        author = re.search(r'bili-video-card__info--author"[^>]*>([^<]+)<', tail)
        date = re.search(r'bili-video-card__info--date"[^>]*>\s*·?\s*([^<]+)<', tail)
        plays = re.search(
            r"bili-video-card__stats--item.*?<span[^>]*>([^<]+)</span>", stats_chunk, re.S
        )
        metrics = {}
        if plays:
            metrics["plays"] = cn_count(plays.group(1))
            metrics["plays_text"] = clean(plays.group(1))
        out.append(
            make_item(
                "bilibili",
                title,
                f"https://www.bilibili.com/video/{bvid}/",
                author=author.group(1).strip() if author else "",
                created=date.group(1).strip() if date else "",
                metrics=metrics,
                extra={"bvid": bvid},
            )
        )
        if len(out) >= limit:
            break
    return out


def search_huggingface(query, limit, timeout):
    url = (
        "https://huggingface.co/api/models?search=%s&limit=%d&sort=downloads&direction=-1"
        % (urllib.parse.quote(query), min(max(limit, 1), 30))
    )
    data = json.loads(fetch(url, timeout))
    out = []
    for m in data if isinstance(data, list) else []:
        mid = m.get("id") or m.get("modelId") or ""
        if not mid:
            continue
        out.append(
            make_item(
                "huggingface",
                mid,
                "https://huggingface.co/" + mid,
                summary=m.get("pipeline_tag") or "",
                updated=m.get("lastModified") or "",
                metrics={"downloads": num(m.get("downloads")), "likes": num(m.get("likes"))},
                extra={"tags": (m.get("tags") or [])[:8]},
            )
        )
    return out


def search_npm(query, limit, timeout):
    url = "https://registry.npmjs.org/-/v1/search?text=%s&size=%d" % (
        urllib.parse.quote(query),
        min(max(limit, 1), 25),
    )
    data = json.loads(fetch(url, timeout))
    out = []
    for o in data.get("objects", []):
        p = o.get("package", {})
        links = p.get("links", {})
        name = p.get("name", "")
        if not name:
            continue
        out.append(
            make_item(
                "npm",
                name,
                links.get("repository") or links.get("npm") or f"https://www.npmjs.com/package/{name}",
                author=(p.get("publisher") or {}).get("username", ""),
                summary=p.get("description") or "",
                updated=p.get("date") or "",
                metrics={
                    "monthly_downloads": num((o.get("downloads") or {}).get("monthly")),
                    "version": p.get("version", ""),
                },
                extra={
                    "npm_page": f"https://www.npmjs.com/package/{name}",
                    "relevance": round(float((o.get("score") or {}).get("final", 0) or 0), 4),
                    "keywords": (p.get("keywords") or [])[:8],
                },
            )
        )
    return relevance_filter(
        out,
        lambda it: " ".join([it["title"], it["summary"], " ".join(it["extra"].get("keywords", []))]),
        query,
    )


def search_hackaday(query, limit, timeout):
    url = "https://hackaday.com/wp-json/wp/v2/search?search=%s&per_page=%d" % (
        urllib.parse.quote(query),
        min(max(limit, 1), 20),
    )
    data = json.loads(fetch(url, timeout))
    out = []
    for r in data if isinstance(data, list) else []:
        out.append(
            make_item(
                "hackaday",
                clean(r.get("title", "")),
                r.get("url", ""),
                extra={"subtype": r.get("subtype", "")},
            )
        )
    return out


def search_v2ex(query, limit, timeout):
    url = "https://www.sov2ex.com/api/search?q=%s&from=0&size=%d&sort=sumup" % (
        urllib.parse.quote(query),
        min(max(limit, 1), 20),
    )
    data = json.loads(fetch(url, timeout))
    out = []
    for h in data.get("hits", []):
        s = h.get("_source", {})
        tid = s.get("id") or h.get("_id")
        if not tid:
            continue
        summary = ""
        hl = h.get("highlight") or {}
        if hl.get("content"):
            summary = clean(hl["content"][0])
        out.append(
            make_item(
                "v2ex",
                s.get("title", ""),
                f"https://www.v2ex.com/t/{tid}",
                author=s.get("member", ""),
                summary=summary,
                created=s.get("created") or "",
                metrics={"replies": num(s.get("replies"))},
                extra={"node": s.get("node")},
            )
        )
    return out


SEARCHERS = {
    "github": search_github,
    "hn": search_hn,
    "reddit": search_reddit,
    "bilibili": search_bilibili,
    "huggingface": search_huggingface,
    "npm": search_npm,
    "hackaday": search_hackaday,
    "v2ex": search_v2ex,
}


# --------------------------------------------------------------------------- #
# orchestration
# --------------------------------------------------------------------------- #
def run(queries, sources, limit, timeout=DEFAULT_TIMEOUT, workers=10):
    tasks = {}
    with cf.ThreadPoolExecutor(max_workers=workers) as pool:
        for src in sources:
            cap = SOURCE_QUERY_CAP.get(src, 5)
            for qi, q in enumerate(queries[:cap]):
                tasks[(src, qi)] = pool.submit(
                    SEARCHERS[src], q, limit, min(timeout, SOURCE_TIMEOUT.get(src, timeout))
                )
        items_by_source = {s: [] for s in sources}
        status = {s: {"status": "ok", "count": 0, "note": ""} for s in sources}
        ok_q = {s: 0 for s in sources}
        errors = {s: [] for s in sources}
        for (src, qi), fut in tasks.items():
            try:
                rows = fut.result()
                ok_q[src] += 1
                items_by_source[src].extend(rows)
            except Exception as e:  # noqa: BLE001 - report, never abort
                msg = str(e) or e.__class__.__name__
                if isinstance(e, urllib.error.HTTPError):
                    msg = "HTTP %s" % e.code
                errors[src].append(msg[:160])
        for src in sources:
            seen, dedup = set(), []
            for it in items_by_source[src]:
                key = it["url"].rstrip("/").lower()
                if key in seen:
                    continue
                seen.add(key)
                dedup.append(it)
            items_by_source[src] = dedup
            total_q = min(len(queries), SOURCE_QUERY_CAP.get(src, 5))
            err = "; ".join(dict.fromkeys(errors[src]))
            st = status[src]
            if ok_q[src] == 0:
                st["status"] = "error"
                st["note"] = err
            elif err:
                st["status"] = "partial"
                st["note"] = err
            elif total_q < len(queries):
                st["note"] = f"仅使用前 {total_q}/{len(queries)} 个查询词"
    return items_by_source, status


def sort_key(src, it):
    m = it.get("metrics", {})
    if src == "github":
        return (num(m.get("stars")), num(m.get("forks")))
    if src == "hn":
        return (num(m.get("points")), num(m.get("comments")))
    if src == "reddit":
        return (num(m.get("score")), num(m.get("comments")))
    if src == "huggingface":
        return (num(m.get("downloads")), num(m.get("likes")))
    if src == "npm":
        # keep the registry's own relevance ranking; sorting by downloads drags in unrelated popular packages
        return (num(it.get("extra", {}).get("relevance")), num(m.get("monthly_downloads")))
    if src == "bilibili":
        return (num(m.get("plays")), 0)
    if src == "v2ex":
        return (num(m.get("replies")), 0)
    return (0, 0)


def fmt_metrics(it):
    parts = []
    for k, v in it.get("metrics", {}).items():
        if k.endswith("_text") or v in ("", None, 0):
            continue
        label = {
            "stars": "⭐",
            "forks": "fork",
            "points": "points",
            "comments": "评论",
            "score": "score",
            "subreddit": "r/",
            "downloads": "下载",
            "likes": "likes",
            "monthly_downloads": "月下载",
            "replies": "回复",
            "plays": "播放",
            "lang": "语言",
            "license": "许可",
            "version": "v",
        }.get(k, k)
        if k == "subreddit":
            parts.append(f"r/{v}")
        elif k == "plays":
            parts.append(it["metrics"].get("plays_text") or f"{v} 播放")
        else:
            parts.append(f"{label} {v}")
    return " · ".join(parts)


def build_result(idea="", queries=None, profile="software", sources=None, limit=8,
                 timeout=DEFAULT_TIMEOUT, workers=10):
    """Run all sources and return the full result contract: {meta, items}."""
    queries = [q.strip() for q in (queries or []) if q and q.strip()]
    if not queries:
        raise ValueError("no queries given")
    if sources is None:
        sources = list(PROFILES.get(profile, PROFILES["software"]))
    limit = max(1, min(int(limit or 8), 30))
    t0 = time.time()
    items_by_source, status = run(queries, sources, limit, timeout, workers)
    elapsed = round(time.time() - t0, 1)

    kept = {}
    for src in sources:
        rows = sorted(items_by_source.get(src, []), key=lambda it: sort_key(src, it), reverse=True)
        kept[src] = rows[:limit]
        status[src]["count"] = len(kept[src])

    meta = {
        "idea": idea,
        "profile": profile,
        "queries": queries,
        "sources": sources,
        "limit": limit,
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_s": elapsed,
        "source_status": status,
    }
    items = [it for src in sources for it in kept[src]]
    return {"meta": meta, "items": items}


def to_markdown(result):
    meta = result["meta"]
    by_source = {src: [] for src in meta["sources"]}
    for it in result["items"]:
        by_source.setdefault(it["source"], []).append(it)

    lines = [
        "# Shoulders of Giants — 原始检索结果",
        "",
        f"- 想法：{meta['idea'] or '(未填写)'}",
        f"- Profile：{meta['profile']} · 数据源：{', '.join(meta['sources'])}",
        f"- 查询词：{' | '.join(meta['queries'])}",
        f"- 生成时间：{meta['generated_at']} · 耗时 {meta['elapsed_s']}s",
        "",
        "## 数据源状态",
        "",
        "| 数据源 | 状态 | 命中 | 备注 |",
        "|---|---|---|---|",
    ]
    for src in meta["sources"]:
        st = meta["source_status"][src]
        lines.append(f"| {SOURCE_LABEL.get(src, src)} | {st['status']} | {st['count']} | {st['note'] or ''} |")
    total = sum(len(v) for v in by_source.values())
    lines += ["", f"> 合计 {total} 条去重结果。状态为 error 的数据源本轮没有证据，报告中不要当成“没人做过”。", ""]
    for src in meta["sources"]:
        rows = by_source.get(src) or []
        lines.append(f"## {SOURCE_LABEL.get(src, src)}（{len(rows)}）")
        lines.append("")
        if not rows:
            st = meta["source_status"][src]
            lines.append(f"_无结果（{st['status']}{': ' + st['note'] if st['note'] else ''}）_")
            lines.append("")
            continue
        for i, it in enumerate(rows, 1):
            met = fmt_metrics(it)
            head = f"{i}. **{it['title']}**"
            if met:
                head += f" — {met}"
            head += f" — {it['url']}"
            lines.append(head)
            bits = []
            if it.get("author"):
                bits.append("by " + it["author"])
            if it.get("updated"):
                bits.append("更新 " + it["updated"])
            elif it.get("created"):
                bits.append(it["created"])
            if it.get("summary"):
                bits.append(it["summary"])
            if bits:
                lines.append("   - " + " · ".join(bits))
        lines.append("")
    return "\n".join(lines) + "\n"
