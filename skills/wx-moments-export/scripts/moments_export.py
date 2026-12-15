#!/usr/bin/env python3
"""Resolve WeChat friend remarks/nicknames and export Moments via weflow-cli."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from preflight import find_weflow_bin, run_weflow_json

DEFAULT_OUT_ROOT = Path.home() / "Downloads" / "wx_moments"


def sanitize_dirname(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "_", (name or "").strip()).strip(". ")
    return cleaned[:60] or dt.datetime.now().strftime("%Y%m%d")


def get_sns_user_set(bin_path: str) -> Set[str]:
    rc, data, _ = run_weflow_json(bin_path, ["sns", "users", "--json"])
    if rc == 0 and data and data.get("success"):
        return set(str(u) for u in (data.get("usernames") or []))
    return set()


def search_contacts(bin_path: str, keyword: str) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    rc, data, err = run_weflow_json(bin_path, ["contacts", "-k", keyword, "--json"])
    if rc != 0 or not data:
        return None, (data or {}).get("error") or err or "contacts 查询失败（请先完成 weflow-cli 初始化）"
    raw_list = data.get("contacts") or data.get("list") or data.get("data") or []
    sns_users = get_sns_user_set(bin_path)

    results: List[Dict[str, Any]] = []
    for item in raw_list:
        wxid = str(item.get("username") or item.get("wxid") or item.get("id") or "").strip()
        remark = str(item.get("remark") or item.get("remarkName") or "").strip()
        nick = str(item.get("nickname") or item.get("nickName") or item.get("displayName") or "").strip()
        alias = str(item.get("alias") or "").strip()
        if not wxid:
            continue
        results.append({
            "wxid": wxid,
            "remark": remark,
            "nickname": nick,
            "alias": alias,
            "display_name": remark or nick or wxid,
            "has_sns_cache": wxid in sns_users,
        })
    # Prioritize friends who actually have cached Moments
    results.sort(key=lambda x: (not x["has_sns_cache"], x["display_name"]))
    return results, None


def resolve_user(bin_path: str, keyword: str) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]], Optional[str]]:
    contacts, err = search_contacts(bin_path, keyword)
    if err is not None or contacts is None:
        return None, [], err
    if not contacts:
        return None, [], f"未在本地通讯录中找到匹配「{keyword}」的好友。"
    kw = keyword.strip()
    exact = [c for c in contacts if kw in (c["remark"], c["nickname"], c["wxid"], c["alias"])]
    if len(exact) == 1:
        return exact[0], contacts, None
    if len(contacts) == 1:
        return contacts[0], contacts, None
    sns_only = [c for c in contacts if c["has_sns_cache"]]
    if len(sns_only) == 1:
        return sns_only[0], contacts, None
    return None, contacts, None


def cmd_find_user(args: argparse.Namespace) -> int:
    bin_path = find_weflow_bin()
    if not bin_path:
        print("未找到 weflow-cli，请先安装并配置。", file=sys.stderr)
        return 3
    contacts, err = search_contacts(bin_path, args.keyword)
    if err is not None or contacts is None:
        print(err, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"keyword": args.keyword, "count": len(contacts), "contacts": contacts}, ensure_ascii=False, indent=2))
    else:
        if not contacts:
            print(f"未找到与「{args.keyword}」匹配的联系人。")
            return 0
        print(f"找到 {len(contacts)} 位联系人（关键词：{args.keyword}）：")
        for idx, c in enumerate(contacts[:20], 1):
            sns_tag = "✓ 有朋友圈缓存" if c["has_sns_cache"] else "✗ 暂无缓存"
            nick_part = f"（昵称：{c['nickname']}）" if c["remark"] and c["nickname"] and c["remark"] != c["nickname"] else ""
            print(f"{idx:2d}. {c['display_name']}{nick_part} [{sns_tag}]")
            print(f"    wxid: {c['wxid']}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    bin_path = find_weflow_bin()
    if not bin_path:
        print("未找到 weflow-cli，请先安装并配置。", file=sys.stderr)
        return 3

    target_wxid = args.wxid.strip()
    display_label = "all_friends" if args.all else (args.user or target_wxid)

    if not args.all and not target_wxid:
        if not args.user:
            print("请提供 --user、--wxid 或 --all 之一。", file=sys.stderr)
            return 1
        matched, cands, err = resolve_user(bin_path, args.user)
        if err:
            print(err, file=sys.stderr)
            return 2
        if matched is None:
            print(f"关键词「{args.user}」匹配到多位好友，请改用精确备注或 --wxid：", file=sys.stderr)
            for idx, c in enumerate(cands[:15], 1):
                tag = "有缓存" if c["has_sns_cache"] else "无缓存"
                print(f"  {idx}. {c['display_name']} ({c['wxid']}) [{tag}]", file=sys.stderr)
            return 2
        target_wxid = matched["wxid"]
        display_label = matched["display_name"]

    out_dir = Path(args.out).expanduser() if args.out else (DEFAULT_OUT_ROOT / sanitize_dirname(display_label))
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = ["sns", "export", "-o", str(out_dir), "-n", str(args.limit), "--json"]
    if target_wxid:
        cmd.extend(["-u", target_wxid])
    if args.since:
        cmd.extend(["--since", args.since])
    if args.until:
        cmd.extend(["--until", args.until])
    if args.media:
        cmd.extend(["--media", "--media-max", str(args.media_max)])

    rc, export_resp, err = run_weflow_json(bin_path, cmd, timeout=180.0)
    if rc != 0 or not export_resp or not export_resp.get("success", True):
        print((export_resp or {}).get("error") or err or "sns export 失败", file=sys.stderr)
        return 2

    comments_file = ""
    if args.with_comments:
        tl_cmd = ["sns", "timeline", "-n", str(args.limit if args.limit > 0 else 1000), "--with-comments", "--json"]
        if target_wxid:
            tl_cmd.extend(["-u", target_wxid])
        if args.since:
            ts = int(dt.datetime.strptime(args.since, "%Y-%m-%d").timestamp())
            tl_cmd.extend(["--start", str(ts)])
        if args.until:
            ts = int(dt.datetime.strptime(args.until, "%Y-%m-%d").replace(hour=23, minute=59, second=59).timestamp())
            tl_cmd.extend(["--end", str(ts)])
        tl_rc, tl_resp, _ = run_weflow_json(bin_path, tl_cmd, timeout=120.0)
        if tl_rc == 0 and tl_resp and tl_resp.get("success"):
            cpath = out_dir / "timeline_with_comments.json"
            cpath.write_text(json.dumps(tl_resp, ensure_ascii=False, indent=2), encoding="utf-8")
            comments_file = str(cpath)

    summary = {
        "ok": True,
        "target_label": display_label,
        "wxid": target_wxid,
        "output_dir": str(out_dir),
        "weflow_export": export_resp,
        "comments_file": comments_file,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"朋友圈导出完成：{display_label} -> {out_dir}")
        for fn in ("posts.json", "posts.md", "posts.csv", "index.html", "timeline_with_comments.json"):
            p = out_dir / fn
            if p.is_file():
                print(f"  - {p} ({p.stat().st_size} bytes)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Find WeChat friends and export Moments via weflow-cli.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_find = sub.add_parser("find-user", help="Search contacts by remark/nickname and show SNS cache status.")
    p_find.add_argument("--keyword", required=True, help="Friend remark or nickname keyword.")
    p_find.add_argument("--json", action="store_true", help="Output JSON.")
    p_find.set_defaults(func=cmd_find_user)

    p_exp = sub.add_parser("export", help="Export Moments for a friend or all cached friends.")
    grp = p_exp.add_mutually_exclusive_group(required=True)
    grp.add_argument("--user", default="", help="Friend remark or nickname.")
    grp.add_argument("--wxid", default="", help="Exact wxid.")
    grp.add_argument("--all", action="store_true", help="Export all cached Moments.")
    p_exp.add_argument("--since", default="", help="Start date YYYY-MM-DD.")
    p_exp.add_argument("--until", default="", help="End date YYYY-MM-DD.")
    p_exp.add_argument("--limit", type=int, default=0, help="Max posts (0=all).")
    p_exp.add_argument("--media", action="store_true", help="Export matched local images/videos to media/.")
    p_exp.add_argument("--media-max", type=int, default=200, help="Max media files to copy.")
    p_exp.add_argument("--with-comments", action="store_true", help="Also save timeline_with_comments.json.")
    p_exp.add_argument("--out", default="", help="Custom output directory.")
    p_exp.add_argument("--json", action="store_true", help="Output JSON.")
    p_exp.set_defaults(func=cmd_export)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
