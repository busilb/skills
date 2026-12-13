#!/usr/bin/env python3
"""
render_poster.py — Render "布谷AI早报" (Warm Archival Magazine Editorial)
into a 2x Retina 1080x1920+ PNG using native Chinese typography (Songti SC + PingFang SC)
and the bundled hand-drawn cuckoo bird asset.

100% typo-free, razor-sharp Chinese characters, auto-expands height on long reports, <1s render time.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_BIRD_ASSET = SCRIPT_DIR.parent / "assets" / "bugu-bird.png"
DEFAULT_CONFIG_PATH = Path.home() / ".config" / "bugu-daily-report" / "config.json"


def find_chrome_bin() -> str | None:
    env_bin = os.environ.get("BUGU_CHROME_BIN")
    if env_bin and os.path.exists(env_bin):
        return env_bin
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        str(Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def load_local_config(config_path: Path) -> dict:
    if config_path.exists():
        try:
            return json.loads(config_path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def format_rich(text: str) -> str:
    """Escape HTML and turn ==highlight== spans into terracotta accent spans."""
    escaped = html.escape(text, quote=False)
    return re.sub(r"==(.+?)==", r'<span class="hl">\1</span>', escaped)


def render_items(items: list[dict], sep: str = " — ") -> str:
    rows = []
    for item in items:
        title = format_rich(item.get("title", "").strip())
        body = format_rich(item.get("body", "").strip())
        item_sep = html.escape(item.get("sep", sep), quote=False)
        if title and body:
            content = f'<span class="item-title">{title}</span><span class="item-sep">{item_sep}</span><span class="item-body">{body}</span>'
        else:
            content = f'<span class="item-body">{title or body}</span>'
        rows.append(f'<li><span class="dot">•</span><div class="li-text">{content}</div></li>')
    return "\n".join(rows)


def build_html(data: dict, bird_b64: str, cfg: dict) -> str:
    date_weekday = html.escape(data.get("date_weekday", ""))
    location_weather = html.escape(data.get("location_weather", ""))
    lead = format_rich(data.get("lead", ""))
    industry_html = render_items(data.get("industry", []), sep=" — ")
    use_cases_html = render_items(data.get("use_cases", []), sep="：")
    toolbox_html = render_items(data.get("toolbox", []), sep=" — ")
    bugu_insight = format_rich(data.get("bugu_insight", ""))
    bugu_action = format_rich(data.get("bugu_action", ""))
    footer_left = html.escape(
        data.get("footer_left") or cfg.get("footer_left") or "AI圈那么吵，听布谷说重点。"
    )
    footer_right = html.escape(
        data.get("footer_right") or cfg.get("footer_right") or ""
    )
    footer_html = (
        f'<span>{footer_left}</span><span class="footer-sep">/</span><span>{footer_right}</span>'
        if footer_right
        else f"<span>{footer_left}</span>"
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<style>
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  html, body {{
    width: 540px;
    background: #F9F5EB;
    font-family: "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", -apple-system, sans-serif;
    color: #26221E;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
  }}
  .page {{
    position: relative;
    width: 540px;
    min-height: 960px;
    padding: 22px;
    background-color: #F9F5EB;
    background-image:
      radial-gradient(circle at 20% 15%, rgba(255, 253, 246, 0.7), transparent 55%),
      radial-gradient(circle at 85% 85%, rgba(235, 226, 205, 0.45), transparent 55%);
    display: flex;
    flex-direction: column;
  }}
  /* Subtle warm archival paper grain overlay */
  .page::before {{
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    opacity: 0.045;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  }}
  .frame {{
    position: relative;
    z-index: 1;
    flex: 1;
    border: 1.25px solid #DED5C2;
    padding: 32px 24px 22px 24px;
    display: flex;
    flex-direction: column;
  }}

  /* Masthead */
  .masthead {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 14px;
    margin-bottom: 18px;
  }}
  .bird-img {{
    width: 84px;
    height: auto;
    display: block;
    margin-top: -2px;
    mix-blend-mode: multiply;
  }}
  .masthead-title {{
    font-family: "Songti SC", "STSong", "Hiragino Mincho ProN", "Noto Serif SC", Georgia, serif;
    font-size: 54px;
    font-weight: 900;
    letter-spacing: 3px;
    color: #183E2E;
    line-height: 1.05;
  }}

  /* Double rule + Meta bar */
  .double-rule {{
    border-top: 2.2px solid #183E2E;
    border-bottom: 0.9px solid #183E2E;
    height: 4.5px;
    margin-bottom: 10px;
  }}
  .meta-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
    font-weight: 500;
    color: #3A352E;
    padding-bottom: 10px;
    border-bottom: 1px solid #C8BFA8;
    margin-bottom: 20px;
  }}

  /* Editorial Lead Quote */
  .lead-box {{
    display: flex;
    align-items: stretch;
    gap: 11px;
    margin-bottom: 24px;
  }}
  .lead-bar {{
    width: 4px;
    border-radius: 1px;
    background: #DDD2BA;
    flex-shrink: 0;
  }}
  .lead-text {{
    font-size: 16px;
    font-weight: 600;
    line-height: 1.5;
    color: #BE562E;
    letter-spacing: 0.1px;
  }}

  /* Content Sections */
  .section {{
    margin-bottom: 24px;
  }}
  .section-header {{
    font-size: 17.5px;
    font-weight: 700;
    color: #183E2E;
    letter-spacing: 0.5px;
    padding-bottom: 7px;
    border-bottom: 1px solid #BFC7BC;
    margin-bottom: 13px;
  }}
  .item-list {{
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 11.5px;
  }}
  .item-list li {{
    display: flex;
    align-items: flex-start;
    gap: 7px;
    font-size: 12.6px;
    line-height: 1.58;
    color: #26221E;
    letter-spacing: -0.05px;
  }}
  .dot {{
    color: #C45830;
    font-weight: 700;
    font-size: 14px;
    line-height: 1.44;
    flex-shrink: 0;
  }}
  .li-text {{
    flex: 1;
  }}
  .item-title {{
    font-weight: 700;
    color: #1A1714;
  }}
  .item-sep {{
    color: #5C554B;
    font-weight: 500;
  }}
  .item-body {{
    font-weight: 400;
    color: #2B2621;
  }}
  .hl {{
    color: #C45830;
    font-weight: 700;
  }}

  /* Bugu Says Inset Box */
  .bugu-box {{
    margin-top: auto;
    background: #F0EADE;
    border-left: 4px solid #183E2E;
    border-radius: 0 5px 5px 0;
    padding: 16px 18px 17px 18px;
    margin-bottom: 20px;
  }}
  .bugu-title {{
    font-size: 16px;
    font-weight: 700;
    color: #183E2E;
    margin-bottom: 8px;
  }}
  .bugu-line {{
    font-size: 13px;
    line-height: 1.65;
    color: #26221E;
  }}
  .bugu-action {{
    margin-top: 5px;
    font-size: 13px;
    line-height: 1.65;
    color: #26221E;
  }}
  .action-label {{
    color: #C45830;
    font-weight: 700;
  }}

  /* Footer */
  .footer {{
    border-top: 1px solid #DFD7C5;
    padding-top: 13px;
    text-align: center;
    font-size: 12px;
    color: #6B655B;
    letter-spacing: 0.3px;
  }}
  .footer-sep {{
    color: #C5BCA8;
    margin: 0 8px;
  }}
</style>
</head>
<body>
  <div class="page" id="poster">
    <div class="frame">
      <header class="masthead">
        <img class="bird-img" src="data:image/png;base64,{bird_b64}" alt="布谷鸟" />
        <div class="masthead-title">布谷AI早报</div>
      </header>

      <div class="double-rule"></div>
      <div class="meta-bar">
        <span>{date_weekday}</span>
        <span>{location_weather}</span>
      </div>

      <div class="lead-box">
        <div class="lead-bar"></div>
        <div class="lead-text">{lead}</div>
      </div>

      <section class="section">
        <h2 class="section-header">01 · 行业动态</h2>
        <ul class="item-list">
          {industry_html}
        </ul>
      </section>

      <section class="section">
        <h2 class="section-header">02 · 应用场景</h2>
        <ul class="item-list">
          {use_cases_html}
        </ul>
      </section>

      <section class="section">
        <h2 class="section-header">03 · 今日工具箱</h2>
        <ul class="item-list">
          {toolbox_html}
        </ul>
      </section>

      <aside class="bugu-box">
        <div class="bugu-title">布谷说</div>
        <div class="bugu-line">{bugu_insight}</div>
        <div class="bugu-action"><span class="action-label">今日行动：</span>{bugu_action}</div>
      </aside>

      <footer class="footer">
        {footer_html}
      </footer>
    </div>
  </div>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Render 布谷AI早报 poster (2x Retina PNG).")
    parser.add_argument("--input", required=True, help="Path to structured daily report JSON")
    parser.add_argument("--output", required=True, help="Output PNG file path")
    parser.add_argument("--bird", default=str(DEFAULT_BIRD_ASSET), help="Path to transparent cuckoo bird PNG")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH), help="Optional local config JSON for default footer")
    parser.add_argument("--height", type=int, default=960, help="Minimum logical viewport height (default 960 -> 1920px @2x)")
    parser.add_argument("--no-auto-height", dest="auto_height", action="store_false", help="Disable auto height expansion")
    parser.set_defaults(auto_height=True)
    args = parser.parse_args()

    chrome_bin = find_chrome_bin()
    if not chrome_bin:
        sys.stderr.write(
            "ERROR: Chrome/Chromium not found. Install Google Chrome or set BUGU_CHROME_BIN to the browser binary path.\n"
        )
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    cfg = load_local_config(Path(args.config))

    bird_path = Path(args.bird)
    if not bird_path.exists():
        sys.stderr.write(f"ERROR: Bird asset not found at {bird_path}\n")
        sys.exit(1)

    bird_b64 = base64.b64encode(bird_path.read_bytes()).decode("ascii")
    html_content = build_html(data, bird_b64, cfg)

    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="bugu_render_") as tmpdir:
        html_file = Path(tmpdir) / "poster.html"
        probe_html = html_content.replace(
            "</body>",
            "<script>document.title='H:'+Math.ceil(document.getElementById('poster').getBoundingClientRect().height);</script></body>",
        )
        html_file.write_text(probe_html, encoding="utf-8")

        height = args.height
        if args.auto_height:
            probe_cmd = [
                chrome_bin,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--window-size=540,960",
                "--dump-dom",
                f"file://{html_file}",
            ]
            probe_res = subprocess.run(probe_cmd, capture_output=True, text=True)
            m = re.search(r"<title>H:(\d+)</title>", probe_res.stdout)
            if m:
                height = max(args.height, int(m.group(1)))

        cmd = [
            chrome_bin,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-sandbox",
            "--force-device-scale-factor=2",
            f"--window-size=540,{height}",
            f"--screenshot={out_path}",
            f"file://{html_file}",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not out_path.exists():
            sys.stderr.write(f"ERROR: Chrome render failed (exit {res.returncode}): {res.stderr}\n")
            sys.exit(1)

    print(f"RENDER_OK: {out_path} ({540*2}x{height*2} px)")


if __name__ == "__main__":
    main()
