"""
Python 代码执行工具
"""

import asyncio
import sys
from pathlib import Path
import tempfile

from src.tools.base import BaseTool, Parameter, ToolResult


class PythonTool(BaseTool):
    """执行 Python 代码"""
    
    name = "Python"
    description = "执行 Python 代码"
    category = "execution"
    parameters = [
        Parameter(name="code", description="要执行的 Python 代码", type="string", required=True),
        Parameter(name="timeout", description="超时时间（秒）", type="integer", required=False, default=60),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行 Python 代码"""
        code = kwargs.get("code")
        timeout = kwargs.get("timeout", 60)
        
        # 安全检查
        if not self._is_safe_code(code):
            return ToolResult(
                success=False,
                error="代码包含不安全的操作"
            )
        
        try:
            # 创建临时文件
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=".py",
                encoding="utf-8",
                delete=False
            ) as f:
                f.write(code)
                temp_file = f.name
            
            try:
                # 执行代码
                process = await asyncio.create_subprocess_exec(
                    sys.executable,
                    temp_file,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                
                try:
                    stdout, stderr = await asyncio.wait_for(
                        process.communicate(),
                        timeout=timeout
                    )
                except asyncio.TimeoutError:
                    process.kill()
                    return ToolResult(
                        success=False,
                        error=f"代码执行超时（{timeout}秒）"
                    )
                
                output = stdout.decode("utf-8", errors="replace")
                error = stderr.decode("utf-8", errors="replace")
                
                if process.returncode != 0:
                    return ToolResult(
                        success=False,
                        content=output,
                        error=error or f"执行失败，退出码: {process.returncode}"
                    )
                
                return ToolResult(
                    success=True,
                    content=output or "(无输出)"
                )
                
            finally:
                # 清理临时文件
                try:
                    Path(temp_file).unlink()
                except:
                    pass
                    
        except Exception as e:
            return ToolResult(
                success=False,
                error=f"执行失败: {str(e)}"
            )
    
    def _is_safe_code(self, code: str) -> bool:
        """检查代码安全性"""
        import re
        
        # 危险模式
        dangerous_patterns = [
            r"import\s+os\s*;.*system",
            r"__import__",
            r"eval\s*\(",
            r"exec\s*\(",
            r"subprocess",
            r"os\.system",
            r"os\.popen",
            r"open\s*\(\s*[\"'](?:/etc|/usr|/bin)",
            r"open\s*\(\s*[\"']\\\\?C:\\\\?Windows",
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                return False
        
        return True
