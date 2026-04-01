"""
ExploreAgent - 代码探索专家

分析代码库结构和依赖关系
"""

from typing import Any, AsyncGenerator, Optional

from src.agents.base import Agent, AgentMode, AgentResponse
from src.config import get_agent_prompt
from src.logger import get_logger

logger = get_logger(__name__)


class ExploreAgent(Agent):
    """
    探索 Agent
    
    探索并分析代码库结构，
    帮助理解项目
    """
    
    def __init__(self, llm, tool_registry, **kwargs):
        super().__init__(
            mode=AgentMode.EXPLORE,
            name="代码探索专家",
            description="分析代码库结构和依赖关系",
            llm=llm,
            tool_registry=tool_registry,
            **kwargs,
        )
        self.explore_prompt = get_agent_prompt("explore")
    
    async def run(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AgentResponse:
        """执行代码探索"""
        logger.info(f"Explore agent processing: {message[:50]}...")
        
        workspace = context.get("workspace", "C:/project") if context else "C:/project"
        
        prompt = f"""{self.explore_prompt}

## 探索目标
{message}

## 项目根目录
{workspace}
"""
        
        response = await self.think(prompt)
        
        return AgentResponse(
            message=response,
            success=True,
            mode=self.mode.value,
            metadata={"target": message, "workspace": workspace},
        )
    
    async def run_stream(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[str, None]:
        """流式执行代码探索"""
        workspace = context.get("workspace", "C:/project") if context else "C:/project"
        
        prompt = f"""{self.explore_prompt}

## 探索目标
{message}

## 项目根目录
{workspace}
"""
        
        async for chunk in self.think_stream(prompt):
            yield chunk
