#!/usr/bin/env python3
"""
持仓同步脚本 — 向阳投资大脑

#归属：小马 🐴
#为什么不能删：持仓变动自动同步核心脚本，无其他版本，是持仓管理的基础工具
#路径：scripts/data/sync_position_to_symbols.py
#团队规范：修改前请通知小马确认

职责：
1. 检测持仓变动（新增/删除）
2. 自动同步到symbols.json
3. 自动生成stop_loss_config.json
4. 记录同步日志

使用方法：
    python3 scripts/data/sync_position_to_symbols.py              # 检查并同步
    python3 scripts/data/sync_position_to_symbols.py --dry-run    # 仅检查，不修改

定时任务：
    0 * * * * python3 scripts/data/sync_position_to_symbols.py  # 每小时检查一次
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path

# 脚本位于 skills/xy-inv-market-data/scripts/，SKILL_DIR 指向 xy-inv-market-data/
# 注：原代码 parent.parent.parent 指向 skills/，拆分后需改为 parent.parent
SKILL_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(SKILL_DIR))

# 配置
SYMBOLS_PATH = SKILL_DIR / "config/shared/symbols.json"
# unified_config.json 不在 xy-inv-market-data/，跨子技能指向 xy-inv-tools/data/shared/
UNIFIED_CONFIG_PATH = SKILL_DIR.parent / "xy-inv-tools/data/shared/unified_config.json"
STOP_LOSS_PATH = SKILL_DIR / "data/openclaw/stop_loss_config.json"
# 修改原因：PROJ-007规范，logs/必须放在skill目录内，禁止写到xy-investment-brain根目录
# 问题现象：SKILL_DIR在cron从根目录运行时指向skills/xy-inv-market-data/，相对路径logs/会写到根目录logs/
# 解决方案：显式用SKILL_DIR/logs/openclaw/position_sync.log，skill目录内的logs遵循角色隔离
# 修改时间：2026-06-19
# 修改人：[xl]小龙
SYNC_LOG_PATH = SKILL_DIR / "logs" / "openclaw" / "position_sync.log"


class PositionSynchronizer:
    def __init__(self, dry_run=False):
        self.dry_run = dry_run
        self.symbols = self._load_symbols()
        self.positions = self._load_positions()
        self.sync_log = []
        
    def _load_symbols(self):
        """加载symbols.json"""
        with open(SYMBOLS_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _load_positions(self):
        """加载持仓配置"""
        with open(UNIFIED_CONFIG_PATH, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        positions = []
        categories = config.get('portfolio', {}).get('portfolio', [])
        for cat in categories:
            for h in cat.get('holdings', []):
                positions.append({
                    'symbol': h.get('symbol'),
                    'code': h.get('code'),
                    'type': cat.get('category'),
                    'cost_price': h.get('cost_price'),
                    'layer': h.get('layer'),
                    'allocation': h.get('allocation')
                })
        return positions
    
    def _log(self, message):
        """记录日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] {message}"
        self.sync_log.append(log_entry)
        print(message)
    
    def check_and_sync(self):
        """检查并同步持仓到symbols.json"""
        self._log("=" * 60)
        self._log("🔄 持仓同步检查")
        self._log("=" * 60)
        
        # 统计
        added = []
        existing = []
        
        # 检查每个持仓是否在symbols.json中
        for p in self.positions:
            symbol_name = p['symbol']
            code = p['code']
            
            # 解析代码
            code_raw = code.replace('.SZ', '').replace('.SH', '').replace('.HK', '').replace('.US', '')
            market = code[-2:].upper()
            
            # 判断类型
            if market in ['SZ', 'SH']:
                stype = 'etf' if 'ETF' in symbol_name else 'stock'
            elif market == 'HK':
                stype = 'hk_stock'
            else:
                stype = 'us'
            
            # 检查是否在symbols中
            if symbol_name in self.symbols:
                existing.append(symbol_name)
            else:
                # 新增标的
                added.append(symbol_name)
                self._log(f"➕ 新增持仓: {symbol_name} ({code})")
                
                if not self.dry_run:
                    # 添加到symbols.json
                    symbol_data = {'type': stype, 'code': code_raw, 'market': market.lower()}
                    self.symbols[symbol_name] = symbol_data
                    self._log(f"   已添加: {symbol_name} -> {symbol_data}")
        
        # 保存symbols.json
        if added and not self.dry_run:
            with open(SYMBOLS_PATH, 'w', encoding='utf-8') as f:
                json.dump(self.symbols, f, ensure_ascii=False, indent=2)
            self._log(f"\n✅ symbols.json已更新: +{len(added)}只")
        elif added and self.dry_run:
            self._log(f"\n⚠️ [DRY-RUN] 将新增 {len(added)} 只到symbols.json")
        
        # 汇总
        self._log(f"\n📊 同步结果:")
        self._log(f"   已存在: {len(existing)} 只")
        self._log(f"   新增: {len(added)} 只")
        self._log(f"   symbols.json总数: {len(self.symbols)} 只")
        
        return added, existing
    
    def generate_stop_loss_config(self):
        """自动生成stop_loss_config.json"""
        self._log("\n" + "=" * 60)
        self._log("🔧 止损配置生成")
        self._log("=" * 60)
        
        # 加载现有止损配置
        existing_config = []
        if STOP_LOSS_PATH.exists():
            with open(STOP_LOSS_PATH, 'r', encoding='utf-8') as f:
                existing_config = json.load(f)
        
        # 建立现有配置映射
        existing_map = {item.get('code', item.get('symbol', '')): item for item in existing_config}
        
        # 生成新配置
        new_config = []
        for p in self.positions:
            code = p['code']
            cost = p['cost_price']
            layer = p['layer']
            
            # 从现有配置继承止损设置，或使用默认值
            if code in existing_map:
                item = existing_map[code]
            else:
                # 根据层级设置默认止损线
                if layer == 'long_term':
                    stop_loss_pct = 0.15  # 长线15%
                elif layer == 'band':
                    stop_loss_pct = 0.10  # 波段10%
                else:  # short_term
                    stop_loss_pct = 0.08  # 短线8%
                
                item = {
                    'symbol': p['symbol'],
                    'code': code,
                    'name': p['symbol'],
                    'cost_price': cost,
                    'stop_loss_pct': stop_loss_pct,
                    'stop_loss_price': round(cost * (1 - stop_loss_pct), 4),
                    'stop_loss_reason': f'{layer}持仓，默认{int(stop_loss_pct*100)}%止损线',
                    'risk_level': '中风险' if layer == 'long_term' else '高风险',
                    'action': '监控止损'
                }
                self._log(f"➕ 新增止损配置: {p['symbol']} ({code}), 止损线{int(item['stop_loss_pct']*100)}%")
            
            new_config.append(item)
        
        # 保存
        if not self.dry_run:
            with open(STOP_LOSS_PATH, 'w', encoding='utf-8') as f:
                json.dump(new_config, f, ensure_ascii=False, indent=2)
            self._log(f"\n✅ stop_loss_config.json已生成: {len(new_config)} 只")
        else:
            self._log(f"\n⚠️ [DRY-RUN] 将生成 {len(new_config)} 只止损配置")
        
        return new_config
    
    def save_sync_log(self):
        """保存同步日志"""
        if not self.sync_log:
            return
        
        SYNC_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        
        with open(SYNC_LOG_PATH, 'a', encoding='utf-8') as f:
            f.write('\n'.join(self.sync_log) + '\n')
        
        print(f"\n📄 同步日志已保存: {SYNC_LOG_PATH}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description='持仓同步脚本')
    parser.add_argument('--dry-run', action='store_true', help='仅检查，不修改文件')
    args = parser.parse_args()
    
    sync = PositionSynchronizer(dry_run=args.dry_run)
    
    try:
        # 同步到symbols.json
        sync.check_and_sync()
        
        # 生成止损配置
        sync.generate_stop_loss_config()
        
        # 保存日志
        sync.save_sync_log()
        
    except Exception as e:
        print(f"❌ 同步失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
