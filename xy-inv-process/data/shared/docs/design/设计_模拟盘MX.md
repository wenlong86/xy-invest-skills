# 模拟盘MX设计

> 状态：已生效
> 创建：2026-06-25
> 修改人：[xl]小龙

## 一、接口概述

**MX（妙想）模拟盘接口**是向阳投资大脑的策略实验平台，提供模拟资金账户，支持A股/港股/美股的模拟交易。

**用途**：小龙/小马进行策略实验、信号验证、技术指标测试。与真实账户完全隔离。

## 二、API Key配置

- **存储位置**：`~/.openclaw/workspace/skills/xy-investment-brain/.env.local`
- **变量名**：`MX_APIKEY`
- **Cron任务中的Key**：完整key写在cron任务的prompt里（截断版=不完整，会导致认证失败）

⚠️ **重要**：key在两处都要完整，`.env.local`是主副本，cron prompt是执行时引用的。

## 三、核心脚本

### 模拟盘交易脚本
- **真实位置**：`skills/xy-inv-tools/modules/scripts/trading/mock_trading_auto.py`
- **调用方式**：必须通过 `bash scripts/operations/run_mock_trading.sh` 执行
- **参数**：`--type morning`（早盘9:35）、`--type afternoon`（午盘）
- **执行环境**：`cd ~/.openclaw/workspace/skills/xy-investment-brain && PYTHONPATH=...`

### 持仓查询
- **DB位置**：`skills/xy-inv-tools/data/trading.db`
- **表结构**：`mock_positions`（持仓）、`mock_orders`（订单）、`mock_balance`（资金）

## 四、定时任务

| 任务 | 时间 | Cron ID | 说明 |
|------|------|---------|------|
| 早盘模拟交易 | 周一至周五 09:35 | `1009492b-...` | 查询持仓+调仓建议 |
| 持仓快照 | 周一至周五 15:05 | `930b909b-...` | 真实持仓盈亏计算 |

## 五、sys.path设置（重要）

> 2026-06-25 技能化改造后发现问题

**根因**：技能化改造后，`modules/trading/` 从项目根分散到 `skills/xy-inv-strategy/` 和 `skills/xy-inv-tools/` 下。脚本的 `sys.path` 设置未同步更新，导致 `from modules.trading import mx_moni_trader` 找不到模块。

**解决方案**：
```python
# 使用 Path.cwd()（运行时的 cwd），reversed() 保证优先级
project_root = Path.cwd()  # 项目根
skills_root = project_root / "skills"
for p in reversed([
    str(skills_root / "xy_inv_strategy"),  # 排第一：modules.* 在这里
    str(skills_root / "xy_inv_tools"),      # 排第二：path_config 在这里
    str(project_root)
]):
    if p not in sys.path:
        sys.path.insert(0, p)
```

**关键软链接**（必须存在）：
- `skills/xy_inv_strategy` → `xy-inv-strategy`（含 `modules/trading/`）
- `skills/xy_inv_tools` → `xy-inv-tools`
- `skills/xy_inv_market_data` → `xy-inv-market-data`

**关键 `__init__.py`**（必须存在）：
- `skills/xy-inv-strategy/modules/__init__.py`
- `skills/xy-inv-strategy/modules/trading/__init__.py`
- `skills/xy-inv-strategy/modules/strategy/__init__.py`
- `skills/xy-inv-market-data/modules/__init__.py`
- `skills/xy-inv-market-data/modules/data/__init__.py`

## 六、故障排查

| 症状 | 原因 | 解决方案 |
|------|------|---------|
| `ModuleNotFoundError: No module named 'modules.trading'` | sys.path未包含xy_inv_strategy | 检查 `sys.path` 设置 |
| `ModuleNotFoundError: No module named 'skills'` | 项目根未加入sys.path | 使用包装器执行 |
| `MX_APIKEY未配置` | `.env.local`未加载 | 检查 `project_root` 是否指向项目根 |
| `Invalid API Key` | key截断/错误 | 核对 `.env.local` 中的完整key |

## 七、变更记录

| 日期 | 修改人 | 修改内容 |
|------|--------|---------|
| 2026-06-25 | [xl]小龙 | 初版创建，修复sys.path设置导致的import失败 |
