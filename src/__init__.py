"""
ruyi72 - 如意智能 Agent 系统
"""

__version__ = "1.0.0"
__author__ = "ruyi72 Team"

from src.config import settings
from src.logger import setup_logger

# 初始化日志
logger = setup_logger(__name__)

__all__ = ["settings", "logger", "__version__"]
