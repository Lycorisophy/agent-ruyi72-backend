"""
LangGraph ReAct 循环节点定义

定义状态机中的各个处理节点
"""

import json
import re
from typing import Any, AsyncGenerator

from src.graph.state import AgentStatus, ReActState
from src.logger import get_logger

logger = get_logger(__name__)


class ReActNodes:
    """ReAct 状态机节点"""
    
    def __init__(self, llm, tool_registry, config):
        self.llm = llm
        self.tool_registry = tool_registry
        self.config = config
    
    async def think(self, state: ReActState) -> ReActState:
        """
        Think 节点：让 LLM 分析任务并决定下一步行动
        
        Args:
            state: 当前状态
        
        Returns:
            更新后的状态
        """
        state.status = AgentStatus.THINKING
        state.increment_iteration()
        
        logger.info(f"[Think] Iteration {state.iterations}: {state.task[:50]}...")
        
        # 准备上下文
        tools_list = self.tool_registry.list_tools()
        tools_desc = "\n".join([
            f"- {t['name']}: {t['description']}"
            for t in tools_list
        ])
        
        # 构建历史摘要
        history_summary = ""
        if state.history:
            history_summary = "\n\n最近的操作：\n"
            for i, h in enumerate(state.history[-3:], 1):
                history_summary += f"{i}. {h['action']}: {h['observation'][:100]}...\n"
        
        # 构建提示词
        prompt = self.config.tool_selection_prompt.format(
            task=state.task,
            context=f"工作目录：{state.workspace}\n{history_summary}",
            tools=tools_desc,
        )
        
        # 调用 LLM
        response = await self.llm.generate(
            prompt=prompt,
            system=self.config.system_prompt,
        )
        
        content = response.content.strip()
        
        # 解析 LLM 输出
        try:
            # 尝试解析 JSON
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            parsed = json.loads(content.strip())
            state.thought = parsed.get("thought", "")
            state.action = parsed.get("action")
            state.action_input = parsed.get("action_input", {})
            
        except json.JSONDecodeError:
            # 如果不是 JSON，尝试提取 action
            state.thought = content
            if "FINISH" in content.upper():
                state.action = "FINISH"
            else:
                # 尝试提取工具名
                for tool in self.tool_registry.list_tools():
                    if tool["name"].lower() in content.lower():
                        state.action = tool["name"]
                        break
        
        logger.info(f"[Think] Decision: {state.action}")
        
        return state
    
    async def act(self, state: ReActState) -> ReActState:
        """
        Act 节点：执行选定的工具
        
        Args:
            state: 当前状态
        
        Returns:
            更新后的状态
        """
        state.status = AgentStatus.ACTING
        
        # 检查是否结束
        if state.action == "FINISH":
            state.response = state.thought
            state.status = AgentStatus.FINISHED
            state.finish_reason = "completed"
            return state
        
        if not state.action:
            state.status = AgentStatus.ERROR
            state.finish_reason = "no_action"
            state.observation = "未能确定下一步行动"
            return state
        
        # 获取工具
        tool = self.tool_registry.get(state.action)
        if not tool:
            state.status = AgentStatus.ERROR
            state.finish_reason = "tool_not_found"
            state.observation = f"工具不存在: {state.action}"
            return state
        
        logger.info(f"[Act] Executing {state.action} with {state.action_input}")
        
        # 执行工具
        try:
            result = await tool.execute(**state.action_input)
            
            state.last_tool_result = type('ToolCall', (), {
                'tool_name': state.action,
                'parameters': state.action_input,
                'result': result.content if result.success else None,
                'success': result.success,
                'error': result.error,
            })()
            
            if result.success:
                state.observation = str(result.content)
            else:
                state.observation = f"错误: {result.error}"
            
        except Exception as e:
            state.observation = f"执行异常: {str(e)}"
            state.last_tool_result = type('ToolCall', (), {
                'tool_name': state.action,
                'parameters': state.action_input,
                'success': False,
                'error': str(e),
            })()
        
        return state
    
    async def observe(self, state: ReActState) -> ReActState:
        """
        Observe 节点：分析执行结果
        
        Args:
            state: 当前状态
        
        Returns:
            更新后的状态
        """
        state.status = AgentStatus.OBSERVING
        
        # 添加到历史
        state.add_history(
            thought=state.thought,
            action=state.action or "N/A",
            observation=state.observation[:500],
        )
        
        # 添加到消息
        state.add_message(
            role="assistant",
            content=f"思考：{state.thought}\n\n执行：{state.action}\n\n结果：{state.observation[:200]}"
        )
        
        logger.info(f"[Observe] Result: {state.observation[:100]}...")
        
        # 检查是否需要结束
        if state.last_tool_result and state.last_tool_result.success:
            # 检查是否有结束信号
            finish_patterns = [
                r"任务完成",
                r"已完成",
                r"all done",
                r"finished",
                r"completed",
            ]
            for pattern in finish_patterns:
                if re.search(pattern, state.observation, re.IGNORECASE):
                    state.response = state.observation
                    state.status = AgentStatus.FINISHED
                    state.finish_reason = "task_completed"
                    return state
        
        return state
    
    async def finish(self, state: ReActState) -> ReActState:
        """
        Finish 节点：生成最终响应
        
        Args:
            state: 当前状态
        
        Returns:
            更新后的状态
        """
        state.status = AgentStatus.FINISHED
        
        # 如果还没有最终响应，从历史生成
        if not state.response:
            state.response = self._generate_summary(state)
        
        logger.info(f"[Finish] Final response ready. Reason: {state.finish_reason}")
        
        return state
    
    def _generate_summary(self, state: ReActState) -> str:
        """从历史生成总结"""
        if not state.history:
            return state.observation or "任务执行完成"
        
        summary = "任务执行完成。\n\n执行摘要：\n"
        for i, h in enumerate(state.history, 1):
            summary += f"{i}. {h['action']}: {h['observation'][:100]}...\n"
        
        return summary


class ReActEdges:
    """ReAct 状态机边定义"""
    
    @staticmethod
    def think_to_act(state: ReActState) -> str:
        """Think -> Act 的条件边"""
        if state.action == "FINISH":
            return "finish"
        if state.action:
            return "act"
        return "error"
    
    @staticmethod
    def act_to_observe(state: ReActState) -> str:
        """Act -> Observe"""
        return "observe"
    
    @staticmethod
    def observe_to_think(state: ReActState) -> str:
        """Observe -> Think 或 -> Finish"""
        if not state.should_continue():
            return "finish"
        return "think"
    
    @staticmethod
    def should_continue(state: ReActState) -> bool:
        """判断是否继续循环"""
        return state.should_continue()


def create_react_graph(llm, tool_registry, config):
    """
    创建完整的 ReAct 图
    
    Args:
        llm: LLM 提供商
        tool_registry: 工具注册表
        config: ReAct 配置
    
    Returns:
        编译好的图
    """
    from langgraph.graph import StateGraph, END
    
    # 创建节点
    nodes = ReActNodes(llm, tool_registry, config)
    
    # 创建图
    graph = StateGraph(ReActState)
    
    # 添加节点
    graph.add_node("think", nodes.think)
    graph.add_node("act", nodes.act)
    graph.add_node("observe", nodes.observe)
    graph.add_node("finish", nodes.finish)
    
    # 添加边
    graph.add_edge("think", ReActEdges.think_to_act)
    graph.add_edge("act", ReActEdges.act_to_observe)
    graph.add_edge("observe", ReActEdges.observe_to_think)
    
    # 设置入口和结束
    graph.set_entry_point("think")
    graph.add_conditional_edges(
        "observe",
        ReActEdges.should_continue,
        {
            "think": "think",
            "finish": "finish",
        }
    )
    graph.add_edge("finish", END)
    
    return graph.compile()
