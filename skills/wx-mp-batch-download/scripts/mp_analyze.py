#!/usr/bin/env python3
"""Fetch WeChat Official Account article history metadata and perform structured cadence & title analysis."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html as html_lib
import json
import os
import random
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_WECHATDOWN_DIR = Path(os.environ.get("WECHATDOWN_DIR", "~/.local/share/WeChatDown")).expanduser()
WEEKDAY_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
BOOK_TITLE_RE = re.compile(r"《([^《》]{2,30})》")
SERIES_PREFIX_RE = re.compile(r"^([^\s《【]{2,14})[｜|：:]")
QUESTION_RE = re.compile(r"[?？]|^(?:为什么|怎么|如何|为啥|到底|凭什么)|(?:吗|呢)[？?！!。]?$")
NUMBER_RE = re.compile(r"\d+")
COLON_RE = re.compile(r"[：:|｜]")
QUOTE_RE = re.compile(r"[「」『』“”\"']")
EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U00002600-\U000027BF"
    "\U0001FA00-\U0001FAFF"
    "]+"
)
STOP_PHRASES = {
    "我们", "你们", "他们", "自己", "什么", "怎么", "为什么", "为什", "如何", "就是", "不是",
    "可以", "没有", "一个", "这个", "那个", "其实", "真的", "一定要", "不要", "大家",
    "今天", "现在", "时候", "因为", "所以", "但是", "如果", "还是", "已经", "所有",
    "需要", "能够", "这样", "那样", "文章", "分享", "一下", "出来", "起来", "这么",
    "到底", "怎样", "哪些", "那些", "这些", "只是", "而是", "而且", "或者", "并且",
}


def ensure_venv_python() -> None:
    venv_py = DEFAULT_WECHATDOWN_DIR / ".venv" / "bin" / "python"
    if venv_py.is_file() and os.path.realpath(sys.executable) != os.path.realpath(str(venv_py)):
        os.execv(str(venv_py), [str(venv_py), *sys.argv])


def fetch_raw_history(
    client: Any,
    biz: str,
    max_pages: int = 30,
    since_ts: int = 0,
    page_delay: float = 2.5,
) -> Tuple[List[Dict[str, Any]], int, bool]:
    """Paginate mp/profile_ext?action=getmsg preserving headline/sub-item, author, copyright_stat, and exact timestamp."""
    from backend.app.config import GETMSG_URL, PAGE_SIZE
    from backend.app.utils import normalize_url

    records: List[Dict[str, Any]] = []
    seen_urls = set()
    offset = 0
    page = 0
    reached_end = False

    while True:
        if max_pages > 0 and page >= max_pages:
            break
        page += 1
        params = client._params(
            action="getmsg", __biz=biz, f="json", offset=offset, count=PAGE_SIZE,
            is_ok=1, scene=124,
        )
        resp = client._get(GETMSG_URL, params=params)
        data = resp.json()
        if data.get("ret") not in (0, None):
            raise RuntimeError(f"getmsg 失败: ret={data.get('ret')} errmsg={data.get('errmsg')}")

        raw = data.get("general_msg_list") or "{}"
        payload = json.loads(raw) if isinstance(raw, str) else raw
        items = payload.get("list") or []
        if not items:
            reached_end = True
            break

        stop_by_date = False
        for item in items:
            comm = item.get("comm_msg_info") or {}
            ext = item.get("app_msg_ext_info")
            if not ext:
                continue
            ts = int(comm.get("datetime") or 0)
            if since_ts and ts and ts < since_ts:
                stop_by_date = True
                continue
            msg_id = str(comm.get("id") or "")
            dt_obj = dt.datetime.fromtimestamp(ts) if ts else None

            def add_entry(ext_item: Dict[str, Any], slot_idx: int) -> None:
                url = normalize_url(ext_item.get("content_url") or "")
                if not url or url in seen_urls:
                    return
                seen_urls.add(url)
                title = html_lib.unescape(ext_item.get("title") or "").strip()
                digest = html_lib.unescape(ext_item.get("digest") or "").strip()
                author = html_lib.unescape(ext_item.get("author") or "").strip()
                cp_stat = int(ext_item.get("copyright_stat") or 0)
                # WeChat copyright_stat: 11 (or 1) indicates original
                is_orig = cp_stat in (1, 11)
                records.append({
                    "msg_id": msg_id,
                    "slot": slot_idx,
                    "is_headline": slot_idx == 1,
                    "timestamp": ts,
                    "date": dt_obj.strftime("%Y-%m-%d %H:%M") if dt_obj else "",
                    "weekday": WEEKDAY_CN[dt_obj.weekday()] if dt_obj else "",
                    "hour": dt_obj.hour if dt_obj else None,
                    "author": author,
                    "is_original": is_orig,
                    "copyright_stat": cp_stat,
                    "title": title,
                    "digest": digest[:160],
                    "url": url,
                })

            add_entry(ext, 1)
            for idx, sub in enumerate(ext.get("multi_app_msg_item_list") or [], start=2):
                add_entry(sub, idx)

        if page == 1 or page % 5 == 0:
            print(f"[progress] page={page} articles={len(records)}", file=sys.stderr)

        if stop_by_date:
            break

        next_offset = data.get("next_offset")
        can_continue = bool(data.get("can_msg_continue"))
        if not can_continue or next_offset in (None, "", offset):
            reached_end = True
            break
        offset = int(next_offset)
        if page_delay > 0:
            time.sleep(random.uniform(max(1.0, page_delay * 0.7), page_delay * 1.2))

    return records, page, reached_end


def classify_cadence(median_gap_days: Optional[float], avg_pushes_per_month: float) -> str:
    if median_gap_days is None:
        return "样本不足"
    if median_gap_days <= 1.2 or avg_pushes_per_month >= 25:
        return "稳定日更"
    if median_gap_days <= 3.5:
        return "周更 2-3 次 / 隔日更"
    if median_gap_days <= 8.5:
        return "周更节奏"
    if median_gap_days <= 18.0:
        return "双周更节奏"
    return "低频/月更节奏"


def extract_title_features(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(records)
    if total == 0:
        return {}

    lengths: List[int] = []
    headline_lengths: List[int] = []
    sub_lengths: List[int] = []
    q_cnt = num_cnt = colon_cnt = quote_cnt = emoji_cnt = orig_cnt = 0
    book_counter: Counter = Counter()
    prefix_counter: Counter = Counter()
    author_counter: Counter = Counter()
    token_counter: Counter = Counter()

    for r in records:
        title = (r.get("title") or "").strip()
        lengths.append(len(title))
        if r.get("is_headline"):
            headline_lengths.append(len(title))
        else:
            sub_lengths.append(len(title))
        if r.get("is_original"):
            orig_cnt += 1
        if r.get("author"):
            author_counter[r["author"]] += 1
        if QUESTION_RE.search(title):
            q_cnt += 1
        if NUMBER_RE.search(title):
            num_cnt += 1
        if COLON_RE.search(title):
            colon_cnt += 1
        if QUOTE_RE.search(title):
            quote_cnt += 1
        if EMOJI_RE.search(title):
            emoji_cnt += 1

        for bk in BOOK_TITLE_RE.findall(title):
            book_counter[bk] += 1
        m_pre = SERIES_PREFIX_RE.match(title)
        if m_pre:
            prefix_counter[m_pre.group(1).strip()] += 1

        for seg in re.findall(r"[\u4e00-\u9fff]{2,}", title):
            if 2 <= len(seg) <= 4 and seg not in STOP_PHRASES:
                token_counter[seg] += 1
            elif len(seg) > 4:
                for n in (2, 3, 4):
                    for i in range(0, len(seg) - n + 1):
                        gram = seg[i : i + n]
                        if gram not in STOP_PHRASES:
                            token_counter[gram] += 1

    raw_top = [(k, v) for k, v in token_counter.most_common(60) if v >= 3]
    pruned_keywords: List[Dict[str, Any]] = []
    for word, cnt in raw_top:
        if any(word != other and word in other and ocnt >= cnt * 0.75 for other, ocnt in raw_top):
            continue
        pruned_keywords.append({"word": word, "count": cnt})
        if len(pruned_keywords) >= 15:
            break

    return {
        "original_pct": round(orig_cnt * 100.0 / total, 1),
        "title_length": {
            "median": round(statistics.median(lengths), 1),
            "avg": round(sum(lengths) / len(lengths), 1),
            "headline_median": round(statistics.median(headline_lengths), 1) if headline_lengths else 0,
            "sub_median": round(statistics.median(sub_lengths), 1) if sub_lengths else 0,
        },
        "style_ratios": {
            "question_pct": round(q_cnt * 100.0 / total, 1),
            "number_pct": round(num_cnt * 100.0 / total, 1),
            "colon_or_pipe_pct": round(colon_cnt * 100.0 / total, 1),
            "quote_pct": round(quote_cnt * 100.0 / total, 1),
            "emoji_pct": round(emoji_cnt * 100.0 / total, 1),
        },
        "top_book_or_column_names": [{"name": k, "count": v} for k, v in book_counter.most_common(10)],
        "top_series_prefixes": [{"prefix": k, "count": v} for k, v in prefix_counter.most_common(10) if v >= 2],
        "top_authors": [{"author": k, "count": v} for k, v in author_counter.most_common(8)],
        "top_keywords": pruned_keywords,
    }


def build_report(
    nickname: str,
    biz: str,
    records: List[Dict[str, Any]],
    pages_fetched: int,
    reached_end: bool,
) -> Dict[str, Any]:
    valid = sorted([r for r in records if r["timestamp"] > 0], key=lambda x: x["timestamp"], reverse=True)
    # Group by push batch (msg_id / exact timestamp) for true push-frequency stats
    push_groups: Dict[Tuple[str, int], List[Dict[str, Any]]] = defaultdict(list)
    for r in valid:
        push_groups[(r["msg_id"], r["timestamp"])].append(r)

    push_times = sorted((ts for _, ts in push_groups.keys()), reverse=True)
    push_dts = [dt.datetime.fromtimestamp(ts) for ts in push_times]
    batch_sizes = [len(v) for v in push_groups.values()]
    headline_count = sum(1 for r in valid if r["is_headline"])
    sub_count = len(valid) - headline_count

    month_article_counts = Counter(dt.datetime.fromtimestamp(r["timestamp"]).strftime("%Y-%m") for r in valid)
    month_push_counts = Counter(d.strftime("%Y-%m") for d in push_dts)
    months_desc = sorted(month_article_counts.keys(), reverse=True)
    monthly_series = [
        {"month": m, "articles": month_article_counts[m], "pushes": month_push_counts[m]}
        for m in months_desc
    ]

    full_months = monthly_series[1:] if len(monthly_series) >= 5 else monthly_series
    cadence_shift: Dict[str, Any] = {}
    if len(full_months) >= 6:
        r_avg = sum(m["articles"] for m in full_months[:3]) / 3.0
        e_avg = sum(m["articles"] for m in full_months[3:]) / len(full_months[3:])
        cadence_shift = {
            "recent_3_full_months_avg_articles": round(r_avg, 1),
            "earlier_months_avg_articles": round(e_avg, 1),
            "ratio": round(r_avg / e_avg, 2) if e_avg > 0 else None,
        }

    gaps_days = [(push_times[i] - push_times[i + 1]) / 86400.0 for i in range(len(push_times) - 1)]
    gap_stats: Dict[str, Any] = {}
    median_gap: Optional[float] = None
    if gaps_days:
        gs = sorted(gaps_days)
        median_gap = statistics.median(gs)
        p90_idx = min(len(gs) - 1, int(len(gs) * 0.9))
        gap_stats = {
            "min_days": round(gs[0], 2),
            "median_days": round(median_gap, 2),
            "avg_days": round(sum(gs) / len(gs), 2),
            "p90_days": round(gs[p90_idx], 2),
            "max_gap_days": round(gs[-1], 2),
        }

    wd_counter = Counter(WEEKDAY_CN[d.weekday()] for d in push_dts)
    wd_dist = {day: wd_counter.get(day, 0) for day in WEEKDAY_CN}
    wd_total = sum(wd_dist[d] for d in WEEKDAY_CN[:5])
    we_total = sum(wd_dist[d] for d in WEEKDAY_CN[5:])

    hour_counter = Counter(d.hour for d in push_dts)
    top_hours = [
        {"hour": f"{h:02d}:00-{h:02d}:59", "pushes": c, "pct": round(c * 100.0 / len(push_dts), 1)}
        for h, c in hour_counter.most_common(8)
    ] if push_dts else []

    on_hour = [d for d in push_dts if d.minute <= 2]
    sched_top = Counter(d.hour for d in on_hour).most_common(3)

    avg_pushes_month = round(len(push_dts) / max(1, len(monthly_series)), 1) if push_dts else 0.0
    avg_articles_month = round(len(valid) / max(1, len(monthly_series)), 1) if valid else 0.0
    base_label = classify_cadence(median_gap, avg_pushes_month)
    shift_ratio = cadence_shift.get("ratio")
    if isinstance(shift_ratio, (int, float)):
        if shift_ratio <= 0.4:
            base_label += "（近期显著放缓）"
        elif shift_ratio >= 2.0:
            base_label += "（近期显著放量）"

    return {
        "account": {"nickname": nickname, "biz": biz},
        "crawl_meta": {
            "pages_fetched": pages_fetched,
            "reached_end": reached_end,
            "total_articles": len(valid),
            "total_pushes": len(push_dts),
            "date_range": {
                "earliest": push_dts[-1].strftime("%Y-%m-%d %H:%M") if push_dts else "",
                "latest": push_dts[0].strftime("%Y-%m-%d %H:%M") if push_dts else "",
            },
        },
        "cadence": {
            "pattern_label": base_label,
            "avg_pushes_per_month": avg_pushes_month,
            "avg_articles_per_month": avg_articles_month,
            "avg_articles_per_push": round(sum(batch_sizes) / len(batch_sizes), 2) if batch_sizes else 0,
            "headline_vs_sub": {"headline": headline_count, "sub": sub_count},
            "gap_stats": gap_stats,
            "recent_vs_earlier_shift": cadence_shift,
            "monthly_counts": monthly_series,
        },
        "time_windows": {
            "weekday_pushes": wd_dist,
            "weekday_vs_weekend": {
                "weekday_pushes": wd_total,
                "weekend_pushes": we_total,
                "weekday_pct": round(wd_total * 100.0 / len(push_dts), 1) if push_dts else 0.0,
            },
            "top_hours": top_hours,
            "on_the_hour_pushes": {
                "count": len(on_hour),
                "pct": round(len(on_hour) * 100.0 / len(push_dts), 1) if push_dts else 0.0,
                "top_scheduled_hours": [{"hour": f"{h:02d}:00", "count": c} for h, c in sched_top],
            },
        },
        "title_features": extract_title_features(valid),
        "latest_5_articles": [
            {
                "date": r["date"],
                "slot": "头条" if r["is_headline"] else f"次条#{r['slot']}",
                "original": r["is_original"],
                "title": r["title"],
                "url": r["url"],
            }
            for r in valid[:5]
        ],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    acc = report["account"]
    meta = report["crawl_meta"]
    cad = report["cadence"]
    tw = report["time_windows"]
    tf = report["title_features"]
    lines: List[str] = []

    lines.append(f"# 微信公众号发布频率与标题特征分析：{acc['nickname'] or acc['biz']}")
    lines.append("")
    lines.append("## 1. 样本概览")
    lines.append(f"- **公众号**：{acc['nickname'] or '未知'}（`__biz={acc['biz']}`）")
    lines.append(f"- **抓取规模**：共 **{meta['total_articles']} 篇**文章 / **{meta['total_pushes']} 次**群发推送（{meta['pages_fetched']} 页，{'已拉完历史' if meta['reached_end'] else '已达页数上限'}）")
    lines.append(f"- **时间跨度**：{meta['date_range']['earliest']} ~ {meta['date_range']['latest']}")

    lines.append("")
    lines.append("## 2. 推送频率与群发结构")
    lines.append(f"- **节奏判定**：{cad['pattern_label']}（月均 {cad['avg_pushes_per_month']} 次推送 / {cad['avg_articles_per_month']} 篇文章）")
    hs = cad["headline_vs_sub"]
    lines.append(f"- **群发篇幅**：平均每次推送 {cad['avg_articles_per_push']} 篇（头条 {hs['headline']} 篇 / 次条 {hs['sub']} 篇）")
    gs = cad.get("gap_stats") or {}
    if gs:
        lines.append(f"- **推送间隔**：中位数 {gs['median_days']} 天 / 平均 {gs['avg_days']} 天 / P90 {gs['p90_days']} 天 / 最大断更 {gs['max_gap_days']} 天")
    shift = cad.get("recent_vs_earlier_shift") or {}
    if shift:
        lines.append(f"- **产能变化**：近 3 个完整月月均 {shift['recent_3_full_months_avg_articles']} 篇 vs 此前月均 {shift['earlier_months_avg_articles']} 篇（倍率 {shift.get('ratio')}x）")

    lines.append("")
    lines.append("### 月度发文趋势（最近 12 个月）")
    for row in cad["monthly_counts"][:12]:
        bar = "█" * min(30, max(1, int(row["articles"] / 2)))
        lines.append(f"- `{row['month']}`：{row['articles']:3d} 篇（{row['pushes']:2d} 次推送） {bar}")

    lines.append("")
    lines.append("## 3. 推送时间窗口规律（按群发批次统计）")
    wd = tw["weekday_pushes"]
    lines.append("- **周内分布**：" + " | ".join(f"{k} {wd[k]}" for k in WEEKDAY_CN))
    ww = tw["weekday_vs_weekend"]
    lines.append(f"- **工作日 vs 周末**：工作日 {ww['weekday_pushes']} 次（{ww['weekday_pct']}%） / 周末 {ww['weekend_pushes']} 次")
    lines.append("- **黄金时段 Top 5**：" + "、".join(f"{h['hour']}（{h['pushes']}次/{h['pct']}%）" for h in tw["top_hours"][:5]))
    oh = tw["on_the_hour_pushes"]
    sched = "、".join(f"{x['hour']}({x['count']}次)" for x in oh["top_scheduled_hours"])
    lines.append(f"- **整点定时特征**（00–02 分推送）：共 {oh['count']} 次（{oh['pct']}%），主要集中在 {sched or '无明显定时'}")

    lines.append("")
    lines.append("## 4. 标题与内容结构特征")
    if tf:
        tl = tf["title_length"]
        sr = tf["style_ratios"]
        lines.append(f"- **原创占比**：{tf['original_pct']}%")
        lines.append(f"- **标题字数**：中位数 {tl['median']} 字 / 平均 {tl['avg']} 字（头条中位 {tl['headline_median']} 字 vs 次条中位 {tl['sub_median']} 字）")
        lines.append(f"- **标题句式**：问句型 {sr['question_pct']}% | 含数字 {sr['number_pct']}% | 冒号/竖线结构 {sr['colon_or_pipe_pct']}% | 引号强调 {sr['quote_pct']}% | Emoji {sr['emoji_pct']}%")
        if tf["top_book_or_column_names"]:
            lines.append("- **高频《专栏/课程名》**：" + "、".join(f"《{x['name']}》({x['count']})" for x in tf["top_book_or_column_names"][:6]))
        if tf["top_series_prefixes"]:
            lines.append("- **固定系列前缀**：" + "、".join(f"{x['prefix']}({x['count']})" for x in tf["top_series_prefixes"][:6]))
        if tf["top_authors"]:
            lines.append("- **高频署名作者**：" + "、".join(f"{x['author']}({x['count']})" for x in tf["top_authors"][:5]))
        if tf["top_keywords"]:
            lines.append("- **高频核心词 Top 12**：" + "、".join(f"{x['word']}({x['count']})" for x in tf["top_keywords"][:12]))

    lines.append("")
    lines.append("## 5. 最新 5 篇文章")
    for idx, it in enumerate(report["latest_5_articles"], 1):
        orig = "[原创] " if it["original"] else ""
        lines.append(f"{idx}. `[{it['date']}]` ({it['slot']}) {orig}{it['title']}")

    return "\n".join(lines)


def main() -> int:
    ensure_venv_python()
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    if str(DEFAULT_WECHATDOWN_DIR) not in sys.path:
        sys.path.insert(0, str(DEFAULT_WECHATDOWN_DIR))

    from preflight import configure_scan_env, resolve_live_cred_and_biz
    from backend.app.client import WeChatClient
    from backend.app.credentials import load_manual, scan_credentials

    parser = argparse.ArgumentParser(description="Analyze a WeChat Official Account's publishing cadence and title features.")
    grp = parser.add_mutually_exclusive_group(required=True)
    grp.add_argument("--name", default="", help="Official Account name.")
    grp.add_argument("--biz", default="", help="Official Account __biz.")
    grp.add_argument("--url", default="", help="Any article or profile URL from the Official Account.")
    parser.add_argument("--max-pages", type=int, default=30, help="Max history pages (10 pushes/page; 0=all).")
    parser.add_argument("--since", default="", help="Only analyze articles on/after YYYY-MM-DD.")
    parser.add_argument("--page-delay", type=float, default=2.5, help="Polite delay between pages (seconds).")
    parser.add_argument("--output-json", default="", help="Write structured analysis JSON to file.")
    parser.add_argument("--export-csv", default="", help="Export all fetched article timestamps & titles to CSV.")
    parser.add_argument("--report-out", default="", help="Write Markdown analysis report to file.")
    parser.add_argument("--json", action="store_true", help="Print JSON to stdout instead of Markdown.")
    args = parser.parse_args()

    configure_scan_env()
    code, rep, cred = resolve_live_cred_and_biz(target_name=args.name, target_biz=args.biz, target_url=args.url)
    if code != 0 or not rep.get("resolved_biz") or cred is None:
        print(rep.get("next_action") or "凭据或 __biz 未就绪", file=sys.stderr)
        return code or 2

    biz = rep["resolved_biz"]
    nickname = rep.get("resolved_nickname") or args.name or biz

    since_ts = int(dt.datetime.strptime(args.since, "%Y-%m-%d").timestamp()) if args.since else 0
    cli = WeChatClient(cred, timeout=20)
    records, pages_fetched, reached_end = fetch_raw_history(
        cli, biz, max_pages=args.max_pages, since_ts=since_ts, page_delay=args.page_delay
    )
    report = build_report(nickname, biz, records, pages_fetched, reached_end)

    if args.output_json:
        p = Path(args.output_json).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.export_csv:
        p = Path(args.export_csv).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["date", "weekday", "hour", "slot", "is_original", "author", "title", "digest", "url"])
            for r in sorted(records, key=lambda x: x["timestamp"], reverse=True):
                w.writerow([
                    r["date"],
                    r["weekday"],
                    r["hour"],
                    "头条" if r["is_headline"] else f"次条#{r['slot']}",
                    "yes" if r["is_original"] else "no",
                    r["author"],
                    r["title"],
                    r["digest"],
                    r["url"],
                ])

    if args.report_out:
        p = Path(args.report_out).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(render_markdown(report), encoding="utf-8")

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
