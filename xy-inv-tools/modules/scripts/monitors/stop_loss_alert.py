#!/usr/bin/env python3
"""
止损提醒推送脚本
检查止损状态并推送到QQ
加强版：异常捕捉 + 详细日志记录
"""

import os
import sys
import json
import logging
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 设置日志（子技能规范路径）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
LOG_DIR = os.path.join(SKILL_DIR, "logs", "openclaw")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "stop_loss_alert.log")

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

from skills.xy_inv_compliance.modules.risk.stop_loss_monitor import (
    load_stop_loss_config,
    check_stop_loss,
    format_alert_message
)


def check_and_alert():
    """检查止损并返回提醒消息"""
    logger.info("=" * 60)
    logger.info("开始止损自动监控")
    logger.info("=" * 60)
    
    start_time = datetime.now()
    
    print("=" * 60)
    print("🛡️ 止损自动监控")
    print("=" * 60)
    
    try:
        # 加载配置
        logger.info("加载止损配置...")
        try:
            config_list = load_stop_loss_config()
            logger.info(f"监控标的: {len(config_list)} 只")
            print(f"\n监控标的: {len(config_list)} 只")
        except Exception as e:
            logger.error(f"加载止损配置失败: {e}")
            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
            return None
        
        # 检查每只标的
        logger.info("开始检查每只标的...")
        alerts = []
        success_count = 0
        failure_count = 0
        
        for config in config_list:
            symbol = config['symbol']
            logger.info(f"检查 {symbol}...")
            print(f"\n⏳ 检查 {symbol}...", end=" ")
            
            try:
                result = check_stop_loss(config)
                if result:
                    logger.warning(f"{symbol} 触及止损 ({result['loss_pct']*100:.2f}%)")
                    print(f"🔴 触及止损 ({result['loss_pct']*100:.2f}%)")
                    alerts.append(result)
                else:
                    # 获取当前价格并计算盈亏
                    from skills.xy_inv_compliance.modules.risk.stop_loss_monitor import get_current_price
                    current = get_current_price(symbol)
                    if current:
                        pnl = (current - config['buy_price']) / config['buy_price'] * 100
                        if pnl >= 0:
                            logger.info(f"{symbol} 正常 (盈利{pnl:.2f}%)")
                            print(f"✅ 正常 (盈利{pnl:.2f}%)")
                        else:
                            logger.info(f"{symbol} 正常 (亏损{abs(pnl):.2f}%)")
                            print(f"✅ 正常 (亏损{abs(pnl):.2f}%)")
                    else:
                        logger.warning(f"{symbol} 无法获取价格")
                        print(f"⚠️ 无法获取价格")
                
                success_count += 1
            
            except Exception as e:
                logger.error(f"检查 {symbol} 失败: {e}")
                print(f"❌ 检查失败")
                failure_count += 1
        
        logger.info(f"标的检查完成：成功 {success_count} 只，失败 {failure_count} 只")
        
        # 返回提醒消息
        elapsed_time = (datetime.now() - start_time).total_seconds()
        
        if alerts:
            logger.warning(f"发现 {len(alerts)} 只触及止损")
            print(f"\n{'='*60}")
            print(f"🚨 发现 {len(alerts)} 只触及止损")
            print("=" * 60)
            
            message = format_alert_message(alerts)
            
            logger.info(f"止损监控完成，总耗时: {elapsed_time:.2f}秒")
            logger.info("=" * 60)
            
            return message
        else:
            logger.info("所有标的正常，未触及止损线")
            print(f"\n{'='*60}")
            print("✅ 所有标的正常，未触及止损线")
            print("=" * 60)
            
            logger.info(f"止损监控完成，总耗时: {elapsed_time:.2f}秒")
            logger.info("=" * 60)
            
            return None
    
    except Exception as e:
        elapsed_time = (datetime.now() - start_time).total_seconds()
        logger.error(f"止损监控失败，总耗时: {elapsed_time:.2f}秒")
        logger.error(f"错误类型: {type(e).__name__}")
        logger.error(f"错误信息: {e}")
        import traceback
        logger.error("详细堆栈信息:")
        for line in traceback.format_exc().split('\n'):
            logger.error(line)
        return None


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("止损提醒推送脚本启动")
    logger.info("=" * 60)
    
    try:
        message = check_and_alert()
        
        if message:
            # 写入临时文件，供OpenClaw读取并推送
            logger.info("写入推送队列...")
            try:
                # 修改原因：ISSUE-036 v2推送规范——push_queue在data/[角色]/_push/queue/
                # 修改时间：2026-06-18 14:30 / 修改人：[xl]小龙
                # 复发修复：2026-07-01——project_root/push_queue在skills/下不存在，改为skill_dir/data/openclaw/_push/queue/
                skill_dir = SKILL_DIR
                queue_dir = os.path.join(skill_dir, "data", "openclaw", "_push", "queue")
                os.makedirs(queue_dir, exist_ok=True)
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"stop_loss_{timestamp}.txt"
                filepath = os.path.join(queue_dir, filename)
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(message)
                
                logger.info(f"止损提醒已写入: {filename}")
                print(f"\n✅ 止损提醒已写入: {filename}")
                print(f"📝 将通过OpenClaw推送到QQ")
                
                # 输出消息内容（供OpenClaw读取）
                print("\n" + "=" * 60)
                print("MESSAGE_START")
                print(message)
                print("MESSAGE_END")
                print("=" * 60)
            except Exception as e:
                logger.error(f"写入推送队列失败: {e}")
                import traceback
                logger.error("详细堆栈信息:")
                for line in traceback.format_exc().split('\n'):
                    logger.error(line)
        
        logger.info("=" * 60)
        logger.info("止损提醒推送脚本完成")
        logger.info("=" * 60)
        
        return 0
    
    except Exception as e:
        logger.error(f"止损提醒推送脚本失败: {type(e).__name__}: {e}")
        import traceback
        logger.error("详细堆栈信息:")
        for line in traceback.format_exc().split('\n'):
            logger.error(line)
        return 1


if __name__ == "__main__":
    exit(main())
