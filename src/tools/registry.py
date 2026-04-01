"""
工具注册表

管理和注册所有可用工具
"""

from typing import Optional

from src.logger import tool_logger

# 导入文件系统工具
from src.tools.filesystem import (
    ReadTool,
    WriteTool,
    EditTool,
    DeleteTool,
    GlobTool,
    GrepTool,
)

# 导入执行工具
from src.tools.execution import BashTool, PythonTool, NodeTool

# 导入 Web 工具
from src.tools.web import WebSearchTool, WebFetchTool

from src.tools.base import BaseTool


class ToolRegistry:
    """
    工具注册表
    
    管理所有可用工具的注册和访问
    """
    
    def __init__(self):
        self.tools: dict[str, BaseTool] = {}
    
    def register(self, tool: BaseTool):
        """
        注册工具
        
        Args:
            tool: 工具实例
        """
        self.tools[tool.name] = tool
        tool_logger.info(f"Registered tool: {tool.name}")
    
    def get(self, name: str) -> Optional[BaseTool]:
        """
        获取工具
        
        Args:
            name: 工具名称
        
        Returns:
            BaseTool: 工具实例，不存在返回 None
        """
        return self.tools.get(name)
    
    def list_tools(self) -> list[dict]:
        """
        列出所有工具
        
        Returns:
            list[dict]: 工具信息列表
        """
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "category": getattr(tool, "category", "general"),
            }
            for tool in self.tools.values()
        ]
    
    def register_default_tools(self):
        """注册默认工具集"""
        default_tools = [
            # 文件系统工具
            ReadTool(),
            WriteTool(),
            EditTool(),
            DeleteTool(),
            GlobTool(),
            GrepTool(),
            
            # 执行工具
            BashTool(),
            PythonTool(),
            NodeTool(),
            
            # Web 工具
            WebSearchTool(),
            WebFetchTool(),
        ]
        
        for tool in default_tools:
            self.register(tool)
        
        tool_logger.info(f"Registered {len(default_tools)} default tools")
    
    def get_tools_by_category(self, category: str) -> list[BaseTool]:
        """
        按类别获取工具
        
        Args:
            category: 工具类别
        
        Returns:
            list[BaseTool]: 该类别的工具列表
        """
        return [
            tool for tool in self.tools.values()
            if getattr(tool, "category", "general") == category
        ]


__all__ = ["ToolRegistry"]
