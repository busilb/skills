---
name: wx-moments-export
description: >-
  基于本机 weflow-cli 导出并结构化分析微信朋友圈：支持按好友备注/昵称或 wxid 导出朋友圈归档（Markdown/HTML/CSV/JSON 及媒体），并对发布频率、时间窗口、内容形态、私域转化文案与互动特征进行本地零 Token 统计分析（同时兼容分析已有 JSON 导出包）。当用户要求导出指定好友或全部微信朋友圈、分析某人朋友圈发布规律与文案特征、或检查 weflow-cli 环境状态时使用；不用于微信视频号/公众号抓取、发送微信消息或审查本技能本身。
---

# 微信朋友圈导出与结构化分析（wx-moments-export）

封装本机 [zhuobichen/weflow-cli](https://github.com/zhuobichen/weflow-cli) 的只读 `sns` 能力，在零大模型视觉 Token 消耗下完成**好友朋友圈导出**与**发布频率/文案转化特征结构化分析**；同时支持直接分析已导出的 JSON 文件（兼容 `weflow-cli`、`WeChatDataAnalysis`、`drriguz/wechat_sns_export`）。

> 下文 `<SKILL_DIR>` 指本 `SKILL.md` 所在目录；所有脚本仅使用 Python 3.9+ 标准库。

## 依赖与前置条件

1. **`weflow-cli`（Node.js 22.13+）及自管 Python/`sqlcipher3` 环境**：已通过 `npm install -g weflow-cli && weflow-cli setup` 安装。
2. **一次性数据库密钥配置**：`weflow-cli` 仅以只读方式读取本机已解密通道的 `sns.db`。macOS 上因 SIP/Hardened Runtime 限制，密钥需由用户自行按官方指引完成一次性配置（详见 [references/weflow-macos-setup.md](./references/weflow-macos-setup.md)），**Agent 绝不自动修改 SIP、重签微信或静默读取系统凭据**。
3. **本地缓存落盘前提**：`weflow-cli` 不联网抓取朋友圈，仅读取本机 `sns.db` 中已缓存的动态。若目标好友缺少历史动态，需由用户在电脑微信打开该好友朋友圈并向下翻页刷新，使数据写入 `sns.db`。

## 授权与安全边界

- **只读检查与分析直接执行**：`preflight.py`、查好友 `find-user`、对已有 JSON 跑 `moments_analyze.py` 均为纯本地只读操作，可直接执行。
- **好友歧义必确认**：按备注/昵称搜索匹配到多个好友且无唯一精确匹配时，列出候选（备注、昵称、`wxid`、是否有朋友圈缓存），等用户确认后再导出。
- **全量/含媒体导出前确认**：导出全部好友（`--all`）或开启 `--media` 落地大量图片/视频前，说明导出范围与目标目录并确认；若用户本轮已明确指定好友及导出要求，沿用授权。
- **零明文密钥泄露**：严禁在终端输出、分析报告或 Git 仓库中回显 `decryptKey`、`favPassphrase` 或个人敏感信息。

## 标准工作流

### 1. 环境与密钥体检（读取本机库时必做）

```bash
python3 "<SKILL_DIR>/scripts/preflight.py" --json
```

按退出码分支：
- `0`（就绪）：进入步骤 2。
- `3`（缺少 `weflow-cli` 或 `sqlcipher3`）：指引执行 `npm install -g weflow-cli && weflow-cli setup`，或参考 [references/weflow-macos-setup.md](./references/weflow-macos-setup.md)。
- `2`（`weflow-cli` 已就绪但尚未配置数据库密钥）：输出 `nextSteps` 指引用户自行完成一次性密钥配置（如 `weflow-cli config set decryptKey <64位密钥>` + `weflow-cli init`），暂停等待；若用户已持有现成导出的 `posts.json` / `sns_export.json`，可直接跳至入口 C 分析，无需等待密钥。

### 2. 三入口操作

#### 入口 A：按好友备注/昵称检索并导出朋友圈
1. 查找好友并核验是否已有本地朋友圈缓存：
   ```bash
   python3 "<SKILL_DIR>/scripts/moments_export.py" find-user --keyword "<好友备注或昵称>"
   ```
2. 导出归档（默认输出至 `~/Downloads/wx_moments/<好友名>/`，生成 `index.html`、`posts.json`、`posts.csv`、`posts.md`）：
   ```bash
   python3 "<SKILL_DIR>/scripts/moments_export.py" export \
     --user "<好友备注或昵称>" \
     --since 2026-01-01 \
     --with-comments
   ```
   可选：`--wxid <wxid>`、`--until YYYY-MM-DD`、`--limit <N>`、`--media`（落盘图片/视频）、`--out <目录>`、`--all`。

#### 入口 B：直接分析本机库中指定好友的朋友圈（不落盘媒体）
```bash
python3 "<SKILL_DIR>/scripts/moments_analyze.py" \
  --user "<好友备注或昵称>" \
  --with-comments \
  --export-csv ~/Downloads/wx_moments/moments_analysis.csv \
  --report-out ~/Downloads/wx_moments/moments_report.md
```

#### 入口 C：分析已导出的朋友圈 JSON 文件或目录（离线零依赖）
```bash
python3 "<SKILL_DIR>/scripts/moments_analyze.py" \
  --input /path/to/posts.json \
  --author-filter "<可选好友名过滤>" \
  --export-csv /tmp/moments.csv \
  --report-out /tmp/moments_report.md
```

### 3. 验证与交付

1. 核对导出的 `posts.json` / `posts.md` / `posts.csv` 与分析报告文件均存在且条数非零；若条数为 0，提醒用户在电脑微信打开该好友朋友圈向下滚动刷新后再重跑。
2. 向用户交付：样本条数与时间跨度、内容形态占比、发布频率与近期拐点、黄金时段/直播预热窗口、文案长度与行动号召特征、高频核心词，以及所有可点击本地文件路径。

## 按需资料

- `weflow-cli` 安装、macOS 一次性密钥获取路径对比、`sns.db` 刷新原理与两张表差异：仅在首次配置或排错时读取 [references/weflow-macos-setup.md](./references/weflow-macos-setup.md)。
