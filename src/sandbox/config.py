"""
沙箱配置

定义沙箱的安全策略和资源限制
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ResourceLimits:
    """资源限制"""
    max_memory_mb: int = 512
    max_cpu_percent: int = 50
    max_output_kb: int = 1024
    max_file_size_mb: int = 10


@dataclass
class SandboxTimeout:
    """超时配置"""
    bash: int = 30
    python: int = 60
    node: int = 30
    default: int = 30


@dataclass
class SandboxConfig:
    """沙箱配置"""
    security_level: str = "medium"  # low, medium, high
    timeout: dict[str, int] = field(default_factory=dict)
    limits: dict[str, Any] = field(default_factory=dict)
    
    # 根据安全级别设置默认值
    def __post_init__(self):
        if not self.timeout:
            self.timeout = {
                "Bash": 30,
                "Python": 60,
                "Node": 30,
                "default": 30,
            }
        
        if not self.limits:
            self.limits = {
                "max_memory_mb": 512,
                "max_cpu_percent": 50,
                "max_output_kb": 10240,
                "max_file_size_mb": 10,
            }
    
    @property
    def resource_limits(self) -> ResourceLimits:
        """获取资源限制"""
        return ResourceLimits(**{
            k.replace("max_", ""): v 
            for k, v in self.limits.items()
        })
    
    @property
    def sandbox_timeout(self) -> SandboxTimeout:
        """获取超时配置"""
        defaults = {
            "bash": 30,
            "python": 60,
            "node": 30,
        }
        return SandboxTimeout(**{
            k: self.timeout.get(k, v)
            for k, v in defaults.items()
        })
    
    def is_high_security(self) -> bool:
        """是否为高级安全模式"""
        return self.security_level == "high"
    
    def is_medium_security(self) -> bool:
        """是否为中级安全模式"""
        return self.security_level == "medium"
    
    def is_low_security(self) -> bool:
        """是否为低级安全模式"""
        return self.security_level == "low"


__all__ = ["SandboxConfig", "ResourceLimits", "SandboxTimeout"]
