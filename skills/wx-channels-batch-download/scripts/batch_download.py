#!/usr/bin/env python3
"""Batch download WeChat Channels videos from share URLs or creator feed manifests."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_API_BASE = os.environ.get("WX_VIDEO_API_BASE", "http://127.0.0.1:2022").rstrip("/")
DEFAULT_ROOT_DIR = Path.home() / "Downloads" / "wx_channels"
URL_PATTERN = re.compile(
    r"https?://(?:weixin\.qq\.com/sph/[A-Za-z0-9_-]+|channels\.weixin\.qq\.com/[^\s\"'<>]+)"
)
TERMINAL_STATUSES = {5: "completed", 6: "failed", 7: "canceled"}


def sanitize_dirname(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "_", (name or "").strip()).strip(". ")
    return cleaned[:60] or dt.datetime.now().strftime("%Y%m%d")


def api_request(
    api_base: str,
    method: str,
    path: str,
    payload: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, str]] = None,
    timeout: float = 30.0,
) -> Dict[str, Any]:
    url = f"{api_base}{path}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def extract_urls(raw_urls: List[str], url_file: Optional[str]) -> List[str]:
    found: List[str] = []
    for u in raw_urls:
        matches = URL_PATTERN.findall(u)
        found.extend(matches if matches else ([u.strip()] if u.strip() else []))
    if url_file:
        text = Path(url_file).expanduser().read_text(encoding="utf-8")
        found.extend(URL_PATTERN.findall(text))
    deduped: List[str] = []
    seen = set()
    for u in found:
        if u not in seen:
            seen.add(u)
            deduped.append(u)
    return deduped


def fetch_url_object(
    api_base: str, url: str, timeout: float = 45.0
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    resp = api_request(
        api_base,
        "POST",
        "/api/scraper/fetch",
        payload={"url": url, "force_refresh": False},
    )
    if resp.get("code") != 0:
        return None, resp.get("msg") or "fetch submit failed"

    job_id = resp.get("data", {}).get("id")
    if not job_id:
        return None, "missing fetch job id"

    deadline = time.time() + timeout
    while time.time() < deadline:
        job_resp = api_request(api_base, "GET", "/api/scraper/job", params={"id": job_id})
        job = job_resp.get("data") or {}
        st = job.get("status")
        if st == "completed":
            obj = (
                job.get("output", {})
                .get("result", {})
                .get("data", {})
                .get("object")
            )
            if isinstance(obj, dict) and obj.get("id"):
                return obj, None
            return None, "fetch completed without video object"
        if st == "failed":
            return None, job.get("error") or "fetch failed"
        time.sleep(0.8)
    return None, "fetch timed out"


def pick_spec_config(obj: Dict[str, Any], quality: str, existing: str) -> Dict[str, Any]:
    cfg: Dict[str, Any] = {"existing_action": existing}
    if quality == "default":
        return cfg
    if quality == "original":
        cfg["spec"] = "original"
        return cfg
    if quality == "highest":
        media_list = (obj.get("objectDesc") or {}).get("media") or []
        specs = (media_list[0].get("spec") or []) if media_list else []
        if specs:
            best = max(specs, key=lambda s: int(s.get("bitRate") or 0))
            if best.get("fileFormat"):
                cfg["spec"] = best["fileFormat"]
                return cfg
        cfg["spec"] = "original"
        return cfg
    cfg["spec"] = quality
    return cfg


def object_summary(obj: Dict[str, Any], source_url: str = "") -> Dict[str, Any]:
    desc_obj = obj.get("objectDesc") or {}
    media_list = desc_obj.get("media") or []
    media = media_list[0] if media_list else {}
    return {
        "id": str(obj.get("id") or ""),
        "nickname": obj.get("nickname") or (obj.get("contact") or {}).get("nickname") or "",
        "title": (desc_obj.get("description") or "").replace("\n", " ").strip()[:100],
        "duration_sec": int(media.get("videoPlayLen") or 0),
        "original_mb": round(int(media.get("fileSize") or 0) / (1024 * 1024), 1),
        "specs": [s.get("fileFormat") for s in (media.get("spec") or []) if s.get("fileFormat")],
        "source_url": source_url,
    }


def poll_task(api_base: str, task_id: int, timeout: float) -> Tuple[str, Optional[str], str]:
    deadline = time.time() + timeout
    last_err = ""
    file_path: Optional[str] = None
    while time.time() < deadline:
        resp = api_request(api_base, "GET", "/api/v1/download_task/detail", params={"id": str(task_id)})
        data = resp.get("data") or {}
        task = data.get("task", data)
        files = data.get("files") or data.get("resources") or task.get("resources") or []
        if files:
            f0 = files[0]
            file_path = f0.get("local_path") or f0.get("file_path") or f0.get("output_path") or file_path
        st = int(task.get("status") or 0)
        last_err = task.get("error") or task.get("error_message") or ""
        if st in TERMINAL_STATUSES:
            return TERMINAL_STATUSES[st], file_path, last_err
        time.sleep(1.5)
    return "timeout", file_path, last_err or "download polling timed out"


def resolve_downloaded_file(download_dir: Path, hinted_path: Optional[str], title: str) -> Optional[str]:
    if hinted_path:
        p = Path(hinted_path)
        if p.is_file():
            return str(p)
        if p.with_suffix(".mp4").is_file():
            return str(p.with_suffix(".mp4"))
        mp4 = Path(f"{hinted_path}.mp4")
        if mp4.is_file():
            return str(mp4)
    # Fallback: search recent mp4 in download_dir matching title prefix
    prefix = (title or "")[:16]
    if prefix and download_dir.is_dir():
        matches = sorted(
            (p for p in download_dir.glob("*.mp4") if prefix in p.name),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if matches:
            return str(matches[0])
    return hinted_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch download WeChat Channels videos via local API.")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="Downloader API base URL.")
    parser.add_argument("--urls", nargs="*", default=[], help="One or more WeChat Channels URLs.")
    parser.add_argument("--url-file", default="", help="Text/Markdown file containing WeChat Channels URLs.")
    parser.add_argument("--feeds-json", default="", help="Manifest JSON produced by creator.py list.")
    parser.add_argument("--retry-failed", default="", help="Previous download_manifest.json to retry failed items.")
    parser.add_argument("--output-dir", default="", help="Target directory (defaults under ~/Downloads/wx_channels/).")
    parser.add_argument("--quality", default="default", help="default | original | highest | <spec e.g. xWT111>.")
    parser.add_argument("--existing", choices=["skip", "duplicate", "overwrite"], default="skip")
    parser.add_argument("--delay", type=float, default=1.2, help="Delay in seconds between URL fetch requests.")
    parser.add_argument("--timeout", type=float, default=300.0, help="Per-task download timeout in seconds.")
    parser.add_argument("--dry-run", action="store_true", help="Resolve metadata and preview without downloading.")
    parser.add_argument("--json", action="store_true", help="Print final manifest summary as JSON.")
    args = parser.parse_args()

    api_base = args.api_base.rstrip("/")
    items_to_process: List[Tuple[Optional[Dict[str, Any]], str]] = []
    inferred_subdir = dt.datetime.now().strftime("%Y%m%d")

    if args.retry_failed:
        prev = json.loads(Path(args.retry_failed).expanduser().read_text(encoding="utf-8"))
        if not args.output_dir and prev.get("output_dir"):
            args.output_dir = prev["output_dir"]
        for entry in prev.get("results", []):
            if entry.get("status") not in ("completed", "skipped"):
                if entry.get("raw_object"):
                    items_to_process.append((entry["raw_object"], entry.get("source_url", "")))
                elif entry.get("source_url"):
                    items_to_process.append((None, entry["source_url"]))

    if args.feeds_json:
        feed_data = json.loads(Path(args.feeds_json).expanduser().read_text(encoding="utf-8"))
        nick = (feed_data.get("creator") or {}).get("nickname") or ""
        if nick:
            inferred_subdir = sanitize_dirname(nick)
        for obj in feed_data.get("objects") or []:
            items_to_process.append((obj, ""))

    urls = extract_urls(args.urls, args.url_file or None)
    for u in urls:
        items_to_process.append((None, u))

    if not items_to_process:
        print("没有可处理的视频号链接或清单条目。", file=sys.stderr)
        return 1

    output_dir = Path(args.output_dir).expanduser() if args.output_dir else (DEFAULT_ROOT_DIR / inferred_subdir)

    resolved: List[Tuple[Optional[Dict[str, Any]], str, Optional[str]]] = []
    for idx, (obj, src_url) in enumerate(items_to_process):
        if obj is not None:
            resolved.append((obj, src_url, None))
            continue
        if idx > 0 and args.delay > 0:
            time.sleep(args.delay)
        fetched_obj, err = fetch_url_object(api_base, src_url)
        resolved.append((fetched_obj, src_url, err))

    if args.dry_run:
        previews = []
        for obj, src_url, err in resolved:
            if obj is None:
                previews.append({"source_url": src_url, "error": err})
            else:
                previews.append(object_summary(obj, src_url))
        total_orig = round(sum(p.get("original_mb", 0) for p in previews), 1)
        out = {
            "dry_run": True,
            "output_dir": str(output_dir),
            "quality": args.quality,
            "existing": args.existing,
            "count": len(previews),
            "total_original_mb": total_orig,
            "items": previews,
        }
        if args.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            print(f"[DRY RUN] 目标目录: {output_dir} | 画质: {args.quality} | 条数: {len(previews)} | 原画合计约 {total_orig} MB")
            for i, p in enumerate(previews, 1):
                if p.get("error"):
                    print(f"{i:2d}. [解析失败] {p['source_url']} -> {p['error']}")
                else:
                    print(f"{i:2d}. [{p['nickname']}] ({p['duration_sec']}s, 原画 {p['original_mb']}MB) {p['title']}")
        return 0

    output_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, Any]] = []
    pending_tasks: List[Tuple[int, Dict[str, Any], Optional[str]]] = []

    for obj, src_url, err in resolved:
        if obj is None:
            results.append({
                "source_url": src_url,
                "status": "failed",
                "error": err,
            })
            continue

        meta = object_summary(obj, src_url)
        cfg = pick_spec_config(obj, args.quality, args.existing)
        create_payload = {
            "objects": [{
                "platform": "wxchannels",
                "content": obj,
                "build_from_fetch": True,
                "download_dir": str(output_dir),
                "auto_start": True,
                "config": cfg,
            }]
        }
        cresp = api_request(api_base, "POST", "/api/v1/download_task/create", payload=create_payload)
        tasks = cresp.get("data", {}).get("tasks") or []
        t0 = tasks[0] if tasks else {}
        tcode = t0.get("code")
        tmsg = t0.get("msg", "")
        tdata = t0.get("data") or {}
        tid = tdata.get("id")
        hinted_path = None
        if tdata.get("resources"):
            hinted_path = tdata["resources"][0].get("file_path")

        if tdata.get("skipped") or tdata.get("action") == "skip" or "已存在" in tmsg or "skipped" in tmsg.lower():
            results.append({
                **meta,
                "existing_task_id": tdata.get("existing_task_id") or tid,
                "spec": cfg.get("spec", "default"),
                "status": "skipped",
                "message": tmsg or "Skipped existing download task",
            })
        elif tcode == 0 and tid:
            entry = {**meta, "task_id": tid, "spec": cfg.get("spec", "default"), "status": "queued"}
            results.append(entry)
            pending_tasks.append((int(tid), entry, hinted_path))
        else:
            results.append({
                **meta,
                "spec": cfg.get("spec", "default"),
                "status": "failed",
                "error": tmsg or json.dumps(cresp, ensure_ascii=False),
                "raw_object": obj,
            })

    for tid, entry, hinted_path in pending_tasks:
        st, polled_path, err = poll_task(api_base, tid, args.timeout)
        entry["status"] = st
        if err:
            entry["error"] = err
        final_path = resolve_downloaded_file(output_dir, polled_path or hinted_path, entry.get("title", ""))
        if final_path:
            entry["file_path"] = final_path
            p = Path(final_path)
            if p.is_file():
                entry["size_mb"] = round(p.stat().st_size / (1024 * 1024), 2)

    counts = {
        "completed": sum(1 for r in results if r.get("status") == "completed"),
        "skipped": sum(1 for r in results if r.get("status") == "skipped"),
        "failed": sum(1 for r in results if r.get("status") not in ("completed", "skipped")),
    }
    manifest = {
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "output_dir": str(output_dir),
        "quality": args.quality,
        "existing": args.existing,
        "counts": counts,
        "results": results,
    }
    manifest_path = output_dir / "download_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "output_dir": str(output_dir),
        "manifest_path": str(manifest_path),
        "counts": counts,
        "results": [{k: v for k, v in r.items() if k != "raw_object"} for r in results],
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"批量下载完成 -> {output_dir}")
        print(f"成功: {counts['completed']} | 跳过: {counts['skipped']} | 失败: {counts['failed']}")
        for idx, r in enumerate(summary["results"], 1):
            st = r.get("status")
            size_info = f" ({r['size_mb']} MB)" if r.get("size_mb") is not None else ""
            tail = r.get("file_path") or r.get("error") or r.get("message") or ""
            print(f"{idx:2d}. [{st}]{size_info} {r.get('title') or r.get('source_url')} -> {tail}")
        print(f"清单文件: {manifest_path}")

    return 0 if counts["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
