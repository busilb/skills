# 钉钉数据源规范与初始化指南（布谷AI早报）

> 本文件仅在**首次初始化配置**、**群会话 ID 失效**，或遇到 **`⚠️ 未送达` / 同日多版** 边界情况时按需读取。

## 1. 本机配置文件（不提交到 Git 仓库）

在 `~/.config/bugu-daily-report/config.json` 维护你的个人配置（可复制 [../assets/config.example.json](../assets/config.example.json) 修改）：

```json
{
  "dingtalk_profile": "<corpId:userId，可留空使用 dws 当前默认账号>",
  "dingtalk_group_name": "<钉钉来源群名称>",
  "dingtalk_conversation_id": "<openConversationId>",
  "wechat_target_group": "<微信目标群名称>",
  "footer_left": "AI圈那么吵，听布谷说重点。",
  "footer_right": "<你的社群落款>"
}
```

### 首次获取 `dingtalk_profile` 与 `dingtalk_conversation_id`

1. 查看当前已登录的钉钉 Profile：
   ```bash
   dws profile list --format json
   ```
2. 按群名关键词检索目标群，提取 `openConversationId`（若返回多个候选群，必须列出让用户确认，不得擅自猜选）：
   ```bash
   dws chat search --query "<群名核心词>" --limit 20 --cursor 0 --format json
   ```
3. 确认后写入 `~/.config/bugu-daily-report/config.json` 并收紧权限（`chmod 600`）。

## 2. 拉取最新消息命令

```bash
dws chat +chat-messages \
  --group "<dingtalk_conversation_id>" \
  --limit 20 \
  --direction older \
  --format json
```

返回 JSON 中 `messages` 数组按时间倒序排列（最新在前），每条含 `createTime`、`sender`、`text`。

## 3. 干扰消息过滤与多版本处理

来源群中除正式早报外，常见以下干扰消息：
1. **推送失败告警**：`⚠️ 布谷AI早报 MM.DD 未送达：校验未通过 / 推送失败。今日暂停推送。`
2. **测试或系统消息**：含 `test`、`自测`、机器人欢迎语等；
3. **同群其他日报**：不含 `布谷AI早报` 标题的监控或知识库日报。

### 有效早报判定标准（同时满足）
- `text` 包含 `布谷AI早报`；
- `text` **不包含** `未送达`；
- `text` 包含 `行业动态`（或 `布谷说`）。

### 延迟补发与同日多版规则
- 计划推送时间通常为 08:00，但实测存在「08:00 触发 `⚠️ 未送达` 后中午补发」以及「凌晨草稿 + 08:00 正式版」两类情况；
- 因此**不得写死过滤 `08:00` 时间戳**，应按标题中的日期（`YYYY.MM.DD`）匹配当日，并取 `createTime` 最新的一条；
- 若今日尚无有效早报，明确告知用户并展示最近一条 `⚠️ 未送达` 告警时间与原因，由用户决定稍后重试或改用最近一期历史早报。

## 4. 早报原文常见栏目结构

标题可能是 `##`/`###` 或加粗 `**...**`，常见 7 个区块：
1. 抬头：`🐦 布谷AI早报 ｜ YYYY.MM.DD 周X`
2. 天气：`📍 城市区域 · 天气 温度区间`
3. 导语：紧跟天气的 1 句核心看点
4. `📡 行业动态`：4~5 条新闻
5. `🧩 应用场景`：2~3 条落地案例
6. `🧰 今日工具箱`：1 个开源项目或工具
7. `🐦 布谷说`：趋势总结 + 5 分钟行动建议 + 底部 Slogan
