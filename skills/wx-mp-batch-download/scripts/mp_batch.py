#!/usr/bin/env python3
"""Batch download WeChat Official Account articles via WeChatDown."""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import List

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_WECHATDOWN_DIR = Path(os.environ.get("WECHATDOWN_DIR", "~/.local/share/WeChatDown")).expanduser()
DEFAULT_OUT_ROOT = Path.home() / "Downloads" / "wx_mp"
MP_URL_RE = re.compile(r"https?://mp\.weixin\.qq\.com/[^\s\"'<>]+")


def ensure_venv_python() -> None:
    venv_py = DEFAULT_WECHATDOWN_DIR / ".venv" / "bin" / "python"
    if venv_py.is_file() and os.path.realpath(sys.executable) != os.path.realpath(str(venv_py)):
        os.execv(str(venv_py), [str(venv_py), *sys.argv])


def sanitize_dirname(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "_", (name or "").strip()).strip(". ")
    return cleaned[:60] or "articles"


def extract_urls(raw_urls: List[str], url_file: str) -> List[str]:
    found: List[str] = []
    for item in raw_urls:
        matches = MP_URL_RE.findall(item)
        found.extend(matches if matches else ([item.strip()] if item.strip() else []))
    if url_file:
        text = Path(url_file).expanduser().read_text(encoding="utf-8")
        found.extend(MP_URL_RE.findall(text))
    deduped: List[str] = []
    seen = set()
    for u in found:
        if u not in seen:
            seen.add(u)
            deduped.append(u)
    return deduped


def main() -> int:
    ensure_venv_python()
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    from preflight import configure_scan_env, resolve_live_cred_and_biz

    parser = argparse.ArgumentParser(description="Batch download WeChat Official Account articles using WeChatDown.")
    parser.add_argument("--name", default="", help="Official Account name (resolved via local cache / recent WeChat opens).")
    parser.add_argument("--biz", default="", help="Official Account __biz.")
    parser.add_argument("--url", default="", help="Single article or profile_ext URL (for history download).")
    parser.add_argument("--urls", nargs="*", default=[], help="Batch article URLs (downloads each as single article).")
    parser.add_argument("--url-file", default="", help="Text/Markdown file containing mp.weixin.qq.com URLs.")
    parser.add_argument("--out", default="", help="Output directory (defaults under ~/Downloads/wx_mp/<account>/).")
    parser.add_argument("--format", default="md", help="Export formats: md,html,txt,pdf.")
    parser.add_argument("--no-images", action="store_true", help="Do not download embedded images.")
    parser.add_argument("--start-page", type=int, default=1, help="Start page (10 messages per page).")
    parser.add_argument("--max-pages", type=int, default=5, help="Max pages to fetch (0=all pages).")
    parser.add_argument("--since", default="", help="Only articles on/after YYYY-MM-DD.")
    parser.add_argument("--until", default="", help="Only articles on/before YYYY-MM-DD.")
    parser.add_argument("--keywords", default="", help="Comma-separated title keywords.")
    parser.add_argument("--original-only", action="store_true", help="Only original articles.")
    parser.add_argument("--delay", type=float, default=None, help="Delay between articles (seconds; defaults to 0 in --dry-run, else 2.5).")
    parser.add_argument("--page-delay", type=float, default=4.0, help="Delay between history pages (seconds).")
    parser.add_argument("--resume", action="store_true", help="Skip already downloaded articles in state.json.")
    parser.add_argument("--dry-run", action="store_true", help="List matching articles without downloading.")
    parser.add_argument("--media", action="store_true", help="Download cover and audio.")
    parser.add_argument("--layout", choices=["rag", "classic"], default="classic", help="Directory layout.")
    parser.add_argument("--rag-export", action="store_true", help="Also build batched RAG upload Markdown bundle.")
    parser.add_argument("--sync-db", action="store_true", help="Sync downloaded articles to configured MySQL.")
    args = parser.parse_args()

    scan_dirs = configure_scan_env()
    env = os.environ.copy()
    if scan_dirs:
        env["WECHAT_DL_SCAN_DIRS"] = scan_dirs

    batch_urls = extract_urls(args.urls, args.url_file)
    cmd = [sys.executable, "-m", "backend.app.cli"]

    if batch_urls:
        out_dir = Path(args.out).expanduser() if args.out else (DEFAULT_OUT_ROOT / "batch_articles")
        cmd.append("--single")
        for u in batch_urls:
            cmd.extend(["--url", u])
    else:
        if not (args.name or args.biz or args.url):
            print("请至少提供 --name、--biz、--url 或 --urls/--url-file 之一。", file=sys.stderr)
            return 1
        code, rep, live_cred = resolve_live_cred_and_biz(target_name=args.name, target_biz=args.biz, target_url=args.url)
        if code != 0 or not rep.get("resolved_biz") or live_cred is None:
            print(rep.get("next_action") or "凭据或 __biz 解析失败", file=sys.stderr)
            return code or 2
        biz = rep["resolved_biz"]
        nick = rep.get("resolved_nickname") or args.name or biz
        if args.out:
            out_dir = Path(args.out).expanduser()
        elif args.layout == "classic":
            # WeChatDown classic layout already creates <out>/<nickname>/ automatically
            out_dir = DEFAULT_OUT_ROOT
        else:
            out_dir = DEFAULT_OUT_ROOT / sanitize_dirname(nick)
        cmd.extend([
            "--biz", biz,
            "--uin", live_cred.uin,
            "--key", live_cred.key,
            "--start-page", str(args.start_page),
        ])
        if live_cred.pass_ticket:
            cmd.extend(["--pass-ticket", live_cred.pass_ticket])
        if args.max_pages > 0:
            end_page = args.start_page + args.max_pages - 1
            cmd.extend(["--end-page", str(end_page)])

    effective_delay = args.delay if args.delay is not None else (0.0 if args.dry_run else 2.5)
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd.extend([
        "--out", str(out_dir),
        "--format", args.format,
        "--delay", str(effective_delay),
        "--page-delay", str(args.page_delay),
        "--layout", args.layout,
    ])
    if args.no_images:
        cmd.append("--no-images")
    if args.since:
        cmd.extend(["--since", args.since])
    if args.until:
        cmd.extend(["--until", args.until])
    if args.keywords:
        cmd.extend(["--keywords", args.keywords])
    if args.original_only:
        cmd.append("--original-only")
    if args.resume:
        cmd.append("--resume")
    if args.dry_run:
        cmd.append("--dry-run")
    if args.media:
        cmd.append("--media")
    if args.rag_export:
        cmd.append("--rag-export")
    if args.sync_db:
        cmd.append("--sync-db")

    proc = subprocess.run(cmd, cwd=str(DEFAULT_WECHATDOWN_DIR), env=env)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
