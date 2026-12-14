#!/usr/bin/env python3
"""Preflight check, macOS WeChat 4.x tail-first credential scan/verification, and __biz discovery."""
from __future__ import annotations

import argparse
import html as html_lib
import json
import logging
import os
import platform
import re
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_WECHATDOWN_DIR = Path(os.environ.get("WECHATDOWN_DIR", "~/.local/share/WeChatDown")).expanduser()
BIZ_CACHE_FILE = DEFAULT_WECHATDOWN_DIR / "biz_cache.json"
MAC_WECHAT_APP_DATA = Path.home() / "Library" / "Containers" / "com.tencent.xinWeChat" / "Data" / "Documents" / "app_data"
BIZ_BYTES_RE = re.compile(rb"__biz=([A-Za-z0-9+/=%_-]{8,64})")
PAIR_RE = re.compile(r"(?:^|[?&;])(uin|key|pass_ticket)=([^&;\"'<>\s\\\x00-\x1f]{4,512})")
MP_URL_CHUNK_RE = re.compile(r"mp\.weixin\.qq\.com[^\x00\r\n\"'<> ]{10,2000}")


def ensure_venv_python() -> None:
    """Re-exec with WeChatDown's Python 3.10+ venv when available and not already active."""
    venv_py = DEFAULT_WECHATDOWN_DIR / ".venv" / "bin" / "python"
    if venv_py.is_file() and os.path.realpath(sys.executable) != os.path.realpath(str(venv_py)):
        os.execv(str(venv_py), [str(venv_py), *sys.argv])


def configure_scan_env() -> str:
    """Ensure macOS WeChat 4.x radium path is included in WECHAT_DL_SCAN_DIRS."""
    existing = [p for p in os.environ.get("WECHAT_DL_SCAN_DIRS", "").split(os.pathsep) if p.strip()]
    if platform.system() == "Darwin" and MAC_WECHAT_APP_DATA.is_dir():
        s = str(MAC_WECHAT_APP_DATA)
        if s not in existing:
            existing.insert(0, s)
    joined = os.pathsep.join(existing)
    if joined:
        os.environ["WECHAT_DL_SCAN_DIRS"] = joined
    return joined


def load_biz_cache() -> Dict[str, Dict[str, str]]:
    if BIZ_CACHE_FILE.is_file():
        try:
            data = json.loads(BIZ_CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_biz_cache(cache: Dict[str, Dict[str, str]]) -> None:
    BIZ_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    BIZ_CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def _iter_profile_hot_files() -> List[Path]:
    """Return hot WeChat 4.x Chromium profile files sorted newest-mtime first (supports macOS Simple Cache)."""
    radium_profiles = MAC_WECHAT_APP_DATA / "radium" / "web" / "profiles"
    if not radium_profiles.is_dir():
        return []
    targets: List[Tuple[float, Path]] = []
    for prof in radium_profiles.iterdir():
        if not prof.is_dir():
            continue
        for name in ("Favicons", "Visited Links", "Top Sites", "History", "History-journal"):
            p = prof / name
            if p.is_file():
                try:
                    targets.append((p.stat().st_mtime, p))
                except OSError:
                    pass
        cache_dir = prof / "Cache" / "Cache_Data"
        if cache_dir.is_dir():
            cache_files: List[Tuple[float, Path]] = []
            for f in cache_dir.iterdir():
                if not f.is_file():
                    continue
                if f.name.startswith("data_") or f.name.endswith("_0"):
                    try:
                        st = f.stat()
                        if st.st_size <= 8 * 1024 * 1024:
                            cache_files.append((st.st_mtime, f))
                    except OSError:
                        pass
            cache_files.sort(reverse=True)
            targets.extend(cache_files[:30])
    targets.sort(reverse=True)
    return [p for _, p in targets]


def scan_recent_biz_from_radium(max_items: int = 15) -> List[Tuple[str, float, int]]:
    """Return [(biz, latest_mtime, hits)] from local macOS WeChat 4.x radium profiles."""
    stats: Dict[str, Tuple[float, int]] = {}
    for fpath in _iter_profile_hot_files():
        try:
            mtime = fpath.stat().st_mtime
            size = fpath.stat().st_size
            with fpath.open("rb") as fh:
                if size <= 4 * 1024 * 1024:
                    raw = fh.read()
                else:
                    head = fh.read(2 * 1024 * 1024)
                    fh.seek(max(0, size - 2 * 1024 * 1024))
                    raw = head + fh.read(2 * 1024 * 1024)
        except OSError:
            continue
        for m in BIZ_BYTES_RE.findall(raw):
            biz = urllib.parse.unquote(m.decode("ascii", "ignore")).strip()
            if len(biz) < 10 or not biz.endswith("="):
                continue
            prev_mt, prev_cnt = stats.get(biz, (0.0, 0))
            stats[biz] = (max(prev_mt, mtime), prev_cnt + 1)

    ranked = [(biz, mt, cnt) for biz, (mt, cnt) in stats.items()]
    ranked.sort(key=lambda x: (x[1], x[2]), reverse=True)
    return ranked[:max_items]


def scan_macos_tail_first_credentials(max_candidates: int = 30) -> List[Any]:
    """Scan macOS WeChat 4.x Favicons & Simple Cache in reverse byte order so newly appended keys come FIRST."""
    from backend.app.config import Credentials

    cands: List[Any] = []
    seen_keys = set()
    for fpath in _iter_profile_hot_files():
        try:
            size = fpath.stat().st_size
            with fpath.open("rb") as fh:
                if size <= 8 * 1024 * 1024:
                    raw = fh.read()
                else:
                    fh.seek(max(0, size - 8 * 1024 * 1024))
                    raw = fh.read()
        except OSError:
            continue
        if b"mp.weixin.qq.com" not in raw:
            continue
        text = raw.decode("latin-1", errors="ignore")
        matches = list(MP_URL_CHUNK_RE.finditer(text))
        for m in reversed(matches):
            vals = dict(PAIR_RE.findall(m.group(0)))
            uin = urllib.parse.unquote(vals.get("uin", ""))
            key = urllib.parse.unquote(vals.get("key", ""))
            pt = urllib.parse.unquote(vals.get("pass_ticket", ""))
            if uin and key and key not in seen_keys:
                seen_keys.add(key)
                cands.append(Credentials(uin=uin, key=key, pass_ticket=pt, source=fpath.name))
                if len(cands) >= max_candidates:
                    return cands
    return cands


def find_live_credential(verify_biz: str, max_verify: int = 16) -> Optional[Any]:
    """Find and verify a live WeChat session credential (tail-first on macOS, fallback to WeChatDown scanner)."""
    from backend.app.client import WeChatClient
    from backend.app.config import LOG as WCD_LOG
    from backend.app.credentials import load_manual, scan_credentials

    WCD_LOG.setLevel(logging.CRITICAL)

    manual = load_manual()
    if manual and manual.complete():
        if not verify_biz or WeChatClient(manual, timeout=10).verify(verify_biz):
            return manual

    if platform.system() == "Darwin" and verify_biz:
        for cand in scan_macos_tail_first_credentials(max_candidates=max_verify):
            if WeChatClient(cand, timeout=8).verify(verify_biz):
                return cand

    if verify_biz:
        return scan_credentials(
            verifier=lambda c: WeChatClient(c, timeout=8).verify(verify_biz),
            attempts=1,
            max_verify=max_verify,
        )
    return None


def probe_biz_nickname(client: Any, biz: str) -> Optional[str]:
    """Fetch profile_ext home HTML or first getmsg article to resolve an account's nickname."""
    try:
        params = client._params(action="home", __biz=biz, scene=124)
        resp = client.session.get("https://mp.weixin.qq.com/mp/profile_ext", params=params, timeout=12)
        m = re.search(r'var\s+nickname\s*=\s*["\']([^"\']+)["\']', resp.text)
        if m:
            return html_lib.unescape(m.group(1)).strip()
    except Exception:
        pass
    try:
        articles, _, _ = client.fetch_page(biz, 0)
        if articles and articles[0].url:
            html_text, soup = client.fetch_article(articles[0].url)
            el = soup.select_one("#js_name")
            if el and el.get_text(strip=True):
                return el.get_text(strip=True)
            m = re.search(r'var\s+nickname\s*=\s*htmlDecode\("([^"]+)"\)', html_text)
            if m:
                return html_lib.unescape(m.group(1)).strip()
    except Exception:
        pass
    return None


def resolve_live_cred_and_biz(
    target_name: str = "",
    target_biz: str = "",
    target_url: str = "",
    max_verify: int = 16,
    probe_recent_limit: int = 6,
) -> Tuple[int, Dict[str, Any], Optional[Any]]:
    report: Dict[str, Any] = {
        "wechatdown_dir": str(DEFAULT_WECHATDOWN_DIR),
        "installed": False,
        "python": sys.version.split()[0],
        "scan_dirs": configure_scan_env(),
        "credential": {"found": False, "live": False},
        "resolved_biz": "",
        "resolved_nickname": "",
        "recent_biz_candidates": [],
        "ready": False,
        "next_action": "",
    }

    if not (DEFAULT_WECHATDOWN_DIR / "backend" / "app" / "cli.py").is_file():
        report["next_action"] = "未安装 WeChatDown，请克隆 jiantiankeji/WeChatDown 至 ~/.local/share/WeChatDown 并配置 Python 3.10+ 虚拟环境。"
        return 3, report, None

    if str(DEFAULT_WECHATDOWN_DIR) not in sys.path:
        sys.path.insert(0, str(DEFAULT_WECHATDOWN_DIR))

    try:
        from backend.app.client import WeChatClient
        from backend.app.config import Credentials, LOG as WCD_LOG
        from backend.app.parser import extract_biz
        WCD_LOG.setLevel(logging.CRITICAL)
        report["installed"] = True
    except Exception as exc:
        report["next_action"] = f"WeChatDown 依赖缺失或导入失败：{exc}"
        return 3, report, None

    cache = load_biz_cache()
    biz = (target_biz or "").strip()

    if not biz and target_url:
        biz = extract_biz(target_url) or ""
        if not biz:
            try:
                tmp_cli = WeChatClient(Credentials(), timeout=15)
                resp = tmp_cli.session.get(target_url, timeout=15, allow_redirects=True)
                biz = extract_biz(resp.text) or extract_biz(resp.url) or ""
                m_nick = re.search(r'var\s+nickname\s*=\s*htmlDecode\("([^"]+)"\)', resp.text)
                if m_nick:
                    report["resolved_nickname"] = html_lib.unescape(m_nick.group(1)).strip()
            except Exception as exc:
                report["url_resolve_error"] = str(exc)

    if not biz and target_name:
        for cached_biz, meta in cache.items():
            if meta.get("nickname", "").strip() == target_name.strip():
                biz = cached_biz
                report["resolved_nickname"] = meta.get("nickname", "")
                break

    if biz:
        report["resolved_biz"] = biz
        if report["resolved_nickname"]:
            cache[biz] = {"nickname": report["resolved_nickname"]}
            save_biz_cache(cache)

    recent_biz = scan_recent_biz_from_radium(max_items=12)
    report["recent_biz_candidates"] = [{"biz": b, "hits": cnt} for b, _, cnt in recent_biz[:8]]

    verify_biz = biz or (recent_biz[0][0] if recent_biz else "")
    live_cred = find_live_credential(verify_biz, max_verify=max_verify) if verify_biz else None

    if live_cred is None or not live_cred.complete():
        report["credential"] = {"found": bool(recent_biz), "live": False}
        report["next_action"] = (
            "本机微信凭据已过期（no session）或未扫描到。请在电脑微信中打开目标公众号的「全部消息」或任意一篇文章，然后重试。"
        )
        return 2, report, None

    report["credential"] = {
        "found": True,
        "live": True,
        "redacted": live_cred.redacted(),
    }

    cli = WeChatClient(live_cred, timeout=15)

    if not biz and target_name and recent_biz:
        probed: List[Dict[str, str]] = []
        for cand_biz, _, _ in recent_biz[:probe_recent_limit]:
            nick = cache.get(cand_biz, {}).get("nickname") or probe_biz_nickname(cli, cand_biz) or ""
            if nick:
                cache[cand_biz] = {"nickname": nick}
                probed.append({"biz": cand_biz, "nickname": nick})
                if nick.strip() == target_name.strip() or target_name.strip() in nick:
                    biz = cand_biz
                    report["resolved_nickname"] = nick
                    break
        save_biz_cache(cache)
        report["probed_accounts"] = probed

    if biz:
        report["resolved_biz"] = biz
        if not report["resolved_nickname"]:
            nick = cache.get(biz, {}).get("nickname") or probe_biz_nickname(cli, biz) or ""
            if nick:
                report["resolved_nickname"] = nick
                cache[biz] = {"nickname": nick}
                save_biz_cache(cache)
        report["ready"] = True
        report["next_action"] = f"环境与活凭据就绪，已锁定公众号「{report['resolved_nickname'] or biz}」（__biz={biz}）。"
        return 0, report, live_cred

    if target_name:
        report["next_action"] = (
            f"已拿到有效微信凭据，但在最近打开的公众号缓存中未找到「{target_name}」。请在电脑微信中打开「{target_name}」的任意文章或提供一条文章链接。"
        )
        return 2, report, live_cred

    report["ready"] = True
    report["next_action"] = "环境与活凭据就绪，可传入 --url / --biz / --name 执行下载或分析。"
    return 0, report, live_cred


def main() -> int:
    ensure_venv_python()
    parser = argparse.ArgumentParser(description="Preflight check and credential verification for WeChatDown.")
    parser.add_argument("--name", default="", help="Optional Official Account name to resolve __biz.")
    parser.add_argument("--biz", default="", help="Optional Official Account __biz.")
    parser.add_argument("--url", default="", help="Optional article or profile URL to extract __biz.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON.")
    args = parser.parse_args()

    code, report, _ = resolve_live_cred_and_biz(
        target_name=args.name,
        target_biz=args.biz,
        target_url=args.url,
    )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"WeChatDown: {'OK' if report['installed'] else 'MISSING'} ({report['wechatdown_dir']}, Python {report['python']})")
        print(f"Credential: {'LIVE' if report['credential'].get('live') else 'EXPIRED/NONE'} ({report['credential'].get('redacted', '-')})")
        if report["resolved_biz"]:
            print(f"Account:    {report['resolved_nickname'] or '-'} (__biz={report['resolved_biz']})")
        print(f"Next:       {report['next_action']}")
    return code


if __name__ == "__main__":
    sys.exit(main())
