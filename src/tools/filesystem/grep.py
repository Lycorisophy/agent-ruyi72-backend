"""
Grep 文本搜索工具
"""

import re
from pathlib import Path

from src.tools.base import BaseTool, Parameter, ToolResult


class GrepTool(BaseTool):
    """在文件中搜索文本"""
    
    name = "Grep"
    description = "在文件中搜索匹配的文本行"
    category = "filesystem"
    parameters = [
        Parameter(name="pattern", description="正则表达式模式", type="string", required=True),
        Parameter(name="file_path", description="搜索的文件或目录", type="string", required=True),
        Parameter(name="case_sensitive", description="是否区分大小写", type="boolean", required=False, default=False),
        Parameter(name="max_results", description="最大返回数量", type="integer", required=False, default=50),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行搜索"""
        pattern = kwargs.get("pattern")
        file_path = kwargs.get("file_path")
        case_sensitive = kwargs.get("case_sensitive", False)
        max_results = kwargs.get("max_results", 50)
        
        try:
            path = Path(file_path)
            
            if not path.exists():
                return ToolResult(success=False, error=f"路径不存在: {file_path}")
            
            results = []
            flags = 0 if case_sensitive else re.IGNORECASE
            regex = re.compile(pattern, flags)
            
            if path.is_file():
                # 搜索单个文件
                results = self._search_file(path, regex, max_results)
            else:
                # 递归搜索目录
                for file in path.rglob("*"):
                    if file.is_file() and self._should_search(file):
                        file_results = self._search_file(file, regex, max_results - len(results))
                        results.extend(file_results)
                        if len(results) >= max_results:
                            break
            
            if not results:
                return ToolResult(
                    success=True,
                    content="未找到匹配的内容",
                    metadata={"pattern": pattern}
                )
            
            output = "\n".join(results[:max_results])
            
            return ToolResult(
                success=True,
                content=output,
                metadata={"count": len(results), "pattern": pattern}
            )
            
        except re.error as e:
            return ToolResult(success=False, error=f"正则表达式错误: {str(e)}")
        except Exception as e:
            return ToolResult(success=False, error=f"搜索失败: {str(e)}")
    
    def _should_search(self, file: Path) -> bool:
        """判断文件是否应该搜索"""
        # 跳过二进制文件和常见忽略目录
        ignore_dirs = {".git", "__pycache__", "node_modules", ".venv", "venv"}
        ignore_patterns = {".pyc", ".pyo", ".so", ".dll", ".exe"}
        
        if any(part in ignore_dirs for part in file.parts):
            return False
        if any(str(file).endswith(ext) for ext in ignore_patterns):
            return False
        
        # 尝试读取文本
        try:
            file.read_bytes()[:10]
            return True
        except:
            return False
    
    def _search_file(self, file: Path, regex: re.Pattern, max_results: int) -> list[str]:
        """在单个文件中搜索"""
        results = []
        try:
            content = file.read_text(encoding="utf-8", errors="ignore")
            for i, line in enumerate(content.split("\n"), 1):
                if regex.search(line):
                    results.append(f"{file}:{i}: {line.strip()}")
                    if len(results) >= max_results:
                        break
        except:
            pass
        return results
