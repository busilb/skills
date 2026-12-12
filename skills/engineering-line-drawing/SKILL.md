---
name: engineering-line-drawing
description: >-
  Generate 16:9 clean white-background technical and knowledge illustrations using Nano Banana 3 (or available image generation tools), supporting two curated visual style presets: (1) `engineering` — modern Apple/Tesla industrial design sketch style with fine CAD engineering lines, dark-gray handwritten titles, engineering callouts, and translucent light blue/green/orange watercolor washes ("工程图纸线条风格"); and (2) `sketchnote-yellow` — minimalist flat black-and-white monoline doodle infographic style with friendly characters, bold rounded titles, a single warm mustard yellow (#F5C857) highlight color, and a bottom takeaway formula banner ("黑白简笔画+暖黄高亮风" / "知识卡片信息图风"). Use whenever the user asks to draw technical diagrams, workflow visuals, mindset/opinion comparison slides, or knowledge infographics in either style.
---

# Technical & Knowledge Illustration Skill (工程图纸 & 简笔画双风格绘图)

Generate crisp, pure-white-background **16:9** widescreen illustrations optimized for **Nano Banana 3** (`nanobanana 3`) and Antigravity's `image-generator` subagent.

---

## Style Presets & Routing

Choose the style preset based on the user's explicit request or topic fit:

| Preset ID | Chinese Name | Trigger Cues / Best For | Reference Templates |
| :--- | :--- | :--- | :--- |
| **`engineering`** *(Default)* | 工程图纸线条风 | Explicit "工程图纸/设计手稿/苹果特斯拉风格", technical architectures, workflows, product breakdowns, engineering SOPs | [prompt-templates.md](./references/prompt-templates.md) |
| **`sketchnote-yellow`** | 黑白简笔画暖黄高亮风 | Explicit `sketchnote-yellow` / "黑白简笔画" / "暖黄高亮" / "知识卡片" / "观点对比 PPT" / "Notion 简笔画风", mindset shifts, before/after contrasts, methodology & keynote slides | [sketchnote-yellow-templates.md](./references/sketchnote-yellow-templates.md) |

---

## Style A: `engineering` (工程图纸线条风格 — 默认)

| Dimension | Requirement |
| :--- | :--- |
| **Canvas & Aspect Ratio** | Strictly **16:9** widescreen; pure solid white (`#FFFFFF`), 35%–45% generous whitespace |
| **Line Style** | Fine, precise CAD / engineering blueprint hairlines (dark charcoal `#2F353B`), delicate construction lines, dashed guides, crosshairs (`+`), dimension ticks |
| **Title Typography** | Dark gray (`#2E3338`–`#40464E`) refined handwritten / architectural designer-notebook lettering |
| **Step Annotations** | Engineering callout style: leader lines, precision arrows, numbered tags (`01`, `02`, `03`…), dimension brackets, minimalist line icons |
| **Color Accents** | High-transparency (20%–35% opacity look) watercolor washes strictly in **light blue (淡蓝色)**, **light green (淡绿色)**, and **light orange (淡橙色)** |
| **Aesthetic Reference** | Modern **Apple / Tesla** industrial product design concept manuscripts — clean, professional, high-tech (清爽、专业、科技感) |

---

## Style B: `sketchnote-yellow` (黑白简笔画 + 暖黄高亮信息图风)

| Dimension | Requirement |
| :--- | :--- |
| **Canvas & Aspect Ratio** | Strictly **16:9** widescreen; pure solid white (`#FFFFFF`), flat 2D, generous breathing room |
| **Line & Character Style** | Smooth, uniform-width rounded pure-black monoline ink (`#111111`) hand-drawn doodle style; minimalist B&W characters (solid fluffy black hair, white face, simple dot eyes & friendly expressions) + concrete metaphorical props (magnifying glass, shelf, laptop, pencil, lightbulb, wrench, checklist, folder) |
| **Color System** | Strictly **3-color palette ONLY**: Pure White (`#FFFFFF`) + Pure Black (`#111111`) + ONE warm accent color — **Warm Mustard/Amber Yellow (`#F5C857`)** *(user may optionally request swapping this single accent color to another solid pastel/brand hue)* |
| **Highlight Semantics** | Use `#F5C857` exclusively for: (1) bottom takeaway formula banner, (2) central transition arrow & dashed flow arrows, (3) feature pill tags, and (4) tiny focal highlights (pen tip, bar chart accent, star, heart, short radiating sparkle lines) |
| **Typography & Layout** | Classic **Top–Middle–Bottom 3-tier storytelling layout**: ultra-bold centered rounded black main title + concise subtitle → left/right narrative contrast linked by a thick yellow transition arrow → full-width warm-yellow rounded bottom banner with glowing white star + bold takeaway formula (`A = B × C`) |
| **Aesthetic Reference** | Friendly, story-driven, high-impact Notion / editorial sketchnote knowledge cards — immediately scannable and shareable |

---

## Shared Negative Constraints (Avoid in Both Styles)
- No beige, cream, paper-grain, dark, blueprint-blue, or grid-heavy backgrounds (must be pure white `#FFFFFF`).
- No 3D photorealistic rendering, drop shadows, glossy gradients, or cluttered walls of text.
- No extra random text, watermarks, or outer presentation/video UI frames.
- For `sketchnote-yellow`: strictly no extra colors beyond white, black, and the single accent color; no gray shading.
- For `engineering`: strictly no heavy black comic outlines, rough messy scribbles, or neon/oversaturated colors.

---

## Workflow

### Step 1: Select Style & Structure Content
1. Pick **`engineering`** or **`sketchnote-yellow`** based on user intent (default to `engineering` if unspecified).
2. Distill the user's message into concise, scannable blocks matching the user's language (Chinese or English):
   - For **`engineering`**: 1 short title + 3–6 numbered steps/modules (`01`, `02`, …) with minimalist icon ideas and a layout preset (Horizontal Flow, Exploded Breakdown, Layered Blueprint, or Comparison).
   - For **`sketchnote-yellow`**: 1 punchy headline + 1 concise subtitle + Left ("old/pain point" + 3 short yellow pill tags) → Center transition arrow phrase → Right ("new/action" + 3 mini-cards flowing into a result folder/box) + 1 crisp bottom formula/takeaway (`X = Y × Z`).

### Step 2: Load the Matching Prompt Template
Read only the needed reference file to keep context lean:
- For `engineering`: read [references/prompt-templates.md](./references/prompt-templates.md)
- For `sketchnote-yellow`: read [references/sketchnote-yellow-templates.md](./references/sketchnote-yellow-templates.md)

Assemble the final prompt by quoting every exact text string inside double quotes so text renders cleanly without typos.

### Step 3: Generate the Image (or Output Prompt)
- **Direct Generation (Default)**:
  - If a dedicated Nano Banana 3 tool/MCP/CLI is configured, call it with `aspect_ratio="16:9"` and the assembled prompt.
  - Otherwise, delegate to the `image-generator` subagent with the complete structured brief, locking **16:9 aspect ratio** and all chosen style constraints.
- **Prompt-Only Mode**:
  - If the user asks only for a copyable prompt, output the ready-to-use Nano Banana 3 prompt in a fenced code block.

### Step 4: Visual Inspection & Verification
Inspect the generated image (`read_file` on the saved image path) before returning it to the user:
1. **Canvas & Ratio**: 16:9 widescreen, pure `#FFFFFF` white background, balanced negative space.
2. **Text Accuracy**: Verify every Chinese and English character — zero typos, zero garbled strokes, zero stray text.
3. **Style Fidelity**:
   - `engineering`: Fine dark-charcoal CAD lines, dark-gray handwritten-feel title, engineering callouts/icons, translucent pale blue/green/orange watercolor washes only.
   - `sketchnote-yellow`: Flat 2D rounded monoline black doodle art, fluffy-haired minimalist B&W characters, strictly pure white + pure black + single warm yellow (`#F5C857`) accent, bold top title + bottom yellow formula banner.

If any text is garbled, spacing feels cramped, or style drifts, tighten the text/constraints and regenerate before delivering.
