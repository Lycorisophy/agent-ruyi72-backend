"""
删除文件工具
"""

from pathlib import Path

from src.tools.base import BaseTool, Parameter, ToolResult


class DeleteTool(BaseTool):
    """删除文件"""
    
    name = "Delete"
    description = "删除指定的文件"
    category = "filesystem"
    parameters = [
        Parameter(name="file_path", description="要删除的文件路径", type="string", required=True),
        Parameter(name="backup", description="删除前是否备份", type="boolean", required=False, default=True),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行删除"""
        file_path = kwargs.get("file_path")
        backup = kwargs.get("backup", True)
        
        try:
            path = Path(file_path)
            
            if not path.exists():
                return ToolResult(success=False, error=f"文件不存在: {file_path}")
            
            # 安全检查：禁止删除系统目录
            forbidden = ["C:/Windows", "/etc", "/usr", "/bin", "/sbin"]
            for forbidden_path in forbidden:
                if str(path).startswith(forbidden_path):
                    return ToolResult(success=False, error="禁止删除系统文件")
            
            # 备份（重命名为 .deleted）
            if backup:
                backup_path = path.with_suffix(path.suffix + ".deleted")
                path.rename(backup_path)
            else:
                path.unlink()
            
            return ToolResult(
                success=True,
                content=f"文件已删除: {file_path}",
                metadata={"file_path": str(path), "backed_up": backup}
            )
            
        except Exception as e:
            return ToolResult(success=False, error=f"删除失败: {str(e)}")
