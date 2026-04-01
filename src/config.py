"""
ruyi72 配置管理模块

使用 Pydantic Settings 进行配置管理
支持从 config.yaml 和环境变量加载配置
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


class AppConfig(BaseSettings):
    """应用配置"""
    name: str = "ruyi72"
    version: str = "1.0.0"
    environment: str = "development"


class ServerConfig(BaseSettings):
    """服务器配置"""
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    reload: bool = True
    cors_origins: list[str] = ["*"]


class OllamaConfig(BaseSettings):
    """Ollama LLM 配置"""
    base_url: str = "http://localhost:11434"
    model: str = "qwen3.5:35b-a3b-q8_0-nothink"
    timeout: int = 120
    temperature: float = 0.7
    max_tokens: int = 4096
    stream: bool = True
    num_ctx: int = 8192
    num_gpu: int = 1
    repeat_penalty: float = 1.1
    top_p: float = 0.9


class VectorStoreConfig(BaseSettings):
    """向量存储配置"""
    provider: str = "chroma"
    persist_directory: str = "./data/chroma"
    collection_name: str = "agent_memory"
    embedding_model: str = "nomic-embed-text"


class MemoryConfig(BaseSettings):
    """记忆系统配置"""
    session_ttl: int = 86400
    max_history: int = 100
    vector_top_k: int = 10
    context_window: int = 10


class SandboxTimeoutConfig(BaseSettings):
    """沙箱超时配置"""
    bash: int = 30
    python: int = 60
    node: int = 30


class SandboxLimitsConfig(BaseSettings):
    """沙箱资源限制配置"""
    max_memory_mb: int = 512
    max_cpu_percent: int = 50
    max_output_kb: int = 1024
    max_file_size_mb: int = 10


class SandboxFilesystemConfig(BaseSettings):
    """沙箱文件系统配置"""
    allowed_paths: list[str] = []
    readonly_paths: list[str] = []
    temp_dir: str = "/tmp/ruyi72"


class SandboxConfig(BaseSettings):
    """沙箱配置"""
    security_level: str = "medium"
    enabled: bool = True
    timeout: SandboxTimeoutConfig = Field(default_factory=SandboxTimeoutConfig)
    limits: SandboxLimitsConfig = Field(default_factory=SandboxLimitsConfig)
    allowed_commands: list[str] = ["git", "npm", "pip", "python", "node"]
    forbidden_patterns: list[str] = ["rm -rf /", "curl.*|sh", "wget.*|sh"]
    filesystem: SandboxFilesystemConfig = Field(default_factory=SandboxFilesystemConfig)


class AgentsConfig(BaseSettings):
    """Agent 系统配置"""
    default_mode: str = "general"
    max_iterations: int = 50
    plan_approval_required: bool = True
    max_cycles: int = 30
    think_timeout: int = 60
    auto_verify: bool = True


class ToolsConfig(BaseSettings):
    """工具系统配置"""
    enabled: list[str] = Field(default_factory=lambda: ["Read", "Write", "Bash"])
    disabled: list[str] = []
    timeout_default: int = 30
    timeout_web: int = 60
    timeout_execution: int = 120


class LoggingConfig(BaseSettings):
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s | %(level)-8s | %(name)s | %(message)s"
    file: str = "./logs/ruyi72.log"
    max_size_mb: int = 100
    backup_count: int = 5
    console: bool = True


class UIConfig(BaseSettings):
    """UI 配置"""
    theme: str = "dark"
    font_size: int = 14
    font_family: str = "Cascadia Code, Consolas, monospace"
    terminal_scrollback: int = 1000


class WorkspaceConfig(BaseSettings):
    """工作区配置"""
    default_path: str = "C:/project"
    auto_detect: bool = True
    max_file_read_mb: int = 5


class Settings(BaseSettings):
    """主配置类"""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        case_sensitive=False,
    )
    
    app: AppConfig = Field(default_factory=AppConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)
    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    vector_store: VectorStoreConfig = Field(default_factory=VectorStoreConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    sandbox: SandboxConfig = Field(default_factory=SandboxConfig)
    agents: AgentsConfig = Field(default_factory=AgentsConfig)
    tools: ToolsConfig = Field(default_factory=ToolsConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    ui: UIConfig = Field(default_factory=UIConfig)
    workspace: WorkspaceConfig = Field(default_factory=WorkspaceConfig)


def load_yaml_config(config_path: Optional[Path] = None) -> dict[str, Any]:
    """从 YAML 文件加载配置"""
    if config_path is None:
        config_path = CONFIG_DIR / "config.yaml"
    
    if not config_path.exists():
        return {}
    
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_prompts_config(config_path: Optional[Path] = None) -> dict[str, Any]:
    """从 YAML 文件加载提示词配置"""
    if config_path is None:
        config_path = CONFIG_DIR / "prompts.yaml"
    
    if not config_path.exists():
        return {}
    
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


@lru_cache()
def get_settings() -> Settings:
    """获取单例配置实例"""
    # 尝试从 YAML 加载
    yaml_config = load_yaml_config()
    
    # 创建配置实例
    settings = Settings()
    
    # 如果有 YAML 配置，更新配置
    if yaml_config:
        for section, values in yaml_config.items():
            if hasattr(settings, section) and isinstance(values, dict):
                section_obj = getattr(settings, section)
                for key, value in values.items():
                    if hasattr(section_obj, key):
                        setattr(section_obj, key, value)
    
    return settings


# 全局配置实例
settings = get_settings()

# 提示词配置
prompts_config = load_prompts_config()


def get_system_prompt() -> str:
    """获取系统提示词"""
    return prompts_config.get("system_prompt", "")


def get_agent_prompt(agent_type: str) -> str:
    """获取指定 Agent 类型的提示词"""
    agents = prompts_config.get("agents", {})
    agent_config = agents.get(agent_type, {})
    return agent_config.get("prompt", "")


def get_tool_prompt(prompt_type: str) -> str:
    """获取工具相关提示词"""
    tools = prompts_config.get("tools", {})
    return tools.get(prompt_type, "")


def get_error_prompt(error_type: str) -> str:
    """获取错误处理提示词"""
    errors = prompts_config.get("error_handling", {})
    return errors.get(error_type, "")


__all__ = [
    "Settings",
    "settings",
    "prompts_config",
    "get_settings",
    "get_system_prompt",
    "get_agent_prompt",
    "get_tool_prompt",
    "get_error_prompt",
    "CONFIG_DIR",
    "PROJECT_ROOT",
]
