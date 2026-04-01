"""
会话 API 路由

提供会话创建、管理、状态查询接口
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.api.dependencies import SessionManagerDep
from src.logger import api_logger

router = APIRouter(prefix="/api/sessions", tags=["Sessions"])


# ============================================================================
# 请求/响应模型
# ============================================================================

class Session(BaseModel):
    """会话模型"""
    id: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    agent_mode: str = "general"
    context: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)


class CreateSessionRequest(BaseModel):
    """创建会话请求"""
    id: Optional[str] = Field(default=None, description="指定会话 ID")
    agent_mode: str = Field(default="general", description="默认 Agent 模式")
    metadata: dict = Field(default_factory=dict, description="额外元数据")


class UpdateSessionRequest(BaseModel):
    """更新会话请求"""
    agent_mode: Optional[str] = None
    context: Optional[dict] = None
    metadata: Optional[dict] = None


# ============================================================================
# API 端点
# ============================================================================

@router.post("", response_model=Session)
async def create_session(
    request: CreateSessionRequest,
    session_manager: SessionManagerDep,
):
    """
    创建新会话
    """
    import uuid
    
    session_id = request.id or str(uuid.uuid4())
    api_logger.info(f"Creating session: {session_id}")
    
    # 检查是否已存在
    existing = session_manager.get_session(session_id)
    if existing:
        return Session(**existing)
    
    # 创建新会话
    session = session_manager.create_session(session_id)
    session["agent_mode"] = request.agent_mode
    session["metadata"] = request.metadata
    
    return Session(**session)


@router.get("/{session_id}", response_model=Session)
async def get_session(
    session_id: str,
    session_manager: SessionManagerDep,
):
    """
    获取会话信息
    """
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return Session(**session)


@router.get("", response_model=list[Session])
async def list_sessions(
    session_manager: SessionManagerDep,
):
    """
    列出所有会话
    """
    return [Session(**s) for s in session_manager.list_sessions()]


@router.patch("/{session_id}", response_model=Session)
async def update_session(
    session_id: str,
    request: UpdateSessionRequest,
    session_manager: SessionManagerDep,
):
    """
    更新会话
    """
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # 更新字段
    if request.agent_mode is not None:
        session["agent_mode"] = request.agent_mode
    if request.context is not None:
        session["context"].update(request.context)
    if request.metadata is not None:
        session["metadata"].update(request.metadata)
    
    return Session(**session)


@router.delete("/{session_id}")
async def delete_session(
    session_id: str,
    session_manager: SessionManagerDep,
):
    """
    删除会话
    """
    api_logger.info(f"Deleting session: {session_id}")
    
    success = session_manager.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {"success": True, "session_id": session_id}


__all__ = ["router", "Session", "CreateSessionRequest", "UpdateSessionRequest"]
