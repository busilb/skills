# WeChatDown 安装、macOS 凭据路径与排错参考

仅在首次部署、凭据失效排错或启用进阶导出（PDF / RAG / MySQL / OSS）时按需阅读。

## 1. 首次安装（macOS / Linux）

```bash
git clone https://github.com/jiantiankeji/WeChatDown.git ~/.local/share/WeChatDown
python3.12 -m venv ~/.local/share/WeChatDown/.venv
~/.local/share/WeChatDown/.venv/bin/pip install requests beautifulsoup4 lxml
# 验证离线解析引擎
cd ~/.local/share/WeChatDown && ./.venv/bin/python -m backend.app.cli --self-test
```

- 仅下载文章与分析规律只需 `requests`、`beautifulsoup4`、`lxml`（无需安装 `pymysql`、`oss2` 或构建前端）。
- 若需 PDF 导出，需本机已安装 Google Chrome 或 Microsoft Edge。
- 若需 Web 界面（`http://127.0.0.1:8765`），需 Node.js 18+ 在 `frontend/` 执行 `npm ci && npm run build`，再启动 `python -m backend.main`。

## 2. macOS 微信 4.x 凭据扫描机制

- **关键路径差异**：上游 `WeChatDown` 默认扫描 `~/Library/Containers/com.tencent.xinWeChat/Data/Library/Application Support/com.tencent.xinWeChat`，而 macOS 微信 4.1+ 的 Chromium `radium` 实际位于：
  `~/Library/Containers/com.tencent.xinWeChat/Data/Documents/app_data/radium/web/profiles`
- 本技能脚本会自动设置 `WECHAT_DL_SCAN_DIRS` 指向该目录，并对 `Favicons` 与 macOS Chromium Simple Cache（`Cache_Data/*_0`）执行**尾部倒序扫描**（新会话 `key` 追加在文件末尾，避开上游按历史命中频次排序导致旧 `key` 占满验活配额的问题）。
- **凭据有效期**：微信 `key` 通常在 **15–30 分钟** 后失效（验活返回 `ret=-3 errmsg=no session`）。刷新方法：在电脑微信中打开目标公众号的 **「全部消息 / 历史消息」** 或任意一篇文章，再重新运行脚本即可。
- **`biz_cache.json` 映射缓存**：首次通过最近打开缓存或文章链接解析出 `公众号名称 ↔ __biz` 后，脚本自动写入 `~/.local/share/WeChatDown/biz_cache.json`，后续直接用 `--name "<公众号名>"` 即可命中。

## 3. 防风控与常用参数

- **页间限速**：`mp_analyze.py` 默认页间延迟 `2.5s`（带随机抖动），`mp_batch.py` 默认篇间 `2.5s`、页间 `4.0s`。若遇到 `ret` 异常或「操作频繁」，调大 `--page-delay 6 --delay 4` 并稍等几分钟再试。
- **RAG 知识库打包**：在 `mp_batch.py` 传入 `--rag-export` 会调用 `WeChatDown` 内置打包逻辑，将下载目录整理为按批次切分的 Markdown 知识库上传包。
- **MySQL / OSS 同步**：在 `~/.local/share/WeChatDown/backend/data/db.env` 或 `oss.env` 配置后，传 `--sync-db` 可增量同步；切勿将 `backend/data/` 提交到任何 Git 仓库。
