"""
ruyi72 主入口

如意智能 Agent 系统
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from src.config import settings
from src.api.middleware import setup_middlewares
from src.api.routes import chat, memory, session, tools
from src.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动
    logger.info(f"Starting ruyi72 v{settings.app.version}...")
    logger.info(f"Environment: {settings.app.environment}")
    logger.info(f"Ollama: {settings.ollama.base_url}/{settings.ollama.model}")
    
    yield
    
    # 关闭
    logger.info("Shutting down ruyi72...")


# 创建 FastAPI 应用
app = FastAPI(
    title="ruyi72 API",
    description="如意智能 Agent 系统 API",
    version=settings.app.version,
    lifespan=lifespan,
)

# 配置中间件
setup_middlewares(app)

# 注册路由
app.include_router(chat.router)
app.include_router(tools.router)
app.include_router(memory.router)
app.include_router(session.router)


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "ruyi72",
        "version": settings.app.version,
        "description": "如意智能 Agent 系统",
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "healthy"}


def main():
    """启动服务器"""
    uvicorn.run(
        "main:app",
        host=settings.server.host,
        port=settings.server.port,
        reload=settings.server.reload,
        workers=settings.server.workers if not settings.server.reload else 1,
        log_level=settings.logging.level.lower(),
    )


if __name__ == "__main__":
    main()
