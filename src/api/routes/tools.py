"""
工具 API 路由

提供工具注册、列表、执行接口
"""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.api.dependencies import SandboxExecutorDep, ToolRegistryDep
from src.logger import api_logger
from src.tools.base import ToolResult

router = APIRouter(prefix="/api/tools", tags=["Tools"])


# ============================================================================
# 请求/响应模型
# ============================================================================

class ToolExecuteRequest(BaseModel):
    """工具执行请求"""
    tool_name: str = Field(..., description="工具名称")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="工具参数")
    sandbox: bool = Field(default=True, description="是否在沙箱中执行")


class ToolExecuteResponse(BaseModel):
    """工具执行响应"""
    success: bool
    result: Any = None
    error: str = None
    execution_time: float = 0


class ToolInfo(BaseModel):
    """工具信息"""
    name: str
    description: str
    parameters: list[dict] = []
    category: str = "general"


# ============================================================================
# API 端点
# ============================================================================

@router.get("", response_model=list[dict])
async def list_tools(
    tool_registry: ToolRegistryDep,
):
    """
    列出所有可用的工具
    """
    return tool_registry.list_tools()


@router.get("/{tool_name}", response_model=dict)
async def get_tool_info(
    tool_name: str,
    tool_registry: ToolRegistryDep,
):
    """
    获取指定工具的详细信息
    """
    tool = tool_registry.get(tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found")
    
    return {
        "name": tool.name,
        "description": tool.description,
        "parameters": [p.model_dump() for p in tool.parameters],
        "category": getattr(tool, "category", "general"),
    }


@router.post("/execute", response_model=ToolExecuteResponse)
async def execute_tool(
    request: ToolExecuteRequest,
    tool_registry: ToolRegistryDep,
    sandbox_executor: SandboxExecutorDep,
):
    """
    执行指定的工具
    """
    import time
    start_time = time.time()
    
    # 获取工具
    tool = tool_registry.get(request.tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool '{request.tool_name}' not found")
    
    api_logger.info(f"Executing tool: {request.tool_name}")
    
    try:
        # 执行工具
        if request.sandbox and sandbox_executor.enabled:
            result = await sandbox_executor.execute(tool, request.parameters)
        else:
            result = await tool.execute(**request.parameters)
        
        execution_time = time.time() - start_time
        
        return ToolExecuteResponse(
            success=result.success,
            result=result.content if result.success else None,
            error=result.error if not result.success else None,
            execution_time=round(execution_time, 3),
        )
        
    except Exception as e:
        api_logger.error(f"Tool execution error: {str(e)}")
        execution_time = time.time() - start_time
        
        return ToolExecuteResponse(
            success=False,
            error=str(e),
            execution_time=round(execution_time, 3),
        )


@router.post("/validate")
async def validate_parameters(
    tool_name: str,
    parameters: Dict[str, Any],
    tool_registry: ToolRegistryDep,
):
    """
    验证工具参数
    """
    from pydantic import ValidationError
    
    tool = tool_registry.get(tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found")
    
    try:
        validated = tool.validate_parameters(parameters)
        return {"valid": True, "parameters": validated}
    except ValidationError as e:
        return {"valid": False, "errors": e.errors()}


__all__ = ["router", "ToolExecuteRequest", "ToolExecuteResponse", "ToolInfo"]
