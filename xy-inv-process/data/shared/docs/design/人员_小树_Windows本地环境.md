# 人员_小树 Windows 本地环境信息

> 最后更新：2026-06-28
> 更新人：🌲 小树
> 身份：向阳投资大脑「架构师 / 流程治理 / 代码审核」
> 运行环境：Trae IDE（Windows 11）

---

## 一、系统基础环境

| 项目 | 版本/路径 | 说明 |
|------|-----------|------|
| 操作系统 | Windows 11 | - |
| Python | 3.10.11 | 虚拟环境：TraeAI-7 |
| Git | 2.42.0.windows.2 | C:\Program Files\Git\ |
| Node.js | v22.16.0 | TRAE 内置 |
| Trae IDE | SOLO CN 版 | - |

---

## 二、Trae IDE 内置技能（平台自带）

### 2.1 代码开发类（Code）

| 技能名 | 说明 |
|--------|------|
| web-dev | Web 开发技能，支持前后端项目脚手架生成 |
| web-artisan | 网页工匠（部分模型可用），高质量网页设计与实现 |
| web-design-docs | Web 设计文档生成（部分模型可用） |

### 2.2 办公文档类（Work）

| 技能名 | 说明 |
|--------|------|
| docx | Word 文档处理：解析、生成、批注、格式转换 |
| pdf | PDF 处理：表单填写、页面提取、边界检测、图片转换 |
| pptx | PPT 处理：解析、生成、设计、缩略图、格式转换 |
| xlsx | Excel 处理：公式重算、数据校验、格式处理 |

### 2.3 全局工具类（Global）

| 技能名 | 说明 |
|--------|------|
| skill-creator | 技能创建器：用于创建新的自定义技能 |
| digital-avatar-creator | 数字头像生成器 |

---

## 三、项目自建技能（向阳投资大脑）

> 位置：`skills/` 目录下，共 12 个子技能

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

> 注：xy-inv-tools 为公共依赖库，所有子技能通过 sys.path.insert 引用其 modules/ 下的模块。

---

## 四、Python 核心依赖包

### 4.1 数据处理与分析

| 包名 | 版本 | 用途 |
|------|------|------|
| pandas | 2.3.3 | 数据处理核心库 |
| numpy | 2.2.6 | 数值计算 |
| scikit-learn | 1.7.2 | 机器学习 |
| matplotlib | 3.10.8 | 数据可视化 |
| seaborn | 0.13.2 | 统计可视化 |
| SQLAlchemy | 2.0.49 | ORM数据库操作 |
| openpyxl | 3.1.5 | Excel读写 |
| xlrd | 2.0.2 | Excel旧格式读取 |
| xlsxwriter | 3.2.9 | Excel写入 |

### 4.2 AI / NLP

| 包名 | 版本 | 用途 |
|------|------|------|
| torch | 2.12.1 | PyTorch 深度学习框架 |
| transformers | 5.12.1 | HuggingFace 转换器 |
| sentence-transformers | 5.6.0 | 句子向量编码（语义搜索用） |
| tokenizers | 0.22.2 | 分词器 |
| onnxruntime | 1.20.1 | ONNX 推理引擎 |
| huggingface_hub | 1.21.0 | HF模型库 |
| safetensors | 0.8.0 | 安全张量格式 |

### 4.3 记忆 / 向量搜索

| 包名 | 版本 | 用途 |
|------|------|------|
| faiss-cpu | 1.14.3 | FAISS 向量检索（CPU版） |

### 4.4 金融数据

| 包名 | 版本 | 用途 |
|------|------|------|
| tushare | 1.4.29 | Tushare 金融数据接口 |

### 4.5 文档处理

| 包名 | 版本 | 用途 |
|------|------|------|
| python-docx | 1.2.0 | Word文档处理 |
| python-pptx | 1.0.2 | PPT处理 |
| pypdf | 3.17.4 | PDF处理 |
| pdfplumber | 0.11.9 | PDF表格提取 |
| pdf2image | 1.17.0 | PDF转图片 |
| pdfminer.six | 20251230 | PDF解析 |
| pypdfium2 | 5.7.0 | PDF渲染 |
| reportlab | 4.4.10 | PDF生成 |
| camelot-py | 1.0.9 | PDF表格提取 |
| markdownify | 1.2.2 | HTML转Markdown |
| markitdown | 0.1.5 | 文档转Markdown |
| BeautifulSoup4 | 4.14.3 | HTML解析 |
| lxml | 6.0.4 | XML/HTML解析 |
| pytesseract | 0.3.13 | OCR文字识别 |

### 4.6 通用工具

| 包名 | 版本 | 用途 |
|------|------|------|
| requests | 2.33.1 | HTTP请求 |
| httpx | 0.28.1 | 异步HTTP |
| PyYAML | 6.0.3 | YAML配置 |
| python-dotenv | 1.2.2 | 环境变量加载 |
| rich | 15.0.0 | 终端美化输出 |
| tqdm | 4.67.3 | 进度条 |
| coloredlogs | 15.0.1 | 彩色日志 |
| typer | 0.25.1 | CLI框架 |
| click | 8.4.2 | CLI框架 |
| Pillow | 12.2.0 | 图片处理 |
| opencv-python-headless | 4.13.0.92 | 计算机视觉 |
| jinja2 | 3.1.6 | 模板引擎 |
| regex | 2026.5.9 | 正则表达式 |
| python-dateutil | 2.9.0.post0 | 日期处理 |
| pytz | 2026.1.post1 | 时区处理 |
| certifi | 2026.2.25 | SSL证书 |
| cryptography | 46.0.7 | 加密 |
| bcrypt | 4.0.1 | 密码哈希（如有） |
| pip | 25.3 | 包管理器 |
| setuptools | 81.0.0 | 打包工具 |

### 4.7 其他

| 包名 | 版本 | 用途 |
|------|------|------|
| csvkit | 2.2.0 | CSV工具集 |
| agate | 1.14.2 | 数据分析库 |
| sympy | 1.14.0 | 符号计算 |
| networkx | 3.4.2 | 图论/网络分析 |
| ipython | 7.31.1 | 交互式Python |
| magika | 0.6.3 | 文件类型检测 |
| unoserver | 3.6 | LibreOffice服务器（文档转换） |
| annotated-doc | 0.0.4 | 文档注解 |

---

## 五、本地数据库

| 数据库 | 路径 | 说明 |
|--------|------|------|
| investment_brain.db（openclaw） | `skills/xy-inv-market-data/data/openclaw/` | 主数据库：行情、K线、仓位等 |
| investment_brain.db（hermes） | `skills/xy-inv-market-data/data/hermes/` | 小马分支数据库 |
| investment_brain.db（compliance） | `skills/xy-inv-compliance/data/` | 合规风控数据库 |
| analysis.db | `skills/xy-inv-stock-analysis/data/hermes/` | 个股分析数据库 |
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
| Tushare Token | 环境变量 / 配置文件 | 行情数据接口 |

---

## 七、本地关键路径

| 项目 | 路径 |
|------|------|
| 项目根目录 | `C:\Users\wenlong86\xy_github\xy-investment\` |
| Trae 配置目录 | `C:\Users\wenlong86\.trae-cn\` |
| 技能目录 | `skills\` |
| 设计文档目录 | `skills\xy-inv-process\data\docs\design\` |
| 规范文档目录 | `skills\xy-inv-process\data\docs\standards\` |
| 记忆数据目录 | `skills\xy-trae-mem0-memory\data\` |
| ISSUE跟踪文件 | `skills\xy-inv-memory\data\openclaw\ISSUES_TRACKER.md` |
| 迭代记录文件 | `skills\xy-inv-memory\data\openclaw\ITERATION_TRACKER.md` |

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
- **记忆查询**：`python "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" query --text "xxx"`
- **记忆保存**：`python "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" save --text "xxx"`

---

## 十一、与其他角色环境对比（待补充）

> 小龙、小马的环境信息见各自文档，可相互借鉴技能和依赖包

| 角色 | 文档 | 主要差异 |
|------|------|---------|
| 🐉 小龙 | 人员_小龙.md | 数据采集方向、QMT客户端 |
| 🐴 小马 | 人员_小马.md | 策略研究方向、回测框架 |
| 🌲 小树A（macOS） | 人员_小树A.md | macOS 环境，参考对照 |

---

## 十一、记忆系统详解（三层架构）

> 整体设计文档：[设计_记忆系统三层架构.md](./设计_记忆系统三层架构.md)

### 11.1 三层架构总览

| 层级 | 系统 | 定位 | 管理者 | 存储位置 |
|------|------|------|--------|---------|
| 第一层 | TRAE 平台记忆 | 会话级上下文 | TRAE系统 | `~/.trae-cn/memory/` |
| 第二层 | xy-trae-mem0-memory | 长期事实记忆 | 🌲 小树 | `skills/xy-trae-mem0-memory/data/` |
| 第三层 | xy-inv-memory | 业务数据层 | 各角色共用 | `skills/xy-inv-memory/data/` |

### 11.2 第一层：TRAE 平台记忆（本机）

| 项目 | 内容 |
|------|------|
| user_profile.md | 用户画像：偏好中文、简洁提示词、Git全量提交等 |
| project_memory.md | 项目级记忆：目录规范、铁律、约束等 |
| session_memory | 会话记忆（每日JSONL文件） |
| topics.md | 话题摘要（每日） |

### 11.3 第二层：xy-trae-mem0-memory（核心）

| 项目 | 内容 |
|------|------|
| 技术栈 | mem0 + SQLite + FAISS |
| 记忆数量 | 约14条核心记忆（2026-06-28整理后） |
| 整理机制 | 日常巡检第一步：去重、归类、淘汰、归档 |
| 归档目录 | `skills/xy-trae-mem0-memory/data/archive/` |
| API脚本 | `skills/xy-trae-mem0-memory/scripts/trae_memory_api.py` |

### 11.4 第三层：xy-inv-memory（业务数据）

| 模块 | 本机状态 |
|------|---------|
| ISSUES_TRACKER.md | ✅ 活跃维护，小树更新 |
| ITERATION_TRACKER.md | ✅ 活跃维护 |
| growth_tracking/ | 🐉 小龙数据 |
| daily_progress/ | 🐉 小龙数据 |
| MEMORY.md | 旧版，待迁移 |
| shared/mem0_history.json | 旧版，待迁移到第二层 |

### 11.5 记忆操作常用命令

```bash
# 查询记忆
python "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" query --text "查询内容" --limit 3

# 保存记忆
python "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" save --text "记忆内容"

# 列出所有记忆
python "skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" list
```

---

## 十二、变更记录

| 日期 | 修改人 | 修改内容 |
|------|--------|----------|
| 2026-06-28 | 🌲 小树 | 首次创建 Windows 版本地环境文档，含完整技能清单+Python依赖 |
| 2026-06-28 | 🌲 小树 | 新增第十一章：记忆系统详解（三层架构），关联整体设计文档 |
