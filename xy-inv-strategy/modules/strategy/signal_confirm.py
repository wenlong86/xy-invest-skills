#!/usr/bin/env python3
"""
交易信号确认系统
策略信号生成后，人工确认才推送，减少噪音
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional

class SignalConfirmation:
    """信号确认系统"""
    
    def __init__(self, queue_dir: str = None):
        """
        初始化信号确认系统
        
        Args:
            queue_dir: 信号队列目录，默认为环境变量QUEUE_DIR或~/xy-investment-brain/signal_queue
        """
        # 优先使用参数，其次环境变量，最后默认路径
        if queue_dir is not None:
            self.queue_dir = queue_dir
        else:
            self.queue_dir = os.environ.get('QUEUE_DIR', os.path.expanduser("~/xy-investment-brain/signal_queue"))
        
        os.makedirs(self.queue_dir, exist_ok=True)
        
        self.pending_file = os.path.join(self.queue_dir, "pending_signals.json")
        self.confirmed_file = os.path.join(self.queue_dir, "confirmed_signals.json")
        self.rejected_file = os.path.join(self.queue_dir, "rejected_signals.json")
        
        self.pending = self._load_signals(self.pending_file)
        self.confirmed = self._load_signals(self.confirmed_file)
        self.rejected = self._load_signals(self.rejected_file)
    
    def _load_signals(self, filepath: str) -> List[Dict]:
        """加载信号"""
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                return json.load(f)
        return []
    
    def _save_signals(self, filepath: str, signals: List[Dict]):
        """保存信号"""
        with open(filepath, 'w') as f:
            json.dump(signals, f, ensure_ascii=False, indent=2)
    
    def add_signal(self, symbol: str, strategy: str, action: str, 
                   reason: str, confidence: int = 50) -> str:
        """
        添加待确认信号
        
        Args:
            symbol: 标的
            strategy: 策略类型
            action: buy/sell
            reason: 信号理由
            confidence: 置信度(0-100)
        """
        signal_id = f"SIG{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        signal = {
            "id": signal_id,
            "timestamp": datetime.now().isoformat(),
            "date": datetime.now().strftime("%Y-%m-%d"),
            "symbol": symbol,
            "strategy": strategy,
            "action": action,
            "reason": reason,
            "confidence": confidence,
            "status": "pending"
        }
        
        self.pending.append(signal)
        self._save_signals(self.pending_file, self.pending)
        
        print(f"⏳ 信号已生成待确认: {symbol} {action} ({strategy})")
        print(f"   信号ID: {signal_id}")
        print(f"   置信度: {confidence}%")
        
        return signal_id
    
    def confirm_signal(self, signal_id: str) -> Optional[Dict]:
        """确认信号"""
        for signal in self.pending:
            if signal['id'] == signal_id:
                signal['status'] = 'confirmed'
                signal['confirm_time'] = datetime.now().isoformat()
                
                self.confirmed.append(signal)
                self.pending = [s for s in self.pending if s['id'] != signal_id]
                
                self._save_signals(self.pending_file, self.pending)
                self._save_signals(self.confirmed_file, self.confirmed)
                
                print(f"✅ 信号已确认: {signal['symbol']} {signal['action']}")
                return signal
        
        print(f"❌ 未找到信号: {signal_id}")
        return None
    
    def reject_signal(self, signal_id: str, reason: str = "") -> bool:
        """拒绝信号"""
        for signal in self.pending:
            if signal['id'] == signal_id:
                signal['status'] = 'rejected'
                signal['reject_time'] = datetime.now().isoformat()
                signal['reject_reason'] = reason
                
                self.rejected.append(signal)
                self.pending = [s for s in self.pending if s['id'] != signal_id]
                
                self._save_signals(self.pending_file, self.pending)
                self._save_signals(self.rejected_file, self.rejected)
                
                print(f"❌ 信号已拒绝: {signal['symbol']} {signal['action']}")
                if reason:
                    print(f"   原因: {reason}")
                return True
        
        print(f"❌ 未找到信号: {signal_id}")
        return False
    
    def list_pending(self) -> List[Dict]:
        """列出待确认信号"""
        return self.pending
    
    def list_confirmed(self, date: str = None) -> List[Dict]:
        """列出已确认信号"""
        if date:
            return [s for s in self.confirmed if s['date'] == date]
        return self.confirmed
    
    def generate_pending_report(self) -> str:
        """生成待确认信号报告"""
        if not self.pending:
            return "✅ 暂无待确认信号"
        
        lines = []
        lines.append("=" * 60)
        lines.append("⏳ 待确认交易信号")
        lines.append(f"更新时间: {datetime.now().strftime('%H:%M')}")
        lines.append("=" * 60)
        lines.append("")
        
        for signal in self.pending:
            emoji = "🟢" if signal['action'] == 'buy' else "🔴"
            lines.append(f"{emoji} 信号ID: {signal['id']}")
            lines.append(f"   标的: {signal['symbol']}")
            lines.append(f"   操作: {signal['action'].upper()}")
            lines.append(f"   策略: {signal['strategy']}")
            lines.append(f"   置信度: {signal['confidence']}%")
            lines.append(f"   理由: {signal['reason']}")
            lines.append(f"   时间: {signal['timestamp'][:16]}")
            lines.append("")
            lines.append(f"   💡 确认命令: python signal_confirm.py confirm {signal['id']}")
            lines.append(f"   💡 拒绝命令: python signal_confirm.py reject {signal['id']} '原因'")
            lines.append("")
        
        lines.append("=" * 60)
        return "\n".join(lines)
    
    def get_stats(self) -> Dict:
        """获取统计"""
        return {
            "pending": len(self.pending),
            "confirmed_today": len([s for s in self.confirmed if s['date'] == datetime.now().strftime('%Y-%m-%d')]),
            "total_confirmed": len(self.confirmed),
            "total_rejected": len(self.rejected)
        }


if __name__ == "__main__":
    import sys
    
    sc = SignalConfirmation()
    
    if len(sys.argv) < 2:
        print("交易信号确认系统")
        print("\n用法:")
        print("  python signal_confirm.py list                    # 列出待确认")
        print("  python signal_confirm.py add <标的> <策略> <操作> '<理由>' [置信度]")
        print("  python signal_confirm.py confirm <信号ID>        # 确认信号")
        print("  python signal_confirm.py reject <信号ID> '<原因>' # 拒绝信号")
        print("  python signal_confirm.py stats                   # 统计信息")
        print("\n示例:")
        print("  python signal_confirm.py add 腾讯控股 trend buy 'MA20金叉' 75")
        print("  python signal_confirm.py confirm SIG20250428120001")
        sys.exit(0)
    
    command = sys.argv[1]
    
    if command == "list":
        print(sc.generate_pending_report())
    
    elif command == "stats":
        stats = sc.get_stats()
        print("=" * 40)
        print("📊 信号统计")
        print("=" * 40)
        for key, value in stats.items():
            print(f"  {key}: {value}")
    
    elif command == "add" and len(sys.argv) >= 6:
        symbol = sys.argv[2]
        strategy = sys.argv[3]
        action = sys.argv[4]
        reason = sys.argv[5]
        confidence = int(sys.argv[6]) if len(sys.argv) > 6 else 50
        sc.add_signal(symbol, strategy, action, reason, confidence)
    
    elif command == "confirm" and len(sys.argv) >= 3:
        signal_id = sys.argv[2]
        sc.confirm_signal(signal_id)
    
    elif command == "reject" and len(sys.argv) >= 3:
        signal_id = sys.argv[2]
        reason = sys.argv[3] if len(sys.argv) > 3 else ""
        sc.reject_signal(signal_id, reason)
    
    else:
        print(f"未知命令: {command}")
