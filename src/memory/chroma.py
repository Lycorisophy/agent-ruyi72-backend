"""
ChromaDB 记忆存储实现

基于向量数据库的记忆存储
支持语义搜索和上下文检索
"""

import uuid
from pathlib import Path
from typing import Any, Optional

import chromadb
from chromadb.config import Settings

from src.config import settings
from src.logger import get_logger

logger = get_logger(__name__)


class ChromaMemoryStore:
    """
    ChromaDB 记忆存储
    
    使用 Chroma 向量数据库存储对话记忆
    支持语义搜索和会话隔离
    """
    
    def __init__(
        self,
        persist_directory: str,
        collection_name: str = "agent_memory",
    ):
        """
        初始化记忆存储
        
        Args:
            persist_directory: 持久化目录
            collection_name: 集合名称
        """
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        
        # 确保目录存在
        Path(persist_directory).mkdir(parents=True, exist_ok=True)
        
        # 初始化 ChromaDB 客户端
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True,
            )
        )
        
        # 获取或创建集合
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        
        logger.info(f"Initialized ChromaMemoryStore: {collection_name}")
    
    async def save(
        self,
        session_id: str,
        content: str,
        metadata: Optional[dict] = None,
    ) -> str:
        """
        保存记忆
        
        Args:
            session_id: 会话 ID
            content: 记忆内容
            metadata: 元数据
        
        Returns:
            str: 记忆 ID
        """
        memory_id = f"{session_id}_{uuid.uuid4()}"
        
        self.collection.add(
            documents=[content],
            metadatas=[{
                "session_id": session_id,
                **(metadata or {})
            }],
            ids=[memory_id],
        )
        
        logger.debug(f"Saved memory: {memory_id}")
        return memory_id
    
    async def search(
        self,
        query: str,
        session_id: Optional[str] = None,
        limit: int = 10,
    ) -> list[dict]:
        """
        搜索记忆
        
        Args:
            query: 搜索查询
            session_id: 可选的会话 ID 过滤
            limit: 返回数量
        
        Returns:
            list[dict]: 搜索结果
        """
        where = {"session_id": session_id} if session_id else None
        
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=limit,
                where=where,
                include=["documents", "metadatas", "distances"],
            )
            
            memories = []
            if results["ids"]:
                for i, memory_id in enumerate(results["ids"][0]):
                    memories.append({
                        "id": memory_id,
                        "content": results["documents"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "score": 1 - results["distances"][0][i],  # 转换为相似度
                    })
            
            return memories
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []
    
    async def get_session_history(
        self,
        session_id: str,
        limit: int = 50,
    ) -> list[dict]:
        """
        获取会话历史
        
        Args:
            session_id: 会话 ID
            limit: 返回数量
        
        Returns:
            list[dict]: 历史记录
        """
        try:
            results = self.collection.get(
                where={"session_id": session_id},
                limit=limit,
                include=["documents", "metadatas"],
            )
            
            history = []
            if results["ids"]:
                for i, memory_id in enumerate(results["ids"]):
                    history.append({
                        "id": memory_id,
                        "content": results["documents"][i],
                        "metadata": results["metadatas"][i],
                    })
            
            return history
            
        except Exception as e:
            logger.error(f"History retrieval error: {e}")
            return []
    
    async def clear_session(self, session_id: str) -> bool:
        """
        清除会话记忆
        
        Args:
            session_id: 会话 ID
        
        Returns:
            bool: 是否成功
        """
        try:
            self.collection.delete(where={"session_id": session_id})
            logger.info(f"Cleared session: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Clear session error: {e}")
            return False
    
    async def get_stats(self) -> dict:
        """
        获取统计信息
        
        Returns:
            dict: 统计信息
        """
        try:
            count = self.collection.count()
            return {
                "total_memories": count,
                "collection": self.collection_name,
            }
        except Exception as e:
            logger.error(f"Stats error: {e}")
            return {}
    
    def reset(self):
        """重置存储"""
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
        )
        logger.info("Memory store reset")


__all__ = ["ChromaMemoryStore"]
