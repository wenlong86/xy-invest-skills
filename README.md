# xy-invest-skills

向阳的私人投资大脑 · 投资技能集（平铺版）

> 从原 `xy-investment-brain` 主技能拆分而来，14 个投资子技能打平为独立主技能，配合 `xy-invest-start` 主入口路由技能，形成「入口路由 + 按需加载」的渐进式架构。

## 仓库结构

```
xy-invest-skills/
├── xy-invest-start/         # 主入口路由技能（意图分发）
├── xy-inv-market-data/     # 🦞 小龙：市场数据
├── xy-inv-report/           # 🦞 小龙：报告系统
├── xy-inv-compliance/       # 🦞 小龙：合规检查
├── xy-inv-strategy/         # 🐴 小马：策略研究
├── xy-inv-stock-analysis/   # 🐴 小马：标的分析
├── xy-inv-growth/           # 🐴 小马：成长性分析
├── xy-inv-learning/         # 🐴 小马：学习成长
├── xy-inv-process/          # 🌳 小树：流程规范
├── xy-inv-communication/    # 🌳 小树：沟通协作
├── xy-inv-tools/            # 🌳 小树：工具类
├── xy-inv-memory/           # 🌳 小树：投资记忆系统
├── xy-trae-mem0-memory/     # 🌳 小树：Trae记忆系统
├── xy-inv-futu/             # 🌳 小树：富途API（仅Mac）
└── xy-inv-qmt/              # 🦞 小龙：QMT交易（仅Windows）
```

## 三角色分工

| 角色 | 服务器 | 定位 | 核心技能 |
|------|--------|------|---------|
| 🦞 小龙 | openclaw | 7×24值守、数据源、报告运营 | market-data, report, compliance, qmt |
| 🐴 小马 | hermes | 策略研究、回测、归因、迭代 | strategy, stock-analysis, growth, learning |
| 🌳 小树 | 本地 | 流程架构、SOP、工具开发、记忆 | process, communication, tools, memory, futu, mem0 |

## 本地部署

将本仓库 clone 到项目 `skills/` 目录下，使每个技能成为 `skills/` 的直接子目录，Trae 即可扫描识别：

```bash
cd <你的项目>/skills/
git clone https://github.com/wenlong86/xy-invest-skills.git
# 或将本仓库内容平铺到 skills/ 下
```

## 合规声明

本投资决策支持系统仅供个人学习、研究、参考使用：
1. 不构成任何投资建议
2. 收益无承诺保证
3. 独立决策与风险自担
4. 数据来源：公开数据源（AKShare、腾讯财经、新浪财经、东方财富等）
5. 仅供个人非商用使用

---

> 向阳的私人投资大脑 | 系统化决策 | 理性投资 | 持续迭代进化
