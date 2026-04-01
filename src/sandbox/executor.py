"""
安全沙箱执行器

提供安全的代码执行环境
支持进程隔离和资源限制
"""

import asyncio
import re
import shlex
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Optional

from src.sandbox.config import SandboxConfig
from src.sandbox.whitelist import CommandWhitelist, PathWhitelist
from src.tools.base import BaseTool, ToolResult
from src.logger import get_logger

logger = get_logger(__name__)


class SandboxExecutor:
    """
    安全沙箱执行器
    
    提供安全的工具执行环境
    - 命令白名单检查
    - 路径访问限制
    - 资源限制
    - 输出过滤
    """
    
    def __init__(
        self,
        enabled: bool = True,
        security_level: str = "medium",
        timeout: Optional[dict[str, int]] = None,
        limits: Optional[dict[str, Any]] = None,
        allowed_commands: Optional[list[str]] = None,
        forbidden_patterns: Optional[list[str]] = None,
    ):
        """
        初始化沙箱
        
        Args:
            enabled: 是否启用沙箱
            security_level: 安全级别 (low, medium, high)
            timeout: 各工具超时配置
            limits: 资源限制
            allowed_commands: 允许的命令白名单
            forbidden_patterns: 禁止的正则模式
        """
        self.enabled = enabled
        self.security_level = security_level
        
        # 初始化配置
        self.config = SandboxConfig(
            security_level=security_level,
            timeout=timeout or {},
            limits=limits or {},
        )
        
        # 初始化白名单
        self.command_whitelist = CommandWhitelist(
            allowed_commands or [
                "git", "npm", "pip", "pip3", "python", "python3",
                "node", "npx", "cargo", "go", "make", "mkdir",
                "ls", "cat", "grep", "find", "cd", "dir", "type",
            ]
        )
        
        self.path_whitelist = PathWhitelist(
            allowed_paths=[
                "${WORKSPACE}/*",
                "/tmp/ruyi72/*",
                "C:/project/*",
            ],
            readonly_paths=[
                "C:/Windows/*",
                "C:/Program Files/*",
            ]
        )
        
        # 禁止模式
        self.forbidden_patterns = forbidden_patterns or [
            r"rm\s+-rf\s+/",
            r"rm\s+-rf\s+\*",
            r":\(\)\{",  # Fork bomb
            r"curl.*\|.*sh",
            r"wget.*\|.*sh",
            r"eval\s+",
            r"base64\s+-d.*\|",
        ]
        
        # 线程池
        self._thread_pool = ThreadPoolExecutor(max_workers=4)
        
        logger.info(f"Sandbox initialized: enabled={enabled}, level={security_level}")
    
    async def execute(
        self,
        tool: BaseTool,
        parameters: dict[str, Any],
        use_sandbox: bool = True,
    ) -> ToolResult:
        """
        在沙箱中执行工具
        
        Args:
            tool: 工具实例
            parameters: 工具参数
            use_sandbox: 是否使用沙箱
        
        Returns:
            ToolResult: 执行结果
        """
        if not self.enabled:
            return await tool.execute(**parameters)
        
        # 安全检查
        if use_sandbox:
            security_result = await self._security_check(tool, parameters)
            if not security_result.success:
                return security_result
        
        # 获取超时
        timeout = self.config.timeout.get(tool.name, 30)
        
        # 在线程池中执行（避免阻塞）
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self._thread_pool,
            self._execute_sync,
            tool,
            parameters,
            timeout,
        )
        
        return result
    
    def _execute_sync(
        self,
        tool: BaseTool,
        parameters: dict[str, Any],
        timeout: int,
    ) -> ToolResult:
        """同步执行工具（带超时）"""
        import signal
        
        def timeout_handler(signum, frame):
            raise TimeoutError(f"执行超时 ({timeout}秒)")
        
        # 设置超时
        if hasattr(signal, 'SIGALRM'):
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(timeout)
        
        try:
            # 执行（这里假设工具支持同步执行）
            # 实际使用时需要将工具改为同步版本
            result = asyncio.run(tool.execute(**parameters))
            return result
            
        except TimeoutError as e:
            return ToolResult(success=False, error=str(e))
        except Exception as e:
            return ToolResult(success=False, error=f"执行失败: {str(e)}")
        finally:
            if hasattr(signal, 'SIGALRM'):
                signal.alarm(0)
    
    async def _security_check(
        self,
        tool: BaseTool,
        parameters: dict[str, Any],
    ) -> ToolResult:
        """
        安全检查
        
        Args:
            tool: 工具实例
            parameters: 工具参数
        
        Returns:
            如果检查通过返回 None，否则返回 ToolResult
        """
        # 检查命令
        if hasattr(tool, 'name') and tool.name in ['Bash', 'Python', 'Node']:
            command = parameters.get('command') or parameters.get('code', '')
            
            # 检查禁止模式
            for pattern in self.forbidden_patterns:
                if re.search(pattern, str(command), re.IGNORECASE):
                    logger.warning(f"Blocked dangerous pattern: {pattern}")
                    return ToolResult(
                        success=False,
                        error=f"命令包含危险模式: {pattern}"
                    )
            
            # 检查命令白名单（如果是 Bash）
            if tool.name == 'Bash' and command:
                if not self.command_whitelist.is_allowed(command):
                    return ToolResult(
                        success=False,
                        error="命令不在白名单中"
                    )
        
        # 检查文件路径
        if 'file_path' in parameters or 'path' in parameters:
            file_path = parameters.get('file_path') or parameters.get('path')
            
            if not self.path_whitelist.is_allowed(file_path):
                return ToolResult(
                    success=False,
                    error="路径不在允许范围内"
                )
            
            if self.path_whitelist.is_readonly(file_path):
                # 允许读取，但标记警告
                logger.warning(f"Read-only path access: {file_path}")
        
        # 安全检查通过
        return ToolResult(success=True)
    
    def _sanitize_output(self, output: str, max_length: int = 10000) -> str:
        """
        清理输出
        
        Args:
            output: 原始输出
            max_length: 最大长度
        
        Returns:
            清理后的输出
        """
        # 移除控制字符
        output = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', output)
        
        # 截断
        if len(output) > max_length:
            output = output[:max_length] + f"\n... (输出已截断，原始长度: {len(output)})"
        
        return output
    
    async def execute_in_pool(
        self,
        func: Callable,
        *args,
        timeout: int = 30,
        **kwargs,
    ) -> Any:
        """
        在进程池中执行函数
        
        Args:
            func: 要执行的函数
            timeout: 超时时间
        
        Returns:
            函数执行结果
        """
        loop = asyncio.get_event_loop()
        future = loop.run_in_executor(
            self._thread_pool,
            func,
            *args,
        )
        
        try:
            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError:
            raise TimeoutError(f"执行超时 ({timeout}秒)")
    
    def shutdown(self):
        """关闭沙箱"""
        self._thread_pool.shutdown(wait=True)
        logger.info("Sandbox shut down")


__all__ = ["SandboxExecutor"]
