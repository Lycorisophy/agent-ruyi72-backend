"""
FastAPI 依赖注入模块

提供全局依赖项的工厂函数
"""

from typing import AsyncGenerator, Optional

from fastapi import Depends, WebSocket

from src.agents.registry import AgentRegistry
from src.config import settings
from src.llm.ollama import OllamaProvider
from src.logger import get_logger
from src.memory.chroma import ChromaMemoryStore
from src.sandbox.executor import SandboxExecutor
from src.tools.registry import ToolRegistry

# 获取 logger
logger = get_logger(__name__)


# ============================================================================
# LLM Provider
# ============================================================================

_llm_provider: Optional[OllamaProvider] = None


async def get_llm_provider() -> OllamaProvider:
    """获取 LLM Provider 单例"""
    global _llm_provider
    if _llm_provider is None:
        _llm_provider = OllamaProvider(
            base_url=settings.ollama.base_url,
            model=settings.ollama.model,
            timeout=settings.ollama.timeout,
        )
        logger.info(f"Initialized Ollama provider with model: {settings.ollama.model}")
    return _llm_provider


# ============================================================================
# Tool Registry
# ============================================================================

_tool_registry: Optional[ToolRegistry] = None


async def get_tool_registry() -> ToolRegistry:
    """获取 Tool Registry 单例"""
    global _tool_registry
    if _tool_registry is None:
        _tool_registry = ToolRegistry()
        # 注册默认工具
        _tool_registry.register_default_tools()
        logger.info(f"Initialized Tool Registry with {len(_tool_registry.tools)} tools")
    return _tool_registry


# ============================================================================
# Agent Registry
# ============================================================================

_agent_registry: Optional[AgentRegistry] = None


async def get_agent_registry(
    llm: OllamaProvider = Depends(get_llm_provider),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> AgentRegistry:
    """获取 Agent Registry 单例"""
    global _agent_registry
    if _agent_registry is None:
        _agent_registry = AgentRegistry(llm=llm, tool_registry=tools)
        logger.info("Initialized Agent Registry")
    return _agent_registry


# ============================================================================
# Memory Store
# ============================================================================

_memory_store: Optional[ChromaMemoryStore] = None


async def get_memory_store() -> ChromaMemoryStore:
    """获取 Memory Store 单例"""
    global _memory_store
    if _memory_store is None:
        _memory_store = ChromaMemoryStore(
            persist_directory=settings.vector_store.persist_directory,
            collection_name=settings.vector_store.collection_name,
        )
        logger.info("Initialized Chroma Memory Store")
    return _memory_store


# ============================================================================
# Sandbox Executor
# ============================================================================

_sandbox_executor: Optional[SandboxExecutor] = None


async def get_sandbox_executor() -> SandboxExecutor:
    """获取 Sandbox Executor 单例"""
    global _sandbox_executor
    if _sandbox_executor is None:
        _sandbox_executor = SandboxExecutor(
            enabled=settings.sandbox.enabled,
            security_level=settings.sandbox.security_level,
            timeout=settings.sandbox.timeout.model_dump(),
            limits=settings.sandbox.limits.model_dump(),
            allowed_commands=settings.sandbox.allowed_commands,
            forbidden_patterns=settings.sandbox.forbidden_patterns,
        )
        logger.info(f"Initialized Sandbox Executor (level: {settings.sandbox.security_level})")
    return _sandbox_executor


# ============================================================================
# Session Manager
# ============================================================================

class SessionManager:
    """会话管理器"""
    
    def __init__(self):
        self._sessions: dict[str, dict] = {}
    
    def create_session(self, session_id: str) -> dict:
        """创建新会话"""
        self._sessions[session_id] = {
            "id": session_id,
            "created_at": None,  # TODO: 添加时间戳
            "context": [],
            "history": [],
        }
        return self._sessions[session_id]
    
    def get_session(self, session_id: str) -> Optional[dict]:
        """获取会话"""
        return self._sessions.get(session_id)
    
    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False
    
    def list_sessions(self) -> list[dict]:
        """列出所有会话"""
        return list(self._sessions.values())


# 全局会话管理器
_session_manager = SessionManager()


async def get_session_manager() -> SessionManager:
    """获取会话管理器"""
    return _session_manager


# ============================================================================
# 类型别名
# ============================================================================

LLMProviderDep = Depends(get_llm_provider)
ToolRegistryDep = Depends(get_tool_registry)
AgentRegistryDep = Depends(get_agent_registry)
MemoryStoreDep = Depends(get_memory_store)
SandboxExecutorDep = Depends(get_sandbox_executor)
SessionManagerDep = Depends(get_session_manager)


__all__ = [
    "get_llm_provider",
    "get_tool_registry",
    "get_agent_registry",
    "get_memory_store",
    "get_sandbox_executor",
    "get_session_manager",
    "LLMProviderDep",
    "ToolRegistryDep",
    "AgentRegistryDep",
    "MemoryStoreDep",
    "SandboxExecutorDep",
    "SessionManagerDep",
    "SessionManager",
]
