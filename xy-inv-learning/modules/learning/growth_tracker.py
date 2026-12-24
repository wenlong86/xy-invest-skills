#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
成长性追踪器（Growth Tracker）

修改原因：解决定时任务缺乏"迭代进化"机制的问题
问题现象：每次执行后无记录，下次原地踏步，重复同样的问题
解决方案：建立"上次结果→这次进步"的对比机制
修改时间：2026-06-05
修改人：[xl]小龙

核心功能：
1. 记录每次任务执行结果（成功/失败/发现/改进）
2. 对比上次结果，识别进步或退步
3. 生成成长性报告（周度/月度）
4. 提供迭代建议

使用方式：
- 每个定时任务执行后调用 record_execution()
- 定期调用 generate_growth_report() 生成成长报告
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import hashlib

# 动态获取项目根目录，避免硬编码路径导致权限错误
import sys
_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)
from skills.xy_inv_tools.modules.core.path_config import get_project_root, DATA_PATH, get_platform

class GrowthTracker:
    """成长性追踪器"""
    
    def __init__(self, task_name: str, workspace: str = None):
        """
        初始化成长性追踪器
        
        Args:
            task_name: 任务名称（如"strategy_learning", "data_exploration"）
            workspace: 工作空间路径
        """
        self.task_name = task_name
        self.workspace = workspace or get_project_root()
        self.growth_dir = Path(DATA_PATH) / "growth_tracking"
        self.growth_dir.mkdir(parents=True, exist_ok=True)
        
        self.task_file = self.growth_dir / f"{task_name}_growth.json"
        self.history = self._load_history()
    
    def _load_history(self) -> dict:
        """加载历史记录"""
        if self.task_file.exists():
            with open(self.task_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            return {
                "task_name": self.task_name,
                "created_at": datetime.now().isoformat(),
                "executions": [],
                "last_result": None,
                "growth_metrics": {
                    "total_executions": 0,
                    "success_rate": 0.0,
                    "discoveries": 0,
                    "improvements": 0,
                    "failures": 0
                }
            }
    
    def _save_history(self):
        """保存历史记录"""
        with open(self.task_file, 'w', encoding='utf-8') as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)
    
    def record_execution(
        self,
        status: str,  # success/failure/partial
        summary: str,  # 本次执行摘要
        discoveries: list = None,  # 发现的问题/机会
        improvements: list = None,  # 实施的改进
        metrics: dict = None,  # 量化指标
        next_actions: list = None,  # 下次行动建议
        root_cause: str = None,  # 根因分析（可选，仅discoveries非空时填写）
        fixed_how: str = None,  # 处理方式（可选，仅discoveries非空时填写）
        will_recur: bool = None,  # 是否会再发生（可选，仅discoveries非空时填写）
        recur_indicator: str = None  # 预警信号（可选，仅discoveries非空时填写）
    ):
        """
        记录一次执行结果
        
        Args:
            status: 执行状态
            summary: 执行摘要
            discoveries: 发现的问题/机会
            improvements: 实施的改进
            metrics: 量化指标
            next_actions: 下次行动建议
            root_cause: 根因分析（可选，仅discoveries非空时填写）
            fixed_how: 处理方式（可选，仅discoveries非空时填写）
            will_recur: 是否会再发生（可选，仅discoveries非空时填写）
            recur_indicator: 预警信号（可选，仅discoveries非空时填写）
        """
        now = datetime.now()
        
        execution = {
            "timestamp": now.isoformat(),
            "status": status,
            "summary": summary,
            "discoveries": discoveries or [],
            "improvements": improvements or [],
            "metrics": metrics or {},
            "next_actions": next_actions or [],
            "root_cause": root_cause,
            "fixed_how": fixed_how,
            "will_recur": will_recur,
            "recur_indicator": recur_indicator
        }
        
        # 对比上次结果
        last_exec = self.history["executions"][-1] if self.history["executions"] else None
        if last_exec:
            execution["comparison"] = self._compare_with_last(last_exec, execution)
        
        self.history["executions"].append(execution)
        self.history["last_result"] = execution
        
        # 更新成长指标
        self._update_growth_metrics(execution)
        
        # 只保留最近30次执行记录
        if len(self.history["executions"]) > 30:
            self.history["executions"] = self.history["executions"][-30:]
        
        self._save_history()
        
        return execution
    
    def _compare_with_last(self, last: dict, current: dict) -> dict:
        """对比上次结果"""
        comparison = {
            "status_changed": last["status"] != current["status"],
            "discoveries_count_change": len(current.get("discoveries", [])) - len(last.get("discoveries", [])),
            "improvements_count_change": len(current.get("improvements", [])) - len(last.get("improvements", [])),
        }
        
        # 对比量化指标
        if last.get("metrics") and current.get("metrics"):
            comparison["metrics_change"] = {}
            for key in current["metrics"]:
                if key in last["metrics"]:
                    old_val = last["metrics"][key]
                    new_val = current["metrics"][key]
                    if isinstance(old_val, (int, float)) and isinstance(new_val, (int, float)):
                        change = new_val - old_val
                        change_pct = (change / old_val * 100) if old_val != 0 else 0
                        comparison["metrics_change"][key] = {
                            "old": old_val,
                            "new": new_val,
                            "change": change,
                            "change_pct": round(change_pct, 2)
                        }
        
        return comparison
    
    def _update_growth_metrics(self, execution: dict):
        """更新成长指标"""
        metrics = self.history["growth_metrics"]
        metrics["total_executions"] += 1
        
        if execution["status"] == "success":
            pass  # 成功数通过总数和失败数计算
        elif execution["status"] == "failure":
            metrics["failures"] += 1
        
        metrics["discoveries"] += len(execution.get("discoveries", []))
        metrics["improvements"] += len(execution.get("improvements", []))
        metrics["success_rate"] = (metrics["total_executions"] - metrics["failures"]) / metrics["total_executions"]
    
    def get_progress_report(self, days: int = 7) -> dict:
        """获取进度报告"""
        now = datetime.now()
        cutoff = now - timedelta(days=days)
        
        recent_executions = [
            exec for exec in self.history["executions"]
            if datetime.fromisoformat(exec["timestamp"]) >= cutoff
        ]
        
        if not recent_executions:
            return {
                "period": f"最近{days}天",
                "executions_count": 0,
                "message": "⚠️ 无执行记录"
            }
        
        successes = sum(1 for e in recent_executions if e["status"] == "success")
        failures = sum(1 for e in recent_executions if e["status"] == "failure")
        
        all_discoveries = []
        all_improvements = []
        for e in recent_executions:
            all_discoveries.extend(e.get("discoveries", []))
            all_improvements.extend(e.get("improvements", []))
        
        return {
            "period": f"最近{days}天",
            "executions_count": len(recent_executions),
            "success_count": successes,
            "failure_count": failures,
            "success_rate": round(successes / len(recent_executions) * 100, 2) if recent_executions else 0,
            "discoveries": all_discoveries,
            "improvements": all_improvements,
            "last_execution": recent_executions[-1] if recent_executions else None,
            "growth_trend": self._calculate_growth_trend(recent_executions)
        }
    
    def _calculate_growth_trend(self, executions: list) -> str:
        """计算成长趋势"""
        if len(executions) < 2:
            return "数据不足"
        
        # 简单趋势判断：对比前半段和后半段的成功率
        mid = len(executions) // 2
        first_half = executions[:mid]
        second_half = executions[mid:]
        
        first_success_rate = sum(1 for e in first_half if e["status"] == "success") / len(first_half)
        second_success_rate = sum(1 for e in second_half if e["status"] == "success") / len(second_half)
        
        if second_success_rate > first_success_rate + 0.1:
            return "📈 进步明显"
        elif second_success_rate < first_success_rate - 0.1:
            return "📉 有所退步"
        else:
            return "➡️ 保持稳定"
    
    def get_next_actions(self) -> list:
        """获取下次行动建议"""
        if not self.history["executions"]:
            return ["首次执行，建立基线"]
        
        last_exec = self.history["executions"][-1]
        next_actions = last_exec.get("next_actions", [])
        
        # 如果上次失败，优先解决失败原因
        if last_exec["status"] == "failure":
            next_actions.insert(0, f"⚠️ 上次失败，优先解决: {last_exec['summary']}")
        
        return next_actions


def main():
    """测试成长性追踪器"""
    tracker = GrowthTracker("test_task")
    
    # 记录第一次执行
    tracker.record_execution(
        status="success",
        summary="成功执行数据拉取任务",
        discoveries=["发现数据源不稳定"],
        improvements=["添加了重试机制"],
        metrics={"data_count": 1000, "success_rate": 0.95},
        next_actions=["继续监控数据源稳定性"]
    )
    
    print("✅ 成长性追踪器测试完成")
    print(f"历史文件: {tracker.task_file}")


if __name__ == "__main__":
    main()
