---
name: bugu-daily-report
description: >-
  拉取钉钉群每日「布谷AI早报」，提炼并渲染为高清手机端日报海报，经用户确认后通过 macOS 桌面微信发送至指定微信群。
  当用户要求生成、预览或发送布谷日报 / 布谷AI早报 / 每日AI早报海报到微信群时使用；不用于普通钉钉群聊查询、非早报类配图设计或审查本技能本身。
---

# 布谷日报生图发送微信群（bugu-daily-report）

端到端完成：**钉钉取早报 → 结构化提炼 → 原生矢量高清渲染（1080×1920 PNG）→ 预览确认 → macOS 桌面微信发图**。

## 适用范围与运行配置

- **平台依赖**：钉钉拉取（`dws`）与海报渲染（`python3` + Chrome/Chromium）可独立完成；桌面微信自动发图仅限 **macOS WeChat 4.x**（需开启系统「辅助功能」与「屏幕与系统音频录制」权限）。若微信未运行或非 macOS 环境，仍应完成前两步并交付本地高清 PNG 供用户手动转发。
- **本机配置（不入库）**：个人/组织标识存放于 `~/.config/bugu-daily-report/config.json`（字段见 [assets/config.example.json](assets/config.example.json)）。若文件缺失或 `dingtalk_conversation_id` 为空，按 [references/dingtalk-source.md](references/dingtalk-source.md) 先通过 `dws` 检索并由用户确认后写入本机配置。
- **脚本路径约定**：下文 `scripts/...` 均相对于本 Skill 根目录解析（不写死全局安装目录）。

## 按需资料路由

仅在对应条件满足时读取，常规执行无需全量预加载：

| 场景 | 读取资料 |
| :--- | :--- |
| 首次初始化配置、群 ID 失效、或当日出现 `⚠️ 未送达`/多版消息需要排查 | [references/dingtalk-source.md](references/dingtalk-source.md) |
| 需要核对渲染 JSON 完整字段、单行防孤字字数红线、或用 Nano Banana 焕新节日布谷鸟插画 | [references/image-prompt-template.md](references/image-prompt-template.md) |

## 入口模式与授权边界

按用户本轮意图决定停在哪一步，不把单步需求强绑全流程：

- **仅出图 / 预览**：执行第 1–2 步，展示本地 PNG 预览后即结束。
- **测试发图（如「先发文件传输助手」）**：执行第 1–2 步后，向指定测试会话发送。
- **完整发群（默认）**：执行第 1–2 步 → **第 3 步发图给用户确认** → 用户明确确认后执行第 4 步。
  - **不可跳过硬约束**：脚本内置的 Apple Vision OCR 下拉框「群聊/功能」定位与右侧会话标题核验永不跳过。
  - **发前确认豁免**：仅当用户在本轮明确说明「无需预览直接发群」时，才允许跳过第 3 步人工停顿。

---

## 标准流程

### 1. 读取配置并拉取最新「布谷AI早报」

读取 `~/.config/bugu-daily-report/config.json` 获取 `dingtalk_conversation_id`（及可选 `dingtalk_profile`），执行只读查询：

```bash
dws chat +chat-messages \
  --group "<dingtalk_conversation_id>" \
  --limit 20 --direction older --format json
```
（若多组织环境需指定账号，追加 `--profile "<dingtalk_profile>"`。）

筛选规则：
- 仅匹配同时包含 `布谷AI早报` 与 `行业动态`、且不含 `未送达` 的消息；
- 优先取**今日日期**中 `createTime` 最新的一条（兼容 08:00 校验失败后延迟补发及同日多版）；
- 若今日尚无有效早报，**立即停止**并向用户汇报现状（含看到的 `⚠️ 未送达` 告警时间），询问是稍后重试还是改用最近一期历史早报，禁止擅自用昨日替代今日。

### 2. 提炼结构化 JSON 并渲染超清 PNG

1. 将原文提炼为紧凑的手机端 JSON（写入临时目录或当前对话 scratch 目录），核心数字用 `==...==` 标记为陶土红高亮：
   - 顶层字段：`date_weekday`、`location_weather`、`lead`（≤28字）、`industry`（4~5条 `title`+`body`）、`use_cases`（2~3条）、`toolbox`（1条）、`bugu_insight`、`bugu_action`；`footer_left` / `footer_right` 可省略，默认读取本机配置。
   - 删去冗长来源括号与长 URL，单条控制在 ~34 字内，保证 1 行清爽可读、不编造数据。
2. 运行本地渲染器（复用 [assets/bugu-bird.png](assets/bugu-bird.png) 暖纸杂志人文风，自动测高不截断）：
   ```bash
   <skill_dir>/scripts/render_poster.py \
     --input "<report_YYYYMMDD.json>" \
     --output "<output_dir>/bugu_daily_YYYYMMDD.png"
   ```
3. **出图视觉自检**：用 `read_file` 查看生成的 PNG，核对日期/核心数字与原文一致、无 1~2 字孤行换行、无裁切。若有孤行换行，精简对应条目 2~3 字后重渲一次。

### 3. 向用户展示预览并等待确认

展示生成的 PNG（附本地文件链接），同时给出简洁确认摘要：
- 日报日期与期数
- 待发送微信目标群（来自配置 `wechat_target_group` 或用户指定会话）

等待用户明确回复确认后再进入第 4 步。

### 4. 发送至 macOS 桌面微信

```bash
# 可选预检：核验微信在线、辅助功能与屏幕录制权限及图片可读
<skill_dir>/scripts/send_wechat_image.sh \
  --image "<output_dir>/bugu_daily_YYYYMMDD.png" \
  --dry-run

# 正式发送（省略 --chat 时自动读取本机配置 wechat_target_group；联调传 --chat "文件传输助手"）
<skill_dir>/scripts/send_wechat_image.sh \
  --image "<output_dir>/bugu_daily_YYYYMMDD.png" \
  --send
```

仅粘贴到输入框由用户手动回车时，改用 `--paste-only`。

---

## 常见异常与降级处理

| 现象 / 退出码 | 处理方式 |
| :--- | :--- |
| `dws` 认证失败 | 运行 `dws auth status --format json` 排查，引导用户重新 `dws auth login` |
| `render_poster.py` 找不到 Chrome | 提示安装 Chrome/Chromium 或设置环境变量 `BUGU_CHROME_BIN` 指向可执行文件 |
| `send_wechat_image.sh` exit 1（微信未运行） | 保留并交付本地高清 PNG，提示用户打开并登录微信后重试或手动发送 |
| `send_wechat_image.sh` exit 3（权限未开） | 引导用户在 macOS「系统设置 → 隐私与安全性」开启「辅助功能」和「屏幕与系统音频录制」（勾选宿主 Agent 应用及拉起它的守护进程）；交付本地 PNG 不阻塞 |
| `send_wechat_image.sh` exit 6（OCR 未匹配 / 安全中止） | 脚本已自动按 `Esc` 中止未发送；展示 stderr 中的 OCR 识别片段，核对目标群名是否变更 |

## 完成条件

- **仅出图模式**：已拉取目标日期有效早报、渲染出经 `read_file` 核验无误的 PNG，并将预览与文件路径交付用户。
- **发群模式**：在满足出图标准的基础上，经用户确认（或本轮显式免确认）后 `send_wechat_image.sh --send` 返回 `SENT_OK` 且退出码为 0；若发送环境受阻，已如实报告阻塞原因并交付本地高清 PNG。
