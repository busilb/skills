# 本地 API、首次安装与 Karing/Clash 协同参考

仅在首次部署、代理冲突排错或调整参数时按需查阅。

## 1. 首次安装与固定路径（macOS）

1. 从上游仓库 [ltaoo/wx_channels_download/releases](https://github.com/ltaoo/wx_channels_download/releases) 下载对应平台构建包（Apple Silicon 选 `darwin_arm64`），核对官方 SHA-256 校验值。
2. 建议将解压后的 `wx_video_download`、`config.yaml`、`LICENSE` 放到固定目录（如 `~/.local/share/wx_video_download/`），避免清理 `~/Downloads` 时误删。
3. **首次运行**：因上游签名证书过期且需写入根证书，先在系统设置「隐私与安全性」放行后，使用 `sudo ./wx_video_download` 运行一次完成根证书安装。
4. **后续运行**：若已配置 `proxy.system: false`（与 Karing/Clash 协同），证书装好后可直接以普通用户 `./wx_video_download` 启动，避免下载文件属主为 `root`。

## 2. Karing（TUN 模式）协同配置

`wx_video_download` 拦截微信视频号仅需两个域名：`channels.weixin.qq.com`、`res.wx.qq.com`。

- **下载器配置（`config.yaml` 或 `POST /api/config`）**：
  ```yaml
  proxy:
    system: false
    upstreamProxy: "http://127.0.0.1:3065"  # 指向 Karing mixed_in_direct 直连端口，杜绝代理回环
  ```
- **Karing 侧**：
  - 使用 `python3 scripts/preflight.py --karing-proxy on` 可自动备份并配置自定义节点 `wx_video_download`（`127.0.0.1:2023`）和专用分流组 `微信视频号-下载器代理`，再通过 `open "karing://reconnect?background=true"` 热重载。
  - 停止使用下载器后，执行 `python3 scripts/preflight.py --karing-proxy off` 切回 `direct_out`。
- **Clash 侧**：将 `proxy.system` 设为 `false`，在 Global Extend Script 中添加 `PROCESS-NAME,wx_video_download,DIRECT` 与 `DOMAIN,channels.weixin.qq.com` / `DOMAIN,res.wx.qq.com` 转发到 `127.0.0.1:2023`（可配 fallback 到 `DIRECT`）。

## 3. 核心本地 API 速查（默认 `http://127.0.0.1:2022`）

| 接口 | 方法 | 用途与关键字段 |
|---|---|---|
| `/api/status` | GET | 检查 `data.api.listening`、`data.proxy.listening` 与版本 |
| `/api/proxy/certificate/status` | GET | 检查当前生效根证书及 `trusted` 状态 |
| `/api/scraper/platform/status` | GET | 检查 `wxchannels:page` / `wxchannels:sph` 是否 `available: true` |
| `/api/scraper/fetch` | POST | 提交分享链接抓取 `{"url": "...", "force_refresh": false}`，返回 `data.id` |
| `/api/scraper/job?id=<id>` | GET | 轮询抓取结果；视频对象位于 `data.output.result.data.object` |
| `/api/channels/contact/search?keyword=...` | GET | 按昵称搜索博主，返回 `data.data.infoList[].contact.username` |
| `/api/channels/contact/feed/list?username=...&next_marker=...` | GET | 拉取博主视频列表（`data.data.object[]`），翻页看 `continueFlag` 与 `lastBuffer`；置顶视频带正整数 `stickyTime` 字段并排在最前，其余普通视频严格按 `createtime` 倒序 |
| `/api/v1/download_task/create` | POST | 创建下载任务：`content` 传视频 `object`，`build_from_fetch: true`、`download_dir`、`config.spec`（省略=默认，`"original"`=原画）、`config.existing_action`（`skip`/`duplicate`/`overwrite`） |
| `/api/v1/download_task/detail?id=<id>` | GET | 查询任务状态：`5`=完成、`6`=失败、`7`=取消 |

## 4. 常见故障速查

| 现象 | 原因 | 处理方式 |
|---|---|---|
| `please initialize the client socket connection first` | 微信视频号页面尚未连上代理 | 确认 Karing 分流已开启，关闭旧视频号窗口并在电脑微信重新打开「视频号」 |
| 微信 4.2.x 打开视频号仍无注入/连接 | 微信新版 `handleFinder` 开关变化 | 退出微信，备份微信数据目录内 `engineConfig.json`，将 `featureSwitch.handleFinder` 设为 `false` 后重启微信 |
| 证书告警：旧版 `SunnyNet` 存在安全风险 | 复用了本机历史 SunnyNet 证书 | 在 `http://127.0.0.1:2022` 设置中卸载旧证书并替换为本机新生成证书 |
| 关掉下载器后电脑微信视频号打不开 | Karing 仍将视频号域名指向 `127.0.0.1:2023` | 执行 `python3 scripts/preflight.py --karing-proxy off` 切回直连 |
| 下载文件属主为 `root` | 下载器是以 `sudo` 启动的 | 证书装好且 `proxy.system: false` 后，改用普通用户直接运行 `./wx_video_download` |
