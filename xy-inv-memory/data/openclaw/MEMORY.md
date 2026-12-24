
## ⚠️ 工程唯一职责源规范（2026-06-25）

**问题**：同一脚本在两个技能里重复（`mock_trading_auto.py` 在 `xy-inv-tools` 和 `xy-inv-strategy` 各有一份）

**原则**：
1. 每个可执行脚本有且只有一个「真实来源」
2. 其他技能需要时用绝对路径引用，不复制
3. 副本归档到 `deprecated/`，加废弃注释

**职责归属**：
- 工具执行/交易/数据拉取 → `xy-inv-tools/modules/scripts/`
- 策略分析/信号生成 → `xy-inv-strategy/scripts/`

**今日已归档**：`mock_trading_auto.py`、`gen_daily_strategy_report.py`、`optimize_ma_strategy.py`、`scan_technical_indicators.py` 从 `xy-inv-strategy/scripts/` 移至 `deprecated/`

**规范文档**：`规范_工程_唯一职责源原则.md`

**API Key存放**：`xy-investment-brain/.env.local`（项目根目录），脚本用 `parents[5]` 计算 project_root

## 🔧 MX模拟盘 sys.path 修复（2026-06-25）

**问题**：脚本 `mock_trading_auto.py` 报 `ModuleNotFoundError: No module named 'modules.trading'`

**根因**：技能化改造后 `modules/` 分散在 `skills/` 下多个子目录，但脚本的 `sys.path` 设置一直没更新

**解决方案**：
```python
# 修复前（错误）
project_root = Path(__file__).parent.parent.parent  # → 只能到 xy-inv-tools，无法访问 xy-inv-strategy/modules/

# 修复后（正确）
project_root = Path.cwd()  # 运行时的 cwd = 项目根
skills_root = project_root / "skills"
# reversed 让优先级从高到低：xy_inv_strategy > xy_inv_tools > project_root
for p in reversed([str(skills_root / "xy_inv_strategy"), str(skills_root / "xy_inv_tools"), str(project_root)]):
    if p not in sys.path:
        sys.path.insert(0, p)
```

**关键经验**：
1. 目录名是连字符 `xy-inv-strategy`，但 sys.path 引用用下划线 `xy_inv_strategy`（软链接名）
2. 软链接 `skills/xy_inv_strategy → xy-inv-strategy` 解决了命名不一致问题
3. `insert(0)` 顺序会反转，所以用 `reversed()`
4. `Path(__file__).parents[n]` 容易算错层级，用 `Path.cwd()` 更简单可靠
5. 小树不在时小龙小马尽量自行处理，不等小树

**修改文件**：
- `skills/xy-inv-tools/modules/scripts/trading/mock_trading_auto.py`（sys.path设置）

**MX_APIKEY 存放**：`~/.openclaw/workspace/skills/xy-investment-brain/.env.local`


## 📊 三个账户的概念澄清（2026-06-25）

**向阳强调：概念必须分清楚**

| 账户 | 定义 | 谁操作 | 数据来源 |
|------|------|--------|---------|
| **真实账户** | 向阳实际股票账户，17只股（A股/港股/美股） | 向阳本人 | 券商账户 |
| **影子账户** | 追踪真实持仓，作为策略参考基准 | 小龙/小马 | 从真实持仓同步 |
| **模拟盘** | MX接口，纯策略实验，自负盈亏 | 小龙/小马 | MX接口 |

### 真实持仓快照机制

**思路**（向阳原始设计）：
1. 基准日期：2026-06-13，持仓数量/比例固定不变
2. 每天15:05按收盘价自动计算最新市值和盈亏
3. 持仓基准：`skills/xy_inv_tools/config/unified_config.json`（17只股成本价）
4. 快照保存：`skills/xy-inv-market-data/data/position_history/YYYY-MM-DD.json`

**脚本**：`skills/xy-inv-market-data/scripts/save_position_snapshot.py`
**包装器**：`scripts/operations/run_save_position_snapshot.sh`（设置PYTHONPATH后执行）
**Cron**：`📸 持仓快照`，每天15:05（周一至周五）

**⚠️ 注意**：港股/美股价格可能存在延迟，数据仅供参考

### 关键数据位置

- 持仓基准（17只成本）：`skills/xy_inv_tools/config/unified_config.json`
- 持仓快照历史：`skills/xy-inv-market-data/data/position_history/`
- 止损配置（追踪17只）：`skills/xy-inv-market-data/data/openclaw/stop_loss_config.json`

