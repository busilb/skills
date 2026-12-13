# 视觉排版规范与混合渲染参考（暖纸杂志人文风）

> 本文件仅在需要核对 **JSON 完整格式**、**字数防孤字红线**，或用 Nano Banana **焕新节日/季节插画**时按需读取。

## 1. 架构说明：为什么用混合引擎

纯扩散模型直接渲染 300+ 小号中文字符时，复杂汉字（如 `骤降`、`啰嗦`、`帧`、`筛`）易出现轻微笔画畸变，经微信压缩后更明显。

本技能将「视觉插画」与「中文排版」解耦：
- **品牌视觉资产**：保留定稿的暖纸杂志人文风配色系统与手绘布谷鸟透明 PNG（[../assets/bugu-bird.png](../assets/bugu-bird.png)）；
- **中文高清渲染**：由 [../scripts/render_poster.py](../scripts/render_poster.py) 调用系统原生矢量中文字体（`Songti SC` 宋体抬头 + `PingFang SC` 正文）与无头 Chrome 2x Retina 导出 **`1080×1920` 超清 PNG**（100% 零错字、1 秒出图、零配额消耗、超长自动撑高）。

## 2. 定稿视觉参数

- **画幅**：逻辑宽 `540px` × 最小高 `960px`，2x Retina 输出 **`1080×1920` px**（9:16 竖版）
- **纸底与边框**：暖米档案纸底 `#F9F5EB` + 微细纸纹噪点 + 暖沙边框 `#DED5C2`
- **配色体系**：
  - 抬头与板块标题：深墨绿 `#183E2E`
  - 核心数据与项目圆点：暖陶土红 `#C45830`
  - 导语文字：暖砖红 `#BE562E`
  - 正文文字：深浓缩咖啡墨色 `#26221E`
  - 「布谷说」卡片：浅暖米底 `#F0EADE` + 左侧 `4px` 深墨绿竖线

## 3. 结构化 JSON 输入格式

任意文本中用 `==内容==` 包裹的片段会自动渲染为**陶土红加粗高亮**（适合价格、百分比、帧率、Star 数等核心数据）。

```json
{
  "date_weekday": "2026.12.13 周日",
  "location_weather": "杭州余杭 · 阵雨 8~12℃",
  "lead": "Astra 把音视频吞进模型，长视频问答成本压到 $0.26",
  "industry": [
    {
      "title": "Astra 原生处理音视频",
      "body": "GPT-6.3 合并视频帧编码，按需提帧回看细节"
    },
    {
      "title": "Perplexity 接入 Astra",
      "body": "向 Max 用户开放，自测得分 ==84.6% (+6.7%)=="
    }
  ],
  "use_cases": [
    {
      "title": "1小时视频问答仅 ==$0.26==",
      "body": "LVBench 准确率 ==90.6%==，成本由 ==$5.11== 骤降"
    }
  ],
  "toolbox": [
    {
      "title": "Ponytail",
      "body": "约束智能体少写冗余代码（GitHub ==20.8万== Star）"
    }
  ],
  "bugu_insight": "选型先看最贵那一步能否被替换，别急着换整套工具链。",
  "bugu_action": "挑一条最长视频或最啰嗦提示词，实跑记录耗时与花费。",
  "footer_left": "AI圈那么吵，听布谷说重点。",
  "footer_right": "可选，省略时自动读取 ~/.config/bugu-daily-report/config.json"
}
```

## 4. 单行防孤字字数红线

| 字段 | 条数 | 推荐字数 | 编写要点 |
| :--- | :--- | :--- | :--- |
| `lead` | 1 句 | ≤ 28 字 | 全天最具冲击力的一句话看点 + 核心数字 |
| `industry[]` | 4~5 条 | `title` 8~12 字 + `body` 16~22 字（整条 ≤ 34 字） | 删去冗长来源括号与 URL，用 `==...==` 高亮硬核数字 |
| `use_cases[]` | 2~3 条 | `title` 8~12 字 + `body` 16~22 字（整条 ≤ 34 字） | 突出「谁/怎么做 + 量化结果」 |
| `toolbox[]` | 1 条 | 工具名 + 15~22 字 | 说明核心作用 + 亮点/Star 数 |
| `bugu_insight` | 1 句 | ≤ 30 字 | 去掉「明天见/转给同事」客套话，直给核心判断 |
| `bugu_action` | 1 句 | ≤ 30 字 | 保留可落地的 5 分钟微行动 |

## 5. 出图视觉质检清单

渲染完成后使用 `read_file` 检查 PNG：
1. 日期、星期、天气及所有核心数字与当日原文 100% 一致；
2. 无 1~2 字的孤行换行（如有则精简该条 2~3 字后重渲）；
3. 留白均衡、底部落款完整无截断；
4. 左上角布谷鸟资产与深墨绿宋体抬头显示清晰。

## 6. 可选：用 Nano Banana 焕新节日/季节布谷鸟插画

当用户希望更换左上角插画（如春节、中秋、冬至、周年庆特别版）时，仅生成**无文字纯插画**，再透明抠图替换 `assets/bugu-bird.png`：

```text
Minimalist botanical line-art editorial illustration of a cute cuckoo bird perched on a small twig,
drawn in deep forest green (#183E2E) ink lines with a warm terracotta (#C45830) chest accent,
centered on a clean solid flat pure white (#FFFFFF) background.
Optional seasonal touch: [e.g., tiny red lantern / autumn ginkgo leaf / snow branch].
Flat editorial magazine spot illustration style (Kinfolk / Monocle), crisp clean vector-like ink lines,
NO text, NO letters, NO border, NO frame, NO shadow.
```
