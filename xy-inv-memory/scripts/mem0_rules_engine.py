import os
import re
import sys
import json
from datetime import datetime

MEMORY_DIR = os.path.dirname(os.path.abspath(__file__))
CHAT_RECORDS_DIR = os.path.join(MEMORY_DIR, 'chat_records')
CONFIG_FILE = os.path.join(MEMORY_DIR, 'config.json')
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(MEMORY_DIR))))
PROJECT_MEMORY_FILE = os.path.join(PROJECT_ROOT, 'MEMORY.md')
BRAIN_MEMORY_FILE = os.path.join(os.path.dirname(os.path.dirname(MEMORY_DIR)), 'xy-inv-memory', 'data', 'MEMORY.md')

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        'settings': {'auto_save': True, 'retention_days': 90},
        'triggers': {'keywords': {'immediate_save': ['记住', '记得', '别忘记']}}
    }

def load_memory():
    memory = {
        'role_info': '',
        'user_preferences': [],
        'important_decisions': [],
        'work_progress': [],
        'lessons_learned': [],
        'recent_chat_records': []
    }
    
    memory['role_info'] = _load_project_memory()
    brain_memory = _load_brain_memory()
    memory['user_preferences'] = brain_memory.get('user_preferences', [])
    memory['important_decisions'] = brain_memory.get('important_decisions', [])
    memory['work_progress'] = brain_memory.get('work_progress', [])
    memory['lessons_learned'] = brain_memory.get('lessons_learned', [])
    memory['recent_chat_records'] = _load_recent_chat_records()
    
    return memory

def _load_project_memory():
    if os.path.exists(PROJECT_MEMORY_FILE):
        with open(PROJECT_MEMORY_FILE, 'r', encoding='utf-8') as f:
            return f.read()
    return ''

def _load_brain_memory():
    memory = {
        'user_preferences': [],
        'important_decisions': [],
        'work_progress': [],
        'lessons_learned': []
    }
    
    if os.path.exists(BRAIN_MEMORY_FILE):
        with open(BRAIN_MEMORY_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
            
        pref_section = re.search(r'### 3\. 用户偏好记忆(.*?)(?=\n### \d|$)', content, re.DOTALL)
        if pref_section:
            lines = pref_section.group(1).split('\n')
            for line in lines:
                if '|' in line and '偏好类型' not in line and '---' not in line:
                    parts = line.split('|')
                    if len(parts) >= 3:
                        memory['user_preferences'].append(parts[2].strip())
        
        memory['work_progress'] = _extract_progress(content)
    
    return memory

def _extract_progress(content):
    progress = []
    lines = content.split('\n')
    for line in lines:
        if '专项任务' in line:
            line_clean = line.replace('\u2705', '[Done]').replace('\ud83d\udd04', '[WIP]').replace('\ud83d\udccb', '[Pending]')
            line_clean = line_clean.replace('✅', '[Done]').replace('🔄', '[WIP]').replace('📋', '[Pending]')
            progress.append(line_clean.strip())
    return progress

def _load_recent_chat_records(days=7):
    records = []
    if os.path.exists(CHAT_RECORDS_DIR):
        today = datetime.now()
        all_files = []
        for filename in os.listdir(CHAT_RECORDS_DIR):
            if filename.endswith('.md'):
                try:
                    file_date = datetime.strptime(filename[:10], '%Y-%m-%d')
                    days_diff = (today - file_date).days
                    if days_diff <= days:
                        all_files.append((file_date, filename))
                except:
                    pass
        
        all_files.sort(reverse=True, key=lambda x: x[0])
        
        for file_date, filename in all_files[:5]:
            filepath = os.path.join(CHAT_RECORDS_DIR, filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                records.append(f"{filename[:10]}: {content[:150]}...")
    
    return records

def search_memory(query):
    memory = load_memory()
    results = []
    
    query_lower = query.lower()
    
    if query_lower in memory['role_info'].lower():
        results.append(('项目记忆', memory['role_info'][:300]))
    
    for pref in memory['user_preferences']:
        if query_lower in pref.lower():
            results.append(('用户偏好', pref))
    
    for decision in memory['important_decisions']:
        if query_lower in str(decision).lower():
            results.append(('重要决策', str(decision)))
    
    for progress in memory['work_progress']:
        if query_lower in progress.lower():
            results.append(('工作进展', progress))
    
    for record in memory['recent_chat_records']:
        if query_lower in record.lower():
            results.append(('对话记录', record))
    
    return results

def add_memory(memory_type, content, context=''):
    today = datetime.now().strftime('%Y-%m-%d')
    record_file = os.path.join(CHAT_RECORDS_DIR, f'{today}.md')
    
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    entry = f"\n\n## 新增记忆\n\n**类型**: {memory_type}\n**内容**: {content}\n**上下文**: {context}\n**时间**: {timestamp}"
    
    with open(record_file, 'a', encoding='utf-8') as f:
        f.write(entry)
    
    return True

def detect_trigger_keywords(message):
    config = load_config()
    triggers = config.get('triggers', {}).get('keywords', {})
    
    matched_triggers = []
    
    for trigger_type, keywords in triggers.items():
        for keyword in keywords:
            if keyword.lower() in message.lower():
                matched_triggers.append((trigger_type, keyword))
    
    return matched_triggers

def format_memory_summary():
    memory = load_memory()
    summary = []
    
    summary.append("## 当前记忆概览")
    
    if memory['user_preferences']:
        summary.append("\n### 用户偏好")
        for pref in memory['user_preferences']:
            summary.append(f"- {pref}")
    
    if memory['work_progress'][:5]:
        summary.append("\n### 近期进展")
        for progress in memory['work_progress'][:5]:
            summary.append(f"- {progress}")
    
    if memory['recent_chat_records']:
        summary.append("\n### 最近对话")
        for record in memory['recent_chat_records'][:3]:
            summary.append(f"- {record}")
    
    return '\n'.join(summary)

def on_conversation_start():
    memory = load_memory()
    config = load_config()
    
    if config.get('settings', {}).get('auto_load', True):
        print("[TRACE-MEMORY] 对话开始 - 自动加载记忆...")
        print(format_memory_summary())
        return memory
    return None

def on_message_received(message):
    triggers = detect_trigger_keywords(message)
    if triggers:
        print(f"[TRACE-MEMORY] 检测到触发词: {triggers}")
        
        for trigger_type, keyword in triggers:
            if trigger_type == 'immediate_save':
                print(f"[TRACE-MEMORY] 立即保存: {message}")
                add_memory('immediate', message)
    
    relevant_memory = search_memory(message)
    if relevant_memory:
        print(f"[TRACE-MEMORY] 找到相关记忆: {len(relevant_memory)} 条")
    
    return relevant_memory

def on_conversation_end(conversation_history):
    config = load_config()
    if config.get('settings', {}).get('auto_save', True):
        summary = summarize_conversation(conversation_history)
        add_memory('conversation_summary', summary)
        print("[TRACE-MEMORY] 对话结束 - 已保存对话摘要")

def summarize_conversation(messages):
    if not messages:
        return "无对话内容"
    
    summary = []
    for msg in messages[-5:]:
        summary.append(f"{msg.get('role', 'unknown')}: {msg.get('content', '')[:50]}")
    
    return "\n".join(summary)

if __name__ == '__main__':
    print("=== 记忆系统触发测试 ===")
    
    print("\n1. 模拟对话开始...")
    memory = on_conversation_start()
    
    print("\n2. 模拟接收消息...")
    test_message = "记住我喜欢简洁的回复"
    print(f"   消息: {test_message}")
    relevant = on_message_received(test_message)
    
    print("\n3. 模拟对话结束...")
    on_conversation_end([{'role': 'user', 'content': test_message}])
    
    print("\n=== 测试完成 ===")