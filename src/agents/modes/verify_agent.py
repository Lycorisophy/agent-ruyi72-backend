"""
VerifyAgent - 结果验证专家

验证执行结果是否符合预期
"""

from typing import Any, AsyncGenerator, Optional

from src.agents.base import Agent, AgentMode, AgentResponse
from src.config import get_agent_prompt
from src.logger import get_logger

logger = get_logger(__name__)


class VerifyAgent(Agent):
    """
    验证 Agent
    
    验证执行结果是否符合预期，
    检查功能正确性、代码质量、安全性等
    """
    
    def __init__(self, llm, tool_registry, **kwargs):
        super().__init__(
            mode=AgentMode.VERIFY,
            name="质量检查员",
            description="验证执行结果是否符合预期",
            llm=llm,
            tool_registry=tool_registry,
            **kwargs,
        )
        self.verify_prompt = get_agent_prompt("verify")
    
    async def run(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AgentResponse:
        """执行验证"""
        logger.info(f"Verify agent processing: {message[:50]}...")
        
        # 从上下文获取验证信息
        target = context.get("target", message) if context else message
        criteria = context.get("criteria", "功能正确性") if context else "功能正确性"
        result = context.get("result", "") if context else ""
        
        prompt = f"""{self.verify_prompt}

## 验证目标
{target}

## 预期标准
{criteria}

## 实际结果
{result}
"""
        
        response = await self.think(prompt)
        
        return AgentResponse(
            message=response,
            success=True,
            mode=self.mode.value,
            metadata={"target": target, "criteria": criteria},
        )
    
    async def run_stream(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[str, None]:
        """流式执行验证"""
        target = context.get("target", message) if context else message
        criteria = context.get("criteria", "功能正确性") if context else "功能正确性"
        result = context.get("result", "") if context else ""
        
        prompt = f"""{self.verify_prompt}

## 验证目标
{target}

## 预期标准
{criteria}

## 实际结果
{result}
"""
        
        async for chunk in self.think_stream(prompt):
            yield chunk
