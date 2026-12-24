# 🌻 向阳投资大脑 - 工作流编排手册

> **子技能配合流程的详细说明**

---

## 一、工作流总览

| 工作流 | 触发时间 | 负责人 | 涉及子技能 | 输出产物 |
|-------|---------|--------|-----------|---------|
| **W1: 每日早报** | 08:10 | 🦞 小龙 | market-data → stock-analysis → report → push | 早报推送 |
| **W2: 每4小时推进** | 每4小时 | 🦞 小龙 | process → memory → compliance → log | 巡检报告 |
| **W3: 专项推进** | 手动 | 🌳 小树 | process → run_discussion → growth → verify | 专项报告 |
| **W4: 策略研究交付** | 手动 | 🐴 小马 | strategy → backtest → iterate → handover → signal | 策略信号 |
| **W5: 成长日报** | 00:15 | 🦞 小龙 | growth → learning → compliance → generate → push | 成长报告 |
| **W6: 周复盘** | 周日22:00 | 🦞 小龙 | report → strategy → growth → summary | 周报推送 |

---

## 二、详细工作流设计

### W1: 每日早报流程

```
[08:10] trigger
     ↓
[market-data] 获取行情数据、自选股、持仓股
     ↓
[stock-analysis] 技术面分析、资金面分析、基本面扫描
     ↓
[report] 生成早报MD文档
     ↓
[communication] 推送到指定渠道（企业微信/钉钉）
     ↓
[memory] 记录早报内容到记忆系统
```

**配合要点**：
- market-data 输出 `data/openclaw/daily_data.json`
- stock-analysis 读取该文件，输出 `data/openclaw/analysis_result.json`
- report 读取分析结果，生成 `reports/daily_report_YYYYMMDD.md`
- communication 读取报告文件，执行推送

---

### W2: 每4小时推进流程

```
[02:20/06:20/10:20/14:20/18:20/22:20] trigger
     ↓
[process] 检查任务队列、代码合并、状态同步
     ↓
[memory] 更新工作记录、迭代日志
     ↓
[compliance] 止损检查、仓位检查、合规验证
     ↓
[report] 生成巡检日志
     ↓
[communication] 异常情况推送告警
```

**配合要点**：
- process 负责流程编排，调用其他子技能
- compliance 在发现异常时直接触发 communication
- 正常情况仅记录日志，不推送

---

### W3: 专项推进流程

```
[手动触发] trigger(process.run_discussion)
     ↓
[process] 解析专项需求、分配任务
     ↓
[stock-analysis] 根据需求进行深度分析
     ↓
[strategy] 策略回测、参数优化
     ↓
[growth] 跟踪执行进度、分析成长性
     ↓
[process] 验证闭环条件
     ↓
[memory] 归档专项成果
```

**配合要点**：
- 由小树发起，协调小龙和小马
- 按需调用相关子技能
- 完成后自动归档

---

### W4: 策略研究交付流程

```
[手动触发] trigger(strategy.research)
     ↓
[strategy] 策略设计、因子挖掘
     ↓
[backtest] 历史回测、参数优化
     ↓
[strategy] 迭代改进、风险评估
     ↓
[compliance] 合规审查、止损规则制定
     ↓
[handover] 交付给小龙运营
     ↓
[market-data] 部署实时信号生成
```

**配合要点**：
- 小马完成策略开发后交付小龙
- compliance 确保策略符合风控要求
- 交付后由小龙负责日常运营

---

### W5: 成长日报流程

```
[00:15] trigger
     ↓
[growth] 收集当日执行数据、分析成长性指标
     ↓
[learning] 汇总学习成果、知识更新
     ↓
[compliance] 验证执行合规性
     ↓
[report] 生成成长日报
     ↓
[communication] 推送给相关人员
```

**配合要点**：
- 汇总小龙和小马的当日工作
- 输出个人成长和团队成长分析
- 包含任务分配建议

---

## 三、子技能间通讯规范

### 通讯类型定义

| 类型 | 适用场景 | 通讯方式 | 示例 |
|-----|---------|---------|------|
| **A类** | 输出产物（日志、报告、MD文档） | 直接读约定路径文件 | `reports/*.md`, `data/*.json` |
| **B类** | 实时数据查询（行情、信号） | CLI调用（只允许SELECT） | `python -m market_data query --code 000001` |
| **C类** | 触发动作（生成报告、推送） | CLI调用（异常返回空数据） | `python -m report generate --type daily` |

### 数据流转路径

```
data/
├── openclaw/           # 🦞 小龙专属
│   ├── daily_data.json
│   ├── analysis_result.json
│   └── compliance_report.json
├── hermes/             # 🐴 小马专属
│   ├── strategy_params.json
│   ├── backtest_result.json
│   └── learning_notes.json
└── shared/             # 🔄 共享
    ├── watchlist.json       # 自选股
    ├── portfolio.json       # 持仓
    └── config.json          # 配置
```

---

## 四、三角色协作规则

### 协作流程图

```
用户/外部事件
     ↓
┌──────────────────────────────────────────────────┐
│              🌳 小树 (流程编排)                   │
│  ┌────────────────────────────────────────────┐  │
│  │  process → 解析需求 → 分配任务              │  │
│  └────────────────────────────────────────────┘  │
     ↓                        ↓
┌─────────────┐        ┌─────────────┐
│   🦞 小龙   │        │   🐴 小马   │
│  (运营)     │        │  (开发)     │
├─────────────┤        ├─────────────┤
│market-data  │        │  strategy   │
│   report    │        │stock-analysis│
│ compliance  │        │   growth    │
│             │        │  learning   │
└──────┬──────┘        └──────┬──────┘
       │                      │
       └──────────┬───────────┘
                  ↓
            [成果汇总]
                  ↓
            [memory归档]
                  ↓
            [communication推送]
```

### 协作原则

1. **小马做研究**：策略开发、回测、迭代优化
2. **小龙做运营**：数据拉取、报告推送、7×24监控
3. **小树做支撑**：流程设计、工具开发、跨角色协调
4. **策略交付**：小马完成后交付小龙运营
5. **双向学习**：小龙和小马互相学习对方的成果

---

## 五、异常处理流程

### 告警触发条件

| 异常类型 | 触发条件 | 处理子技能 | 告警级别 |
|---------|---------|-----------|---------|
| 止损触发 | 持仓亏损 > 止损线 | compliance → communication | 🔴 紧急 |
| 数据异常 | 数据源拉取失败 | market-data → communication | 🟡 警告 |
| 执行超时 | 任务执行超时 | process → communication | 🟡 警告 |
| 合规违规 | 仓位超限/集中度过高 | compliance → communication | 🔴 紧急 |

### 异常处理流程

```
异常检测
     ↓
[compliance/process] 确认异常
     ↓
[communication] 推送告警（分级）
     ↓
[memory] 记录异常日志
     ↓
[process] 触发恢复流程（自动/手动）
     ↓
[compliance] 验证恢复结果
```
