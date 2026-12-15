---
name: qwenwork-visual-style
name_en: QwenWork-Inspired Visual Style
name_zh: 千问办公视觉风格

description: >-
  Restyles slides, speaker cards, diagrams, posters, and static web mockups with a light QwenWork-inspired palette, bold typography, and restrained green accents. Use when the user requests 千问办公风格, QwenWork visual style, or the explicit qwenwork-visual-style preset. Not for product help or official brand assets.
description_en: >-
  Restyles slides, speaker cards, diagrams, posters, and static web mockups with a light QwenWork-inspired palette, bold typography, and restrained green accents.
description_zh: >-
  将 PPT、讲者名片、流程图、海报和网页样稿统一为千问办公启发的浅色视觉：白底、深色大字、克制的绿色点缀。用户明确要求千问办公风格或该预设时使用；不提供官方品牌素材，也不处理产品答疑。
argument-hint: Attach a draft or describe the content, audience, and output format
argument-hint-en: Attach a draft or describe the content, audience, and output format
argument-hint-zh: 附上原稿，或说明要展示的内容、受众和输出格式
user-invocable: true
---

# QwenWork-Inspired Visual Style

An independent visual preset inspired by the public-facing look of QwenWork. These are reusable design defaults, not official brand specifications. Do not add an official logo, mascot, or implied endorsement unless the user explicitly requests and provides an authorized asset. Do not copy the homepage layout or controls into an unrelated artifact.

## Visual Rules

| Role | Default | Use |
| --- | --- | --- |
| Canvas | `#FAFBFA` or `#FFFFFF` | Light, open background; avoid tinted paper textures |
| Primary text | `#181E1B` | Bold, near-black headline with one clear focal point |
| Secondary text | `#4F6055` | Captions, supporting copy and provenance |
| Bright green | `#1AC760` | One accent, marker, small graphic, or emphasis shape; not body text on white |
| Dark green | `#08673B` | Readable green text on light surfaces |
| Tint and border | `#EBF9F0`, `#DBE6DF` | One supporting panel, hairline, or quiet divider |

- Use a modern sans serif with reliable CJK coverage. Bold headlines, short supporting text, consistent alignment, and generous margins. Use at most one bright-green focal element per screen.
- Use simple rounded geometry only where it structures information. A folder-like silhouette, subtle dot motif, or input/result panel can support an office-work example; omit decoration that competes with the content. Avoid dark sci-fi themes, neon glow, glossy gradients, heavy shadows, and walls of identical cards.
- Match the target medium. Default to **16:9** for slides and speaker cards; keep the original ratio for a restyle unless the user asks to change it. Use responsive regions for HTML and honor an existing host theme when it overrides the preset. Do not turn a webpage mockup into a published site by default.

## Workflow

1. **Extract the message.** Identify the audience, what they need to understand, and the single takeaway. Split supplied facts and verbatim text from assumptions. Preserve names, roles, key numbers, and source labels; never invent credentials or claims.
2. **Select one layout.** Use *speaker card* for a portrait and credentials, *statement* for one idea, and *comparison/process* for a simple contrast or workflow. For a case study with a baseline, changes, outcomes, and Before/After artifacts, use the [case study evidence slide (案例证据页)](references/visual-reference.md#case-study-evidence-slide): tell the story on the left, show the evidence on the right. If evidence is missing, label the gap or use the simpler layout. Read only the applicable section of [visual-reference.md](references/visual-reference.md) for composition and bilingual prompts.
3. **Choose the output path.** For editable slides or HTML, use native text and shapes, not a full-page flattened image. For a shareable PNG with exact text, render the text deterministically; use image generation for illustration or decorative assets when useful. Reuse the supplied portrait, authorized logo, and QR code as original image assets instead of asking a model to redraw them. In prompt-only mode, provide the assembled prompt and stop without rendering. If rendering is unavailable, say what is unavailable and provide the prompt as a fallback.
4. **Verify the actual output.** Check aspect ratio, legibility at the expected viewing size, overflow, and names/numbers against the source. If a QR code is present, keep its clear margin and verify the final decode matches the source where possible; note if scanning was not verified. Fix confirmed defects before delivery, or report unresolved ones without claiming the image passed. Share only the requested final artifact.
