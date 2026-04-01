"""
Agent 注册表

管理和创建不同类型的 Agent
"""

from typing import Optional

from src.agents.base import Agent, AgentMode
from src.agents.modes.general_agent import GeneralPurposeAgentImpl
from src.config import settings
from src.logger import agent_logger

# 导入其他 Agent 实现
from src.agents.modes.plan_agent import PlanAgent
from src.agents.modes.verify_agent import VerifyAgent
from src.agents.modes.explore_agent import ExploreAgent
from src.agents.modes.guide_agent import GuideAgent


class AgentRegistry:
    """
    Agent 注册表
    
    管理所有 Agent 实例，提供统一的访问接口
    """
    
    def __init__(self, llm, tool_registry):
        self.llm = llm
        self.tool_registry = tool_registry
        self._agents: dict[AgentMode, Agent] = {}
        
        # 注册默认 Agent
        self._register_default_agents()
    
    def _register_default_agents(self):
        """注册默认 Agent"""
        # 通用 Agent
        self._agents[AgentMode.GENERAL] = GeneralPurposeAgentImpl(
            llm=self.llm,
            tool_registry=self.tool_registry,
            max_iterations=settings.agents.max_iterations,
        )
        
        # Plan Agent
        self._agents[AgentMode.PLAN] = PlanAgent(
            llm=self.llm,
            tool_registry=self.tool_registry,
            max_iterations=settings.agents.max_iterations,
        )
        
        # Verify Agent
        self._agents[AgentMode.VERIFY] = VerifyAgent(
            llm=self.llm,
            tool_registry=self.tool_registry,
            max_iterations=settings.agents.max_iterations,
        )
        
        # Explore Agent
        self._agents[AgentMode.EXPLORE] = ExploreAgent(
            llm=self.llm,
            tool_registry=self.tool_registry,
            max_iterations=settings.agents.max_iterations,
        )
        
        # Guide Agent
        self._agents[AgentMode.GUIDE] = GuideAgent(
            llm=self.llm,
            tool_registry=self.tool_registry,
            max_iterations=settings.agents.max_iterations,
        )
        
        agent_logger.info(f"Registered {len(self._agents)} agents")
    
    def get_agent(self, mode: AgentMode) -> Agent:
        """
        获取指定模式的 Agent
        
        Args:
            mode: Agent 模式
        
        Returns:
            Agent: Agent 实例
        """
        agent = self._agents.get(mode)
        if not agent:
            # 默认返回通用 Agent
            agent_logger.warning(f"Agent mode {mode.value} not found, using GENERAL")
            return self._agents[AgentMode.GENERAL]
        return agent
    
    def list_modes(self) -> list[dict]:
        """
        列出所有 Agent 模式
        
        Returns:
            list[dict]: Agent 模式列表
        """
        return [
            {
                "mode": mode.value,
                "name": agent.name,
                "description": agent.description,
            }
            for mode, agent in self._agents.items()
        ]
    
    def register_agent(self, mode: AgentMode, agent: Agent):
        """
        注册自定义 Agent
        
        Args:
            mode: Agent 模式
            agent: Agent 实例
        """
        self._agents[mode] = agent
        agent_logger.info(f"Registered custom agent for mode: {mode.value}")


__all__ = ["AgentRegistry"]
