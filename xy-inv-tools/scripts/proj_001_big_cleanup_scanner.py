#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: PROJ-001_big_cleanup_scanner.py
# MIGRATED_AT: 2026-06-07
# ========================================

"""
大扫除扫描器 - PROJ-001成长性保障体系专项
作用：扫描项目文件，判断哪些是有用的、哪些是孤立的
"""

import os
import json
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict


def get_project_root():
    """获取项目根目录"""
    current_dir = Path(__file__).resolve()
    while current_dir.name != 'xy-investment-brain' and current_dir.parent != current_dir:
        current_dir = current_dir.parent
    return current_dir


def scan_python_imports(root):
    """扫描Python文件的import引用"""
    imports = defaultdict(list)
    
    for py_file in root.rglob("*.py"):
        if "venv" in str(py_file) or "__pycache__" in str(py_file):
            continue
        
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('import ') or line.startswith('from '):
                    module = line.split()[1] if line.startswith('import') else line.split()[1]
                    module = module.split('.')[0]
                    imports[module].append(str(py_file))
        except:
            continue
    
    return imports


def scan_file_references(root):
    """扫描文件中对其他文件的引用"""
    references = defaultdict(list)
    
    patterns = [
        (r'from\s+(\S+)\s+import', 'py'),
        (r'import\s+(\S+)', 'py'),
        (r'from\s+["\'](\./[^"\']+)["\']', 'py'),
        (r'from\s+["\']([^"\']+)["\']\s+import', 'py'),
    ]
    
    for pattern, ext in patterns:
        import re
        try:
            for file in root.rglob(f"*.{ext}"):
                if "__pycache__" in str(file):
                    continue
                
                try:
                    with open(file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    matches = re.findall(pattern, content)
                    for match in matches:
                        ref_file = match.replace('.', '/')
                        for possible_ext in ['.py', '.json', '.md']:
                            if Path(ref_file + possible_ext).exists():
                                references[str(file)].append(ref_file + possible_ext)
                                break
                except:
                    continue
        except:
            continue
    
    return references


def get_git_history_files(root, months=3):
    """获取Git历史中最近修改的文件"""
    cutoff_date = datetime.now() - timedelta(days=months * 30)
    
    try:
        result = subprocess.run(
            ['git', 'log', f'--since={cutoff_date.strftime("%Y-%m-%d")}', '--name-only', '--pretty=format:'],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        recent_files = set()
        for line in result.stdout.split('\n'):
            line = line.strip()
            if line and not line.startswith('commit ') and '|' not in line:
                recent_files.add(line)
        
        return recent_files
    except:
        return set()


def load_critical_files():
    """加载关键文件清单"""
    root = get_project_root()
    config_path = root / 'config' / 'projects' / 'PROJ-001_big_cleanup_config.json'
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return set(config.get('critical_files', {}).get('files', []))
    except:
        return set()


def classify_files(root):
    """对所有文件进行分类"""
    print("=" * 80)
    print("🔍 大扫除扫描 - 开始分析文件...")
    print("=" * 80)
    
    critical_files = load_critical_files()
    recent_files = get_git_history_files(root, months=3)
    
    print(f"\n📊 统计数据：")
    print(f"  - 关键文件清单: {len(critical_files)} 个")
    print(f"  - Git历史中最近修改: {len(recent_files)} 个")
    
    classification = {
        'ACTIVE': [],
        'STALE': [],
        'ORPHANED': [],
        'CRITICAL': []
    }
    
    # 扫描所有文件
    all_files = []
    skip_dirs = {'venv', '__pycache__', '.git', 'node_modules', '.venv', 'data/growth_tracking'}
    
    for file in root.rglob("*"):
        if file.is_file():
            rel_path = str(file.relative_to(root))
            
            # 跳过不需要扫描的目录
            if any(skip in rel_path for skip in skip_dirs):
                continue
            
            all_files.append({
                'path': rel_path,
                'absolute': str(file),
                'is_recent': rel_path in recent_files,
                'is_critical': any(cf in rel_path for cf in critical_files),
                'size': file.stat().st_size if file.exists() else 0
            })
    
    print(f"  - 待扫描文件总数: {len(all_files)} 个")
    
    # 简化判断：只根据Git历史和关键清单判断
    for file_info in all_files:
        if file_info['is_critical']:
            classification['CRITICAL'].append(file_info)
        elif file_info['is_recent']:
            classification['ACTIVE'].append(file_info)
        else:
            classification['ORPHANED'].append(file_info)
    
    return classification


def generate_report(classification):
    """生成分类报告"""
    root = get_project_root()
    today = datetime.now().strftime('%Y-%m-%d')
    report_path = root / 'data' / f'cleanup_candidates_{today}.json'
    
    report = {
        'generated_at': today,
        'summary': {
            'active': len(classification['ACTIVE']),
            'stale': len(classification['STALE']),
            'orphaned': len(classification['ORPHANED']),
            'critical': len(classification['CRITICAL'])
        },
        'files': classification
    }
    
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print(f"\n📄 报告已生成: {report_path}")
    return report_path


def print_summary(classification):
    """打印摘要"""
    print("\n" + "=" * 80)
    print("📊 文件分类摘要")
    print("=" * 80)
    
    print(f"\n✅ ACTIVE (活跃文件 - 保留): {len(classification['ACTIVE'])} 个")
    if classification['ACTIVE']:
        for f in classification['ACTIVE'][:5]:
            print(f"   - {f['path']}")
        if len(classification['ACTIVE']) > 5:
            print(f"   ... 还有 {len(classification['ACTIVE']) - 5} 个")
    
    print(f"\n🔒 CRITICAL (关键文件 - 永不删除): {len(classification['CRITICAL'])} 个")
    if classification['CRITICAL']:
        for f in classification['CRITICAL'][:5]:
            print(f"   - {f['path']}")
    
    print(f"\n❌ ORPHANED (孤立文件 - 待认领/可删除): {len(classification['ORPHANED'])} 个")
    if classification['ORPHANED']:
        for f in classification['ORPHANED'][:10]:
            print(f"   - {f['path']}")
        if len(classification['ORPHANED']) > 10:
            print(f"   ... 还有 {len(classification['ORPHANED']) - 10} 个")
    
    print(f"\n⚠️ STALE (陈旧文件 - 待认领): {len(classification['STALE'])} 个")
    if classification['STALE']:
        for f in classification['STALE'][:5]:
            print(f"   - {f['path']}")


def main():
    root = get_project_root()
    
    print("🧹 PROJ-001 大扫除扫描器")
    print(f"项目路径: {root}")
    
    classification = classify_files(root)
    report_path = generate_report(classification)
    print_summary(classification)
    
    print("\n" + "=" * 80)
    print("📋 下一步操作：")
    print("=" * 80)
    print("1. 小龙认领：查看 ORPHANED 列表，选择需要保留的")
    print("2. 小马认领：查看 ORPHANED 列表，选择需要保留的")
    print("3. 小树确认：两轮认领后，删除仍未被认领的文件")
    print("4. 向阳审批：最终确认删除列表")
    print("\n⚠️ 重要：绝不删除 CRITICAL 文件！")


if __name__ == "__main__":
    main()
