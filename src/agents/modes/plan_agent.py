"""
PlanAgent - 任务规划专家

将复杂任务分解为可执行的步骤
"""

from typing import Any, AsyncGenerator, Optional

from src.agents.base import Agent, AgentMode, AgentResponse
from src.config import get_agent_prompt
from src.logger import get_logger

logger = get_logger(__name__)


class PlanAgent(Agent):
    """
    任务规划 Agent
    
    接收用户的复杂任务，分析项目上下文，
    生成详细的可执行计划
    """
    
    def __init__(self, llm, tool_registry, **kwargs):
        super().__init__(
            mode=AgentMode.PLAN,
            name="任务规划专家",
            description="将复杂任务分解为可执行的步骤",
            llm=llm,
            tool_registry=tool_registry,
            **kwargs,
        )
        self.plan_prompt = get_agent_prompt("plan")
    
    async def run(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AgentResponse:
        """执行任务规划"""
        logger.info(f"Plan agent processing: {message[:50]}...")
        
        project_context = context.get("project_context", "未提供项目上下文") if context else "未提供项目上下文"
        workspace = context.get("workspace", "") if context else ""
        
        prompt = f"""{self.plan_prompt}

## 用户任务
{message}

## 项目上下文
{project_context}

## 工作目录
{workspace}
"""
        
        response = await self.think(prompt)
        
        return AgentResponse(
            message=response,
            success=True,
            mode=self.mode.value,
            metadata={"task": message},
        )
    
    async def run_stream(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[str, None]:
        """流式执行任务规划"""
        project_context = context.get("project_context", "未提供项目上下文") if context else "未提供项目上下文"
        workspace = context.get("workspace", "") if context else ""
        
        prompt = f"""{self.plan_prompt}

## 用户任务
{message}

## 项目上下文
{project_context}

## 工作目录
{workspace}
"""
        
        async for chunk in self.think_stream(prompt):
            yield chunk
