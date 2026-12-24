#!/usr/bin/env python3
"""
投资日志系统
记录每笔交易的时间、价格、理由、截图
支持回查和统计分析
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional

LOG_DIR = os.path.expanduser("~/xy-investment-brain/logs/trades")
os.makedirs(LOG_DIR, exist_ok=True)


class InvestmentLog:
    """投资日志类"""
    
    def __init__(self):
        self.log_file = os.path.join(LOG_DIR, f"trades_{datetime.now().strftime('%Y')}.json")
        self.trades = self._load_trades()
    
    def _load_trades(self) -> List[Dict]:
        """加载历史交易记录"""
        if os.path.exists(self.log_file):
            with open(self.log_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def _save_trades(self):
        """保存交易记录"""
        with open(self.log_file, 'w', encoding='utf-8') as f:
            json.dump(self.trades, f, ensure_ascii=False, indent=2)
    
    def add_trade(self, symbol: str, action: str, price: float, 
                  volume: int, reason: str, tags: List[str] = None) -> Dict:
        """
        添加交易记录
        
        Args:
            symbol: 标的名称
            action: buy/sell
            price: 成交价格
            volume: 成交数量
            reason: 交易理由
            tags: 标签列表
        """
        trade = {
            "id": f"T{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "timestamp": datetime.now().isoformat(),
            "date": datetime.now().strftime('%Y-%m-%d'),
            "symbol": symbol,
            "action": action,
            "price": round(price, 3),
            "volume": volume,
            "amount": round(price * volume, 2),
            "reason": reason,
            "tags": tags or [],
            "screenshot": None,  # 截图路径
            "market": self._get_market(symbol),
        }
        
        self.trades.append(trade)
        self._save_trades()
        
        print(f"✅ 记录交易: {symbol} {action} ¥{price} × {volume}")
        return trade
    
    def _get_market(self, symbol: str) -> str:
        """判断市场"""
        if 'ETF' in symbol or symbol in ['A500ETF南方', '科创50ETF']:
            return 'A股'
        elif symbol in ['腾讯控股', '盈富基金', '安硕恒生科技', 'ASMPT', 
                       '创科实业', '中通快递', '紫金矿业', '华新水泥', 
                       '英矽智能', '华润置地']:
            return '港股'
        elif symbol in ['VOO标普500', 'SCHD高股息', 'KWEB', 'CWEB',
                       'VTV', 'VEA', 'VWO', 'XLK', 'XLV']:
            return '美股'
        return 'A股'
    
    def get_trades(self, symbol: str = None, start_date: str = None, 
                   end_date: str = None, action: str = None) -> List[Dict]:
        """
        查询交易记录
        
        Args:
            symbol: 标的筛选
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            action: buy/sell筛选
        """
        result = self.trades
        
        if symbol:
            result = [t for t in result if t['symbol'] == symbol]
        
        if start_date:
            result = [t for t in result if t['date'] >= start_date]
        
        if end_date:
            result = [t for t in result if t['date'] <= end_date]
        
        if action:
            result = [t for t in result if t['action'] == action]
        
        return result
    
    def get_summary(self, symbol: str = None) -> Dict:
        """获取交易统计摘要"""
        trades = self.get_trades(symbol=symbol)
        
        if not trades:
            return {"total_trades": 0}
        
        buys = [t for t in trades if t['action'] == 'buy']
        sells = [t for t in trades if t['action'] == 'sell']
        
        total_buy = sum(t['amount'] for t in buys)
        total_sell = sum(t['amount'] for t in sells)
        
        return {
            "total_trades": len(trades),
            "buy_count": len(buys),
            "sell_count": len(sells),
            "total_buy": round(total_buy, 2),
            "total_sell": round(total_sell, 2),
            "net_amount": round(total_sell - total_buy, 2),
            "symbols": list(set(t['symbol'] for t in trades)),
        }
    
    def export_report(self, start_date: str = None, end_date: str = None) -> str:
        """导出交易报告"""
        trades = self.get_trades(start_date=start_date, end_date=end_date)
        
        lines = []
        lines.append("=" * 60)
        lines.append("📊 投资交易报告")
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        lines.append("=" * 60)
        lines.append("")
        
        if start_date or end_date:
            lines.append(f"时间范围: {start_date or '最早'} 至 {end_date or '最新'}")
            lines.append("")
        
        # 统计摘要
        summary = self.get_summary()
        lines.append(f"【交易统计】")
        lines.append(f"  总交易次数: {summary['total_trades']}")
        lines.append(f"  买入次数: {summary['buy_count']}")
        lines.append(f"  卖出次数: {summary['sell_count']}")
        lines.append(f"  总买入金额: ¥{summary.get('total_buy', 0):,.2f}")
        lines.append(f"  总卖出金额: ¥{summary.get('total_sell', 0):,.2f}")
        lines.append(f"  净现金流: ¥{summary.get('net_amount', 0):,.2f}")
        lines.append("")
        
        # 交易明细
        if trades:
            lines.append(f"【交易明细】({len(trades)}条)")
            lines.append("-" * 60)
            
            for t in trades:
                emoji = "🟢" if t['action'] == 'buy' else "🔴"
                lines.append(f"{emoji} {t['date']} | {t['symbol']}")
                lines.append(f"   操作: {t['action'].upper()} | 价格: ¥{t['price']} | 数量: {t['volume']}")
                lines.append(f"   金额: ¥{t['amount']:,.2f}")
                lines.append(f"   理由: {t['reason'][:50]}...")
                if t['tags']:
                    lines.append(f"   标签: {', '.join(t['tags'])}")
                lines.append("")
        
        lines.append("=" * 60)
        
        report = "\n".join(lines)
        
        # 保存报告
        report_file = os.path.join(LOG_DIR, f"report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt")
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        return report


# CLI接口
if __name__ == "__main__":
    import sys
    
    log = InvestmentLog()
    
    if len(sys.argv) < 2:
        print("投资日志系统")
        print("\n用法:")
        print("  python investment_log.py add <标的> <buy|sell> <价格> <数量> '<理由>' [标签1,标签2]")
        print("  python investment_log.py list [标的]")
        print("  python investment_log.py summary [标的]")
        print("  python investment_log.py export [开始日期] [结束日期]")
        print("\n示例:")
        print("  python investment_log.py add 腾讯控股 buy 400.0 100 '突破平台，放量上涨' 趋势,突破")
        sys.exit(0)
    
    command = sys.argv[1]
    
    if command == "add" and len(sys.argv) >= 7:
        symbol = sys.argv[2]
        action = sys.argv[3]
        price = float(sys.argv[4])
        volume = int(sys.argv[5])
        reason = sys.argv[6]
        tags = sys.argv[7].split(',') if len(sys.argv) > 7 else []
        
        log.add_trade(symbol, action, price, volume, reason, tags)
    
    elif command == "list":
        symbol = sys.argv[2] if len(sys.argv) > 2 else None
        trades = log.get_trades(symbol=symbol)
        
        print(f"\n{'='*60}")
        print(f"📋 交易记录 ({len(trades)}条)")
        print("="*60)
        
        for t in trades[-20:]:  # 显示最近20条
            emoji = "🟢" if t['action'] == 'buy' else "🔴"
            print(f"\n{emoji} {t['date']} {t['symbol']}")
            print(f"   {t['action'].upper()} ¥{t['price']} × {t['volume']} = ¥{t['amount']:,.2f}")
            print(f"   理由: {t['reason'][:40]}")
    
    elif command == "summary":
        symbol = sys.argv[2] if len(sys.argv) > 2 else None
        summary = log.get_summary(symbol)
        
        print(f"\n{'='*60}")
        print("📊 交易统计")
        print("="*60)
        for key, value in summary.items():
            print(f"  {key}: {value}")
    
    elif command == "export":
        start = sys.argv[2] if len(sys.argv) > 2 else None
        end = sys.argv[3] if len(sys.argv) > 3 else None
        
        report = log.export_report(start, end)
        print(report)
        print(f"\n✅ 报告已保存")
    
    else:
        print(f"未知命令: {command}")
