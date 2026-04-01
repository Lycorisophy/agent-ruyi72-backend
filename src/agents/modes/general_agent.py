"""
通用 Agent 实现

处理日常对话和通用任务
"""

from typing import Any, AsyncGenerator, Optional

from src.agents.base import Agent, AgentMode, AgentResponse
from src.config import get_agent_prompt, get_system_prompt
from src.logger import get_logger

logger = get_logger(__name__)


class GeneralPurposeAgentImpl(Agent):
    """
    通用目的 Agent
    
    基于 ReAct 循环，处理用户的日常对话和任务
    """
    
    def __init__(self, llm, tool_registry, **kwargs):
        super().__init__(
            mode=AgentMode.GENERAL,
            name="如意助手",
            description="通用智能助手，处理日常对话和任务",
            llm=llm,
            tool_registry=tool_registry,
            **kwargs,
        )
        
        self.system_prompt = get_system_prompt()
        self.general_prompt = get_agent_prompt("general")
    
    async def run(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AgentResponse:
        """执行通用对话"""
        logger.info(f"General agent processing: {message[:50]}...")
        
        tools_desc = self.format_tools_description()
        
        prompt = f"""{self.system_prompt}

## 当前任务
{self.general_prompt}

## 可用工具
{tools_desc}

## 用户消息
{message}
"""
        
        if context:
            workspace = context.get("workspace", "")
            if workspace:
                prompt += f"\n\n## 工作目录\n{workspace}"
        
        response = await self.think(prompt)
        
        return AgentResponse(
            message=response,
            success=True,
            mode=self.mode.value,
        )
    
    async def run_stream(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[str, None]:
        """流式执行通用对话"""
        tools_desc = self.format_tools_description()
        
        prompt = f"""{self.system_prompt}

## 当前任务
{self.general_prompt}

## 可用工具
{tools_desc}

## 用户消息
{message}
"""
        
        if context:
            workspace = context.get("workspace", "")
            if workspace:
                prompt += f"\n\n## 工作目录\n{workspace}"
        
        async for chunk in self.think_stream(prompt):
            yield chunk
