---
name: qingfeng-consulting-slides
description: >-
  Generate 16:9 e-commerce management-consulting slides, multi-slide proposal decks (HTML+SVG → 4K PNG → merged PPTX with speaker notes), BEST mental-model knowledge-crystal diagrams, and consultant profile cards in Qingfeng Consulting style (青锋咨询风格 / 电商管理咨询 PPT / 提案汇报 PPT / 知识晶体思维模型图: deep executive navy + restrained sharp orange on crisp fog-white). Supports 4K crisp HTML+SVG rendering, batch PPTX packaging, and low-text Nano Banana 3 prompts. Not for hand-drawn doodles (use engineering-line-drawing), QwenWork green restyles (use qwenwork-visual-style), or raw Mermaid charts.
---

# 青锋咨询 · 电商管理咨询 16:9 PPT 风格 Skill (`qingfeng-consulting-slides`)

Generate boardroom-grade **16:9** e-commerce management consulting visuals built around **"One Slide = One BEST Mental-Model Knowledge Crystal (一页一思维模型晶体)"**, combining BEST structured-thinking topology with razor-sharp typography.

## On-Demand Reference Routing (Load Only What You Need)

| Task / Rendering Path | Load ONLY This File |
| :--- | :--- |
| Brand palette tokens, **BEST element→diagram routing (1/2/3+ elements → 10 diagrams)** & 2–4 char punchy label rules | [references/best-taxonomy.md](references/best-taxonomy.md) |
| **Path 1 · 4K 矢量渲染** (`HTML + SVG → 3840×2160 PNG`) — default for > 80 Chinese chars, consultant cards, tables & annotated diagrams | [references/html-4k-rendering.md](references/html-4k-rendering.md) |
| **Path 2 · Nano Banana 3 纯生图 / 提示词** — for ≤ 75 Chinese chars conceptual visuals, covers, or prompt-only requests | [references/nano-banana-prompts.md](references/nano-banana-prompts.md) |
| **Multi-Slide Deck → PPTX 完整提案流水线** — deck strategy, slide-by-slide speaker script, batch 4K PNG QA & `.pptx` merge (`scripts/build_pptx.py`) | [references/deck-pptx-workflow.md](references/deck-pptx-workflow.md) |

## Core Constraints

- **Canvas**: Strictly **16:9** widescreen on flat light fog-white (`#F7F8FA` / `#FFFFFF`) with 35%–45% whitespace; use deep navy (`#10233F`) **only** for Cover / Break / Closing slides. No outer PowerPoint/Keynote UI frames, paper grain, 3D shadows, watermarks, or harsh `#FF0000` / purple / neon clutter.
- **Palette Discipline**: Deep Executive Navy `#1B365D` (primary authority) + Restrained Qingfeng Orange `#E85D04` (≤15% area: top-left accent bar, focal core, hero KPIs, bottom crystal stripe) + Soft Tints (`#EEF3F9` / `#FFF4EC`) + Growth Green `#1E7E4E` (uplift only).
- **BEST Topology & Punchy Labels**: Never default to walls of identical boxes. Count key elements (`1 / 2 / 3+`) to pick one matching diagram from `references/best-taxonomy.md`, give every quadrant/node a **2–4 char Chinese anchor** (e.g., `主力军 / 潜力股 / 漏水口`), and note scope boundaries when a model is context-dependent.
- **Clarity Routing**:
  - **> 80 Chinese chars / speaker cards / data tables / multi-annotated models** → **Path 1 (4K HTML+SVG)** for 100% razor-sharp text.
  - **≤ 75 Chinese chars / ultra-minimal posters / user explicitly asks for AI image or prompt** → **Path 2 (Nano Banana 3)**.
- **Factual Integrity**: Preserve supplied names, roles, and verified metrics verbatim; never fabricate credentials, client numbers, or unverified claims.

## Workflow

### 1. Distill & Route
- Count the topic's key elements (`1 / 2 / 3+`), read [references/best-taxonomy.md](references/best-taxonomy.md) to pick the single best diagram (`D01`–`D10` or business preset `A/C/F`), and compress copy into: **1 Action Title (≤16 chars) + 1 Diagram (2–4 char bold node anchors) + 1 Bottom Knowledge Crystal (≤24 chars)**.
- Select **Path 1** or **Path 2** based on the Clarity Routing rule above (or **Prompt-only mode** if the user asks only for a prompt).

### 2. Render or Generate (Load One Path Reference Only)
- **Path 1 (4K HTML+SVG)**: Read [references/html-4k-rendering.md](references/html-4k-rendering.md), author a self-contained `1920×1080` HTML+SVG file, and export a `3840×2160` PNG via headless Chrome/Chromium.
  - *Fallback when headless Chrome/Chromium is unavailable*: Deliver the self-contained `1920×1080` HTML file (ready to open/screenshot in any browser) and state clearly that PNG rendering was skipped, or offer Path 2 if ≤ 75 chars.
- **Path 2 (Nano Banana 3)**: Read [references/nano-banana-prompts.md](references/nano-banana-prompts.md), assemble the English master prompt with exact double-quoted Chinese strings (or Chinese template if requested), and invoke the environment's image generator with explicit `16:9` aspect ratio.
  - *Prompt-only mode or tool failure*: Output the assembled ready-to-use prompt in a fenced code block without fabricating an image; on failure, report the exact error.

- **Multi-Slide Proposal Deck (成套 PPT 合并导出)**: Also read [references/deck-pptx-workflow.md](references/deck-pptx-workflow.md) to write `proposal_script.md` + `notes.json`, batch-render all slides via Path 1, visually inspect every PNG, and package into a 16:9 `.pptx` with embedded speaker notes using `scripts/build_pptx.py`.

### 3. Verify & Complete
- **Visual inspection** (when image viewing is available, e.g., `read_file`): Check 16:9 ratio, character-by-character Chinese legibility (including smallest labels), palette discipline, and zero overlap/clipping.
- **Retry cap**: Fix critical defects (text softness, typos, overlap) **at most once automatically** (switching Path 2 → Path 1 if AI-rendered text blurs). If defects remain, deliver the best output and explicitly list remaining issues.
- **No vision tool available**: Explicitly note that visual self-check was not performed and ask the user to verify the saved file.

### Completion Criteria
Done when the user receives either:
1. A saved 16:9 PNG/JPG verified against Step 3 (or explicitly marked uninspected / after 1 retry),
2. A self-contained `1920×1080` HTML fallback when headless browser rendering is unavailable, or
3. A copyable ready-to-use prompt (in prompt-only mode or image-tool fallback), or
4. For multi-slide deck requests: a verified `.pptx` deck (with embedded speaker notes) alongside `proposal_script.md` and the 4K PNG set.
