"""
LangGraph 编译器和运行时

封装 ReAct 状态机的执行逻辑
"""

from typing import Any, AsyncGenerator, Optional

from src.graph.state import AgentStatus, ReActConfig, ReActState
from src.graph.nodes import create_react_graph
from src.logger import get_logger

logger = get_logger(__name__)


class ReActRunner:
    """
    ReAct 循环运行器
    
    负责执行 ReAct 状态机并提供流式输出
    """
    
    def __init__(
        self,
        llm,
        tool_registry,
        config: Optional[ReActConfig] = None,
    ):
        self.llm = llm
        self.tool_registry = tool_registry
        self.config = config or ReActConfig()
        
        # 编译图
        self.graph = create_react_graph(llm, tool_registry, self.config)
        logger.info("ReAct graph compiled")
    
    async def run(
        self,
        task: str,
        session_id: Optional[str] = None,
        workspace: str = ".",
        max_iterations: Optional[int] = None,
    ) -> ReActState:
        """
        运行 ReAct 循环（非流式）
        
        Args:
            task: 任务描述
            session_id: 会话 ID
            workspace: 工作目录
            max_iterations: 最大迭代次数
        
        Returns:
            最终状态
        """
        # 初始化状态
        initial_state = ReActState(
            task=task,
            session_id=session_id,
            workspace=workspace,
            max_iterations=max_iterations or self.config.max_iterations,
        )
        
        logger.info(f"[ReActRunner] Starting task: {task[:50]}...")
        
        # 运行图
        try:
            final_state = await self.graph.ainvoke(initial_state)
            logger.info(f"[ReActRunner] Finished: {final_state.finish_reason}")
            return final_state
            
        except Exception as e:
            logger.error(f"[ReActRunner] Error: {e}")
            initial_state.status = AgentStatus.ERROR
            initial_state.finish_reason = f"error: {str(e)}"
            return initial_state
    
    async def run_stream(
        self,
        task: str,
        session_id: Optional[str] = None,
        workspace: str = ".",
        max_iterations: Optional[int] = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        运行 ReAct 循环（流式）
        
        Args:
            task: 任务描述
            session_id: 会话 ID
            workspace: 工作目录
            max_iterations: 最大迭代次数
        
        Yields:
            状态更新事件
        """
        # 初始化状态
        state = ReActState(
            task=task,
            session_id=session_id,
            workspace=workspace,
            max_iterations=max_iterations or self.config.max_iterations,
        )
        
        logger.info(f"[ReActRunner] Starting stream: {task[:50]}...")
        
        # 使用图的.astream 异步迭代
        async for event in self.graph.astream(state):
            for node_name, node_state in event.items():
                if isinstance(node_state, ReActState):
                    yield {
                        "node": node_name,
                        "status": node_state.status.value,
                        "thought": node_state.thought,
                        "action": node_state.action,
                        "observation": node_state.observation,
                        "iterations": node_state.iterations,
                        "response": node_state.response,
                    }
    
    def run_sync(
        self,
        task: str,
        session_id: Optional[str] = None,
        workspace: str = ".",
        max_iterations: Optional[int] = None,
    ) -> ReActState:
        """
        同步运行 ReAct 循环
        
        Args:
            task: 任务描述
            session_id: 会话 ID
            workspace: 工作目录
            max_iterations: 最大迭代次数
        
        Returns:
            最终状态
        """
        import asyncio
        
        return asyncio.run(
            self.run(task, session_id, workspace, max_iterations)
        )


class AgentExecutor:
    """
    Agent 执行器
    
    高级封装，提供更简单的接口
    """
    
    def __init__(
        self,
        llm,
        tool_registry,
        max_iterations: int = 30,
    ):
        self.runner = ReActRunner(
            llm=llm,
            tool_registry=tool_registry,
            config=ReActConfig(
                max_iterations=max_iterations,
            ),
        )
    
    async def execute(
        self,
        task: str,
        session_id: Optional[str] = None,
        workspace: str = ".",
    ) -> dict[str, Any]:
        """
        执行任务
        
        Args:
            task: 任务描述
            session_id: 会话 ID
            workspace: 工作目录
        
        Returns:
            执行结果
        """
        state = await self.runner.run(
            task=task,
            session_id=session_id,
            workspace=workspace,
        )
        
        return {
            "success": state.status == AgentStatus.FINISHED,
            "response": state.response,
            "iterations": state.iterations,
            "history": state.history,
            "finish_reason": state.finish_reason,
            "metadata": state.metadata,
        }
    
    async def execute_stream(
        self,
        task: str,
        session_id: Optional[str] = None,
        workspace: str = ".",
    ) -> AsyncGenerator[str, None]:
        """
        流式执行任务
        
        Args:
            task: 任务描述
            session_id: 会话 ID
            workspace: 工作目录
        
        Yields:
            响应片段
        """
        full_response = ""
        
        async for event in self.runner.run_stream(
            task=task,
            session_id=session_id,
            workspace=workspace,
        ):
            # 只在有新响应时 yield
            if event.get("response") and event["response"] != full_response:
                new_content = event["response"][len(full_response):]
                if new_content:
                    full_response = event["response"]
                    yield new_content
            
            # 如果是思考或行动节点，yield 状态更新
            elif event.get("status") in ["thinking", "acting"]:
                yield f"[{event['status']}] {event.get('thought', event.get('action', ''))[:100]}...\n"
    
    def execute_sync(
        self,
        task: str,
        session_id: Optional[str] = None,
        workspace: str = ".",
    ) -> dict[str, Any]:
        """
        同步执行任务
        
        Args:
            task: 任务描述
            session_id: 会话 ID
            workspace: 工作目录
        
        Returns:
            执行结果
        """
        import asyncio
        
        return asyncio.run(
            self.execute(task, session_id, workspace)
        )


__all__ = [
    "ReActState",
    "ReActConfig",
    "ReActRunner",
    "AgentExecutor",
    "create_react_graph",
]
