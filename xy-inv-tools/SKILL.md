# xy-inv-tools 子技能规范

**负责人**: 🌳 小树  
**类型**: 工具  
**触发词**: 工具、辅助、管理、配置、模拟盘、影子账户、账户管理、持仓管理、配置管理、工具开发、辅助工具

## 一、职责

| 职责 | 说明 |
|-----|------|
| 影子账户管理 | 模拟交易账户管理、持仓记录 |
| 配置管理 | 统一配置加载、管理 |
| 推送服务 | 消息推送能力 |
| 数据库管理 | 数据库辅助工具 |
| 通用工具 | 各类辅助工具函数 |

## 二、闭环结构

```
xy-inv-tools/
├── SKILL.md           # 本文件
├── modules/           # 核心模块
│   ├── account/       # 账户管理模块
│   │   ├── shadow_account.py           # 影子账户
│   │   ├── shadow_account_manager_v2.py # 影子账户管理器
│   │   ├── shadow_account_reporter.py  # 影子账户报告
│   │   └── investment_log.py           # 投资日志
│   ├── core/          # 核心工具模块
│   │   ├── config_loader.py            # 配置加载器
│   │   ├── config_manager.py           # 配置管理器
│   │   ├── db_helper.py                # 数据库辅助
│   │   ├── logger.py                   # 日志工具
│   │   ├── push_channel_manager.py     # 推送通道管理
│   │   └── unified_config.py           # 统一配置
│   └── deprecated_20260614/            # 废弃代码（保留历史）
├── data/              # 工具数据（PROJ-007角色目录规范）
│   ├── openclaw/      # 🦞 小龙的数据
│   │   ├── _push/queue/                # 任务队列
│   │   ├── strategy_params/            # 策略参数
│   │   └── investment_brain.db         # 投资大脑数据库
│   ├── hermes/        # 🐴 小马的数据
│   │   └── investment_brain.db         # 投资大脑数据库
│   ├── shared/        # 共享数据
│   │   ├── position_history/           # 持仓历史
│   │   ├── monitoring.yaml             # 监控配置
│   │   ├── parameters.yaml             # 参数配置
│   │   └── push_config.json            # 推送配置
│   └── shadow_account/                 # 影子账户记录（待迁移）
└── config/            # 配置
    ├── push_channels.json              # 推送通道配置
    ├── unified_config.json             # 统一配置
    └── cron_config_*.json              # 定时任务配置
```

## 三、目录规范（PROJ-007）

| 目录 | 说明 |
|-----|------|
| `data/openclaw/` | 🦞 小龙的数据（写入） |
| `data/openclaw/_push/queue/` | 任务队列 |
| `data/hermes/` | 🐴 小马的数据（写入） |
| `data/shared/` | 共享数据（所有角色可读） |
| `modules/` | 核心逻辑模块（共享使用） |
| `modules/deprecated_20260614/` | 废弃代码（只读，保留历史） |

**⚠️ 注意**：所有新输出的数据必须写入 `data/openclaw/` 或 `data/hermes/` 目录

## 四、影子账户管理规范

### 4.1 影子账户功能

| 功能 | 说明 |
|-----|------|
| **持仓记录** | 记录虚拟持仓 |
| **交易模拟** | 模拟交易操作 |
| **收益统计** | 统计收益情况 |
| **报告生成** | 生成影子账户报告 |
| **偏差分析** | 分析实际与模拟偏差 |

### 4.2 影子账户数据结构

| 字段 | 说明 | 格式 |
|-----|------|------|
| **日期** | 交易日期 | YYYY-MM-DD |
| **标的** | 股票代码 | 6位数字 |
| **方向** | 买入/卖出 | buy/sell |
| **数量** | 交易数量 | 整数 |
| **价格** | 交易价格 | 浮点数 |
| **费用** | 交易费用 | 浮点数 |
| **持仓** | 当前持仓 | 整数 |

### 4.3 影子账户报告

| 报告项 | 说明 |
|-------|------|
| **账户概况** | 总资产、总市值、总收益 |
| **持仓明细** | 当前持仓列表 |
| **交易记录** | 今日/本周交易 |
| **收益曲线** | 收益走势图 |
| **偏差分析** | 与实际账户的偏差 |

## 五、配置管理规范

### 5.1 配置文件结构

| 文件 | 说明 |
|-----|------|
| `config/unified_config.json` | 统一配置 |
| `config/push_channels.json` | 推送通道配置 |
| `data/shared/parameters.yaml` | 参数配置 |
| `data/shared/monitoring.yaml` | 监控配置 |

### 5.2 配置加载流程

| 步骤 | 操作 | 说明 |
|-----|------|------|
| 1 | 加载统一配置 | `unified_config.json` |
| 2 | 加载通道配置 | `push_channels.json` |
| 3 | 加载参数配置 | `parameters.yaml` |
| 4 | 合并配置 | 优先级：命令行 > 环境变量 > 配置文件 |

## 六、推送服务规范

### 6.1 推送通道

| 通道 | 说明 |
|-----|------|
| **飞书** | 企业级即时通讯 |
| **QQ** | 个人即时通讯 |
| **Telegram** | 国际化即时通讯 |
| **邮件** | 正式通知 |

### 6.2 推送流程

| 步骤 | 操作 | 说明 |
|-----|------|------|
| 1 | 接收推送请求 | 解析推送内容 |
| 2 | 选择推送通道 | 根据配置选择通道 |
| 3 | 格式化内容 | 按通道格式格式化 |
| 4 | 发送推送 | 调用通道API |
| 5 | 记录日志 | 记录推送状态 |

## 七、核心模块说明

| 模块 | 文件路径 | 功能 |
|-----|---------|------|
| 影子账户 | `modules/account/shadow_account.py` | 影子账户核心 |
| 影子账户管理 | `modules/account/shadow_account_manager_v2.py` | 影子账户管理 |
| 影子账户报告 | `modules/account/shadow_account_reporter.py` | 报告生成 |
| 配置加载 | `modules/core/config_loader.py` | 配置加载器 |
| 统一配置 | `modules/core/unified_config.py` | 统一配置管理 |
| 数据库辅助 | `modules/core/db_helper.py` | 数据库操作 |
| 推送管理 | `modules/core/push_channel_manager.py` | 推送通道管理 |
| 日志工具 | `modules/core/logger.py` | 日志记录 |

## 八、工作流

| 工作流 | 说明 |
|-------|------|
| 推送流程 | 接收推送请求 → 格式处理 → 发送 → 记录 |
| 影子账户更新 | 接收交易信号 → 更新影子账户 → 生成报告 → 推送 |

## 九、对外接口

| 接口 | 说明 | 调用方式 |
|-----|------|---------|
| push_message() | 推送消息 | `python -m skills.xy_inv_tools.modules.core.push_channel_manager` |
| update_shadow_account() | 更新影子账户 | `python -m skills.xy_inv_tools.modules.account.shadow_account_manager_v2` |
| generate_shadow_report() | 生成影子账户报告 | `python -m skills.xy_inv_tools.modules.account.shadow_account_reporter` |
| load_config() | 加载配置 | `from skills.xy_inv_tools.modules.core.config_loader import load_config` |

## 十、工具发现和推荐机制

### 10.1 工具目录结构

```
data/shared/tools_directory/
├── tools_catalog.json       # 工具目录清单
├── tool_categories/         # 工具分类
│   ├── account_management/  # 账户管理类
│   ├── config_tools/        # 配置工具类
│   ├── push_services/       # 推送服务类
│   ├── db_tools/            # 数据库工具类
│   └── utility_tools/       # 通用工具类
├── tool_examples/           # 工具使用示例
└── tool_ratings/            # 工具评分反馈
```

### 10.2 工具分类体系

| 分类 | 说明 | 示例工具 |
|-----|------|---------|
| **账户管理** | 影子账户、持仓管理 | shadow_account, investment_log |
| **配置管理** | 配置加载、统一配置 | config_loader, unified_config |
| **推送服务** | 消息推送、通知 | push_channel_manager |
| **数据库** | 数据库辅助、查询 | db_helper |
| **通用工具** | 日志、验证、计算 | logger, validator |

### 10.3 工具注册标准

```json
{
  "tool": {
    "name": "shadow_account",
    "category": "account_management",
    "description": "影子账户管理工具",
    "version": "2.0",
    "status": "active",
    "usage_count": 156,
    "rating": 4.8,
    "tags": ["账户", "模拟交易", "持仓"],
    "example": "python -m skills.xy_inv_tools.modules.account.shadow_account --add",
    "maintainer": "小树"
  }
}
```

### 10.4 工具发现方式

| 方式 | 说明 | 适用场景 |
|-----|------|---------|
| **分类浏览** | 按分类浏览工具 | 探索可用工具 |
| **关键词搜索** | 按关键词搜索 | 查找特定工具 |
| **场景推荐** | 根据场景推荐 | 不知道用哪个工具 |
| **评分排序** | 按评分排序 | 找优质工具 |

### 10.5 工具推荐机制

| 推荐类型 | 触发条件 | 推荐逻辑 |
|---------|---------|---------|
| **场景推荐** | 用户描述任务场景 | 匹配场景→推荐工具 |
| **关联推荐** | 用户使用某个工具 | 推荐相关工具 |
| **热门推荐** | 工具使用频率高 | 推荐高频工具 |
| **评分推荐** | 工具评分高 | 推荐高评分工具 |

### 10.6 工具评分和反馈

| 评分项 | 权重 | 说明 |
|-------|------|------|
| **可靠性** | 30% | 工具是否稳定可靠 |
| **易用性** | 25% | 使用是否方便 |
| **文档完整性** | 20% | 文档是否完整 |
| **功能完整性** | 15% | 功能是否完整 |
| **性能** | 10% | 执行速度 |

### 10.7 工具发现接口

| 接口 | 说明 | 功能 |
|-----|------|------|
| browse_tools() | 浏览工具 | 按分类浏览工具 |
| search_tools() | 搜索工具 | 按关键词搜索 |
| recommend_tools() | 推荐工具 | 根据场景推荐 |
| get_tool_details() | 获取详情 | 获取工具详细信息 |
| rate_tool() | 评分工具 | 提交工具评分 |

## 十一、铁律

> **【铁律】工具必须可靠、可复用**
> 
> 1. 工具函数必须经过测试，确保可靠
> 2. 工具函数必须通用，支持复用
> 3. 工具代码必须有清晰注释
> 4. 工具文档必须完整，便于使用
> 5. 工具废弃必须标记，不得直接删除