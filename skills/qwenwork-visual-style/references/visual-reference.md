# QwenWork-Inspired Visual Reference

Use the palette and hard constraints in [SKILL.md](../SKILL.md). Choose one layout according to what the audience must notice first, rather than mixing all three.

## Layout Presets

| Preset | Composition | Keep off the canvas |
| --- | --- | --- |
| Speaker card | On a 16:9 canvas, allocate roughly two-thirds of the hero row to name and one proof point, one-third to the original portrait. Add a brief session promise in a light-tint footer. If a QR is requested, give it a separate white block with a clear margin; keep it secondary to the name. | Full CV, unrelated credentials, generated contact details |
| Statement | Left-align a short, one- or two-line headline. Give an adjacent graphic or object a clear purpose, or keep the area intentionally empty. One supporting sentence can sit below the headline. | Multiple competing headlines, generic AI motifs |
| Comparison / process | Use a clean two-column source comparison or a left-to-right sequence of three to five steps. Green marks the selected comparison or key handoff, not every step. Use labels or symbols as well as color. | Dense dashboard widgets, duplicate cards, tiny labels |

**Widescreen rendering defaults:** 1920 × 1080 for a standard image export, about 5% outer margin, one prominent headline, a small number of readable supporting lines. These are composition defaults, not hard output quotas. At projected sizes, favor keeping fewer words over shrinking text.

## English Prompt Template

```text
Design one [aspect ratio] [speaker card / statement slide / process graphic] for [audience]. It is inspired by a clean, light office-product visual style, not a replica of any website or official template.

Use a near-white #FAFBFA or white #FFFFFF canvas, large dark #181E1B sans-serif type, muted #4F6055 supporting type, one controlled #1AC760 accent shape, and an optional #EBF9F0 inset panel. Use #08673B for green text on light surfaces. Keep generous margins, quiet dividers, and one clear focal point. Use the selected layout: [layout and hierarchy].

Primary message: "[exact headline]".
Supporting text, only if needed: "[exact credential, subtitle, or labels]".
Keep the user-provided spelling and numbers; do not add unsupported facts, copy, or marks. For artwork-only rendering, leave [region] clean for text, portrait, or QR overlays. Do not generate a replacement face, QR code, logo, or mascot.

Avoid dark tech backgrounds, floating dashboard clutter, large gradients, heavy drop shadows, screenshots of unrelated navigation, and invented text. Return a clean flat composition without a device frame.
```

## 中文提示词模板

```text
为[受众]制作一张[比例]的[讲者名片／核心观点页／流程或对比图]，参考千问办公的浅色办公产品观感，不复刻官网页面，不冒充官方模板。

画面以近白 #FAFBFA 或纯白 #FFFFFF 为底，用深色 #181E1B 大标题、灰绿 #4F6055 辅助文字、少量亮绿 #1AC760 形状点缀，可加一块浅绿 #EBF9F0 信息底。绿色正文用深绿 #08673B。留白充分、对齐整洁、只设一个视觉焦点。采用[构图和信息顺序]。

主标题：“[原文]”。
辅助文字仅保留：“[原文中的身份、说明或少量标签]”。
人名、数字、身份和来源按原素材保留，不另加未核实的内容。如仅生成装饰素材，请给[指定区域]留白，由后续排版嵌入原头像和二维码；不得让图像模型重画二维码、人物或品牌标识。

避免深色科技背景、发光、厚阴影、复杂渐变、满屏等权重卡片及仿产品导航。只交付平面成品，不加设备外框。
```

## Example: One Business Result, One Slide

For a fictional merchant workshop, place **「先查差异，再改图」** as the headline and use a two-column source comparison: **活动表：79 元** versus **待发海报：69 元**. Put **「两份材料不一致，由负责人确认」** in a quiet pale-green strip. The headline, numbers, and source labels stay editable in PPTX, or are typeset on export for PNG. Mark the scenario as simulated; no real customer records, headshots, QR codes, or brand marks are needed.
