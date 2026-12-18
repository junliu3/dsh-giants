# -*- coding: utf-8 -*-
"""Query fallback + profile heuristics.

The model is expected to bring better queries (see skill/references/query-recipes.md);
these helpers only make `--idea` alone usable and pick a sensible default source bundle.
"""
import re

from .giants_search import STOPWORDS

_IDEA_PREFIX = re.compile(
    r"^(?:请|帮我|我想|想|我要|要|准备|打算|计划|想要)?"
    r"(?:做|开发|写|搞|搭建|创建|弄|实现|设计)"
    r"(?:一个|一款|一种|个|款)?"
)

_PROFILE_RULES = [
    ("hardware", r"(3d\s*print|3d\s*打印|打印件|\bstl\b|arduino|esp32|esp8266|raspberry|\bpcb\b|硬件|开发板|传感器|单片机|树莓派|电路|电机|嵌入式|机器人|\brobot)"),
    ("ai", r"(\bai\b|大模型|\bllm\b|gpt|agent|智能体|\brag\b|diffusion|机器学习|深度学习|提示词|\bprompt\b|多模态)"),
    ("content", r"(博主|\bup主|账号|选题|涨粉|口播|播客|专栏|自媒体|公众号|文案|小红书|抖音|视频号|newsletter|\byoutube\b|tiktok|podcast)"),
    ("business", r"(\bb2b\b|\bsaas\b|企业|门店|线下|品牌|电商|跨境|外贸|团购|批发)"),
]

_LEADING_FILLER = re.compile(r"^(?:一个|一款|一种|一套|这个|那个|我的|我想|想要|帮我)")


def detect_profile(idea):
    """Heuristic profile hint; callers can always override."""
    text = (idea or "").strip().lower()
    for profile, pattern in _PROFILE_RULES:
        if re.search(pattern, text):
            return profile
    return "software"


def _ascii_phrase(text, max_words=4):
    words = [
        w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]+", text or "")
        if len(w) >= 3 and w.lower() not in STOPWORDS
    ]
    return " ".join(words[:max_words])


def _longest_cjk(text):
    runs = re.findall(r"[\u4e00-\u9fff]{2,}", text or "")
    runs = [r for r in runs if not _LEADING_FILLER.match(r)]
    if not runs:
        runs = re.findall(r"[\u4e00-\u9fff]{2,}", text or "")
    return max(runs, key=len) if runs else ""


def auto_queries(idea, max_queries=8):
    """Derive a small bilingual query set from a one-line idea.

    Ordering matters: GitHub only spends its first 4 queries, so short, high-signal
    variants come before the full sentence.
    """
    base = re.sub(r"\s+", " ", (idea or "").strip())
    base = _IDEA_PREFIX.sub("", base).strip(" 。.!！?？，,")
    if not base:
        return []
    ascii_q = _ascii_phrase(base)
    cjk = _longest_cjk(base)
    candidates = []
    if cjk:
        candidates.append(cjk)
        candidates += [f"{cjk} 开源", f"{cjk} 教程"]
    if ascii_q:
        candidates += [ascii_q, f"{ascii_q} alternative", f"{ascii_q} open source", f"{ascii_q} tutorial"]
    if cjk:
        candidates += [f"{cjk} 平替", f"{cjk} 替代"]
    candidates.append(base)
    seen, out = set(), []
    for q in candidates:
        key = q.lower()
        if not q or key in seen:
            continue
        seen.add(key)
        out.append(q)
        if len(out) >= max_queries:
            break
    return out
