#!/usr/bin/env python3
"""Preflight environment checker for weflow-cli and local WeChat sns.db readiness."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def find_weflow_bin() -> Optional[str]:
    env_bin = os.environ.get("WEFLOW_CLI_BIN")
    if env_bin and Path(env_bin).expanduser().is_file():
        return str(Path(env_bin).expanduser())
    found = shutil.which("weflow-cli")
    if found:
        return found
    for cand in [
        Path.home() / ".hermes" / "node" / "bin" / "weflow-cli",
        Path("/opt/homebrew/bin/weflow-cli"),
        Path("/usr/local/bin/weflow-cli"),
        Path.home() / ".npm-global" / "bin" / "weflow-cli",
    ]:
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
    return None


def run_weflow_json(bin_path: str, args: List[str], timeout: float = 30.0) -> Tuple[int, Optional[Dict[str, Any]], str]:
    proc = subprocess.run(
        [bin_path, *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        env={**os.environ, "NODE_NO_WARNINGS": "1"},
    )
    raw = (proc.stdout or "").strip()
    parsed: Optional[Dict[str, Any]] = None
    if raw:
        # Extract JSON block even if leading non-JSON lines exist
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(raw[start : end + 1])
            except json.JSONDecodeError:
                parsed = None
    return proc.returncode, parsed, (proc.stderr or "").strip()


def scan_local_sns_dbs() -> List[Dict[str, Any]]:
    roots = [
        Path.home() / "Library" / "Containers" / "com.tencent.xinWeChat" / "Data" / "Documents" / "xwechat_files",
        Path.home() / "Library" / "Containers" / "com.tencent.WeChat" / "Data" / "Documents" / "xwechat_files",
    ]
    found: List[Dict[str, Any]] = []
    for root in roots:
        if not root.is_dir():
            continue
        for db in root.glob("*/db_storage/sns/sns.db"):
            try:
                st = db.stat()
                wal = db.with_name("sns.db-wal")
                wal_mb = round(wal.stat().st_size / (1024 * 1024), 2) if wal.is_file() else 0.0
                found.append({
                    "account_dir": db.parents[2].name,
                    "size_mb": round(st.st_size / (1024 * 1024), 2),
                    "wal_mb": wal_mb,
                    "updated_at": dt.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                })
            except OSError:
                pass
    found.sort(key=lambda x: x["size_mb"], reverse=True)
    return found


def check_sip_status() -> str:
    if platform.system() != "Darwin":
        return "n/a"
    try:
        out = subprocess.run(["csrutil", "status"], capture_output=True, text=True, timeout=5).stdout.strip()
        if "enabled" in out.lower():
            return "enabled"
        if "disabled" in out.lower():
            return "disabled"
        return out or "unknown"
    except Exception:
        return "unknown"


def run_preflight() -> Tuple[int, Dict[str, Any]]:
    bin_path = find_weflow_bin()
    report: Dict[str, Any] = {
        "platform": platform.system().lower(),
        "sip_status": check_sip_status(),
        "weflow_bin": bin_path,
        "installed": bool(bin_path),
        "dependencies_ok": False,
        "initialized": False,
        "moments_ready": False,
        "wechat_version": "",
        "local_sns_dbs": scan_local_sns_dbs(),
        "sns_stats": None,
        "next_steps": [],
        "ready": False,
    }

    if not bin_path:
        report["next_steps"] = [
            "npm install -g weflow-cli",
            "weflow-cli setup",
        ]
        return 3, report

    _, chk, err = run_weflow_json(bin_path, ["check", "--json"])
    if not chk:
        report["error"] = err or "无法解析 weflow-cli check --json 输出"
        return 3, report

    req_deps = chk.get("dependencies", {}).get("required") or {}
    deps_ok = bool(req_deps) and all(bool(v) for v in req_deps.values())
    cfg = chk.get("configuration") or {}
    wc = chk.get("wechatClient") or {}

    report["dependencies"] = req_deps
    report["dependencies_ok"] = deps_ok
    report["initialized"] = bool(cfg.get("initialized"))
    report["moments_ready"] = bool(cfg.get("momentsDatabase"))
    report["wechat_version"] = wc.get("version") or ""
    report["wechat_running"] = bool(wc.get("running"))
    report["next_steps"] = chk.get("nextSteps") or []

    if not deps_ok:
        report["next_steps"] = ["weflow-cli setup"]
        return 3, report

    if not report["initialized"] or not report["moments_ready"]:
        return 2, report

    # Confirm sns stats works cleanly
    rc, stats, _ = run_weflow_json(bin_path, ["sns", "stats", "--json"])
    if rc == 0 and stats and stats.get("success"):
        report["sns_stats"] = stats.get("stats")
        report["ready"] = True
        return 0, report

    report["sns_error"] = (stats or {}).get("error") or "sns stats 查询失败，请检查 sns.db 密钥或在微信刷新朋友圈"
    return 2, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Preflight check for weflow-cli Moments export & analysis.")
    parser.add_argument("--json", action="store_true", help="Output JSON.")
    args = parser.parse_args()

    code, report = run_preflight()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"weflow-cli:   {report['weflow_bin'] or 'NOT INSTALLED'}")
        print(f"Deps OK:      {report['dependencies_ok']} | SIP: {report['sip_status']}")
        print(f"WeChat:       {report.get('wechat_version') or 'unknown'} (running={report.get('wechat_running')})")
        print(f"Initialized:  {report['initialized']} | momentsDatabase: {report['moments_ready']}")
        if report["local_sns_dbs"]:
            top = report["local_sns_dbs"][0]
            print(f"Local sns.db: {top['account_dir']} ({top['size_mb']} MB + WAL {top['wal_mb']} MB, updated {top['updated_at']})")
        if report.get("sns_stats"):
            st = report["sns_stats"]
            print(f"SNS cached:   totalPosts={st.get('totalPosts')}, totalFriends={st.get('totalFriends')}")
        if report["next_steps"]:
            print("Next steps:")
            for step in report["next_steps"]:
                print(f"  - {step}")
    return code


if __name__ == "__main__":
    sys.exit(main())
