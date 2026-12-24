#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能任务执行器
负责理解任务需求、生成代码、代码质量检查等
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import logging
import os
import json
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path
from modules.agent.llm.llm_integration import LLMIntegration

# 获取日志记录器
logger = logging.getLogger('investment_brain')


class IntelligentTaskExecutor:
    """智能任务执行器"""
    
    def __init__(self):
        """初始化智能任务执行器"""
        self.llm = LLMIntegration()
        self.project_root = Path(__file__).parent.parent.parent.parent
        logger.info("智能任务执行器已初始化")
    
    def understand_and_execute_task(self, task_description: str) -> Dict[str, Any]:
        """
        理解并执行任务
        
        Args:
            task_description: 任务描述
            
        Returns:
            任务执行结果
        """
        try:
            logger.info("开始理解任务需求")
            
            # 1. 任务理解
            understanding_result = self._understand_task(task_description)
            
            if understanding_result['status'] != 'success':
                logger.error(f"任务理解失败: {understanding_result.get('error', '未知错误')}")
                return understanding_result
            
            # 2. 代码生成
            generation_result = self._generate_code(understanding_result['result'])
            
            if generation_result['status'] != 'success':
                logger.error(f"代码生成失败: {generation_result.get('error', '未知错误')}")
                return generation_result
            
            # 3. 代码质量检查
            quality_result = self._check_code_quality(generation_result['code'])
            
            if quality_result['status'] != 'success':
                logger.error(f"代码质量检查失败: {quality_result.get('error', '未知错误')}")
                return quality_result
            
            # 4. 文档生成
            documentation_result = self._generate_documentation(
                generation_result['code'], task_description
            )
            
            if documentation_result['status'] != 'success':
                logger.error(f"文档生成失败: {documentation_result.get('error', '未知错误')}")
                return documentation_result
            
            # 5. 代码审查
            review_result = self._perform_code_review(generation_result['code'])
            
            if review_result['status'] != 'success':
                logger.error(f"代码审查失败: {review_result.get('error', '未知错误')}")
                return review_result
            
            # 6. 保存代码
            save_result = self._save_code(
                generation_result['code'], task_description, 
                quality_result['result'], review_result['result']
            )
            
            if save_result['status'] != 'success':
                logger.error(f"代码保存失败: {save_result.get('error', '未知错误')}")
                return save_result
            
            logger.info("任务执行完成")
            
            return {
                "status": "success",
                "task_description": task_description,
                "understanding": understanding_result['result'],
                "code_generation": generation_result,
                "quality_check": quality_result['result'],
                "review": review_result['result'],
                "documentation": documentation_result['documentation'],
                "save_result": save_result['result']
            }
            
        except Exception as e:
            logger.error(f"任务执行失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _understand_task(self, task_description: str) -> Dict[str, Any]:
        """理解任务需求"""
        return self.llm.understand_task(task_description)
    
    def _generate_code(self, task_understanding: Dict[str, Any]) -> Dict[str, Any]:
        """生成代码"""
        logger.info("开始生成代码")
        
        task_type = task_understanding.get('task_type', 'unknown')
        
        if task_type == "数据质量":
            logger.info("生成数据质量监控系统代码")
            template = self._load_code_template("data_quality")
        elif task_type == "策略验证":
            logger.info("生成策略验证系统代码")
            template = self._load_code_template("strategy_validation")
        elif task_type == "市场分析":
            logger.info("生成市场分析系统代码")
            template = self._load_code_template("market_analysis")
        elif task_type == "风险控制":
            logger.info("生成风险控制系统代码")
            template = self._load_code_template("risk_control")
        elif task_type == "用户界面":
            logger.info("生成用户界面代码")
            template = self._load_code_template("user_interface")
        else:
            logger.warning(f"未知任务类型: {task_type}")
            template = None
        
        return self.llm.generate_code(task_understanding, template)
    
    def _check_code_quality(self, code: str) -> Dict[str, Any]:
        """检查代码质量"""
        logger.info("检查代码质量")
        return self.llm.check_code_quality(code)
    
    def _generate_documentation(self, code: str, task_description: str) -> Dict[str, Any]:
        """生成代码文档"""
        logger.info("生成代码文档")
        return self.llm.generate_documentation(code, task_description)
    
    def _perform_code_review(self, code: str) -> Dict[str, Any]:
        """执行代码审查"""
        logger.info("执行代码审查")
        return self.llm.run_code_review(code)
    
    def _save_code(self, code: str, task_description: str, 
                  quality_result: Dict[str, Any], review_result: Dict[str, Any]) -> Dict[str, Any]:
        """保存代码到文件"""
        try:
            logger.info("保存代码到文件")
            
            # 创建代码存储目录
            save_dir = self.project_root / "auto_generated"
            if not save_dir.exists():
                save_dir.mkdir(parents=True, exist_ok=True)
            
            # 生成文件名
            filename = self._generate_filename(task_description)
            
            # 保存代码文件
            code_path = save_dir / f"{filename}.py"
            code_path.write_text(code, encoding='utf-8')
            
            # 保存文档
            doc_path = save_dir / f"{filename}.md"
            
            doc_content = f"""# {task_description}

## 代码质量检查结果
```json
{json.dumps(quality_result, ensure_ascii=False, indent=2)}
```

## 代码审查结果
```json
{json.dumps(review_result, ensure_ascii=False, indent=2)}
```

## 执行历史
- 生成时间: {datetime.now().isoformat()}
- 任务描述: {task_description}
- 文件路径: {code_path}

## 代码内容
```python
{code}
```
"""
            
            doc_path.write_text(doc_content, encoding='utf-8')
            
            logger.info(f"代码已保存到: {code_path}")
            
            return {
                "status": "success",
                "result": {
                    "code_path": str(code_path),
                    "documentation_path": str(doc_path),
                    "quality": quality_result,
                    "review": review_result,
                    "filename": filename,
                    "size": len(code)
                }
            }
            
        except Exception as e:
            logger.error(f"代码保存失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _load_code_template(self, template_type: str) -> str:
        """加载代码模板"""
        try:
            template_path = self.project_root / "modules" / "agent" / "llm" / "templates" / f"{template_type}.py"
            
            if template_path.exists():
                return template_path.read_text(encoding='utf-8')
            
            logger.warning(f"未找到模板: {template_path}")
            return None
            
        except Exception as e:
            logger.error(f"加载模板失败: {e}")
            return None
    
    def _generate_filename(self, task_description: str) -> str:
        """生成文件名"""
        import re
        
        filename = task_description.lower()
        filename = re.sub(r'[^\w\s]', '', filename)
        filename = re.sub(r'\s+', '_', filename)
        
        # 截断长度
        if len(filename) > 30:
            filename = filename[:30]
        
        return filename
    
    def run_task_with_interaction(self, task_description: str) -> Dict[str, Any]:
        """
        带交互的任务执行
        
        Args:
            task_description: 任务描述
            
        Returns:
            任务执行结果
        """
        logger.info("开始交互式任务执行")
        
        # 首先理解任务需求
        understanding = self._understand_task(task_description)
        
        if understanding['status'] == 'success':
            task_info = understanding['result']
            
            logger.info(f"任务类型: {task_info['task_type']}")
            logger.info(f"预计工作量: {task_info['estimated_effort']}")
            logger.info(f"优先级: {task_info['priority']}")
            logger.info(f"依赖关系: {', '.join(task_info['dependencies'])}")
            
            # 等待用户确认
            logger.info("请确认任务执行方案后按回车继续...")
            
        return self.understand_and_execute_task(task_description)


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/intelligent_executor.log'),
            logging.StreamHandler()
        ]
    )
    
    executor = IntelligentTaskExecutor()
    
    # 测试任务理解和执行
    test_task_description = "开发策略验证系统的鲁棒性增强功能"
    logger.info(f"开始测试任务: {test_task_description}")
    
    result = executor.understand_and_execute_task(test_task_description)
    
    if result['status'] == 'success':
        logger.info("✅ 任务执行成功!")
        logger.info(f"代码路径: {result['save_result']['code_path']}")
        logger.info(f"文档路径: {result['save_result']['documentation_path']}")
        logger.info(f"代码质量评分: {result['quality_check']['quality_score']}")
        logger.info(f"代码审查评分: {result['review']['rating']}")
    else:
        logger.error(f"❌ 任务执行失败: {result['error']}")
