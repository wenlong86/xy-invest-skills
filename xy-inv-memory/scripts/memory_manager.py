"""
记忆管理系统 - 向阳投资大脑
负责整理日常投资分析记录、策略学习结果，清理过期缓存，沉淀长期知识。

功能：
1. consolidate: 整理向量记忆（清理过期数据、归档重要记录）
2. archive_analysis: 归档分析报告
3. cleanup_expired: 清理过期缓存数据
"""

import os
import sqlite3
import json
import shutil
from datetime import datetime, timedelta
from typing import Dict, Any, Optional


class MemoryManager:
    """记忆管理器"""

    def __init__(self, data_dir: str = "data", db_path: Optional[str] = None):
        # 数据库默认路径：优先 hermes/（实际生产库），找不到再退回 data/
        # 2026-06-28 修复：原来默认 data/investment_brain.db 找不到，实际库在 data/hermes/
        if db_path is None:
            hermes_db = os.path.join(data_dir, "hermes", "investment_brain.db")
            root_db = os.path.join(data_dir, "investment_brain.db")
            if os.path.exists(hermes_db):
                db_path = hermes_db
            elif os.path.exists(root_db):
                db_path = root_db
            else:
                db_path = hermes_db  # 至少指向正确位置，让后续清理时给出明确报错
        self.data_dir = data_dir
        self.db_path = db_path
        self.reports_dir = os.path.join(os.path.dirname(__file__), "..", "..", "data", "openclaw", "reports")
        self.archive_dir = os.path.join(self.reports_dir, "archive")
        os.makedirs(self.archive_dir, exist_ok=True)

    def consolidate(self) -> Dict[str, Any]:
        """
        整理向量记忆 - 主入口
        1. 清理30天前的中间报告（归档）
        2. 整理数据表中的过期记录
        3. 输出整理报告
        """
        result = {
            "status": "success",
            "archived_reports": 0,
            "cleaned_records": 0,
            "summary": ""
        }

        # 1. 归档旧报告
        result["archived_reports"] = self._archive_old_reports()
        
        # 2. 清理数据库过期记录
        result["cleaned_records"] = self._cleanup_database()
        
        # 3. 生成摘要
        result["summary"] = (
            f"记忆整理完成 - "
            f"归档报告 {result['archived_reports']}份, "
            f"清理过期记录 {result['cleaned_records']}条"
        )
        
        print(f"📦 {result['summary']}")
        return result

    def _archive_old_reports(self) -> int:
        """归档30天前的报告文件"""
        count = 0
        cutoff = datetime.now() - timedelta(days=30)
        
        if not os.path.isdir(self.reports_dir):
            return 0

        for fname in os.listdir(self.reports_dir):
            filepath = os.path.join(self.reports_dir, fname)
            if os.path.isfile(filepath):
                mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                if mtime < cutoff:
                    shutil.move(filepath, os.path.join(self.archive_dir, fname))
                    count += 1
                    print(f"  📄 归档: {fname}")
        
        return count

    def _cleanup_database(self) -> int:
        """清理数据库中的过期策略信号记录"""
        total_cleaned = 0
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 清理30天前的策略信号
            cutoff_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            
            tables_to_clean = [
                ("strategy_signals", "date"),
                ("strategy_validation_results", "validation_date"),
            ]
            
            for table, date_col in tables_to_clean:
                try:
                    cursor.execute(
                        f"DELETE FROM {table} WHERE {date_col} < ?",
                        (cutoff_date,)
                    )
                    deleted = cursor.rowcount
                    total_cleaned += deleted
                    if deleted > 0:
                        print(f"  🗑️ 清理 {table}: {deleted}条")
                except Exception as e:
                    print(f"  ⚠️ 清理 {table} 失败: {e}")
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"  ❌ 数据库清理失败: {e}")
        
        return total_cleaned

    def get_memory_status(self) -> Dict[str, Any]:
        """获取记忆系统状态"""
        status = {
            "reports_count": 0,
            "archived_count": 0,
            "db_health": "unknown"
        }
        
        # 统计报告数量
        if os.path.isdir(self.reports_dir):
            status["reports_count"] = len([
                f for f in os.listdir(self.reports_dir) 
                if os.path.isfile(os.path.join(self.reports_dir, f))
            ])
        
        if os.path.isdir(self.archive_dir):
            status["archived_count"] = len([
                f for f in os.listdir(self.archive_dir) 
                if os.path.isfile(os.path.join(self.archive_dir, f))
            ])
        
        # 数据库健康检查
        if os.path.exists(self.db_path):
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM market_klines")
                kline_count = cursor.fetchone()[0]
                conn.close()
                status["db_health"] = f"ok ({kline_count}条K线)"
            except Exception as e:
                status["db_health"] = f"error: {e}"
        
        return status


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="记忆管理系统")
    parser.add_argument("action", choices=["consolidate", "status"], 
                       default="consolidate", nargs="?",
                       help="执行操作: consolidate(整理) / status(状态)")
    args = parser.parse_args()
    
    mm = MemoryManager()
    if args.action == "consolidate":
        result = mm.consolidate()
        print(f"\n✅ 记忆整理完成")
    elif args.action == "status":
        status = mm.get_memory_status()
        print(f"📊 记忆系统状态:")
        print(f"   报告数量: {status['reports_count']}")
        print(f"   已归档: {status['archived_count']}")
        print(f"   数据库: {status['db_health']}")
