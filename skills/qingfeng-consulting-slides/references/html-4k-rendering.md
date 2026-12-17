# Path 1 Reference: 4K Razor-Sharp HTML + SVG Rendering

Use Path 1 whenever a slide has **> 80 Chinese characters**, consultant credentials, benchmark tables, or precision mental-model annotations — ensuring **100% print-grade CJK typography (`3840×2160` PNG)** with zero diffusion blur.

## 1. Base 16:9 HTML/CSS Skeleton (`1920×1080` Canvas)

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px; height: 1080px; overflow: hidden;
    background: #F7F8FA;
    font-family: "PingFang SC", "Alibaba PuHuiTi 3.0", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    color: #1E293B;
    -webkit-font-smoothing: antialiased;
  }
  .top-bar { position: absolute; top: 0; left: 0; width: 100%; height: 10px; display: flex; }
  .top-bar .orange { width: 18%; background: #E85D04; }
  .top-bar .navy { width: 82%; background: #1B365D; }
  .canvas {
    width: 1920px; height: 1080px; padding: 42px 72px 32px 72px;
    display: flex; flex-direction: column; justify-content: space-between;
  }
  .header { border-bottom: 1.5px solid #DCE3EC; padding-bottom: 18px; }
  .tag {
    display: inline-block; background: #FFF4EC; color: #E85D04;
    border: 1px solid #F6BD99; border-radius: 6px;
    padding: 5px 14px; font-size: 18px; font-weight: 700; margin-bottom: 10px;
  }
  .title { font-size: 44px; font-weight: 800; color: #1B365D; line-height: 1.2; margin-bottom: 6px; }
  .subtitle { font-size: 21px; color: #64748B; }
  .stage { flex: 1; display: flex; align-items: center; gap: 36px; margin: 22px 0; }
  .crystal-bar {
    height: 98px; background: #FFF4EC; border: 1.5px solid #F6BD99; border-radius: 14px;
    display: flex; align-items: center; overflow: hidden;
  }
  .crystal-bar .stripe { width: 14px; height: 100%; background: #E85D04; flex-shrink: 0; }
  .crystal-content { padding: 0 32px; display: flex; align-items: center; gap: 22px; }
  .crystal-badge {
    background: #E85D04; color: #FFFFFF; font-size: 19px; font-weight: 700;
    padding: 8px 18px; border-radius: 8px; white-space: nowrap;
  }
  .crystal-text { font-size: 24px; font-weight: 800; color: #1B365D; }
  .footer {
    border-top: 1.5px solid #DCE3EC; padding-top: 14px;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 16px; color: #64748B;
  }
  .footer .page { font-family: "Arial", sans-serif; font-weight: 700; color: #1B365D; font-size: 18px; }
</style>
</head>
<body>
  <div class="top-bar"><div class="orange"></div><div class="navy"></div></div>
  <div class="canvas">
    <div class="header">
      <div class="tag">[MODULE_TAG]</div>
      <div class="title">[ACTION_TITLE]</div>
      <div class="subtitle">[SUBTITLE_OR_SCOPE_BOUNDARY]</div>
    </div>
    <div class="stage">
      <!-- Insert inline <svg> BEST Mental Model + structured side breakdown -->
    </div>
    <div class="crystal-bar">
      <div class="stripe"></div>
      <div class="crystal-content">
        <div class="crystal-badge">核心知识晶体</div>
        <div class="crystal-text">[ONE_LINE_TAKEAWAY_OR_FORMULA]</div>
      </div>
    </div>
    <div class="footer">
      <div>青锋咨询 · 电商管理咨询交付体系</div>
      <div class="page">[01 / 28]</div>
    </div>
  </div>
</body>
</html>
```

## 2. SVG Authoring Tips for BEST Diagrams
- Keep inline `<svg>` viewBox crisp and proportional (e.g., `740×630` for left-stage diagrams alongside a `470px` right breakdown column).
- Give focal cores generous padding (e.g., `r >= 86` for 6-character `22px` center labels so text never kisses the circle border).
- Use `font-weight="800"` for 2–4 char anchors (`24–30px`) and `16–18px` for sub-labels so every label remains effortless to read from the back row of a conference room.

## 3. Headless 4K PNG Export (Cross-Platform)

Detect an available Chrome/Chromium binary first:
- **macOS**: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"`
- **Linux**: `google-chrome` or `chromium` / `chromium-browser`
- **Windows (PowerShell)**: `"C:\Program Files\Google\Chrome\Application\chrome.exe"`

Render at `2×` DPI (`3840×2160` lossless PNG):
```bash
"$CHROME_BIN" --headless=new --disable-gpu \
  --window-size=1920,1080 --force-device-scale-factor=2 --hide-scrollbars \
  --screenshot="/path/to/output_4k.png" \
  "file:///path/to/slide.html"
```

### Fallback When No Headless Browser Is Installed
1. Do not silently fail or claim PNG rendering succeeded.
2. Save and deliver the self-contained `1920×1080` `.html` file so the user can open it directly in any desktop browser and capture/export cleanly.
3. If the slide contains ≤ 75 Chinese characters, offer **Path 2 (Nano Banana 3)** as an alternative.
