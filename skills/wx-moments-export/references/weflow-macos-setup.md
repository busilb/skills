# weflow-cli 安装、macOS 密钥配置与 sns.db 刷新说明

仅在首次部署、配置一次性数据库密钥或排查空结果时查阅。

## 1. 安装底座（Node.js 22.13+ & Python 3.9+）

```bash
npm install -g weflow-cli
weflow-cli setup      # 创建 ~/.weflow-cli/venv 并安装 sqlcipher3 等依赖
weflow-cli check --report
```

## 2. macOS 微信 4.x 一次性数据库密钥配置

macOS 微信 4.x 数据库采用 SQLCipher v4 加密，受 SIP + Hardened Runtime 保护；`weflow-cli` 不自动修改系统安全设置，需由用户自行完成一次密钥获取（任选其一，配好后后续永久只读秒查）：

- **方式 A（`weflow-cli` 官方捕获）**：在 macOS 恢复模式临时执行 `csrutil disable` 后重启，运行：
  ```bash
  weflow-cli capture-passphrase   # 按提示在微信中退出登录 → 重新登录一次
  weflow-cli init
  weflow-cli sessions --json      # 验证能列出会话即成功
  ```
  完成后建议回恢复模式重新开启 `csrutil enable`。
- **方式 B（从 Windows 复制同一微信账号密钥）**：若同一微信号也在 Windows 端登录并提取过 64 位 hex `decryptKey`，可直接在 Mac 写入：
  ```bash
  weflow-cli config set decryptKey <64位hex密钥>
  weflow-cli init
  weflow-cli sessions --json
  ```
- **方式 C（不关 SIP 的独立工具）**：参考 [LifeArchiveProject/WeChatDataAnalysis](https://github.com/LifeArchiveProject/WeChatDataAnalysis) 的 macOS `macos-key-extractor` 文档，获取 64 位口令后再按方式 B 写入 `weflow-cli`；或直接用其导出 JSON 后走本技能的 `moments_analyze.py --input <json>` 离线分析。

> 之前失败过可先执行 `weflow-cli config forget-keys --yes` 清理旧状态再重来。

## 3. 朋友圈数据刷新原理（`SnsTimeLine` vs `SnsTopItem_1`）

- `weflow-cli` **纯只读本地 `sns.db`**，不会主动向微信服务器拉取新朋友圈。
- 想导出某个好友（如「云鹤（每晚九点直播）」）更早的历史朋友圈：先在电脑微信进入该好友的**朋友圈主页**，一路向下滚动加载到底，等客户端落盘到 `sns.db` 后再运行导出或分析脚本。
- 若发现 `sns stats` 总数增加但 `sns timeline` 最新动态没变，是因为 `SnsTopItem_1`（仅元数据）先落盘而 `SnsTimeLine`（含正文 XML）尚未展开加载；在微信朋友圈列表点开/刷新对应动态即可同步写入 `SnsTimeLine`。
