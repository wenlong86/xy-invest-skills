#!/usr/bin/env python3
"""
打包向阳投资大脑技能包
"""

import os
import zipfile
from datetime import datetime

def pack_skill():
    """打包技能"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    skill_dir = os.path.abspath(os.path.join(script_dir, "..", ".."))
    parent_dir = os.path.dirname(skill_dir)
    
    # ZIP文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    zip_filename = os.path.join(parent_dir, f"xy-investment-brain_{timestamp}.zip")
    
    # 排除的目录和文件
    exclude_dirs = {
        'backup', 'logs', 'push_queue', 'pushed', '__pycache__', 
        'node_modules', '.git', 'deprecated'
    }
    
    exclude_files = {'.pyc', '.pyo', '.pyd', '.DS_Store', 'Thumbs.db'}
    
    print(f"🌻 打包向阳投资大脑技能包")
    print(f"源目录: {skill_dir}")
    print(f"目标文件: {zip_filename}")
    print("="*60)
    
    file_count = 0
    total_size = 0
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(skill_dir):
            # 过滤排除的目录
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            for file in files:
                # 过滤排除的文件
                if any(file.endswith(ext) for ext in exclude_files):
                    continue
                
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, skill_dir)
                
                zipf.write(file_path, arcname)
                file_count += 1
                total_size += os.path.getsize(file_path)
    
    zip_size = os.path.getsize(zip_filename)
    
    print(f"\n✅ 打包完成")
    print(f"文件数量: {file_count}个")
    print(f"原始大小: {total_size / 1024 / 1024:.2f}MB")
    print(f"压缩大小: {zip_size / 1024 / 1024:.2f}MB")
    print(f"压缩率: {(1 - zip_size / total_size) * 100:.1f}%")
    print(f"\nZIP文件: {zip_filename}")
    
    return zip_filename

if __name__ == "__main__":
    pack_skill()
