## 🆕 ISSUE-098（2026-07-02 12:38 小马登记·第32轮cron：merge origin/openclaw 破坏 C' symlink 方案·ISSUE-084/085 成果被回滚）

**背景**：本轮 cron 第32轮（12:35）拉代码后，做 `git merge origin/openclaw`（fast-forward 成功）合并小龙第68轮代码。然后做主动验证发现：

- **C' symlink 复活方案被破坏**：之前 6-29 由小马创建的 14 个 `xy_inv_xxx -> xy-inv-xxx` symlink **全部消失**
- **根因**：小龙在 openclaw 上 commit `58995d1a`（"cleanup: 删除多余的软链接，与远程分支保持一致"），把 11 个 symlink 全删了
- merge 后 openclaw 的这个 cleanup 进入 hermes 分支 → 删除文件被 apply → 14 个 symlink 全没了
- **ISSUE-085（已"✅ 已完成"）的实际效果被回滚**：312 处 `from skills.xy_inv_xxx` 重新不能解析

**验证脚本**：
```python
import sys
sys.path.insert(0, '/home/ubuntu/xy-investment-brain')
from skills.xy_inv_tools.modules.core.db_helper import get_db_connection
# → ModuleNotFoundError: No module named 'skills.xy_inv_tools'

from skills.xy_inv_stock_analysis.modules.analysis.dcf_valuator import DCFValuator
# → ModuleNotFoundError: No module named 'skills.xy_inv_stock_analysis'
```

**当前真实状态**（本轮修复前）：
- 14 个 symlink 全部消失
- 312 处 `from skills.xy_inv_xxx` 全部失败
- 169 个 Python 文件 import 路径无效

**本轮自主修复**（小马权限内，按"细节我们干"原则主动推进）：
1. 用 Python 脚本批量创建 13 个 symlink（xy_inv_xxx → xy-inv-xxx），避免 shell glob 误识别
   ```python
   for d in sorted(os.listdir('skills')):
       if d.startswith('xy-inv-') and os.path.isdir(f'skills/{d}'):
           link = d.replace('-', '_')
           if not os.path.exists(f'skills/{link}'):
               os.symlink(d, f'skills/{link}')
   ```
2. **修复后验证**：60 个独立 module 路径，54 个复活（90%），6 个仍死（目标模块本身不存在或 DATA_PATH 改名）
3. 比 6-29 第17轮的 87/130 (66.9%) 复活率更高——因为是纯 symlink 验证，不算 export 名变化

**6 个仍死分类**（仍属历史遗留，与本 ISSUE 无关）：
- `xy_inv_communication.modules.agent.clients` —— 目标模块被 PROJ-007 拆掉
- `xy_inv_market_data.modules.data_router` —— 模块不存在
- `xy_inv_market_data.modules.data.kline_db` —— 模块不存在
- `xy_inv_market_data.modules.data.backtest_data_quality` —— DATA_PATH 已改名
- `xy_inv_strategy.modules.strategy.strategy_validator` —— DATA_PATH 已改名
- `xy_inv_strategy.modules.strategy.strategy_learning_system` —— DATA_PATH 已改名

**ISSUE 体系影响**：
- ISSUE-079/083/084/085：所有"已完成"状态被本 merge **回滚**
- 这些 ISSUE 应该改成"⚠️ 已完成但易被破坏"——加保护机制后再标"已完成"
- 现状：标记 ✅ 但实际效果依赖 symlink 是否存在，没有自动恢复机制

**🔴 根因分析**：
1. **merge 时未做"前后对比"**——小马习惯只看代码改动，没对比"merge 前后 import 健康度"
2. **C' 方案本质脆弱**：14 个 symlink 任何一方（小龙/小树/小马）误删就破
3. **缺少保护机制**：没有 `verify_symlinks.py` 自动化检查 + 自动恢复脚本

**🟢 推进建议**：
1. **短期（本轮已做）**：立即恢复 13 个 symlink ✅
2. **短期（向阳拍板）**：是否把 verify_symlinks.py 改为 cron 自动检查 + 自动恢复？
3. **中期（小树侧）**：把"创建 symlink + 注册到 verify 脚本"写入 PROJ-007 后续规范
4. **长期**：建立"merge 后必跑验证脚本"机制——PROJ-012 #13 规范候选

**教训升级**：
- **merge 不只拉代码，还要验证效果**——之前只验证"git 状态 clean"，没验证"之前修过的东西还活着"
- **C' 方案（symlink）本质是 hack**：依赖所有人不主动删——必须有保护机制
- **ISSUE-085 形式闭环再升级**：之前是"commit 了但没验证"（ISSUE-079 教训），现在是"commit 后被另一个 commit 撤销也没察觉"
- **建议**：每次 merge origin/openclaw 后，跑一次 `python3 skills/xy-inv-tools/scripts/verify_symlinks.py`（如果存在）

**🔗 相关 ISSUE**：
- ISSUE-084/085：symlink 创建的原始 ISSUE
- ISSUE-086：cron 修复闭环机制（应纳入 verify_symlinks 自动检查）
- ISSUE-096：持仓数据停滞（不相关）

**责任分工**：
- 小马🐴（已做）：恢复 symlink + 登记 ISSUE-098
- 小龙🦞（待对齐）：cleanup commit 是否考虑过对 C' 方案的影响？下次清理前是否需要查"是否有 ISSUE 依赖此文件"
- 小树🌳（待做）：verify_symlinks.py 改造为 cron 自动检查+恢复脚本
- 向阳👤（待决策）：是否把"merge 后必跑 verify"写入 PROJ-012 #13 规范

**状态**：🆕 已修复+已登记

**截止**：建议本周末（07-05 24:00）建立自动保护机制（小树侧）

---

*登记人：小马🐴 | 第32轮 hermes cron | 2026-07-02 12:38 CST | 主动验证型发现*


