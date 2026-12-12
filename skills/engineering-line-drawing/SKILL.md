---
name: engineering-line-drawing
description: >-
  Generate 16:9 white-background illustrations or prompts in two presets: engineering (Apple/Tesla CAD line sketch, 工程图纸线条风) and sketchnote-yellow (B&W doodle + yellow highlight knowledge card, 黑白简笔画暖黄高亮风). Not for code-rendered charts like Mermaid or SVG.
---

# Technical & Knowledge Illustration Skill (双风格绘图)

Generate clean **16:9** pure-white-background illustrations (or copyable Nano Banana 3 prompts) in two curated styles.

## Style Routing (Load One Reference Only)

Select one preset based on user intent and **read ONLY that preset's reference file**:

| Preset | Trigger Cues / Best For | Reference File |
| :--- | :--- | :--- |
| **`engineering`** *(Default)* | "工程图纸 / 设计手稿 / 苹果特斯拉风", architecture diagrams, technical workflows, product breakdowns | [references/prompt-templates.md](references/prompt-templates.md) |
| **`sketchnote-yellow`** | "`sketchnote-yellow` / 黑白简笔画 / 暖黄高亮 / 知识卡片 / 观点对比 PPT / Notion 手绘风", mindset contrasts, keynote slides | [references/sketchnote-yellow-templates.md](references/sketchnote-yellow-templates.md) |

## Shared Hard Constraints

- **Canvas**: Strictly **16:9** widescreen on pure solid white (`#FFFFFF`) with generous whitespace. No cream/beige paper texture, grids, gradients, 3D shadows, watermarks, or outer UI/video frames.
- **Text Integrity**: Quote every text string to render verbatim; keep labels short and scannable in the user's language (default to matching prompt language).
- **Color Discipline**: Follow only the selected preset's palette — never mix both styles in one image.

## Workflow

### 1. Select Style & Distill Content
- Pick `engineering` (default when unspecified) or `sketchnote-yellow`.
- Distill the topic into concise, scannable blocks without asking unnecessary follow-up questions when the core topic is already clear:
  - `engineering`: 1 short title + 3–6 numbered steps/modules (`01`, `02`, …) + layout preset.
  - `sketchnote-yellow`: 1 punchy title + 1 subtitle + contrast/story blocks + 1 bottom formula/takeaway (`A = B × C`).

### 2. Load Selected Style Reference & Build Prompt
- Read **only** the reference file for the chosen style from the routing table above.
- **Default**: Use the English master template with exact quoted target-language text for higher generation fidelity.
- **Chinese prompt requests**: Use the Chinese template when the user explicitly wants a copyable Chinese prompt.

### 3. Generate Image (or Deliver Prompt)
- **Prompt-only mode**: If the user asks only for a prompt, output it in a fenced code block and stop without invoking image tools.
- **Direct generation (default)**: Invoke the image generation tool available in the current environment (e.g., Antigravity's `image-generator` subagent, or a configured Nano Banana 3 / image-generation MCP or CLI) with explicit `16:9` aspect ratio.
- **Missing tool or call failure**: Do not fabricate output. State what tool/capability is unavailable or failed, and automatically deliver the assembled ready-to-use prompt as a fallback.

### 4. Verify & Complete
- **Visual inspection** (when the runtime supports viewing images, e.g., `read_file` on image files): Check 16:9 pure-white canvas, character-by-character text accuracy, and adherence to the selected style's constraints.
- **Retry cap**: If critical defects appear (garbled text, off-white background, wrong style), tighten constraints and regenerate **at most once automatically**. If defects remain, present the current image, note exact remaining issues, and let the user decide whether to regenerate again.
- **No vision tool available**: Explicitly note that visual self-check was not performed and ask the user to verify the saved image.

### Completion Criteria
Done when the user receives either:
1. A saved image file verified against Step 4 (or explicitly labeled if uninspected / after hitting the 1-retry cap), or
2. A ready-to-use prompt (in prompt-only mode or missing-tool fallback).
