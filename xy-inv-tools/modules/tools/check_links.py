#!/usr/bin/env python3
import os
import re

print("="*70)
print("🌳 系统性全链路导航检查报告")
print("="*70)
print()

md_files = {}
for root, dirs, files in os.walk("."):
    if ".git" in root or "_archive" in root:
        continue
    for f in files:
        if f.endswith(".md"):
            full_path = os.path.normpath(os.path.join(root, f))
            md_files[full_path] = os.path.dirname(full_path)

link_pattern = re.compile(r'\[([^\]]*)\]\(([^\)]+\.md[^)]*)\)')
problems = []
ok_links = 0

for source_file, source_dir in md_files.items():
    try:
        with open(source_file, 'r') as f:
            content = f.read()
    except:
        continue
    
    for match in link_pattern.finditer(content):
        link_text = match.group(1)
        link_target_raw = match.group(2)
        link_target = link_target_raw.split('#')[0]
        if not link_target:
            continue
        if link_target.startswith('http'):
            continue
            
        if link_target.startswith('/'):
            abs_target = os.path.normpath(link_target[1:])
        else:
            abs_target = os.path.normpath(os.path.join(source_dir, link_target))
        
        if abs_target not in md_files:
            if '.md' in link_target_raw:
                problems.append((source_file, link_text, link_target_raw, abs_target))
        else:
            ok_links += 1

print(f"✅ 检查文件: {len(md_files)} 个md文件")
print(f"✅ 导航正确: {ok_links} 个链接")
print(f"❌ 待修复导航: {len(problems)} 个链接")
print()

if problems:
    print("🔍 问题链接明细:")
    print("-"*70)
    for i, p in enumerate(problems[:15]):
        print(f"{i+1:2d}. 源文件: {p[0]}")
        print(f"    链接文字: {p[1][:40]}")
        print(f"    链接目标: {p[2]}")
        print(f"    找不到: {p[3]}")
        print()
    if len(problems) > 15:
        print(f"...还有{len(problems)-15}个问题链接待检查")
    print("-"*70)
else:
    print("🎉 所有导航链接100%正确！")

print()
print("="*70)
print("💡 导航修复标准（解决'光写名字不知道在哪里'的痛点）:")
print("="*70)
print("1. 前缀要带对: 顶级→二级 👉 加 docs/owner/xxx.md")
print("2. 反向要退级: 二级→顶级 👉 加 ../../README.md")
print("3. 跨目录要退对: docs/references→docs/collaboration 👉 ../collaboration/xxx.md")
print("4. 不要裸奔链接: 不要光写 [xxx文档] 没有路径前缀")
