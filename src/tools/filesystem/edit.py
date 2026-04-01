"""
编辑文件工具
"""

import re
from pathlib import Path

from src.tools.base import BaseTool, Parameter, ToolResult


class EditTool(BaseTool):
    """编辑文件内容（替换）"""
    
    name = "Edit"
    description = "替换文件中的指定内容"
    category = "filesystem"
    parameters = [
        Parameter(name="file_path", description="要编辑的文件路径", type="string", required=True),
        Parameter(name="old_text", description="要替换的原文", type="string", required=True),
        Parameter(name="new_text", description="替换后的新内容", type="string", required=True),
        Parameter(name="replace_all", description="是否替换所有匹配（默认只替换第一个）", type="boolean", required=False, default=False),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行编辑"""
        file_path = kwargs.get("file_path")
        old_text = kwargs.get("old_text")
        new_text = kwargs.get("new_text")
        replace_all = kwargs.get("replace_all", False)
        
        try:
            path = Path(file_path)
            
            if not path.exists():
                return ToolResult(success=False, error=f"文件不存在: {file_path}")
            
            # 读取原内容
            content = path.read_text(encoding="utf-8")
            
            # 检查原文本是否存在
            if old_text not in content:
                return ToolResult(success=False, error="未找到要替换的内容")
            
            # 替换
            if replace_all:
                new_content = content.replace(old_text, new_text)
                count = content.count(old_text)
            else:
                new_content = content.replace(old_text, new_text, 1)
                count = 1
            
            # 备份原文件
            backup_path = path.with_suffix(path.suffix + ".bak")
            path.rename(backup_path)
            
            # 写入新内容
            path.write_text(new_content, encoding="utf-8")
            
            return ToolResult(
                success=True,
                content=f"替换成功，替换了 {count} 处",
                metadata={"file_path": str(path), "replacements": count}
            )
            
        except Exception as e:
            return ToolResult(success=False, error=f"编辑失败: {str(e)}")
