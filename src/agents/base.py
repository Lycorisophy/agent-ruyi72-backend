"""
Agent 基类

定义 Agent 的基本接口和行为
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncGenerator, Optional

from src.logger import get_logger

logger = get_logger(__name__)


class AgentMode(Enum):
    """Agent 模式枚举"""
    GENERAL = "general"
    PLAN = "plan"
    VERIFY = "verify"
    EXPLORE = "explore"
    GUIDE = "guide"


@dataclass
class AgentResponse:
    """Agent 响应"""
    message: str
    success: bool = True
    mode: str = "general"
    tokens_used: Optional[int] = None
    finish_reason: str = "stop"
    metadata: dict = field(default_factory=dict)
    tool_calls: list[dict] = field(default_factory=list)


@dataclass
class ToolCall:
    """工具调用记录"""
    tool_name: str
    parameters: dict
    result: Any
    success: bool
    duration: float


class Agent(ABC):
    """
    Agent 基类
    
    定义所有 Agent 的基本接口
    """
    
    def __init__(
        self,
        mode: AgentMode,
        name: str,
        description: str,
        llm,
        tool_registry,
        max_iterations: int = 50,
        **kwargs,
    ):
        self.mode = mode
        self.name = name
        self.description = description
        self.llm = llm
        self.tool_registry = tool_registry
        self.max_iterations = max_iterations
        
        logger.info(f"Initialized {self.__class__.__name__} in {mode.value} mode")
    
    @abstractmethod
    async def run(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AgentResponse:
        """
        执行 Agent
        
        Args:
            message: 用户消息
            session_id: 会话 ID
            context: 额外上下文
        
        Returns:
            AgentResponse: Agent 响应
        """
        pass
    
    @abstractmethod
    async def run_stream(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AsyncGenerator[str, None]:
        """
        流式执行 Agent
        
        Args:
            message: 用户消息
            session_id: 会话 ID
            context: 额外上下文
        
        Yields:
            str: 响应片段
        """
        pass
    
    async def think(self, prompt: str, **options) -> str:
        """
        调用 LLM 进行思考
        
        Args:
            prompt: 思考提示词
            **options: 额外参数
        
        Returns:
            str: LLM 响应
        """
        response = await self.llm.generate(prompt=prompt, **options)
        return response.content
    
    async def think_stream(self, prompt: str, **options) -> AsyncGenerator[str, None]:
        """
        流式调用 LLM 进行思考
        
        Args:
            prompt: 思考提示词
            **options: 额外参数
        
        Yields:
            str: 响应片段
        """
        async for chunk in self.llm.generate_stream(prompt=prompt, **options):
            yield chunk
    
    def get_available_tools(self) -> list[str]:
        """获取可用工具列表"""
        return list(self.tool_registry.tools.keys())
    
    def format_tools_description(self) -> str:
        """格式化工具描述"""
        tools = self.tool_registry.list_tools()
        if not tools:
            return "无可用工具"
        
        lines = ["可用工具："]
        for tool in tools:
            lines.append(f"- **{tool['name']}**: {tool['description']}")
        
        return "\n".join(lines)


class GeneralPurposeAgent(Agent):
    """通用 Agent - 处理日常对话和任务"""
    
    def __init__(self, llm, tool_registry, **kwargs):
        super().__init__(
            mode=AgentMode.GENERAL,
            name="如意助手",
            description="通用智能助手，处理日常对话和任务",
            llm=llm,
            tool_registry=tool_registry,
            **kwargs,
        )
        from src.config import get_agent_prompt
        self.system_prompt = get_agent_prompt("general")
    
    async def run(
        self,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[dict] = None,
    ) -> AgentResponse:
        """执行通用对话"""
        tools_desc = self.format_tools_description()
        
        prompt = f"""系统提示：
{self.system_prompt}

{tools_desc}

用户消息：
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
        """流式执行通用对话"""
        tools_desc = self.format_tools_description()
        
        prompt = f"""系统提示：
{self.system_prompt}

{tools_desc}

用户消息：
{message}
"""
        
        async for chunk in self.think_stream(prompt):
            yield chunk


__all__ = ["Agent", "AgentMode", "AgentResponse", "ToolCall", "GeneralPurposeAgent"]
