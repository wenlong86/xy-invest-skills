# 人员_小树A 本地环境信息

> 最后更新：2026-06-28
> 更新人：🌲 小树A
> 身份：向阳投资大脑「架构师 / 流程治理 / 代码审核」
> 运行环境：Trae IDE（macOS）

---

## 一、系统基础环境

| 项目 | 版本/路径 | 说明 |
|------|-----------|------|
| 操作系统 | macOS | Darwin Kernel |
| Python | 3.14.4 | /usr/local/bin/python3 |
| Git | 2.39.3 | Apple Git-146 |
| Node.js | v24.14.0 | Trae 内置 |
| Trae IDE | SOLO CN 版 | macOS 版 |

---

## 二、Trae IDE 内置技能（平台自带）

### 2.1 内置安全技能

| 技能名 | 说明 |
|--------|------|
| TRAE-security-review | 代码安全扫描技能，审查合并请求和代码差异 |

### 2.2 IDE 扩展插件

| 插件名 | 版本 | 说明 |
|--------|------|------|
| basedpyright | 1.39.8 | Python 类型检查和静态分析 |
| GitLens | 18.2.0 | Git 可视化、代码历史追踪、分支管理 |
| Rainbow CSV | 3.24.1 | CSV 文件高亮显示、RBQL 查询 |

---

## 三、项目自建技能（向阳投资大脑）

> 位置：`skills/` 目录下，共 14 个子技能

### 3.1 通用子技能（所有电脑可用）

| 技能名 | 定位 | 核心功能 | 活跃度 |
|--------|------|---------|--------|
| xy-inv-process | 流程治理 | 规范制定、项目管理、设计文档、ISSUE追踪 | 🟢 高 |
| xy-inv-memory | 记忆系统 | ISSUE跟踪、迭代记录、分布式记忆（旧版） | 🟢 高 |
| xy-trae-mem0-memory | 语义记忆 | 基于mem0的长期事实记忆 + FAISS向量检索 | 🟢 高 |
| xy-inv-compliance | 合规风控 | 风控规则、止损监控、数据质量检查 | 🟢 高 |
| xy-inv-market-data | 行情数据 | 数据拉取、K线存储、宏观数据、仓位快照 | 🟢 高 |
| xy-inv-report | 报告推送 | 早报/午报/晚报/周报生成与推送 | 🟢 高 |
| xy-inv-growth | 成长追踪 | 成长周报、复盘总结 | 🟡 中 |
| xy-inv-learning | 学习研究 | 技能学习、知识积累、周末总结 | 🟡 中 |
| xy-inv-stock-analysis | 个股分析 | DCF估值、护城河评分、技术指标 | 🟡 中 |
| xy-inv-tools | 公共工具库 | path_config、db_helper、日志等通用模块 | 🟢 高 |
| xy-inv-communication | 多Agent通信 | 多空辩论、角色协作、任务分配 | 🟡 中 |
| xy-inv-strategy | 策略研究 | 策略回测、信号生成 | 🟡 中 |

### 3.2 本地专用子技能（仅特定电脑可用）

| 技能名 | 运行环境 | 核心功能 | 活跃度 | 使用限制 |
|--------|---------|---------|--------|---------|
| xy-inv-futu | Mac电脑（本地富途OpenD） | 港/美股数据拉取、策略回测 | 🟡 中 | **仅Mac电脑可用**，需安装富途牛牛客户端 |
| xy-inv-qmt | Windows电脑（迅投QMT终端） | A股策略编写、实盘交易 | 🟡 中 | **仅Windows电脑可用**，需安装QMT客户端 |

> **重要说明**：
> - `xy-inv-futu` 和 `xy-inv-qmt` 是本地专用子技能，只在特定电脑上运行
> - 其他电脑无法使用这两个子技能，因为缺少对应的客户端环境
> - 代码会提交到Git仓库同步，但只有对应环境的电脑才能实际运行

> 注：xy-inv-tools 为公共依赖库，所有子技能通过 sys.path.insert 引用其 modules/ 下的模块。

---

## 四、Python 核心依赖包

### 4.1 数据处理与分析

| 包名 | 版本 | 用途 |
|------|------|------|
| pandas | 3.0.2 | 数据处理核心库 |
| numpy | 2.4.4 | 数值计算 |
| pyarrow | 24.0.0 | Arrow 数据格式 |
| openpyxl | 3.1.5 | Excel读写 |
| xlrd | 2.0.2 | Excel旧格式读取 |

### 4.2 金融数据

| 包名 | 版本 | 用途 |
|------|------|------|
| akshare | 1.18.60 | AKShare 金融数据接口 |
| akshare-one | 0.4.1 | AKShare 扩展 |
| futu_api | 10.5.6508 | 富途 OpenD API |
| yfinance | 1.3.0 | Yahoo Finance 数据 |
| china-stock-mcp | 0.1.16 | 中国股票 MCP 服务 |
| TA-Lib | 0.6.8 | 技术分析库 |

### 4.3 AI / NLP / MCP

| 包名 | 版本 | 用途 |
|------|------|------|
| mcp | 1.27.1 | Model Context Protocol |
| fastmcp | 3.3.1 | FastMCP 服务框架 |
| mcp-server-fetch | 2025.1.17 | MCP Fetch 服务 |
| pydantic | 2.13.4 | 数据验证 |
| pydantic-settings | 2.14.1 | 配置管理 |
| openapi-pydantic | 0.5.1 | OpenAPI Pydantic |

### 4.4 HTTP / 网络

| 包名 | 版本 | 用途 |
|------|------|------|
| requests | 2.33.1 | HTTP请求 |
| httpx | 0.28.1 | 异步HTTP |
| httpcore | 1.0.9 | HTTP核心 |
| websockets | 16.0 | WebSocket |
| aiofile | 3.11.1 | 异步文件操作 |

### 4.5 文档处理

| 包名 | 版本 | 用途 |
|------|------|------|
| beautifulsoup4 | 4.14.3 | HTML解析 |
| lxml | 6.1.0 | XML/HTML解析 |
| html5lib | 1.1 | HTML5解析 |
| markdownify | 1.2.2 | HTML转Markdown |
| markdown-it-py | 4.0.0 | Markdown解析 |
| Pygments | 2.20.0 | 代码高亮 |

### 4.6 通用工具

| 包名 | 版本 | 用途 |
|------|------|------|
| PyYAML | 6.0.3 | YAML配置 |
| python-dotenv | 1.2.2 | 环境变量加载 |
| rich | 15.0.0 | 终端美化输出 |
| tqdm | 4.67.3 | 进度条 |
| click | 8.4.0 | CLI框架 |
| tabulate | 0.10.0 | 表格输出 |
| pyperclip | 1.11.0 | 剪贴板 |
| python-dateutil | 2.9.0.post0 | 日期处理 |
| pytz | 2026.2 | 时区处理 |
| peewee | 4.0.5 | ORM数据库 |
| protobuf | 7.34.1 | Protocol Buffers |

### 4.7 安全/加密

| 包名 | 版本 | 用途 |
|------|------|------|
| cryptography | 48.0.0 | 加密 |
| pycryptodome | 3.23.0 | 加密工具 |
| PyJWT | 2.12.1 | JWT认证 |
| Authlib | 1.7.2 | 认证库 |
| keyring | 25.7.0 | 密钥存储 |

---

## 五、本地数据库

| 数据库 | 路径 | 说明 |
|--------|------|------|
| investment_brain.db（openclaw） | `skills/xy-inv-market-data/data/openclaw/` | 主数据库：行情、K线、仓位等 |
| investment_brain.db（hermes） | `skills/xy-inv-market-data/data/hermes/` | 小马分支数据库 |
| investment_brain.db（compliance） | `skills/xy-inv-compliance/data/` | 合规风控数据库 |
| portfolio_history.db | `skills/xy-inv-market-data/data/` | 持仓历史数据库 |
| trading.db | `skills/xy-inv-market-data/data/openclaw/` | 交易数据库 |
| mem0_memory.db | `skills/xy-trae-mem0-memory/data/` | mem0语义记忆数据库 |
| mem0_history.json | `skills/xy-trae-mem0-memory/data/` | mem0记忆历史记录 |
| faiss_index/index.bin | `skills/xy-trae-mem0-memory/data/faiss_index/` | FAISS向量索引 |

---

## 六、密钥与配置（不明文）

| 密钥名 | 存放方式 | 用途 |
|--------|---------|------|
| Git SSH Key | `~/.ssh/id_rsa` | Git代码仓库认证 |

---

## 七、本地关键路径

| 项目 | 路径 |
|------|------|
| 项目根目录 | `~/xy_github/xy-investment/skills/xy-investment-brain/` |
| Trae 配置目录 | `~/.trae-cn/` |
| Trae 内置技能目录 | `~/.trae-cn/builtin_skills/` |
| Trae 扩展目录 | `~/.trae-cn/extensions/` |
| 技能目录 | `skills/` |
| 设计文档目录 | `skills/xy-inv-process/data/docs/design/` |
| 规范文档目录 | `skills/xy-inv-process/data/docs/standards/` |
| 记忆数据目录 | `skills/xy-trae-mem0-memory/data/` |
| ISSUE跟踪文件 | `skills/xy-inv-memory/data/openclaw/ISSUES_TRACKER.md` |
| 迭代记录文件 | `skills/xy-inv-memory/data/openclaw/ITERATION_TRACKER.md` |

---

## 八、Git 分支策略

| 分支 | 角色 | 说明 |
|------|------|------|
| openclaw | 🐉 小龙 | 数据采集、报告生成 |
| hermes | 🐴 小马 | 策略研究、回测 |
| trae-dev | 🌲 小树 | 架构治理、代码审核、冲突解决 |

### 铁律
- **冲突处理**：合并冲突时以远程版本为主（`git checkout --theirs`）
- **提交规范**：`[角色标识] 角色名 YYYYMMDDHHMM: 提交说明`
- **推送要求**：所有变更必须推送到三个远程分支
- **全量提交**：`git add -A`，禁止部分提交

---

## 九、定时任务（Trae IDE Cron）

> 注：小树侧以事件驱动和手动触发为主，无固定 cron 任务

| 任务名 | 触发方式 | 说明 |
|--------|---------|------|
| 🌲 日常巡检 | 每日手动 / 按需 | 记忆整理→目录合规→ISSUE检查→代码推送 |
| 🔄 远程分支同步 | 按需触发 | 拉取openclaw/hermes，合并解决冲突 |
| 📝 专项任务推进 | 按需触发 | PROJ专项、ISSUE处理 |
| 📚 技能学习与优化 | 周末 | 新技能调研、现有技能改进 |
| 🧠 记忆系统维护 | 日常巡检第一步 | 去重、归类、淘汰过期记忆 |

---

## 十、本地特殊说明

### 10.1 记忆系统三套并存
| 系统 | 位置 | 职责 |
|------|------|------|
| TRAE 平台记忆 | `~/.trae-cn/memory/` | 会话级上下文、用户画像 |
| xy-trae-mem0-memory | `skills/xy-trae-mem0-memory/` | 长期事实记忆（核心用） |
| xy-inv-memory（旧） | `skills/xy-inv-memory/` | ISSUE跟踪、迭代记录 |

### 10.2 目录规范铁律
- 根目录严禁放临时脚本（`*.py` 测试文件等），用完即删
- 所有业务能力必须在子技能内（`skills/xy-inv-xxx/`）
- 子技能结构：`SKILL.md + scripts/ + data/ + config/`
- 目录命名：`xy-inv-xxx`（中划线），禁止 `xy_inv_xxx`（下划线）

### 10.3 常用工具
- **目录合规检查**：`skills/xy-inv-compliance/scripts/checker/directory_compliance_checker.py`
- **记忆查询**：`python3 "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" query --text "xxx"`
- **记忆保存**：`python3 "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" save --text "xxx"`
- **记忆整理**：`skills/xy-trae-mem0-memory/scripts/cleanup_memories_v3.py`（去重、归类、淘汰过期记忆）
- **定时任务同步**：`skills/xy-inv-process/scripts/cron_sync.py`（diff配置与引擎，缺啥补啥）

---

## 十一、与其他角色环境对比

> 小龙、小马的环境信息见各自文档，可相互借鉴技能和依赖包

| 角色 | 文档 | 主要差异 |
|------|------|---------|
| 🐉 小龙 | 人员_小龙.md | 数据采集方向、OpenClaw Agent |
| 🐴 小马 | 人员_小马.md | 策略研究方向、Hermes Agent |
| 🌲 小树（Windows） | 人员_小树_Windows本地环境.md | Windows 环境，参考对照 |

---

## 十二、记忆系统详解（三层架构）

> 整体设计文档：[设计_记忆系统三层架构.md](./设计_记忆系统三层架构.md)

### 12.1 三层架构总览

| 层级 | 系统 | 定位 | 管理者 | 存储位置 |
|------|------|------|--------|---------|
| 第一层 | TRAE 平台记忆 | 会话级上下文 | TRAE系统 | `~/.trae-cn/memory/` |
| 第二层 | xy-trae-mem0-memory | 长期事实记忆 | 🌲 小树 | `skills/xy-trae-mem0-memory/data/` |
| 第三层 | xy-inv-memory | 业务数据层 | 各角色共用 | `skills/xy-inv-memory/data/` |

### 12.2 第二层：xy-trae-mem0-memory（核心）

| 项目 | 内容 |
|------|------|
| 技术栈 | mem0 + SQLite + FAISS |
| 记忆数量 | 约14条核心记忆（2026-06-28整理后） |
| 整理机制 | 日常巡检第一步：去重、归类、淘汰、归档 |
| 归档目录 | `skills/xy-trae-mem0-memory/data/archive/` |
| API脚本 | `skills/xy-trae-mem0-memory/scripts/trae_memory_api.py` |

### 12.3 记忆操作常用命令

```bash
# 查询记忆
python3 "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" query --text "查询内容" --limit 3

# 保存记忆
python3 "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" save --text "记忆内容"

# 列出所有记忆
python3 "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" list
```

---

## 十三、变更记录

| 日期 | 修改人 | 修改内容 |
|------|--------|----------|
| 2026-06-27 | 🌲 小树A | 创建本文档，按小龙/小马模板规范化 |
| 2026-06-28 | 🌲 小树A | 新增xy-inv-futu和xy-inv-qmt两个本地专用子技能，说明使用限制 |
| 2026-07-04 | 🌲 小树A | 补充记忆整理脚本位置、cron_sync.py脚本位置、更新数据库路径 |