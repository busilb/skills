#!/usr/bin/env python3
"""Search WeChat Channels creators by nickname and fetch paginated video manifests."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_API_BASE = os.environ.get("WX_VIDEO_API_BASE", "http://127.0.0.1:2022").rstrip("/")


def api_get(api_base: str, path: str, params: Dict[str, str], timeout: float = 20.0) -> Dict[str, Any]:
    qs = urllib.parse.urlencode(params)
    url = f"{api_base}{path}?{qs}"
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def cmd_search(args: argparse.Namespace) -> int:
    resp = api_get(args.api_base, "/api/channels/contact/search", {"keyword": args.keyword})
    if resp.get("code") != 0:
        print(json.dumps(resp, ensure_ascii=False), file=sys.stderr)
        return 1

    info_list = resp.get("data", {}).get("data", {}).get("infoList") or []
    results: List[Dict[str, Any]] = []
    for item in info_list[: args.limit]:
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
    date_str = dt.datetime.fromtimestamp(ct).strftime("%Y-%m-%d %H:%M") if ct else ""
    title = (desc_obj.get("description") or "").replace("\n", " ").strip()
    return {
        "id": str(obj.get("id") or ""),
        "title": title[:100],
        "createtime": ct,
        "date": date_str,
        "duration_sec": int(media.get("videoPlayLen") or 0),
        "width": int(media.get("width") or 0),
        "height": int(media.get("height") or 0),
        "original_bytes": int(media.get("fileSize") or 0),
        "specs": [s.get("fileFormat") for s in specs if s.get("fileFormat")],
    }


def cmd_list(args: argparse.Namespace) -> int:
    since_ts = 0
    if args.since:
        since_ts = int(dt.datetime.strptime(args.since, "%Y-%m-%d").timestamp())

    matched_objects: List[Dict[str, Any]] = []
    seen_ids = set()
    next_marker = ""
    creator_nickname = ""
    page = 0

    while len(matched_objects) < args.limit and page < args.max_pages:
        page += 1
        params = {"username": args.username}
        if next_marker:
            params["next_marker"] = next_marker

        resp = api_get(args.api_base, "/api/channels/contact/feed/list", params)
        if resp.get("code") != 0:
            print(json.dumps(resp, ensure_ascii=False), file=sys.stderr)
            return 1

        inner = resp.get("data", {}).get("data") or {}
        if not creator_nickname:
            creator_nickname = (inner.get("contact") or {}).get("nickname") or ""

        objs = inner.get("object") or []
        if not objs:
            break

        stop_by_date = False
        for obj in objs:
            oid = str(obj.get("id") or "")
            if not oid or oid in seen_ids:
                continue
            seen_ids.add(oid)

            if not creator_nickname:
                creator_nickname = obj.get("nickname") or (obj.get("contact") or {}).get("nickname") or ""

            # Only include video feeds (mediaType == 4) unless --include-all
            media_list = (obj.get("objectDesc") or {}).get("media") or []
            if not args.include_all:
                if not media_list or int(media_list[0].get("mediaType") or 0) != 4:
                    continue

            ct = int(obj.get("createtime") or 0)
            if since_ts and ct and ct < since_ts:
                stop_by_date = True
                continue

            desc = ((obj.get("objectDesc") or {}).get("description") or "")
            if args.keyword and args.keyword.lower() not in desc.lower():
                continue

            matched_objects.append(obj)
            if len(matched_objects) >= args.limit:
                break

        if stop_by_date or len(matched_objects) >= args.limit:
            break

        continue_flag = inner.get("continueFlag")
        last_buffer = inner.get("lastBuffer") or ""
        if not continue_flag or not last_buffer:
            break

        next_marker = last_buffer
        time.sleep(random.uniform(0.8, 1.5))

    summaries = [summarize_object(o) for o in matched_objects]
    total_original_mb = sum(s["original_bytes"] for s in summaries) / (1024 * 1024)

    payload = {
        "creator": {
            "username": args.username,
            "nickname": creator_nickname,
        },
        "count": len(matched_objects),
        "total_original_mb": round(total_original_mb, 1),
        "items": summaries,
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
        print(f"博主：{creator_nickname or args.username}")
        print(f"筛选到视频：{len(summaries)} 条（原画合计约 {total_original_mb:.1f} MB）")
        for idx, s in enumerate(summaries, 1):
            mb = s["original_bytes"] / (1024 * 1024)
            print(f"{idx:2d}. [{s['date']}] ({s['duration_sec']}s, 原画 {mb:.1f}MB) {s['title'] or s['id']}")
        if args.output:
            print(f"\n已写入清单：{Path(args.output).expanduser()}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Search WeChat Channels creators and list their videos.")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="Downloader API base URL.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Search creators by nickname keyword.")
    p_search.add_argument("--keyword", required=True, help="Creator nickname or keyword.")
    p_search.add_argument("--limit", type=int, default=10, help="Max candidate accounts to return.")
    p_search.add_argument("--json", action="store_true", help="Output JSON.")
    p_search.set_defaults(func=cmd_search)

    p_list = sub.add_parser("list", help="List videos for a creator username.")
    p_list.add_argument("--username", required=True, help="Creator username (e.g. v2_xxx@finder).")
    p_list.add_argument("--limit", type=int, default=20, help="Max videos to collect.")
    p_list.add_argument("--max-pages", type=int, default=15, help="Safety cap on pagination requests.")
    p_list.add_argument("--since", default="", help="Only keep videos published on/after YYYY-MM-DD.")
    p_list.add_argument("--keyword", default="", help="Filter videos whose description contains this text.")
    p_list.add_argument("--include-all", action="store_true", help="Include non-video feeds as well.")
    p_list.add_argument("--output", default="", help="Write full manifest JSON (including raw objects) to file.")
    p_list.add_argument("--json", action="store_true", help="Output summary JSON.")
    p_list.set_defaults(func=cmd_list)

    args = parser.parse_args()
    args.api_base = args.api_base.rstrip("/")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
