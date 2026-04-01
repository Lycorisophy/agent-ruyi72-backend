"""
Node.js 代码执行工具
"""

import asyncio
import tempfile
from pathlib import Path

from src.tools.base import BaseTool, Parameter, ToolResult


class NodeTool(BaseTool):
    """执行 Node.js 代码"""
    
    name = "Node"
    description = "执行 Node.js 代码"
    category = "execution"
    parameters = [
        Parameter(name="code", description="要执行的 JavaScript 代码", type="string", required=True),
        Parameter(name="timeout", description="超时时间（秒）", type="integer", required=False, default=30),
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行 Node.js 代码"""
        code = kwargs.get("code")
        timeout = kwargs.get("timeout", 30)
        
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
                suffix=".js",
                encoding="utf-8",
                delete=False
            ) as f:
                f.write(code)
                temp_file = f.name
            
            try:
                # 执行代码
                process = await asyncio.create_subprocess_exec(
                    "node",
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
            r"require\s*\(\s*['\"]child_process['\"]",
            r"require\s*\(\s*['\"]fs['\"]",
            r"require\s*\(\s*['\"]net['\"]",
            r"eval\s*\(",
            r"new\s+Function\s*\(",
            r"process\.exit",
            r"require\s*\(\s*['\"]crypto['\"]",
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, code):
                return False
        
        return True
