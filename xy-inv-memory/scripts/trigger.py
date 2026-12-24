#!/usr/bin/env python3
"""
Trace Memory - 对话触发入口
Trae IDE 会在对话开始时自动调用此脚本
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mem0_rules_engine import load_memory, format_memory_summary, on_conversation_start, on_message_received

def main():
    if len(sys.argv) < 2:
        print("Usage: trigger.py <event> [message]")
        sys.exit(1)
    
    event = sys.argv[1]
    
    if event == "on_conversation_start":
        memory = on_conversation_start()
        if memory:
            print(format_memory_summary())
    
    elif event == "on_message_received":
        if len(sys.argv) >= 3:
            message = " ".join(sys.argv[2:])
            relevant = on_message_received(message)
            if relevant:
                print("\n--- 相关记忆 ---")
                for source, content in relevant:
                    print(f"- [{source}] {content}")
    
    elif event == "status":
        memory = load_memory()
        print(format_memory_summary())
    
    else:
        print(f"Unknown event: {event}")

if __name__ == "__main__":
    main()