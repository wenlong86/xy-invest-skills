#!/usr/bin/env python3
"""
向阳投资大脑 — 影子账户持久化管理器

功能：确保持仓数据正确保存到数据库
"""

import os
import sys
import sqlite3
from datetime import datetime

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def ensure_positions_persisted():
    """
    确保shadow_positions表中的数据是最新的
    
    从shadow_transactions表重建持仓数据
    """
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'skills', 'xy-inv-market-data', 'data', 'hermes', 'investment_brain.db')
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 获取所有交易记录
        cursor.execute("""
            SELECT symbol, action, quantity, price
            FROM shadow_transactions
            ORDER BY id
        """)
        
        transactions = cursor.fetchall()
        
        # 计算持仓
        positions = {}
        
        for symbol, action, quantity, price in transactions:
            if symbol not in positions:
                positions[symbol] = {'quantity': 0, 'total_cost': 0}
            
            if action == 'buy':
                positions[symbol]['quantity'] += quantity
                positions[symbol]['total_cost'] += quantity * price
            elif action == 'sell':
                positions[symbol]['quantity'] -= quantity
                positions[symbol]['total_cost'] -= quantity * price
        
        # 清空shadow_positions表
        cursor.execute("DELETE FROM shadow_positions")
        
        # 插入新的持仓数据
        for symbol, data in positions.items():
            if data['quantity'] > 0:
                avg_cost = data['total_cost'] / data['quantity']
                
                cursor.execute("""
                    INSERT INTO shadow_positions (symbol, quantity, avg_cost, updated_at)
                    VALUES (?, ?, ?, ?)
                """, (symbol, data['quantity'], avg_cost, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        
        print(f"✅ 已更新 {len(positions)} 只持仓数据到shadow_positions表")
        
        return True
    
    except Exception as e:
        print(f"❌ 更新持仓数据失败: {e}")
        return False


def main():
    """测试持仓持久化"""
    print("🧪 持仓持久化测试\n")
    
    ensure_positions_persisted()


if __name__ == '__main__':
    main()
