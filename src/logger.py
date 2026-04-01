"""
ruyi72 日志管理模块

使用 Loguru 提供高性能日志功能
支持文件轮转、控制台输出、上下文追踪
"""

import sys
from pathlib import Path
from typing import Optional

from loguru import logger

from src.config import settings


def setup_logger(
    name: Optional[str] = None,
    level: Optional[str] = None,
    log_file: Optional[str] = None,
) -> logger:
    """
    配置并返回 Loguru logger 实例
    
    Args:
        name: Logger 名称
        level: 日志级别
        log_file: 日志文件路径
    
    Returns:
        配置好的 logger 实例
    """
    # 移除默认的 handler
    logger.remove()
    
    # 获取配置
    log_level = level or settings.logging.level
    log_path = log_file or settings.logging.file
    log_format = settings.logging.format
    
    # 确保日志目录存在
    log_dir = Path(log_path).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # 控制台输出
    if settings.logging.console:
        logger.add(
            sys.stderr,
            format=settings.logging.console_format,
            level=log_level,
            colorize=True,
            backtrace=True,
            diagnose=True,
        )
    
    # 文件输出 - 带轮转
    logger.add(
        log_path,
        format=log_format,
        level=log_level,
        rotation=f"{settings.logging.max_size_mb} MB",
        retention=settings.logging.backup_count,
        compression="zip",
        backtrace=True,
        diagnose=True,
        enqueue=True,  # 异步写入
    )
    
    # 返回指定名称的 logger
    if name:
        return logger.bind(name=name)
    
    return logger


def get_logger(name: str) -> logger:
    """
    获取指定名称的 logger
    
    Args:
        name: Logger 名称（通常使用 __name__）
    
    Returns:
        Logger 实例
    """
    return logger.bind(name=name)


class LoggerContext:
    """日志上下文管理器，用于添加临时上下文"""
    
    def __init__(self, logger_instance: logger, **context):
        self.logger = logger_instance
        self.context = context
        self._token = None
    
    def __enter__(self):
        self._token = self.logger.contextualize(**self.context)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


# 预配置的各层 logger
api_logger = get_logger("src.api")
agent_logger = get_logger("src.agents")
tool_logger = get_logger("src.tools")
llm_logger = get_logger("src.llm")
memory_logger = get_logger("src.memory")
sandbox_logger = get_logger("src.sandbox")
graph_logger = get_logger("src.graph")

__all__ = [
    "logger",
    "setup_logger",
    "get_logger",
    "LoggerContext",
    "api_logger",
    "agent_logger",
    "tool_logger",
    "llm_logger",
    "memory_logger",
    "sandbox_logger",
    "graph_logger",
]
