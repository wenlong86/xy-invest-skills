## ISSUE-002 详细记录

**问题现象**
- 定时任务 `29cea7759b13` 日报执行日志显示：飞书推送✅，QQ推送❌（错误码11263）
- 但大模型直接发QQ（学习早报等使用 deliver=qqbot 的任务）是正常的

**根本原因**
- cron任务使用 `deliver=local`，然后在prompt里要求cron执行者调用 `send_message` 发QQ
- 但cron执行环境里的send_message走的是脚本调用路径，跟Hermes原生的qqbot投递渠道不兼容
- 而 `deliver=qqbot` 是Hermes原生渠道，直接走QQ机器人通道，所以正常

**修复方案**
- 全部9个报告类任务：`local` → `qqbot`
- 涉及任务：学习结果分析报告(5dc736d7f6d5)、日报(29cea7759b13)、投资建议(ca3855220a52)、机会挖掘(f9858223253f)、午报(1949992b2a71)、晚报(62e65d2cf4a4)、周报(795df835b8a8)、每周机会(6013dfbe1d57)、行业分析(61cd72161fc6)
- 保留 `local` 的任务：skill学习任务（只写文件不发送）、消息推送专员（队列消费脚本）、内部管理任务

**修复日期**：2026-05-20
**修复人**：小马
**配置文件同步**：`config/hermes/cron_config.json` 已同步更新（v2.0→v2.1）

---

