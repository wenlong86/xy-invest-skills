#!/usr/bin/env python3
"""
================================================================================
📚 借鉴 khquant-skill 6大黄金设计原则的落地工具集（抄作业来的！）
================================================================================

【khquant-skill 6大黄金设计原则 - 我们可直接复用】

1. 🔄 命令回显原则
   khquant 做法：执行 $ kh run 前先显式写 $ kh run
   我们做法：执行任何脚本/命令前显式写 ▶ 执行: python xxx.py

2. 🎨 A股配色约定
   khquant 做法：收益率 +5.2% 用红色（涨），-3.1% 用绿色（跌）
   我们做法：统一红涨绿跌配色，符合A股股民习惯

3. 📝 结果解读模板
   khquant 做法：输出数字后紧跟「指标说明」块
   我们做法：分析报告标准化，加「指标说明」解释字段含义

4. ⚠️  安全分级机制
   khquant 做法：🔵 查询自动跑 🟡 修改先确认 🔴 危险要授权
   我们做法：高危操作前二次确认

5. 🧭 意图分流路由
   khquant 做法：关键词→阶段→对应文档
   我们做法：SKILL.md 做标准化意图分流

6. 📂 分层文档架构
   khquant 做法：8份 references/*.md 按阶段拆分
   我们做法：按功能拆分文档，不写大而全的单文件
"""

import sys
import os


# ==============================================
# 🔄 原则1：命令回显原则 实现
# ==============================================
def echo_command(command: str, prefix: str = "▶ 执行:") -> None:
    """
    khquant-like 命令显式回显
    执行任何脚本前先打印，透明可追溯
    """
    print(f"\033[1;36m{prefix} {command}\033[0m", file=sys.stderr)


def echo_script_start() -> None:
    """脚本启动时自动回显自身的启动命令"""
    import __main__
    script_name = getattr(__main__, "__file__", "unknown")
    if script_name != "unknown":
        script_rel = os.path.relpath(script_name, os.getcwd())
        if " " in script_rel:
            echo_command(f'python3 "{script_rel}"')
        else:
            echo_command(f"python3 {script_rel}")


# ==============================================
# 🎨 原则2：A股配色约定 实现
# ==============================================
class A股配色:
    """符合A股习惯的红涨绿跌配色（跟美股反过来）"""

    @staticmethod
    def 红(value: any, zero_too: bool = False) -> str:
        """涨=红：正收益/看多/上涨"""
        s = str(value)
        if isinstance(value, (int, float)) and value > 0:
            return f"\033[1;31m{s}\033[0m"
        elif isinstance(value, (int, float)) and value == 0 and zero_too:
            return f"\033[1;31m{s}\033[0m"
        return s

    @staticmethod
    def 绿(value: any) -> str:
        """跌=绿：负收益/看空/下跌"""
        s = str(value)
        if isinstance(value, (int, float)) and value < 0:
            return f"\033[1;32m{s}\033[0m"
        return s

    @staticmethod
    def 涨跌(val, percent=False, plus_sign=True):
        """自动涨跌配色 + 正负号格式化"""
        if isinstance(val, (int, float)):
            sign = "+" if (plus_sign and val >= 0) else ""
            pct = "%" if percent else ""
            formatted = f"{sign}{val:.2f}{pct}"
            if val > 0:
                return f"\033[1;31m{formatted}\033[0m"
            elif val < 0:
                return f"\033[1;32m{formatted}\033[0m"
            return formatted
        return str(val)


# ==============================================
# 📝 原则3：结果解读模板（标准化指标说明）实现
# ==============================================
def 指标说明(desc: str, content_list: list = None, **kwargs) -> None:
    """
    khquant-like 标准化「指标说明」块
    任何输出后加一行解释，防止数字歧义
    """
    print(f"\n\033[1;33m📝 指标说明: {desc}\033[0m")
    if content_list:
        for line in content_list:
            print(f"   - {line}")
    for k, v in kwargs.items():
        print(f"   {k}: {v}")


def 安全分级说明() -> None:
    """khquant 安全分级机制我们也复用"""
    print("""
⚠️  安全分级说明（借鉴 khquant）：
   🔵 查询类 = 自动跑（不涉及修改）
   🟡 修改类 = 先问再跑（如覆盖配置/修改数据）
   🔴 危险类 = 必须明确授权才跑（如删除数据/强制推送）
""")


# ==============================================
# 🧭 原则5：意图分流路由表打印
# ==============================================
def 意图分流路由表(title: str, routes: dict) -> None:
    """khquant-like 意图分流路由表"""
    print(f"\n\033[1;34m🧭 {title}\033[0m")
    for keyword, action in routes.items():
        print(f"   {keyword} → {action}")


if __name__ == "__main__":
    """本地自举展示 khquant-like 能力 Demo"""
    echo_script_start()

    print("\n【🎨 A股配色约定 Demo】")
    print(f"   收益率: {A股配色.涨跌(3.14)}")
    print(f"   收益率: {A股配色.涨跌(-2.71)}")
    print(f"   收益率: {A股配色.涨跌(8.88, percent=True)}")

    指标说明("关于上面收益率数字的解释", [
        "涨 = 红字体（符合A股习惯，与美股相反）",
        "跌 = 绿字体（A股就是这么约定的）",
        "任何报告都必须严格遵守统一配色"
    ])

    安全分级说明()

    print("\n【✅ khquant 6大黄金原则借鉴展示完毕！】")
