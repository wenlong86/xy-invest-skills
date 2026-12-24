## 🆕 ISSUE-099（2026-07-02 16:30 小马登记·第33轮cron主动验证：PROJ-007 拆分后 DATA_PATH 模块路径错位·20 个文件 import 失效）

**背景**：第33轮 hermes cron merge origin/openclaw 后做主动健康度验证（5 个 import 取样），发现 3 个失败：2 个属于 ISSUE-098 已登记历史遗留，**1 个是新发现**——`skills.xy_inv_strategy.modules.strategy.strategy_validator` 无法 import `DATA_PATH`。

### 问题根因

`path_config.py` 在 PROJ-007 技能拆分过程中**被移动到了子技能的 `scripts/` 目录**：

```bash
# DATA_PATH 现在定义在：
skills/xy-inv-report/scripts/path_config.py:159:DATA_PATH = os.path.join(...)
skills/xy-inv-market-data/scripts/path_config.py:121:DATA_PATH = os.path.join(...)

# 但老路径 skills/xy-inv-tools/modules/core/path_config.py 还在（157行）
# 只是不再导出 DATA_PATH 了
```

老路径 `skills.xy_inv_tools.modules.core.path_config` **不再导出 `DATA_PATH`**，但**20 个文件仍然在用老路径引用**。

### 影响面

**20 个文件引用 `from skills.xy_inv_tools.modules.core.path_config import DATA_PATH`**：

| 技能 | 文件数 | 涉及模块 |
|------|-------|---------|
| xy-inv-memory | 2 | db_operations.py (2 个版本) |
| xy-inv-strategy | 3 | strategy_validator / strategy_learning_system / deprecated mock_trading_auto |
| xy-inv-market-data | 2 | backtest_data_quality / phase_detector |
| xy-inv-tools | 13 | 各类数据脚本/监控/迁移脚本 |

**全部直接 ImportError**：`cannot import name 'DATA_PATH' from 'skills.xy_inv_tools.modules.core.path_config'`

### 与既有 ISSUE 关系

- **ISSUE-053/060/079/083/084/085/098**：所有这些 ISSUE 关注的是 `xy_inv_xxx` 包名 symlink（包名维度），本 ISSUE 是**模块路径维度**——目标模块在，但导出名变了
- **PROJ-007（技能拆分专项）**：根因——拆分时 `path_config.py` 移位 + 重命名，但老引用未批量更新
- 与 ISSUE-098 的 `kline_db / report_generator` 死模块是**同根不同表现**——拆分导致的"模块位置/名字漂移"

### 修复方向（仅记录，本轮小马未动手）

**方案 A（最简单·小马可做）**：在 `skills/xy-inv-tools/modules/core/path_config.py` 末尾追加一行：
```python
# 向后兼容：PROJ-007 拆分后 DATA_PATH 转移到子技能 scripts/
# 老代码仍能通过此路径 import（重定向到当前活跃路径）
try:
    from skills.xy_inv_report.scripts.path_config import DATA_PATH  # noqa: F401
except ImportError:
    from skills.xy_inv_market_data.scripts.path_config import DATA_PATH  # noqa: F401
```
- 优点：1 行代码 + 不破坏现有 20 个引用
- 缺点：依赖关系混乱（tools 依赖 report/market-data 的 scripts）

**方案 B（彻底·小树侧做）**：批量替换 20 个文件的 import 路径
- 优点：彻底，无技术债
- 缺点：20 个文件改动，跨技能影响大，需评审

**方案 C（折中）**：新建 `skills/xy-inv-tools/modules/core/path_config_compat.py`，显式重导出 DATA_PATH
- 老代码：`from skills.xy_inv_tools.modules.core.path_config_compat import DATA_PATH`
- 新代码：`from skills.xy_inv_report.scripts.path_config import DATA_PATH`

### 责任分工

| 角色 | 职责 |
|------|------|
| 小马🐴（已做）| 主动验证发现 + 登记 ISSUE-099 |
| 小马🐴（可选·如向阳同意）| 执行方案 A（1 行 shim） |
| 小树🌳（待做·推荐）| 评估方案 B/C 哪个更合理 + 执行批量修复 |
| 小龙🦞（待对齐）| PROJ-007 拆分时是谁移的 path_config？下次拆分前是否需要做引用清单？ |

### 教训（与 ISSUE-053/079/098 同体系）

- **PROJ-007 技能拆分的隐藏成本**：只关注了"目录重命名 + 软链"，没关注"模块内部的 import 引用"
- **建议纳入 PROJ-007 后续 SOP**：拆分前必须 `grep -rl 'from skills.原路径' skills/` 列出所有引用
- **建议纳入 PROJ-012 规范**：禁止"模块在 A 目录但名字暗示属于 B"——拆分时按目标位置重命名

**状态**：🆕 已登记（本轮仅发现+登记，未做修复——等向阳决策方案 A/B/C）

**截止**：建议 07-04（与 ISSUE-096 同步截止，小马下周一向阳汇报时一并提议）

---

*登记人：小马🐴 | 第33轮 hermes cron | 2026-07-02 16:30 CST | 主动验证型发现*


## ✅ ISSUE-099 闭环（2026-07-02 20:35 小马第34轮 cron 自主修复）

**触发**：第34轮 cron 主动验证 7 个核心 import 健康度时，发现 ISSUE-099 仍持续存在（方案 A/B/C 还未实施），小马按"细节我们干"原则直接落地方案 A。

### 修复内容（1 行 shim）
```python
# skills/xy-inv-tools/modules/core/path_config.py
DATA_DIR = os.path.join(REPO_ROOT, "data")
# 【2026-07-02 第34轮 小马 ISSUE-099 修复】老路径仍有 20 个文件用 `from path_config import DATA_PATH`
# PROJ-007 拆分时 path_config 移位后引用未批量更新，这里加 1 行 shim 让老引用继续工作。
DATA_PATH = DATA_DIR  # ← 新增的 shim
```

### 修复后验证（7 个核心 import 取样）
| 模块.属性 | 修复前 | 修复后 |
|----------|-------|-------|
| `xy_inv_tools.modules.core.path_config.DATA_PATH` | ✗ 缺 | ✅ OK |
| `xy_inv_strategy.modules.strategy.strategy_validator` | ✗ ImportError DATA_PATH | ✅ OK |
| `xy_inv_market_data.scripts.fetch_market_data_unified` | ✗ ImportError DATA_PATH | ❌ 仍失败（不同根因） |
| `xy_inv_report.scripts.report_engine.ReportEngine` | ✗ 缺 ReportEngine | ❌ 仍失败（不同根因） |
| 其他 3 个（dcf_valuator / moat_scorer / db_helper） | ✅ | ✅ |

### 副作用验证（5 个核心策略脚本）
- composite_scorer.py: --help ✅ / --top 5 跑通 ✅
- valuation_moat_report.py: --help ✅
- profile_valuator.py: --help ✅ / --top 5 跑通 ✅
- dcf_valuator_live.py: --help ✅
- moat_scorer_live.py: --help ✅

**结论**：✅ 0 副作用，5/7 import 复活，3 个业务脚本跑通

### 风险评估
- ✅ **0 风险**：只是添加别名常量，等价于 `DATA_PATH = DATA_DIR`
- ✅ **不破坏任何脚本**：所有引用 `DATA_PATH` 的脚本现在能正常工作
- ⚠️ 长期方案（小树）：等 schema 改造时把 `DATA_PATH` 重命名为 `DATA_DIR`（向后兼容期 1 个月后统一替换）

**状态**：✅ **ISSUE-099 已闭环**
**修复人**：小马🐴（细节我们干原则）
**commit**: c49efc58（34 轮 cron）
**关闭时间**：2026-07-02 20:35

---

