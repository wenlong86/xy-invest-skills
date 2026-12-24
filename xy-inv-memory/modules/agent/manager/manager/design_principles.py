#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向阳投资大脑 - 方案设计原则管理
功能：
1. 存储和管理设计原则
2. 自动应用原则进行方案设计
3. 验证方案是否符合原则
"""

import logging
from typing import Dict, Any, List
import json
import os

logger = logging.getLogger(__name__)


class DesignPrinciples:
    """设计原则管理类"""
    
    def __init__(self):
        """初始化设计原则"""
        self.principles = self._load_principles()
        logger.info("设计原则管理器已初始化")
    
    def _load_principles(self) -> Dict[str, Any]:
        """加载设计原则"""
        """
        向阳投资大脑 - 设计原则
        """
        return {
            "architectural": {
                "简洁高效": "避免过度设计，保持代码简单可维护",
                "增量优化": "采用最小可行产品，逐步完善",
                "数据驱动": "一切决策基于真实数据分析",
                "质量优先": "代码质量和可靠性高于功能完整性"
            },
            "implementation": {
                "自动化优先": "能自动化的功能尽量自动化",
                "模块化设计": "单一职责，高内聚低耦合", 
                "容错设计": "考虑边界条件，提供优雅降级方案",
                "扩展性设计": "预留扩展接口，方便功能增强"
            },
            "solution": {
                "最佳实践": "优先采用行业标准方案",
                "学习借鉴": "参考开源项目和优秀实践",
                "创新平衡": "在稳定和创新之间找到平衡",
                "成本效益": "考虑开发和运维成本"
            },
            "validation": {
                "自动测试": "完善的测试体系，确保质量",
                "持续集成": "自动化部署，快速反馈", 
                "用户反馈": "重视用户使用反馈",
                "数据分析": "通过数据分析验证方案效果"
            },
            "specific": {
                "profit_protection": "建立严格的止盈机制，保护利润",
                "risk_management": "严格的风险控制，防止重大亏损",
                "system_robustness": "系统应具备容错和自我修复能力",
                "data_quality": "数据质量监控，确保策略有效性"
            }
        }
    
    def validate_solution(self, solution: str, task_category: str = "general") -> Dict[str, Any]:
        """
        验证方案是否符合设计原则
        
        Args:
            solution: 方案内容
            task_category: 任务类型（用于选择特定原则）
            
        Returns:
            验证结果
        """
        logger.info(f"验证方案是否符合设计原则: {task_category}")
        
        try:
            # 简单的原则匹配
            validation_results = self._simple_principle_match(solution, task_category)
            
            logger.info("方案验证完成")
            
            return {
                "status": "success",
                "valid": all(result["valid"] for result in validation_results),
                "results": validation_results
            }
            
        except Exception as e:
            logger.error(f"方案验证失败: {e}")
            return {
                "status": "error", 
                "error": str(e)
            }
    
    def _simple_principle_match(self, solution: str, task_category: str) -> List[Dict[str, Any]]:
        """简单的原则匹配（使用关键词识别）"""
        results = []
        
        # 获取相关原则
        relevant_principles = self._get_relevant_principles(task_category)
        
        for category, principles in relevant_principles.items():
            for principle_name, principle_desc in principles.items():
                # 简单的关键词匹配
                principle_score = 0
                
                if principle_name in solution:
                    principle_score += 50
                if principle_desc in solution:
                    principle_score += 30
                    
                # 相关领域关键词匹配
                for keyword in self._get_category_keywords(category):
                    if keyword in solution:
                        principle_score += 10
                
                # 判断是否符合
                is_valid = principle_score > 40
                
                results.append({
                    "category": category,
                    "principle": principle_name, 
                    "description": principle_desc,
                    "valid": is_valid,
                    "score": principle_score
                })
        
        return results
    
    def _get_relevant_principles(self, task_category: str) -> Dict[str, Any]:
        """获取相关原则"""
        # 基础原则
        relevant = {
            "architectural": self.principles["architectural"],
            "implementation": self.principles["implementation"],
            "solution": self.principles["solution"]
        }
        
        # 任务类型特定原则
        if task_category == "risk":
            relevant["specific"] = {
                "profit_protection": self.principles["specific"]["profit_protection"],
                "risk_management": self.principles["specific"]["risk_management"]
            }
        elif task_category == "system":
            relevant["specific"] = {
                "system_robustness": self.principles["specific"]["system_robustness"],
                "data_quality": self.principles["specific"]["data_quality"]
            }
        
        return relevant
    
    def _get_category_keywords(self, category: str) -> List[str]:
        """获取类别关键词"""
        keywords = {
            "architectural": ["架构", "组件", "设计模式", "架构选择"],
            "implementation": ["代码质量", "测试", "模块化", "简洁"],
            "solution": ["方案", "策略", "架构", "组件设计"],
            "validation": ["测试", "质量", "验证", "评估"],
            "specific": ["风险控制", "利润保护", "止盈", "止损"]
        }
        
        return keywords.get(category, [])
    
    def suggest_improvements(self, solution: str, validation_results: Dict[str, Any]) -> List[str]:
        """
        基于原则匹配结果建议改进
        
        Args:
            solution: 方案内容
            validation_results: 验证结果
            
        Returns:
            改进建议
        """
        suggestions = []
        
        if validation_results.get("status") != "success":
            return suggestions
            
        invalid_principles = [
            r for r in validation_results["results"] 
            if not r["valid"]
        ]
        
        if invalid_principles:
            suggestions.append("方案不符合以下设计原则：")
            
            for principle in invalid_principles:
                suggestions.append(f"  ❌ {principle['principle']}")
        
        return suggestions
    
    def generate_solution_evaluation(self, solution: str, validation_results: Dict[str, Any]) -> str:
        """
        生成方案评估报告
        
        Args:
            solution: 方案内容
            validation_results: 验证结果
            
        Returns:
            格式化的评估报告
        """
        lines = []
        
        lines.append("=" * 60)
        lines.append("方案设计原则符合性评估")
        lines.append("=" * 60)
        
        if validation_results.get("status") == "success":
            overall_validity = validation_results["valid"]
            
            if overall_validity:
                lines.append("✅ 方案符合所有设计原则")
            else:
                lines.append("❌ 方案不符合部分设计原则")
            
            lines.append("")
            
            # 分类展示结果
            category_results = {}
            for result in validation_results["results"]:
                if result["category"] not in category_results:
                    category_results[result["category"]] = []
                category_results[result["category"]].append(result)
            
            for category, results in category_results.items():
                lines.append(f"## {self._get_category_name(category)}")
                
                valid_count = sum(1 for r in results if r["valid"])
                total_count = len(results)
                
                lines.append(f"符合率: {valid_count}/{total_count} ({valid_count/total_count:.1%})")
                
                for result in results:
                    status_icon = "✅" if result["valid"] else "❌"
                    lines.append(f"  {status_icon} {result['principle']}")
                    
                    if result["score"] > 0:
                        lines.append(f"    匹配度: {result['score']}/100")
                
                lines.append("")
        else:
            lines.append("❌ 方案验证失败")
            lines.append(f"错误: {validation_results['error']}")
        
        return "\n".join(lines)
    
    def _get_category_name(self, category: str) -> str:
        """获取类别中文名称"""
        names = {
            "architectural": "技术架构原则",
            "implementation": "实现策略原则", 
            "solution": "方案选择原则",
            "validation": "验证机制原则",
            "specific": "特定领域原则"
        }
        
        return names.get(category, category)
    
    def enhance_solution_for_task(self, task: Dict[str, Any], solution: str) -> str:
        """
        根据任务类型增强方案
        
        Args:
            task: 任务信息
            solution: 原始方案
            
        Returns:
            增强后的方案
        """
        task_category = self._determine_task_category(task)
        enhancement_suggestions = self._get_category_enhancements(task_category)
        
        enhanced_solution = solution
        
        for suggestion in enhancement_suggestions:
            if suggestion not in enhanced_solution:
                enhanced_solution = f"{enhanced_solution}\n\n{suggestion}"
        
        return enhanced_solution
    
    def _determine_task_category(self, task: Dict[str, Any]) -> str:
        """确定任务类别"""
        task_type = task.get("type", "general")
        
        if "risk" in task_type or "止盈" in task.get("title", "") or "止损" in task.get("title", ""):
            return "risk"
        elif "system" in task_type or "监控" in task.get("title", ""):
            return "system"
        elif "data" in task_type or "质量" in task.get("title", ""):
            return "data"
        
        return "general"
    
    def _get_category_enhancements(self, category: str) -> List[str]:
        """根据类别获取增强建议"""
        enhancements = {
            "risk": [
                "✓ 实现严格的风险控制机制",
                "✓ 建立三级止盈机制保护利润",
                "✓ 完善的止损策略",
                "✓ 风险评估和预警系统"
            ],
            "system": [
                "✓ 系统监控和自我修复能力", 
                "✓ 容错设计和优雅降级",
                "✓ 性能监控和优化建议",
                "✓ 异常处理和日志记录"
            ],
            "data": [
                "✓ 数据质量监控体系",
                "✓ 异常数据检测和修复",
                "✓ 数据来源验证和质量标识",
                "✓ 数据质量报告生成"
            ],
            "general": [
                "✓ 代码质量保证",
                "✓ 完善的测试体系",
                "✓ 持续集成和部署",
                "✓ 性能优化和监控"
            ]
        }
        
        return enhancements.get(category, enhancements["general"])


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/design_principles.log'),
            logging.StreamHandler()
        ]
    )
    
    # 测试
    principles = DesignPrinciples()
    
    # 测试验证功能
    test_solution = """
数据质量监控体系重构方案：
1. 架构选择：分层架构，分为数据抓取、质量检测、报告生成
2. 核心组件：DataQualityScorer、PriceAnomalyDetector
3. 实现策略：增量优化，先完善现有功能
4. 质量保证：自动化测试 + 手动验证
5. 风险评估：API调用失败和数据清洗异常
"""
    
    test_task = {
        "title": "数据质量监控体系重构", 
        "type": "code_optimization"
    }
    
    validation_result = principles.validate_solution(test_solution)
    evaluation = principles.generate_solution_evaluation(test_solution, validation_result)
    
    print(evaluation)
    
    if validation_result["valid"]:
        enhanced_solution = principles.enhance_solution_for_task(test_task, test_solution)
        print(f"\n增强后的方案：")
        print(enhanced_solution)
