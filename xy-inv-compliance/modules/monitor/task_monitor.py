#!/usr/bin/env python3
"""
向阳投资大脑 — 任务状态监控模块
监控定时任务执行状态，记录成功/失败/耗时

功能：
1. 记录任务执行状态
2. 统计任务成功率
3. 任务失败告警
4. 生成任务状态报告
"""

import os
import sys
import json
import time
from datetime import datetime
from typing import Dict, List, Optional
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('TaskMonitor')


class TaskMonitor:
    """
    任务状态监控器
    
    功能：
    1. 记录任务执行状态
    2. 统计成功率
    3. 失败告警
    4. 生成报告
    """
    
    def __init__(self):
        self.status_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "logs", "task_status.json"
        )
        self.status = self._load_status()
    
    def _load_status(self) -> Dict:
        """加载任务状态"""
        if os.path.exists(self.status_file):
            try:
                with open(self.status_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return {"tasks": {}}
    
    def _save_status(self):
        """保存任务状态"""
        os.makedirs(os.path.dirname(self.status_file), exist_ok=True)
        with open(self.status_file, 'w', encoding='utf-8') as f:
            json.dump(self.status, f, ensure_ascii=False, indent=2)
    
    def record_task_start(self, task_name: str) -> str:
        """记录任务开始"""
        task_id = f"{task_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        if task_name not in self.status["tasks"]:
            self.status["tasks"][task_name] = {"runs": []}
        
        self.status["tasks"][task_name]["runs"].append({
            "task_id": task_id,
            "start_time": datetime.now().isoformat(),
            "status": "running"
        })
        
        self._save_status()
        logger.info(f"任务开始: {task_name} (ID: {task_id})")
        
        return task_id
    
    def record_task_success(self, task_id: str, duration_seconds: float = 0):
        """记录任务成功"""
        task_name = task_id.rsplit('_', 2)[0]
        
        if task_name in self.status["tasks"]:
            for run in self.status["tasks"][task_name]["runs"]:
                if run["task_id"] == task_id:
                    run["end_time"] = datetime.now().isoformat()
                    run["status"] = "success"
                    run["duration_seconds"] = duration_seconds
                    break
        
        self._save_status()
        logger.info(f"任务成功: {task_name} (耗时: {duration_seconds:.2f}秒)")
    
    def record_task_failure(self, task_id: str, error_message: str = ""):
        """记录任务失败"""
        task_name = task_id.rsplit('_', 2)[0]
        
        if task_name in self.status["tasks"]:
            for run in self.status["tasks"][task_name]["runs"]:
                if run["task_id"] == task_id:
                    run["end_time"] = datetime.now().isoformat()
                    run["status"] = "failed"
                    run["error"] = error_message[:200]
                    break
        
        self._save_status()
        logger.error(f"任务失败: {task_name} ({error_message[:50]})")
    
    def get_task_stats(self, task_name: str) -> Dict:
        """获取任务统计"""
        if task_name not in self.status["tasks"]:
            return {"total": 0, "success": 0, "failed": 0, "success_rate": 0}
        
        runs = self.status["tasks"][task_name]["runs"]
        total = len(runs)
        success = sum(1 for r in runs if r["status"] == "success")
        failed = sum(1 for r in runs if r["status"] == "failed")
        
        return {
            "total": total,
            "success": success,
            "failed": failed,
            "success_rate": success / total if total > 0 else 0,
            "last_run": runs[-1] if runs else None
        }
    
    def get_all_stats(self) -> Dict:
        """获取所有任务统计"""
        all_stats = {}
        for task_name in self.status["tasks"]:
            all_stats[task_name] = self.get_task_stats(task_name)
        return all_stats
    
    def generate_report(self) -> str:
        """生成任务状态报告"""
        lines = []
        lines.append("="*60)
        lines.append("📊 任务状态监控报告")
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("="*60)
        
        all_stats = self.get_all_stats()
        
        if not all_stats:
            lines.append("\n暂无任务记录")
        else:
            lines.append("\n📋 任务统计:")
            for task_name, stats in all_stats.items():
                success_rate = stats["success_rate"] * 100
                status_emoji = "✅" if success_rate >= 80 else "⚠️" if success_rate >= 50 else "❌"
                
                lines.append(f"\n{status_emoji} {task_name}:")
                lines.append(f"   总运行: {stats['total']}次")
                lines.append(f"   成功: {stats['success']}次")
                lines.append(f"   失败: {stats['failed']}次")
                lines.append(f"   成功率: {success_rate:.1f}%")
                
                if stats["last_run"]:
                    last = stats["last_run"]
                    lines.append(f"   最后运行: {last['start_time']}")
                    if "duration_seconds" in last:
                        lines.append(f"   耗时: {last['duration_seconds']:.2f}秒")
        
        lines.append("\n" + "="*60)
        
        return "\n".join(lines)
    
    def check_and_alert(self) -> List[Dict]:
        """检查任务状态并发送告警"""
        alerts = []
        
        for task_name, stats in self.get_all_stats().items():
            success_rate = stats["success_rate"]
            
            if success_rate < 0.5 and stats["total"] >= 3:
                alerts.append({
                    "task": task_name,
                    "type": "low_success_rate",
                    "message": f"任务成功率过低: {success_rate*100:.1f}%",
                    "severity": "high"
                })
            
            if stats["last_run"] and stats["last_run"]["status"] == "failed":
                alerts.append({
                    "task": task_name,
                    "type": "recent_failure",
                    "message": f"最近一次运行失败",
                    "severity": "medium"
                })
        
        return alerts


def main():
    """主函数"""
    print("🌻 向阳投资大脑 — 任务状态监控")
    print("="*60)
    
    monitor = TaskMonitor()
    
    # 测试：记录一个任务
    task_id = monitor.record_task_start("数据更新")
    time.sleep(1)
    monitor.record_task_success(task_id, duration_seconds=1.0)
    
    # 生成报告
    report = monitor.generate_report()
    print(report)
    
    # 检查告警
    alerts = monitor.check_and_alert()
    if alerts:
        print("\n⚠️  告警:")
        for alert in alerts:
            print(f"  [{alert['severity']}] {alert['task']}: {alert['message']}")
    
    print("\n✅ 任务状态监控模块测试完成")


if __name__ == "__main__":
    main()
