# busilb's Personal Agent Skills

个人 AI Agent Skills 仓库，参考 [anthropics/skills](https://github.com/anthropics/skills) 与开放标准 [Agent Skills Spec (agentskills.io)](https://agentskills.io) 构建，用于统一沉淀、版本管理与跨平台复用个人高频工作流。

兼容 **Google Antigravity**、**Claude Code**、**Cursor**、**Gemini CLI** 等支持 `SKILL.md` 渐进式加载标准的 AI Agent。

---

## 仓库结构

```text
skills/
├── .claude-plugin/
│   └── marketplace.json        # Claude Code 插件市场清单（支持分组安装）
├── .agents/
│   └── skills.json             # Antigravity Skill 声明清单
├── skills/                     # 扁平化 Skill 目录（每个子目录为一个独立 Skill）
│   ├── engineering-line-drawing/
│   │   ├── SKILL.md
│   │   └── references/
│   │       ├── prompt-templates.md
│   │       └── sketchnote-yellow-templates.md
│   └── skill-optimizer/
│       ├── SKILL.md
│       ├── README.md
│       ├── LICENSE             # CC BY-NC-SA 4.0（同步自 chujianyun/skills）
│       ├── assets/
│       └── references/
├── spec/
│   └── agent-skills-spec.md    # Skill 编写与目录规范说明
├── template/
│   └── SKILL.md                # 新建 Skill 起步模板
├── scripts/
│   └── sync-local.sh           # 一键同步仓库 Skills 到本机 Agent 全局目录
├── LICENSE
└── README.md
```

---

## 已收录 Skills

| Skill | 分类 | 简介 | 来源 / 协议 | 入口 |
| :--- | :--- | :--- | :--- | :--- |
| **`engineering-line-drawing`** | Visual & Design | 16:9 纯白背景技术与知识配图生成，内置双风格按需加载预设：① `engineering`（苹果/特斯拉设计手稿风、精细工程图纸线条 + 淡蓝/淡绿/淡橙高透明水彩点缀）；② `sketchnote-yellow`（极简黑白简笔画 + 暖黄高亮知识卡片风）。 | Original (MIT) | [SKILL.md](./skills/engineering-line-drawing/SKILL.md) |
| **`qwenwork-visual-style`** | Visual & Design | 千问办公启发的独立浅色风格：白底、深色大字、克制亮绿，适用于 PPT、讲者名片、流程图和网页样稿，含 Before／After 案例证据页、中英提示词模板与交付检查。 | Original (MIT)，非官方品牌规范 | [SKILL.md](./skills/qwenwork-visual-style/SKILL.md) |
| **`qingfeng-consulting-slides`** | Visual & Design | 青锋咨询电商管理咨询 16:9 PPT 与知识晶体思维模型风格（深海炭蓝 `#1B365D` + 克制锋芒橙 `#E85D04` + 浅雾灰 `#F7F8FA`），内置 BEST 关键元素路由（1/2/3+ 元素 → 6 类结构 → 10 种几何图形）、2–4 字神标签规范，并支持 4K HTML+SVG 锐利渲染与少字版 Nano Banana 3 生图双轨。 | Original (MIT) | [SKILL.md](./skills/qingfeng-consulting-slides/SKILL.md) |
| **`skill-optimizer`** | Skill Engineering | 审查和优化已有 Skill，覆盖触发精度、指令必要性、按需加载、授权边界、设计模式评审与验证收尾。 | Synced from [chujianyun/skills](https://github.com/chujianyun/skills/tree/main/skills/skill-optimizer) (CC BY-NC-SA 4.0) | [SKILL.md](./skills/skill-optimizer/SKILL.md) |
| **`qwenwork-learning-qa`** | Workplace Productivity | 千问办公新人学习与答疑。包含五关学习路线、模拟练习和官方学院公开指南导航，不执行真实业务。 | Original (MIT)，官方学院资料仅链接 | [SKILL.md](./skills/qwenwork-learning-qa/SKILL.md) |
| **`customer-success-story`** | Workplace Productivity | 撰写、改写和审查客户成功案例，串起客户的旧流程、关键转折与可核验结果；素材不足时生成访谈提纲。 | Original (MIT) | [SKILL.md](./skills/customer-success-story/SKILL.md) |
| **`bugu-daily-report`** | Workplace Productivity | 通过 `dws` 拉取钉钉群每日「布谷AI早报」，混合引擎渲染 `1080×1920` 超清暖纸杂志风中文海报（原生矢量字 100% 零错字），经确认后通过 macOS 桌面微信（Vision OCR 防误发核验）发送至目标群。 | Original (MIT) | [SKILL.md](./skills/bugu-daily-report/SKILL.md) |
| **`wx-channels-batch-download`** | Workplace Productivity | 通过本机 `wx_video_download` 本地 API 批量下载微信视频号视频及分析博主发布特征，支持批量分享链接下载、按博主昵称跳过置顶批量/增量下载、博主发布频率与标题结构化特征分析（支持 Markdown/JSON/CSV 导出），配套环境体检与 Karing 分流联动。 | Original (MIT) | [SKILL.md](./skills/wx-channels-batch-download/SKILL.md) |
| **`wx-mp-batch-download`** | Workplace Productivity | 基于本机 [jiantiankeji/WeChatDown](https://github.com/jiantiankeji/WeChatDown) 批量获取、归档并分析微信公众号文章，内置 macOS 微信 4.x 尾部优先凭据验活与 `__biz` 缓存、支持批量文章/公众号历史下载（Markdown/HTML/TXT/PDF/RAG 打包）及发布频率与标题结构化分析（Markdown/JSON/CSV）。 | Original (MIT) | [SKILL.md](./skills/wx-mp-batch-download/SKILL.md) |
| **`wx-moments-export`** | Workplace Productivity | 基于本机 [zhuobichen/weflow-cli](https://github.com/zhuobichen/weflow-cli) 只读导出并零 Token 结构化分析微信朋友圈，支持按好友备注/昵称/wxid 导出归档（HTML/MD/CSV/JSON 及媒体）与发布频率、时段、私域转化文案、互动特征分析（兼容离线 JSON 导入）。 | Original (MIT) | [SKILL.md](./skills/wx-moments-export/SKILL.md) |
| **`dingtalk-aitable-rollup-bi`** | Workplace Productivity | 基于钉钉多维表原生能力（`formula` + `filterUp` + 预建周期骨架 + `有数据` 自动过滤）与 `dws` CLI，快速搭建「原始明细 → 整体/日/周/月四层汇总表 → 周月分析与每日战报双看板 → 钉钉 AI 自动解读群日报」标准化体系，内置本地 Python 探测与批量骨架预建脚本。 | Original (MIT) | [SKILL.md](./skills/dingtalk-aitable-rollup-bi/SKILL.md) |

---

## 安装与使用

### 1. Google Antigravity

**方式 A：一键同步到全局配置目录（推荐）**

克隆仓库后运行同步脚本，将 `skills/` 下的所有 Skill 同步到 `~/.gemini/config/skills/`：

```bash
git clone https://github.com/busilb/skills.git
cd skills
./scripts/sync-local.sh antigravity
```

**方式 B：通过 `~/.gemini/config/skills.json` 直接引用本地仓库**

在 `~/.gemini/config/skills.json` 中声明本仓库的 `skills` 目录（修改仓库即实时生效，无需重复拷贝）：

```json
{
  "entries": [
    {
      "path": "/path/to/busilb/skills/skills"
    }
  ]
}
```

### 2. Claude Code

作为 Marketplace 添加并按分组安装：

```bash
/plugin marketplace add busilb/skills
/plugin install visual-design-skills@busilb-agent-skills
/plugin install skill-engineering-skills@busilb-agent-skills
/plugin install workplace-productivity-skills@busilb-agent-skills
```

或同步到本机 `~/.claude/skills/`：

```bash
./scripts/sync-local.sh claude
```

### 3. 同时同步到所有本机 Agent

```bash
./scripts/sync-local.sh all
```

---

## 新增一个 Skill

1. 复制模板目录：
   ```bash
   mkdir -p skills/<your-skill-name>
   cp template/SKILL.md skills/<your-skill-name>/SKILL.md
   ```
2. 按照 [spec/agent-skills-spec.md](./spec/agent-skills-spec.md) 完善 `SKILL.md` 及可选的 `references/`、`scripts/`、`assets/`。
3. 可使用仓库内置的 `skill-optimizer` 审查触发边界、按需加载与异常处理。
4. 在 `.claude-plugin/marketplace.json` 的对应 plugin 分组中注册 `./skills/<your-skill-name>`。
5. 更新本 `README.md` 的「已收录 Skills」表格，提交并推送至 GitHub。

---

## License

- 本仓库原创内容采用 [MIT License](./LICENSE) © busilb。
- 第三方引入的 Skill 遵循其目录内附带的独立协议（例如 `skills/skill-optimizer` 遵循上游 `chujianyun/skills` 的 [CC BY-NC-SA 4.0](./skills/skill-optimizer/LICENSE) 协议）。
