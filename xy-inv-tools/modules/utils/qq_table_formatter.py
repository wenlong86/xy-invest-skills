#!/usr/bin/env python3
"""
QQ表格格式化工具
将Markdown表格转换为QQ支持的ASCII表格格式

问题背景：
- QQ机器人发送纯文本消息，不支持Markdown表格渲染
- 需要将Markdown表格转换为ASCII表格格式

解决方案：
- 使用ASCII字符（+、-、|）绘制表格边框
- 自动计算列宽，对齐内容
- 支持中英文混排
"""

import re
from typing import List, Tuple


def markdown_to_ascii_table(markdown_text: str) -> str:
    """
    将Markdown表格转换为ASCII表格
    
    Args:
        markdown_text: 包含Markdown表格的文本
    
    Returns:
        转换后的ASCII表格文本
    """
    lines = markdown_text.strip().split('\n')
    result_lines = []
    
    i = 0
    while i < len(lines):
        line = lines[i]
        
        # 检测表格开始（包含|的行）
        if '|' in line and i + 1 < len(lines) and '|' in lines[i + 1]:
            # 检查下一行是否是分隔符（如 |---|---|）
            next_line = lines[i + 1]
            if re.match(r'^\|[\s\-:]+\|', next_line):
                # 找到表格，提取表格内容
                table_lines = [line]
                j = i + 1
                while j < len(lines) and '|' in lines[j]:
                    table_lines.append(lines[j])
                    j += 1
                
                # 转换表格
                ascii_table = convert_table_to_ascii(table_lines)
                result_lines.append(ascii_table)
                i = j
                continue
        
        result_lines.append(line)
        i += 1
    
    return '\n'.join(result_lines)


def convert_table_to_ascii(table_lines: List[str]) -> str:
    """
    将Markdown表格行列表转换为ASCII表格
    
    Args:
        table_lines: Markdown表格行列表（包含分隔符行）
    
    Returns:
        ASCII表格文本
    """
    if not table_lines:
        return ""
    
    # 解析表格数据
    rows = []
    for line in table_lines:
        # 跳过分隔符行（如 |---|---|）
        if re.match(r'^\|[\s\-:]+\|', line):
            continue
        
        # 提取单元格内容
        cells = [cell.strip() for cell in line.split('|')]
        # 移除首尾空元素
        cells = [cell for cell in cells if cell or cells.index(cell) not in [0, len(cells) - 1]]
        
        if cells:
            rows.append(cells)
    
    if not rows:
        return ""
    
    # 计算每列最大宽度（考虑中文字符宽度）
    col_count = max(len(row) for row in rows)
    col_widths = [0] * col_count
    
    for row in rows:
        for i, cell in enumerate(row):
            if i < col_count:
                # 计算显示宽度（中文字符算2个宽度）
                cell_width = sum(2 if ord(c) > 127 else 1 for c in str(cell))
                col_widths[i] = max(col_widths[i], cell_width)
    
    # 最小宽度为3（至少能显示3个字符）
    col_widths = [max(w, 3) for w in col_widths]
    
    # 构建ASCII表格
    result = []
    
    # 上边框
    border = '+' + '+'.join('-' * (w + 2) for w in col_widths) + '+'
    result.append(border)
    
    # 表头（第一行）
    if rows:
        header = rows[0]
        header_cells = []
        for i, cell in enumerate(header):
            if i < col_count:
                # 计算填充空格（考虑中文字符宽度）
                cell_str = str(cell)
                cell_width = sum(2 if ord(c) > 127 else 1 for c in cell_str)
                padding = col_widths[i] - cell_width
                header_cells.append(f" {cell_str}{' ' * padding} ")
        result.append('|' + '|'.join(header_cells) + '|')
        
        # 表头分隔线（双线）
        header_border = '+' + '+'.join('=' * (w + 2) for w in col_widths) + '+'
        result.append(header_border)
    
    # 数据行
    for row in rows[1:]:
        data_cells = []
        for i in range(col_count):
            if i < len(row):
                cell = str(row[i])
                # 计算填充空格（考虑中文字符宽度）
                cell_width = sum(2 if ord(c) > 127 else 1 for c in cell)
                padding = col_widths[i] - cell_width
                data_cells.append(f" {cell}{' ' * padding} ")
            else:
                # 空单元格
                data_cells.append(' ' + ' ' * col_widths[i] + ' ')
        result.append('|' + '|'.join(data_cells) + '|')
    
    # 下边框
    result.append(border)
    
    return '\n'.join(result)


def format_simple_table(headers: List[str], rows: List[List[str]]) -> str:
    """
    生成简单的ASCII表格（直接输入数据）
    
    Args:
        headers: 表头列表
        rows: 数据行列表
    
    Returns:
        ASCII表格文本
    """
    # 合并表头和数据
    all_rows = [headers] + rows
    
    # 计算列数和列宽
    col_count = len(headers)
    col_widths = [0] * col_count
    
    for row in all_rows:
        for i, cell in enumerate(row):
            if i < col_count:
                cell_width = sum(2 if ord(c) > 127 else 1 for c in str(cell))
                col_widths[i] = max(col_widths[i], cell_width)
    
    # 最小宽度为3
    col_widths = [max(w, 3) for w in col_widths]
    
    # 构建表格
    result = []
    
    # 上边框
    border = '+' + '+'.join('-' * (w + 2) for w in col_widths) + '+'
    result.append(border)
    
    # 表头
    header_cells = []
    for i, cell in enumerate(headers):
        cell_str = str(cell)
        cell_width = sum(2 if ord(c) > 127 else 1 for c in cell_str)
        padding = col_widths[i] - cell_width
        header_cells.append(f" {cell_str}{' ' * padding} ")
    result.append('|' + '|'.join(header_cells) + '|')
    
    # 表头分隔线
    header_border = '+' + '+'.join('=' * (w + 2) for w in col_widths) + '+'
    result.append(header_border)
    
    # 数据行
    for row in rows:
        data_cells = []
        for i in range(col_count):
            if i < len(row):
                cell = str(row[i])
                cell_width = sum(2 if ord(c) > 127 else 1 for c in cell)
                padding = col_widths[i] - cell_width
                data_cells.append(f" {cell}{' ' * padding} ")
            else:
                data_cells.append(' ' + ' ' * col_widths[i] + ' ')
        result.append('|' + '|'.join(data_cells) + '|')
    
    # 下边框
    result.append(border)
    
    return '\n'.join(result)


# 测试示例
if __name__ == '__main__':
    # 测试Markdown表格转换
    markdown_table = """
| 标的 | 价格 | 涨跌幅 |
|------|------|--------|
| 腾讯控股 | 380.20 | +2.5% |
| 苹果 | 195.89 | +1.2% |
"""
    
    print("=== Markdown表格转换 ===")
    print(markdown_to_ascii_table(markdown_table))
    
    print("\n=== 直接生成表格 ===")
    headers = ["标的", "价格", "涨跌幅"]
    rows = [
        ["腾讯控股", "380.20", "+2.5%"],
        ["苹果", "195.89", "+1.2%"],
    ]
    print(format_simple_table(headers, rows))
