"""
GuideAgent - 引导助手

帮助新用户了解系统功能
"""

from typing import Any, AsyncGenerator, Optional

from src.agents.base import Agent, AgentMode, AgentResponse
from src.config import get_agent_prompt
from src.logger import get_logger

logger = get_logger(__name__)


class GuideAgent(Agent):
    """
    引导 Agent
    
    帮助新用户了解 ruyi72 的使用方法
    """
    
    def __init__(self, llm, tool_registry, **kwargs):
        super().__init__(
            mode=AgentMode.GUIDE,
            name="如意引导",
            description="帮助新用户了解系统功能",
            llm=llm,
            tool_registry=tool_registry,
            **kwargs,
        )
        self.guide_prompt = get_agent_prompt("guide")
    
    async def run(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AgentResponse:
        """执行引导"""
        logger.info(f"Guide agent processing: {message[:50]}...")
        
        prompt = f"""{self.guide_prompt}

## 用户问题
{message}
"""
        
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
        """流式执行引导"""
        prompt = f"""{self.guide_prompt}

## 用户问题
{message}
"""
        
        async for chunk in self.think_stream(prompt):
            yield chunk
