## 🆕 ISSUE-095（2026-07-04 小树登记·目录结构调整后定时任务引用检查）

**背景**：2026-07-04 小树执行全面优化时，对 `skills/xy-inv-process/data/shared/` 目录结构进行了调整，合并了重复目录并将独立文件移入子目录。

**调整的目录清单**：

| 旧路径 | 新路径 |
|--------|--------|
| `shared/projects/` | `shared/docs/projects/` |
| `shared/requirements/` | `shared/docs/projects/requirements/` |
| `shared/DOCUMENT_STRUCTURE_GUIDE.md` | `shared/docs/DOCUMENT_STRUCTURE_GUIDE.md` |
| `shared/FILE_PLACEMENT_GUIDE.md` | `shared/docs/FILE_PLACEMENT_GUIDE.md` |
| `shared/MIGRATION_PLAN.md` | `shared/docs/projects/MIGRATION_PLAN.md` |
| `shared/PROJ-007-技能拆分专项【最终定稿】.md` | `shared/docs/projects/PROJ-007-技能拆分专项【最终定稿】.md` |
| `shared/WORKFLOW.md` | `shared/docs/standards/WORKFLOW.md` |
| `shared/docs/docs/` | `shared/docs/`（重复层级已修复） |

**需要检查的内容**：

| 责任人 | 检查项 |
|--------|--------|
| 小龙 | 检查所有定时任务的提示词中是否引用了上述旧路径，如有需更新为新路径 |
| 小马 | 检查所有定时任务的提示词中是否引用了上述旧路径，如有需更新为新路径 |

**检查方法**：
```bash
# 在各自分支下搜索旧路径引用
grep -r "shared/projects/" --include="*.md" --include="*.yaml" --include="*.json" .
grep -r "shared/requirements/" --include="*.md" --include="*.yaml" --include="*.json" .
grep -r "shared/WORKFLOW" --include="*.md" --include="*.yaml" --include="*.json" .
```

**截止**：2026-07-05 18:00（下一轮 cron 前）

**负责人**：小龙 + 小马

**状态**：🆕 待检查
- 小龙 ISSUE 必须登记到 `skills/xy-inv-memory/data/openclaw/ISSUES_TRACKER.md`
- 登记前 grep 验证路径，避免历史错误重演

### 状态变更
- 2026-07-01 08:45：登记+修复，状态→✅ 已闭环

---

