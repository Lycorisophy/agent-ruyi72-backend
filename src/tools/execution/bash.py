"""
Bash 命令执行工具
"""

import asyncio
import subprocess
import shlex
from pathlib import Path

from src.tools.base import BaseTool, Parameter, ToolResult


class BashTool(BaseTool):
    """执行 Bash 命令"""
    
    name = "Bash"
    description = "执行 Bash/PowerShell 命令"
    category = "execution"
    parameters = [
        Parameter(name="command", description="要执行的命令", type="string", required=True),
        Parameter(name="cwd", description="工作目录", type="string", required=False, default=None),
        Parameter(name="timeout", description="超时时间（秒）", type="integer", required=False, default=30),
    ]
    
    # 允许的命令白名单
    ALLOWED_COMMANDS = [
        "git", "npm", "pip", "pip3", "python", "python3", "node", "npx",
        "cargo", "go", "make", "mkdir", "ls", "cat", "grep", "find",
        "cd", "dir", "type", "where", "Get-ChildItem", "Get-Content",
    ]
    
    async def execute(self, **kwargs) -> ToolResult:
        """执行命令"""
        command = kwargs.get("command")
        cwd = kwargs.get("cwd")
        timeout = kwargs.get("timeout", 30)
        
        # 安全检查
        if not self._is_safe_command(command):
            return ToolResult(
                success=False,
                error="命令不在白名单中或包含不安全的模式"
            )
        
        try:
            # 执行命令
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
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
                    error=f"命令执行超时（{timeout}秒）"
                )
            
            output = stdout.decode("utf-8", errors="replace")
            error = stderr.decode("utf-8", errors="replace")
            
            if process.returncode != 0:
                return ToolResult(
                    success=False,
                    content=output,
                    error=error or f"命令执行失败，退出码: {process.returncode}",
                    metadata={"returncode": process.returncode}
                )
            
            return ToolResult(
                success=True,
                content=output,
                metadata={"returncode": 0}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                error=f"执行失败: {str(e)}"
            )
    
    def _is_safe_command(self, command: str) -> bool:
        """检查命令安全性"""
        import re
        
        # 危险模式
        dangerous_patterns = [
            r"rm\s+-rf\s+/",
            r"rm\s+-rf\s+\*",
            r":\(\)\{",  # Fork bomb
            r"curl.*\|.*sh",
            r"wget.*\|.*sh",
            r"eval\s+",
            r"base64\s+-d.*\|",
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return False
        
        # 检查命令是否在白名单中
        parts = shlex.split(command)
        if parts:
            cmd = parts[0]
            # Windows 命令支持
            if cmd in ["cmd", "powershell", "pwsh"]:
                return True
            if not any(cmd.startswith(allowed) for allowed in self.ALLOWED_COMMANDS):
                return False
        
        return True
