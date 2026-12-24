#!/usr/bin/env python3
"""
向阳投资大脑 - 推送定时任务脚本(统一版)
监控 push_queue 目录,主动推送报告到各个渠道

支持双平台:
- OpenClaw(小龙🦞):通过 openclaw message send CLI 推送
- Hermes(小马🐴):输出结构化 JSON,由上层 cron 用 send_message 推送

注意：本脚本已被 push_hermes_queue.py 替代（Hermes 平台专用）
本文件保留用于 OpenClaw 平台兼容

维护日志：
- 2026-05-11: 修复路径配置不一致问题，统一使用 path_config.py 的路径
- 2026-05-11: 增强日志记录，便于问题排查
- 2026-05-12: 统一版：加平台检测+双后端，渠道从 push_channels.json 动态加载
- 2026-05-12: Hermes 端不移动队列文件，由 cron agent 在 send_message 后处理
- 2026-05-14: 新增 --mark-pushed 参数，支持 Hermes cron 第5步标记已推送
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import json
import time
import shutil
import subprocess
from datetime import datetime

# =====================================================
# 初始化：添加项目根目录到 Python 路径
# =====================================================
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
# PROJ-007拆分后修复：脚本位于 skills/xy-inv-tools/scripts/，模块在 skills/xy-inv-tools/modules/
# 原写法：PROJECT_ROOT = workspace_root，导致 `from skills.xy_inv_tools...` 找不到
# 现写法：PROJECT_ROOT = workspace_root，并额外把 skills/xy-inv-tools 加入 path 直接导入
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "skills/xy-inv-tools"))

# 修改原因：PROJ-007 技能拆分后，子技能内脚本不再通过 `skills.xy_inv_tools.xxx` 跨级导入
# 问题现象：push_daemon_v2 启动报 ModuleNotFoundError: No module named 'skills'
# 解决方案：把模块绝对路径加入 sys.path，并改用直接包导入
# 修改时间：2026-06-16
# 修改人：[xl]小龙
from modules.core.platform_detector import detect_platform, IS_HERMES, IS_OPENCLAW

# 当前运行平台：hermes 或 openclaw
PLATFORM = "hermes" if IS_HERMES else "openclaw"

# 导入报告预处理模块
# from modules.utils.report_push_preprocessor import preprocess_report_for_channel  # 已关闭ASCII表格转换

# =====================================================
# 路径配置
# =====================================================
# 注意：configure_path() 会根据平台设置正确的路径变量
from modules.core.path_config import configure_path, DATA_PATH, LOGS_PATH, PUSH_QUEUE_PATH, PUSHED_PATH, REPORTS_PATH
configure_path()

# 推送队列和归档目录（使用 path_config.py 配置的正确路径）
# ============================================================
# 修改日期：2026-05-18
# 修改人：小龙 🦞
# 问题现象：报告生成了但推送不出去，push_daemon_v2.py 读取的是旧路径 push_queue/
#          而 report_manager.py 写入的是 data/openclaw/_push/queue/
# 解决方案：使用 path_config.py 配置的正确路径 PUSH_QUEUE_PATH 和 PUSHED_PATH
# 重要警示：不要硬编码路径，必须使用统一配置！三方协作时谁改了路径都要加注释！
QUEUE_DIR = PUSH_QUEUE_PATH
PUSHED_DIR = PUSHED_PATH
LOG_FILE = os.path.join(LOGS_PATH, "run_push_daemon.log")

# =====================================================
# 日志系统
# =====================================================

def log(msg, level="INFO"):
    """
    记录日志（带日志级别）
    - INFO: 正常流程信息
    - WARNING: 警告（可继续但需关注）
    - ERROR: 错误（推送失败等）
    输出到 stdout 和日志文件，ERROR 额外写入 push_error.log
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] [{level}] [{PLATFORM}] {msg}"
    print(log_msg, flush=True)

    # 写入主日志文件
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_msg + "\n")
    except Exception as e:
        print(f"无法写入日志文件: {e}", flush=True)

    # ERROR 级别额外写入错误日志
    if level == "ERROR":
        error_log_file = os.path.join(LOGS_PATH, "push_error.log")
        try:
            os.makedirs(os.path.dirname(error_log_file), exist_ok=True)
            with open(error_log_file, "a", encoding="utf-8") as f:
                f.write(log_msg + "\n")
        except:
            pass

# =====================================================
# 渠道配置加载
# =====================================================

def load_push_targets():
    """
    从 push_channels.json 加载推送渠道配置

    配置文件位置: config/{PLATFORM}/push_channels.json
    支持两种格式:
    - {"platforms": {"hermes": [...], "openclaw": [...]}}
    - {"channels": [...]}  (兼容旧格式)

    Returns:
        list: 渠道配置列表，每个元素为 {"name": "", "type": "", "address": "", "enabled": True}
    """
    config_path = os.path.join(PROJECT_ROOT, "config", PLATFORM, "push_channels.json")

    if not os.path.exists(config_path):
        log(f"推送渠道配置文件不存在: {config_path}", "WARNING")
        return []

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)

        # 根据当前平台过滤渠道（支持两种配置格式）
        platforms = config.get("platforms", {})
        channels = platforms.get(PLATFORM, config.get("channels", []))

        # 只返回启用的渠道
        enabled_channels = [ch for ch in channels if ch.get("enabled", True)]
        log(f"已加载 {len(enabled_channels)} 个推送渠道")
        return enabled_channels
    except Exception as e:
        log(f"加载推送渠道配置失败: {e}", "ERROR")
        return []

# 全局渠道列表（启动时加载一次）
PUSH_TARGETS = load_push_targets()

# =====================================================
# 推送后端（双平台支持）
# =====================================================

def push_via_openclaw(content, channel_type, target):
    """
    OpenClaw 后端：使用 openclaw CLI 推送消息

    适用场景: 小龙(OpenClaw)独占妙想推送
    命令格式: openclaw message send --channel {type} --target {addr} --message {content}
    """
    start_time = time.time()
    try:
        # 动态获取 openclaw 命令的实际路径（避免硬编码）
        openclaw_path = shutil.which('openclaw')

        if not openclaw_path:
            log("openclaw命令未找到，请确认已安装openclaw", "ERROR")
            return False

        content_length = len(content)
        log(f"[openclaw] 准备推送到 {channel_type}:{target},内容长度: {content_length} 字符")

        cmd = [openclaw_path, "message", "send", "--channel", channel_type,
               "--target", target, "--message", content]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        elapsed = time.time() - start_time
        if result.returncode == 0:
            log(f"[openclaw] ✅ 推送成功: {channel_type},耗时: {elapsed:.2f}秒")
            return True
        else:
            log(f"[openclaw] ❌ 推送失败: {channel_type}，返回码: {result.returncode}", "ERROR")
            log(f"[openclaw] 错误输出: {result.stderr[:200]}", "ERROR")
            return False

    except subprocess.TimeoutExpired:
        log(f"[openclaw] ❌ 推送超时: {channel_type}", "ERROR")
        return False


def push_via_hermes(content, channel_type, target, filename="", file_path=""):
    """
    Hermes 后端：daemon 通过独立wrapper调 send_message_tool，不受 sys.path 污染。

    适用场景: Hermes(小马)定时任务，daemon 直接发 API，发送成功后自己归档。
    工作流程:
      1. daemon 读取队列文件
      2. 调用独立 wrapper 脚本发送消息
      3. 发送成功后归档到 pushed/
    """
    import subprocess

    # send_message_tool 要求 platform:chat_id 格式
    full_target = f"{channel_type}:{target}"

    content_length = len(content)
    log(f"[hermes] 开始推送: {channel_type}:{target}, 内容长度: {content_length} 字符")

    try:
        wrapper = "/home/ubuntu/.hermes/hermes-agent/tools/send_message_wrapper.py"
        result = subprocess.run(
            ["python3", wrapper, full_target, content],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            try:
                resp = json.loads(result.stdout.strip())
                if resp.get("success"):
                    log(f"[hermes] ✅ {channel_type} 推送成功")
                    return True
                else:
                    log(f"[hermes] ❌ {channel_type} 推送失败: {resp.get('error', 'unknown')}", "ERROR")
                    return False
            except json.JSONDecodeError:
                log(f"[hermes] ❌ {channel_type} 响应解析失败: {result.stdout[:200]}", "ERROR")
                return False
        else:
            log(f"[hermes] ❌ {channel_type} wrapper异常: {result.stderr[:200]}", "ERROR")
            return False
    except subprocess.TimeoutExpired:
        log(f"[hermes] ❌ {channel_type} 推送超时", "ERROR")
        return False
    except Exception as e:
        log(f"[hermes] ❌ {channel_type} 推送异常: {e}", "ERROR")
        return False


# =====================================================
# 核心推送逻辑
# =====================================================

def push_report(file_path):
    """
    推送报告到各个渠道（自动根据平台选择后端）

    流程:
      1. 读取队列文件内容
      2. 加载 push_channels.json 中的渠道列表
      3. 遍历渠道，调用对应平台的后端推送
      4. 汇总成功/失败数量

    注意：Hermes 模式下只输出 JSON，不实际发送。
         OpenClaw 模式下直接调用 openclaw CLI 发送。

    Returns:
        bool: 至少有一个渠道成功返回 True
    """
    filename = os.path.basename(file_path)
    log(f"准备推送报告: {filename}")

    if not os.path.exists(file_path):
        log(f"报告文件不存在: {file_path}", "ERROR")
        return False

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        if not content.strip():
            log(f"报告内容为空,跳过: {filename}", "WARNING")
            return False

        targets = PUSH_TARGETS
        if not targets:
            log(f"没有已启用的推送渠道,跳过: {filename}", "WARNING")
            return False

        success_count = 0
        failure_count = 0
        results = {}

        for target in targets:
            channel_name = target["name"]
            channel_type = target["type"]
            address = target["address"]

            log(f"  推送到 {channel_name} ({channel_type})...")

            # 根据渠道类型预处理报告内容
            processed_content = content  # 已关闭ASCII表格转换，直接使用原内容
            
            if IS_HERMES:
                # Hermes 端: 输出 JSON，由 cron 用 send_message 发送
                ok = push_via_hermes(processed_content, channel_type, address, filename, file_path)
            else:
                # OpenClaw 端: 用 openclaw CLI 直接发送
                ok = push_via_openclaw(processed_content, channel_type, address)

            if ok:
                success_count += 1
                results[channel_name] = "成功"
            else:
                failure_count += 1
                results[channel_name] = "失败"

        log(f"推送结果统计: 成功 {success_count}/{len(targets)}，失败 {failure_count}/{len(targets)}")
        for ch, r in results.items():
            log(f"  - {ch}: {r}")

        return success_count > 0

    except Exception as e:
        log(f"推送报告失败: {filename}, {e}", "ERROR")
        return False


def check_and_push():
    """
    检查推送队列并执行推送（一次性运行模式）

    扫描 push_queue/ 目录，对每个待推文件：
      1. 检查是否有 .sending 锁文件（有则跳过，避免重复推送）
      2. 创建 .sending 锁
      3. 调用 push_report() 推送
      4. 成功后在 Hermes 端只删锁（归档由 agent 手动调用 --mark-pushed）
         在 OpenClaw 端直接归档到 pushed/
    """
    os.makedirs(QUEUE_DIR, exist_ok=True)
    os.makedirs(PUSHED_DIR, exist_ok=True)

    any_success = False
    files = []

    try:
        files = [f for f in os.listdir(QUEUE_DIR)
                 if (f.endswith('.txt') or f.endswith('.json') or f.endswith('.md'))
                 and not f.endswith('.sending') and not f.endswith('.pushed')]
    except Exception as e:
        log(f"读取队列目录失败: {e}", "ERROR")
        return

    if not files:
        log("推送队列为空")
        return

    log(f"发现 {len(files)} 个待推送文件")

    for filename in sorted(files):
        file_path = os.path.join(QUEUE_DIR, filename)

        # 跳过正在推送中的文件（.sending 锁存在表示已有实例在处理）
        if os.path.exists(file_path + ".sending"):
            log(f"文件正在推送中，跳过: {filename}")
            continue

        # 创建发送中锁文件（防止并发推送）
        try:
            with open(file_path + ".sending", "w") as f:
                f.write(str(time.time()))
        except:
            log(f"创建发送标记失败: {filename}", "ERROR")
            continue

        log(f"开始推送: {filename}")
        push_ok = push_report(file_path)

        if push_ok:
            any_success = True
            # Hermes 端：推送成功后直接归档到 pushed/
            if IS_HERMES:
                pushed_path = os.path.join(PUSHED_DIR, filename + ".pushed")
                try:
                    with open(file_path, 'r', encoding='utf-8') as fr:
                        content = fr.read()
                    os.makedirs(PUSHED_DIR, exist_ok=True)
                    with open(pushed_path, 'w', encoding='utf-8') as fw:
                        fw.write(content)
                    os.remove(file_path)
                    if os.path.exists(file_path + ".sending"):
                        os.remove(file_path + ".sending")
                    log(f"✅ 已推送并归档: {filename} → {pushed_path}")
                except Exception as e:
                    log(f"归档失败: {e}", "ERROR")
            else:
                # OpenClaw 端：直接移动已推送文件到 pushed/
                pushed_path = os.path.join(PUSHED_DIR, filename + ".pushed")
                try:
                    with open(file_path, 'r', encoding='utf-8') as fr:
                        content = fr.read()
                    os.makedirs(PUSHED_DIR, exist_ok=True)
                    with open(pushed_path, 'w', encoding='utf-8') as fw:
                        fw.write(content)
                    os.remove(file_path)
                    if os.path.exists(file_path + ".sending"):
                        os.remove(file_path + ".sending")
                    log(f"✅ 已推送并归档: {filename} → {pushed_path}")
                except Exception as e:
                    log(f"归档失败: {e}", "ERROR")
        else:
            # 推送失败，删除锁文件
            if os.path.exists(file_path + ".sending"):
                os.remove(file_path + ".sending")
            log(f"❌ 推送失败: {filename}", "ERROR")

    if any_success:
        log("本次推送完成,有文件成功推送")
    else:
        log("本次推送完成,无文件成功推送")


# =====================================================
# 辅助函数（供 Hermes cron agent 调用）
# =====================================================

def mark_pushed(filename):
    """
    将队列文件归档到 pushed/ 目录（Hermes cron agent 专用）

    调用时机: Hermes cron job 第5步"标记已推送"
    工作流程: 读取原文件内容 → 写入 pushed/<name>.pushed → 删除原文件和锁

    Args:
        filename: 队列目录中的文件名（如 noon_20260512_1212.txt）

    Returns:
        bool: 是否成功归档
    """
    file_path = os.path.join(QUEUE_DIR, filename)
    if not os.path.exists(file_path):
        log(f"文件不存在，无法标记已推送: {filename}", "ERROR")
        return False

    pushed_path = os.path.join(PUSHED_DIR, filename + ".pushed")
    try:
        with open(file_path, 'r', encoding='utf-8') as fr:
            content = fr.read()
        os.makedirs(PUSHED_DIR, exist_ok=True)
        with open(pushed_path, 'w', encoding='utf-8') as fw:
            fw.write(content)
        os.remove(file_path)
        # 清理锁文件
        if os.path.exists(file_path + ".sending"):
            os.remove(file_path + ".sending")
        log(f"✅ 已标记推送完成: {filename} → {pushed_path}")
        return True
    except Exception as e:
        log(f"标记推送失败: {filename}, {e}", "ERROR")
        return False


def check_queue_only():
    """
    仅检查队列状态（不推送），输出 JSON 列表

    用途: Hermes cron job 第0步"检查队列残留"调用
    返回格式: [{"filename": "...", "content": "...", "full_path": "..."}]
    其中 content 是前500字符预览
    """
    if not os.path.exists(QUEUE_DIR):
        return []

    pending = []
    try:
        files = [f for f in os.listdir(QUEUE_DIR)
                 if (f.endswith('.txt') or f.endswith('.json') or f.endswith('.md'))
                 and not f.endswith('.sending') and not f.endswith('.pushed')]

        for filename in sorted(files):
            file_path = os.path.join(QUEUE_DIR, filename)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                pending.append({
                    "filename": filename,
                    "content": content[:500],
                    "full_path": file_path
                })
            except Exception as e:
                log(f"读取待推文件失败: {filename}, {e}", "WARNING")
    except Exception as e:
        log(f"检查队列失败: {e}", "ERROR")

    return pending


# =====================================================
# 主函数入口
# =====================================================

def main():
    """主函数（一次性运行模式，供 OpenClaw 端调用）"""
    log("=" * 50)
    log(f"推送守护进程启动(平台: {PLATFORM})")

    os.makedirs(QUEUE_DIR, exist_ok=True)
    os.makedirs(PUSHED_DIR, exist_ok=True)

    # 检查一次推送队列（不循环，单次执行）
    try:
        check_and_push()
    except Exception as e:
        log(f"推送守护进程异常退出: {e}", "ERROR")


if __name__ == "__main__":
    # =====================================================
    # push_daemon_v2.py 支持三种运行模式:
    #
    # 模式1: --check-only
    #   仅检查队列状态，输出 JSON 格式的待推文件列表（文件名+内容预览+路径）
    #   用途: Hermes cron job 第0步"检查队列残留"调用
    #
    # 模式2: --mark-pushed <filename>
    #   将队列文件移动到 pushed/ 目录，完成归档
    #   用途: Hermes cron job 第5步"标记已推送"调用
    #   注意: Hermes 端 send_message 由 cron agent 自己调，daemon 只负责输出 JSON
    #         真正发送成功后，由 agent 调用本命令做归档
    #
    # 模式3: 无参数（默认）
    #   执行完整推送流程：检查队列 → 输出 JSON → 等待 agent 发送 → 归档
    #   用途: OpenClaw 端使用（小龙独占，daemon 直接调 openclaw CLI 发送）
    # =====================================================

    if "--check-only" in sys.argv:
        # 模式1: 仅检查队列，不推送
        # 返回 JSON: [{"filename": "...", "content": "...", "full_path": "..."}]
        pending = check_queue_only()
        if pending:
            print(json.dumps(pending, ensure_ascii=False))
        sys.exit(0)

    if "--mark-pushed" in sys.argv:
        # 模式2: 标记指定文件已推送（归档到 pushed/）
        # 参数: <filename> 为队列目录中的文件名（如 noon_20260514_1202.txt）
        # 流程: 读取原文件内容 → 写入 pushed/<name>.pushed → 删除原文件
        argv_idx = sys.argv.index("--mark-pushed")
        if argv_idx + 1 < len(sys.argv):
            filename = sys.argv[argv_idx + 1]
            success = mark_pushed(filename)
            sys.exit(0 if success else 1)
        else:
            log("错误: --mark-pushed 需要指定文件名", "ERROR")
            sys.exit(1)

    main()  # 模式3: 完整推送流程（OpenClaw 端）
