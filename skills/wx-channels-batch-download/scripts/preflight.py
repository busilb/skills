#!/usr/bin/env python3
"""Preflight environment checker and optional Karing routing toggle for wx_video_download."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_API_BASE = os.environ.get("WX_VIDEO_API_BASE", "http://127.0.0.1:2022").rstrip("/")
KARING_DIR = Path.home() / "Library" / "Group Containers" / "group.com.nebula.karing"
RULE_NAME = "微信视频号-下载器代理"
NODE_TAG = "wx_video_download"
INTERCEPT_DOMAINS = ["channels.weixin.qq.com", "res.wx.qq.com"]
PROXY_PORT = 2023


def http_get_json(url: str, timeout: float = 5.0) -> Tuple[bool, Any, Optional[str]]:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return True, json.loads(raw), None
    except urllib.error.URLError as exc:
        return False, None, str(exc)
    except Exception as exc:
        return False, None, str(exc)


def find_downloader_binary() -> Optional[str]:
    candidates: List[Path] = []
    env_bin = os.environ.get("WX_VIDEO_DOWNLOAD_BIN")
    if env_bin:
        candidates.append(Path(env_bin).expanduser())
    candidates.extend([
        Path.home() / ".local" / "share" / "wx_video_download" / "wx_video_download",
        Path.home() / "Applications" / "wx_video_download" / "wx_video_download",
    ])
    which_bin = shutil.which("wx_video_download")
    if which_bin:
        candidates.append(Path(which_bin))
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    return None


def karing_available() -> bool:
    return (
        platform.system() == "Darwin"
        and (KARING_DIR / "karing_subscribe.json").is_file()
        and (KARING_DIR / "karing_routing_group.json").is_file()
        and (KARING_DIR / "karing_subscribe_use.json").is_file()
    )


def get_karing_proxy_status() -> Dict[str, Any]:
    if not karing_available():
        return {"installed": False, "mode": "unavailable"}
    try:
        use = json.loads((KARING_DIR / "karing_subscribe_use.json").read_text(encoding="utf-8"))
        for item in use.get("diversion_group", []):
            if item.get("diversion_name") == RULE_NAME:
                target = item.get("server_name", "")
                mode = "proxy" if target == NODE_TAG else "direct"
                return {"installed": True, "rule_exists": True, "target": target, "mode": mode}
        return {"installed": True, "rule_exists": False, "target": "", "mode": "not_configured"}
    except Exception as exc:
        return {"installed": True, "mode": "error", "error": str(exc)}


def set_karing_proxy_mode(mode: str) -> Dict[str, Any]:
    if not karing_available():
        return {"ok": False, "error": "Karing config directory not found on this machine."}
    if mode not in ("on", "off"):
        return {"ok": False, "error": f"Unsupported mode: {mode}"}

    # Quit Karing GUI cleanly so in-memory state doesn't overwrite our edits on exit
    subprocess.run(
        ["osascript", "-e", 'quit app "Karing"'],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    time.sleep(1.5)

    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = KARING_DIR / "backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    files = [
        "karing_subscribe.json",
        "karing_routing_group.json",
        "karing_subscribe_use.json",
    ]
    for fn in files:
        shutil.copy2(KARING_DIR / fn, backup_dir / f"{fn}.bak-{ts}")

    # 1. Ensure custom HTTP outbound exists in karing_subscribe.json
    sub_path = KARING_DIR / "karing_subscribe.json"
    sub = json.loads(sub_path.read_text(encoding="utf-8"))
    custom_sub = next((x for x in sub.get("items", []) if x.get("groupid") == "custom"), None)
    if custom_sub is None:
        return {"ok": False, "error": "Karing custom subscription group not found."}
    servers = [s for s in custom_sub.get("servers", []) if s.get("tag") != NODE_TAG]
    servers.append({
        "groupid": "custom",
        "attach": "",
        "latency": "",
        "outlet_ip": "",
        "outlet_region": "",
        "server": "127.0.0.1",
        "server_port": PROXY_PORT,
        "tag": NODE_TAG,
        "type": "http",
    })
    custom_sub["servers"] = servers
    sub_path.write_text(json.dumps(sub, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Ensure dedicated routing group exists in karing_routing_group.json
    rg_path = KARING_DIR / "karing_routing_group.json"
    rg = json.loads(rg_path.read_text(encoding="utf-8"))
    custom_rg = next((x for x in rg.get("items", []) if x.get("groupid") == "custom"), None)
    if custom_rg is None:
        return {"ok": False, "error": "Karing custom routing group not found."}
    groups = [g for g in custom_rg.get("groups", []) if g.get("name") != RULE_NAME]
    groups.insert(0, {
        "groupid": "custom",
        "name": RULE_NAME,
        "type": "",
        "or": True,
        "domain": INTERCEPT_DOMAINS,
    })
    custom_rg["groups"] = groups
    rg_path.write_text(json.dumps(rg, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. Bind rule to wx_video_download (on) or direct_out (off)
    use_path = KARING_DIR / "karing_subscribe_use.json"
    use = json.loads(use_path.read_text(encoding="utf-8"))
    dg = [d for d in use.get("diversion_group", []) if d.get("diversion_name") != RULE_NAME]
    dg.insert(0, {
        "diversion_groupid": "custom",
        "diversion_name": RULE_NAME,
        "server_groupid": "custom" if mode == "on" else "direct",
        "server_name": NODE_TAG if mode == "on" else "direct_out",
        "dns_servers": [],
    })
    use["diversion_group"] = dg
    use_path.write_text(json.dumps(use, ensure_ascii=False, indent=2), encoding="utf-8")

    # Relaunch Karing and trigger background reconnect to regenerate service_core.json
    subprocess.run(["open", "-a", "Karing"], check=False)
    time.sleep(3.0)
    subprocess.run(["open", "karing://reconnect?background=true"], check=False)
    time.sleep(3.0)

    return {
        "ok": True,
        "mode": "proxy" if mode == "on" else "direct",
        "backup_timestamp": ts,
        "status": get_karing_proxy_status(),
    }


def check_environment(api_base: str) -> Tuple[int, Dict[str, Any]]:
    report: Dict[str, Any] = {
        "api_base": api_base,
        "binary_path": find_downloader_binary(),
        "karing": get_karing_proxy_status(),
        "service": {"running": False},
        "certificate": {"trusted": False},
        "wxchannels": {"page_available": False, "sph_available": False, "reason": ""},
        "ready": False,
        "next_action": "",
    }

    ok, status_resp, err = http_get_json(f"{api_base}/api/status")
    if not ok or not isinstance(status_resp, dict) or status_resp.get("code") != 0:
        report["service"] = {"running": False, "error": err or str(status_resp)}
        report["next_action"] = "请先启动本机 wx_video_download（macOS 首次运行需 sudo ./wx_video_download 安装证书）。"
        return 3, report

    sdata = status_resp.get("data", {})
    api_ok = bool(sdata.get("api", {}).get("listening"))
    proxy_ok = bool(sdata.get("proxy", {}).get("listening"))
    report["service"] = {
        "running": api_ok and proxy_ok,
        "version": sdata.get("version"),
        "api_addr": sdata.get("api", {}).get("addr"),
        "proxy_addr": sdata.get("proxy", {}).get("addr"),
        "api_listening": api_ok,
        "proxy_listening": proxy_ok,
    }
    if not (api_ok and proxy_ok):
        report["next_action"] = "wx_video_download 的 API 或代理端口未正常监听，请检查终端日志或端口占用。"
        return 3, report

    cert_ok, cert_resp, _ = http_get_json(f"{api_base}/api/proxy/certificate/status")
    if cert_ok and isinstance(cert_resp, dict) and cert_resp.get("code") == 0:
        cdata = cert_resp.get("data", {})
        active = next((c for c in cdata.get("all_certificates", []) if c.get("is_active")), None)
        if active:
            report["certificate"] = {
                "name": active.get("name"),
                "trusted": bool(active.get("trusted")),
                "is_legacy": bool(active.get("is_legacy")),
                "warnings": active.get("risk_warnings") or [],
            }

    plat_ok, plat_resp, plat_err = http_get_json(f"{api_base}/api/scraper/platform/status")
    if plat_ok and isinstance(plat_resp, dict) and plat_resp.get("code") == 0:
        statuses = plat_resp.get("data", {}).get("statuses", [])
        page_item = next((x for x in statuses if x.get("key") == "wxchannels:page"), {})
        sph_item = next((x for x in statuses if x.get("key") == "wxchannels:sph"), {})
        page_avail = bool(page_item.get("available"))
        sph_avail = bool(sph_item.get("available"))
        report["wxchannels"] = {
            "page_available": page_avail,
            "sph_available": sph_avail,
            "page_reason": page_item.get("reason", ""),
            "sph_reason": sph_item.get("reason", ""),
        }
        if page_avail or sph_avail:
            report["ready"] = True
            report["next_action"] = "环境就绪，可直接检索博主或批量下载链接。"
            return 0, report
        report["next_action"] = "请在电脑微信左侧点击打开「视频号」页面（若已打开请关闭后重开），建立连接后再试。"
        return 2, report

    report["wxchannels"]["reason"] = plat_err or "无法读取平台状态"
    report["next_action"] = "无法获取 wxchannels 平台状态，请检查本地 API 服务。"
    return 2, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Preflight check and Karing toggle for wx_video_download.")
    parser.add_argument("--api-base", default=DEFAULT_API_BASE, help="Downloader API base URL.")
    parser.add_argument(
        "--karing-proxy",
        choices=["status", "on", "off"],
        default=None,
        help="Check or switch Karing's dedicated WeChat Channels proxy rule.",
    )
    parser.add_argument("--json", action="store_true", help="Output JSON.")
    args = parser.parse_args()

    if args.karing_proxy == "status":
        res = get_karing_proxy_status()
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else f"Karing rule status: {res}")
        return 0

    if args.karing_proxy in ("on", "off"):
        res = set_karing_proxy_mode(args.karing_proxy)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            if res.get("ok"):
                print(f"Karing 规则「{RULE_NAME}」已切换为: {res['mode']}（备份时间戳: {res['backup_timestamp']}）")
            else:
                print(f"切换失败: {res.get('error')}", file=sys.stderr)
        return 0 if res.get("ok") else 1

    code, report = check_environment(args.api_base.rstrip("/"))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        svc = report["service"]
        wx = report["wxchannels"]
        kr = report["karing"]
        print(f"Downloader API: {'RUNNING' if svc.get('running') else 'STOPPED'} ({report['api_base']}, ver={svc.get('version')})")
        print(f"Binary pinned:  {report['binary_path'] or 'not found in standard paths'}")
        print(f"Certificate:    {report['certificate'].get('name', 'unknown')} (trusted={report['certificate'].get('trusted')})")
        print(f"Karing rule:    {kr.get('mode')} (target={kr.get('target', '-')})")
        print(f"wxchannels:     page={wx.get('page_available')}, sph={wx.get('sph_available')}")
        print(f"Next action:    {report['next_action']}")
    return code


if __name__ == "__main__":
    sys.exit(main())
