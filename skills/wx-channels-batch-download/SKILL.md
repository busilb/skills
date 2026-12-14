---
name: wx-channels-batch-download
description: >-
  批量下载微信视频号视频及分析博主发布规律：支持批量分享链接下载、按博主昵称批量/增量下载，以及按博主昵称抓取作品发布时间与标题进行结构化特征分析，配套本机 wx_video_download 体检与 Karing 分流切换。当用户提供多个视频号链接、按视频号博主昵称下载或分析发布频率与标题特征、或切换 Karing 视频号分流时使用；不用于其他平台视频下载、普通微信消息操作或审查本技能本身。
---

# 微信视频号批量下载（wx-channels-batch-download）

面向本机已安装的 [wx_channels_download](https://github.com/ltaoo/wx_channels_download)（`wx_video_download`），通过本地 API（默认 `http://127.0.0.1:2022`）实现**批量链接**或**按博主昵称**的视频号下载与归档。

> 下文 `<SKILL_DIR>` 均指本 `SKILL.md` 所在目录；执行脚本时请使用绝对路径或先解析 `<SKILL_DIR>`，避免因当前工作目录不同导致找不到脚本。

## 依赖与前置条件

1. **Python 3.9+**（所有脚本仅使用标准库，无需安装第三方包）。
2. **本机 `wx_video_download` 服务**（默认 API `127.0.0.1:2022`、代理 `127.0.0.1:2023`，推荐固化在 `~/.local/share/wx_video_download/`）。
3. **微信 PC 端已登录并打开视频号**：`wxchannels:page` 需处于 `available` 状态。
4. **若使用 Karing / Clash TUN**：首次部署或遇代理异常时，再按需查阅 [references/api-and-karing.md](./references/api-and-karing.md)。

## 授权与安全边界

- **只读探测直接执行**：环境体检、搜博主、拉作品列表、`--dry-run` 预览可直接运行，无需重复询问。
- **博主歧义必确认**：按昵称搜索返回多个候选且无唯一精确匹配时，展示昵称、简介与地区，等用户确认 `username` 后再拉取下载。
- **大批量/覆盖前确认**：单次待下载超过 **5 条**、预估原画总大小超过 **500 MB**，或需使用 `--existing overwrite` 时，先输出预览清单（条数、画质、预估大小、目标目录）确认后再执行；若用户已明确指定数量并授权“直接下载”，沿用已有授权。
- **Karing 规则变更边界**：切换 Karing 分流会触发短暂重连（`karing://reconnect?background=true`）。若用户本轮未明确授权修改 Karing，先说明影响并确认后再执行 `--karing-proxy on|off`；脚本仅改动专用规则 `微信视频号-下载器代理`，改前自动备份。

## 标准工作流

### 1. 环境体检

```bash
python3 "<SKILL_DIR>/scripts/preflight.py" --json
```

按退出码处理：
- `0`（就绪）：进入步骤 2。
- `3`（下载器未运行）：告知用户启动本机 `wx_video_download`（首次在 macOS 需管理员权限安装证书，见 [references/api-and-karing.md](./references/api-and-karing.md)），暂停等待。
- `2`（下载器已运行，但 `wxchannels:page` 未连接）：
  - 若 `karing.mode == "direct"`，先向用户说明需切换 Karing 专用分流并短暂重连，获确认（或已有本轮授权）后执行 `python3 "<SKILL_DIR>/scripts/preflight.py" --karing-proxy on`；
  - 提示用户在电脑微信左侧重新点开「视频号」，回复后继续。

### 2. 解析目标或分析博主（三入口）

#### 入口 A：批量链接
支持聊天直接粘贴多条 `weixin.qq.com/sph/...` / `channels.weixin.qq.com/web/pages/feed?...` 链接，或传入 `.txt` / `.md` 文件。

```bash
# 大批量或需核对规格时先预览
python3 "<SKILL_DIR>/scripts/batch_download.py" --urls "<url1>" "<url2>" --dry-run
python3 "<SKILL_DIR>/scripts/batch_download.py" --url-file /path/to/links.txt --dry-run
```

#### 入口 B：按博主昵称批量/增量下载
1. 检索账号：
   ```bash
   python3 "<SKILL_DIR>/scripts/creator.py" search --keyword "<博主昵称>"
   ```
2. 拉取并筛选作品清单（默认自动跳过 `stickyTime > 0` 的置顶视频；如需包含置顶加 `--include-pinned`；支持 `--limit`、`--since YYYY-MM-DD`、`--keyword`）：
   ```bash
   python3 "<SKILL_DIR>/scripts/creator.py" list \
     --username "<v2_xxx@finder>" \
     --limit 20 \
     --output /tmp/wx_feeds.json
   ```

#### 入口 C：博主发布频率与标题特征结构化分析（只读，不下载视频）
输入博主昵称（精确匹配唯一账号时自动继续；存在歧义时退出码 `2` 并列出候选供确认）：
```bash
# 默认拉取最近 40 页（约 600 条）；需全量抓取传 --max-pages 0，可按 --since YYYY-MM-DD 限范围
python3 "<SKILL_DIR>/scripts/creator.py" analyze \
  --nickname "<博主昵称>" \
  --max-pages 40 \
  --export-csv /tmp/creator_videos.csv
```
自动输出：置顶清单、月度产能趋势与近期拐点、发布间隔中位数/断更、周内与小时分布、整点定时特征、核心标题字数、问句/数字/Emoji 占比、高频 `#话题`、《课程/栏目》、系列前缀、高频核心词与时长分布。若仅分析不下载，至此直接结合结构化数据向用户交付洞察报告并结束。

### 3. 执行批量下载

```bash
# 模式 A：按链接下载（默认按日期归档）
python3 "<SKILL_DIR>/scripts/batch_download.py" \
  --urls "<url1>" "<url2>" \
  --quality default \
  --existing skip

# 模式 B：按博主清单下载（自动按博主昵称建子目录，默认跳过已下载）
python3 "<SKILL_DIR>/scripts/batch_download.py" \
  --feeds-json /tmp/wx_feeds.json \
  --quality default \
  --existing skip
```

关键参数：
- `--output-dir <目录>`：默认 `~/Downloads/wx_channels/<博主昵称或YYYYMMDD>/`。
- `--quality`：`default`（默认，通常为 720P 如 `xWT111`）、`original`（1080P 原画）、`highest`（最高码率转码规格）或具体规格名。
- `--existing`：`skip`（默认，支持断点续传与增量同步）、`duplicate`、`overwrite`。
- `--retry-failed <download_manifest.json>`：仅重试上次清单中的失败项。

### 4. 验证与收尾

1. 检查 `<output-dir>/download_manifest.json` 与脚本输出，确认完成文件均存在且体积大于 0。
2. 向用户汇报成功/跳过/失败数量、归档目录与本地文件路径；如有失败项说明原因及是否重试。
3. **Karing 收尾提醒**：若用户准备退出 `wx_video_download`，提醒可执行 `python3 "<SKILL_DIR>/scripts/preflight.py" --karing-proxy off` 切回直连，避免电脑微信视频号断连。

## 按需资料

- 首次安装、Karing / Clash TUN 协同配置、API 字段速查及故障排查（微信 4.2.x、旧版 SunnyNet 证书等）：仅在首次部署或排错时读取 [references/api-and-karing.md](./references/api-and-karing.md)。
