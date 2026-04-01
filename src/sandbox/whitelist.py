"""
白名单管理器

管理命令和路径的白名单
"""

import os
import re
import shlex
from pathlib import Path
from typing import Optional


class CommandWhitelist:
    """命令白名单"""
    
    def __init__(self, allowed_commands: Optional[list[str]] = None):
        """
        初始化白名单
        
        Args:
            allowed_commands: 允许的命令列表
        """
        self.allowed_commands = set(allowed_commands or [])
        
        # Windows 命令别名
        self.windows_aliases = {
            "dir": "ls",
            "type": "cat",
            "copy": "cp",
            "move": "mv",
            "del": "rm",
            "mkdir": "mkdir",
            "rmdir": "rmdir",
            "where": "which",
        }
    
    def is_allowed(self, command: str) -> bool:
        """
        检查命令是否在白名单中
        
        Args:
            command: 命令字符串
        
        Returns:
            bool: 是否允许
        """
        if not command:
            return True
        
        try:
            # 分割命令
            parts = shlex.split(command)
            if not parts:
                return True
            
            base_cmd = parts[0]
            
            # 检查是否是系统命令（始终允许）
            system_commands = ["cmd", "powershell", "pwsh", "python", "python3"]
            if base_cmd.lower() in system_commands:
                return True
            
            # 检查 Windows 别名
            if base_cmd.lower() in self.windows_aliases:
                return True
            
            # 检查白名单
            return any(
                base_cmd.startswith(allowed) 
                for allowed in self.allowed_commands
            )
            
        except Exception:
            return False
    
    def add_command(self, command: str):
        """添加命令到白名单"""
        self.allowed_commands.add(command)
    
    def remove_command(self, command: str):
        """从白名单移除命令"""
        self.allowed_commands.discard(command)


class PathWhitelist:
    """路径白名单"""
    
    def __init__(
        self,
        allowed_paths: Optional[list[str]] = None,
        readonly_paths: Optional[list[str]] = None,
    ):
        """
        初始化路径白名单
        
        Args:
            allowed_paths: 允许的路径模式
            readonly_paths: 只读路径模式
        """
        self.allowed_patterns = [
            self._compile_pattern(p) 
            for p in (allowed_paths or [])
        ]
        self.readonly_patterns = [
            self._compile_pattern(p)
            for p in (readonly_paths or [])
        ]
        
        # 默认允许的路径
        self.default_allowed = [
            "${WORKSPACE}/*",
            "/tmp/ruyi72/*",
        ]
    
    def _compile_pattern(self, pattern: str) -> re.Pattern:
        """
        编译路径模式为正则表达式
        
        Args:
            pattern: 路径模式 (支持通配符)
        
        Returns:
            编译后的正则表达式
        """
        # 替换环境变量
        pattern = os.path.expandvars(pattern)
        
        # 转义特殊字符
        pattern = re.escape(pattern)
        
        # 转换通配符
        pattern = pattern.replace(r"\*", ".*")
        pattern = pattern.replace(r"\?", ".")
        
        # 允许任意子目录
        pattern = pattern.replace(r"\.\.\/.*", ".*")
        
        return re.compile(pattern, re.IGNORECASE)
    
    def _normalize_path(self, path: str) -> str:
        """
        规范化路径
        
        Args:
            path: 原始路径
        
        Returns:
            规范化后的路径
        """
        # 展开用户目录
        path = os.path.expanduser(path)
        
        # 转换为绝对路径
        if not os.path.isabs(path):
            path = os.path.abspath(path)
        
        # 规范化
        path = os.path.normpath(path)
        
        return path
    
    def is_allowed(self, path: str) -> bool:
        """
        检查路径是否在白名单中
        
        Args:
            path: 文件路径
        
        Returns:
            bool: 是否允许
        """
        if not path:
            return True
        
        normalized = self._normalize_path(path)
        
        # 始终禁止系统路径
        forbidden_prefixes = [
            "/etc",
            "/sys",
            "/proc",
            "C:/Windows",
            "C:/Program Files",
            "C:/Program Files (x86)",
            "C:/ProgramData",
        ]
        
        for prefix in forbidden_prefixes:
            if normalized.lower().startswith(prefix.lower()):
                # 除非在明确允许的列表中
                return False
        
        # 检查是否匹配允许的模式
        for pattern in self.allowed_patterns:
            if pattern.match(normalized):
                return True
        
        # 如果没有设置白名单，默认允许非系统路径
        if not self.allowed_patterns:
            return True
        
        return False
    
    def is_readonly(self, path: str) -> bool:
        """
        检查路径是否为只读
        
        Args:
            path: 文件路径
        
        Returns:
            bool: 是否只读
        """
        normalized = self._normalize_path(path)
        
        for pattern in self.readonly_patterns:
            if pattern.match(normalized):
                return True
        
        return False
    
    def add_allowed_path(self, pattern: str):
        """添加允许的路径模式"""
        self.allowed_patterns.append(self._compile_pattern(pattern))
    
    def add_readonly_path(self, pattern: str):
        """添加只读路径模式"""
        self.readonly_patterns.append(self._compile_pattern(pattern))


__all__ = ["CommandWhitelist", "PathWhitelist"]
