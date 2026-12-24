## 🆕 ISSUE-102（2026-07-03 22:00 小马登记·#11+#13规范检查）

**问题**：推送渠道配置双源并存，结构不同，scripts分别引用，无唯一源

| 检查项 | 详情 |
|--------|------|
| `skills/xy-inv-tools/config/push_channels.json` | 顶层结构：`platform` + `channels` + `_comment_schedule` + `report_schedule` |
| `skills/xy-inv-tools/data/shared/push_config.json` | 顶层结构：`push` + `channels` + `_migrated_from` |
| `push_service.py` 引用 | `config/shared/push_channels.json`（实际路径含push_channels名但目录在data/shared/） |
| `xy-inv-report/path_config.py` 引用 | `CONFIG_PATH/push_channels.json`（即config/push_channels.json） |
| `xy-inv-market-data/path_config.py` 引用 | `CONFIG_PATH/push_channels.json`（即config/push_channels.json） |

**根因**：规范未明确推送配置唯一源路径；两套配置历史并存，脚本分散引用不同源

**规范依据**：
- #11 推送渠道规范：统一 channel 封装
- #13 配置文件唯一源：config/shared/ 唯一化

**责任分配**：🐴 小马

**状态**：🆕 新登记

---

