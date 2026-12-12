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
│   └── engineering-line-drawing/
│       ├── SKILL.md
│       └── references/
│           ├── prompt-templates.md
│           └── sketchnote-yellow-templates.md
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

| Skill | 分类 | 简介 | 入口 |
| :--- | :--- | :--- | :--- |
| **`engineering-line-drawing`** | Visual & Design | 16:9 纯白背景技术与知识配图生成，内置双风格预设：① `engineering`（苹果/特斯拉设计手稿风、精细工程图纸线条 + 淡蓝/淡绿/淡橙高透明水彩点缀）；② `sketchnote-yellow`（极简黑白简笔画 + 暖黄高亮知识卡片风）。 | [SKILL.md](./skills/engineering-line-drawing/SKILL.md) |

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
3. 在 `.claude-plugin/marketplace.json` 的对应 plugin 分组中注册 `./skills/<your-skill-name>`。
4. 更新本 `README.md` 的「已收录 Skills」表格，提交并推送至 GitHub。

---

## License

[MIT](./LICENSE) © busilb
