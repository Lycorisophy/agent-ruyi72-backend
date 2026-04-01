"""
记忆 API 路由

提供记忆存储、检索、历史查询接口
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.api.dependencies import MemoryStoreDep
from src.logger import api_logger

router = APIRouter(prefix="/api/memory", tags=["Memory"])


# ============================================================================
# 请求/响应模型
# ============================================================================

class MemoryItem(BaseModel):
    """记忆条目"""
    id: str
    content: str
    metadata: dict = Field(default_factory=dict)
    score: float = 0.0


class SearchRequest(BaseModel):
    """搜索请求"""
    query: str = Field(..., description="搜索查询")
    session_id: Optional[str] = Field(default=None, description="会话 ID")
    limit: int = Field(default=10, description="返回结果数量")
    include_metadata: bool = Field(default=True)


class SearchResponse(BaseModel):
    """搜索响应"""
    results: list[MemoryItem]
    total: int


class SaveRequest(BaseModel):
    """保存记忆请求"""
    session_id: str = Field(..., description="会话 ID")
    content: str = Field(..., description="记忆内容")
    metadata: dict = Field(default_factory=dict)


class HistoryRequest(BaseModel):
    """历史请求"""
    session_id: str = Field(..., description="会话 ID")
    limit: int = Field(default=50, description="返回数量")


# ============================================================================
# API 端点
# ============================================================================

@router.get("/search", response_model=SearchResponse)
async def search_memory(
    query: str = Query(..., description="搜索查询"),
    session_id: Optional[str] = Query(default=None, description="会话 ID"),
    limit: int = Query(default=10, ge=1, le=100, description="返回数量"),
    memory_store: MemoryStoreDep,
):
    """
    搜索记忆
    """
    api_logger.debug(f"Searching memory: {query[:50]}...")
    
    try:
        results = await memory_store.search(
            query=query,
            session_id=session_id,
            limit=limit,
        )
        
        return SearchResponse(
            results=[
                MemoryItem(
                    id=r.get("id", ""),
                    content=r.get("content", ""),
                    metadata=r.get("metadata", {}),
                    score=r.get("score", 0.0),
                )
                for r in results
            ],
            total=len(results),
        )
        
    except Exception as e:
        api_logger.error(f"Memory search error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("", response_model=dict)
async def save_memory(
    request: SaveRequest,
    memory_store: MemoryStoreDep,
):
    """
    保存记忆
    """
    api_logger.debug(f"Saving memory for session: {request.session_id}")
    
    try:
        memory_id = await memory_store.save(
            session_id=request.session_id,
            content=request.content,
            metadata=request.metadata,
        )
        
        return {"success": True, "memory_id": memory_id}
        
    except Exception as e:
        api_logger.error(f"Memory save error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{session_id}", response_model=list[MemoryItem])
async def get_history(
    session_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    memory_store: MemoryStoreDep,
):
    """
    获取会话历史
    """
    api_logger.debug(f"Getting history for session: {session_id}")
    
    try:
        history = await memory_store.get_session_history(
            session_id=session_id,
            limit=limit,
        )
        
        return [
            MemoryItem(
                id=h.get("id", ""),
                content=h.get("content", ""),
                metadata=h.get("metadata", {}),
            )
            for h in history
        ]
        
    except Exception as e:
        api_logger.error(f"History retrieval error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/history/{session_id}")
async def clear_history(
    session_id: str,
    memory_store: MemoryStoreDep,
):
    """
    清除会话历史
    """
    api_logger.info(f"Clearing history for session: {session_id}")
    
    try:
        await memory_store.clear_session(session_id)
        return {"success": True}
        
    except Exception as e:
        api_logger.error(f"History clear error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_stats(
    memory_store: MemoryStoreDep,
):
    """
    获取记忆统计
    """
    try:
        stats = await memory_store.get_stats()
        return stats
        
    except Exception as e:
        api_logger.error(f"Stats error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


__all__ = ["router", "SearchRequest", "SearchResponse", "SaveRequest", "HistoryRequest"]
