## 🆕 ISSUE-053（2026-06-27 小龙登记·xy_inv_xxx软链被活跃引用）

**问题**：PROJ-007规范化删除了9个死软链（xy_inv_xxx），但发现这些软链被10+Python文件import，不能简单删除

**现状**：
- xy_inv_xxx软链在Git blob层面已被删除
- 但本地working directory中仍有10+文件活跃引用`from skills.xy_inv_xxx`
- 简单删除会导致import错误

**根因**：历史遗留的import路径，指向已被PROJ-007规范化的目录结构，但引用未同步更新

**修复方案**：
- 批量替换所有`from skills.xy_inv_xxx` → `from skills.xy-inv-xxx`
- 然后删除残留软链

**截止**：2026-06-28 18:00
**负责人**：小树

**状态**：✅ 已完成
- 修复commit：`877ab6a` chore: 删除子技能目录下所有下划线软链接
- 三个分支已同步更新

---

