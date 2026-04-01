"""
对话 API 路由

提供 Agent 对话的核心接口
支持流式响应和 WebSocket
"""

import json
from typing import AsyncGenerator, Optional

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from src.agents.base import AgentMode
from src.api.dependencies import (
    AgentRegistryDep,
    LLMProviderDep,
    MemoryStoreDep,
    ToolRegistryDep,
)
from src.api.middleware import RateLimitMiddleware
from src.config import settings
from src.logger import api_logger

router = APIRouter(prefix="/api/chat", tags=["Chat"])


# ============================================================================
# 请求/响应模型
# ============================================================================

class ChatMessage(BaseModel):
    """聊天消息模型"""
    role: str = Field(default="user", description="消息角色: user, assistant, system")
    content: str = Field(..., description="消息内容")
    agent_mode: Optional[str] = Field(default=None, description="Agent 模式")


class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str = Field(..., description="用户消息")
    session_id: Optional[str] = Field(default=None, description="会话 ID")
    agent_mode: str = Field(default="general", description="Agent 模式: general, plan, verify, explore, guide")
    context: Optional[dict] = Field(default=None, description="额外上下文")
    stream: bool = Field(default=True, description="是否流式响应")


class ChatResponse(BaseModel):
    """聊天响应模型"""
    session_id: str = Field(..., description="会话 ID")
    message: str = Field(..., description="AI 回复")
    agent_mode: str = Field(..., description="使用的 Agent 模式")
    tokens_used: Optional[int] = Field(default=None, description="使用的 token 数量")
    finish_reason: str = Field(default="stop", description="结束原因: stop, length, user_cancel, error")


class StreamChunk(BaseModel):
    """流式响应块模型"""
    session_id: str
    chunk: str
    done: bool = False
    metadata: Optional[dict] = None


# ============================================================================
# API 端点
# ============================================================================

@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    agent_registry: Depends = AgentRegistryDep,
    memory_store: MemoryStoreDep,
):
    """
    发送消息并获取 Agent 响应（非流式）
    """
    api_logger.info(f"Chat request: {request.message[:100]}...")
    
    try:
        # 获取 Agent
        agent = agent_registry.get_agent(AgentMode(request.agent_mode))
        
        # 保存用户消息到记忆
        if request.session_id:
            await memory_store.save(
                session_id=request.session_id,
                content=request.message,
                metadata={"role": "user", "agent_mode": request.agent_mode}
            )
        
        # 执行 Agent
        response = await agent.run(
            message=request.message,
            session_id=request.session_id,
            context=request.context,
        )
        
        # 保存 AI 回复到记忆
        if request.session_id:
            await memory_store.save(
                session_id=request.session_id,
                content=response["message"],
                metadata={"role": "assistant", "agent_mode": request.agent_mode}
            )
        
        return ChatResponse(
            session_id=request.session_id or "default",
            message=response["message"],
            agent_mode=request.agent_mode,
            tokens_used=response.get("tokens_used"),
            finish_reason=response.get("finish_reason", "stop"),
        )
        
    except Exception as e:
        api_logger.error(f"Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    agent_registry: Depends = AgentRegistryDep,
    memory_store: MemoryStoreDep,
):
    """
    发送消息并获取 Agent 流式响应
    """
    from fastapi.responses import StreamingResponse
    
    session_id = request.session_id or "default"
    api_logger.info(f"Stream chat request: {request.message[:100]}...")
    
    async def generate():
        try:
            # 获取 Agent
            agent = agent_registry.get_agent(AgentMode(request.agent_mode))
            
            # 保存用户消息
            if request.session_id:
                await memory_store.save(
                    session_id=request.session_id,
                    content=request.message,
                    metadata={"role": "user", "agent_mode": request.agent_mode}
                )
            
            # 流式执行
            async for chunk in agent.run_stream(
                message=request.message,
                session_id=request.session_id,
                context=request.context,
            ):
                yield f"data: {json.dumps({'session_id': session_id, 'chunk': chunk, 'done': False})}\n\n"
            
            # 发送完成信号
            yield f"data: {json.dumps({'session_id': session_id, 'chunk': '', 'done': True})}\n\n"
            
        except Exception as e:
            api_logger.error(f"Stream error: {str(e)}")
            yield f"data: {json.dumps({'session_id': session_id, 'error': str(e), 'done': True})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.websocket("/ws")
async def chat_websocket(
    websocket: WebSocket,
    agent_registry: Depends = AgentRegistryDep,
    memory_store: MemoryStoreDep,
):
    """
    WebSocket 实时对话
    """
    await websocket.accept()
    api_logger.info("WebSocket connection established")
    
    session_id = "default"
    
    try:
        while True:
            # 接收消息
            data = await websocket.receive_json()
            message = data.get("message", "")
            agent_mode = data.get("agent_mode", "general")
            
            api_logger.info(f"WS message: {message[:100]}...")
            
            # 获取 Agent
            agent = agent_registry.get_agent(AgentMode(agent_mode))
            
            # 保存用户消息
            session_id = data.get("session_id", session_id)
            await memory_store.save(
                session_id=session_id,
                content=message,
                metadata={"role": "user", "agent_mode": agent_mode}
            )
            
            # 流式执行
            full_response = ""
            async for chunk in agent.run_stream(
                message=message,
                session_id=session_id,
                context=data.get("context"),
            ):
                full_response += chunk
                await websocket.send_json({
                    "type": "chunk",
                    "content": chunk,
                    "session_id": session_id,
                })
            
            # 保存 AI 回复
            await memory_store.save(
                session_id=session_id,
                content=full_response,
                metadata={"role": "assistant", "agent_mode": agent_mode}
            )
            
            # 发送完成信号
            await websocket.send_json({
                "type": "done",
                "session_id": session_id,
            })
            
    except WebSocketDisconnect:
        api_logger.info("WebSocket disconnected")
    except Exception as e:
        api_logger.error(f"WebSocket error: {str(e)}")
        await websocket.send_json({
            "type": "error",
            "error": str(e),
        })


@router.get("/modes")
async def list_agent_modes(
    agent_registry: Depends = AgentRegistryDep,
):
    """
    列出所有可用的 Agent 模式
    """
    return {
        "modes": agent_registry.list_modes(),
        "default": settings.agents.default_mode,
    }


__all__ = ["router", "ChatRequest", "ChatResponse", "StreamChunk"]
