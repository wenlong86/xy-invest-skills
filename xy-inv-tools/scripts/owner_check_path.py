#!/usr/bin/env python3
"""
Owner日常巡检工具：分角色目录越界检查

目录原则：
✅ 配置文件公共区：config/shared/*
✅ 角色子目录：data/{openclaw,hermes,trae}/*  logs/{openclaw,hermes,trae}/*
❌ 根目录越界：data/*.json logs/*.log (不是角色子目录) 两端both added冲突
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def check_path_violation():
    """检查待提交文件是否有目录越界"""
    import subprocess
    result = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True, cwd=SKILL_DIR)
    files = []
    for line in result.stdout.split('\n'):
        if line.strip():
            status = line[:2]
            fpath = line[3:].strip()
            if not fpath: continue
            if fpath.startswith('data/') and not (fpath.startswith('data/openclaw/') or fpath.startswith('data/hermes/') or fpath.startswith('data/trae/') or fpath.startswith('data/shared/')):
                if '/' in fpath[5:]:  
                    pass
                else:  
                    files.append((status, fpath, '⚠️  data/根目录文件（建议放入data/{openclaw,hermes,trae}）'))
            if fpath.startswith('logs/') and not (fpath.startswith('logs/openclaw/') or fpath.startswith('logs/hermes/') or fpath.startswith('logs/trae/')):
                files.append((status, fpath, '⚠️  logs根目录文件（建议放入logs/{openclaw,hermes,trae}）'))
    return files

if __name__ == '__main__':
    print("="*70)
    print("🌳 小树Owner工具：分角色目录越界检查")
    print("="*70)
    print(f"检查目录: {SKILL_DIR}")
    print()
    violations = check_path_violation()
    if violations:
        print(f"❌ 发现 {len(violations)} 个目录越界：")
        for v in violations:
            print(f"  [{v[0]}] {v[1]}  → {v[2]}")
        print()
        print("导致git both added冲突根因：")
        print("  小龙 PLATFORM=openclaw 写logs/run_push_daemon.log")
        print("  小马 PLATFORM=hermes 写logs/run_push_daemon.log")
        print("  两端各提交同路径同文件名 → both added冲突！")
        print()
        print("✅ 正确写法：from modules.core.path_config import LOGS_PATH, DATA_PATH")
        print("   os.path.join(LOGS_PATH, 'run_push_daemon.log') → logs/openclaw/run_push_daemon.log")
        sys.exit(1)
    else:
        print("✅ 0个目录越界 分角色目录合规")
        sys.exit(0)
