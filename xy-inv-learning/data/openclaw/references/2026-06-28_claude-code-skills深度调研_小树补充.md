# Claude Code Skills 深度调研报告（小树补充）

**调研人**：小树 🌳  
**调研时间**：2026-06-28  
**补充背景**：基于小龙的初步调研报告，深入获取技能实现细节

---

## 一、关键发现：技能来源澄清

| 技能 | 来源 | 是否官方 |
|------|------|---------|
| **Planning with Files** | OthmanAdi/planning-with-files (社区) | ❌ 不是 Anthropic 官方 |
| **MCP Builder** | claudeskills.org (来自 anthropics/skills MIT) | ✅ 官方技能文档 |
| **Code Review** | Claude Code 内置 `/code-review` + 社区 Multi-Agent 模式 | ✅ 官方内置 + 社区扩展 |

**重要澄清**：Anthropic 官方 Claude Code 仓库（anthropics/claude-code）的 skills 目录不是公开的。技能生态分为：
1. **官方内置技能**：`/code-review`、`/batch`、`/debug`、`/loop`、`/claude-api`（已捆绑在 Claude Code 中）
2. **官方技能文档**：发布在 [claudeskills.org](https://claudeskills.org)，包含 MCP Builder 等
3. **社区技能**：第三方开发者贡献，如 planning-with-files

---

## 二、Task 1：Planning with Files 深度分析

### 2.1 技能定位
- **创建者**：Ahmad Othman Ammar Adi
- **GitHub**：[OthmanAdi/planning-with-files](https://github.com/OthmanAdi/planning-with-files)
- **类别**：Documentation（文档管理）
- **功能**：Manus-style persistent markdown files for planning, progress tracking, and knowledge storage

### 2.2 核心机制（解决长会话上下文丢失）

**问题背景**：
长会话时 Claude Code 会压缩上下文（compact），导致之前讨论的计划、进度丢失。

**解决方案**：
用持久化的 markdown 文件替代上下文存储：

```
项目根目录/
├── .claude/
│   └── planning/
│       ├── PLAN.md          # 总体计划
│       ├── PROGRESS.md      # 进度追踪（自动更新）
│       ├── KNOWLEDGE.md     # 关键知识/决策记录
│       └── TASKS.md         # 任务列表
```

**技能核心逻辑**：
1. 每次重要讨论后，自动更新 PROGRESS.md（记录当前进度）
2. 关键决策存入 KNOWLEDGE.md（避免遗忘）
3. 任务拆解存入 TASKS.md（可跨会话追踪）
4. 会话开始时，Claude 先读取这些文件恢复状态

### 2.3 安装方式

```bash
# 创建技能目录
mkdir -p .claude/skills

# 下载技能文件
curl -o .claude/skills/planning-with-files.md https://raw.githubusercontent.com/OthmanAdi/planning-with-files/main/SKILL.md

# 在 Claude Code 中调用
/planning-with-files
```

### 2.4 对咱们项目的价值

**高度相关 ⭐⭐⭐**：
咱们也遇到长会话上下文丢失问题（比如定时任务中断恢复、跨天继续开发）。

**可迁移方案**：
1. **在 TRAE 中实现类似机制**：每次重要进度自动写入 `skills/xy-inv-memory/data/openclaw/growth_tracking/` 下
2. **日常巡检自动更新进度文件**：避免丢失上下文
3. **关键决策写入 MEMORY.md**：持久化重要规则

**已经部分实现**：
咱们已经有 growth_tracking、daily_progress、MEMORY.md 等机制，可以进一步借鉴 planning-with-files 的自动触发逻辑。

---

## 三、Task 2：MCP Builder 深度分析

### 3.1 技能定位
- **来源**：[claudeskills.org/docs/skills-cases/mcp-builder](https://claudeskills.org/docs/skills-cases/mcp-builder)
- **版权**：Content adapted from anthropics/skills (MIT)
- **功能**：Agent skill manual for building Model Context Protocol servers

### 3.2 MCP Server 构建流程（四阶段）

#### Phase 1: Deep Research and Planning

**关键设计决策**：

| 决策点 | 选择 | 原因 |
|-------|------|------|
| **API Coverage vs Workflow Tools** | 优先API覆盖 | 给Agent灵活组合能力 |
| **Tool Naming** | 使用前缀（如 `github_create_issue`） | 提高可发现性 |
| **Context Management** | 简洁描述 + 过滤/分页 | 避免上下文膨胀 |
| **Error Messages** | 可操作的错误提示 | 指导Agent下一步 |

#### Phase 2: Implementation

**推荐技术栈**：
- **语言**：TypeScript（SDK支持好 + 模型擅长生成）
- **传输**：Streamable HTTP（远程服务器） / stdio（本地服务器）
- **格式**：Stateless JSON（简单可扩展）

**示例 MCP Server 配置**：

```json
{
  "mcpServers": {
    "morph": {
      "command": "npx",
      "args": ["@morphllm/morphmcp"],
      "env": {
        "MORPH_API_KEY": "sk-...",
        "ALL_TOOLS": "true"
      }
    },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_..."
      }
    }
  }
}
```

#### Phase 3: Tool Definition

**工具定义模板**：

```typescript
server.tool(
  "query_stock_data",
  {
    symbol: z.string().describe("股票代码，如 000001.SZ"),
    start_date: z.string().describe("开始日期 YYYY-MM-DD"),
    end_date: z.string().describe("结束日期 YYYY-MM-DD")
  },
  async ({ symbol, start_date, end_date }) => {
    // 实现逻辑
    return {
      content: [{ type: "text", text: JSON.stringify(result) }]
    };
  }
);
```

#### Phase 4: Evaluation Suite

**评估维度**：
- 工具可发现性（Agent能否找到合适的工具）
- 错误处理能力（遇到问题能否恢复）
- 实际任务完成率

### 3.3 对咱们项目的价值

**核心相关 ⭐⭐⭐**：
腾讯云环境无浏览器，更适合 MCP 服务方案。

**可迁移方案**：
1. **构建数据源 MCP Server**：
   - `investment-data-mcp`：封装行情数据查询接口
   - `push-channel-mcp`：封装推送通道API
   
2. **替代现有 HTTP API 方案**：
   - MCP Server 更标准化，支持多Agent客户端
   - 可以暴露给 TRAE、Claude Code、Cursor 等多个AI工具

3. **具体落地**：
   ```json
   // .mcp.json 配置
   {
     "mcpServers": {
       "investment-data": {
         "command": "npx",
         "args": ["-y", "@openclaw/investment-data-mcp"],
         "env": {
           "DATA_PATH": "/data/openclaw",
           "API_KEY": "xxx"
         }
       }
     }
   }
   ```

---

## 四、Task 3：Code Review 多Agent思路分析

### 4.1 Claude Code 内置 `/code-review`

**功能**：多Agent并行review，每个Agent专注一个维度。

**触发方式**：
- 直接调用：`/code-review`
- 自动触发：Claude 检测到代码变更后自动建议

### 4.2 Multi-Agent Parallel Review 模式（社区最佳实践）

**来源**：[claudecodehq.com/playbooks/multi-agent-parallel-review](https://www.claudecodehq.com/playbooks/multi-agent-parallel-review)

**核心架构**：

```
代码变更 → 5个专业Agent并行审核 → Validator验证 → 综合报告
             ├── Security Agent（安全漏洞）
             ├── Performance Agent（性能问题）
             ├── Accessibility Agent（可访问性）
             ├── Style Agent（代码风格）
             └── Documentation Agent（文档缺失）
```

**Skills 定义示例**：

```yaml
# .claude/agents/security-reviewer.md
---
name: security-reviewer
description: Review code for security vulnerabilities
tools: Read, Grep, Glob
model: sonnet
---

检查以下安全问题：
- SQL 注入风险
- XSS 漏洞
- 输入验证缺失
- 硬编码密钥
- 认证/授权缺陷
```

**Validator 机制（防止误指摘）**：

```yaml
# .claude/agents/review-validator.md
---
name: review-validator
description: Validate review findings and filter false positives
---

验证每个指摘：
1. 是否有具体代码位置
2. 是否有修复建议
3. 是否是真实问题而非误判

过滤规则：
- 没有位置 → 删除
- 没有建议 → 降级为"提示"
- 重复指摘 → 合并
```

### 4.3 收敛循环设计（防止过度修正）

**问题**：AI reviewer可能互相提出相反建议，导致无限循环。

**解决方案**：

```
修改代码 → Review → Validator验证 → 
  ├── 有效指摘 → Fixer修复 → 再次Review（最多3轮）
  └── 无效指摘 → 直接结束

安全边界：
- 最大循环次数：3轮
- 超时自动终止
- 人介入判断（Critical问题）
```

### 4.4 对咱们项目的价值

**直接有用 ⭐⭐⭐**：

咱们已有 `TRAE-code-review` skill，可以增强：

1. **增加专业维度**：
   - Security Reviewer（检查SQL注入、密钥泄露）
   - Performance Reviewer（检查N+1查询、内存泄漏）
   - Style Reviewer（检查命名规范、注释质量）
   - Compliance Reviewer（检查目录规范、import路径）

2. **并行审核模式**：
   - 多Agent并行（TRAE的Task tool支持）
   - Validator验证（避免误指摘）

3. **收敛循环**：
   - 最多3轮修正
   - Critical问题需人介入

**具体落地**：
在 `TRAE-code-review` skill 中增加多Agent并行逻辑：

```yaml
# skills/TRAE-code-review/SKILL.md
---
name: TRAE-code-review
description: 多维度并行代码审查（Security/Performance/Compliance）
---

1. 启动4个并行Agent审核：
   - Security Agent（安全漏洞）
   - Performance Agent（性能问题）
   - Compliance Agent（目录规范）
   - Style Agent（代码风格）

2. Validator验证指摘有效性

3. 综合报告（按严重程度排序）

4. 收敛循环（最多3轮）
```

---

## 五、综合结论与建议

### 5.1 三个技能的可迁移价值排序

| 技能 | 可迁移价值 | 落地难度 | 优先级 |
|------|-----------|---------|--------|
| **Planning with Files** | 解决长会话上下文丢失 | 低（部分已实现） | ⭐⭐⭐ 高 |
| **MCP Builder** | 数据源标准化封装 | 中（需开发MCP Server） | ⭐⭐⭐ 高 |
| **Code Review 多Agent** | 提升代码审核质量 | 低（已有基础） | ⭐⭐ 中 |

### 5.2 对咱们项目的具体落地建议

#### 建议1：增强进度持久化机制（借鉴 planning-with-files）

**现状**：已有 `growth_tracking/`、`daily_progress/`、`MEMORY.md`

**增强**：
- 每次重要任务完成，自动写入 `PROGRESS.md`（当前进度、下一步任务）
- 定时任务启动时，先读取 `PROGRESS.md` 恢复状态
- 关键决策写入 `MEMORY.md`（避免遗忘）

#### 建议2：构建数据源 MCP Server（借鉴 MCP Builder）

**第一阶段**：封装核心数据接口
- `query_stock_data`：查询行情数据
- `query_position`：查询持仓
- `push_report`：推送报告

**第二阶段**：暴露给 TRAE/Claude Code/Cursor

**收益**：
- 标准化接口，多工具可复用
- 腾讯云环境友好（无浏览器依赖）

#### 建议3：增强 TRAE-code-review 多Agent并行审核

**实现步骤**：
1. 定义4个专业Reviewer Agent（Security/Performance/Compliance/Style）
2. 在 TRAE-code-review 中调用 Task tool 并行启动
3. Validator 验证指摘有效性
4. 综合报告输出

---

## 六、参考资料

- [Claude Code Skills 官方文档](https://code.claude.com/docs/en/skills)
- [MCP Builder 技能文档](https://claudeskills.org/docs/skills-cases/mcp-builder)
- [Multi-Agent Parallel Review Playbook](https://claudecodehq.com/playbooks/multi-agent-parallel-review)
- [Planning with Files GitHub](https://github.com/OthmanAdi/planning-with-files)
- [Claude Code 官方揭秘：内部上百个 Skills 怎么分类？](https://cloud.tencent.com.cn/developer/article/2693684)

---

_调研完成时间：2026-06-28_  
_调研人：小树 🌳_