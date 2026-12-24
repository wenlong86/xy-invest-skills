#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: PROJ-001_big_cleanup_scanner_v2.py
# MIGRATED_AT: 2026-06-07
# ========================================

"""
大扫除扫描器 v2 - PROJ-001成长性保障体系专项
作用：智能分析文件状态，包括有用性、重复性、版本、目录结构
"""

import os
import json
import hashlib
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


def calculate_file_hash(file_path):
    """计算文件hash"""
    try:
        with open(file_path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    except:
        return None


def find_similar_files(root, threshold=0.8):
    """查找相似文件（可能重复）"""
    print("\n🔍 扫描相似文件...")
    
    file_hashes = defaultdict(list)
    similar_groups = []
    
    for file in root.rglob("*"):
        if file.is_file() and file.suffix in ['.py', '.json', '.md', '.yaml', '.yml']:
            if "__pycache__" in str(file) or "venv" in str(file):
                continue
            
            file_hash = calculate_file_hash(file)
            if file_hash:
                file_hashes[file_hash].append(str(file.relative_to(root)))
    
    for file_hash, files in file_hashes.items():
        if len(files) > 1:
            similar_groups.append({
                'hash': file_hash,
                'files': files,
                'count': len(files)
            })
    
    print(f"  发现 {len(similar_groups)} 组相似/重复文件")
    return similar_groups


def find_version_files(root):
    """查找版本文件（如 .bak, .v1, .old, .orig等）"""
    print("\n🔍 扫描版本文件...")
    
    version_patterns = ['.bak', '.old', '.orig', '.v1', '.v2', '.v3', '.backup', '.tmp', '.swp']
    version_groups = defaultdict(list)
    
    for file in root.rglob("*"):
        if file.is_file():
            name = file.name
            for pattern in version_patterns:
                if pattern in name.lower():
                    base_name = name.lower().replace(pattern, '')
                    version_groups[base_name].append(str(file.relative_to(root)))
                    break
    
    version_files = [group for group in version_groups.values() if len(group) > 1]
    print(f"  发现 {len(version_files)} 组版本文件")
    return version_files


def analyze_directory_structure(root):
    """分析目录结构是否合理"""
    print("\n🔍 分析目录结构...")
    
    dirs = {}
    for dir_path in root.rglob("*"):
        if dir_path.is_dir():
            rel_path = str(dir_path.relative_to(root))
            if any(skip in rel_path for skip in ['__pycache__', '.git', 'venv', 'node_modules']):
                continue
            
            file_count = sum(1 for _ in dir_path.rglob('*') if _.is_file())
            dirs[rel_path] = {
                'file_count': file_count,
                'path': rel_path
            }
    
    # 找出可能有问题的目录
    problematic_dirs = []
    
    # 1. 文件过多的目录
    for dir_path, info in dirs.items():
        if info['file_count'] > 100:
            problematic_dirs.append({
                'type': 'too_many_files',
                'path': dir_path,
                'file_count': info['file_count'],
                'suggestion': '考虑拆分成子目录'
            })
    
    # 2. 空目录
    for dir_path, info in dirs.items():
        if info['file_count'] == 0:
            problematic_dirs.append({
                'type': 'empty_dir',
                'path': dir_path,
                'file_count': 0,
                'suggestion': '考虑删除或填充内容'
            })
    
    # 3. 深层嵌套目录
    depth = len(Path(dir_path).parts)
    if depth > 5:
        problematic_dirs.append({
            'type': 'too_deep',
            'path': dir_path,
            'depth': depth,
            'suggestion': '考虑扁平化目录结构'
        })
    
    print(f"  发现 {len(problematic_dirs)} 个可能有问题的目录")
    return problematic_dirs


def analyze_content_overlap(root):
    """分析内容重叠的文件"""
    print("\n🔍 分析内容重叠...")
    
    # 按文件类型分组
    files_by_type = defaultdict(list)
    
    for file in root.rglob("*"):
        if file.is_file() and file.suffix == '.md':
            if "__pycache__" in str(file) or "venv" in str(file):
                continue
            files_by_type[file.suffix].append(str(file.relative_to(root)))
    
    # 检测文档内容的重叠
    overlap_groups = []
    for file_type, files in files_by_type.items():
        if len(files) > 10:  # 同一类型文件过多
            overlap_groups.append({
                'type': file_type,
                'count': len(files),
                'files': files[:20],  # 只显示前20个
                'suggestion': f'考虑合并或建立索引'
            })
    
    print(f"  发现 {len(overlap_groups)} 个可能有内容重叠的类型")
    return overlap_groups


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


def classify_files(root):
    """对所有文件进行分类"""
    print("=" * 80)
    print("🔍 大扫除扫描 v2 - 智能分析...")
    print("=" * 80)
    
    recent_files = get_git_history_files(root, months=3)
    
    classification = {
        'ACTIVE': [],
        'ORPHANED': [],
        'VERSION_FILES': [],
        'SIMILAR_FILES': [],
        'PROBLEMATIC_DIRS': [],
        'CONTENT_OVERLAP': []
    }
    
    all_files = []
    skip_dirs = {'venv', '__pycache__', '.git', 'node_modules', '.venv', 'data/growth_tracking'}
    
    for file in root.rglob("*"):
        if file.is_file():
            rel_path = str(file.relative_to(root))
            
            if any(skip in rel_path for skip in skip_dirs):
                continue
            
            all_files.append({
                'path': rel_path,
                'absolute': str(file),
                'is_recent': rel_path in recent_files,
                'size': file.stat().st_size if file.exists() else 0
            })
            
            if not rel_path in recent_files:
                classification['ORPHANED'].append(rel_path)
            else:
                classification['ACTIVE'].append(rel_path)
    
    # 智能分析
    classification['VERSION_FILES'] = find_version_files(root)
    classification['SIMILAR_FILES'] = find_similar_files(root)
    classification['PROBLEMATIC_DIRS'] = analyze_directory_structure(root)
    classification['CONTENT_OVERLAP'] = analyze_content_overlap(root)
    
    return classification


def generate_report(classification):
    """生成分类报告"""
    root = get_project_root()
    today = datetime.now().strftime('%Y-%m-%d')
    report_path = root / 'data' / f'cleanup_analysis_{today}.json'
    
    report = {
        'generated_at': today,
        'version': 'v2',
        'summary': {
            'active_files': len(classification['ACTIVE']),
            'orphaned_files': len(classification['ORPHANED']),
            'version_file_groups': len(classification['VERSION_FILES']),
            'similar_file_groups': len(classification['SIMILAR_FILES']),
            'problematic_dirs': len(classification['PROBLEMATIC_DIRS']),
            'content_overlap_types': len(classification['CONTENT_OVERLAP'])
        },
        'classification': classification
    }
    
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print(f"\n📄 报告已生成: {report_path}")
    return report_path


def print_summary(classification):
    """打印摘要"""
    print("\n" + "=" * 80)
    print("📊 智能分析摘要")
    print("=" * 80)
    
    print(f"\n✅ 活跃文件（最近3个月有修改）: {len(classification['ACTIVE'])} 个")
    print(f"❌ 孤立文件（最近3个月无修改）: {len(classification['ORPHANED'])} 个")
    
    print(f"\n📦 版本文件分析: {len(classification['VERSION_FILES'])} 组")
    if classification['VERSION_FILES']:
        for group in classification['VERSION_FILES'][:3]:
            print(f"   - {group[0]} 等 {len(group)} 个版本")
    
    print(f"\n🔄 相似/重复文件: {len(classification['SIMILAR_FILES'])} 组")
    if classification['SIMILAR_FILES']:
        for group in classification['SIMILAR_FILES'][:3]:
            print(f"   - {group['files'][0]} 等 {group['count']} 个相似")
    
    print(f"\n📁 目录结构问题: {len(classification['PROBLEMATIC_DIRS'])} 个")
    if classification['PROBLEMATIC_DIRS']:
        for dir_info in classification['PROBLEMATIC_DIRS'][:5]:
            print(f"   - [{dir_info['type']}] {dir_info['path']}: {dir_info.get('suggestion', '')}")
    
    print(f"\n📝 内容重叠类型: {len(classification['CONTENT_OVERLAP'])} 种")
    if classification['CONTENT_OVERLAP']:
        for overlap in classification['CONTENT_OVERLAP'][:3]:
            print(f"   - {overlap['type']} 文件 {overlap['count']} 个: {overlap['suggestion']}")


def main():
    root = get_project_root()
    
    print("🧹 PROJ-001 大扫除扫描器 v2")
    print(f"项目路径: {root}")
    
    classification = classify_files(root)
    report_path = generate_report(classification)
    print_summary(classification)
    
    print("\n" + "=" * 80)
    print("📋 分析结论与建议：")
    print("=" * 80)
    print("""
1. 【孤立文件】需要判断：是有用但未提交Git？还是真的不需要了？
2. 【版本文件】需要判断：是保留历史版本？还是合并/删除？
3. 【相似文件】需要判断：是功能重复需要合并？还是各有用途？
4. 【目录结构】需要判断：是否需要重组？
5. 【内容重叠】需要判断：是否需要建立索引或合并文档？
    """)


if __name__ == "__main__":
    main()
