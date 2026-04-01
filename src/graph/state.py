"""
LangGraph ReAct 循环状态机

实现智能 Agent 的核心推理-执行循环
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class AgentStatus(Enum):
    """Agent 状态"""
    IDLE = "idle"
    THINKING = "thinking"
    ACTING = "acting"
    OBSERVING = "observing"
    FINISHED = "finished"
    ERROR = "error"


class ToolCall(BaseModel):
    """工具调用记录"""
    tool_name: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    result: Optional[str] = None
    success: bool = True
    error: Optional[str] = None


class ReActState(BaseModel):
    """
    ReAct 状态机状态
    
    包含完整的推理-执行循环状态
    """
    # 输入
    task: str = Field(default="", description="当前任务")
    session_id: Optional[str] = Field(default=None, description="会话 ID")
    workspace: str = Field(default=".", description="工作目录")
    
    # LLM 输出
    thought: str = Field(default="", description="当前思考")
    action: Optional[str] = Field(default=None, description="选择的工具")
    action_input: dict[str, Any] = Field(default_factory=dict, description="工具参数")
    
    # 工具执行结果
    observation: str = Field(default="", description="观察结果")
    last_tool_result: Optional[ToolCall] = Field(default=None, description="最近工具调用")
    
    # 状态追踪
    status: AgentStatus = Field(default=AgentStatus.IDLE, description="当前状态")
    iterations: int = Field(default=0, description="循环次数")
    max_iterations: int = Field(default=30, description="最大循环次数")
    
    # 历史记录
    history: list[dict[str, Any]] = Field(default_factory=list, description="执行历史")
    messages: list[dict[str, str]] = Field(default_factory=list, description="对话消息")
    
    # 输出
    response: str = Field(default="", description="最终响应")
    finish_reason: str = Field(default="", description="结束原因")
    
    # 元数据
    metadata: dict[str, Any] = Field(default_factory=dict, description="额外元数据")
    
    def add_message(self, role: str, content: str):
        """添加对话消息"""
        self.messages.append({"role": role, "content": content})
    
    def add_history(self, thought: str, action: str, observation: str):
        """添加历史记录"""
        self.history.append({
            "thought": thought,
            "action": action,
            "observation": observation,
        })
    
    def increment_iteration(self):
        """增加迭代计数"""
        self.iterations += 1
    
    def should_continue(self) -> bool:
        """判断是否继续循环"""
        if self.iterations >= self.max_iterations:
            self.finish_reason = "max_iterations"
            return False
        if self.status == AgentStatus.FINISHED:
            return False
        if self.status == AgentStatus.ERROR:
            return False
        return True


@dataclass
class ReActConfig:
    """ReAct 配置"""
    max_iterations: int = 30
    think_timeout: int = 60
    action_timeout: int = 30
    verbose: bool = True
    
    # 终止条件
    stop_on_response: bool = True  # 收到最终响应后停止
    stop_patterns: list[str] = []  # 停止模式（如 "任务完成"）
    
    # 提示词模板
    system_prompt: str = """你是一个智能助手，擅长通过工具来完成用户任务。

你采用 ReAct (Reasoning + Acting) 循环来思考和执行：

1. **Think (思考)**: 分析当前任务，理解用户需求，评估可用工具
2. **Act (行动)**: 选择合适的工具并执行
3. **Observe (观察)**: 获取执行结果，分析是否达成目标
4. **Decide (决定)**: 判断是否完成任务，还是继续循环

重要原则：
- 每次只执行一个工具调用
- 仔细分析工具返回的结果
- 当任务完成时，明确给出最终响应
"""
    
    tool_selection_prompt: str = """根据当前任务和上下文，选择一个工具来执行。

当前任务：{task}
上下文：{context}
可用工具：{tools}

请分析并决定：
1. 是否需要使用工具？
2. 使用哪个工具？
3. 工具参数是什么？

以 JSON 格式输出：
{
    "thought": "你的思考过程",
    "action": "工具名称",
    "action_input": {"参数": "值"}
}

如果没有工具需要执行，设置 action 为 "FINISH" 并在 thought 中给出最终响应。
"""
    
    observation_prompt: str = """分析工具执行结果，判断任务是否完成。

工具执行结果：
{result}

请分析：
1. 执行是否成功？
2. 结果是否符合预期？
3. 是否需要继续执行更多操作？
"""
