# Agent Skills Specification (Quick Reference)

This repository follows the open **Agent Skills** format ([agentskills.io](https://agentskills.io)), originally pioneered by [anthropics/skills](https://github.com/anthropics/skills) and supported across Antigravity, Claude Code, Cursor, Gemini CLI, and other agent harnesses.

## 1. Directory Layout

Skills live as flat, self-contained subdirectories under `skills/`:

```text
skills/<skill-name>/
├── SKILL.md          # Required: YAML frontmatter + concise Markdown instructions
├── references/       # Optional: Detailed docs, style presets, templates (loaded on demand)
├── scripts/          # Optional: Executable helper scripts
└── assets/           # Optional: Static resources (logos, fonts, example templates)
```

Rules:
- Keep `skills/` **one level deep** — no nested category folders inside `skills/`. Grouping is handled by `.claude-plugin/marketplace.json`.
- Folder names and `name` fields MUST be lowercase `kebab-case` (e.g., `engineering-line-drawing`) and match each other.

## 2. `SKILL.md` Frontmatter

Every `SKILL.md` begins with YAML frontmatter:

```yaml
---
name: my-skill-name
description: >-
  Concise description of what this skill does and when to trigger it.
---
```

- **`name`** *(required)*: Unique lowercase hyphenated identifier matching the folder name.
- **`description`** *(required)*: Used by host agents for semantic routing. Clearly state both **what** the skill produces and **when** it should be activated.

## 3. Progressive Disclosure Principles

1. **Metadata First (~100 tokens)**: At startup, agents only read `name` and `description`.
2. **Concise Main Body**: Keep `SKILL.md` crisp and scannable (target < 200 lines).
3. **On-Demand References**: Move bulky templates, lookup tables, and examples into `references/` and link to them with relative paths so they are loaded only when needed.
4. **Built-In Verification**: Always end the workflow with a concrete verification checklist.
