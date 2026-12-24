#!/usr/bin/env python3
"""
Mem0 Core - 记忆存储核心模块
支持 FAISS 向量检索 + SQLite 数据库
"""

import json
import os
import uuid
import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional

# 从配置导入
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mem0_config import HISTORY_DB_PATH, USER_ID, SKILL_DIR

# FAISS 相关导入
try:
    import faiss
    import numpy as np
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

# 嵌入模型缓存
_embedding_model = None

def _get_embedding_model():
    """获取嵌入模型（单例模式，首次加载后缓存）"""
    global _embedding_model
    if _embedding_model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception:
            _embedding_model = False
    return _embedding_model

def _generate_vector_with_model(text: str) -> List[float]:
    """使用 sentence-transformers 生成文本向量"""
    model = _get_embedding_model()
    if model is False:
        return _generate_vector_with_hash(text)
    try:
        return model.encode(text).tolist()
    except Exception:
        return _generate_vector_with_hash(text)

def _generate_vector_with_hash(text: str) -> List[float]:
    """使用 MD5 哈希生成文本向量（降级方案，扩展到384维）"""
    import hashlib
    vector = []
    seed = text.encode()
    for i in range(48):
        hash_val = hashlib.md5(seed + str(i).encode()).digest()
        for j in range(0, 16, 2):
            vector.append(int.from_bytes(hash_val[j:j+2], 'big') / 65535.0)
    return vector[:384]


class Mem0Core:
    """记忆存储核心类 - 支持FAISS向量检索"""

    def __init__(self):
        self.db_path = HISTORY_DB_PATH
        self.data_dir = os.path.join(SKILL_DIR, "data")
        self.faiss_index_path = os.path.join(self.data_dir, "faiss_index")
        self.sqlite_path = os.path.join(self.data_dir, "mem0_memory.db")
        
        # 初始化存储
        self._ensure_db_exists()
        self._ensure_faiss_index()
        self._ensure_sqlite()

    def _ensure_db_exists(self):
        """确保JSON数据库文件存在"""
        if not os.path.exists(self.db_path):
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump({"memories": []}, f, ensure_ascii=False, indent=2)

    def _ensure_faiss_index(self):
        """确保FAISS向量索引存在"""
        os.makedirs(self.faiss_index_path, exist_ok=True)
        
        index_file = os.path.join(self.faiss_index_path, "index.bin")
        if not os.path.exists(index_file):
            # 创建空的FAISS索引（384维向量，使用all-MiniLM-L6-v2）
            if FAISS_AVAILABLE:
                self._create_empty_faiss_index()

    def _create_empty_faiss_index(self):
        """创建空的FAISS索引"""
        if not FAISS_AVAILABLE:
            return
            
        dimension = 384  # all-MiniLM-L6-v2 的输出维度
        index = faiss.IndexFlatL2(dimension)
        index_file = os.path.join(self.faiss_index_path, "index.bin")
        faiss.write_index(index, index_file)

    def _ensure_sqlite(self):
        """确保SQLite数据库存在"""
        os.makedirs(os.path.dirname(self.sqlite_path), exist_ok=True)
        
        conn = sqlite3.connect(self.sqlite_path)
        cursor = conn.cursor()
        
        # 创建记忆表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                metadata TEXT
            )
        ''')
        
        conn.commit()
        conn.close()

    def _load_db(self) -> Dict:
        """加载JSON数据库"""
        try:
            with open(self.db_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {"memories": []}

    def _save_db(self, data: Dict):
        """保存到JSON数据库"""
        with open(self.db_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _save_to_sqlite(self, memory: Dict):
        """保存到SQLite数据库"""
        conn = sqlite3.connect(self.sqlite_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO memories 
            (id, content, user_id, created_at, metadata)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            memory["id"],
            memory["content"],
            memory["user_id"],
            memory["created_at"],
            json.dumps(memory["metadata"]) if memory["metadata"] else None
        ))
        
        conn.commit()
        conn.close()

    def add_memory(self, content: str, metadata: dict = None) -> Dict:
        """添加记忆"""
        data = self._load_db()

        memory = {
            "id": str(uuid.uuid4()),
            "content": content,
            "user_id": USER_ID,
            "created_at": datetime.now().isoformat(),
            "metadata": metadata or {}
        }

        data["memories"].append(memory)
        self._save_db(data)
        self._save_to_sqlite(memory)

        # 更新FAISS索引
        self._update_faiss_index(memory)

        return memory

    def _update_faiss_index(self, memory: Dict):
        """更新FAISS向量索引"""
        if not FAISS_AVAILABLE:
            return
            
        try:
            # 生成向量（简化版本，实际应使用嵌入模型）
            vector = self._generate_vector(memory["content"])
            
            index_file = os.path.join(self.faiss_index_path, "index.bin")
            index = faiss.read_index(index_file)
            index.add(np.array([vector], dtype=np.float32))
            faiss.write_index(index, index_file)
        except Exception as e:
            # FAISS更新失败不影响主流程
            pass

    def _generate_vector(self, text: str) -> List[float]:
        """生成文本向量（优先使用 sentence-transformers，降级到 MD5）"""
        return _generate_vector_with_model(text)

    def search_memories(self, query: str, limit: int = 3) -> List[Dict]:
        """搜索相关记忆"""
        data = self._load_db()
        memories = data.get("memories", [])

        if not query:
            return memories[:limit]

        # 优先使用FAISS检索
        if FAISS_AVAILABLE:
            return self._search_with_faiss(query, limit)
        
        # 降级到关键词匹配
        return self._search_with_keywords(query, limit)

    def _search_with_faiss(self, query: str, limit: int = 3) -> List[Dict]:
        """使用FAISS向量检索"""
        try:
            index_file = os.path.join(self.faiss_index_path, "index.bin")
            if not os.path.exists(index_file):
                return self._search_with_keywords(query, limit)

            index = faiss.read_index(index_file)
            
            if index.ntotal == 0:
                return []

            # 生成查询向量
            query_vector = np.array([self._generate_vector(query)], dtype=np.float32)
            
            # 搜索
            distances, indices = index.search(query_vector, limit)
            
            # 获取结果
            data = self._load_db()
            memories = data.get("memories", [])
            
            results = []
            for i in range(len(indices[0])):
                idx = indices[0][i]
                if idx < len(memories):
                    results.append(memories[idx])
            
            return results
        except Exception:
            # FAISS检索失败，降级到关键词匹配
            return self._search_with_keywords(query, limit)

    def _search_with_keywords(self, query: str, limit: int = 3) -> List[Dict]:
        """使用关键词匹配搜索"""
        data = self._load_db()
        memories = data.get("memories", [])

        # 提取查询关键词
        query_keywords = self._extract_keywords(query)

        # 计算匹配得分
        scored_memories = []
        for memory in memories:
            score = self._calculate_match_score(query_keywords, memory["content"])
            if score > 0:
                scored_memories.append((score, memory))

        # 按得分排序
        scored_memories.sort(key=lambda x: x[0], reverse=True)

        # 返回前N条
        return [m for _, m in scored_memories[:limit]]

    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词"""
        import re

        text_lower = text.lower()

        # 1. 按空格、标点分割
        keywords = re.split(r'[\s,，。！？、；：""''（）【】]+', text_lower)
        keywords = [k.strip() for k in keywords if k.strip()]

        # 2. 提取中文连续片段（2-4字）
        chinese_pattern = re.findall(r'[\u4e00-\u9fa5]{2,4}', text_lower)
        keywords.extend(chinese_pattern)

        # 3. 合并去重
        keywords = list(set(keywords))

        return keywords

    def _calculate_match_score(self, query_keywords: List[str], content: str) -> float:
        """计算匹配得分"""
        content_lower = content.lower()
        matched_count = 0

        # 统计匹配的关键词数量
        for keyword in query_keywords:
            if keyword in content_lower:
                matched_count += 1

        # 计算匹配比例
        if not query_keywords:
            return 0

        score = matched_count / len(query_keywords)

        # 如果完整查询也匹配，额外加分
        if ' '.join(query_keywords) in content_lower or ''.join(query_keywords) in content_lower:
            score = min(1.0, score + 0.2)

        return score

    def get_all_memories(self) -> List[Dict]:
        """获取所有记忆"""
        data = self._load_db()
        return data.get("memories", [])

    def delete_memory(self, memory_id: str) -> bool:
        """删除指定记忆"""
        data = self._load_db()
        original_length = len(data["memories"])
        data["memories"] = [m for m in data["memories"] if m["id"] != memory_id]

        if len(data["memories"]) < original_length:
            self._save_db(data)
            
            # 同步删除SQLite中的记录
            conn = sqlite3.connect(self.sqlite_path)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM memories WHERE id = ?', (memory_id,))
            conn.commit()
            conn.close()
            
            return True
        return False


# 全局实例
_core = None

def get_core() -> Mem0Core:
    """获取核心实例"""
    global _core
    if _core is None:
        _core = Mem0Core()
    return _core
