"""
提示词管理模块

管理和加载各类提示词模板
"""

from typing import Any, Optional

from src.config import get_agent_prompt, get_error_prompt, get_system_prompt, get_tool_prompt, prompts_config
from src.logger import get_logger

logger = get_logger(__name__)


class PromptManager:
    """
    提示词管理器
    
    统一管理和渲染提示词模板
    """
    
    def __init__(self):
        self._system_prompt = get_system_prompt()
        self._prompts_config = prompts_config
    
    def get_system_prompt(self) -> str:
        """获取系统提示词"""
        return self._system_prompt
    
    def get_agent_prompt(self, agent_type: str, **variables) -> str:
        """
        获取 Agent 提示词
        
        Args:
            agent_type: Agent 类型 (plan, verify, explore, general, guide)
            **variables: 模板变量
        
        Returns:
            str: 渲染后的提示词
        """
        prompt = get_agent_prompt(agent_type)
        return self._render_template(prompt, **variables)
    
    def get_tool_prompt(self, prompt_type: str, **variables) -> str:
        """
        获取工具提示词
        
        Args:
            prompt_type: 提示词类型
            **variables: 模板变量
        
        Returns:
            str: 渲染后的提示词
        """
        prompt = get_tool_prompt(prompt_type)
        return self._render_template(prompt, **variables)
    
    def get_error_prompt(self, error_type: str, **variables) -> str:
        """
        获取错误处理提示词
        
        Args:
            error_type: 错误类型
            **variables: 模板变量
        
        Returns:
            str: 渲染后的提示词
        """
        prompt = get_error_prompt(error_type)
        return self._render_template(prompt, **variables)
    
    def _render_template(self, template: str, **variables) -> str:
        """
        简单模板渲染
        
        支持 {variable} 格式的变量替换
        
        Args:
            template: 模板字符串
            **variables: 变量字典
        
        Returns:
            str: 渲染后的字符串
        """
        if not template:
            return ""
        
        result = template
        for key, value in variables.items():
            placeholder = f"{{{key}}}"
            result = result.replace(placeholder, str(value))
        
        return result
    
    def format_react_prompt(
        self,
        task: str,
        state_summary: str,
        available_tools: list[str],
        history: Optional[list[dict]] = None,
    ) -> str:
        """
        格式化 ReAct 循环提示词
        
        Args:
            task: 当前任务
            state_summary: 状态摘要
            available_tools: 可用工具列表
            history: 执行历史
        
        Returns:
            str: 格式化的提示词
        """
        tools_str = "\n".join([f"- {t}" for t in available_tools])
        
        history_str = ""
        if history:
            history_str = "\n\n## 执行历史\n"
            for i, h in enumerate(history[-5:], 1):
                history_str += f"{i}. [{h.get('tool', 'unknown')}]: {h.get('result', '')[:100]}...\n"
        
        return self._render_template(
            get_tool_prompt("react_thinking"),
            task=task,
            state_summary=state_summary,
            available_tools=tools_str,
            history=history_str,
        )
    
    def format_messages_for_llm(
        self,
        messages: list[dict],
        system: Optional[str] = None,
    ) -> list[dict]:
        """
        格式化消息列表用于 LLM 调用
        
        Args:
            messages: 消息列表
            system: 系统提示词
        
        Returns:
            list[dict]: 格式化的消息列表
        """
        result = []
        
        # 添加系统消息
        if system:
            result.append({"role": "system", "content": system})
        
        # 添加历史消息
        result.extend(messages)
        
        return result
    
    def create_plan_prompt(
        self,
        task: str,
        project_context: str,
    ) -> str:
        """
        创建任务规划提示词
        
        Args:
            task: 用户任务
            project_context: 项目上下文
        
        Returns:
            str: 规划提示词
        """
        return self.get_agent_prompt(
            "plan",
            task=task,
            project_context=project_context,
        )
    
    def create_verify_prompt(
        self,
        target: str,
        criteria: str,
        result: str,
    ) -> str:
        """
        创建验证提示词
        
        Args:
            target: 验证目标
            criteria: 预期标准
            result: 实际结果
        
        Returns:
            str: 验证提示词
        """
        return self.get_agent_prompt(
            "verify",
            verification_target=target,
            expected_criteria=criteria,
            actual_result=result,
        )
    
    def create_explore_prompt(
        self,
        target: str,
        workspace: str,
    ) -> str:
        """
        创建代码探索提示词
        
        Args:
            target: 探索目标
            workspace: 工作目录
        
        Returns:
            str: 探索提示词
        """
        return self.get_agent_prompt(
            "explore",
            explore_target=target,
            workspace=workspace,
        )


# 全局实例
prompt_manager = PromptManager()


def get_prompt_manager() -> PromptManager:
    """获取提示词管理器实例"""
    return prompt_manager


__all__ = [
    "PromptManager",
    "prompt_manager",
    "get_prompt_manager",
]
