"""
写入文件工具
"""

import asyncio
from pathlib import Path

from src.tools.base import BaseTool, Parameter, ToolResult


class WriteTool(BaseTool):
    """写入文件内容"""
    
    name = "Write"
    description = "创建或覆盖写入文件内容"
    category = "filesystem"
    parameters = [
        Parameter(name="file_path", description="要写入的文件路径", type="string", required=True),
        Parameter(name="content", description="文件内容", type="string", required=True),
        Parameter(name="append", description="是否追加模式（True 追加，False 覆盖）", type="boolean", required=False, default=False),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行写入"""
        file_path = kwargs.get("file_path")
        content = kwargs.get("content", "")
        append = kwargs.get("append", False)
        
        try:
            path = Path(file_path)
            
            # 确保父目录存在
            path.parent.mkdir(parents=True, exist_ok=True)
            
            # 写入文件
            mode = "a" if append else "w"
            with open(path, mode, encoding="utf-8") as f:
                f.write(content)
            
            return ToolResult(
                success=True,
                content=f"文件写入成功: {file_path}",
                metadata={"file_path": str(path), "bytes": len(content.encode("utf-8"))}
            )
            
        except Exception as e:
            return ToolResult(success=False, error=f"写入失败: {str(e)}")
