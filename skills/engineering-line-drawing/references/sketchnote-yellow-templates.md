# Style B Reference: `sketchnote-yellow` (黑白简笔画 + 暖黄高亮信息图风)

## Contents
1. [Style Specification](#1-style-specification)
2. [Master Prompt Template (English Core — Default for Generation)](#2-master-prompt-template-english-core--default-for-generation)
3. [Chinese Prompt Template (中文直出模板)](#3-chinese-prompt-template-中文直出模板)
4. [Layout Presets](#4-layout-presets)
5. [Character & Metaphor Prop Vocabulary](#5-character--metaphor-prop-vocabulary)
6. [Optional Single-Accent Color Swaps](#6-optional-single-accent-color-swaps)

---

## 1. Style Specification

| Dimension | Requirement |
| :--- | :--- |
| **Canvas & Aspect Ratio** | Strictly **16:9** widescreen; pure solid white (`#FFFFFF`), flat 2D, generous breathing room |
| **Line & Character Style** | Smooth, uniform-width rounded pure-black monoline ink (`#111111`) hand-drawn doodle style; minimalist B&W characters (solid fluffy black hair, white face, dot eyes & friendly expressions) + concrete metaphorical props |
| **Color System** | Strictly **3-color palette ONLY**: Pure White (`#FFFFFF`) + Pure Black (`#111111`) + ONE accent color — **Warm Mustard/Amber Yellow (`#F5C857`)** *(swappable only if explicitly requested)* |
| **Highlight Semantics** | Use `#F5C857` exclusively for: (1) bottom takeaway formula banner, (2) central transition arrow & dashed flow arrows, (3) feature pill tags, and (4) tiny focal highlights (pen tip, chart highlight, star, heart, short radiating dashes) |
| **Typography & Layout** | Classic **Top–Middle–Bottom 3-tier storytelling**: ultra-bold centered rounded black title + concise subtitle → left/right narrative contrast linked by a thick yellow arrow → full-width warm-yellow rounded bottom banner with glowing white star + bold takeaway formula (`A = B × C`) |
| **Avoid** | Any fourth color, gray shading, 3D effects, drop shadows, gradients, paper textures, or outer presentation/video UI borders |

---

## 2. Master Prompt Template (English Core — Default for Generation)

> Use this template by default when invoking an image generator; quote exact target-language text (Chinese or English) inside double quotes for crisp lettering.

```text
Create a 16:9 widescreen flat 2D editorial sketchnote infographic illustration in a minimalist black-and-white hand-drawn doodle style with a single warm mustard yellow accent color (#F5C857), reminiscent of clean Notion illustrations and viral knowledge cards.

Canvas & Background:
- Pure solid white background (#FFFFFF) — completely clean, flat, zero paper texture, zero grids, zero drop shadows, zero gradients, generous breathing room around all margins and modules.

Visual & Line Style:
- Smooth, slightly rounded, uniform-width pure black ink monoline drawing (#111111).
- Minimalist B&W doodle characters featuring solid fluffy black hair, pure white faces, tiny dot eyes, simple expressive mouths, and clean white shirts — expressing emotion and action through posture and props.
- Strictly 3-color palette ONLY: Pure White (#FFFFFF) + Pure Black (#111111) + ONE warm accent color: Warm Mustard/Amber Yellow (#F5C857). Do NOT introduce blue, green, red, gray shading, or any other hue.

Layout & Content (Classic Top–Middle–Bottom 3-Tier Storytelling):

1. Top Header (Centered):
- Large, ultra-bold rounded black sans-serif main title: "[MAIN_TITLE]"
- Clean medium-bold black subtitle directly underneath: "[SUBTITLE]"

2. Middle Storytelling Contrast (Left → Center Arrow → Right):
- Left Side — Old Mindset / Pain Point:
  - Bold black section heading: "[LEFT_HEADER]"
  - Minimalist B&W doodle character in a puzzled/thinking pose (e.g., hand on chin, floating "?" and magnifying glass) facing [LEFT_METAPHOR_SCENE].
  - Stack 3 neat horizontal warm-yellow (#F5C857) rounded pill tags with crisp black text beside the left scene:
    - "[LEFT_TAG_1]"
    - "[LEFT_TAG_2]"
    - "[LEFT_TAG_3]"
- Center Transition Arrow:
  - One thick solid warm-yellow (#F5C857) right-pointing arrow connecting left to right, with crisp centered 2-line black text inside:
    "[ARROW_LINE_1]"
    "[ARROW_LINE_2]"
- Right Side — New Mindset / Action & Outcome:
  - Bold black section heading: "[RIGHT_HEADER]"
  - Minimalist B&W doodle character smiling warmly while actively engaging in [RIGHT_ACTION_SCENE] (e.g., writing/typing/building), surrounded by clean small black monoline metaphorical desk props ([DESK_PROPS]) with tiny warm-yellow micro-highlights.
  - Beside the character, 3 clean black-outlined vertical mini-cards side by side with tiny radiating warm-yellow sparkle dashes and minimalist icons (with subtle yellow fills):
    - Card 1 ([CARD_1_ICON]): "[CARD_1_LABEL]"
    - Card 2 ([CARD_2_ICON]): "[CARD_2_LABEL]"
    - Card 3 ([CARD_3_ICON]): "[CARD_3_LABEL]"
  - Three delicate dashed warm-yellow arrows curving downward from the 3 cards into a clean black-outlined folder/box below labeled "[OUTCOME_LABEL]" with a warm-yellow 5-point star icon on its lower-right corner.

3. Bottom Takeaway Banner (Full-Width Rounded Bar):
- Full-width horizontal warm-yellow (#F5C857) rounded rectangle banner near the bottom edge.
- Centered inside: a white-filled black-outlined 5-point star with short radiating black lines on the left, followed by large extra-bold black text:
  "[TAKEAWAY_FORMULA]"

Strict Negative Constraints:
- Pure white #FFFFFF background only; NO outer UI frames, NO gradients, NO 3D effects, NO gray shadows, NO extra colors beyond white, black, and warm mustard yellow (#F5C857).
- Every single character must render crisply and accurately with zero typos, zero garbled strokes, and zero stray filler text.
```

---

## 3. Chinese Prompt Template (中文直出模板)

> Use when the user asks for a copyable Chinese prompt for Nano Banana 3.

```text
使用 nanobanana 3 生成一张 16:9 宽屏扁平 2D 知识卡片信息图，风格为「极简黑白简笔画 + 单一暖黄高亮」（类似 Notion 极简手绘与商业科普思维图解）：

【画布与色彩约束】
- 纯白色背景（#FFFFFF），无纸张纹理、无网格、无 3D 立体阴影、无渐变，四周留白干净舒展。
- 严格仅使用三种颜色：纯白（#FFFFFF）+ 纯黑线稿与文字（#111111）+ 唯一主题强调色「暖姜黄/琥珀黄（#F5C857）」，严禁出现其他杂色。

【线条与人物风格】
- 圆润、粗细均匀的纯黑等宽手绘线条（Monoline Black Ink）。
- 极简黑白简笔画人物（纯黑实心蓬松头发、留白脸部、圆点眼睛、简洁表情与白衣），通过肢体动作与小道具讲故事。

【经典「顶—中—底」三段式版式】
1. 顶部居中大标题：
   - 超粗圆黑体主标题：“[主标题]”
   - 正下方精炼副标题：“[副标题]”

2. 中部左右对比叙事（左 → 粗黄箭头 → 右）：
   - 左侧小标题：“[左侧旧模式标题]”
     - 简笔画人物（托腮思考状，旁配放大镜与“?”）面对[左侧场景隐喻]，一侧纵向排列 3 个暖黄色圆角胶囊标签：“[标签1]”、“[标签2]”、“[标签3]”。
   - 中央粗大实心暖黄右箭头，内嵌两行居中黑字：“[转变文案第一行] / [转变文案第二行]”。
   - 右侧小标题：“[右侧新模式标题]”
     - 简笔画人物微笑着[右侧行动场景]，桌面点缀简洁黑线小道具（如铅笔、灯泡、扳手、带黄星的评分表、齿轮等）。
     - 人物旁并排 3 张黑框小卡片（带暖黄微点缀图标与外围短放射线）：“[卡片1]”、“[卡片2]”、“[卡片3]”，三条暖黄虚线箭头向下汇聚至下方黑框文件夹“【[成果名称]】”（右下角配暖黄五角星）。

3. 底部通栏总结横幅：
   - 底部铺设一条宽幅暖黄色圆角长条横幅，左侧配发光白底黑边五角星，居中加粗黑字公式：“[核心金句或公式，如 A = B × C]”。

【避坑约束】
- 画面极度清爽、文字清晰准确零错字、无多余装饰文字、无外部视频/PPT 边框。
```

---

## 4. Layout Presets

### A. Contrast & Transformation (左右对比 + 底部公式 — 默认招牌构图)
Best for mindset shifts, methodology upgrades, "Don't do X, do Y" opinions:
- Left: puzzled character + problem metaphor + 3 stacked warm-yellow pill tags.
- Center: thick solid warm-yellow transition arrow (`从 X，到 Y`).
- Right: smiling active character + desk props + 3 mini-cards converging via dashed yellow arrows into a starred outcome folder.
- Bottom: full-width warm-yellow formula bar (`价值 = A × B`).

### B. 3-Step Story Progression (三步演进故事板)
Best for "How to go from 0 to 1" or 3-stage habit/workflow narratives:
- 3 equal horizontal doodle scenes connected by two short solid warm-yellow arrows (`Step 1` → `Step 2` → `Step 3`), each with a concise bold black caption above and one warm-yellow pill badge below.
- Bottom: full-width warm-yellow takeaway summary bar.

### C. Concept Anatomy / Mental Model (单核心模型拆解)
Best for explaining one powerful framework or principle:
- Center: friendly doodle character holding or pointing at a central bold concept card accented in warm yellow.
- Left & Right: 4 clean black-outlined mini-cards linked by dashed warm-yellow arrows, each pairing a simple monoline icon (yellow highlight) with a 2–6 character label.
- Bottom: full-width warm-yellow golden-rule bar.

---

## 5. Character & Metaphor Prop Vocabulary

- **Thinking / Stuck / Passive**: hand on chin, `?` mark, magnifying glass, crowded bookshelf, stacked speech bubbles, tangled thread, scrolling phone.
- **Creating / Practicing / Active**: smiling while writing on pad or typing on laptop, lightbulb with yellow sparkle dashes, rocket/play icon, wrench & gear, pencil with yellow tip, star-rated checklist, bar chart with one yellow highlighted bar, heart/star folder.

---

## 6. Optional Single-Accent Color Swaps

Default is **Warm Mustard Yellow (`#F5C857`)**. Only swap if the user explicitly asks — always preserve the strict **White + Black + 1 Accent Color** palette:
- Default Warm Yellow: `#F5C857` (insightful, energetic, friendly)
- Soft Coral / Apricot: `#F4976C` (warm, creative, human-centric)
- Mint Sage Green: `#7BC9A6` (growth, clarity, productivity)
- Sky Cerulean Blue: `#6CB4EE` (trust, systems, analytical)
