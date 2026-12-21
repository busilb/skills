# 钉钉多维表原生汇总架构模式（已验证）

所有公式与 `filterUp` 配置均已在钉钉 AI 表格实跑核验通过。

## 1. 原始明细表必加的 5 个辅助公式列

| 字段名 | 类型 | 经过验证的公式 | 用途 |
|---|---|---|---|
| `所属月` | formula | `TEXT([日期], "YYYY-MM")` | 月汇总表 `filterUp(equal)` 匹配键 |
| `所属周` | formula | `YEAR([日期]) & "-W" & TEXT(WEEKNUM([日期], 2), "00")` | 周汇总表 `filterUp(equal)` 匹配键（周一为每周第 1 天） |
| `周期聚合键` | formula | `"\|" & TEXT([日期], "YYYY-MM-DD") & "\|" & [所属周] & "\|" & [所属月] & "\|"` | 整体汇总表 `filterUp(contain)` 单条件通配日/周/月 |
| `加权响应分子` | formula | `[平均响应时长（秒)] * [询单人数]` | 汇总表 `SUM` 后再除以 `总询单量` 得精确加权平均（空值自动按 0 处理） |
| `不满意合计` | formula | `[接待评价汇总-不满] + [接待评价汇总-很不满]` | 汇总表直接 `SUM`（按业务口径调整） |

> **跨年周次注意**：`YEAR([日期]) & "-W" & TEXT(WEEKNUM([日期], 2), "00")` 在 12 月末会产生如 `2026-W53`（12/28~12/31），次年 1 月 1 日起为 `2027-W01`。预建周骨架脚本已与该公式 100% 对齐。

## 2. 四张汇总表的 `filterUp` 匹配规则

### 2.1 人员维度三表（日 / 周 / 月）
- **维表组别自动匹配**（如 `售前组别`）：
  ```json
  {
    "targetSheet": "<staffTableId>",
    "filters": [{"fieldId": "<staffNameFld>", "operator": "equal", "currentSheetFieldId": "<curNameFld>", "link": "AND"}],
    "valuesField": "<staffGroupFld>",
    "aggregator": "CONCATENATE"
  }
  ```
- **明细指标双条件汇总**：
  - 日表：`明细.日期 equal 本表.日期 AND 明细.姓名 equal 本表.姓名`
  - 周表：`明细.所属周 equal 本表.所属周 AND 明细.姓名 equal 本表.姓名`
  - 月表：`明细.所属月 equal 本表.所属月 AND 明细.姓名 equal 本表.姓名`
  - `aggregator` 统一为 `"SUM"`（不要对比率列用 `AVERAGE`，全部用分子/分母 `SUM` 后公式重算）。

### 2.2 整体维度单表（日 / 周 / 月合一，100% 真加权）
避免仪表盘直接对“人员汇总行”求算术平均造成未加权失真：
- 字段：`统计周期` (`text`: `2026-12` / `2026-W49` / `2026-12-01`)、`周期类型` (`singleSelect`: `月`/`周`/`日`)、`匹配键` (`formula`: `"|" & [统计周期] & "|"`)
- 所有基础指标用单条件 `filterUp`：
  ```json
  {
    "targetSheet": "<detailTableId>",
    "filters": [{"fieldId": "<cycleKeyFld>", "operator": "contain", "currentSheetFieldId": "<matchKeyFld>", "link": "AND"}],
    "valuesField": "<metricFld>",
    "aggregator": "SUM"
  }
  ```

## 3. 通用派生公式模板（防除零 + 自动过滤空日）

| 指标 | 公式 |
|---|---|
| `平台侧询单价值` | `IF([总询单量]>0, ROUND([平台净销售额]/[总询单量], 2), 0)` |
| `询单最终付款转化率` | `IF([总询单量]>0, ROUND([最终付款人数]/[总询单量], 4), 0)` |
| `平均响应时间(秒)` | `IF([总询单量]>0, ROUND([加权响应分子_汇总]/[总询单量], 2), 0)` |
| `满意度` | `IF([评价总数]>0, ROUND(([评价总数]-[不满意个数])/[评价总数], 4), "")` |
| `自主品牌占比` | `IF([ERP净销售额]>0, ROUND([ERP自主品牌净销售额]/[ERP净销售额], 4), 0)` |
| `有数据`（核心过滤键） | `IF(OR([总询单量]>0, [ERP净销售额]<>0, [平台净销售额]<>0), "是", "否")` |

## 4. 避坑清单
1. **单次 `field create` 控制在 8 个以内**：单次传 10 个 `filterUp` 容易在最后一个触发 `CREATE_FIELD_BUDGET_EXHAUSTED`。
2. **视图固化过滤**：创建骨架后立刻用 `dws aitable view update filter` 为 4 张表默认视图加上 `有数据 = "是"`，避免未来空行暴露在视图和绑定视图的图表中。
3. **视图列顺序优化**：用 `view update --config '{"visibleFieldIds":[...]}'` 隐藏 `加权响应分子_汇总`、`匹配键`、`有数据` 等技术列，保持首列在第一位。
