"""
会话记忆管理

管理短期会话上下文
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from src.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Message:
    """消息"""
    role: str  # user, assistant, system
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: dict = field(default_factory=dict)


@dataclass
class SessionContext:
    """会话上下文"""
    session_id: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    messages: list[Message] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    
    def add_message(self, role: str, content: str, **metadata):
        """添加消息"""
        self.messages.append(Message(role=role, content=content, metadata=metadata))
        self.updated_at = datetime.now()
    
    def get_recent(self, limit: int = 10) -> list[Message]:
        """获取最近的消息"""
        return self.messages[-limit:] if limit > 0 else self.messages
    
    def to_llm_format(self) -> list[dict]:
        """转换为 LLM 消息格式"""
        return [
            {"role": m.role, "content": m.content}
            for m in self.messages
        ]


class SessionMemory:
    """
    会话记忆管理器
    
    管理会话的短期上下文
    """
    
    def __init__(self, max_messages: int = 100):
        """
        初始化
        
        Args:
            max_messages: 单个会话最大消息数
        """
        self.max_messages = max_messages
        self._sessions: dict[str, SessionContext] = {}
    
    def create_session(self, session_id: str, **metadata) -> SessionContext:
        """
        创建会话
        
        Args:
            session_id: 会话 ID
            **metadata: 额外元数据
        
        Returns:
            SessionContext: 会话上下文
        """
        session = SessionContext(
            session_id=session_id,
            metadata=metadata,
        )
        self._sessions[session_id] = session
        logger.info(f"Created session: {session_id}")
        return session
    
    def get_session(self, session_id: str) -> Optional[SessionContext]:
        """
        获取会话
        
        Args:
            session_id: 会话 ID
        
        Returns:
            SessionContext: 会话上下文，不存在返回 None
        """
        return self._sessions.get(session_id)
    
    def get_or_create(self, session_id: str, **metadata) -> SessionContext:
        """
        获取或创建会话
        
        Args:
            session_id: 会话 ID
            **metadata: 额外元数据
        
        Returns:
            SessionContext: 会话上下文
        """
        session = self._sessions.get(session_id)
        if not session:
            session = self.create_session(session_id, **metadata)
        return session
    
    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        **metadata
    ) -> bool:
        """
        添加消息到会话
        
        Args:
            session_id: 会话 ID
            role: 角色
            content: 内容
            **metadata: 额外元数据
        
        Returns:
            bool: 是否成功
        """
        session = self.get_or_create(session_id)
        session.add_message(role, content, **metadata)
        
        # 限制消息数量
        if len(session.messages) > self.max_messages:
            # 保留最近的消息
            session.messages = session.messages[-self.max_messages:]
        
        return True
    
    def get_history(self, session_id: str, limit: int = 50) -> list[dict]:
        """
        获取会话历史
        
        Args:
            session_id: 会话 ID
            limit: 返回数量
        
        Returns:
            list[dict]: 历史消息
        """
        session = self.get_session(session_id)
        if not session:
            return []
        
        messages = session.get_recent(limit)
        return [
            {"role": m.role, "content": m.content, "timestamp": m.timestamp.isoformat()}
            for m in messages
        ]
    
    def clear_session(self, session_id: str) -> bool:
        """
        清除会话
        
        Args:
            session_id: 会话 ID
        
        Returns:
            bool: 是否成功
        """
        if session_id in self._sessions:
            del self._sessions[session_id]
            logger.info(f"Cleared session: {session_id}")
            return True
        return False
    
    def list_sessions(self) -> list[str]:
        """
        列出所有会话 ID
        
        Returns:
            list[str]: 会话 ID 列表
        """
        return list(self._sessions.keys())
    
    def get_stats(self) -> dict:
        """
        获取统计信息
        
        Returns:
            dict: 统计信息
        """
        total_messages = sum(len(s.messages) for s in self._sessions.values())
        return {
            "total_sessions": len(self._sessions),
            "total_messages": total_messages,
        }


__all__ = ["SessionMemory", "SessionContext", "Message"]
