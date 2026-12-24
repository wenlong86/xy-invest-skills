#!/usr/bin/env python3
"""
批量生成标的画像
用法: python batch_profile_generator.py [标的类型]
  标的类型: stock(默认) / etf / tencent / all
"""
import sys
import os
import json
import sqlite3
from datetime import datetime

# 路径
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
PROJECT_ROOT = os.path.abspath(os.path.join(SKILL_DIR, "..", ".."))
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, SKILL_DIR)

DATA_DIR = os.path.join(SKILL_DIR, "data", "hermes")
ANALYSIS_DB = os.path.join(DATA_DIR, "analysis.db")
SYMBOLS_FILE = os.path.join(PROJECT_ROOT, "skills", "xy-inv-market-data", "config", "shared", "symbols.json")

# 导入原函数
from stock_profile import (
    generate_profile, read_financial_indicators, read_current_price,
)

def load_symbols(target_type=None):
    """加载symbols.json"""
    with open(SYMBOLS_FILE, encoding="utf-8") as f:
        data = json.load(f)
    result = []
    for name, info in data.items():
        if name.startswith("_") or not isinstance(info, dict):
            continue
        sype = info.get("type", "")
        if target_type and target_type != "all" and sype != target_type:
            continue
        if target_type == "all" and sype in ("index", "vix"):
            continue
        result.append((name, info))
    return result

def ensure_db():
    """建表"""
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(ANALYSIS_DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stock_profiles (
            symbol TEXT PRIMARY KEY,
            tags TEXT,
            pe_ttm REAL,
            pb REAL,
            roe REAL,
            debt_ratio REAL,
            eps REAL,
            revenue_growth REAL,
            profit_growth REAL,
            market_cap REAL,
            current_price REAL,
            profile_date TEXT,
            source TEXT,
            note TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS strategy_matches (
            symbol TEXT PRIMARY KEY,
            strategy TEXT,
            score REAL,
            recommended_weight REAL,
            match_date TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS goal_fit_scores (
            symbol TEXT PRIMARY KEY,
            fit_score REAL,
            contribution_estimate REAL,
            recommendation TEXT,
            fit_date TEXT
        )
    """)
    conn.commit()
    conn.close()

def main():
    target_type = sys.argv[1] if len(sys.argv) > 1 else "stock"
    symbols = load_symbols(target_type)
    print(f"📊 批量生成标的画像: {len(symbols)} 个标的 (type={target_type})")
    print(f"📁 输出: {ANALYSIS_DB}")
    ensure_db()

    success = 0
    failed = []
    for name, info in symbols:
        code = info.get("code", "")
        sym_type = info.get("type", "")
        # symbol 字段: us股票用symbol字段，其他用code
        symbol = info.get("symbol", code)

        try:
            print(f"\n[{success+1}/{len(symbols)}] 处理: {name} ({symbol}) [{sym_type}]")
            profile = generate_profile(symbol)
            if profile:
                success += 1
            else:
                failed.append(name)
        except Exception as e:
            print(f"  ❌ 失败: {e}")
            failed.append(name)

    print(f"\n{'='*50}")
    print(f"✅ 成功: {success}/{len(symbols)}")
    if failed:
        print(f"❌ 失败: {failed}")
    print(f"📁 DB: {ANALYSIS_DB}")

if __name__ == "__main__":
    main()
