#!/usr/bin/env python3
"""Search WeChat Channels creators, fetch paginated video lists, and analyze publishing/title patterns."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import random
import re
import statistics
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_API_BASE = os.environ.get("WX_VIDEO_API_BASE", "http://127.0.0.1:2022").rstrip("/")
WEEKDAY_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
HASHTAG_RE = re.compile(r"#([^\s#@，。！？、；：\"'（）()【】《》]+)")
BOOK_TITLE_RE = re.compile(r"《([^《》]{2,30})》")
SERIES_PREFIX_RE = re.compile(r"^([^\s#《【]{2,14})[｜|：:]")
QUESTION_RE = re.compile(r"[?？]|^(?:为什么|怎么|如何|为啥|到底|凭什么)|(?:吗|呢)[？?！!。]?$")
NUMBER_RE = re.compile(r"\d+")
EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U00002600-\U000027BF"
    "\U0001FA00-\U0001FAFF"
    "]+"
)
# Common Chinese function words / filler words to skip in lightweight n-gram extraction
STOP_PHRASES = {
    "我们", "你们", "他们", "自己", "什么", "怎么", "为什么", "为什", "如何", "就是", "不是",
    "可以", "没有", "一个", "这个", "那个", "其实", "真的", "一定要", "不要", "大家",
    "今天", "现在", "时候", "因为", "所以", "但是", "如果", "还是", "已经", "所有",
    "需要", "能够", "这样", "那样", "视频", "分享", "一下", "出来", "起来", "这么",
    "到底", "怎样", "哪些", "那些", "这些", "只是", "而是", "而且", "或者", "并且",
}


def api_get(api_base: str, path: str, params: Dict[str, str], timeout: float = 20.0) -> Dict[str, Any]:
    qs = urllib.parse.urlencode(params)
    url = f"{api_base}{path}?{qs}"
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def is_pinned_object(obj: Dict[str, Any]) -> bool:
    return int(obj.get("stickyTime") or 0) > 0


def search_accounts(api_base: str, keyword: str, limit: int = 10) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    resp = api_get(api_base, "/api/channels/contact/search", {"keyword": keyword})
    if resp.get("code") != 0:
        return None, json.dumps(resp, ensure_ascii=False)

    info_list = resp.get("data", {}).get("data", {}).get("infoList") or []
    results: List[Dict[str, Any]] = []
    for item in info_list[:limit]:
        contact = item.get("contact") or {}
        ext = contact.get("extInfo") or {}
        region = " ".join(x for x in [ext.get("country"), ext.get("province"), ext.get("city")] if x)
        results.append({
            "username": contact.get("username", ""),
            "nickname": contact.get("nickname") or strip_html(item.get("highlightNickname", "")),
            "signature": (contact.get("signature") or "").replace("\n", " ").strip()[:120],
            "profession": strip_html(item.get("highlightProfession", "")),
            "region": region,
        })
    return results, None


def resolve_nickname(api_base: str, nickname: str) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]], Optional[str]]:
    accounts, err = search_accounts(api_base, nickname, limit=10)
    if err is not None or accounts is None:
        return None, [], err or "search failed"
    if not accounts:
        return None, [], f"未找到与「{nickname}」匹配的视频号账号。"
    exact = [a for a in accounts if a.get("nickname", "").strip() == nickname.strip()]
    if len(exact) == 1:
        return exact[0], accounts, None
    if len(accounts) == 1:
        return accounts[0], accounts, None
    return None, accounts, None


def cmd_search(args: argparse.Namespace) -> int:
    results, err = search_accounts(args.api_base, args.keyword, limit=args.limit)
    if err is not None or results is None:
        print(err, file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"keyword": args.keyword, "count": len(results), "accounts": results}, ensure_ascii=False, indent=2))
    else:
        if not results:
            print(f"未找到与「{args.keyword}」匹配的视频号账号。")
            return 0
        print(f"找到 {len(results)} 个候选视频号账号（关键词：{args.keyword}）：")
        for idx, acc in enumerate(results, 1):
            extra = f" | {acc['region']}" if acc["region"] else ""
            print(f"{idx}. {acc['nickname']}{extra}")
            print(f"   username: {acc['username']}")
            if acc["signature"]:
                print(f"   简介: {acc['signature']}")
    return 0


def summarize_object(obj: Dict[str, Any]) -> Dict[str, Any]:
    desc_obj = obj.get("objectDesc") or {}
    media_list = desc_obj.get("media") or []
    media = media_list[0] if media_list else {}
    specs = media.get("spec") or []
    ct = int(obj.get("createtime") or 0)
    sticky_ts = int(obj.get("stickyTime") or 0)
    dt_obj = dt.datetime.fromtimestamp(ct) if ct else None
    date_str = dt_obj.strftime("%Y-%m-%d %H:%M") if dt_obj else ""
    raw_desc = (desc_obj.get("description") or "").replace("\n", " ").strip()
    hashtags = HASHTAG_RE.findall(raw_desc)
    return {
        "id": str(obj.get("id") or ""),
        "title": raw_desc[:120],
        "full_title": raw_desc,
        "createtime": ct,
        "date": date_str,
        "weekday": WEEKDAY_CN[dt_obj.weekday()] if dt_obj else "",
        "hour": dt_obj.hour if dt_obj else None,
        "is_pinned": sticky_ts > 0,
        "sticky_time": sticky_ts,
        "media_type": int(media.get("mediaType") or 0),
        "duration_sec": int(media.get("videoPlayLen") or 0),
        "width": int(media.get("width") or 0),
        "height": int(media.get("height") or 0),
        "original_bytes": int(media.get("fileSize") or 0),
        "specs": [s.get("fileFormat") for s in specs if s.get("fileFormat")],
        "hashtags": hashtags,
    }


def fetch_creator_feeds(
    api_base: str,
    username: str,
    limit: int = 0,
    max_pages: int = 15,
    since_ts: int = 0,
    keyword: str = "",
    include_all: bool = False,
    include_pinned: bool = False,
    delay_range: Tuple[float, float] = (0.6, 1.1),
    progress_stderr: bool = False,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    matched_objects: List[Dict[str, Any]] = []
    pinned_objects: List[Dict[str, Any]] = []
    seen_ids = set()
    next_marker = ""
    creator_nickname = ""
    feeds_count: Optional[int] = None
    page = 0
    reached_end = False

    while True:
        if max_pages > 0 and page >= max_pages:
            break
        if limit > 0 and len(matched_objects) >= limit:
            break

        page += 1
        params = {"username": username}
        if next_marker:
            params["next_marker"] = next_marker

        resp = api_get(api_base, "/api/channels/contact/feed/list", params)
        if resp.get("code") != 0:
            return None, json.dumps(resp, ensure_ascii=False)

        inner = resp.get("data", {}).get("data") or {}
        if feeds_count is None and inner.get("feedsCount") is not None:
            feeds_count = int(inner.get("feedsCount") or 0)
        if not creator_nickname:
            creator_nickname = (inner.get("contact") or {}).get("nickname") or ""

        objs = inner.get("object") or []
        if not objs:
            reached_end = True
            break

        stop_by_date = False
        new_in_page = 0
        for obj in objs:
            oid = str(obj.get("id") or "")
            if not oid or oid in seen_ids:
                continue
            seen_ids.add(oid)
            new_in_page += 1

            if not creator_nickname:
                creator_nickname = obj.get("nickname") or (obj.get("contact") or {}).get("nickname") or ""

            pinned = is_pinned_object(obj)
            if pinned:
                pinned_objects.append(obj)
                if not include_pinned:
                    continue

            media_list = (obj.get("objectDesc") or {}).get("media") or []
            if not include_all:
                if not media_list or int(media_list[0].get("mediaType") or 0) != 4:
                    continue

            ct = int(obj.get("createtime") or 0)
            if since_ts and ct and ct < since_ts:
                # Only non-pinned feeds are strictly reverse-chronological; pinned feeds must never trigger stop_by_date
                if not pinned:
                    stop_by_date = True
                continue

            desc = ((obj.get("objectDesc") or {}).get("description") or "")
            if keyword and keyword.lower() not in desc.lower():
                continue

            matched_objects.append(obj)
            if limit > 0 and len(matched_objects) >= limit:
                break

        if progress_stderr and (page == 1 or page % 5 == 0):
            print(f"[progress] page={page} collected={len(matched_objects)} pinned={len(pinned_objects)}", file=sys.stderr)

        if stop_by_date or (limit > 0 and len(matched_objects) >= limit):
            break

        continue_flag = inner.get("continueFlag")
        last_buffer = inner.get("lastBuffer") or ""
        if not continue_flag or not last_buffer or new_in_page == 0:
            reached_end = True
            break

        next_marker = last_buffer
        if delay_range[1] > 0:
            time.sleep(random.uniform(delay_range[0], delay_range[1]))

    return {
        "creator": {
            "username": username,
            "nickname": creator_nickname,
            "feeds_count_reported": feeds_count,
        },
        "pages_fetched": page,
        "reached_end": reached_end,
        "pinned_objects": pinned_objects,
        "objects": matched_objects,
    }, None


def cmd_list(args: argparse.Namespace) -> int:
    since_ts = 0
    if args.since:
        since_ts = int(dt.datetime.strptime(args.since, "%Y-%m-%d").timestamp())

    res, err = fetch_creator_feeds(
        api_base=args.api_base,
        username=args.username,
        limit=args.limit,
        max_pages=args.max_pages,
        since_ts=since_ts,
        keyword=args.keyword,
        include_all=args.include_all,
        include_pinned=args.include_pinned,
    )
    if err is not None or res is None:
        print(err, file=sys.stderr)
        return 1

    matched_objects = res["objects"]
    summaries = [summarize_object(o) for o in matched_objects]
    total_original_mb = sum(s["original_bytes"] for s in summaries) / (1024 * 1024)

    payload = {
        "creator": res["creator"],
        "include_pinned": args.include_pinned,
        "pinned_skipped": 0 if args.include_pinned else len(res["pinned_objects"]),
        "count": len(matched_objects),
        "total_original_mb": round(total_original_mb, 1),
        "items": [{k: v for k, v in s.items() if k != "full_title"} for s in summaries],
        "objects": matched_objects,
    }

    if args.output:
        out_path = Path(args.output).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.json:
        preview = {k: v for k, v in payload.items() if k != "objects"}
        if args.output:
            preview["output_file"] = str(Path(args.output).expanduser())
        print(json.dumps(preview, ensure_ascii=False, indent=2))
    else:
        nick = res["creator"]["nickname"] or args.username
        pinned_note = f"（已跳过 {len(res['pinned_objects'])} 条置顶）" if (not args.include_pinned and res["pinned_objects"]) else ""
        print(f"博主：{nick}{pinned_note}")
        print(f"筛选到视频：{len(summaries)} 条（原画合计约 {total_original_mb:.1f} MB）")
        for idx, s in enumerate(summaries, 1):
            mb = s["original_bytes"] / (1024 * 1024)
            pin_tag = "[置顶] " if s["is_pinned"] else ""
            print(f"{idx:2d}. {pin_tag}[{s['date']}] ({s['duration_sec']}s, 原画 {mb:.1f}MB) {s['title'] or s['id']}")
        if args.output:
            print(f"\n已写入清单：{Path(args.output).expanduser()}")
    return 0


def classify_cadence(median_gap_days: Optional[float], avg_per_month: float) -> str:
    if median_gap_days is None:
        return "样本不足"
    if median_gap_days <= 0.6 or avg_per_month >= 40:
        return "高频日更/一日多更"
    if median_gap_days <= 1.3:
        return "稳定日更"
    if median_gap_days <= 3.5:
        return "周更 2-3 次 / 隔日更"
    if median_gap_days <= 8.5:
        return "周更节奏"
    return "低频/不定期更新"


def extract_title_features(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(items)
    if total == 0:
        return {}

    lengths: List[int] = []
    empty_count = 0
    question_count = 0
    number_count = 0
    emoji_count = 0
    hashtag_counter: Counter = Counter()
    book_counter: Counter = Counter()
    prefix_counter: Counter = Counter()
    token_counter: Counter = Counter()
    durations: List[int] = []

    for it in items:
        full_title = (it.get("full_title") or it.get("title") or "").strip()
        # Core title without hashtags for clean length/pattern stats
        core_title = HASHTAG_RE.sub("", full_title).strip()
        if not full_title:
            empty_count += 1
        lengths.append(len(core_title))
        if QUESTION_RE.search(core_title):
            question_count += 1
        if NUMBER_RE.search(core_title):
            number_count += 1
        if EMOJI_RE.search(full_title):
            emoji_count += 1

        for tag in it.get("hashtags") or []:
            hashtag_counter[tag] += 1
        for bk in BOOK_TITLE_RE.findall(full_title):
            book_counter[bk] += 1
        m_pre = SERIES_PREFIX_RE.match(core_title)
        if m_pre:
            prefix_counter[m_pre.group(1).strip()] += 1

        # Lightweight Chinese 2-4 char phrase extraction from core_title (zero external NLP deps)
        for seg in re.findall(r"[\u4e00-\u9fff]{2,}", core_title):
            if 2 <= len(seg) <= 4 and seg not in STOP_PHRASES:
                token_counter[seg] += 1
            elif len(seg) > 4:
                for n in (2, 3, 4):
                    for i in range(0, len(seg) - n + 1):
                        gram = seg[i : i + n]
                        if gram not in STOP_PHRASES:
                            token_counter[gram] += 1

        dur = int(it.get("duration_sec") or 0)
        if dur > 0:
            durations.append(dur)

    # Prune noisy n-gram fragments subsumed by a longer frequent phrase
    raw_top = [(k, v) for k, v in token_counter.most_common(60) if v >= 3]
    pruned_keywords: List[Dict[str, Any]] = []
    for word, cnt in raw_top:
        if any(
            word != other and word in other and ocnt >= cnt * 0.75
            for other, ocnt in raw_top
        ):
            continue
        pruned_keywords.append({"word": word, "count": cnt})
        if len(pruned_keywords) >= 15:
            break

    dur_buckets = {
        "short_under_60s": sum(1 for d in durations if d < 60),
        "medium_1_to_5min": sum(1 for d in durations if 60 <= d < 300),
        "long_over_5min": sum(1 for d in durations if d >= 300),
    }

    return {
        "empty_title_count": empty_count,
        "core_title_len": {
            "median": round(statistics.median(lengths), 1) if lengths else 0,
            "avg": round(sum(lengths) / len(lengths), 1) if lengths else 0,
            "max": max(lengths) if lengths else 0,
        },
        "style_ratios": {
            "question_title_pct": round(question_count * 100.0 / total, 1),
            "number_in_title_pct": round(number_count * 100.0 / total, 1),
            "emoji_in_title_pct": round(emoji_count * 100.0 / total, 1),
            "has_hashtag_pct": round(sum(1 for it in items if it.get("hashtags")) * 100.0 / total, 1),
        },
        "top_hashtags": [{"tag": k, "count": v} for k, v in hashtag_counter.most_common(15)],
        "top_book_or_course_titles": [{"name": k, "count": v} for k, v in book_counter.most_common(10)],
        "top_series_prefixes": [{"prefix": k, "count": v} for k, v in prefix_counter.most_common(10) if v >= 2],
        "top_keywords": pruned_keywords,
        "duration_stats": {
            "median_sec": round(statistics.median(durations), 1) if durations else 0,
            "avg_sec": round(sum(durations) / len(durations), 1) if durations else 0,
            "buckets": dur_buckets,
        },
    }


def build_analysis(res: Dict[str, Any]) -> Dict[str, Any]:
    all_objs = res["objects"]
    items = [summarize_object(o) for o in all_objs]
    pinned = [it for it in items if it["is_pinned"]]
    # Compute cadence/interval/monthly stats on non-pinned videos so old pinned posts never distort gaps or monthly averages
    non_pinned = [it for it in items if not it["is_pinned"] and it["createtime"] > 0]
    series_items = non_pinned if non_pinned else [it for it in items if it["createtime"] > 0]
    valid_sorted = sorted(series_items, key=lambda x: x["createtime"], reverse=True)
    all_valid_sorted = sorted([it for it in items if it["createtime"] > 0], key=lambda x: x["createtime"], reverse=True)

    dts = [dt.datetime.fromtimestamp(it["createtime"]) for it in valid_sorted]
    earliest = dts[-1].strftime("%Y-%m-%d %H:%M") if dts else ""
    latest = dts[0].strftime("%Y-%m-%d %H:%M") if dts else ""

    # Monthly counts
    month_counter = Counter(d.strftime("%Y-%m") for d in dts)
    months_desc = sorted(month_counter.items(), reverse=True)
    monthly_series = [{"month": m, "count": c} for m, c in months_desc]

    # Recent vs earlier monthly cadence shift (skip current partial month if < 25 days elapsed unless only <=3 months)
    full_months = monthly_series[1:] if len(monthly_series) >= 5 else monthly_series
    cadence_shift: Dict[str, Any] = {}
    if len(full_months) >= 6:
        recent_3 = [m["count"] for m in full_months[:3]]
        earlier = [m["count"] for m in full_months[3:]]
        r_avg = sum(recent_3) / len(recent_3)
        e_avg = sum(earlier) / len(earlier) if earlier else 0
        cadence_shift = {
            "recent_3_full_months_avg": round(r_avg, 1),
            "earlier_months_avg": round(e_avg, 1),
            "ratio": round(r_avg / e_avg, 2) if e_avg > 0 else None,
        }

    # Weekday & hour distributions
    weekday_counter = Counter(WEEKDAY_CN[d.weekday()] for d in dts)
    weekday_dist = {day: weekday_counter.get(day, 0) for day in WEEKDAY_CN}
    weekday_total = sum(weekday_dist[d] for d in WEEKDAY_CN[:5])
    weekend_total = sum(weekday_dist[d] for d in WEEKDAY_CN[5:])

    hour_counter = Counter(d.hour for d in dts)
    top_hours = [{"hour": f"{h:02d}:00-{h:02d}:59", "count": c, "pct": round(c * 100.0 / len(dts), 1)} for h, c in hour_counter.most_common(8)] if dts else []

    # Exact-hour scheduled post detection (minute <= 2)
    on_the_hour = [d for d in dts if d.minute <= 2]
    scheduled_hour_top = Counter(d.hour for d in on_the_hour).most_common(3)

    # Multi-post days
    day_groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for it, d in zip(valid_sorted, dts):
        day_groups[d.strftime("%Y-%m-%d")].append(it)
    active_days = len(day_groups)
    multi_post_days = sum(1 for v in day_groups.values() if len(v) >= 2)

    # Intervals between consecutive videos
    gaps_days: List[float] = []
    for i in range(len(valid_sorted) - 1):
        gaps_days.append((valid_sorted[i]["createtime"] - valid_sorted[i + 1]["createtime"]) / 86400.0)
    gap_stats: Dict[str, Any] = {}
    median_gap: Optional[float] = None
    if gaps_days:
        gaps_s = sorted(gaps_days)
        median_gap = statistics.median(gaps_s)
        p90_idx = min(len(gaps_s) - 1, int(len(gaps_s) * 0.9))
        gap_stats = {
            "min_days": round(gaps_s[0], 2),
            "median_days": round(median_gap, 2),
            "avg_days": round(sum(gaps_s) / len(gaps_s), 2),
            "p90_days": round(gaps_s[p90_idx], 2),
            "max_gap_days": round(gaps_s[-1], 2),
        }

    avg_per_month = round(len(dts) / max(1, len(monthly_series)), 1) if dts else 0.0

    # Prime hour vs off-peak comparison
    prime_hours = {h for h, _ in hour_counter.most_common(2)}
    prime_items = [it for it in valid_sorted if it["hour"] in prime_hours]
    other_items = [it for it in valid_sorted if it["hour"] not in prime_hours]

    return {
        "creator": res["creator"],
        "crawl_meta": {
            "pages_fetched": res["pages_fetched"],
            "reached_end": res["reached_end"],
            "collected_count": len(valid_sorted),
            "pinned_count": len(pinned),
            "date_range": {"earliest": earliest, "latest": latest},
        },
        "pinned_videos": [
            {
                "id": p["id"],
                "date": p["date"],
                "sticky_date": dt.datetime.fromtimestamp(p["sticky_time"]).strftime("%Y-%m-%d %H:%M"),
                "title": p["title"],
            }
            for p in pinned
        ],
        "cadence": {
            "pattern_label": classify_cadence(median_gap, avg_per_month),
            "avg_per_month": avg_per_month,
            "active_days": active_days,
            "multi_post_days": multi_post_days,
            "multi_post_day_pct": round(multi_post_days * 100.0 / active_days, 1) if active_days else 0.0,
            "gap_stats": gap_stats,
            "recent_vs_earlier_shift": cadence_shift,
            "monthly_counts": monthly_series,
        },
        "time_windows": {
            "weekday_counts": weekday_dist,
            "weekday_vs_weekend": {
                "weekday_count": weekday_total,
                "weekend_count": weekend_total,
                "weekday_pct": round(weekday_total * 100.0 / len(dts), 1) if dts else 0.0,
            },
            "top_hours": top_hours,
            "on_the_hour_posts": {
                "count": len(on_the_hour),
                "pct": round(len(on_the_hour) * 100.0 / len(dts), 1) if dts else 0.0,
                "top_scheduled_hours": [{"hour": f"{h:02d}:00", "count": c} for h, c in scheduled_hour_top],
            },
            "prime_vs_other_duration_median_sec": {
                "prime_hours": sorted(prime_hours),
                "prime_median_sec": round(statistics.median([i["duration_sec"] for i in prime_items if i["duration_sec"] > 0]), 1) if any(i["duration_sec"] > 0 for i in prime_items) else 0,
                "other_median_sec": round(statistics.median([i["duration_sec"] for i in other_items if i["duration_sec"] > 0]), 1) if any(i["duration_sec"] > 0 for i in other_items) else 0,
            },
        },
        "title_features": extract_title_features(all_valid_sorted),
        "latest_5_non_pinned": [
            {"date": it["date"], "duration_sec": it["duration_sec"], "title": it["title"]}
            for it in valid_sorted
            if not it["is_pinned"]
        ][:5],
    }


def render_analysis_markdown(report: Dict[str, Any]) -> str:
    c = report["creator"]
    meta = report["crawl_meta"]
    cad = report["cadence"]
    tw = report["time_windows"]
    tf = report["title_features"]
    lines: List[str] = []

    lines.append(f"# 视频号博主发布频率与标题特征分析：{c['nickname'] or c['username']}")
    lines.append("")
    lines.append("## 1. 样本概览")
    lines.append(f"- **博主**：{c['nickname']}（`{c['username']}`）")
    lines.append(f"- **主页标称作品数**：{c.get('feeds_count_reported') or '未知'} | **本次抓取**：{meta['collected_count']} 条（{meta['pages_fetched']} 页，{'已拉完' if meta['reached_end'] else '已达页数上限'}）")
    lines.append(f"- **时间跨度**：{meta['date_range']['earliest']} ~ {meta['date_range']['latest']}")
    lines.append(f"- **置顶视频**：{meta['pinned_count']} 条")
    for p in report["pinned_videos"]:
        lines.append(f"  - [{p['date']}]（置顶于 {p['sticky_date']}）{p['title']}")

    lines.append("")
    lines.append("## 2. 发布频率与节奏特征")
    lines.append(f"- **节奏判定**：{cad['pattern_label']}（月均 {cad['avg_per_month']} 条）")
    gs = cad.get("gap_stats") or {}
    if gs:
        lines.append(f"- **发布间隔**：中位数 {gs['median_days']} 天 / 平均 {gs['avg_days']} 天 / P90 {gs['p90_days']} 天 / 最大断更 {gs['max_gap_days']} 天")
    lines.append(f"- **多更表现**：活跃天数 {cad['active_days']} 天，其中一日多更 {cad['multi_post_days']} 天（{cad['multi_post_day_pct']}%）")
    shift = cad.get("recent_vs_earlier_shift") or {}
    if shift:
        lines.append(f"- **产能变化**：近 3 个完整月月均 {shift['recent_3_full_months_avg']} 条 vs 此前月均 {shift['earlier_months_avg']} 条（倍率 {shift.get('ratio')}x）")

    lines.append("")
    lines.append("### 月度发布趋势（最近 12 个月）")
    for row in cad["monthly_counts"][:12]:
        bar = "█" * min(30, max(1, int(row["count"] / 2)))
        lines.append(f"- `{row['month']}`：{row['count']:3d} 条 {bar}")

    lines.append("")
    lines.append("## 3. 发布时间窗口规律")
    wd = tw["weekday_counts"]
    lines.append("- **周内分布**：" + " | ".join(f"{k} {wd[k]}" for k in WEEKDAY_CN))
    ww = tw["weekday_vs_weekend"]
    lines.append(f"- **工作日 vs 周末**：工作日 {ww['weekday_count']} 条（{ww['weekday_pct']}%） / 周末 {ww['weekend_count']} 条")
    lines.append("- **高频时段 Top 5**：" + "、".join(f"{h['hour']}（{h['count']}条/{h['pct']}%）" for h in tw["top_hours"][:5]))
    oh = tw["on_the_hour_posts"]
    sched = "、".join(f"{x['hour']}({x['count']}条)" for x in oh["top_scheduled_hours"])
    lines.append(f"- **整点定时特征**（00–02 分发布）：共 {oh['count']} 条（{oh['pct']}%），主要集中在 {sched or '无明显定时'}")

    lines.append("")
    lines.append("## 4. 标题与内容结构特征")
    if tf:
        cl = tf["core_title_len"]
        sr = tf["style_ratios"]
        ds = tf["duration_stats"]
        b = ds["buckets"]
        lines.append(f"- **核心标题字数（去标签）**：中位数 {cl['median']} 字 / 平均 {cl['avg']} 字 / 最长 {cl['max']} 字")
        lines.append(f"- **表达风格**：问句型 {sr['question_title_pct']}% | 含数字 {sr['number_in_title_pct']}% | 含 Emoji {sr['emoji_in_title_pct']}% | 带 `#话题` {sr['has_hashtag_pct']}%")
        lines.append(f"- **时长结构**：中位数 {ds['median_sec']}s / 平均 {ds['avg_sec']}s（<1分钟 {b['short_under_60s']} 条 | 1-5分钟 {b['medium_1_to_5min']} 条 | >5分钟 {b['long_over_5min']} 条）")
        if tf["top_hashtags"]:
            lines.append("- **高频 `#话题` Top 10**：" + "、".join(f"#{x['tag']}({x['count']})" for x in tf["top_hashtags"][:10]))
        if tf["top_book_or_course_titles"]:
            lines.append("- **高频《课程/栏目名》**：" + "、".join(f"《{x['name']}》({x['count']})" for x in tf["top_book_or_course_titles"][:6]))
        if tf["top_series_prefixes"]:
            lines.append("- **固定系列前缀**：" + "、".join(f"{x['prefix']}({x['count']})" for x in tf["top_series_prefixes"][:6]))
        if tf["top_keywords"]:
            lines.append("- **高频核心词 Top 12**：" + "、".join(f"{x['word']}({x['count']})" for x in tf["top_keywords"][:12]))

    lines.append("")
    lines.append("## 5. 真正最新的 5 条非置顶视频")
    for idx, it in enumerate(report["latest_5_non_pinned"], 1):
        lines.append(f"{idx}. `[{it['date']}]` ({it['duration_sec']}s) {it['title']}")

    return "\n".join(lines)


def cmd_analyze(args: argparse.Namespace) -> int:
    username = args.username
    if not username:
        acc, candidates, err = resolve_nickname(args.api_base, args.nickname)
        if err:
            print(err, file=sys.stderr)
            return 1
        if acc is None:
            print(f"关键词「{args.nickname}」匹配到多个视频号且无唯一精确匹配，请指定 --username：", file=sys.stderr)
            for idx, c in enumerate(candidates, 1):
                print(f"  {idx}. {c['nickname']} ({c['username']}) - {c['signature'][:60]}", file=sys.stderr)
            return 2
        username = acc["username"]

    since_ts = 0
    if args.since:
        since_ts = int(dt.datetime.strptime(args.since, "%Y-%m-%d").timestamp())

    # Always include_pinned=True internally so we can report pinned videos separately while sorting all by createtime
    res, err = fetch_creator_feeds(
        api_base=args.api_base,
        username=username,
        limit=args.limit,
        max_pages=args.max_pages,
        since_ts=since_ts,
        include_all=True,
        include_pinned=True,
        delay_range=(0.5, 0.9),
        progress_stderr=True,
    )
    if err is not None or res is None:
        print(err, file=sys.stderr)
        return 1

    report = build_analysis(res)

    if args.output_json:
        p = Path(args.output_json).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.export_csv:
        p = Path(args.export_csv).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        items = sorted(
            [summarize_object(o) for o in res["objects"]],
            key=lambda x: x["createtime"],
            reverse=True,
        )
        with p.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["id", "date", "weekday", "hour", "is_pinned", "duration_sec", "original_mb", "hashtags", "title"])
            for it in items:
                writer.writerow([
                    it["id"],
                    it["date"],
                    it["weekday"],
                    it["hour"],
                    "yes" if it["is_pinned"] else "no",
                    it["duration_sec"],
                    round(it["original_bytes"] / (1024 * 1024), 1),
                    " ".join(f"#{t}" for t in it["hashtags"]),
                    it["full_title"],
                ])

    if args.report_out:
        p = Path(args.report_out).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(render_analysis_markdown(report), encoding="utf-8")

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_analysis_markdown(report))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Search WeChat Channels creators, list videos, and analyze posting patterns.")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="Downloader API base URL.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Search creators by nickname keyword.")
    p_search.add_argument("--keyword", required=True, help="Creator nickname or keyword.")
    p_search.add_argument("--limit", type=int, default=10, help="Max candidate accounts to return.")
    p_search.add_argument("--json", action="store_true", help="Output JSON.")
    p_search.set_defaults(func=cmd_search)

    p_list = sub.add_parser("list", help="List videos for a creator username (skips pinned videos by default).")
    p_list.add_argument("--username", required=True, help="Creator username (e.g. v2_xxx@finder).")
    p_list.add_argument("--limit", type=int, default=20, help="Max videos to collect.")
    p_list.add_argument("--max-pages", type=int, default=15, help="Safety cap on pagination requests (0=unlimited).")
    p_list.add_argument("--since", default="", help="Only keep videos published on/after YYYY-MM-DD.")
    p_list.add_argument("--keyword", default="", help="Filter videos whose description contains this text.")
    p_list.add_argument("--include-pinned", action="store_true", help="Include pinned videos (stickyTime > 0).")
    p_list.add_argument("--include-all", action="store_true", help="Include non-video feeds as well.")
    p_list.add_argument("--output", default="", help="Write full manifest JSON (including raw objects) to file.")
    p_list.add_argument("--json", action="store_true", help="Output summary JSON.")
    p_list.set_defaults(func=cmd_list)

    p_analyze = sub.add_parser("analyze", help="Analyze a creator's posting cadence, time windows, and title features.")
    grp = p_analyze.add_mutually_exclusive_group(required=True)
    grp.add_argument("--nickname", default="", help="Creator nickname (auto-resolves exact/unique match).")
    grp.add_argument("--username", default="", help="Creator username (v2_xxx@finder).")
    p_analyze.add_argument("--max-pages", type=int, default=40, help="Max pages to fetch (default 40; set 0 for all pages).")
    p_analyze.add_argument("--limit", type=int, default=0, help="Optional cap on total videos analyzed (0=no cap).")
    p_analyze.add_argument("--since", default="", help="Analyze videos published on/after YYYY-MM-DD.")
    p_analyze.add_argument("--output-json", default="", help="Save structured analysis JSON to file.")
    p_analyze.add_argument("--export-csv", default="", help="Export all fetched video timestamps & titles to CSV.")
    p_analyze.add_argument("--report-out", default="", help="Save Markdown analysis report to file.")
    p_analyze.add_argument("--json", action="store_true", help="Print structured JSON to stdout instead of Markdown.")
    p_analyze.set_defaults(func=cmd_analyze)

    args = parser.parse_args()
    args.api_base = args.api_base.rstrip("/")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
