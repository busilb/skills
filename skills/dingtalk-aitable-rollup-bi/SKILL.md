---
name: dingtalk-aitable-rollup-bi
description: >-
  基于钉钉多维表原生能力与 dws CLI，搭建「原始明细表 → 整体/日/周/月四层汇总表 → 周月分析与每日战报双看板 → 钉钉 AI 自动解读群日报」自动化体系。内置本地 Python 探测与批量骨架预建脚本以降低上下文开销。当用户要求基于钉钉多维表明细数据搭建日/周/月维度汇总表、业绩分析仪表盘、每日战报激励看板、未来周期骨架预生成或配置多维表 AI 解读群日报时使用；不用于普通钉钉文档、在线电子表格（axls）、纯一次性问数或审查本技能本身。
---

# 钉钉多维表日/周/月汇总与双看板自动化 Skill

用 **钉钉多维表原生实时计算**（`formula` + `filterUp` + 预建周期骨架 + `有数据` 自动过滤）配合 **本地确定性 Python 脚本**，将明细表升级为自动联动的四层汇总表、双看板与群日报 AI 解读体系。

## 适用边界与授权门禁

- **适用**：原始数据在钉钉 AI 表格（`extension=able`）中按「日期 × 人员（× 店铺/渠道）」持续更新，需要产出人员与整体维度的日/周/月汇总表、可视化分析/激励看板及群日报 AI 解读。
- **不适用**：本地未导入的 Excel/CSV、钉钉在线电子表格（`axls`）、单次临时问数。
- **授权边界**：
  - 用户仅问“先看方案 / 怎么设计”时，止步于 Step 2 输出设计方案，**不执行任何写表或建图操作**。
  - 删除表、删除字段属于不可逆高危操作，必须先获用户明确确认后再加 `--yes` 执行。
  - 批量预建骨架前先运行 `--dry-run` 核对日期区间与写入条数；若遇到单批失败，保留已创建的 ID，先只读核对再补差，**禁止盲目重放**造成重复行。

## 前置依赖与异常停止

- **依赖校验**：执行前确认 `dws --version`（要求 `>= 1.0.61`）与 `python3 --version` 可用，且目标组织已完成 `dws profile list --format json` 授权。
- **常见异常停止/处理**：
  - `dws` 未安装或目标组织未登录：停止写入，先指导安装/升级或执行 `dws auth login`。
  - 扫码登录报「应用不存在」：检查 `~/.dws/app.json` 是否残留失效自有应用配置，备份移走后用内置官方应用重新登录。
  - `field create` 触发 `CREATE_FIELD_BUDGET_EXHAUSTED`：单次建字段控制在 ≤8 个，未提交的字段单独补建。

## 降低上下文开销的执行原则

1. **探测走本地脚本**：优先运行 `scripts/inspect_base.py` 输出精简表结构、日期范围与人员清单，不把几十 KB 原始 JSON 直接灌入上下文。
2. **批量预建走本地脚本**：优先运行 `scripts/preseed_skeleton.py` 在本地按 `≤30 条/批` 调用 `dws`，仅返回单行汇总结果。
3. **按需加载参考资料**：
   - 设计公式、跨表 `filterUp`、加权平均与空日过滤时 → 读 [architecture-patterns.md](./references/architecture-patterns.md)
   - 搭建 V2 48 列周/月分析与每日战报双看板时 → 读 [dashboard-blueprints.md](./references/dashboard-blueprints.md)
   - 生成钉钉原生「AI 解读 + 定时推送」日报提示词时 → 读 [daily-ai-prompt-template.md](./references/daily-ai-prompt-template.md)

## 5 步标准落地流程

### Step 1：确认授权与极速盘点
1. 通过 `dws profile list --format json` 锁定目标组织稳定的 `corpId:userId`。
2. 在本 Skill 目录下运行本地探测脚本（1 次命令拿全表目录、字段 ID、日期区间与维表人员）：
   ```bash
   python3 scripts/inspect_base.py \
     --profile <corpId:userId> --base-id <baseId> \
     --detail-table <detailTableId> [--staff-table <staffTableId>]
   ```

### Step 2：对齐口径（只问 4 个关键问题）
1. **核心指标口径**：区分直接求和项与比率/加权平均项（如询单价值分子口径、响应时长是否按询单加权、满意度是否含“一般”）。
2. **维表映射**：是否通过人员维表（`filterUp CONCATENATE`）自动匹配组别/部门。
3. **业务背景与防误判**：是否存在 B2B 线下微信/私域成交（ERP 与平台口径差）、跨组体量差异、或 T+N 数据同步延迟。
4. **骨架预建范围**：默认预建未来 **3 个月**（自动覆盖跨年周次），或按用户指定截止日期。

### Step 3：搭建四层原生汇总架构
按 [architecture-patterns.md](./references/architecture-patterns.md) 执行：
1. **明细表加 5 个通用公式列**：`所属月`、`所属周`（`WEEKNUM(..., 2)`）、`周期聚合键`（`"|" & 日期 & "|" & 所属周 & "|" & 所属月 & "|"`）、加权响应分子及异常合并辅助列，并抽样回读确认求值无报错。
2. **新建 4 张标准化汇总表**：
   - `汇总:日业绩汇总`（`日期 + 姓名` 双条件 `filterUp`）
   - `汇总:周业绩汇总`（`所属周 + 姓名` 双条件 `filterUp`）
   - `汇总:月业绩汇总`（`所属月 + 姓名` 双条件 `filterUp`）
   - `汇总:整体业绩汇总`（单表承载 `月/周/日` 全团队真加权指标：用 `匹配键 = "|" & [统计周期] & "|"` 对明细表 `周期聚合键` 做 `filterUp(contain)`）
3. **视图自动化过滤与精简**：4 张汇总表统一加 `有数据` 公式列，默认视图固化 `有数据 = "是"` 筛选、隐藏技术辅助列并将核心 KPI 前置。

### Step 4：预建未来周期骨架（适配 T+N 延迟）
构造配置 JSON 后，先 `--dry-run` 预检，再正式运行：
```bash
python3 scripts/preseed_skeleton.py --config /path/to/preseed_config.json --dry-run
python3 scripts/preseed_skeleton.py --config /path/to/preseed_config.json
```
只要骨架已预建且视图/图表带 `有数据 = "是"` 过滤，明细表无论延迟几天更新，汇总表与仪表盘都会在云端实时重算并自动显示。

### Step 5：搭建双看板 & 交付 AI 解读日报提示词
1. 按 [dashboard-blueprints.md](./references/dashboard-blueprints.md) 用 `dws aitable +charts-create` 批建双看板，并独立回读核验：
   - **周/月复盘总览看板**：整体月度 4 大指标卡 + 日/周双轴效率质量趋势 + 组别对比 + 人员对比 + 四象限散点 + 日报明细表。
   - **每日战报与激励看板**：顶部日期/组别 `SLICER` 联动全页 + 当日指标卡 + 领奖台 `LEADERBOARD(podium)` + 响应速度榜 + 满意度榜 + 当日战报明细表。
   - 所有绑定 `整体业绩汇总` 的图表必须在组件 `filter` 中加 `AND 有数据 = "是"`（且置 `view: ""`），防止未来空行稀释均值。
2. 按 [daily-ai-prompt-template.md](./references/daily-ai-prompt-template.md) 输出定制化「自定义解读要求」提示词，并交付所有新建表与仪表盘的完整有效链接。

## 完成条件
- 4 张汇总表已建好、核心公式回读无报错且默认视图已启用 `有数据 = "是"` 过滤；
- 目标日期区间的骨架行已写入（0 失败或已记录缺口）；
- 仪表盘图表已通过独立回读确认，并在最终答复中逐一保留各表与看板的具名完整链接。
