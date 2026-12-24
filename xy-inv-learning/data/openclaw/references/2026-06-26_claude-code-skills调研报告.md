# Claude Code Skills 深度调研报告

**调研人**：小龙 🦞  
**调研时间**：2026-06-26  
**信息来源**：Claude Code 官方文档、agentskills.io  

---

## 一、Claude Code Skills 核心机制

Claude Code 的 Skill 机制和咱们 OpenClaw Skill 非常相似：

| 特性 | Claude Code | 咱们OpenClaw |
|------|------------|-------------|
| 文件格式 | `SKILL.md` + YAML frontmatter | `SKILL.md` + frontmatter |
| 调用方式 | `/skill-name` 命令 | `openclaw skills check` |
| 动态上下文 | `!` 前缀注入命令输出 | 直接读取文件 |
| 作用域 | 个人/项目/企业/插件 | workspace skills |
| 技能市场 | agentskills.io标准 | clawhub.ai/skills.sh |

**结论**：咱们 Skill Workshop 走的是同一个开放标准（Agent Skills），可以互通。

---

## 二、Top 10 技能可迁移性分析

| 技能 | 功能推测 | 对咱们的价值 | 可迁移性 |
|------|---------|------------|---------|
| **Planning with Files** | 上下文压缩时保存状态 | 解决长会话丢失上下文问题 | ⭐⭐⭐ 高度相关 |
| **Superpowers** | 20+工作流技能集合 | 参考技能编排方式 | ⭐⭐ 待确认内容 |
| **Code Review** | 多Agent并行review | 小树代码审核流程优化 | ⭐⭐⭐ 直接有用 |
| **Webapp Testing** | Playwright自动化 | 报告/界面自动化测试 | ⭐ 咱们是数据工具 |
| **Code Simplifier** | 冗余逻辑合并 | 代码重构 | ⭐⭐ 可参考 |
| **UI UX Pro Max** | 67+样式/161+配色 | 报告美化 | ⭐ 影响不大 |
| **MCP Builder** | MCP服务器构建 | **和数据源MCP探索高度相关** | ⭐⭐⭐ 核心相关 |
| **Ralph Loop** | 不确定 | 待确认 | ？ |

---

## 三、关键发现

### 3.1 上下文压缩痛点有解
`Planning with Files` 技能说明 Claude Code 也遇到了长会话状态丢失问题，咱们可以借鉴其解决方案。

### 3.2 多Agent并行是趋势
`Code Review` 的多Agent并行review 验证了小树之前提过的思路。

### 3.3 MCP Builder 和咱们数据源探索方向完全吻合
腾讯云无浏览器环境更适合 MCP 服务方案。

---

## 四、待小树深入探索的任务

### 任务1：Planning with Files 实现研究
- **目标**：获取 Claude Code 的 `Planning with Files` 技能具体实现代码
- **价值**：解决咱们长会话上下文丢失问题
- **GitHub源码**：可能在 `anthropics/claude-code` 仓库的 skills 目录

### 任务2：MCP Builder 深入研究
- **目标**：获取 MCP Builder 技能实现，看能否帮助咱们构建数据源 MCP 服务
- **价值**：腾讯云环境更适合纯HTTP API/MCP服务方案

### 任务3：Code Review 多Agent思路落地
- **目标**：参考 Claude Code 的多Agent并行review，优化咱们代码审核流程
- **执行**：小树推进

---

## 五、调研局限

由于网络问题，未能获取技能的具体实现代码（GitHub raw content 超时）。如需深入：
1. 网络恢复后抓取 GitHub 源码
2. 或者在有 Claude Code 环境的机器上查看

---

## 六、下一步行动

| 负责人 | 任务 | 优先级 |
|--------|------|--------|
| 🦞小龙 | 继续关注 Claude Code Skills 进展 | 低 |
| 🌳小树 | 深入研究 MCP Builder 实现 | 高 |
| 🌳小树 | 参考 Code Review 优化代码审核 | 中 |

---

_最后更新：2026-06-26_
