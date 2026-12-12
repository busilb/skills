# Style A Reference: `engineering` (工程图纸线条风)

## Contents
1. [Style Specification](#1-style-specification)
2. [Master Prompt Template (English Core — Default for Generation)](#2-master-prompt-template-english-core--default-for-generation)
3. [Chinese Prompt Template (中文直出模板)](#3-chinese-prompt-template-中文直出模板)
4. [Layout Presets](#4-layout-presets)

---

## 1. Style Specification

| Dimension | Requirement |
| :--- | :--- |
| **Canvas & Aspect Ratio** | Strictly **16:9** widescreen; pure solid white (`#FFFFFF`), 35%–45% generous whitespace |
| **Line Style** | Fine, precise CAD / engineering blueprint hairlines (dark charcoal `#2F353B`), delicate construction lines, dashed guides, crosshairs (`+`), dimension ticks |
| **Title Typography** | Dark gray (`#2E3338`–`#40464E`) refined handwritten / architectural designer-notebook lettering |
| **Step Annotations** | Engineering callout style: leader lines, precision arrows, numbered tags (`01`, `02`, `03`…), dimension brackets, minimalist technical line icons |
| **Watercolor Accents** | High-transparency (20%–35% opacity look) watercolor washes strictly limited to **light blue (淡蓝色)**, **light green (淡绿色)**, and **light orange (淡橙色)** |
| **Aesthetic Reference** | Modern **Apple / Tesla** industrial product design concept manuscripts — clean, professional, high-tech (清爽、专业、科技感) |
| **Avoid** | Heavy black comic outlines, messy rough cross-hatching, neon/saturated fills, paper textures, dark or blue blueprint backgrounds |

---

## 2. Master Prompt Template (English Core — Default for Generation)

> Use this template by default when invoking an image generator; quote exact target-language strings (Chinese or English) inside double quotes for clean lettering.

```text
Create a 16:9 widescreen technical illustration in a modern industrial product design sketch style reminiscent of Apple and Tesla concept manuscripts.

Canvas & Background:
- Pure solid white background (#FFFFFF) with generous negative space (at least 40% open white canvas) for a clean, airy, uncluttered layout.

Visual & Line Style:
- Ultra-fine, precise engineering blueprint line art drawn in crisp dark charcoal/slate hairlines (#2F353B), featuring delicate geometric construction lines, subtle dashed guide lines, alignment crosshairs, and technical dimension ticks.
- Clean, modern, professional, high-tech aesthetic — never messy, never sketchy comic-style, no heavy black outlines, no dark shadows, no 3D photorealistic clutter.

Typography & Title:
- Top-left or top-center main title: "[MAIN_TITLE]" rendered in refined, legible dark gray (#33383E) handwritten designer-notebook lettering, underlined with a thin precision technical hairline.
- Optional subtle subtitle/tag in tiny technical sans-serif: "[SUBTITLE_OR_SPEC_CODE]".

Layout & Content ([LAYOUT_TYPE]):
[STEP_OR_MODULE_BLOCKS]
- Each step is connected with fine engineering arrows, dashed flow lines, and architectural leader lines / callout annotations.
- Pair each step with a crisp, minimalist technical line icon.

Watercolor Accents:
- Apply subtle, high-transparency watercolor washes (20–30% opacity, soft feathered edges) strictly limited to three pastel hues:
  1. Pale translucent blue (淡蓝色) highlighting [BLUE_ELEMENTS]
  2. Pale translucent green (淡绿色) highlighting [GREEN_ELEMENTS]
  3. Pale translucent orange (淡橙色) highlighting [ORANGE_ELEMENTS]
- Keep watercolor washes delicate and restrained so the pure white canvas and crisp engineering lines remain dominant.

Strict Negative Constraints:
- Pure white #FFFFFF background only (no paper grain, no beige/cream tint, no blue blueprint background, no heavy grid).
- No crowded text blocks, no misspelled characters, no neon or heavily saturated colors, no gradients or glossy effects.
```

---

## 3. Chinese Prompt Template (中文直出模板)

> Use when the user asks for a copyable Chinese prompt for Nano Banana 3.

```text
使用 nanobanana 3 生成一张 16:9 宽屏配图，主题为“[核心主题]”：

【画布与构图】
- 纯白色背景（#FFFFFF），保留 40% 以上大量留白，构图克制、呼吸感强、层次清晰。
- 整体采用[横向步骤流 / 中心爆炸拆解 / 分层架构图 / 左右对比图]布局。

【线条与美学风格】
- 细腻、精确的工程图纸线条风格（深炭灰细线、精准辅助虚线、十字定位标、尺寸标尺刻度）。
- 呈现类似苹果（Apple）/ 特斯拉（Tesla）工业产品设计手稿的现代感，清爽、专业、极具科技感。

【标题与工程标注】
- 顶部主标题：“[主标题]”，使用优雅清晰的深灰色手写体。
- 采用工程标注方式展示核心步骤（引线箭头、编号圆标 01/02/03…、虚线连接、简洁文字说明）：
  - 01 [步骤一标题]：[简短说明]，搭配极简线条图标（[图标描述]）
  - 02 [步骤二标题]：[简短说明]，搭配极简线条图标（[图标描述]）
  - 03 [步骤三标题]：[简短说明]，搭配极简线条图标（[图标描述]）
  - 04 [步骤四标题]：[简短说明]，搭配极简线条图标（[图标描述]）

【色彩点缀】
- 仅使用高透明度的淡蓝色、淡绿色、淡橙色水彩轻晕点缀在图标底层或关键节点局部，色彩清透柔和，绝不喧宾夺主。

【避坑约束】
- 严禁米黄/做旧纸张底色、严禁厚重黑边或杂乱草稿涂鸦、严禁高饱和霓虹色与复杂 3D 光影、文字务必清晰无乱码。
```

---

## 4. Layout Presets

### A. Horizontal Step Flow (流程 / 方法论 / 指南)
Best for 3–5 sequential steps:
- Arrange steps left-to-right along a faint horizontal engineering baseline with tick marks.
- Alternate subtle leader-line callouts slightly above and below the axis if needed to maximize whitespace.
- Color rhythm: `01` Pale Blue → `02` Pale Orange → `03` Pale Green → `04` Pale Blue.

### B. Exploded / Radial Anatomy (产品 / 系统拆解)
Best for explaining components of a device, prompt structure, or technical system:
- Place a sleek isometric fine-line technical wireframe of the core object/system in the center, accented with a soft pale-blue watercolor wash.
- Radiate crisp horizontal/angled engineering leader lines outward to numbered callouts with minimalist icons on the left and right margins.
- Color code callout groups by function (Blue = core/input, Orange = key mechanism/highlight, Green = output/result).

### C. Layered Architecture Blueprint (技术架构 / 分层模型)
Best for software stacks, pipelines, or conceptual layers (3–4 layers):
- Draw floating isometric thin-line planes or ultra-clean rectangular frames stacked with generous vertical spacing and delicate dashed vertical alignment lines.
- Place engineering bracket annotations (`]`) on the right side labeling each tier, paired with small line icons on the left.
- Tint each tier delicately with translucent pale blue, pale green, or pale orange watercolor washes.

### D. Comparison / Transformation (前后对比 / 方案对照)
Best for "Before vs After" or "Method A vs Method B":
- Divide the 16:9 canvas cleanly with a faint vertical dashed engineering axis.
- Left side (`A` / Before): subtle pale orange accent; Right side (`B` / After): subtle pale green & pale blue accents.
- Connect the two sides with a crisp central transformation arrow labeled with engineering precision ticks.
