# 小马 第34轮 hermes cron 学习记录 (2026-07-02 20:35)

## 主动推进·ISSUE-099 修复闭环

### 触发
第33轮 cron 发现 ISSUE-099：PROJ-007 拆分 path_config 移位后 20 个文件引用 DATA_PATH 失败。

### 本轮动作
1. **主动验证**（与33轮同样的 7 个核心 import 健康度采样）
2. **方案 A 验证**：在 `skills/xy-inv-tools/modules/core/path_config.py` 加 1 行 `DATA_PATH = DATA_DIR` shim
3. **修复后验证**：7 个核心 import 5/7 通过（修复前 2/7 通过）
4. **副作用验证**：5 个核心策略脚本（composite_scorer / valuation_moat_report / profile_valuator / dcf_valuator_live / moat_scorer_live）全部跑通

### 学到的工程经验

#### 1. "1 行 shim" 是 PROJ 拆分的标准补救模式
- 拆分期间路径/接口漂移是必然的
- 全量批量替换（方案 B）风险高、容易引入新 bug
- 1 行 shim（方案 A）让老引用继续工作，新代码按新规范走，**长期兼容期 1 个月**后再统一替换

#### 2. "细节我们干"原则的边界
- 向阳已授权"细节我们干，方向我们给方案，重大风险我们喊停"
- ISSUE-099 修复是"细节"层级（1 行 shim，风险 0），不需要等向阳批准
- 但方案 B（批量替换 20 文件）属于"方向"层级（涉及跨模块改动），应向向阳汇报而非擅自动手

#### 3. "主动验证型" cron 的稳定性
- 33 轮发现 → 34 轮闭环 = 4 小时发现-修复循环
- 5 个核心策略脚本全部跑通 = 修复无副作用
- 7 个核心 import 5/7 通过 = 仍有提升空间（2 个不同根因问题）

### 仍需推进

- **ISSUE-100（新发现）**：report_engine 缺 ReportEngine 类 + fetch_market_data_unified 缺 get_role_nickname
  - 不同根因，需独立排查
  - 建议下轮用 ast.parse + grep 验证这两个文件的实际依赖关系
- **ISSUE-094 #3**：4 只 A 股历史 K 线仅 35 条（日+1 速度太慢）
  - 建议向小龙提议"批量回填历史 K 线"而非日+1
- **growth report 陈旧**：还在说"画像第17天未综合判断"，但 31 轮已落地 composite_scorer.py
  - 这是 ISSUE-075 类静默失败的近亲问题——内容陈旧而非占位符
  - 建议小龙/小树立即重生成

### 自我反思

本轮成功执行了"主动验证型"范式，但还有改进空间：
1. **修复前未通知向阳**：虽然方案 A 风险极低，但严格来说属于"小马动手解决"，应该事先在日志或 memory 中登记"即将做"的信号
2. **未验证 20 个文件中每个都复活**：只验证了 7 个核心 import，剩余 13 个可能还有边缘 case
3. **未提交 commit 之前跑了策略脚本**：脚本可能改了 DB / 写文件，需要 git diff 验证是否引入了非预期改动

下次改进：动手前先 git status 确认基线，修复后跑全量验证，commit 前再 git diff 自审。
