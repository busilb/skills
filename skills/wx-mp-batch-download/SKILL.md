---
name: wx-mp-batch-download
description: >-
  基于本机 WeChatDown 批量获取、归档并分析微信公众号文章：支持按公众号名称/__biz/文章链接批量下载（Markdown/HTML/TXT/PDF 及 RAG 知识库打包），以及拉取公众号历史文章发布时间与标题进行结构化特征分析。当用户要求批量下载公众号文章、分析某个公众号的发布频率与标题特征、或刷新本机微信文章抓取凭据时使用；不用于微信视频号下载、普通微信聊天操作或审查本技能本身。
---

# 微信公众号文章批量获取与分析（wx-mp-batch-download）

封装本机 [jiantiankeji/WeChatDown](https://github.com/jiantiankeji/WeChatDown) 能力，自动适配 macOS 微信 4.x `radium` 凭据路径，支持**单篇/批量文章链接下载**、**公众号历史文章批量归档**及**公众号发布频率与标题结构化分析**。

> 下文 `<SKILL_DIR>` 指本 `SKILL.md` 所在目录；所有脚本内置 `.venv` 自动切换，直接用 `python3 "<SKILL_DIR>/scripts/..."` 执行即可。

## 依赖与前置条件

1. **本机 `WeChatDown` 环境**：默认位于 `~/.local/share/WeChatDown`（可通过 `WECHATDOWN_DIR` 覆盖），内置 Python 3.10+ 虚拟环境（`requests`、`beautifulsoup4`、`lxml`）。未部署或需排错时再查阅 [references/wechatdown-guide.md](./references/wechatdown-guide.md)。
2. **微信 PC 端有效会话凭据（`uin` / `key` / `pass_ticket`）**：微信客户端浏览公众号文章或「全部消息」后写入本机缓存，有效期通常为 **15–30 分钟**；失效（`ret=-3 no session`）时只需在电脑微信重新打开目标公众号任意文章或「全部消息」即可刷新。
3. **目标 `__biz` 定位**：支持三种方式——① 传文章/主页链接自动提取；② 传 `--biz`；③ 传 `--name "<公众号名>"`（优先查本机 `biz_cache.json`，其次自动扫描微信最近打开的公众号缓存并核验昵称）。

## 授权与安全边界

- **只读操作直接执行**：环境体检、凭据验活、`--dry-run` 预览与 `mp_analyze.py` 仅拉取元数据（不写文章正文），可直接运行。
- **批量下载前确认**：单次计划下载正文超过 **10 篇**、开启 PDF/全图片导出、或触发 MySQL/OSS 外部写入（`--sync-db`）前，先说明篇数、格式与目标目录并获得用户确认；若用户本轮已明确指定数量与格式则沿用授权。
- **凭据与隐私红线**：绝不向终端、日志、报告或 Git 仓库明文回显 `uin`、`key`、`pass_ticket` 或数据库/OSS 密钥。

## 标准工作流

### 1. 环境与凭据体检（必做）

```bash
python3 "<SKILL_DIR>/scripts/preflight.py" --json
# 若已知目标公众号名，可一并检查是否已缓存或近期打开过
python3 "<SKILL_DIR>/scripts/preflight.py" --name "<公众号名>" --json
```

按退出码处理：
- `0`（环境与活凭据均就绪）：进入步骤 2。
- `3`（`WeChatDown` 或 `.venv` 未安装）：按 [references/wechatdown-guide.md](./references/wechatdown-guide.md) 引导安装或经确认后自动部署。
- `2`（本机无有效凭据，全部返回 `no session`，或尚未定位目标公众号 `__biz`）：
  - 明确提示用户在**电脑微信**中打开目标公众号（点击「全部消息」或任意一篇文章，也可直接复制 1 条文章链接发给助手），回复后继续。

### 2. 选择执行入口（三入口）

#### 入口 A：批量文章链接下载（无需历史列表凭据，单篇链接可直接抓取）
```bash
python3 "<SKILL_DIR>/scripts/mp_batch.py" \
  --urls "<url1>" "<url2>" \
  --format md \
  --out ~/Downloads/wx_mp/articles
# 或从文件提取链接：--url-file /path/to/links.txt
```

#### 入口 B：按公众号名称 / `__biz` / 任意文章链接批量下载历史文章
```bash
# 先预览匹配篇数与标题（--dry-run 不落盘）
python3 "<SKILL_DIR>/scripts/mp_batch.py" \
  --name "<公众号名>" \
  --since 2026-01-01 \
  --max-pages 3 \
  --dry-run

# 确认后正式下载（默认 Markdown + 断点续传 --resume）
python3 "<SKILL_DIR>/scripts/mp_batch.py" \
  --name "<公众号名>" \
  --since 2026-01-01 \
  --max-pages 3 \
  --format md \
  --resume
```
常用可选参数：`--biz <__biz>`、`--url <任一文章链接>`、`--until YYYY-MM-DD`、`--keywords "词1,词2"`、`--original-only`、`--no-images`、`--layout rag|classic`、`--rag-export`、`--out <目录>`。

#### 入口 C：公众号发布频率与标题特征结构化分析（只读，不下载正文/图片）
```bash
python3 "<SKILL_DIR>/scripts/mp_analyze.py" \
  --name "<公众号名>" \
  --max-pages 30 \
  --export-csv /tmp/mp_articles.csv
# 也可传 --biz <__biz> 或 --url <任一文章链接>；全量抓取传 --max-pages 0
```
自动输出：月度发布趋势与近期产能拐点、推送间隔中位数/最大断更、每次群发篇数（头条 vs 次条占比）、周内与小时推送窗口、整点定时特征、原创占比、核心标题字数与问句/数字/冒号/Emoji 风格、高频《专栏/课程》、去碎片高频核心词及最新 5 篇文章；支持 `--json`、`--report-out`、`--export-csv`。

### 3. 验证与交付

- **下载类任务**：核对输出目录中的 Markdown/HTML 文件数量、非空体积与 `_index` 索引，向用户汇报成功/跳过/失败统计及可点击目录路径。
- **分析类任务**：基于 `mp_analyze.py` 的结构化统计（切忌仅凭估算），结合 CSV/JSON 输出给出清晰洞察与可点击导出文件路径。

## 按需资料

- `WeChatDown` 安装、macOS 微信 4.x 凭据扫描路径、防风控限速、RAG 打包与 MySQL/OSS 配置：仅在首次部署或排错时读取 [references/wechatdown-guide.md](./references/wechatdown-guide.md)。
