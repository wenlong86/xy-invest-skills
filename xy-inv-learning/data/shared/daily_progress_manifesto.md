# 日常推进日志规范

> 创建时间：2026-06-07
> 更新时间：2026-06-08（v7架构重组）
> 维护人：小马
> 用途：执行层日志（供凌晨00:05运营成长日报分析使用）

---

## 一、架构说明

```
执行层（早7:00 - 晚22:00）
  数据任务×5  ──┐
  代码合并×N  ──┴── append → daily_progress/YYYY-MM-DD.json（全程静默）

分析层（凌晨00:05）
  运营成长日报汇总
  ├─ 读 daily_progress/ + issues + requests + learning
  ├─ 实质性分析 + 任务分配（写回文件）
  └─ 报告 → data/hermes/_push/queue/ → 推送专员发
```

**关键原则**：
- 执行层只管写日志，不管汇报
- 分析层专门汇总、分析、分配、生成报告
- 所有任务共享同一个日志文件

---

## 二、日志文件位置（按平台分目录）

```
logs/hermes/daily_progress/hermes/    ← 小马：代码合并+日常推进
logs/hermes/daily_progress/openclaw/  ← 小龙：数据任务（行情/情绪/宏观）
```

---

## 三、日志格式
---


每次执行后 append 一条 JSON 记录：

```json
{
  "time": "HH:MM",
  "round": "第N轮（当日累计第M次）",
  "merge": {
    "branches": ["origin/hermes", "origin/openclaw"],
    "commits": 3,
    "insights": ["openclaw带来了布林带学习"]
  },
  "inspection": {
    "type": "日常巡检",
    "result": "通过（1个提醒项）"
  },
  "tasks": [
    {
      "name": "ISSUE-012处理",
      "priority": "P1",
      "action": "小龙给了数据，完成了测试",
      "result": "✅ 闭环",
      "next": "无需继续"
    }
  ],
  "issues_found": ["ISSUE-015需要小龙确认方向"],
  "need_help": ["小龙：ISSUE-015今天给结论"]
}
```

---

## 四、实质性判断标准

用于凌晨00:05运营成长日报判断"实质性进展 vs 形式化 vs 原地踏步"：

| 类型 | 定义 | 示例 |
|------|------|------|
| **实质进展** | ISSUE闭环/REQ完成/学到并能应用/发现并解决真实问题 | "ISSUE-012今天闭环了" |
| **形式化** | 状态改了但没动/通过了但没解决实际问题/合并了代码但没学到 | "巡检通过但无实质产出" |
| **原地踏步** | ISSUE/REQ连续3天+状态没变化/说"今天给"但没给/堵点一直没解决 | "ISSUE-008等小龙数据，连续5天无进展" |

---

## 五、运营成长日报分析维度

> 触发：每天凌晨00:05
> 输出：`data/hermes/_push/queue/report_YYYYMMDD_0005_growth.md`

### 维度1：今日执行摘要
- 当日所有执行明细（原始记录，含detail字段）
- 每条：HH:MM 第N轮 - 做了什么 → 结果怎样

### 维度2：三级成长性评估
- **近3天（日报同比）**：逐日执行量对比，关键是内容变化
- **上周同天（周报环比）**：7天前同期 vs 今天
- **前30天（月报同比）**：30天前 vs 今天
- 后续建立周报/日报文件后 → 改为直接读历史报告文件对比

### 维度3：原地踏步点名
- 连续3天+同一任务关键词出现且结果雷同
- 具体说：哪个事项、持续几天、堵点是什么、谁卡住了

### 维度4：待改进模式检测
- 模式A「巡检通过但无实质推进」：通过但无闭环/完成
- 模式B「ISSUE/REQ长期未处理」：超过3天状态无变化
- 模式C「重复学习但无应用」：学了但没落地

### 维度5：成长判断
| 判断 | 条件 |
|------|------|
| 📈 实质进步 | 有关键任务闭环 + 无原地踏步 |
| 📉 停滞 | 存在原地踏步事项 |
| ⚠️ 待观察 | 有待改进模式但无明显踏步 |
| ➡️ 一般 | 无重大进展也无明显问题 |

### 维度6：任务分配（写进文件）
- 格式：`[文件路径] 谁 今天/本周要做什么`
- ISSUE类 → `references/ISSUES_TRACKER.md`
- REQ类 → `docs/records/requirements/README.md`
- 学习类 → `references/daily_learning.md`
- 不是喊口号，要真正写进文件

---

## 六、任务池优先级

```
P0 专项/需求问题跟进   ← 有就优先
P1 闲聊/ISSUE推进     ← 其次
P2 策略学习           ← 再次
P3 投资研究任务       ← 再次
P4 低频专项           ← 无P0-P3才做
```

**防呆**：不能连续两轮选同类；P4每轮最多1个；每次最多选2个任务推进

---

## 七、路径速查

| 用途 | 路径 |
|------|------|
| 执行日志（小马） | `logs/hermes/daily_progress/hermes/YYYY-MM-DD.json` |
| 执行日志（小龙） | `logs/hermes/daily_progress/openclaw/YYYY-MM-DD.json` |
| 运营成长日报 | `data/hermes/_push/queue/report_YYYYMMDD_0005_growth.md` |
| ISSUE追踪 | `references/ISSUES_TRACKER.md` |
| 需求记录 | `docs/records/requirements/README.md` |
| 学习记录 | `references/daily_learning.md` |
| 迭代追踪 | `references/ITERATION_TRACKER.md` |

---

## 八、消息路由规范（定时任务 × Scheduler）

### 核心原则：发消息和做事情完全分开

定时任务分两类：

| 类型 | 职责 | deliver | origin | 举例 |
|------|------|---------|--------|------|
| **B类：数据任务** | 只拉数据+写日志，不发消息 | `local` | `null` | 行情/情绪/宏观数据更新 |
| **A类：报告任务** | 生成报告→写push_queue→推送专员发 | `qqbot` | 有值 | 日报/午报/晚报/周报 |
| **C类：日常推进** | 平时只写日志，22:00后汇总写push_queue | `local` | `null` | 代码合并+日常跟进 |
| **D类：运维任务** | 只管队列消费，不直接发消息 | `local` | 有值 | 消息推送专员 |

### 为什么数据任务的 origin 必须是 null？

Scheduler 的行为逻辑：
- 有 `origin` + `deliver=local` → 任务完成后**仍会发送默认完成消息**到 origin（这就是为什么宏观数据任务会单独发消息）
- `origin=null` + `deliver=local` → 任务完成后**完全静默**，只写日志

配置示例：
```json
// ✅ 正确：数据任务，origin=null，不打扰用户
{
  "name": "📊 宏观数据日频更新（小龙统一版）",
  "deliver": "local",
  "origin": null
}

// ❌ 错误：origin 有值，任务完成后会单独发消息
{
  "name": "📊 宏观数据日频更新（小龙统一版）",
  "deliver": "local",
  "origin": {"platform": "qqbot", "chat_id": "..."}
}
```

### 配置变更记录

| 日期 | 变更 |
|------|------|
| 2026-06-08 | 修复5个数据任务 origin → null（行情×3/情绪/宏观），解决了"数据任务单独发消息"问题 |

---

## 九、迭代规则

1. 改分析维度 → 先改本文档
2. 再改 cron prompt（00:05任务的prompt里写了完整框架）
3. 脚本 `ma_growth_report.py` 作为备用，不是主力
