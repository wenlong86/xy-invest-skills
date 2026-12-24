#!/usr/bin/env python3
"""
专项任务状态检查 - 小马日常跟进任务检查
用途：读取ISSUES_TRACKER.md和ITERATION_TRACKER.md，输出任务状态摘要
cron: 每天 03:30 执行
"""

import sys
import os
import re
from datetime import datetime

def read_file(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"[ERROR] Cannot read {path}: {e}"

def parse_issues_tracker(content):
    """解析ISSUES_TRACKER.md"""
    issues = []
    # 匹配待处理问题
    pending = re.findall(r'### ISSUE-(\d+):(.+?)\n\n(.+?)(?=### |---|$)', content, re.DOTALL)
    for num, title, body in pending:
        status_match = re.search(r'状态：(.+)', body)
        priority_match = re.search(r'优先级：(.+)', body)
        issues.append({
            'id': f'ISSUE-{num}',
            'title': title.strip(),
            'status': status_match.group(1).strip() if status_match else '未知',
            'priority': priority_match.group(1).strip() if priority_match else '未知',
            'body': body.strip()[:200]
        })
    return issues

def parse_iteration_tracker堵塞项(content):
    """解析堵塞项"""
    blocks = []
    # 找堵塞项表格
    table_match = re.search(r'## 五、⚠️ 堵塞项(.+?)(?=## |$)', content, re.DOTALL)
    if table_match:
        table_content = table_match.group(1)
        rows = re.findall(r'\|\s*(BLOCK-\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|', table_content)
        for row in rows:
            blocks.append({
                'id': row[0],
                'problem': row[1].strip(),
                'root': row[2].strip(),
                'owner': row[3].strip(),
                'status': row[4].strip()
            })
    return blocks

def parse_iteration_tracker下一步(content):
    """解析ITERATION_TRACKER中的下一步"""
    next_steps = []
    # 找"下一步"段落
    next_match = re.search(r'\*\*下一步\*\*[：:](.+?)(?=\*\*|$)', content, re.DOTALL)
    if next_match:
        lines = next_match.group(1).strip().split('\n')
        for line in lines:
            if '✅' in line or '待' in line or '→' in line:
                next_steps.append(line.strip())
    return next_steps

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    issues_path = os.path.join(base_dir, 'docs/owner/规范_管理_问题跟踪闭环.md')
    iter_path = os.path.join(base_dir, 'references/ITERATION_TRACKER.md')
    
    print("=" * 60)
    print(f"🐴 小马日常跟进任务检查 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)
    
    # 读取文件
    issues_content = read_file(issues_path)
    iter_content = read_file(iter_path)
    
    # ISSUES_TRACKER
    print("\n📋 ISSUES_TRACKER 状态:")
    print("-" * 40)
    issues = parse_issues_tracker(issues_content)
    if issues:
        for issue in issues:
            print(f"  [{issue['id']}] {issue['title']}")
            print(f"       状态: {issue['status']} | 优先级: {issue['priority']}")
    else:
        print("  ✅ 无待处理问题")
    
    # 堵塞项
    print("\n🚧 ITERATION_TRACKER 堵塞项:")
    print("-" * 40)
    blocks = parse_iteration_tracker堵塞项(iter_content)
    if blocks:
        for block in blocks:
            emoji = "🟢" if "完成" in block['status'] or "已解决" in block['status'] else "🔴"
            print(f"  {emoji} [{block['id']}] {block['problem']}")
            print(f"       根因: {block['root']} | 负责: {block['owner']}")
    else:
        print("  ✅ 无堵塞项")
    
    # 下一步
    print("\n📌 下一步动作:")
    print("-" * 40)
    next_steps = parse_iteration_tracker下一步(iter_content)
    if next_steps:
        for step in next_steps:
            print(f"  • {step}")
    else:
        print("  ⚠️ 未找到明确的下一步记录")
    
    print("\n" + "=" * 60)
    print("检查完成")
    print("=" * 60)

if __name__ == "__main__":
    main()