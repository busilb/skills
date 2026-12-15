#!/usr/bin/env python3
"""Zero-token local structured analysis of WeChat Moments posting cadence, time windows, and copywriting patterns."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from moments_export import resolve_user
from preflight import find_weflow_bin, run_weflow_json

WEEKDAY_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
HASHTAG_RE = re.compile(r"#([^\s#@，。！？、；：\"'（）()【】《》]+)")
BOOK_TITLE_RE = re.compile(r"《([^《》]{2,30})》")
QUESTION_RE = re.compile(r"[?？]|(?:为什么|怎么|如何|为啥|吗[？?！!。]?$)")
NUMBER_RE = re.compile(r"\d+")
CTA_RE = re.compile(r"(?:直播|预约|私信|扫码|链接|评论|报名|开课|领取|进群|咨询|下单|名额|晚九点|9点|21点|点击|下方)")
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
    "需要", "能够", "这样", "那样", "分享", "一下", "出来", "起来", "这么", "晚上",
    "到底", "怎样", "哪些", "那些", "这些", "只是", "而是", "而且", "或者", "并且",
}


def parse_timestamp(item: Dict[str, Any]) -> int:
    for k in ("create_time", "createTime", "time", "timestamp"):
        v = item.get(k)
        if v is None or v == "":
            continue
        try:
            iv = int(float(v))
            if iv > 10_000_000_000:
                iv //= 1000
            if iv > 1_000_000_000:
                return iv
        except (ValueError, TypeError):
            pass
    for k in ("timeText", "create_time_str", "date", "publish_time"):
        s = str(item.get(k) or "").strip()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M"):
            try:
                return int(dt.datetime.strptime(s, fmt).timestamp())
            except ValueError:
                continue
    return 0


def classify_post_type(item: Dict[str, Any], text: str) -> str:
    ctype_name = str(item.get("content_type_name") or item.get("type_name") or "").lower()
    ctype = item.get("content_type") or item.get("type")
    link_url = str(item.get("link_url") or item.get("url") or "").lower()
    media = item.get("media") or item.get("media_list") or item.get("images") or []

    if "finder" in ctype_name or ctype == 28 or "channels.weixin.qq.com" in link_url:
        return "转发视频号"
    if "article" in ctype_name or "mp.weixin.qq.com" in link_url:
        return "转发公众号"
    if ctype == 15 or "video" in ctype_name:
        return "短视频"
    if ctype == 3 or "link" in ctype_name or bool(link_url):
        return "外链/卡片"
    if isinstance(media, list) and len(media) > 0:
        return "图文"
    if text:
        return "纯文字"
    return "其他"


def normalize_posts(raw_data: Any) -> List[Dict[str, Any]]:
    if isinstance(raw_data, list):
        raw_list = raw_data
    elif isinstance(raw_data, dict):
        raw_list = (
            raw_data.get("timeline")
            or raw_data.get("posts")
            or raw_data.get("items")
            or raw_data.get("data")
            or []
        )
    else:
        raw_list = []

    normalized: List[Dict[str, Any]] = []
    seen = set()
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        ts = parse_timestamp(item)
        text = str(
            item.get("content_desc")
            or item.get("content")
            or item.get("text")
            or item.get("desc")
            or ""
        ).strip()
        pid = str(item.get("tid") or item.get("id") or item.get("feed_id") or f"{ts}:{text[:24]}")
        if pid in seen:
            continue
        seen.add(pid)

        dt_obj = dt.datetime.fromtimestamp(ts) if ts else None
        author = str(item.get("nickname") or item.get("author") or item.get("username") or item.get("wxid") or "").strip()
        wxid = str(item.get("username") or item.get("wxid") or item.get("author") or "").strip()
        likes = item.get("likes") or []
        comments = item.get("comments") or []
        like_count = int(item.get("like_count") if item.get("like_count") is not None else (len(likes) if isinstance(likes, list) else 0))
        comment_count = int(item.get("comment_count") if item.get("comment_count") is not None else (len(comments) if isinstance(comments, list) else 0))
        media = item.get("media") or item.get("media_list") or item.get("images") or []
        media_count = len(media) if isinstance(media, list) else int(media or 0)

        normalized.append({
            "id": pid,
            "wxid": wxid,
            "author": author,
            "timestamp": ts,
            "date": dt_obj.strftime("%Y-%m-%d %H:%M") if dt_obj else "",
            "weekday": WEEKDAY_CN[dt_obj.weekday()] if dt_obj else "",
            "hour": dt_obj.hour if dt_obj else None,
            "post_type": classify_post_type(item, text),
            "media_count": media_count,
            "like_count": like_count,
            "comment_count": comment_count,
            "hashtags": HASHTAG_RE.findall(text),
            "text": text,
        })
    normalized.sort(key=lambda x: x["timestamp"], reverse=True)
    return normalized


def load_posts_from_path(input_path: Path) -> List[Dict[str, Any]]:
    target = input_path
    if input_path.is_dir():
        for name in ("timeline_with_comments.json", "posts.json", "sns_export.json"):
            cand = input_path / name
            if cand.is_file():
                target = cand
                break
    raw = json.loads(target.read_text(encoding="utf-8"))
    return normalize_posts(raw)


def classify_cadence(median_gap_days: Optional[float], avg_per_month: float) -> str:
    if median_gap_days is None:
        return "样本不足"
    if median_gap_days <= 0.6 or avg_per_month >= 45:
        return "高频日更/一日多发"
    if median_gap_days <= 1.3:
        return "稳定日更"
    if median_gap_days <= 3.5:
        return "周更 2-3 次 / 隔日更"
    if median_gap_days <= 8.5:
        return "周更节奏"
    return "低频/不定期更新"


def extract_copy_features(posts: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(posts)
    if total == 0:
        return {}
    lengths: List[int] = []
    q_cnt = num_cnt = emoji_cnt = tag_cnt = cta_cnt = 0
    hashtag_counter: Counter = Counter()
    book_counter: Counter = Counter()
    cta_word_counter: Counter = Counter()
    token_counter: Counter = Counter()

    for p in posts:
        text = (p.get("text") or "").strip()
        core = HASHTAG_RE.sub("", text).strip()
        lengths.append(len(core))
        if QUESTION_RE.search(core):
            q_cnt += 1
        if NUMBER_RE.search(core):
            num_cnt += 1
        if EMOJI_RE.search(text):
            emoji_cnt += 1
        if p.get("hashtags"):
            tag_cnt += 1
            for t in p["hashtags"]:
                hashtag_counter[t] += 1
        cta_hits = CTA_RE.findall(text)
        if cta_hits:
            cta_cnt += 1
            for w in set(cta_hits):
                cta_word_counter[w] += 1
        for bk in BOOK_TITLE_RE.findall(text):
            book_counter[bk] += 1

        for seg in re.findall(r"[\u4e00-\u9fff]{2,}", core):
            if 2 <= len(seg) <= 4 and seg not in STOP_PHRASES:
                token_counter[seg] += 1
            elif len(seg) > 4:
                for n in (2, 3, 4):
                    for i in range(0, len(seg) - n + 1):
                        gram = seg[i : i + n]
                        if gram not in STOP_PHRASES:
                            token_counter[gram] += 1

    raw_top = [(k, v) for k, v in token_counter.most_common(60) if v >= 2]
    pruned: List[Dict[str, Any]] = []
    for word, cnt in raw_top:
        if any(word != other and word in other and ocnt >= cnt * 0.75 for other, ocnt in raw_top):
            continue
        pruned.append({"word": word, "count": cnt})
        if len(pruned) >= 15:
            break

    return {
        "length_stats": {
            "median": round(statistics.median(lengths), 1),
            "avg": round(sum(lengths) / len(lengths), 1),
            "short_under_30": sum(1 for x in lengths if x < 30),
            "medium_30_to_150": sum(1 for x in lengths if 30 <= x <= 150),
            "long_over_150": sum(1 for x in lengths if x > 150),
        },
        "style_ratios": {
            "question_pct": round(q_cnt * 100.0 / total, 1),
            "number_pct": round(num_cnt * 100.0 / total, 1),
            "emoji_pct": round(emoji_cnt * 100.0 / total, 1),
            "hashtag_pct": round(tag_cnt * 100.0 / total, 1),
            "cta_or_live_hook_pct": round(cta_cnt * 100.0 / total, 1),
        },
        "top_cta_words": [{"word": k, "count": v} for k, v in cta_word_counter.most_common(10)],
        "top_hashtags": [{"tag": k, "count": v} for k, v in hashtag_counter.most_common(10)],
        "top_book_or_course_titles": [{"name": k, "count": v} for k, v in book_counter.most_common(8)],
        "top_keywords": pruned,
    }


def build_report(label: str, posts: List[Dict[str, Any]]) -> Dict[str, Any]:
    valid = [p for p in posts if p["timestamp"] > 0]
    dts = [dt.datetime.fromtimestamp(p["timestamp"]) for p in valid]

    month_counter = Counter(d.strftime("%Y-%m") for d in dts)
    monthly_series = [{"month": m, "count": c} for m, c in sorted(month_counter.items(), reverse=True)]
    full_months = monthly_series[1:] if len(monthly_series) >= 5 else monthly_series
    cadence_shift: Dict[str, Any] = {}
    if len(full_months) >= 6:
        r_avg = sum(m["count"] for m in full_months[:3]) / 3.0
        e_avg = sum(m["count"] for m in full_months[3:]) / len(full_months[3:])
        cadence_shift = {
            "recent_3_full_months_avg": round(r_avg, 1),
            "earlier_months_avg": round(e_avg, 1),
            "ratio": round(r_avg / e_avg, 2) if e_avg > 0 else None,
        }

    day_groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for p, d in zip(valid, dts):
        day_groups[d.strftime("%Y-%m-%d")].append(p)
    active_days = len(day_groups)
    multi_days = sum(1 for v in day_groups.values() if len(v) >= 2)

    gaps = [(valid[i]["timestamp"] - valid[i + 1]["timestamp"]) / 86400.0 for i in range(len(valid) - 1)]
    gap_stats: Dict[str, Any] = {}
    median_gap: Optional[float] = None
    if gaps:
        gs = sorted(gaps)
        median_gap = statistics.median(gs)
        p90_idx = min(len(gs) - 1, int(len(gs) * 0.9))
        gap_stats = {
            "min_days": round(gs[0], 2),
            "median_days": round(median_gap, 2),
            "avg_days": round(sum(gs) / len(gs), 2),
            "p90_days": round(gs[p90_idx], 2),
            "max_gap_days": round(gs[-1], 2),
        }

    wd_counter = Counter(WEEKDAY_CN[d.weekday()] for d in dts)
    wd_dist = {day: wd_counter.get(day, 0) for day in WEEKDAY_CN}
    wd_total = sum(wd_dist[d] for d in WEEKDAY_CN[:5])
    we_total = sum(wd_dist[d] for d in WEEKDAY_CN[5:])

    hour_counter = Counter(d.hour for d in dts)
    top_hours = [
        {"hour": f"{h:02d}:00-{h:02d}:59", "count": c, "pct": round(c * 100.0 / len(dts), 1)}
        for h, c in hour_counter.most_common(8)
    ] if dts else []

    dayparts = {
        "morning_06_11": sum(1 for d in dts if 6 <= d.hour <= 11),
        "afternoon_12_17": sum(1 for d in dts if 12 <= d.hour <= 17),
        "evening_prime_18_21": sum(1 for d in dts if 18 <= d.hour <= 21),
        "late_night_22_05": sum(1 for d in dts if d.hour >= 22 or d.hour <= 5),
    }

    type_counts = dict(Counter(p["post_type"] for p in valid).most_common())
    avg_month = round(len(valid) / max(1, len(monthly_series)), 1) if valid else 0.0
    label_cadence = classify_cadence(median_gap, avg_month)
    sr = cadence_shift.get("ratio")
    if isinstance(sr, (int, float)):
        if sr <= 0.4:
            label_cadence += "（近期显著放缓）"
        elif sr >= 2.0:
            label_cadence += "（近期显著放量）"

    has_engagement = any(p["like_count"] > 0 or p["comment_count"] > 0 for p in valid)
    engagement: Dict[str, Any] = {"available": has_engagement}
    if has_engagement:
        engagement.update({
            "avg_likes": round(sum(p["like_count"] for p in valid) / len(valid), 1),
            "avg_comments": round(sum(p["comment_count"] for p in valid) / len(valid), 1),
            "top_engaged_posts": [
                {
                    "date": p["date"],
                    "likes": p["like_count"],
                    "comments": p["comment_count"],
                    "text": p["text"].replace("\n", " ")[:80],
                }
                for p in sorted(valid, key=lambda x: x["like_count"] + x["comment_count"] * 2, reverse=True)[:5]
            ],
        })

    return {
        "target": label,
        "overview": {
            "total_posts": len(valid),
            "date_range": {
                "earliest": dts[-1].strftime("%Y-%m-%d %H:%M") if dts else "",
                "latest": dts[0].strftime("%Y-%m-%d %H:%M") if dts else "",
            },
            "post_types": type_counts,
        },
        "cadence": {
            "pattern_label": label_cadence,
            "avg_per_month": avg_month,
            "active_days": active_days,
            "multi_post_days": multi_days,
            "multi_post_day_pct": round(multi_days * 100.0 / active_days, 1) if active_days else 0.0,
            "gap_stats": gap_stats,
            "recent_vs_earlier_shift": cadence_shift,
            "monthly_counts": monthly_series,
        },
        "time_windows": {
            "weekday_counts": wd_dist,
            "weekday_vs_weekend": {
                "weekday_count": wd_total,
                "weekend_count": we_total,
                "weekday_pct": round(wd_total * 100.0 / len(dts), 1) if dts else 0.0,
            },
            "dayparts": dayparts,
            "top_hours": top_hours,
        },
        "copy_features": extract_copy_features(valid),
        "engagement": engagement,
        "latest_5_posts": [
            {
                "date": p["date"],
                "type": p["post_type"],
                "text": p["text"].replace("\n", " ")[:100],
            }
            for p in valid[:5]
        ],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    ov = report["overview"]
    cad = report["cadence"]
    tw = report["time_windows"]
    cf = report["copy_features"]
    eng = report["engagement"]
    lines: List[str] = []

    lines.append(f"# 微信朋友圈发布频率与文案特征分析：{report['target']}")
    lines.append("")
    lines.append("## 1. 样本概览")
    lines.append(f"- **目标好友**：{report['target']}")
    lines.append(f"- **有效动态数**：**{ov['total_posts']} 条**（跨度：{ov['date_range']['earliest']} ~ {ov['date_range']['latest']}）")
    lines.append("- **内容形态**：" + " | ".join(f"{k} {v}条" for k, v in ov["post_types"].items()))

    lines.append("")
    lines.append("## 2. 发布频率与节奏特征")
    lines.append(f"- **节奏判定**：{cad['pattern_label']}（月均 {cad['avg_per_month']} 条）")
    gs = cad.get("gap_stats") or {}
    if gs:
        lines.append(f"- **发布间隔**：中位数 {gs['median_days']} 天 / 平均 {gs['avg_days']} 天 / P90 {gs['p90_days']} 天 / 最大断更 {gs['max_gap_days']} 天")
    lines.append(f"- **一日多发**：活跃天数 {cad['active_days']} 天，一日多发 {cad['multi_post_days']} 天（{cad['multi_post_day_pct']}%）")
    shift = cad.get("recent_vs_earlier_shift") or {}
    if shift:
        lines.append(f"- **产能变化**：近 3 个完整月月均 {shift['recent_3_full_months_avg']} 条 vs 此前月均 {shift['earlier_months_avg']} 条（倍率 {shift.get('ratio')}x）")

    lines.append("")
    lines.append("### 月度发圈趋势（最近 12 个月）")
    for row in cad["monthly_counts"][:12]:
        bar = "█" * min(30, max(1, int(row["count"] / 2)))
        lines.append(f"- `{row['month']}`：{row['count']:3d} 条 {bar}")

    lines.append("")
    lines.append("## 3. 发布时间窗口规律")
    wd = tw["weekday_counts"]
    lines.append("- **周内分布**：" + " | ".join(f"{k} {wd[k]}" for k in WEEKDAY_CN))
    ww = tw["weekday_vs_weekend"]
    lines.append(f"- **工作日 vs 周末**：工作日 {ww['weekday_count']} 条（{ww['weekday_pct']}%） / 周末 {ww['weekend_count']} 条")
    dp = tw["dayparts"]
    lines.append(f"- **时段分布**：上午(06-11) {dp['morning_06_11']} | 下午(12-17) {dp['afternoon_12_17']} | 晚间黄金(18-21) {dp['evening_prime_18_21']} | 深夜(22-05) {dp['late_night_22_05']}")
    lines.append("- **高频时段 Top 5**：" + "、".join(f"{h['hour']}（{h['count']}条/{h['pct']}%）" for h in tw["top_hours"][:5]))

    lines.append("")
    lines.append("## 4. 文案结构与私域转化特征")
    if cf:
        ls = cf["length_stats"]
        sr = cf["style_ratios"]
        lines.append(f"- **文案字数**：中位数 {ls['median']} 字 / 平均 {ls['avg']} 字（<30字 {ls['short_under_30']} 条 | 30-150字 {ls['medium_30_to_150']} 条 | >150字 {ls['long_over_150']} 条）")
        lines.append(f"- **表达与转化**：含直播/转化钩子词 {sr['cta_or_live_hook_pct']}% | 问句型 {sr['question_pct']}% | 含数字 {sr['number_pct']}% | 含 Emoji {sr['emoji_pct']}% | 带 `#话题` {sr['hashtag_pct']}%")
        if cf["top_cta_words"]:
            lines.append("- **高频转化/直播动作词**：" + "、".join(f"{x['word']}({x['count']})" for x in cf["top_cta_words"][:8]))
        if cf["top_book_or_course_titles"]:
            lines.append("- **高频《课程/栏目名》**：" + "、".join(f"《{x['name']}》({x['count']})" for x in cf["top_book_or_course_titles"][:6]))
        if cf["top_keywords"]:
            lines.append("- **高频核心词 Top 12**：" + "、".join(f"{x['word']}({x['count']})" for x in cf["top_keywords"][:12]))

    if eng.get("available"):
        lines.append("")
        lines.append("## 5. 互动特征（本地缓存点赞与评论）")
        lines.append(f"- **场均互动**：平均点赞 {eng['avg_likes']} / 平均评论 {eng['avg_comments']}")
        for idx, p in enumerate(eng["top_engaged_posts"], 1):
            lines.append(f"  {idx}. `[{p['date']}]` 👍{p['likes']} 💬{p['comments']} — {p['text']}")

    lines.append("")
    lines.append("## 最新 5 条动态")
    for idx, p in enumerate(report["latest_5_posts"], 1):
        lines.append(f"{idx}. `[{p['date']}]` ({p['type']}) {p['text']}")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Structured analysis of WeChat Moments from weflow-cli or exported JSON.")
    grp = parser.add_mutually_exclusive_group(required=True)
    grp.add_argument("--input", default="", help="Path to exported JSON file or export directory.")
    grp.add_argument("--user", default="", help="Friend remark or nickname (queries local weflow-cli DB).")
    grp.add_argument("--wxid", default="", help="Exact wxid (queries local weflow-cli DB).")
    parser.add_argument("--author-filter", default="", help="Optional substring filter on author/nickname/wxid (for --input).")
    parser.add_argument("--since", default="", help="Filter posts on/after YYYY-MM-DD.")
    parser.add_argument("--until", default="", help="Filter posts on/before YYYY-MM-DD.")
    parser.add_argument("--limit", type=int, default=0, help="Max posts when querying live weflow-cli timeline (0=all).")
    parser.add_argument("--with-comments", action="store_true", help="Include cached likes/comments when querying live DB.")
    parser.add_argument("--output-json", default="", help="Write structured analysis JSON to file.")
    parser.add_argument("--export-csv", default="", help="Export normalized Moments rows to CSV.")
    parser.add_argument("--report-out", default="", help="Write Markdown report to file.")
    parser.add_argument("--json", action="store_true", help="Print JSON to stdout instead of Markdown.")
    args = parser.parse_args()

    label = args.author_filter or args.user or args.wxid or "朋友圈样本"
    posts: List[Dict[str, Any]] = []

    if args.input:
        posts = load_posts_from_path(Path(args.input).expanduser())
        if args.author_filter:
            af = args.author_filter.strip().lower()
            posts = [p for p in posts if af in p["author"].lower() or af in p["wxid"].lower()]
    else:
        bin_path = find_weflow_bin()
        if not bin_path:
            print("未找到 weflow-cli，请先安装或使用 --input 分析已有 JSON。", file=sys.stderr)
            return 3
        wxid = args.wxid.strip()
        if not wxid:
            matched, cands, err = resolve_user(bin_path, args.user)
            if err:
                print(err, file=sys.stderr)
                return 2
            if matched is None:
                print(f"关键词「{args.user}」匹配到多位好友，请指定精确备注或 --wxid：", file=sys.stderr)
                for idx, c in enumerate(cands[:15], 1):
                    print(f"  {idx}. {c['display_name']} ({c['wxid']})", file=sys.stderr)
                return 2
            wxid = matched["wxid"]
            label = matched["display_name"]

        # Paginate in chunks of 500 to stay within weflow-cli's 1..1000 per-call limit
        raw_timeline: List[Dict[str, Any]] = []
        offset = 0
        page_size = 500
        while True:
            batch_limit = page_size if args.limit <= 0 else min(page_size, args.limit - len(raw_timeline))
            if batch_limit <= 0:
                break
            cmd = ["sns", "timeline", "-u", wxid, "-n", str(batch_limit), "-o", str(offset), "--json"]
            if args.with_comments:
                cmd.append("--with-comments")
            if args.since:
                cmd.extend(["--start", str(int(dt.datetime.strptime(args.since, "%Y-%m-%d").timestamp()))])
            if args.until:
                cmd.extend(["--end", str(int(dt.datetime.strptime(args.until, "%Y-%m-%d").replace(hour=23, minute=59, second=59).timestamp()))])

            rc, resp, err = run_weflow_json(bin_path, cmd, timeout=120.0)
            if rc != 0 or not resp or not resp.get("success"):
                if raw_timeline:
                    break
                print((resp or {}).get("error") or err or "sns timeline 查询失败", file=sys.stderr)
                return 2
            batch = resp.get("timeline") or []
            if not batch:
                break
            raw_timeline.extend(batch)
            if len(batch) < batch_limit:
                break
            offset += len(batch)
        posts = normalize_posts({"timeline": raw_timeline})

    if args.since:
        since_ts = int(dt.datetime.strptime(args.since, "%Y-%m-%d").timestamp())
        posts = [p for p in posts if p["timestamp"] >= since_ts]
    if args.until:
        until_ts = int(dt.datetime.strptime(args.until, "%Y-%m-%d").replace(hour=23, minute=59, second=59).timestamp())
        posts = [p for p in posts if p["timestamp"] <= until_ts]

    if not posts:
        print("未找到符合条件的朋友圈动态。提示：需先在电脑微信打开该好友朋友圈并向下翻页刷新，使数据落盘至 sns.db。", file=sys.stderr)
        return 1

    report = build_report(label, posts)

    if args.output_json:
        p = Path(args.output_json).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.export_csv:
        p = Path(args.export_csv).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "date", "weekday", "hour", "author", "post_type", "media_count", "like_count", "comment_count", "hashtags", "text"])
            for item in posts:
                w.writerow([
                    item["id"],
                    item["date"],
                    item["weekday"],
                    item["hour"],
                    item["author"],
                    item["post_type"],
                    item["media_count"],
                    item["like_count"],
                    item["comment_count"],
                    " ".join(f"#{t}" for t in item["hashtags"]),
                    item["text"],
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
