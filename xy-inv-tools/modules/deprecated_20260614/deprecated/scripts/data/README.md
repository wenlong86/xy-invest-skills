# 废弃脚本说明

**废弃日期**：2026-05-31
**废弃原因**：统一使用`fetch_market_data_unified.py`脚本，清理临时和旧版脚本

---

## 废弃脚本列表

| 文件名 | 原位置 | 废弃原因 |
|-------|--------|---------|
| 2026-05-31_fetch_all_data_20260530.py | scripts/data/ | 临时脚本，带日期标记，已过期 |
| 2026-05-31_fetch_all_data_complete.py | scripts/data/ | 全量拉取脚本（旧版），已被统一脚本替代 |
| 2026-05-31_fetch_all_market_data.py | scripts/data/ | 全量拉取脚本（旧版），已被统一脚本替代 |
| 2026-05-31_fetch_em_kline.py | scripts/data/ | 东方财富K线拉取（临时测试），测试完成 |
| 2026-05-31_fetch_hk_history_akshare.py | scripts/data/ | 港股历史数据拉取（旧版），已被统一脚本替代 |
| 2026-05-31_fetch_hk_history.py | scripts/data/ | 港股历史数据拉取（旧版），已被统一脚本替代 |
| 2026-05-31_fetch_incremental_data.py | scripts/data/ | 增量拉取脚本（旧版），已被统一脚本替代 |
| 2026-05-31_fetch_market_data_with_pagination.py | scripts/data/ | 带分页的拉取脚本（旧版），已被统一脚本替代 |

---

## 当前使用的脚本

**唯一入口**：`scripts/data/fetch_market_data_unified.py`

**功能**：
- 统一拉取脚本，支持增量/全量两种模式
- 支持多市场（港股、A股、美股）
- 支持多数据源（AKShare、TickFlow、腾讯财经）
- 自动身份检测，数据库路径自动带身份标记
- 添加实时行情接口，解决盘中无法拉取当日数据的问题

**使用方式**：
```bash
# 增量拉取（默认，最近30天）
python3 scripts/data/fetch_market_data_unified.py

# 全量拉取（2000年至今）
python3 scripts/data/fetch_market_data_unified.py --full
```

**详细文档**：`docs/统一行情数据拉取脚本使用指南.md`

---

## 废弃流程

**向阳要求**：
- 把以前不用的脚本都移除到废弃文件夹
- 这些动作都要说明清楚
- 保留最有需要的文档

**执行动作**：
1. 创建`deprecated/scripts/data/`目录
2. 给每个废弃脚本添加废弃注释（`# ⚠️ 已废弃 - 2026-05-31`）
3. 移动到deprecated目录，并加日期前缀（如`2026-05-31_fetch_all_data_complete.py`）
4. 创建README.md说明废弃情况
5. 提交到Git

---

_最后更新: 2026-05-31_
