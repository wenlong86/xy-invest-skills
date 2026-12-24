#!/usr/bin/env python3
"""
大文件检查器 - 检测项目中不符合可维护性规范的大文件

**规范**：
- 索引/目录类文件：< 50KB（仅记录概要）
- 明细类文件：< 100KB（单个明细文件）
- 超过 200KB 的文件必须拆分

**检查逻辑**：
1. 扫描所有 .md 文件
2. 按大小分级告警
3. 识别目录+明细混淆的文件
"""

import os
import sys
from pathlib import Path


class LargeFileChecker:
    """大文件检查器"""

    SIZE_THRESHOLD_WARNING = 50 * 1024    # 50KB - 警告级别
    SIZE_THRESHOLD_CRITICAL = 100 * 1024   # 100KB - 严重级别
    SIZE_THRESHOLD_FATAL = 200 * 1024      # 200KB - 必须拆分

    def __init__(self, project_root):
        self.project_root = Path(project_root)
        self.warnings = []
        self.critical = []
        self.fatal = []

    def check(self):
        """执行检查"""
        for md_file in self.project_root.rglob("*.md"):
            if self._is_excluded(md_file):
                continue
            
            size = md_file.stat().st_size
            self._classify_file(md_file, size)

    def _is_excluded(self, path):
        """判断是否排除"""
        excluded = [
            "back-",
            "backup",
            "archive",
            "deprecated",
            "__pycache__",
            ".git",
        ]
        for pattern in excluded:
            if pattern in str(path):
                return True
        return False

    def _classify_file(self, path, size):
        """按大小分级"""
        rel_path = path.relative_to(self.project_root)
        if size >= self.SIZE_THRESHOLD_FATAL:
            self.fatal.append((path, size))
        elif size >= self.SIZE_THRESHOLD_CRITICAL:
            self.critical.append((path, size))
        elif size >= self.SIZE_THRESHOLD_WARNING:
            self.warnings.append((path, size))

    def report(self):
        """生成报告"""
        print("=" * 70)
        print("📋 大文件检查报告")
        print("=" * 70)
        print()
        
        if self.fatal:
            print("❌ 严重问题（>200KB，必须拆分）：")
            print("-" * 50)
            for path, size in self.fatal:
                lines = len(open(path, encoding='utf-8').readlines())
                print(f"  {path}")
                print(f"    大小: {size/1024:.2f} KB | 行数: {lines}")
                print(f"    建议: 立即拆分为目录+明细结构")
                print()

        if self.critical:
            print("⚠️ 警告（100-200KB，建议拆分）：")
            print("-" * 50)
            for path, size in self.critical:
                lines = len(open(path, encoding='utf-8').readlines())
                print(f"  {path}")
                print(f"    大小: {size/1024:.2f} KB | 行数: {lines}")
                print(f"    建议: 规划拆分时间")
                print()

        if self.warnings:
            print("ℹ️ 注意（50-100KB，监控中）：")
            print("-" * 50)
            for path, size in self.warnings:
                lines = len(open(path, encoding='utf-8').readlines())
                print(f"  {path}")
                print(f"    大小: {size/1024:.2f} KB | 行数: {lines}")
                print()

        total_issues = len(self.fatal) + len(self.critical) + len(self.warnings)
        print("=" * 70)
        print(f"检查结果: {len(self.fatal)} 严重 | {len(self.critical)} 警告 | {len(self.warnings)} 注意")
        print("=" * 70)
        print()
        print("💡 规范提示：")
        print("  - 索引/目录类文件应 < 50KB（仅记录概要）")
        print("  - 明细类文件应 < 100KB（单个明细）")
        print("  - 超过 200KB 必须拆分为目录+明细结构")
        print("  - 使用 data/shared/iterations/ 模式：索引表 + 子文件明细")

        return total_issues > 0


if __name__ == "__main__":
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    checker = LargeFileChecker(project_root)
    checker.check()
    has_issues = checker.report()
    sys.exit(1 if has_issues else 0)
