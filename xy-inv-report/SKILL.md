# xy-inv-report 子技能规范

**负责人**: 🦞 小龙  
**类型**: 业务  
**触发词**: 报告、日报、周报、早报、午报、晚报、推送、投资、整体、运营日报、成长周报、复盘报告、投资总结

## 一、职责

| 职责 | 说明 |
|-----|------|
| 报告生成推送 | 生成并推送各类报告（早报、午报、晚报、周报） |
| 整体性投资分析 | 提供整体投资分析和市场复盘 |
| 策略执行报告 | 策略信号执行情况报告 |
| 风控报告 | 风控指标和止损监控报告 |

## 二、闭环结构

```
xy-inv-report/
├── SKILL.md           # 本文件
├── scripts/           # 入口脚本
│   ├── noon_brain_report.py      # 午报生成
│   ├── evening_brain_report.py   # 晚报生成
│   ├── daily_brain_report.py     # 日报生成
│   └── weekly_brain_report.py    # 周报生成
├── modules/           # 核心模块
│   ├── report/        # 报告生成引擎
│   │   ├── report_engine.py    # 报告引擎
│   │   └── profile_section.py  # 标的画像模块
│   └── report_engine.py        # 报告引擎（重复，待清理）
├── data/              # 报告数据（PROJ-007角色目录规范）
│   ├── openclaw/      # 🦞 小龙的数据
│   │   ├── _push/queue/        # 任务队列
│   │   ├── daily/              # 日报存档
│   │   ├── weekly/             # 周报存档
│   │   ├── reports/            # 报告归档
│   │   ├── pushed/             # 已推送报告
│   │   ├── shadow_account/     # 影子账户记录
│   │   └── logs/               # 日志
│   ├── hermes/        # 🐴 小马的数据
│   │   └── _push/queue/        # 任务队列
│   └── shared/        # 共享数据
│       └── symbols.json         # 标的列表配置
└── config/            # 配置
    ├── cron_config_openclaw.json   # 小龙定时任务配置
    ├── cron_config_hermes.json     # 小马定时任务配置
    └── shared/                     # 共享配置
```

## 三、目录规范（PROJ-007）

| 目录 | 说明 |
|-----|------|
| `data/openclaw/` | 🦞 小龙的数据（写入） |
| `data/openclaw/_push/queue/` | 任务队列 |
| `data/openclaw/daily/` | 日报存档 |
| `data/openclaw/weekly/` | 周报存档 |
| `data/openclaw/reports/` | 报告归档 |
| `data/openclaw/logs/` | 日志 |
| `data/hermes/` | 🐴 小马的数据 |
| `data/shared/` | 共享数据（所有角色可读） |
| `modules/` | 核心逻辑模块（共享使用） |
| `scripts/` | CLI入口脚本（仅保留入口，不重复逻辑） |

**⚠️ 注意**：所有新输出的数据必须写入 `data/openclaw/` 或 `data/hermes/` 目录

## 四、报告类型与标准

### 4.1 早报（09:00）

| 内容项 | 说明 | 数据源 |
|-------|------|--------|
| **市场概览** | 大盘指数、涨跌家数、北向资金 | market-data |
| **热点板块** | 涨幅排行、资金流向 | stock-analysis |
| **策略信号** | 今日策略信号汇总 | strategy |
| **风控提示** | 风险指标、止损提醒 | compliance |
| **投资建议** | 今日操作建议 | stock-analysis |

### 4.2 午报（12:30）

| 内容项 | 说明 | 数据源 |
|-------|------|--------|
| **上午复盘** | 上午行情回顾 | market-data |
| **板块轮动** | 上午板块表现 | stock-analysis |
| **资金动向** | 上午资金流向 | stock-analysis |
| **持仓监控** | 当前持仓盈亏 | tools |
| **午间点评** | 上午行情点评 | stock-analysis |

### 4.3 晚报（18:30）

| 内容项 | 说明 | 数据源 |
|-------|------|--------|
| **全天复盘** | 全天行情回顾 | market-data |
| **热点分析** | 热点板块深度分析 | stock-analysis |
| **策略执行** | 今日策略执行情况 | strategy |
| **收益统计** | 今日收益、累计收益 | tools |
| **明日展望** | 明日行情展望 | stock-analysis |

### 4.4 周报（周日）

| 内容项 | 说明 | 数据源 |
|-------|------|--------|
| **本周回顾** | 本周行情总结 | market-data |
| **收益分析** | 本周收益、累计收益 | tools |
| **策略表现** | 本周策略表现 | strategy |
| **风险评估** | 本周风险指标 | compliance |
| **下周计划** | 下周操作计划 | stock-analysis |

### 4.5 报告格式标准

| 格式项 | 标准 |
|-------|------|
| **标题** | `YYYY-MM-DD [早报/午报/晚报/周报]` |
| **格式** | Markdown |
| **语言** | 中文 |
| **长度** | 早报≤800字、午报≤600字、晚报≤1000字、周报≤2000字 |
| **风格** | 简洁、专业、数据驱动 |

## 五、报告生成流程

| 步骤 | 操作 | 产出物 | 责任人 |
|-----|------|--------|--------|
| 1 | 数据采集 | 行情、持仓、信号数据 | 🦞 小龙 |
| 2 | 分析处理 | 市场分析、策略评估 | 🦞 小龙 |
| 3 | 报告生成 | Markdown报告 | 🦞 小龙 |
| 4 | 质量检查 | 报告内容审核 | 🦞 小龙 |
| 5 | 报告推送 | 推送至指定渠道 | 🦞 小龙 |
| 6 | 报告归档 | 保存到历史目录 | 🦞 小龙 |

## 六、核心模块说明

| 模块 | 文件路径 | 功能 |
|-----|---------|------|
| 报告引擎 | `modules/report/report_engine.py` | 报告生成核心引擎 |
| 标的画像 | `modules/report/profile_section.py` | 标的画像模块 |

## 七、工作流

| 工作流 | 说明 |
|-------|------|
| W1 | 每日早报：market-data → stock-analysis → report → push |
| W5 | 成长日报：growth → learning → compliance → generate → push |

## 八、对外接口

| 接口 | 说明 | 调用方式 |
|-----|------|---------|
| generate_daily() | 生成日报 | `python scripts/daily_brain_report.py` |
| generate_noon() | 生成午报 | `python scripts/noon_brain_report.py` |
| generate_evening() | 生成晚报 | `python scripts/evening_brain_report.py` |
| generate_weekly() | 生成周报 | `python scripts/weekly_brain_report.py` |
| push_report() | 推送报告 | `python scripts/daily_brain_report.py --push` |

## 九、个性化报告定制

### 9.1 角色差异化报告

| 角色 | 报告定位 | 核心内容 |
|-----|---------|---------|
| **🦞 小龙（运营）** | 执行日报 | 信号生成、策略执行、交易记录 |
| **🐴 小马（投研）** | 分析日报 | 标的分析、因子表现、策略优化 |
| **🌲 小树（治理）** | 治理日报 | 合规检查、进度跟踪、风险评估 |
| **🌞 向阳（决策）** | 综合日报 | 核心指标、投资建议、风险预警 |

### 9.2 报告模板定制

```json
{
  "report_template": {
    "name": "xiaolong_daily",
    "role": "openclaw",
    "sections": [
      {"name": "market_overview", "enabled": true, "priority": 1},
      {"name": "signal_summary", "enabled": true, "priority": 2},
      {"name": "trade_execution", "enabled": true, "priority": 3},
      {"name": "risk_alerts", "enabled": true, "priority": 4},
      {"name": "strategy_performance", "enabled": false, "priority": 5}
    ],
    "push_channels": ["feishu", "telegram"],
    "push_time": "09:00"
  }
}
```

### 9.3 内容模块配置

| 模块 | 说明 | 适用角色 |
|-----|------|---------|
| market_overview | 市场概览 | 所有角色 |
| signal_summary | 信号汇总 | 小龙、向阳 |
| trade_execution | 交易执行 | 小龙、向阳 |
| risk_alerts | 风险告警 | 所有角色 |
| strategy_performance | 策略表现 | 小马、向阳 |
| stock_analysis | 标的分析 | 小马、向阳 |
| factor_performance | 因子表现 | 小马 |
| compliance_check | 合规检查 | 小树、向阳 |
| progress_tracking | 进度跟踪 | 小树、向阳 |

### 9.4 个性化配置流程

| 步骤 | 操作 | 说明 |
|-----|------|------|
| 1 | 选择角色 | 确定报告接收角色 |
| 2 | 选择模板 | 选择预设模板或自定义 |
| 3 | 配置模块 | 启用/禁用内容模块 |
| 4 | 设置优先级 | 调整模块显示顺序 |
| 5 | 配置推送 | 设置推送渠道和时间 |
| 6 | 保存配置 | 保存到配置文件 |

### 9.5 报告定制接口

| 接口 | 说明 | 功能 |
|-----|------|------|
| create_template() | 创建模板 | 创建自定义报告模板 |
| configure_report() | 配置报告 | 配置报告内容和推送 |
| get_user_config() | 获取配置 | 获取用户的报告配置 |
| update_config() | 更新配置 | 更新报告配置 |

## 十、定时任务

| 任务 | 角色 | 配置文件 | 执行时间 |
|-----|------|---------|---------|
| 早报生成推送 | 🦞 小龙 | `config/cron_config_openclaw.json` | 09:00 |
| 午报生成推送 | 🦞 小龙 | `config/cron_config_openclaw.json` | 12:30 |
| 晚报生成推送 | 🦞 小龙 | `config/cron_config_openclaw.json` | 18:30 |
| 周报生成推送 | 🦞 小龙 | `config/cron_config_openclaw.json` | 周日 10:00 |

**同步原则**：改了 scheduler 里的任务 → 必须同步更新 `config/cron_config_openclaw.json`

## 十、报告→洞察提取→记忆注入闭环

### 10.1 闭环流程

```
报告生成 → 关键洞察提取 → 记忆注入 → 知识复用
     ↑                                        |
     └────────────────────────────────────────┘
```

### 10.2 关键洞察提取规则

| 洞察类型 | 提取来源 | 存储内容 |
|---------|---------|---------|
| **市场趋势** | 早报/晚报市场概览 | 趋势方向、强度、持续时间 |
| **热点板块** | 热点分析章节 | 板块名称、涨幅、资金流向 |
| **策略表现** | 策略执行章节 | 策略名称、收益、回撤 |
| **风险信号** | 风控提示章节 | 风险类型、级别、应对措施 |
| **投资机会** | 投资建议章节 | 标的、理由、目标价 |

### 10.3 记忆注入流程

| 步骤 | 操作 | 产出物 |
|-----|------|--------|
| 1 | 报告生成后自动提取关键洞察 | 洞察列表 |
| 2 | 结构化存储到记忆系统 | 记忆条目 |
| 3 | 添加时间戳和标签 | 可检索 |
| 4 | 建立关联关系 | 跨时间维度分析 |

### 10.4 知识复用机制

| 复用场景 | 操作 | 价值 |
|---------|------|------|
| **趋势延续判断** | 检索历史同类趋势 | 判断持续性 |
| **板块轮动识别** | 对比历史板块表现 | 识别轮动规律 |
| **策略对比分析** | 跨时间对比策略表现 | 评估策略进化 |
| **风险预警** | 检索历史风险事件 | 预判风险 |

### 10.5 洞察注入模板

```markdown
# 报告洞察 - [报告类型] [日期]

## 一、市场趋势
- 趋势方向：
- 关键指标：
- 持续时间：

## 二、热点板块
| 板块 | 涨幅 | 资金流向 |

## 三、策略表现
| 策略 | 收益 | 回撤 |

## 四、风险信号
| 风险类型 | 级别 | 应对措施 |

## 五、投资机会
| 标的 | 理由 | 目标价 |
```

## 十一、铁律

> **【铁律】报告必须准时、准确、完整**
> 
> 1. 报告必须按时生成推送，不得延误
> 2. 报告数据必须准确无误，禁止使用错误数据
> 3. 报告内容必须完整，不得遗漏关键信息
> 4. 报告推送后必须归档，便于追溯
> 5. 报告格式必须统一，符合标准模板