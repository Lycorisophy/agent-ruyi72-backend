"""
Glob 文件搜索工具
"""

from pathlib import Path

from src.tools.base import BaseTool, Parameter, ToolResult


class GlobTool(BaseTool):
    """按模式搜索文件"""
    
    name = "Glob"
    description = "根据 glob 模式搜索文件"
    category = "filesystem"
    parameters = [
        Parameter(name="pattern", description="glob 模式，如 *.py, src/**/*.js", type="string", required=True),
        Parameter(name="root", description="搜索根目录", type="string", required=False, default="."),
        Parameter(name="max_results", description="最大返回数量", type="integer", required=False, default=100),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行搜索"""
        pattern = kwargs.get("pattern")
        root = kwargs.get("root", ".")
        max_results = kwargs.get("max_results", 100)
        
        try:
            root_path = Path(root)
            
            if not root_path.exists():
                return ToolResult(success=False, error=f"目录不存在: {root}")
            
            # 递归搜索
            matches = list(root_path.rglob(pattern))
            
            # 限制结果
            matches = matches[:max_results]
            
            # 只保留文件
            files = [str(m) for m in matches if m.is_file()]
            
            return ToolResult(
                success=True,
                content="\n".join(files) if files else "未找到匹配的文件",
                metadata={"count": len(files), "pattern": pattern}
            )
            
        except Exception as e:
            return ToolResult(success=False, error=f"搜索失败: {str(e)}")
