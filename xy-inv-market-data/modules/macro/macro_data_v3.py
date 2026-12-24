#!/usr/bin/env python3
"""
向阳投资大脑 — V1.4 宏观数据监控（增强版）

📌 对应文档：docs/references/MODULE_MACRO_DATA_V3.md
   ⚠️ 修改代码前请先阅读文档，特别是：
   - 第3章：AKShare API映射（接口变更后需同步更新）
   - 第4章：路径配置（DATA_DIR vs DATA_PATH 区别很重要！）
   - 第6章：常见问题排查

改进内容：
1. 使用腾讯财经API替代新浪/Yahoo（已验证可用）
2. 添加东方财富AKShare支持作为备选
3. 添加数据健康检查功能
4. 支持写入SQLite数据库
"""

import json
import os
import sys
import requests
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Optional, List

# 统一路径配置（用于确定项目主数据库路径）
_SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _SKILL_DIR not in sys.path:
    sys.path.insert(0, _SKILL_DIR)
try:
    from skills.xy_inv_tools.modules.core.path_config import configure_path, DATA_PATH
    configure_path()
except ImportError:
    DATA_PATH = os.path.join(_SKILL_DIR, "data")

# 尝试导入AKShare（可选）
try:
    import akshare as ak
    AK_SHARE_AVAILABLE = True
except ImportError:
    AK_SHARE_AVAILABLE = False

# 数据目录
DATA_DIR = os.path.expanduser("~/market-data")
os.makedirs(DATA_DIR, exist_ok=True)


class MacroDataFetcher:
    """宏观数据获取器"""
    
    def __init__(self, db_path: str = None, project_db_path: str = None):
        """初始化
        
        Args:
            db_path: v3自有数据库路径（保留作为备份）
            project_db_path: 项目主数据库路径，如 skills/xy-inv-market-data/data/hermes/investment_brain.db
        """
        # v3自有数据库（保留作为备份）
        if db_path is None:
            self.db_path = os.path.join(DATA_DIR, "macro_data.db")
        else:
            self.db_path = db_path
        
        # 项目主数据库（用于数据消费）
        # 默认值使用 DATA_PATH，与 generate_macro_report() 保持一致
        self.project_db_path = project_db_path if project_db_path is not None \
            else os.path.join(DATA_PATH, "investment_brain.db")
        
        # 确保数据库目录存在
        db_dir = os.path.dirname(self.db_path)
        os.makedirs(db_dir, exist_ok=True)
        
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建宏观指标表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS macro_indicators (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    indicator_code TEXT NOT NULL,
                    indicator_name TEXT,
                    value REAL,
                    status TEXT,
                    note TEXT,
                    source TEXT,
                    fetch_time TEXT
                )
            ''')
            
            # 创建数据健康记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS data_health (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    check_item TEXT NOT NULL,
                    status TEXT NOT NULL,
                    message TEXT,
                    check_time TEXT NOT NULL
                )
            ''')
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"❌ 初始化宏观数据库失败: {e}")
    
    def fetch_from_tencent(self, symbol: str) -> Optional[Dict]:
        """
        从腾讯财经获取数据
        
        参数：
        - symbol: 股票/指数代码，如 "USDCNY"（汇率）
        
        返回：
        - 数据字典或None
        """
        try:
            # 腾讯财经API映射
            tencent_mapping = {
                "USDCNY": "USDCNY=X",  # 美元兑人民币
                "SHIBOR": "SHIBOR",     # SHIBOR利率
                "VIX": "VIX",           # VIX恐慌指数
                "DXY": "DX-Y.NYB",      # 美元指数
            }
            
            code = tencent_mapping.get(symbol)
            if not code:
                return None
            
            url = f"https://qt.gtimg.cn/q={code}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = "gbk"
            data = response.text
            
            if not data:
                return None
            
            # 解析腾讯财经数据格式
            parts = data.split("~")
            if len(parts) > 3:
                price = float(parts[3])
                return {"price": price}
            
        except Exception as e:
            print(f"❌ 从腾讯财经获取数据失败: {e}")
        
        return None
    
    def fetch_shibor_tencent(self) -> Dict:
        """从腾讯财经获取SHIBOR数据"""
        data = self.fetch_from_tencent("SHIBOR")
        
        if data and data.get("price") > 0:
            shibor = data["price"]
            if shibor < 1.0:
                status = "宽松"
            elif shibor < 2.0:
                status = "适中"
            else:
                status = "偏紧"
            return {"value": shibor, "status": status, "note": f"{shibor:.2f}%", "source": "tencent"}
        
        # 默认值
        return {"value": None, "status": "unavailable", "note": "[暂无实时数据]", "source": "default"}
    
    def fetch_usdcny_tencent(self) -> Dict:
        """从腾讯财经获取美元兑人民币汇率"""
        data = self.fetch_from_tencent("USDCNY")
        
        if data and data.get("price") > 0:
            rate = data["price"]
            if rate < 7.0:
                status = "偏强"
            elif rate < 7.2:
                status = "正常"
            else:
                status = "偏弱"
            return {"value": rate, "status": status, "note": f"{rate:.4f}", "source": "tencent"}
        
        # AKShare降级处理
        if AK_SHARE_AVAILABLE:
            try:
                df = ak.currency_boc_sina()
                if not df.empty:
                    rate = float(df.iloc[0]["中行折算价"]) / 100
                    if rate < 7.0:
                        status = "偏强"
                    elif rate < 7.2:
                        status = "正常"
                    else:
                        status = "偏弱"
                    return {"value": rate, "status": status, "note": f"{rate:.4f}", "source": "akshare"}
            except:
                pass
        
        return {"value": None, "status": "unavailable", "note": "[暂无实时数据]", "source": "default"}
    
    def fetch_vix_tencent(self) -> Dict:
        """从腾讯财经获取VIX恐慌指数"""
        data = self.fetch_from_tencent("VIX")
        
        if data and data.get("price") > 0:
            vix = data["price"]
            if vix < 15:
                status = "正常"
            elif vix < 30:
                status = "偏高"
            else:
                status = "恐慌"
            return {"value": vix, "status": status, "note": f"{vix:.1f}", "source": "tencent"}
        
        # 默认值
        return {"value": None, "status": "unavailable", "note": "[暂无实时数据]", "source": "default"}
    
    def fetch_dxy(self) -> Dict:
        """获取美元指数"""
        data = self.fetch_from_tencent("DXY")
        
        if data and data.get("price") > 0:
            dxy = data["price"]
            if dxy < 95:
                status = "弱势"
            elif dxy < 105:
                status = "正常"
            else:
                status = "强势"
            return {"value": dxy, "status": status, "note": f"{dxy:.1f}", "source": "tencent"}
        
        # 默认值
        return {"value": None, "status": "unavailable", "note": "[暂无实时数据]", "source": "default"}
    
    def fetch_macro_indicators(self) -> Dict:
        """获取所有宏观指标"""
        macro_data = {
            "date": datetime.now().strftime("%Y%m%d"),
            "last_update": datetime.now().isoformat(),
            "indicators": {}
        }
        
        # 1. SHIBOR
        macro_data["indicators"]["SHIBOR"] = self.fetch_shibor_tencent()
        
        # 2. 人民币汇率
        macro_data["indicators"]["USDCNY"] = self.fetch_usdcny_tencent()
        
        # 3. VIX
        macro_data["indicators"]["VIX"] = self.fetch_vix_tencent()
        
        # 4. DXY
        macro_data["indicators"]["DXY"] = self.fetch_dxy()
        
        # 5-7. 其他指标（从AKShare获取或使用默认值）
        macro_data["indicators"]["PMI"] = self.fetch_pmi()
        macro_data["indicators"]["CPI"] = self.fetch_cpi()
        macro_data["indicators"]["M2"] = self.fetch_m2()
        
        # 计算综合评分
        macro_data["composite_score"] = self._calc_macro_score(macro_data["indicators"])
        macro_data["macro_label"] = self._get_macro_label(macro_data["composite_score"])
        
        return macro_data
    
    def fetch_pmi(self) -> Dict:
        """获取PMI数据"""
        if AK_SHARE_AVAILABLE:
            try:
                df = ak.macro_china_pmi()
                if not df.empty:
                    pmi = float(df.iloc[0]["制造业-指数"])
                    status = "expansion" if pmi > 50 else "contraction"
                    note = "荣枯线上方" if pmi > 50 else "荣枯线下方"
                    return {"value": pmi, "status": status, "note": note, "source": "akshare"}
            except:
                pass
        
        return {"value": None, "status": "unavailable", "note": "[暂无实时数据]", "source": "default"}
    
    def fetch_cpi(self) -> Dict:
        """获取CPI数据"""
        if AK_SHARE_AVAILABLE:
            try:
                df = ak.macro_china_cpi()
                if not df.empty:
                    cpi = float(df.iloc[0]["全国-同比增长"])
                    if cpi < 1.0:
                        status = "通缩风险"
                    elif cpi < 3.0:
                        status = "温和通胀"
                    else:
                        status = "通胀压力"
                    return {"value": cpi, "status": status, "note": f"同比{cpi}%", "source": "akshare"}
            except:
                pass
        
        return {"value": None, "status": "unavailable", "note": "[暂无实时数据]", "source": "default"}
    
    def fetch_m2(self) -> Dict:
        """获取M2数据"""
        if AK_SHARE_AVAILABLE:
            try:
                df = ak.macro_china_m2_yearly()
                if not df.empty:
                    # 找最新非NaN的今值
                    m2_val = None
                    for i in range(len(df)):
                        val = df.iloc[i]["今值"]
                        try:
                            m2_val = float(val)
                            break
                        except (ValueError, TypeError):
                            continue
                    if m2_val is not None:
                        if m2_val < 8.0:
                            status = "偏紧"
                        elif m2_val < 10.0:
                            status = "正常"
                        else:
                            status = "宽松"
                        return {"value": m2_val, "status": status, "note": f"同比{m2_val}%", "source": "akshare"}
            except:
                pass
        
        return {"value": None, "status": "unavailable", "note": "[暂无实时数据]", "source": "default"}
    
    def _calc_macro_score(self, indicators: Dict) -> int:
        """计算宏观综合评分"""
        score = 50
        
        # SHIBOR评分
        shibor = indicators.get("SHIBOR", {}).get("value")
        if shibor is not None:
            if shibor < 1.0:
                score += 10
            elif shibor > 2.5:
                score -= 10
        
        # 汇率评分
        cny = indicators.get("USDCNY", {}).get("value")
        if cny is not None:
            if cny < 6.9:
                score += 5
            elif cny > 7.3:
                score -= 5
        
        # VIX评分
        vix = indicators.get("VIX", {}).get("value")
        if vix is not None:
            if vix < 15:
                score += 5
            elif vix > 30:
                score -= 15
        
        # PMI评分
        pmi = indicators.get("PMI", {}).get("value")
        if pmi is not None:
            if pmi > 50:
                score += 10
            else:
                score -= 10
        
        return max(0, min(100, score))
    
    def _get_macro_label(self, score: int) -> str:
        """获取宏观标签"""
        if score >= 75:
            return "经济强劲 💪"
        elif score >= 60:
            return "经济向好 📈"
        elif score >= 45:
            return "经济平稳 ⚖️"
        elif score >= 30:
            return "经济偏弱 📉"
        else:
            return "经济承压 😰"
    
    def save_to_database(self, macro_data: Dict) -> bool:
        """保存宏观数据到数据库（支持双写模式）"""
        success = True
        
        # 1. 写入v3自有数据库（保留作为备份）
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            date = macro_data["date"]
            
            for code, indicator in macro_data["indicators"].items():
                cursor.execute('''
                    INSERT OR REPLACE INTO macro_indicators (
                        date, indicator_code, indicator_name, value, 
                        status, note, source, fetch_time
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    date,
                    code,
                    self._get_indicator_name(code),
                    indicator.get("value"),
                    indicator.get("status"),
                    indicator.get("note"),
                    indicator.get("source"),
                    macro_data["last_update"]
                ))
            
            conn.commit()
            conn.close()
            print(f"✅ 宏观数据已保存到v3数据库")
        except Exception as e:
            print(f"❌ 保存宏观数据到v3数据库失败: {e}")
            success = False
        
        # 2. 如果配置了项目主数据库，同时写入
        if self.project_db_path:
            self._save_to_project_db(macro_data)
        
        return success
    
    def _save_to_project_db(self, macro_data: Dict) -> bool:
        """保存宏观数据到项目主数据库
        
        项目主数据库表结构（兼容v2）：
        CREATE TABLE macro_indicators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            indicator_name TEXT,  -- 存储指标代码如 SHIBOR, USDCNY
            value REAL,
            status TEXT,
            note TEXT,
            created_at TEXT
        )
        """
        try:
            # 确保目录存在
            db_dir = os.path.dirname(self.project_db_path)
            os.makedirs(db_dir, exist_ok=True)
            
            conn = sqlite3.connect(self.project_db_path)
            cursor = conn.cursor()
            
            # 确保表存在（兼容已有表）
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS macro_indicators (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT,
                    indicator_name TEXT,
                    value REAL,
                    status TEXT,
                    note TEXT,
                    created_at TEXT
                )
            ''')
            
            date = macro_data["date"]
            
            for code, indicator in macro_data["indicators"].items():
                # 项目表使用 indicator_code 作为 indicator_name
                cursor.execute('''
                    INSERT OR REPLACE INTO macro_indicators (
                        date, indicator_name, value, status, note, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    date,
                    code,  # 项目表用指标代码作为indicator_name
                    indicator.get("value"),
                    indicator.get("status"),
                    indicator.get("note"),
                    macro_data["last_update"]
                ))
            
            conn.commit()
            conn.close()
            print(f"✅ 宏观数据已保存到项目主数据库: {self.project_db_path}")
            return True
        except Exception as e:
            print(f"❌ 保存宏观数据到项目主数据库失败: {e}")
            return False
    
    def _get_indicator_name(self, code: str) -> str:
        """获取指标中文名称"""
        names = {
            "SHIBOR": "上海银行间拆放利率",
            "USDCNY": "美元兑人民币汇率",
            "VIX": "波动率指数",
            "DXY": "美元指数",
            "PMI": "制造业采购经理指数",
            "CPI": "消费者物价指数",
            "M2": "广义货币供应量"
        }
        return names.get(code, code)
    
    def get_latest_data(self, days: int = 7) -> List[Dict]:
        """获取最近N天的宏观数据"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM macro_indicators 
                ORDER BY date DESC, fetch_time DESC 
                LIMIT ?
            ''', (days * 7,))
            
            data = []
            for row in cursor.fetchall():
                data.append({
                    "id": row[0],
                    "date": row[1],
                    "indicator_code": row[2],
                    "indicator_name": row[3],
                    "value": row[4],
                    "status": row[5],
                    "note": row[6],
                    "source": row[7],
                    "fetch_time": row[8]
                })
            
            conn.close()
            return data
        except Exception as e:
            print(f"❌ 获取历史数据失败: {e}")
            return []


class DataHealthChecker:
    """数据健康检查器"""
    
    def __init__(self):
        self.results = {}
    
    def check_macro_data(self, db_path: str = None) -> Dict:
        """检查宏观数据是否新鲜"""
        result = {
            "item": "macro_data",
            "status": "ok",
            "message": "宏观数据正常",
            "details": {}
        }
        
        try:
            if db_path is None:
                db_path = os.path.join(DATA_PATH, "investment_brain.db")
            
            if not os.path.exists(db_path):
                result["status"] = "error"
                result["message"] = "宏观数据库不存在"
                return result
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 检查是否有今天的数据
            today = datetime.now().strftime("%Y%m%d")
            cursor.execute('SELECT COUNT(*) FROM macro_indicators WHERE date = ?', (today,))
            count = cursor.fetchone()[0]
            
            conn.close()
            
            if count == 0:
                result["status"] = "warning"
                result["message"] = f"今日宏观数据未更新"
            else:
                result["details"]["today_records"] = count
        
        except Exception as e:
            result["status"] = "error"
            result["message"] = f"检查宏观数据失败: {e}"
        
        return result
    
    def check_market_data(self, db_path: str = None) -> Dict:
        """检查行情数据是否新鲜"""
        result = {
            "item": "market_data",
            "status": "ok",
            "message": "行情数据正常",
            "details": {}
        }
        
        # 简化检查：检查数据目录是否存在
        try:
            data_path = DATA_PATH if db_path is None else db_path
            
            if not os.path.exists(data_path):
                result["status"] = "warning"
                result["message"] = "行情数据目录不存在"
                return result
            
            result["details"]["data_path"] = data_path
            
        except Exception as e:
            result["status"] = "error"
            result["message"] = f"检查行情数据失败: {e}"
        
        return result
    
    def check_sentiment_data(self) -> Dict:
        """检查情绪数据是否新鲜"""
        result = {
            "item": "sentiment_data",
            "status": "ok",
            "message": "情绪数据正常",
            "details": {}
        }
        
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            sentiment_file = os.path.join(DATA_PATH, "sentiment", f"{today}.json")
            
            if os.path.exists(sentiment_file):
                result["details"]["updated_today"] = True
            else:
                result["status"] = "warning"
                result["message"] = "今日情绪数据未更新"
        
        except Exception as e:
            result["status"] = "error"
            result["message"] = f"检查情绪数据失败: {e}"
        
        return result
    
    def check_push_queue(self) -> Dict:
        """检查推送队列状态"""
        result = {
            "item": "push_queue",
            "status": "ok",
            "message": "推送队列正常",
            "details": {}
        }
        
        try:
            queue_dir = os.path.join(DATA_PATH, "push_queue")
            
            if os.path.exists(queue_dir):
                files = [f for f in os.listdir(queue_dir) if f.endswith('.txt')]
                result["details"]["pending_files"] = len(files)
            else:
                result["details"]["pending_files"] = 0
        
        except Exception as e:
            result["status"] = "error"
            result["message"] = f"检查推送队列失败: {e}"
        
        return result
    
    def run_all_checks(self) -> Dict:
        """运行所有检查"""
        checks = [
            self.check_macro_data(),
            self.check_market_data(),
            self.check_sentiment_data(),
            self.check_push_queue()
        ]
        
        # 汇总结果
        summary = {
            "check_time": datetime.now().isoformat(),
            "checks": checks,
            "summary": {
                "ok": sum(1 for c in checks if c["status"] == "ok"),
                "warning": sum(1 for c in checks if c["status"] == "warning"),
                "error": sum(1 for c in checks if c["status"] == "error")
            }
        }
        
        return summary


def generate_macro_report() -> str:
    """生成宏观数据报告"""
    project_db = os.path.join(DATA_PATH, "investment_brain.db")
    
    fetcher = MacroDataFetcher(project_db_path=project_db)
    data = fetcher.fetch_macro_indicators()
    fetcher.save_to_database(data)
    
    lines = []
    lines.append(f"🌻 宏观数据日报")
    lines.append(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    
    # 综合评分
    score = data['composite_score']
    label = data['macro_label']
    bar_len = int(score / 5)
    bar = "█" * bar_len + "░" * (20 - bar_len)
    lines.append(f"【宏观综合】{label}")
    lines.append(f"  {bar} {score}/100")
    lines.append("")
    
    # 核心指标
    lines.append(f"【核心指标】")
    for name, indicator in data['indicators'].items():
        value = indicator.get('value', 0)
        status = indicator.get('status', 'N/A')
        note = indicator.get('note', '')
        source = indicator.get('source', '')
        
        if value is not None:
            if isinstance(value, float):
                value_str = f"{value:.2f}"
            else:
                value_str = str(value)
        else:
            value_str = "N/A"
        
        lines.append(f"  • {name}: {value_str} ({status}) {note} [{source}]")
    
    lines.append("")
    lines.append("— 向阳投资大脑 🧠 自动生成 —")
    
    return "\n".join(lines)


if __name__ == "__main__":
    print("=== 宏观数据监控测试 (V3) ===")
    report = generate_macro_report()
    print(report)
    print("")
    print("=== 数据健康检查 ===")
    checker = DataHealthChecker()
    import json
    print(json.dumps(checker.run_all_checks(), ensure_ascii=False, indent=2))
