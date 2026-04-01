"""
读取文件工具
"""

import asyncio
from pathlib import Path
from typing import Optional

from src.tools.base import BaseTool, Parameter, ToolResult


class ReadTool(BaseTool):
    """读取文件内容"""
    
    name = "Read"
    description = "读取指定路径的文件内容"
    category = "filesystem"
    parameters = [
        Parameter(name="file_path", description="要读取的文件路径", type="string", required=True),
        Parameter(name="limit", description="限制读取的行数，0 表示不限制", type="integer", required=False, default=0),
        Parameter(name="offset", description="从第几行开始读取（0-based）", type="integer", required=False, default=0),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行读取"""
        file_path = kwargs.get("file_path")
        limit = kwargs.get("limit", 0)
        offset = kwargs.get("offset", 0)
        
        try:
            path = Path(file_path)
            
            if not path.exists():
                return ToolResult(success=False, error=f"文件不存在: {file_path}")
            
            if not path.is_file():
                return ToolResult(success=False, error=f"不是文件: {file_path}")
            
            # 检查文件大小（限制 5MB）
            if path.stat().st_size > 5 * 1024 * 1024:
                return ToolResult(success=False, error="文件过大（超过 5MB）")
            
            # 读取文件
            content = path.read_text(encoding="utf-8")
            lines = content.split("\n")
            
            # 应用偏移量
            if offset > 0:
                lines = lines[offset:]
            
            # 应用限制
            if limit > 0:
                lines = lines[:limit]
            
            result = "\n".join(lines)
            
            return ToolResult(
                success=True,
                content=result,
                metadata={"lines": len(lines), "file_path": str(path)}
            )
            
        except UnicodeDecodeError:
            return ToolResult(success=False, error="文件编码不支持（仅支持 UTF-8）")
        except Exception as e:
            return ToolResult(success=False, error=f"读取失败: {str(e)}")
