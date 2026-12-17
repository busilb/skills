# Path 2 Reference: Nano Banana 3 Prompt Templates (Low-Text High-Impact Edition)

> **CRITICAL LEGIBILITY RULE**: Keep total visible Chinese text **≤ 75 characters** across the entire 16:9 canvas! Use **2–4 char bold node/quadrant anchors** — NEVER pack multi-line 10pt paragraphs into AI-generated images (use Path 1 `html-4k-rendering.md` for text-rich slides instead).

## 1. Master Prompt Template (English Core — Default for Image Generation)

```text
Create a 16:9 widescreen executive management-consulting knowledge-crystal slide in clean McKinsey/BCG editorial vector infographic style using the Qingfeng Consulting visual system.

Canvas & Brand Chrome:
- Flat, ultra-clean light fog-white background (#F7F8FA) with 40% generous whitespace; zero paper grain, zero 3D drop shadows, zero gradients, zero outer PowerPoint/Keynote UI frame.
- Ultra-thin dual-color top edge bar: sharp amber-orange (#E85D04) on left 18%, deep executive navy (#1B365D) across remaining 82%.
- Top-left small sharp-orange pill tag: "[MODULE_TAG]"
- Large bold deep-navy (#1B365D) single-line Action Title: "[MAIN_TITLE]" (≤16 Chinese chars)
- Concise muted-slate (#64748B) subtitle or scope boundary: "[SUBTITLE_OR_BOUNDARY]" (≤22 Chinese chars)

Hero Central Visual — BEST Mental Model ([DIAGRAM_ID_AND_TYPE]):
- Make the flat geometric consulting diagram the unmistakable visual centerpiece (~60% of canvas), rendered in crisp vector lines and flat fills using #1B365D, #2C5282, #EEF3F9, #E85D04, and #1E7E4E:
  [DIAGRAM_GEOMETRY_SPEC]
  (Match exact BEST diagram from best-taxonomy.md:
   - D02 Staircase/Pyramid: rising geometric steps (#EEF3F9 → #1B365D → #E85D04 summit), one bold 2–4 char label per step.
   - D03 Bullseye Hub/Onion: concentric rings with vibrant #E85D04 center bullseye "[CENTER]" radiating thin navy arrows to 3–4 short pillar badges.
   - D04 2x2 Matrix: crossed navy axes ("[X_AXIS]" × "[Y_AXIS]"), 4 tinted quadrants each displaying a HUGE bold 2–4 char Chinese anchor ("[Q1]" / "[Q2]" / "[Q3]" / "[Q4]").
   - D05 Nonlinear Curve: clean coordinate axes, smooth bold navy curve with #FFF4EC/#E85D04 highlighted value zones and 3–4 short labels.
   - D06 3-Ring Venn/Triangle: 3 overlapping translucent circles converging at a vibrant #E85D04 center core "[CORE]" with bold node titles and tiny 4-char failure tags.
   - D07 Iceberg: horizontal waterline separating small #EEF3F9 peak (20%) from massive faceted #1B365D base (80%) with #E85D04 probe arrows.
   - D08 Gears/Flywheel: 3–4 interlocking flat geometric gears or momentum loop with #E85D04 arrows.
   - D09 Funnel/Step Chain: 4-tier tapering trapezoid funnel with #E85D04 side recall arrows, or 6–7 clean chevron steps.
   - D10 Formula/Fraction Lever: monumental centered bold navy equation or fraction bar with vibrant #E85D04 operators ("=", "×", "÷") and 3 short lever tags.)
- Every text label inside the diagram MUST be LARGE, BOLD, and SHORT (2–6 Chinese chars) for razor-sharp rendering.

Bottom Knowledge Crystal Banner:
- Full-width soft warm apricot (#FFF4EC) rounded banner near the bottom with thick sharp-orange (#E85D04) left vertical stripe.
- Small orange badge "核心知识晶体" + large bold deep-navy single-line takeaway:
  "[CRYSTAL_TAKEAWAY]" (≤22 Chinese chars)

Footer:
- Ultra-thin #DCE3EC hairline; left subtle gray "青锋咨询 · 电商管理咨询知识晶体"; right bold navy "[SLIDE_TAG]".

Strict Typography & Negative Constraints:
- Large, razor-sharp modern Chinese geometric sans-serif typography (PingFang SC / Alibaba PuHuiTi Bold style). ZERO tiny paragraph text anywhere!
- Render every quoted Chinese character and symbol with 100% stroke accuracy, zero typos, zero blur, zero stray filler text.
- Strict Qingfeng palette ONLY (#F7F8FA, #FFFFFF, #1B365D, #2C5282, #E85D04, #FFF4EC, #EEF3F9, #1E7E4E). NO pure red (#FF0000), NO purple, NO neon glow, NO 3D glossy effects, NO watermarks.
```

## 2. Chinese Copyable Prompt Template (中文直出模板)

> 当用户明确只需要一段可复制的中文 Nano Banana 3 提示词时使用。

```text
使用 nanobanana 3 生成一张 16:9 宽屏「青锋咨询 · BEST 思维模型知识晶体」管理咨询 PPT 单页图，主题为“[核心主题]”：

【画布与配色规范】
- 严格 16:9 宽屏，扁平极简顶级管理咨询（麦肯锡/BCG）矢量信息图风格，浅雾灰纯平底色（#F7F8FA），保留 40% 呼吸感留白，无 3D 阴影、无渐变、无外部 PPT 软件边框。
- 顶部极细双色饰条（左 18% 锋芒橙 #E85D04 + 右 82% 深海炭蓝 #1B365D）。
- 严格配色：主色深海炭蓝（#1B365D）、品牌高亮锋芒橙（#E85D04，占比 ≤15%）、浅冰蓝（#EEF3F9）、暖杏底（#FFF4EC）、增长绿（#1E7E4E）；严禁纯红、紫色、霓虹光效或暗黑科幻风。

【清晰度与神标签铁律】
- 整页总汉字数严格控制在 75 字以内，严禁小字长段落！
- 每个图形节点/象限仅放 **2–4 字超大加粗中国式记忆锚点**，确保每一笔都刀锋锐利、3 秒记住。

【页眉】
- 左上橙色小标签：“[知识晶体 · BEST 分类]”
- 深蓝超大加粗主标题：“[主标题，≤16字]”
- 灰色精炼副标题/适用边界：“[副标题或边界，≤22字]”

【中央视觉：BEST 思维模型图形（占画面 60%）】
- 图形类型：[阶梯金字塔 / 同心靶心 / 2×2四象限 / 微笑或二八曲线 / 三环交集 / 冰山剖面 / 齿轮飞轮 / 漏斗链路 / 公式分式杠杆]
- 结构与节点：[逐项列出 2–4 字大号节点标签，核心焦点用锋芒橙 #E85D04 点亮]

【底部知识晶体横幅】
- 通栏暖杏浅底（#FFF4EC）圆角横幅，左侧锋芒橙竖条，标注“核心知识晶体” + 大号深蓝加粗金句：“[一句核心结论或公式，≤22字]”。

【避坑约束】
- 现代黑体/苹方超清排版、文字清晰零错字零糊字、无多余英文乱码、无水印。
```
