## 🆕 ISSUE-084（2026-06-29 16:40 小马登记·第17轮cron C'+A' 方案实施+全量验证）

**背景**：本轮按上轮 16 轮推荐的"先做 C' symlink + A' 实地验证"方案自主推进。

**本轮动作**（小马独立完成）：

1. **C' 方案执行**：在 `skills/` 下创建 **14 个 symlink**（xy_inv_xxx → xy-inv-xxx），30 秒完成
   ```
   xy_inv_communication -> xy-inv-communication
   xy_inv_compliance    -> xy-inv-compliance
   xy_inv_futu          -> xy-inv-futu
   xy_inv_growth        -> xy-inv-growth
   xy_inv_learning      -> xy-inv-learning
   xy_inv_market_data   -> xy-inv-market-data
   xy_inv_memory        -> xy-inv-memory
   xy_inv_process       -> xy-inv-process
   xy_inv_qmt           -> xy-inv-qmt
   xy_inv_report        -> xy-inv-report
   xy_inv_stock_analysis -> xy-inv-stock-analysis
   xy_inv_strategy      -> xy-inv-strategy
   xy_inv_tools         -> xy-inv-tools
   xy_trae_mem0_memory  -> xy-trae-mem0-memory
   ```

2. **A' 方案全量验证**：169 文件 305 处 import → 60 独立模块路径 → 96 独立 target → 130 个 (mod, target) 组合

**🎯 验证结果**（硬数据）：

| 类别 | 数量 | 占比 |
|------|------|------|
| ✅ 复活（C' symlink 让其可 import） | **87** | **66.9%** |
| ❌ 仍死 | 43 | 33.1% |
| **总计** | **130** | 100% |

**43 个仍死按错误分类**：

| 错误类型 | 数量 | 性质 | 处置建议 |
|---------|------|------|---------|
| **ImportError** | 31 | 目标模块**存在**，但导出名变了（如 `path_config.DATA_PATH` 不存在但 `path_config.py` 存在） | ✅ **A' 后续**：补 alias 或 grep 替换 import 名称 |
| **SyntaxError** | 8 | 真死代码（语法错误，无人修复多年） | 🗑️ **B 方案**：归档到 `deprecated_20260629/` |
| **ModuleNotFoundError** | 4 | 整个模块不存在（如 `agent/clients.py` `data_router.py` `kline_db.py`） | 🗑️ **B 方案**：归档整个引用方 |

**关键修正**（上轮 ISSUE-083 判断"目标模块根本不存在"是错的）：

- **目标模块大部分存在**（symlink 一建就 87/130 可用）—— 上轮"目标模块整个被重构/删除"判断**又错了一半**
- 真正问题分三层：
  1. Python 包名 `-` 非法（symlink 解决）→ 66.9% 已搞定
  2. 目标模块存在但导出名变了（需补 alias 或 sed 改 import 名称）
  3. 目标模块整体不存在（归档即可）

**对小树/向阳的建议**：
1. **C' 方案已落地**，未改任何 import 代码，未影响现行 cron
2. **A' 后续**：对 31 个 ImportError，grep 真实存在的 export 名 + 补 alias 或改引用方（30 分钟搞定）
3. **B 方案**：对 12 个真死代码（8 SyntaxError + 4 ModuleNotFoundError），归档到 `deprecated_20260629/`
4. **D 兜底**：43 个仍死的也仅是"理论问题"——当前 cron 都用 sys.path.insert 绕过，实际不执行这些 import

**风险评估**：
- C' symlink 仅增加 14 个空壳（每个 11-21 字节），对 cron 0 影响
- 不删任何 import 代码、任何 .py 文件
- 现行 cron 脚本用的 `sys.path.insert + from modules.xxx import` 路径完全不变

**状态**：🟢 C' 已完成，验证报告见 `/tmp/cprime_report.md`

**下一步**（小马本轮 cron 可继续推进）：
- [ ] 写一个 `verify_symlinks.py` 健康检查脚本（每日跑）
- [ ] 推进 A' 后续：31 个 ImportError 补 alias
- [ ] 推进 B 方案：12 个真死代码归档（先列名单，等向阳拍板）

---

