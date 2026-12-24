#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
行业分析模板集成模块 - 实现 Buffett Skills 中提到的 11 个行业专项分析
"""

import logging
import json
import os
from typing import Dict, Any, List
from datetime import datetime, timedelta

# 获取日志记录器
logger = logging.getLogger('investment_brain')

# 行业分析模板数据文件路径
INDUSTRY_TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'industry_templates')

class IndustryAnalyzer:
    """行业分析器 - 实现 Buffett Skills 中提到的 11 个行业专项分析"""
    
    def __init__(self):
        """初始化行业分析器"""
        self.industry_templates = self.load_industry_templates()
        logger.info(f"行业分析器已初始化，加载了 {len(self.industry_templates)} 个行业分析模板")
    
    def load_industry_templates(self) -> Dict[str, Any]:
        """加载行业分析模板"""
        templates = {}
        
        # 确保行业模板目录存在
        if not os.path.exists(INDUSTRY_TEMPLATES_DIR):
            os.makedirs(INDUSTRY_TEMPLATES_DIR)
            logger.warning(f"行业模板目录不存在，已创建: {INDUSTRY_TEMPLATES_DIR}")
            return templates
        
        # 加载所有行业模板文件
        for filename in os.listdir(INDUSTRY_TEMPLATES_DIR):
            if filename.endswith('.json') or filename.endswith('.md'):
                file_path = os.path.join(INDUSTRY_TEMPLATES_DIR, filename)
                industry_name = filename.split('.')[0]
                
                try:
                    if filename.endswith('.json'):
                        with open(file_path, 'r', encoding='utf-8') as f:
                            templates[industry_name] = json.load(f)
                    else:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            templates[industry_name] = {'content': f.read()}
                        
                    logger.info(f"成功加载行业模板: {industry_name}")
                    
                except Exception as e:
                    logger.error(f"加载行业模板失败 {filename}: {e}")
        
        return templates
    
    def create_industry_templates(self):
        """创建11个行业的专项分析模板（如果不存在）"""
        # Buffett Skills 中提到的 11 个行业
        industries = [
            '科技行业', '金融行业', '消费行业', '医药行业', '能源行业',
            '制造业', '房地产行业', '公用事业', '交通运输', '原材料行业',
            '零售行业'
        ]
        
        for industry in industries:
            template_path = os.path.join(INDUSTRY_TEMPLATES_DIR, f"{industry}.json")
            
            if not os.path.exists(template_path):
                industry_template = self.generate_industry_template(industry)
                
                with open(template_path, 'w', encoding='utf-8') as f:
                    json.dump(industry_template, f, ensure_ascii=False, indent=2)
                
                logger.info(f"创建行业分析模板: {industry}")
    
    def generate_industry_template(self, industry_name: str) -> Dict[str, Any]:
        """生成行业分析模板"""
        template = {
            'industry_name': industry_name,
            'description': f"{industry_name}专项分析模板",
            'creation_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'version': '1.0',
            'analysis_dimensions': {
                'business_understanding': {
                    'weight': 0.35,
                    'questions': self.get_business_questions(industry_name),
                    'scoring_criteria': [
                        {
                            'level': '优秀',
                            'score_range': [0.8, 1.0],
                            'description': '行业理解深入，商业模式清晰'
                        },
                        {
                            'level': '良好',
                            'score_range': [0.6, 0.8],
                            'description': '行业理解较好，商业模式基本清晰'
                        },
                        {
                            'level': '一般',
                            'score_range': [0.4, 0.6],
                            'description': '行业理解一般，商业模式较为复杂'
                        },
                        {
                            'level': '较差',
                            'score_range': [0, 0.4],
                            'description': '行业理解不足，商业模式不清晰'
                        }
                    ]
                },
                'financial_analysis': {
                    'weight': 0.30,
                    'metrics': self.get_financial_metrics(industry_name),
                    'scoring_criteria': [
                        {
                            'level': '优秀',
                            'score_range': [0.8, 1.0],
                            'description': '财务数据优秀，ROIC/ROE表现突出'
                        },
                        {
                            'level': '良好',
                            'score_range': [0.6, 0.8],
                            'description': '财务数据良好，ROIC/ROE表现不错'
                        },
                        {
                            'level': '一般',
                            'score_range': [0.4, 0.6],
                            'description': '财务数据一般，ROIC/ROE表现普通'
                        },
                        {
                            'level': '较差',
                            'score_range': [0, 0.4],
                            'description': '财务数据较差，ROIC/ROE表现不佳'
                        }
                    ]
                },
                'management_evaluation': {
                    'weight': 0.25,
                    'factors': self.get_management_factors(industry_name),
                    'scoring_criteria': [
                        {
                            'level': '优秀',
                            'score_range': [0.8, 1.0],
                            'description': '管理层质量高，治理结构完善'
                        },
                        {
                            'level': '良好',
                            'score_range': [0.6, 0.8],
                            'description': '管理层质量较好，治理结构完善'
                        },
                        {
                            'level': '一般',
                            'score_range': [0.4, 0.6],
                            'description': '管理层质量一般，治理结构基本合理'
                        },
                        {
                            'level': '较差',
                            'score_range': [0, 0.4],
                            'description': '管理层质量较差，治理结构不合理'
                        }
                    ]
                },
                'valuation_analysis': {
                    'weight': 0.10,
                    'valuation_methods': self.get_valuation_methods(industry_name),
                    'scoring_criteria': [
                        {
                            'level': '优秀',
                            'score_range': [0.8, 1.0],
                            'description': '估值合理，安全边际较高'
                        },
                        {
                            'level': '良好',
                            'score_range': [0.6, 0.8],
                            'description': '估值基本合理，有一定安全边际'
                        },
                        {
                            'level': '一般',
                            'score_range': [0.4, 0.6],
                            'description': '估值基本合理，安全边际较低'
                        },
                        {
                            'level': '较差',
                            'score_range': [0, 0.4],
                            'description': '估值过高，缺乏安全边际'
                        }
                    ]
                }
            },
            'industry_specific_factors': self.get_industry_specific_factors(industry_name),
            'investment_recommendations': self.get_investment_recommendations(industry_name),
            'risk_assessment': self.get_risk_assessment(industry_name)
        }
        
        return template
    
    def get_business_questions(self, industry_name: str) -> List[Dict]:
        """获取行业特定的业务理解问题"""
        base_questions = [
            {
                'question': f"{industry_name}的核心业务模式是什么？",
                'weight': 0.3
            },
            {
                'question': f"{industry_name}的主要产品或服务是什么？",
                'weight': 0.25
            },
            {
                'question': f"{industry_name}的客户群体和市场定位是什么？",
                'weight': 0.25
            },
            {
                'question': f"{industry_name}的竞争格局如何？",
                'weight': 0.2
            }
        ]
        
        return base_questions
    
    def get_financial_metrics(self, industry_name: str) -> List[Dict]:
        """获取行业特定的财务指标"""
        metrics = [
            {
                'name': 'ROIC',
                'weight': 0.35,
                'description': '投入资本回报率'
            },
            {
                'name': 'ROE',
                'weight': 0.25,
                'description': '净资产收益率'
            },
            {
                'name': '净利润增长',
                'weight': 0.2,
                'description': '净利润增长率'
            },
            {
                'name': '毛利率',
                'weight': 0.15,
                'description': '毛利率水平'
            },
            {
                'name': '现金流',
                'weight': 0.05,
                'description': '自由现金流状况'
            }
        ]
        
        return metrics
    
    def get_management_factors(self, industry_name: str) -> List[Dict]:
        """获取行业特定的管理层评估因素"""
        factors = [
            {
                'name': '管理团队质量',
                'weight': 0.4,
                'description': '管理层的专业能力和经验'
            },
            {
                'name': '治理结构',
                'weight': 0.3,
                'description': '公司治理结构的合理性'
            },
            {
                'name': '资本配置能力',
                'weight': 0.2,
                'description': '管理层的资本配置能力'
            },
            {
                'name': '诚信度',
                'weight': 0.1,
                'description': '管理层的诚信度和透明度'
            }
        ]
        
        return factors
    
    def get_valuation_methods(self, industry_name: str) -> List[Dict]:
        """获取行业特定的估值方法"""
        methods = [
            {
                'name': '市盈率法',
                'weight': 0.4,
                'description': '基于市盈率的估值方法'
            },
            {
                'name': '市净率法',
                'weight': 0.3,
                'description': '基于市净率的估值方法'
            },
            {
                'name': '现金流折现法',
                'weight': 0.2,
                'description': '现金流折现估值方法'
            },
            {
                'name': '相对估值法',
                'weight': 0.1,
                'description': '相对估值方法'
            }
        ]
        
        return methods
    
    def get_industry_specific_factors(self, industry_name: str) -> List[Dict]:
        """获取行业特定因素"""
        factors = []
        
        if industry_name == '科技行业':
            factors = [
                {'name': '技术创新能力', 'weight': 0.3},
                {'name': '产品迭代速度', 'weight': 0.25},
                {'name': '市场份额', 'weight': 0.2},
                {'name': '研发投入', 'weight': 0.15},
                {'name': '知识产权', 'weight': 0.1}
            ]
        elif industry_name == '金融行业':
            factors = [
                {'name': '资产质量', 'weight': 0.3},
                {'name': '资本充足率', 'weight': 0.25},
                {'name': '盈利能力', 'weight': 0.2},
                {'name': '风险管理', 'weight': 0.15},
                {'name': '监管环境', 'weight': 0.1}
            ]
        elif industry_name == '消费行业':
            factors = [
                {'name': '品牌影响力', 'weight': 0.3},
                {'name': '客户忠诚度', 'weight': 0.25},
                {'name': '市场份额', 'weight': 0.2},
                {'name': '产品创新', 'weight': 0.15},
                {'name': '渠道建设', 'weight': 0.1}
            ]
        elif industry_name == '医药行业':
            factors = [
                {'name': '研发管线', 'weight': 0.3},
                {'name': '产品疗效', 'weight': 0.25},
                {'name': '专利保护', 'weight': 0.2},
                {'name': '市场需求', 'weight': 0.15},
                {'name': '监管审批', 'weight': 0.1}
            ]
        elif industry_name == '能源行业':
            factors = [
                {'name': '资源储备', 'weight': 0.3},
                {'name': '成本控制', 'weight': 0.25},
                {'name': '价格波动', 'weight': 0.2},
                {'name': '政策影响', 'weight': 0.15},
                {'name': '技术创新', 'weight': 0.1}
            ]
        elif industry_name == '制造业':
            factors = [
                {'name': '生产效率', 'weight': 0.3},
                {'name': '质量管理', 'weight': 0.25},
                {'name': '成本控制', 'weight': 0.2},
                {'name': '供应链管理', 'weight': 0.15},
                {'name': '技术创新', 'weight': 0.1}
            ]
        elif industry_name == '房地产行业':
            factors = [
                {'name': '土地储备', 'weight': 0.3},
                {'name': '项目质量', 'weight': 0.25},
                {'name': '销售能力', 'weight': 0.2},
                {'name': '资金状况', 'weight': 0.15},
                {'name': '政策影响', 'weight': 0.1}
            ]
        elif industry_name == '公用事业':
            factors = [
                {'name': '资产质量', 'weight': 0.3},
                {'name': '现金流稳定性', 'weight': 0.25},
                {'name': '政府监管', 'weight': 0.2},
                {'name': '成本控制', 'weight': 0.15},
                {'name': '需求稳定性', 'weight': 0.1}
            ]
        elif industry_name == '交通运输':
            factors = [
                {'name': '网络覆盖', 'weight': 0.3},
                {'name': '运营效率', 'weight': 0.25},
                {'name': '成本控制', 'weight': 0.2},
                {'name': '需求增长', 'weight': 0.15},
                {'name': '政策影响', 'weight': 0.1}
            ]
        elif industry_name == '原材料行业':
            factors = [
                {'name': '资源储备', 'weight': 0.3},
                {'name': '成本控制', 'weight': 0.25},
                {'name': '产品质量', 'weight': 0.2},
                {'name': '市场需求', 'weight': 0.15},
                {'name': '价格波动', 'weight': 0.1}
            ]
        elif industry_name == '零售行业':
            factors = [
                {'name': '门店网络', 'weight': 0.3},
                {'name': '供应链管理', 'weight': 0.25},
                {'name': '客户体验', 'weight': 0.2},
                {'name': '数字化转型', 'weight': 0.15},
                {'name': '价格竞争力', 'weight': 0.1}
            ]
        
        return factors
    
    def get_investment_recommendations(self, industry_name: str) -> Dict:
        """获取行业特定的投资建议"""
        recommendations = {
            'buy': {
                'conditions': '行业景气度高，公司基本面优秀',
                'strategy': '长期持有'
            },
            'sell': {
                'conditions': '行业景气度下降，公司基本面恶化',
                'strategy': '及时止损'
            },
            'hold': {
                'conditions': '行业景气度稳定，公司基本面一般',
                'strategy': '继续观察'
            }
        }
        
        return recommendations
    
    def get_risk_assessment(self, industry_name: str) -> Dict:
        """获取行业特定的风险评估"""
        risks = {
            'market_risk': '市场整体波动风险',
            'industry_risk': f'{industry_name}特定风险',
            'company_risk': '公司个体风险',
            'regulatory_risk': '监管政策风险',
            'financial_risk': '财务风险'
        }
        
        return risks
    
    def auto_recognize_industry(self, stock_name: str) -> str:
        """自动识别股票所属行业"""
        # 行业映射（基于 sector_rotation.py 的 SECTOR_MAP）
        sector_map = {
            # 科技
            "腾讯控股": "科技行业",
            "阿里巴巴": "科技行业", 
            "北方华创": "科技行业",
            "澜起科技": "科技行业",
            "工业富联": "科技行业",
            "立讯精密": "科技行业",
            "ASMPT": "科技行业",
            "安硕恒生科技": "科技行业",
            "KWEB": "科技行业",
            "CWEB": "科技行业",
            "科创50ETF": "科技行业",
            "XLK": "科技行业",
            
            # 制造
            "宁德时代": "制造业",
            "汇川技术": "制造业",
            "创科实业": "制造业",
            "思源电气": "制造业",
            
            # 消费
            "海尔智家": "消费行业",
            "消费ETF汇添富": "消费行业",
            "华住集团": "消费行业",
            "百胜中国": "消费行业",
            
            # 金融
            "平安银行": "金融行业",
            "宁波银行": "金融行业",
            "富途控股": "金融行业",
            
            # 医药
            "医疗ETF华宝": "医药行业",
            "恒瑞医药": "医药行业",
            "英矽智能": "医药行业",
            "XLV": "医药行业",
            
            # 其他
            "紫金矿业": "原材料行业",
            "华新水泥": "原材料行业",
            "电力ETF": "公用事业",
            "长江电力": "公用事业",
            "红利低波ETF": "公用事业",
            "自由现金流ETF": "公用事业",
            "SCHD高股息": "公用事业",
            "VOO标普500": "金融行业",
            "VTV": "金融行业",
            "VEA": "金融行业",
            "VWO": "金融行业",
            "A500ETF南方": "金融行业",
            "盈富基金": "金融行业",
            "十年国债ETF": "金融行业"
        }
        
        return sector_map.get(stock_name, '其他行业')
    
    def analyze_industry(self, stock_name: str, financial_data: Dict[str, float]) -> Dict[str, Any]:
        """分析股票所属行业"""
        industry = self.auto_recognize_industry(stock_name)
        logger.info(f"自动识别股票 {stock_name} 所属行业: {industry}")
        
        # 获取行业分析模板
        industry_template = self.industry_templates.get(industry)
        
        if not industry_template:
            logger.warning(f"未找到 {industry} 的分析模板，使用通用模板")
            industry_template = self.generate_industry_template(industry)
        
        # 计算行业分析结果
        analysis_result = self.calculate_industry_score(industry, industry_template, financial_data)
        
        return {
            'stock_name': stock_name,
            'industry': industry,
            'analysis_result': analysis_result,
            'industry_template': industry_template,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def calculate_industry_score(self, industry: str, industry_template: Dict[str, Any], 
                                 financial_data: Dict[str, float]) -> Dict[str, Any]:
        """计算行业分析得分"""
        dimensions = industry_template.get('analysis_dimensions', {})
        total_score = 0.0
        dimension_scores = {}
        
        for dimension, config in dimensions.items():
            weight = config.get('weight', 0.0)
            score = self.calculate_dimension_score(dimension, config, financial_data)
            dimension_scores[dimension] = score
            total_score += score * weight
        
        # 计算各维度得分占比
        for dimension, score in dimension_scores.items():
            config = dimensions.get(dimension, {})
            dimension_scores[dimension] = {
                'score': score,
                'weight': config.get('weight', 0.0),
                'contribution': score * config.get('weight', 0.0)
            }
        
        return {
            'total_score': round(total_score, 2),
            'dimension_scores': dimension_scores,
            'investment_recommendation': self.get_recommendation_from_score(total_score),
            'risk_level': self.get_risk_level(total_score),
            'strengths': self.identify_strengths(dimension_scores),
            'weaknesses': self.identify_weaknesses(dimension_scores)
        }
    
    def calculate_dimension_score(self, dimension: str, config: Dict[str, Any], 
                                financial_data: Dict[str, float]) -> float:
        """计算维度得分"""
        if dimension == 'business_understanding':
            return self.evaluate_business_understanding(config)
        elif dimension == 'financial_analysis':
            return self.evaluate_financial_analysis(config, financial_data)
        elif dimension == 'management_evaluation':
            return self.evaluate_management(config)
        elif dimension == 'valuation_analysis':
            return self.evaluate_valuation(config, financial_data)
        
        return 0.5  # 默认中性分
    
    def evaluate_business_understanding(self, config: Dict[str, Any]) -> float:
        """评估业务理解"""
        # 这里可以通过NLP分析等方式获取业务理解得分
        return 0.7  # 默认值
    
    def evaluate_financial_analysis(self, config: Dict[str, Any], 
                                   financial_data: Dict[str, float]) -> float:
        """评估财务分析"""
        metrics = config.get('metrics', [])
        total_score = 0.0
        total_weight = 0.0
        
        for metric in metrics:
            metric_name = metric.get('name')
            weight = metric.get('weight', 0.0)
            
            if metric_name == 'ROIC':
                score = min(max(financial_data.get('roic', 0.1) / 0.15, 0), 1)
            elif metric_name == 'ROE':
                score = min(max(financial_data.get('roe', 0.1) / 0.12, 0), 1)
            elif metric_name == '净利润增长':
                score = min(max(financial_data.get('net_income_growth', 0.1) / 0.15, 0), 1)
            elif metric_name == '毛利率':
                score = min(max(financial_data.get('gross_margin', 0.3) / 0.4, 0), 1)
            elif metric_name == '现金流':
                score = min(max(financial_data.get('free_cash_flow', 0.1) / 0.15, 0), 1)
            else:
                score = 0.5
            
            total_score += score * weight
            total_weight += weight
        
        return total_score / total_weight if total_weight > 0 else 0.5
    
    def evaluate_management(self, config: Dict[str, Any]) -> float:
        """评估管理层"""
        return 0.65  # 默认值
    
    def evaluate_valuation(self, config: Dict[str, Any], 
                          financial_data: Dict[str, float]) -> float:
        """评估估值"""
        # 基于安全边际评估估值
        margin_of_safety = financial_data.get('margin_of_safety', 0.3)
        return min(max(margin_of_safety / 0.3, 0), 1)
    
    def get_recommendation_from_score(self, total_score: float) -> str:
        """根据总分获取投资建议"""
        if total_score >= 0.8:
            return '强烈推荐'
        elif total_score >= 0.6:
            return '推荐'
        elif total_score >= 0.4:
            return '谨慎推荐'
        else:
            return '不推荐'
    
    def get_risk_level(self, total_score: float) -> str:
        """根据总分获取风险等级"""
        if total_score >= 0.8:
            return '低风险'
        elif total_score >= 0.6:
            return '中等风险'
        elif total_score >= 0.4:
            return '较高风险'
        else:
            return '高风险'
    
    def identify_strengths(self, dimension_scores: Dict[str, Dict]) -> List[str]:
        """识别优势"""
        strengths = []
        
        for dimension, data in dimension_scores.items():
            if data['score'] >= 0.8:
                strengths.append(f"{self.get_dimension_name(dimension)}优秀")
        
        return strengths
    
    def identify_weaknesses(self, dimension_scores: Dict[str, Dict]) -> List[str]:
        """识别劣势"""
        weaknesses = []
        
        for dimension, data in dimension_scores.items():
            if data['score'] < 0.4:
                weaknesses.append(f"{self.get_dimension_name(dimension)}不足")
        
        return weaknesses
    
    def get_dimension_name(self, dimension: str) -> str:
        """获取维度中文名称"""
        name_map = {
            'business_understanding': '业务理解',
            'financial_analysis': '财务分析',
            'management_evaluation': '管理层评估',
            'valuation_analysis': '估值分析'
        }
        
        return name_map.get(dimension, dimension)
    
    def generate_industry_report(self, industry_analysis: Dict[str, Any]) -> str:
        """生成行业分析报告"""
        stock_name = industry_analysis['stock_name']
        industry = industry_analysis['industry']
        result = industry_analysis['analysis_result']
        
        report = []
        report.append("=" * 60)
        report.append(f"📊 行业分析报告 - {stock_name} ({industry})")
        report.append(f"分析时间: {industry_analysis['timestamp']}")
        report.append("=" * 60)
        report.append("")
        
        # 总体评估
        report.append(f"🏆 投资建议: {result['investment_recommendation']}")
        report.append(f"📊 风险等级: {result['risk_level']}")
        report.append(f"🎯 综合评分: {result['total_score']:.2f}")
        report.append("")
        
        # 维度评分
        report.append("📈 各维度评分:")
        for dimension, data in result['dimension_scores'].items():
            dimension_name = self.get_dimension_name(dimension)
            report.append(f"   {dimension_name}: {data['score']:.2f} ({data['weight']:.2%})")
        
        report.append("")
        
        # 优势和劣势
        if result['strengths']:
            report.append("✅ 优势:")
            for strength in result['strengths']:
                report.append(f"   • {strength}")
        
        if result['weaknesses']:
            report.append("⚠️ 劣势:")
            for weakness in result['weaknesses']:
                report.append(f"   • {weakness}")
        
        report.append("")
        
        # 行业特定因素
        industry_template = industry_analysis['industry_template']
        industry_specific = industry_template.get('industry_specific_factors', [])
        
        if industry_specific:
            report.append("🔍 行业特定因素:")
            for factor in industry_specific:
                report.append(f"   • {factor['name']}")
        
        report.append("")
        report.append("=" * 60)
        
        return "\n".join(report)


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/industry_analysis.log'),
            logging.StreamHandler()
        ]
    )
    
    analyzer = IndustryAnalyzer()
    
    # 创建行业分析模板（如果不存在）
    analyzer.create_industry_templates()
    
    # 测试自动识别行业
    test_stocks = ["腾讯控股", "宁德时代", "恒瑞医药", "平安银行", "海尔智家"]
    
    print("=== 自动行业识别测试 ===")
    for stock in test_stocks:
        industry = analyzer.auto_recognize_industry(stock)
        print(f"{stock} -> {industry}")
    
    # 测试行业分析
    print("\n=== 行业分析测试 ===")
    for stock in test_stocks:
        # 模拟财务数据
        financial_data = {
            'roic': 0.14,
            'roe': 0.20,
            'net_income_growth': 0.15,
            'gross_margin': 0.35,
            'free_cash_flow': 0.12,
            'margin_of_safety': 0.3
        }
        
        result = analyzer.analyze_industry(stock, financial_data)
        
        print("\n" + "=" * 60)
        print(f"📊 {stock} - {result['industry']} 分析结果")
        print("=" * 60)
        print(f"综合评分: {result['analysis_result']['total_score']:.2f}")
        print(f"投资建议: {result['analysis_result']['investment_recommendation']}")
        print(f"风险等级: {result['analysis_result']['risk_level']}")
        
        if result['analysis_result']['strengths']:
            print("优势: " + ", ".join(result['analysis_result']['strengths']))
        
        if result['analysis_result']['weaknesses']:
            print("劣势: " + ", ".join(result['analysis_result']['weaknesses']))
    
    # 测试报告生成
    stock = "腾讯控股"
    financial_data = {
        'roic': 0.14,
        'roe': 0.20,
        'net_income_growth': 0.15,
        'gross_margin': 0.35,
        'free_cash_flow': 0.12,
        'margin_of_safety': 0.3
    }
    
    result = analyzer.analyze_industry(stock, financial_data)
    report = analyzer.generate_industry_report(result)
    
    print("\n=== 行业分析报告示例 ===")
    print(report)
    
    print("\n✅ 行业分析器测试完成！")
