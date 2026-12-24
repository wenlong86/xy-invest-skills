#!/usr/bin/env python3
"""
向阳投资大脑 — 数据源健康检查模块
定期检查数据源可用性和数据质量

功能：
1. 检查各数据源的可用性
2. 检查数据质量（是否为nan、0、空）
3. 生成健康检查报告
4. 异常时自动告警
"""

import os
import sys
import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('DataSourceHealth')


class DataSourceHealthChecker:
    """
    数据源健康检查器
    
    功能：
    1. 检查数据源可用性
    2. 检查数据质量
    3. 生成健康报告
    4. 异常告警
    """
    
    def __init__(self):
        self.health_status = {}
        
    def check_tencent_api(self) -> Dict:
        """检查腾讯财经API"""
        logger.info("检查腾讯财经API")
        
        try:
            from skills.xy_inv_market_data.modules.data_router import DataRouter
            router = DataRouter()
            
            # 测试A股
            result_a = router.get_data("astock", "600690")
            
            # 测试港股
            result_hk = router.get_data("hkstock", "hk00700")
            
            # 检查数据质量
            a_valid = result_a and 'data' in result_a and 'price' in result_a['data']
            hk_valid = result_hk and 'data' in result_hk and 'price' in result_hk['data']
            
            if a_valid and hk_valid:
                return {
                    "status": "healthy",
                    "message": "腾讯财经API正常",
                    "a_stock": result_a['data'].get('price'),
                    "hk_stock": result_hk['data'].get('price'),
                    "success_rate": "100%"
                }
            else:
                return {
                    "status": "degraded",
                    "message": "腾讯财经API部分数据异常",
                    "a_stock_valid": a_valid,
                    "hk_stock_valid": hk_valid
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"腾讯财经API异常: {str(e)[:50]}"
            }
    
    def check_akshare_api(self) -> Dict:
        """检查AKShare API"""
        logger.info("检查AKShare API")
        
        try:
            import akshare as ak
            
            # 测试北向资金数据
            df = ak.stock_hsgt_hist_em(symbol="沪股通")
            
            if df is not None and not df.empty:
                # 检查最近数据是否为nan
                recent = df.tail(5)
                nan_count = recent['当日成交净买额'].isna().sum()
                
                if nan_count > 3:
                    return {
                        "status": "degraded",
                        "message": f"AKShare API返回数据质量差（最近5天有{nan_count}天为nan）",
                        "data_count": len(df),
                        "nan_count": nan_count
                    }
                else:
                    return {
                        "status": "healthy",
                        "message": "AKShare API正常",
                        "data_count": len(df),
                        "nan_count": nan_count
                    }
            else:
                return {
                    "status": "unhealthy",
                    "message": "AKShare API返回数据为空"
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"AKShare API异常: {str(e)[:50]}"
            }
    
    def check_local_data(self) -> Dict:
        """检查本地数据"""
        logger.info("检查本地数据")
        
        try:
            data_dir = os.path.expanduser("~/market-data/daily")
            
            if not os.path.exists(data_dir):
                return {
                    "status": "unhealthy",
                    "message": "本地数据目录不存在"
                }
            
            # 统计本地数据文件
            files = [f for f in os.listdir(data_dir) if f.endswith('.json')]
            
            if len(files) < 10:
                return {
                    "status": "degraded",
                    "message": f"本地数据文件不足（仅{len(files)}个）",
                    "file_count": len(files)
                }
            
            # 检查数据新鲜度
            latest_mtime = 0
            for f in files:
                mtime = os.path.getmtime(os.path.join(data_dir, f))
                if mtime > latest_mtime:
                    latest_mtime = mtime
            
            days_old = (time.time() - latest_mtime) / 86400
            
            if days_old > 7:
                return {
                    "status": "degraded",
                    "message": f"本地数据过期（{days_old:.1f}天前更新）",
                    "file_count": len(files),
                    "days_old": days_old
                }
            else:
                return {
                    "status": "healthy",
                    "message": f"本地数据正常（{len(files)}个文件，{days_old:.1f}天前更新）",
                    "file_count": len(files),
                    "days_old": days_old
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"本地数据检查异常: {str(e)[:50]}"
            }
    
    def run_health_check(self) -> Dict:
        """运行健康检查"""
        logger.info("开始数据源健康检查")
        
        results = {
            "timestamp": datetime.now().isoformat(),
            "checks": {}
        }
        
        # 检查各个数据源
        results["checks"]["tencent_api"] = self.check_tencent_api()
        results["checks"]["akshare_api"] = self.check_akshare_api()
        results["checks"]["local_data"] = self.check_local_data()
        
        # 计算整体健康状态
        statuses = [check["status"] for check in results["checks"].values()]
        
        if all(s == "healthy" for s in statuses):
            results["overall_status"] = "healthy"
            results["overall_message"] = "所有数据源正常"
        elif any(s == "unhealthy" for s in statuses):
            results["overall_status"] = "unhealthy"
            results["overall_message"] = "部分数据源异常"
        else:
            results["overall_status"] = "degraded"
            results["overall_message"] = "部分数据源降级"
        
        # 保存结果
        self.health_status = results
        
        return results
    
    def generate_report(self) -> str:
        """生成健康检查报告"""
        if not self.health_status:
            self.run_health_check()
        
        lines = []
        lines.append("="*60)
        lines.append("📊 数据源健康检查报告")
        lines.append(f"检查时间: {self.health_status['timestamp']}")
        lines.append("="*60)
        
        # 整体状态
        overall = self.health_status["overall_status"]
        overall_emoji = "✅" if overall == "healthy" else "⚠️" if overall == "degraded" else "❌"
        lines.append(f"\n{overall_emoji} 整体状态: {overall.upper()}")
        lines.append(f"   {self.health_status['overall_message']}")
        
        # 各数据源状态
        lines.append("\n" + "-"*60)
        lines.append("📋 各数据源状态:")
        
        for source, check in self.health_status["checks"].items():
            status = check["status"]
            emoji = "✅" if status == "healthy" else "⚠️" if status == "degraded" else "❌"
            lines.append(f"\n{emoji} {source}:")
            lines.append(f"   状态: {status}")
            lines.append(f"   说明: {check['message']}")
            
            # 额外信息
            if 'data_count' in check:
                lines.append(f"   数据量: {check['data_count']}")
            if 'success_rate' in check:
                lines.append(f"   成功率: {check['success_rate']}")
            if 'days_old' in check:
                lines.append(f"   数据新鲜度: {check['days_old']:.1f}天前")
        
        lines.append("\n" + "="*60)
        
        return "\n".join(lines)
    
    def save_report(self, filepath: str = None):
        """保存健康检查报告"""
        if filepath is None:
            skill_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            log_dir = os.path.join(skill_dir, "logs")
            os.makedirs(log_dir, exist_ok=True)
            filepath = os.path.join(log_dir, f"health_check_{datetime.now().strftime('%Y%m%d')}.json")
        
        # 转换int64为int，确保JSON可序列化
        import numpy as np
        
        def convert_to_serializable(obj):
            if isinstance(obj, dict):
                return {k: convert_to_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_to_serializable(v) for v in obj]
            elif isinstance(obj, (np.int64, np.int32)):
                return int(obj)
            elif isinstance(obj, (np.float64, np.float32)):
                return float(obj)
            else:
                return obj
        
        serializable_status = convert_to_serializable(self.health_status)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(serializable_status, f, ensure_ascii=False, indent=2)
        
        logger.info(f"健康检查报告已保存: {filepath}")


def main():
    """主函数"""
    print("🌻 向阳投资大脑 — 数据源健康检查")
    print("="*60)
    
    checker = DataSourceHealthChecker()
    
    # 运行健康检查
    results = checker.run_health_check()
    
    # 生成报告
    report = checker.generate_report()
    print(report)
    
    # 保存报告
    checker.save_report()
    
    print(f"\n✅ 健康检查完成")


if __name__ == "__main__":
    main()
