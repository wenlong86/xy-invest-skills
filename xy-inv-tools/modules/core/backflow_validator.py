#!/usr/bin/env python3
"""
小龙→小马 数据回流校验器 - 回流什么字段/格式，此处说了算
按SOP分工：小龙负责写格式正确的数据；校验不通过就报警告给小马看
"""

import os
import re
import json
import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from skills.xy_inv_tools.modules.core.platform_detector import get_nickname, is_openclaw

SKILL_DIR = Path(__file__).parent.parent.parent
BACKFLOW_DIR = SKILL_DIR / "data" / "backflow"

# 回流数据JSON Schema V1
BACKFLOW_SCHEMA_V1 = {
    "type": "object",
    "required": ["date", "pnl", "signals", "risk_control", "errors"],
    "properties": {
        "date": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
        "pnl": {
            "type": "object",
            "properties": {
                "total": {"type": ["number", "null"]},
                "rate": {"type": ["string", "null"]},
                "currency": {"type": "string", "default": "CNY"}
            }
        },
        "signals": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["symbol", "time", "type"],
                "properties": {
                    "symbol": {"type": "string"},
                    "name": {"type": "string"},
                    "time": {"type": "string"},
                    "type": {"type": "string", "enum": ["buy", "sell", "hold", "stop_loss", "take_profit"]},
                    "price": {"type": ["number", "null"]},
                    "volume": {"type": ["number", "null"]},
                    "matched_rule_version": {"type": ["string", "null"]}
                }
            }
        },
        "risk_control": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["symbol", "type", "triggered"],
                "properties": {
                    "symbol": {"type": "string"},
                    "type": {"type": "string"},
                    "triggered": {"type": "boolean"},
                    "trigger_time": {"type": ["string", "null"]},
                    "rule_source": {"type": ["string", "null"]}
                }
            }
        },
        "errors": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["time", "level", "message"],
                "properties": {
                    "time": {"type": "string"},
                    "level": {"type": "string", "enum": ["debug", "info", "warn", "error", "fatal"]},
                    "message": {"type": "string"},
                    "component": {"type": ["string", "null"]}
                }
            }
        },
        "strategy_version_loaded": {"type": ["string", "null"], "description": "小龙实际加载执行的策略版本号"},
        "market_summary": {"type": "object"}
    }
}


class BackflowValidator:
    """数据回流校验器"""

    def __init__(self, backflow_dir: str = None):
        self.backflow_dir = Path(backflow_dir) if backflow_dir else BACKFLOW_DIR
        self.backflow_dir.mkdir(parents=True, exist_ok=True)

    def validate(self, data: Dict) -> Tuple[bool, List[str]]:
        """
        校验回流数据
        返回：(是否通过, 错误信息列表)
        """
        errors = []

        # 1. 必填字段检查
        schema = BACKFLOW_SCHEMA_V1
        for req_field in schema.get("required", []):
            if req_field not in data:
                errors.append(f"缺少必填字段: {req_field}")

        # 2. 日期格式校验
        if "date" in data:
            date_str = data["date"]
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(date_str)):
                errors.append(f"日期格式错误: {date_str} (要求: YYYY-MM-DD)")

        # 3. signals数组校验
        if "signals" in data and isinstance(data["signals"], list):
            for i, sig in enumerate(data["signals"]):
                if isinstance(sig, dict):
                    for k in ["symbol", "time", "type"]:
                        if k not in sig:
                            errors.append(f"signal[{i}] 缺少必填项: {k}")
                    if "type" in sig and sig["type"] not in ["buy", "sell", "hold", "stop_loss", "take_profit"]:
                        errors.append(f"signal[{i}] type枚举错误: {sig['type']}")

        # 4. risk_control数组校验
        if "risk_control" in data and isinstance(data["risk_control"], list):
            for i, rc in enumerate(data["risk_control"]):
                if isinstance(rc, dict):
                    for k in ["symbol", "type", "triggered"]:
                        if k not in rc:
                            errors.append(f"risk_control[{i}] 缺少必填项: {k}")

        is_valid = len(errors) == 0
        return is_valid, errors

    def write_today(self, data: Dict, validate: bool = True) -> str:
        """
        小龙写当日回流数据的标准接口
        - validate=True 会在校验不通过时报Warning
        """
        today = datetime.date.today().strftime("%Y-%m-%d")
        data["date"] = data.get("date", today)
        target_file = self.backflow_dir / f"backflow_{data['date']}.json"

        if validate and is_openclaw():
            is_ok, errs = self.validate(data)
            if not is_ok:
                print(f"⚠️  [{get_nickname()}] 回流数据有{len(errs)}个校验警告:")
                for e in errs[:5]:
                    print(f"   - {e}")
                if len(errs) > 5:
                    print(f"   ... 还有{len(errs)-5}个")

        with open(target_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        print(f"💾 [{get_nickname()}] 回流数据已写入: {target_file.name}")
        return str(target_file)

    def read_date(self, date_str: str = None) -> Optional[Dict]:
        """读指定日期的回流数据"""
        if not date_str:
            date_str = datetime.date.today().strftime("%Y-%m-%d")
        target_file = self.backflow_dir / f"backflow_{date_str}.json"
        if target_file.exists():
            with open(target_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def list_available(self) -> List[str]:
        """列出所有可回流数据日期"""
        dates = []
        for f in self.backflow_dir.glob("backflow_*.json"):
            m = re.match(r"backflow_(\d{4}-\d{2}-\d{2})\.json", f.name)
            if m:
                dates.append(m.group(1))
        return sorted(dates, reverse=True)

    def generate_sample(self) -> Dict:
        """生成样例回流数据结构"""
        return {
            "date": datetime.date.today().strftime("%Y-%m-%d"),
            "pnl": {"total": 1234.56, "rate": "+1.23%", "currency": "CNY"},
            "signals": [
                {"symbol": "510300", "name": "沪深300ETF", "time": "09:35:12",
                 "type": "buy", "price": 4.32, "matched_rule_version": "v1.0-stable"}
            ],
            "risk_control": [
                {"symbol": "510300", "type": "position_limit_check", "triggered": False}
            ],
            "errors": [],
            "strategy_version_loaded": "v1.0-stable",
            "market_summary": {"hs300": "+0.88%", "day_sentiment": "bullish"}
        }


if __name__ == "__main__":
    print("=" * 60)
    print(f"🏭 回流数据校验器 - SOP分工自检")
    print("=" * 60)

    validator = BackflowValidator()
    print(f"\n📋 可用的历史回流数据: {validator.list_available()}")

    sample = validator.generate_sample()
    is_ok, errs = validator.validate(sample)
    print(f"\n✅ 样例数据校验: 通过={is_ok}, 错误数={len(errs)}")

    if len(errs) > 0:
        for e in errs:
            print(f"   ❌ {e}")

    print(f"\n📥 小龙写接口校验测试:")
    if is_openclaw():
        path = validator.write_today(sample, validate=True)
    else:
        print(f"   (当前不是小龙，跳过敏感写操作)")

    print("\n" + "=" * 60)
    print(f"JSON Schema强制字段: date, pnl, signals, risk_control, errors")
    print("=" * 60)
