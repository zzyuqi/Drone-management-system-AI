"""
知识库模块
支持基于关键词和相似度的知识检索
"""
import json
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class KnowledgeItem:
    """知识库条目"""
    id: str
    question: str
    answer: str
    keywords: List[str]
    category: str = ""


class KnowledgeBase:
    """知识库管理类"""

    def __init__(self, data_file: str = "knowledge_data.json"):
        self.data_file = data_file
        self.items: List[KnowledgeItem] = []
        self._load()

    def _load(self):
        """加载知识库数据"""
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for item in data.get("knowledge_base", []):
                    self.items.append(KnowledgeItem(
                        id=item.get("id", ""),
                        question=item.get("question", ""),
                        answer=item.get("answer", ""),
                        keywords=item.get("keywords", []),
                        category=item.get("category", "")
                    ))
        except FileNotFoundError:
            self.items = []
        except json.JSONDecodeError:
            self.items = []

    def _calculate_score(self, query: str, item: KnowledgeItem) -> float:
        """
        计算查询与知识条目的匹配分数

        Args:
            query: 用户查询
            item: 知识条目

        Returns:
            匹配分数 (0-1)
        """
        query_lower = query.lower()
        score = 0.0

        # 1. 检查问题是否包含查询词
        question_words = set(re.findall(r'\w+', item.question.lower()))
        query_words = set(re.findall(r'\w+', query_lower))

        # 词重叠分数
        if query_words:
            overlap = question_words & query_words
            word_score = len(overlap) / len(query_words)
            score += word_score * 0.4

        # 2. 检查关键词匹配
        keyword_matches = 0
        for keyword in item.keywords:
            if keyword.lower() in query_lower:
                keyword_matches += 1
        if item.keywords:
            keyword_score = keyword_matches / len(item.keywords)
            score += keyword_score * 0.4

        # 3. 完整包含查询
        if query_lower in item.question.lower():
            score += 0.2

        return min(score, 1.0)

    def search(self, query: str, top_k: int = 3, threshold: float = 0.1) -> List[Tuple[KnowledgeItem, float]]:
        """
        搜索知识库

        Args:
            query: 用户查询
            top_k: 返回前 k 条结果
            threshold: 最低匹配分数阈值

        Returns:
            匹配的知识条目列表，按分数降序排列
        """
        results = []

        for item in self.items:
            score = self._calculate_score(query, item)
            if score >= threshold:
                results.append((item, score))

        # 按分数降序排序
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:top_k]

    def get_relevant_context(self, query: str, max_contexts: int = 3) -> str:
        """
        获取相关的知识上下文，用于填充到 prompt 中

        Args:
            query: 用户查询
            max_contexts: 最大上下文数量

        Returns:
            格式化的知识上下文字符串
        """
        results = self.search(query, top_k=max_contexts, threshold=0.1)

        if not results:
            return ""

        context_parts = ["【相关知识】"]
        for item, score in results:
            context_parts.append(f"\n问: {item.question}")
            context_parts.append(f"答: {item.answer}")

        return "\n".join(context_parts)

    def add_knowledge(self, question: str, answer: str, keywords: List[str] = None, category: str = ""):
        """
        添加知识条目

        Args:
            question: 问题
            answer: 答案
            keywords: 关键词列表
            category: 分类
        """
        keywords = keywords or self._extract_keywords(question)

        new_id = str(len(self.items) + 1)
        self.items.append(KnowledgeItem(
            id=new_id,
            question=question,
            answer=answer,
            keywords=keywords,
            category=category
        ))

    def _extract_keywords(self, text: str) -> List[str]:
        """从文本中提取关键词"""
        # 简单实现：提取长度大于2的词
        words = re.findall(r'\w{2,}', text)
        # 去除常见停用词
        stopwords = {'的', '是', '在', '了', '和', '与', '或', '等', '以及', '对于', '关于'}
        return list(set(word for word in words if word not in stopwords))

    def save(self):
        """保存知识库到文件"""
        data = {
            "knowledge_base": [
                {
                    "id": item.id,
                    "question": item.question,
                    "answer": item.answer,
                    "keywords": item.keywords,
                    "category": item.category
                }
                for item in self.items
            ]
        }

        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


# 全局知识库实例
_kb: Optional[KnowledgeBase] = None


def get_knowledge_base() -> KnowledgeBase:
    """获取或创建知识库实例"""
    global _kb
    if _kb is None:
        _kb = KnowledgeBase()
    return _kb
