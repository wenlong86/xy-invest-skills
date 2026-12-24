#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实质性判断引擎 - 公共能力模块
统一的实质性判断标准
"""

from typing import Optional, Dict, List
from datetime import datetime, timedelta

class JudgmentEngine:
    """实质性判断引擎"""
    
    JUDGMENT_TYPES = ['substantial', 'formal', 'stagnant']
    
    def __init__(self):
        self.stagnant_threshold_days = 3
    
    def analyze(self,
                issue_status: Optional[str] = None,
                days_stuck: Optional[int] = None,
                task_completed: bool = False,
                new_discovery: bool = False,
                learning_applied: bool = False,
                problem_solved: bool = False) -> str:
        """
        分析进展类型
        
        Args:
            issue_status: ISSUE状态
            days_stuck: 停滞天数
            task_completed: 是否完成任务
            new_discovery: 是否有新发现
            learning_applied: 是否应用了新学到的知识
            problem_solved: 是否解决了实际问题
            
        Returns:
            判断结果: 'substantial' / 'formal' / 'stagnant'
        """
        if days_stuck and days_stuck >= self.stagnant_threshold_days:
            return 'stagnant'
        
        if task_completed or new_discovery or learning_applied or problem_solved:
            return 'substantial'
        
        return 'formal'
    
    def analyze_task(self, task_info: Dict) -> Dict:
        """分析任务进展"""
        result = self.analyze(
            issue_status=task_info.get('status'),
            days_stuck=task_info.get('days_stuck'),
            task_completed=task_info.get('completed', False),
            new_discovery=task_info.get('new_discovery', False),
            learning_applied=task_info.get('learning_applied', False),
            problem_solved=task_info.get('problem_solved', False)
        )
        
        return {
            'judgment': result,
            'description': self.get_description(result),
            'reasons': self.get_reasons(task_info, result)
        }
    
    def get_description(self, judgment_type: str) -> str:
        """获取判断类型描述"""
        descriptions = {
            'substantial': '实质性进展',
            'formal': '形式化进展',
            'stagnant': '原地踏步'
        }
        return descriptions.get(judgment_type, '未知')
    
    def get_reasons(self, task_info: Dict, judgment_type: str) -> List[str]:
        """获取判断理由"""
        reasons = []
        
        if judgment_type == 'stagnant':
            reasons.append(f"已停滞{task_info.get('days_stuck', 0)}天")
            if 'blocker' in task_info:
                reasons.append(f"阻塞原因: {task_info['blocker']}")
        
        elif judgment_type == 'substantial':
            if task_info.get('completed'):
                reasons.append("任务已完成")
            if task_info.get('new_discovery'):
                reasons.append("有新发现")
            if task_info.get('learning_applied'):
                reasons.append("应用了新知识")
            if task_info.get('problem_solved'):
                reasons.append("解决了实际问题")
        
        else:
            reasons.append("执行了常规操作")
            if task_info.get('status'):
                reasons.append(f"状态: {task_info['status']}")
        
        return reasons
    
    def batch_analyze(self, tasks: List[Dict]) -> List[Dict]:
        """批量分析任务"""
        return [self.analyze_task(task) for task in tasks]
    
    def generate_summary(self, tasks: List[Dict]) -> Dict:
        """生成汇总报告"""
        results = self.batch_analyze(tasks)
        
        summary = {
            'total': len(tasks),
            'substantial': 0,
            'formal': 0,
            'stagnant': 0,
            'details': []
        }
        
        for task, result in zip(tasks, results):
            summary[result['judgment']] += 1
            summary['details'].append({
                'task_name': task.get('name', '未命名任务'),
                'judgment': result['description'],
                'reasons': result['reasons']
            })
        
        return summary
    
    def is_significant_growth(self, growth_score: Optional[float] = None, 
                             new_discovery: bool = False) -> bool:
        """判断是否为显著成长"""
        if new_discovery:
            return True
        if growth_score and growth_score > 0.7:
            return True
        return False

if __name__ == '__main__':
    engine = JudgmentEngine()
    
    tasks = [
        {'name': '修复BUG', 'completed': True, 'problem_solved': True},
        {'name': '代码合并', 'completed': False, 'new_discovery': False},
        {'name': '优化需求', 'status': '进行中', 'days_stuck': 5, 'blocker': '等待确认'}
    ]
    
    summary = engine.generate_summary(tasks)
    print(f"汇总结果: {summary}")