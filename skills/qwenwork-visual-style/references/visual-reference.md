# QwenWork-Inspired Visual Reference

Use the palette and hard constraints in [SKILL.md](../SKILL.md). Choose one layout according to what the audience must notice first; do not mix the presets.

## Layout Presets

| Preset | Composition | Keep off the canvas |
| --- | --- | --- |
| Speaker card | On a 16:9 canvas, allocate roughly two-thirds of the hero row to name and one proof point, one-third to the original portrait. Add a brief session promise in a light-tint footer. If a QR is requested, give it a separate white block with a clear margin; keep it secondary to the name. | Full CV, unrelated credentials, generated contact details |
| Statement | Left-align a short, one- or two-line headline. Give an adjacent graphic or object a clear purpose, or keep the area intentionally empty. One supporting sentence can sit below the headline. | Multiple competing headlines, generic AI motifs |
| Comparison / process | Use a clean two-column source comparison or a left-to-right sequence of three to five steps. Green marks the selected comparison or key handoff, not every step. Use labels or symbols as well as color. | Dense dashboard widgets, duplicate cards, tiny labels |
| Case study evidence (案例证据页) | Use a full-width outcome headline and an asymmetrical grid: baseline, actions, and outcome at left; paired evidence at right. Use for customer cases, workflow transformations, and pilot reviews, not for abstract comparisons. See the [case study template](#case-study-evidence-slide). | Unverified uplift claims, unrelated or fabricated screenshots, copied customer brands |

**Widescreen rendering defaults:** 1920 × 1080 for a standard image export, about 5% outer margin, one prominent headline, a small number of readable supporting lines. These are composition defaults, not hard output quotas. At projected sizes, favor keeping fewer words over shrinking text.

## Case Study Evidence Slide

**Story order:** What changed? → What was the original problem? → What did we change? → What can the audience verify?

| Zone | Content and visual treatment |
| --- | --- |
| Top / scenario | Small dark-green eyebrow `[team or industry] · [scenario number]`; large black headline that states the change, not just a feature. Separate the header and body with one thin charcoal rule. A corner logo is optional and only uses a user-authorized asset. |
| Left / business story | Suggested grid: **45% story**, **4% gutter**, **51% evidence** within the body. Start with a short business-task subhead. Under `原来的问题`, use two or three lines of muted text for who did what, how often, and what made it hard. Under `介入之后`, prefer three numbered actions (`01`–`03`): lead each with a verb and say what rule, input, or deliverable changed. Use dark-green labels and numbers; keep the action text dark. |
| Bottom-left / outcome | One pale-green result strip with a fine border. Place one verified change in large dark type on the left and a concise interpretation on the right. For a metric, state the compared task, measurement basis and scope; include the source or date where available and do not generalize a pilot. Without comparable data, state an observed qualitative outcome or `待验证`, not a sample number or an invented uplift. |
| Right / evidence | Stack two aligned panels of similar visual weight. Use a dark tab with white `Before` lettering and a green tab with dark `After` lettering. Use only authorized, appropriately redacted screenshots of comparable work; crop to the relevant region, keep the original meaning, and use a short caption or callout if projected details are too small. If no screenshot is available, use a visibly labeled `示意` mockup or mark `证据待补`; never pass generated UI off as real evidence. |
| Footer / source | Quiet, optional source and page number. Remove spelling underlines, stray editor chrome, pop-ups and unnecessary account or customer details; do not add an endorsement or an official-looking imprint. |

**Export check:** The headline, numbered actions, result and two labels must read at projection size. A reader should be able to trace the visible outcome to the paired evidence or a named source. If an action, screenshot, or metric is unsupported, remove or label it before delivery. For PPTX, keep all labels, values, rules, and dividers editable; screenshots remain separate image assets.

### Case Study Prompt — English

```text
Design one 16:9 QwenWork-inspired case study slide using only the supplied case facts and authorized evidence. On a white canvas, put a small green scenario label and a large dark outcome headline above a thin charcoal divider. Use an approximately 45/4/51 body grid. Left: business task, concise baseline, three numbered changes, and one pale-green result strip. Right: two stacked, aligned evidence panels with dark Before and green After tabs. Use a verified metric only if a comparable baseline and basis are supplied; otherwise use a supported qualitative result or mark it unverified. Use redacted real screenshots or clearly labeled mockups. Do not infer missing evidence, invent uplift, or add branding. Keep type and shapes editable in PPTX.
```

### 案例证据页提示词 — 中文

```text
用千问办公启发的白底、黑字和克制绿色做一页 16:9 案例证据页。顶部放小号绿色场景标签、结果型大标题和一条深色细线。正文按约 45% 左栏、4% 间距、51% 右栏排版。左栏写业务场景、原来的问题、三条编号做法和一条浅绿结果条；右栏上下放对齐的 Before／After 对照证据。Before 用深底白字，After 用绿底深字。只用附件中可核对的事实和获准脱敏的截图；没有可比基线就用已观察到的定性结果或标「待验证」，没有原截图就标「示意」或「证据待补」。删除界面浮层、拼写红线和无关个人信息。需要 PPTX 时保留原生文字、数字、标签和形状可编辑。
```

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
