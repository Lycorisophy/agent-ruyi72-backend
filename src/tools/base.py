"""
工具基类

定义工具的基本接口和数据结构
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from pydantic import BaseModel as PydanticBaseModel


class Parameter(PydanticBaseModel):
    """工具参数定义"""
    name: str
    description: str
    type: str = "string"
    required: bool = True
    default: Any = None


@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool
    content: Any = None
    error: Optional[str] = None
    metadata: dict = field(default_factory=dict)


class BaseTool(ABC):
    """
    工具基类
    
    所有工具必须继承此类并实现 execute 方法
    """
    
    name: str = "base_tool"
    description: str = "Base tool"
    category: str = "general"
    parameters: list[Parameter] = []
    
    def __init__(self):
        self._validated_params = {}
    
    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """
        执行工具
        
        Args:
            **kwargs: 工具参数
        
        Returns:
            ToolResult: 执行结果
        """
        pass
    
    def validate_parameters(self, params: dict) -> dict:
        """
        验证参数
        
        Args:
            params: 参数字典
        
        Returns:
            dict: 验证后的参数字典
        """
        validated = {}
        for param in self.parameters:
            value = params.get(param.name, param.default)
            
            if param.required and value is None:
                raise ValueError(f"Missing required parameter: {param.name}")
            
            if value is not None:
                validated[param.name] = value
        
        self._validated_params = validated
        return validated
    
    def get_schema(self) -> dict:
        """
        获取工具的 JSON Schema
        
        Returns:
            dict: JSON Schema
        """
        properties = {}
        required = []
        
        for param in self.parameters:
            properties[param.name] = {
                "type": param.type,
                "description": param.description,
            }
            if param.default is not None:
                properties[param.name]["default"] = param.default
            if param.required:
                required.append(param.name)
        
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        }


__all__ = ["BaseTool", "ToolResult", "Parameter"]
